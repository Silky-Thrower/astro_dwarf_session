
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

from fastapi import Request
from nicegui import ui

from components.i18n import use_language, t
from components.observatory_shell import observatory_header
from components.pwa import add_pwa_head_tags
from components.theme import apply_theme
from components.observation_planner import build_observation_planner
from components.target_selector import (
    build_target_selector,
    target_text,
)


BASE_DIR = (
    Path(sys._MEIPASS)
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent
)

ASSET = BASE_DIR / "plan_target.html"


def _read_planner():
    """Load and scope the original standalone planner."""

    source = ASSET.read_text(encoding="utf-8")

    css = source.split(
        "<style>", 1
    )[1].split("</style>", 1)[0]

    body = source.split(
        "<body>", 1
    )[1].split("</body>", 1)[0]

    markup, script = body.split("<script>", 1)
    script = script.split("</script>", 1)[0]

    # Scope the original standalone CSS.
    # Prevent its generic selectors from modifying NiceGUI.

    rules = []

    for match in re.finditer(
        r"([^{}]+)\{([^{}]*)\}",
        css,
    ):
        selectors, declarations = match.groups()

        scoped = []

        for selector in selectors.split(","):
            selector = selector.strip()

            if selector in (":root", "body"):
                scoped.append(".ads-target-planner")
            else:
                scoped.append(
                    ".ads-target-planner " + selector
                )

        rules.append(
            ", ".join(scoped)
            + " {"
            + declarations
            + "}"
        )

    return "\n".join(rules), markup, script


def register_plan_target() -> None:

    @ui.page("/plan-target")
    def plan_target_page(request: Request) -> None:

        language = use_language(
            request.query_params.get("lang")
        )

        planner_language = (
            language if language in ("en", "fr", "nl") else "en"
        )

        titles = {
            "en": "Plan targets",
            "fr": "Planifier les cibles",
            "nl": "Objecten plannen",
        }

        title = titles.get(
            language, titles["en"]
        )

        dwarf_uid = request.query_params.get(
            "dwarf_uid", ""
        )

        # Preserve all original Scope Archive parameters.
        # Only remove the explicit language override
        # when switching the application language.

        query = urlencode([
            (key, value)
            for key, value
            in request.query_params.multi_items()
            if key != "lang"
        ])

        page_url = "/plan-target"

        if query:
            page_url += "?" + query

        add_pwa_head_tags()
        apply_theme()

        ui.page_title(
            f"{title} | Dwarfium Lite"
        )

        with ui.column().classes(
            "ads-page ads-shell-page ads-target-page "
            "w-full mx-auto gap-3 p-4"
        ):
            observatory_header(
                "planning",
                dwarf_uid=dwarf_uid,
                page_url=page_url,
            )

            with ui.expansion(
                {
                    "en": "What can I photograph tonight?",
                    "nl": "Wat kan ik vannacht fotograferen?",
                    "fr": "Que puis-je photographier cette nuit ?",
                }.get(language, "What can I photograph tonight?"),
                icon="auto_awesome",
                value=not bool(
                    request.query_params.get("ra")
                    or request.query_params.get("targets")
                ),
            ).classes("ads-smart-expansion w-full"):
                build_observation_planner(
                    dwarf_uid=dwarf_uid,
                    initial_site=request.query_params.get("site", ""),
                )

            build_target_selector(
                dwarf_uid=dwarf_uid,
                current_page="target",
                query=dict(request.query_params),
            )

            has_target = bool(
                request.query_params.get("targets")
                or (
                    request.query_params.get("ra") is not None
                    and request.query_params.get("dec") is not None
                )
            )

            if not has_target:
                ui.label(
                    target_text("empty")
                ).classes("ads-target-empty")
                return

            if not ASSET.is_file():
                ui.label(
                    t("plan_target_asset_missing")
                ).classes("text-negative")
                return

            css, markup, script = _read_planner()

            ui.add_css(css)

            with ui.element("div").classes(
                "ads-target-planner w-full"
            ):
                ui.html(
                    markup,
                    sanitize=False,
                ).classes("w-full min-w-0")

        async def initialize() -> None:

            await ui.run_javascript(f"""
                (() => {{
                    const root = document.querySelector(
                        '.ads-target-planner'
                    );

                    if (!root || root.dataset.targetReady) return;

                    root.dataset.targetReady = 'true';

                    window.PT_LANG = {json.dumps(planner_language)};

                    {script}
                }})();
            """)

        ui.context.client.on_connect(initialize)
