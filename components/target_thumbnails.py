
"""Local astronomical reference images and attribution."""

from __future__ import annotations

import base64
import json
import sys
import re

from pathlib import Path
from functools import lru_cache


def image_directory() -> Path:

    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "assets" / "targets"

    return Path(__file__).resolve().parent.parent / "assets" / "targets"


def target_filename(target_id: str) -> str:

    return re.sub(
        r"[^a-zA-Z0-9_-]",
        "",
        target_id,
    ).lower() + ".jpg"


@lru_cache(maxsize=64)
def target_thumbnail(target_id: str) -> str | None:

    path = image_directory() / target_filename(target_id)

    if not path.is_file():
        return None

    data = base64.b64encode(
        path.read_bytes()
    ).decode("ascii")

    return "data:image/jpeg;base64," + data


@lru_cache(maxsize=1)
def all_credits() -> dict:

    path = image_directory() / "credits.json"

    if not path.is_file():
        return {}

    try:
        return json.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return {}


def target_credit(target_id: str) -> dict:

    return all_credits().get(target_id, {})
