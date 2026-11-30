
"""Shared offline target selection for observation planners."""

from __future__ import annotations

import math
from urllib.parse import urlencode

from nicegui import ui

from components.i18n import get_language


# Approximate J2000 coordinates.
# Right ascension in decimal hours.
# Declination in decimal degrees.

TARGETS = {
    "M31": {
        "en": "Andromeda Galaxy",
        "nl": "Andromedastelsel",
        "fr": "Galaxie d'Andromede",
        "ra": 0.7123,
        "dec": 41.2692,
    },
    "M42": {
        "en": "Orion Nebula",
        "nl": "Orionnevel",
        "fr": "Nebuleuse d'Orion",
        "ra": 5.5881,
        "dec": -5.3911,
    },
    "M45": {
        "en": "Pleiades",
        "nl": "Plejaden",
        "fr": "Pleiades",
        "ra": 3.79,
        "dec": 24.1167,
    },
    "M33": {
        "en": "Triangulum Galaxy",
        "nl": "Driehoekstelsel",
        "fr": "Galaxie du Triangle",
        "ra": 1.5641,
        "dec": 30.6602,
    },
    "M51": {
        "en": "Whirlpool Galaxy",
        "nl": "Draaikolkstelsel",
        "fr": "Galaxie du Tourbillon",
        "ra": 13.4979,
        "dec": 47.1952,
    },
    "M81": {
        "en": "Bode's Galaxy",
        "nl": "Bodestelsel",
        "fr": "Galaxie de Bode",
        "ra": 9.9259,
        "dec": 69.0653,
    },
    "M82": {
        "en": "Cigar Galaxy",
        "nl": "Sigaarstelsel",
        "fr": "Galaxie du Cigare",
        "ra": 9.9313,
        "dec": 69.6797,
    },
    "M27": {
        "en": "Dumbbell Nebula",
        "nl": "Halternevel",
        "fr": "Nebuleuse de l'Haltere",
        "ra": 19.9934,
        "dec": 22.7212,
    },
    "M57": {
        "en": "Ring Nebula",
        "nl": "Ringnevel",
        "fr": "Nebuleuse de l'Anneau",
        "ra": 18.8931,
        "dec": 33.0285,
    },
    "M13": {
        "en": "Great Hercules Cluster",
        "nl": "Grote Herculescluster",
        "fr": "Amas d'Hercule",
        "ra": 16.6949,
        "dec": 36.4613,
    },
    "NGC 7000": {
        "en": "North America Nebula",
        "nl": "Noord-Amerikanevel",
        "fr": "Nebuleuse Amerique du Nord",
        "ra": 20.9833,
        "dec": 44.3333,
    },
    "NGC 2237": {
        "en": "Rosette Nebula",
        "nl": "Rozettenevel",
        "fr": "Nebuleuse de la Rosette",
        "ra": 6.5333,
        "dec": 4.95,
    },
}


LABELS = {
    "en": {
        "title": "What would you like to photograph?",
        "help": "Choose a known object or enter your own coordinates.",
        "choose": "Choose an object",
        "manual": "Enter custom coordinates",
        "name": "Object name",
        "ra": "Right ascension (hours)",
        "dec": "Declination (degrees)",
        "regular": "Plan a regular capture",
        "mosaic": "Plan a mosaic",
        "regular_hint": "Photograph one astronomical object.",
        "mosaic_hint": "Photograph a larger area using several images.",
        "invalid": "Please select a target or enter valid coordinates.",
        "range": "RA: 0 to less than 24 hours. Dec: -90 to +90 degrees.",
        "notice": "Visibility depends on your location and observation time.",
        "advanced": "Advanced coordinates",
        "ready": "Target selected",
        "empty": "Select an object above to start planning.",
    },
    "nl": {
        "title": "Wat wil je fotograferen?",
        "help": "Kies een bekend hemelobject of voer zelf coordinaten in.",
        "choose": "Kies een hemelobject",
        "manual": "Zelf coordinaten invoeren",
        "name": "Naam van het object",
        "ra": "Rechte klimming (uren)",
        "dec": "Declinatie (graden)",
        "regular": "Gewone opname plannen",
        "mosaic": "Mozaiek plannen",
        "regular_hint": "Fotografeer een astronomisch object.",
        "mosaic_hint": "Fotografeer een groter gebied in meerdere delen.",
        "invalid": "Selecteer een object of voer geldige coordinaten in.",
        "range": "RA: 0 tot minder dan 24 uur. Dec: -90 tot +90 graden.",
        "notice": "Zichtbaarheid hangt af van je locatie en het tijdstip.",
        "advanced": "Geavanceerde coordinaten",
        "ready": "Object geselecteerd",
        "empty": "Selecteer hierboven een object om te beginnen.",
    },
    "fr": {
        "title": "Que souhaitez-vous photographier ?",
        "help": "Choisissez un objet ou entrez vos coordonnees.",
        "choose": "Choisir un objet",
        "manual": "Entrer les coordonnees",
        "name": "Nom de l'objet",
        "ra": "Ascension droite (heures)",
        "dec": "Declinaison (degres)",
        "regular": "Planifier une capture",
        "mosaic": "Planifier une mosaique",
        "regular_hint": "Photographier un objet astronomique.",
        "mosaic_hint": "Photographier une grande zone en plusieurs images.",
        "invalid": "Choisissez un objet ou des coordonnees valides.",
        "range": "RA : 0 a moins de 24 h. Dec : -90 a +90 degres.",
        "notice": "La visibilite depend du lieu et de l'heure.",
        "advanced": "Coordonnees avancees",
        "ready": "Objet selectionne",
        "empty": "Choisissez un objet ci-dessus pour commencer.",
    },
}


