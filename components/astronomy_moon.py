
"""Offline, approximate astronomical Moon calculations.

The Moon position uses low-precision analytical formulas
consistent with the existing Mosaic Planner.

Moonlight impact is a planning heuristic, not a calibrated
prediction of sky brightness or image quality.
"""

from __future__ import annotations

import math

from datetime import datetime, timedelta

from components.astronomy_visibility import (
    julian_date,
    altitude,
    sun_equatorial,
    validate_site,
)


def clamp(value, minimum=-1.0, maximum=1.0):

    return max(minimum, min(maximum, value))


def moon_equatorial(moment: datetime):

    d = julian_date(moment) - 2451545.0

    mean_longitude = 218.316 + 13.176396 * d

    mean_anomaly = math.radians(
        134.963 + 13.064993 * d
    )

    argument = math.radians(
        93.272 + 13.229350 * d
    )

    longitude_deg = (
        mean_longitude
        + 6.289 * math.sin(mean_anomaly)
    ) % 360

    latitude_deg = (
        5.128 * math.sin(argument)
    )

    longitude = math.radians(longitude_deg)
    latitude = math.radians(latitude_deg)

    obliquity = math.radians(
        23.439 - 0.00000036 * d
    )

    ra = math.atan2(
        math.sin(longitude) * math.cos(obliquity)
        - math.tan(latitude) * math.sin(obliquity),
        math.cos(longitude),
    )

    dec = math.asin(
        clamp(
            math.sin(latitude) * math.cos(obliquity)
            + math.cos(latitude)
            * math.sin(obliquity)
            * math.sin(longitude)
        )
    )

    return {
        "ra": (math.degrees(ra) / 15.0) % 24.0,
        "dec": math.degrees(dec),
        "longitude": longitude_deg,
    }


def sun_longitude(moment: datetime):

    d = julian_date(moment) - 2451545.0

    g = math.radians(
        357.529 + 0.98560028 * d
    )

    q = 280.459 + 0.98564736 * d

    return (
        q
        + 1.915 * math.sin(g)
        + 0.020 * math.sin(2 * g)
    ) % 360


def angular_separation(
    first_ra,
    first_dec,
    second_ra,
    second_dec,
):

    ra1 = math.radians(first_ra * 15)
    ra2 = math.radians(second_ra * 15)

    dec1 = math.radians(first_dec)
    dec2 = math.radians(second_dec)

    cosine = (
        math.sin(dec1) * math.sin(dec2)
        + math.cos(dec1)
        * math.cos(dec2)
        * math.cos(ra1 - ra2)
    )

    return math.degrees(
        math.acos(clamp(cosine))
    )


def illumination_from_elongation(elongation):

    return 100.0 * (
        1.0 - math.cos(
            math.radians(elongation)
        )
    ) / 2.0


def phase_from_angle(angle):

    angle = angle % 360

    names = (
        "new",
        "waxing_crescent",
        "first_quarter",
        "waxing_gibbous",
        "full",
        "waning_gibbous",
        "last_quarter",
        "waning_crescent",
    )

    index = int(
        (angle + 22.5) // 45
    ) % 8

    return names[index]


def moon_state(
    moment,
    latitude,
    longitude,
):

    latitude, longitude = validate_site(
        latitude,
        longitude,
    )

    moon = moon_equatorial(moment)

    solar_ra, solar_dec = sun_equatorial(moment)

    elongation = angular_separation(
        moon["ra"],
        moon["dec"],
        solar_ra,
        solar_dec,
    )

    illumination = illumination_from_elongation(
        elongation
    )

    phase_angle = (
        moon["longitude"]
        - sun_longitude(moment)
    ) % 360

    moon_altitude = altitude(
        moon["ra"],
        moon["dec"],
        latitude,
        longitude,
        moment,
    )

    return {
        **moon,
        "altitude": moon_altitude,
        "illumination": illumination,
        "phase": phase_from_angle(phase_angle),
        "phase_angle": phase_angle,
    }


def moonlight_score(
    illumination,
    moon_altitude,
    separation,
):

    if moon_altitude <= 0:
        return 0.0

    # Smooth planning heuristic.
    # Not a physical sky-brightness model.

    brightness = clamp(
        illumination / 100.0,
        0.0,
        1.0,
    )

    height_factor = math.sin(
        math.radians(
            clamp(moon_altitude, 0, 90)
        )
    )

    distance_factor = math.exp(
        -max(0.0, separation) / 60.0
    )

    score = (
        brightness
        * (0.35 + 0.65 * height_factor)
        * (0.35 + 0.65 * distance_factor)
    )

    return clamp(
        score * 100.0,
        0.0,
        100.0,
    )


