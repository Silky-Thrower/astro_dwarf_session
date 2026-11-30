
"""Beginner-friendly astronomical observation recommendations."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from nicegui import ui, run

from components.i18n import get_language
from components.target_selector import TARGETS
from components.target_thumbnails import (
    target_thumbnail,
    target_credit,
)
from components.astronomy_visibility import evaluate_catalogue
from components.astronomy_moon import assess_window


from site_registry import list_site_entries


LABELS = {
    "en": {
        "title": "What can I photograph tonight?",
        "help": "Choose where and when you want to photograph.",
        "site": "Observation site",
        "date": "Observation night",
        "find": "Find suitable objects",
        "today": "Tonight",
        "good": "Good visibility",
        "limited": "Limited visibility",
        "unavailable": "No suitable time slot",
        "window": "Recommended time window",
        "peak": "Highest point in the recommended window",
        "duration": "Available minutes",
        "regular": "Plan regular capture",
        "mosaic": "Plan mosaic",
        "missing": "Create an observation site under Sites first.",
        "select_site": "Please select an observation site.",
        "sites": "Open Sites",
        "error": "Could not calculate visibility",
        "details": "Times are shown in the observation site's timezone.",
        "warning": "Clouds, artificial light pollution, filters and obstacles are not included. Moonlight impact is an estimate.",
        "mosaic_hint": "The mosaic planner calculates its own tile schedule.",
        "summary": "Recommended objects",
        "none": "No qualifying window for the selected night.",
    },
    "nl": {
        "title": "Wat kan ik vannacht fotograferen?",
        "help": "Kies waar en wanneer je wilt fotograferen.",
        "site": "Observatielocatie",
        "date": "Observatienacht",
        "find": "Zoek geschikte objecten",
        "today": "Vannacht",
        "good": "Goed zichtbaar",
        "limited": "Beperkt zichtbaar",
        "unavailable": "Geen geschikt tijdslot",
        "window": "Aanbevolen opnametijd",
        "peak": "Hoogste punt binnen dit tijdslot",
        "duration": "Beschikbare minuten",
        "regular": "Gewone opname plannen",
        "mosaic": "Mozaiek plannen",
        "missing": "Maak eerst een observatielocatie aan onder Sites.",
        "select_site": "Selecteer een observatielocatie.",
        "sites": "Sites openen",
        "error": "Zichtbaarheid kon niet worden berekend",
        "details": "Alle tijden staan in de tijdzone van de observatielocatie.",
        "warning": "Bewolking, kunstmatige lichtvervuiling, filters en obstakels worden niet meegenomen. De invloed van maanlicht is een schatting.",
        "mosaic_hint": "De mozaiekplanner berekent zelf de planning per opname.",
        "summary": "Aanbevolen objecten",
        "none": "Geen geschikt tijdslot voor de gekozen nacht.",
    },
    "fr": {
        "title": "Que puis-je photographier cette nuit ?",
        "help": "Choisissez le lieu et la nuit d'observation.",
        "site": "Site d'observation",
        "date": "Nuit d'observation",
        "find": "Trouver les objets visibles",
        "today": "Cette nuit",
        "good": "Bonne visibilite",
        "limited": "Visibilite limitee",
        "unavailable": "Aucun creneau adapte",
        "window": "Creneau recommande",
        "peak": "Altitude maximale dans ce creneau",
        "duration": "Minutes disponibles",
        "regular": "Planifier une capture",
        "mosaic": "Planifier une mosaique",
        "missing": "Creez d'abord un site d'observation.",
        "select_site": "Choisissez un site d'observation.",
        "sites": "Ouvrir les sites",
        "error": "Calcul de visibilite impossible",
        "details": "Les heures utilisent le fuseau du site.",
        "warning": "Nuages, pollution lumineuse artificielle, filtres et obstacles ne sont pas inclus. Influence lunaire estimee.",
        "mosaic_hint": "Le planificateur de mosaique calcule ses propres creneaux.",
        "summary": "Objets recommandes",
        "none": "Aucun creneau adapte pour cette nuit.",
    },
}



MOON_LABELS = {
    "en": {
        "title": "Moonlight assessment",
        "illumination": "Moon illumination",
        "phase": "Moon phase",
        "separation": "Minimum separation",
        "altitude": "Maximum Moon altitude",
        "low": "Low moonlight impact",
        "moderate": "Moderate moonlight impact",
        "high": "High moonlight impact",
        "below": "Moon below the horizon throughout this window",
        "estimate": "Estimated maximum impact during the capture window.",
        "error": "Moonlight assessment unavailable",
        "new": "New Moon",
        "waxing_crescent": "Waxing crescent",
        "first_quarter": "First quarter",
        "waxing_gibbous": "Waxing gibbous",
        "full": "Full Moon",
        "waning_gibbous": "Waning gibbous",
        "last_quarter": "Last quarter",
        "waning_crescent": "Waning crescent",
    },

    "nl": {
        "title": "Beoordeling maanlicht",
        "illumination": "Verlichting maan",
        "phase": "Maanfase",
        "separation": "Minimale hoekafstand",
        "altitude": "Maximale maanhoogte",
        "low": "Lage invloed maanlicht",
        "moderate": "Matige invloed maanlicht",
        "high": "Hoge invloed maanlicht",
        "below": "De maan blijft dit volledige tijdslot onder de horizon",
        "estimate": "Geschatte maximale invloed tijdens het opnametijdslot.",
        "error": "Beoordeling maanlicht niet beschikbaar",
        "new": "Nieuwe maan",
        "waxing_crescent": "Wassende sikkel",
        "first_quarter": "Eerste kwartier",
        "waxing_gibbous": "Wassende maan",
        "full": "Volle maan",
        "waning_gibbous": "Afnemende maan",
        "last_quarter": "Laatste kwartier",
        "waning_crescent": "Afnemende sikkel",
    },

    "fr": {
        "title": "Evaluation de la lumiere lunaire",
        "illumination": "Illumination lunaire",
        "phase": "Phase lunaire",
        "separation": "Separation minimale",
        "altitude": "Altitude lunaire maximale",
        "low": "Faible influence lunaire",
        "moderate": "Influence lunaire moderee",
        "high": "Forte influence lunaire",
        "below": "La Lune reste sous l'horizon pendant tout ce creneau",
        "estimate": "Influence maximale estimee pendant le creneau.",
        "error": "Evaluation lunaire indisponible",
        "new": "Nouvelle Lune",
        "waxing_crescent": "Premier croissant",
        "first_quarter": "Premier quartier",
        "waxing_gibbous": "Gibbeuse croissante",
        "full": "Pleine Lune",
        "waning_gibbous": "Gibbeuse decroissante",
        "last_quarter": "Dernier quartier",
        "waning_crescent": "Dernier croissant",
    },
}


def evaluate_with_moon(
    catalogue,
    latitude,
    longitude,
    observing_date,
    timezone_name,
):

    rows = evaluate_catalogue(
        catalogue,
        latitude,
        longitude,
        observing_date,
        timezone_name,
    )

    for row in rows:

        best = row.get("best")

        row["moon"] = None
        row["moon_error"] = False

        if not best:
            continue

        entry = row["target"]

        try:

            row["moon"] = assess_window(
                float(entry["ra"]),
                float(entry["dec"]),
                latitude,
                longitude,
                best["start"],
                best["end"],
            )

        except (
            ValueError,
            TypeError,
            OverflowError,
        ):

            # Never misrepresent an unavailable assessment
            # as favourable Moon conditions.

            row["moon_error"] = True

    return rows


def moon_phase_svg(phase_angle):

    import math

    # Schematic phase orientation, not the actual
    # orientation of the Moon at the observation site.

    angle = math.radians(
        phase_angle % 360
    )

    waxing = phase_angle % 360 <= 180

    radius = 25
    rx = abs(math.cos(angle)) * radius

    if waxing:

        outer_sweep = 1

        inner_sweep = (
            0 if math.cos(angle) >= 0 else 1
        )

    else:

        outer_sweep = 0

        inner_sweep = (
            1 if math.cos(angle) >= 0 else 0
        )

    path = (
        f"M 30 5 "
        f"A 25 25 0 0 {outer_sweep} 30 55 "
        f"A {rx:.4f} 25 0 0 {inner_sweep} 30 5 Z"
    )

    if phase_angle % 360 < 0.01:

        illuminated = ""

    elif abs(
        phase_angle % 360 - 180
    ) < 0.01:

        illuminated = (
            '<circle cx="30" cy="30" r="25" '
            'fill="#e2e7ee"/>'
        )

    else:

        illuminated = (
            f'<path d="{path}" '
            'fill="#e2e7ee"/>'
        )

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 60 60" '
        'width="44" height="44" '
        'aria-hidden="true">'
        '<circle cx="30" cy="30" r="25" '
        'fill="#26364a" stroke="#60758a"/>'
        + illuminated
        + '</svg>'
    )


def render_moon_assessment(
    result,
    language,
):

    labels = MOON_LABELS.get(
        language,
        MOON_LABELS["en"],
    )

    data = result.get("moon")

    if not data:

        if result.get("moon_error"):

            ui.label(
                labels["error"]
            ).classes("ads-moon-error")

        return

    impact = data["impact"]

    with ui.element("div").classes(
        f"ads-moon-assessment is-{impact}"
    ):

        ui.label(
            labels["title"]
        ).classes("ads-moon-title")

        with ui.row().classes(
            "ads-moon-phase-row w-full items-center"
        ):

            ui.html(
                moon_phase_svg(
                    data["phase_angle"]
                ),
                sanitize=False,
            ).classes("ads-moon-icon")

            with ui.column().classes(
                "ads-moon-phase-info gap-1"
            ):

                ui.label(
                    labels["illumination"]
                ).classes("ads-moon-caption")

                ui.label(
                    f'{data["illumination"]:.0f}%'
                ).classes("ads-moon-illumination")

                ui.label(
                    labels[data["phase"]]
                ).classes("ads-moon-caption")

        with ui.element("div").classes(
            "ads-moon-metrics"
        ):

            ui.label(
                labels["separation"]
            ).classes("ads-moon-caption")

            ui.label(
                f'{data["min_separation"]:.0f} deg'
            ).classes("ads-moon-value")

            ui.label(
                labels["altitude"]
            ).classes("ads-moon-caption")

            ui.label(
                f'{data["max_altitude"]:.0f} deg'
            ).classes("ads-moon-value")

        icons = {
            "low": "check_circle",
            "moderate": "info",
            "high": "warning",
        }

        with ui.row().classes(
            "ads-moon-status w-full items-center gap-2"
        ):

            ui.icon(icons[impact])

            ui.label(
                labels[impact]
            ).classes("ads-moon-status-text")

        ui.label(
            labels["estimate"]
        ).classes("ads-moon-caption")

        if not data["above_horizon"]:

            ui.label(
                labels["below"]
            ).classes("ads-moon-caption")


def build_observation_planner(
    *,
    dwarf_uid: str = "",
    initial_site: str = "",
) -> None:

    language = get_language()
    labels = LABELS.get(language, LABELS["en"])

    def label(key):
        return labels[key]

    sites = [
        site for site in list_site_entries()
        if site.latitude is not None
        and site.longitude is not None
    ]

    site_map = {
        site.name: site
        for site in sites
    }

    with ui.card().classes("ads-smart-planner w-full"):

        ui.label(label("title")).classes(
            "ads-smart-title"
        )

        ui.label(label("help")).classes(
            "ads-smart-help"
        )

        if not sites:

            ui.label(label("missing")).classes(
                "ads-smart-help"
            )

            ui.button(
                label("sites"),
                icon="location_on",
                on_click=lambda: ui.navigate.to("/sites"),
            ).props("outline no-caps")

            return

        default_site = (
            initial_site if initial_site in site_map
            else sites[0].name
        )

        def tonight(site_name):

            site = site_map[site_name]

            local_now = datetime.now(
                ZoneInfo(site.timezone)
            )

            return local_now.date().isoformat()

        with ui.element("div").classes(
            "ads-smart-input-grid"
        ):

            site_select = ui.select(
                options=list(site_map),
                value=default_site,
                label=label("site"),
            ).props("outlined dense").classes("w-full")

            night = ui.input(
                label=label("date"),
            ).props("outlined dense type=date").classes("w-full")

            try:
                night.value = tonight(default_site)
            except Exception:
                night.value = date.today().isoformat()

        with ui.row().classes("w-full items-center gap-2"):

            def set_tonight():
                try:
                    night.value = tonight(site_select.value)
                except Exception as exc:
                    ui.notify(str(exc), type="warning")

            ui.button(
                label("today"),
                icon="today",
                on_click=set_tonight,
            ).props("outline no-caps")

            find_button = ui.button(
                label("find"),
                icon="search",
            ).props("unelevated no-caps").classes(
                "ads-smart-find"
            )

        ui.label(label("details")).classes("ads-smart-help")
        ui.label(label("warning")).classes("ads-smart-help")

        ui.label({
            "en": "Reference images are illustrative. Your own capture may differ.",
            "nl": "De referentiebeelden zijn voorbeelden. Je eigen opname kan verschillen.",
            "fr": "Les images sont indicatives. Vos captures peuvent differer.",
        }.get(
            language,
            "Reference images are illustrative. Your own capture may differ.",
        )).classes("ads-smart-help")

        results = ui.column().classes(
            "ads-smart-results w-full gap-3"
        )

        def navigate_to(route, result, site, day):

            entry = result["target"]
            best = result["best"]

            params = {
                "id": result["id"],
                "name": entry.get(language, entry["en"]),
                "ra": entry["ra"],
                "dec": entry["dec"],
                "site": site.name,
                "lat": site.latitude,
                "lon": site.longitude,
                "date": day.isoformat(),
                "start": best["start"].isoformat(),
                "end": best["end"].isoformat(),
            }

            if dwarf_uid:
                params["dwarf_uid"] = dwarf_uid

            ui.navigate.to(
                route + "?" + urlencode(params)
            )

        def render_results(rows, site, day):

            zone = ZoneInfo(site.timezone)

            def stamp(moment):
                return moment.astimezone(zone).strftime(
                    "%d/%m %H:%M %Z"
                )

            results.clear()

            with results:

                suitable = sum(
                    row["best"] is not None for row in rows
                )

                ui.label(
                    f'{label("summary")}: {suitable}/{len(rows)}'
                ).classes("ads-smart-title")

                if not suitable:
                    ui.label(label("none")).classes(
                        "ads-smart-help"
                    )

                with ui.element("div").classes(
                    "ads-smart-results-grid"
                ):

                    for result in rows:

                        entry = result["target"]
                        status = result["status"]
                        best = result["best"]

                        with ui.card().classes(
                            f"ads-smart-object is-{status}"
                        ):

                            thumbnail = target_thumbnail(
                                result["id"]
                            )

                            credit = target_credit(
                                result["id"]
                            )

                            with ui.element("div").classes(
                                "ads-smart-object-header"
                            ):

                                with ui.element("div").classes(
                                    "ads-smart-thumbnail-frame"
                                ):

                                    if thumbnail:
                                        ui.image(
                                            thumbnail
                                        ).props(
                                            "fit=contain ratio=1.333333"
                                        ).classes(
                                            "ads-smart-thumbnail"
                                        )
                                    else:
                                        with ui.element("div").classes(
                                            "ads-smart-thumbnail-placeholder"
                                        ):
                                            ui.icon("auto_awesome")

                                with ui.column().classes(
                                    "ads-smart-object-identity"
                                ):

                                    ui.label(
                                        entry.get(language, entry["en"])
                                    ).classes(
                                        "ads-smart-object-name"
                                    )

                                    ui.label(
                                        result["id"]
                                    ).classes("ads-smart-help")

                                    ui.label(
                                        label(status)
                                    ).classes(
                                        "ads-smart-object-status"
                                    )

                            if credit.get("source"):
                                with ui.row().classes(
                                    "ads-smart-image-credit w-full"
                                ):
                                    ui.link(
                                        credit.get("file", "Reference image"),
                                        credit["source"],
                                        new_tab=True,
                                    ).classes("text-xs")

                                    if credit.get("author"):
                                        ui.label(
                                            credit["author"]
                                        ).classes("text-xs")

                                    if credit.get("license_url"):
                                        ui.link(
                                            credit.get("license", "License"),
                                            credit["license_url"],
                                            new_tab=True,
                                        ).classes("text-xs")
                                    elif credit.get("license"):
                                        ui.label(
                                            credit["license"]
                                        ).classes("text-xs")

                                    if credit.get("modifications"):
                                        ui.label(
                                            credit["modifications"]
                                        ).classes("text-xs")

                            ui.separator().classes(
                                "ads-smart-object-divider"
                            )

                            if not best:
                                continue

                            ui.label(
                                label("window")
                            ).classes("ads-smart-help")

                            ui.label(
                                f'{stamp(best["start"])} - '
                                f'{stamp(best["end"])}'
                            ).classes("ads-smart-window")

                            hours, minutes = divmod(
                                best["minutes"], 60
                            )

                            duration = (
                                f"{hours}h {minutes:02d}m"
                                if hours else f"{minutes}m"
                            )

                            duration_label = {
                                "en": "Available time",
                                "nl": "Beschikbare tijd",
                                "fr": "Temps disponible",
                            }.get(language, "Available time")

                            ui.label(
                                f"{duration_label}: {duration}"
                            ).classes("ads-smart-help")

                            ui.label(
                                f'{label("peak")}: '
                                f'{best["peak_altitude"]:.0f} deg'
                            ).classes("ads-smart-help")

                            ui.linear_progress(
                                value=max(
                                    0.0,
                                    min(
                                        1.0,
                                        best["peak_altitude"] / 90.0,
                                    ),
                                ),
                                show_value=False,
                            ).props(
                                "color=positive"
                                if status == "good"
                                else "color=warning"
                            )

                            render_moon_assessment(
                                result,
                                language,
                            )

                            with ui.column().classes(
                                "w-full gap-2"
                            ):

                                ui.button(
                                    label("regular"),
                                    icon="center_focus_strong",
                                    on_click=lambda _, r=result:
                                        navigate_to(
                                            "/plan-target", r, site, day
                                        ),
                                ).props("outline no-caps").classes(
                                    "w-full ads-smart-action"
                                )

                                ui.button(
                                    label("mosaic"),
                                    icon="grid_view",
                                    on_click=lambda _, r=result:
                                        navigate_to(
                                            "/mosaic-planner", r, site, day
                                        ),
                                ).props("outline no-caps").classes(
                                    "w-full ads-smart-action"
                                )

                                ui.label(
                                    label("mosaic_hint")
                                ).classes("ads-smart-help")

        def clear_results():

            results.clear()

        site_select.on_value_change(
            lambda _: clear_results()
        )

        night.on_value_change(
            lambda _: clear_results()
        )

        async def calculate():

            site = site_map.get(site_select.value)

            if site is None:
                ui.notify(
                    label("select_site"),
                    type="warning",
                )
                return

            try:
                day = date.fromisoformat(str(night.value))
            except ValueError:
                ui.notify(
                    label("error"),
                    type="warning",
                )
                return

            find_button.disable()
            site_select.disable()
            night.disable()
            results.clear()

            try:

                rows = await run.cpu_bound(
                    evaluate_with_moon,
                    TARGETS,
                    float(site.latitude),
                    float(site.longitude),
                    day,
                    site.timezone,
                )

                render_results(rows, site, day)

            except Exception as exc:

                ui.notify(
                    f'{label("error")}: {exc}',
                    type="negative",
                )

            finally:
                find_button.enable()
                site_select.enable()
                night.enable()

        find_button.on_click(calculate)