def target_text(key: str) -> str:
    language = get_language()
    return LABELS.get(language, LABELS["en"])[key]


def build_target_selector(
    *,
    dwarf_uid: str = "",
    current_page: str = "target",
) -> None:

    language = get_language()

    def label(key: str) -> str:
        return target_text(key)

    options = {
        key: f"{value.get(language, value['en'])} ({key})"
        for key, value in TARGETS.items()
    }

    with ui.card().classes("ads-target-selector w-full"):

        ui.label(label("title")).classes(
            "ads-target-selector-title"
        )

        ui.label(label("help")).classes(
            "ads-target-selector-help"
        )

        object_select = ui.select(
            options=options,
            label=label("choose"),
            with_input=True,
            clearable=True,
        ).props("outlined dense").classes("w-full")

        selected_info = ui.label("").classes(
            "ads-target-selected-info"
        )

        with ui.expansion(
            label("advanced"),
            icon="tune",
            value=False,
        ).classes("w-full") as advanced:

            name = ui.input(
                label=label("name"),
                value="",
            ).props("outlined dense").classes("w-full")

            with ui.element("div").classes(
                "ads-target-coordinate-grid"
            ):

                ra = ui.number(
                    label=label("ra"),
                    value=None,
                    min=0,
                    max=24,
                    step=0.0001,
                ).props("outlined dense").classes("w-full")

                dec = ui.number(
                    label=label("dec"),
                    value=None,
                    min=-90,
                    max=90,
                    step=0.0001,
                ).props("outlined dense").classes("w-full")

            ui.label(label("range")).classes(
                "ads-target-selector-help"
            )

        def update_target(event) -> None:
            key = event.value

            if not key or key not in TARGETS:
                name.value = ""
                ra.value = None
                dec.value = None
                selected_info.set_text("")
                return

            entry = TARGETS[key]

            name.value = options[key]
            ra.value = entry["ra"]
            dec.value = entry["dec"]

            selected_info.set_text(
                label("ready") + ": " + options[key]
            )

        object_select.on_value_change(update_target)

        def open_planner(route: str) -> None:

            try:
                target_name = str(name.value or "").strip()
                target_ra = float(ra.value)
                target_dec = float(dec.value)

                if not target_name:
                    raise ValueError()

                if not math.isfinite(target_ra):
                    raise ValueError()

                if not math.isfinite(target_dec):
                    raise ValueError()

                if not 0 <= target_ra < 24:
                    raise ValueError()

                if not -90 <= target_dec <= 90:
                    raise ValueError()

            except (TypeError, ValueError):
                ui.notify(
                    label("invalid"),
                    type="warning",
                )
                return

            params = {
                "name": target_name,
                "ra": target_ra,
                "dec": target_dec,
            }

            selected_id = object_select.value

            if selected_id in TARGETS:
                entry = TARGETS[selected_id]

                if (
                    target_name == options[selected_id]
                    and target_ra == entry["ra"]
                    and target_dec == entry["dec"]
                ):
                    params["id"] = selected_id

            if dwarf_uid:
                params["dwarf_uid"] = dwarf_uid

            ui.navigate.to(
                route + "?" + urlencode(params)
            )

        with ui.element("div").classes(
            "ads-target-choice-grid"
        ):

            with ui.column().classes("w-full gap-1"):

                ui.button(
                    label("regular"),
                    icon="center_focus_strong",
                    on_click=lambda: open_planner(
                        "/plan-target"
                    ),
                ).props("outline no-caps").classes(
                    "ads-target-choice w-full"
                )

                ui.label(label("regular_hint")).classes(
                    "ads-target-selector-help"
                )

            with ui.column().classes("w-full gap-1"):

                ui.button(
                    label("mosaic"),
                    icon="grid_view",
                    on_click=lambda: open_planner(
                        "/mosaic-planner"
                    ),
                ).props("outline no-caps").classes(
                    "ads-target-choice w-full"
                )

                ui.label(label("mosaic_hint")).classes(
                    "ads-target-selector-help"
                )

        ui.label(label("notice")).classes(
            "ads-target-selector-help"
        )