def classify_impact(score):

    if score >= 45:
        return "high"

    if score >= 20:
        return "moderate"

    return "low"



OPTIMAL_MINUTES = 30


def build_moon_timeline(samples):
    """Build consecutive intervals from existing Moon samples.

    Each interval receives the worst estimated impact of
    its two endpoints. Adjacent intervals with identical
    classifications are merged.
    """

    if len(samples) < 2:
        return []

    segments = []

    for first, last in zip(samples, samples[1:]):

        start = first["time"]
        end = last["time"]

        if end <= start:
            raise ValueError("Moon samples must be chronological")

        score = max(
            first["score"],
            last["score"],
        )

        impact = classify_impact(score)

        if (
            segments
            and segments[-1]["impact"] == impact
            and segments[-1]["end"] == start
        ):

            segment = segments[-1]

            segment["end"] = end

            segment["max_score"] = max(
                segment["max_score"],
                score,
            )

        else:

            segments.append({
                "start": start,
                "end": end,
                "impact": impact,
                "max_score": score,
            })

    for segment in segments:

        segment["minutes"] = int(
            (
                segment["end"]
                - segment["start"]
            ).total_seconds() // 60
        )

    return segments


def find_optimal_window(
    segments,
    samples,
    minimum_minutes=OPTIMAL_MINUTES,
):
    """Return the longest qualifying low-impact interval.

    A moderate or high-impact interval is never relabelled
    as optimal merely because it is the least bad option.
    """

    if minimum_minutes <= 0:
        raise ValueError("Invalid minimum duration")

    candidates = [
        segment
        for segment in segments
        if segment["impact"] == "low"
        and segment["minutes"] >= minimum_minutes
    ]

    if not candidates:
        return None

    best = max(
        candidates,
        key=lambda segment: (
            segment["minutes"],
            -segment["max_score"],
        ),
    )

    selected = [
        sample
        for sample in samples
        if best["start"]
        <= sample["time"]
        <= best["end"]
    ]

    if not selected:
        return None

    worst_score = max(
        sample["score"]
        for sample in selected
    )

    return {
        "start": best["start"],
        "end": best["end"],
        "minutes": best["minutes"],
        "impact": "low",
        "max_score": worst_score,
        "moon_free": all(
            sample["altitude"] <= 0
            for sample in selected
        ),
    }


def assess_window(
    target_ra,
    target_dec,
    latitude,
    longitude,
    start,
    end,
    *,
    step_minutes=5,
):

    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError(
            "Timezone-aware datetimes required"
        )

    if end <= start:
        raise ValueError(
            "Invalid observation window"
        )

    if step_minutes <= 0:
        raise ValueError(
            "Invalid sampling interval"
        )

    if not math.isfinite(target_ra) or not 0 <= target_ra < 24:
        raise ValueError("Invalid target RA")

    if not math.isfinite(target_dec) or not -90 <= target_dec <= 90:
        raise ValueError("Invalid target declination")

    latitude, longitude = validate_site(
        latitude,
        longitude,
    )

    moments = []

    current = start

    step = timedelta(
        minutes=step_minutes
    )

    while current < end:

        moments.append(current)
        current += step

    moments.append(end)

    samples = []

    for moment in moments:

        state = moon_state(
            moment,
            latitude,
            longitude,
        )

        separation = angular_separation(
            target_ra,
            target_dec,
            state["ra"],
            state["dec"],
        )

        score = moonlight_score(
            state["illumination"],
            state["altitude"],
            separation,
        )

        samples.append({
            **state,
            "time": moment,
            "separation": separation,
            "score": score,
        })

    timeline = build_moon_timeline(samples)

    optimal = find_optimal_window(
        timeline,
        samples,
    )

    worst = max(
        samples,
        key=lambda sample: sample["score"],
    )

    midpoint = start + (end - start) / 2

    middle = moon_state(
        midpoint,
        latitude,
        longitude,
    )

    above_horizon = [
        sample for sample in samples
        if sample["altitude"] > 0
    ]

    high_samples = [
        sample for sample in samples
        if classify_impact(
            sample["score"]
        ) == "high"
    ]

    return {
        "impact": classify_impact(
            worst["score"]
        ),
        "score": worst["score"],
        "illumination": middle["illumination"],
        "phase": middle["phase"],
        "phase_angle": middle["phase_angle"],
        "max_altitude": max(
            sample["altitude"]
            for sample in samples
        ),
        "min_separation": min(
            sample["separation"]
            for sample in samples
        ),
        "above_horizon": bool(
            above_horizon
        ),
        "high_impact_samples": len(
            high_samples
        ),
        "sample_count": len(samples),
        "worst_time": worst["time"],
        "timeline": timeline,
        "optimal": optimal,
        "window_start": start,
        "window_end": end,
    }
