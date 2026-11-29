"""Shared "Use current location" helper - browser Geolocation API
(navigator.geolocation), not IP-based or address lookup (see
pages/settings.py's original docstring for why). Factored out here so
pages/sites.py can offer the same button instead of duplicating the JS
snippet - Sites are now the source of truth for location (user-
requested Sep 2026), so this belongs on the Sites page first and
foremost; pages/settings.py keeps its own copy of the fields for the
rare case of tweaking a single device away from its Site's value.
"""
from __future__ import annotations

import json
import logging
_logger = logging.getLogger(__name__)
from typing import Optional

from nicegui import ui

from components.i18n import t

# DWARFIUM_GEOLOCATION_FALLBACK_V1
_GEOLOCATION_JS = """
return new Promise(resolve => {
  const done = value => resolve(JSON.stringify(value));
  if (!window.isSecureContext) {
    done({error: 'insecure_context', message: 'Location requires HTTPS or localhost.'});
    return;
  }
  if (!navigator.geolocation) {
    done({error: 'unsupported', message: 'Location is unavailable in this browser or webview.'});
    return;
  }
  function attempt(highAccuracy, ms, retry) {
    navigator.geolocation.getCurrentPosition(
      pos => done({lat: pos.coords.latitude, lon: pos.coords.longitude, fallback: retry}),
      err => {
        if (!retry && (err.code === 2 || err.code === 3)) {
          attempt(false, 10000, true);
          return;
        }
        done({error: err.code === 1 ? 'permission_denied' :
                     err.code === 2 ? 'position_unavailable' :
                     err.code === 3 ? 'timeout' : 'unknown',
              message: err.message || '', fallback: retry});
      },
      {timeout: ms, enableHighAccuracy: highAccuracy, maximumAge: 60000}
    );
  }
  attempt(true, 7000, false);
});
"""


async def fetch_current_location(status_label: ui.label) -> Optional[tuple[float, float]]:
    """Request browser coordinates and report errors without logging coordinates."""
    status_label.set_text(t("settings_location_fetching"))
    status_label.classes(replace="text-xs text-grey-6")
    try:
        raw = await ui.run_javascript(_GEOLOCATION_JS, timeout=22.0)
        result = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(result, dict):
            raise ValueError("Invalid browser geolocation response")
    except Exception as exc:
        _logger.warning("Browser geolocation request failed: %s: %s", type(exc).__name__, str(exc)[:150])
        status_label.set_text(t("settings_location_error", error="Location request failed; check browser location permissions."))
        status_label.classes(replace="text-xs text-red-700")
        return None

    if "error" in result:
        code = str(result["error"])
        _logger.warning("Browser geolocation failed: %s (fallback=%s)", code, bool(result.get("fallback")))
        details = {
            "insecure_context": "Location requires HTTPS or localhost.",
            "unsupported": "Location is unavailable in this browser or desktop webview.",
            "permission_denied": "Location permission denied. Check browser and Windows location settings.",
            "position_unavailable": "Location unavailable. Enter coordinates manually or select an observing Site.",
            "timeout": "Location timed out. Enter coordinates manually or select an observing Site.",
        }
        error_text = details.get(code, result.get("message") or "Location request failed")
        status_label.set_text(t("settings_location_error", error=error_text))
        status_label.classes(replace="text-xs text-red-700")
        return None

    try:
        latitude, longitude = float(result["lat"]), float(result["lon"])
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Out-of-range coordinates")
    except (KeyError, TypeError, ValueError):
        _logger.warning("Browser geolocation returned invalid coordinates (values not logged)")
        status_label.set_text(t("settings_location_error", error="Invalid location coordinates."))
        status_label.classes(replace="text-xs text-red-700")
        return None

    if result.get("fallback"):
        _logger.info("Browser geolocation succeeded using lower accuracy (coordinates not logged)")
    status_label.set_text(t("settings_location_fetched"))
    status_label.classes(replace="text-xs text-green-700")
    return latitude, longitude
