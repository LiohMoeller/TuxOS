"""Live-session preferences, never containing account or installation data."""
import json
import os
import tempfile
from pathlib import Path
from zoneinfo import available_timezones

try:
    from .model import REGIONS, LAYOUTS, LANGUAGE_CODES
except ImportError:
    from model import REGIONS, LAYOUTS, LANGUAGE_CODES


def clean_preferences(value):
    if (not isinstance(value, dict) or type(value.get("language")) is not int
            or not 0 <= value["language"] < len(LANGUAGE_CODES)
            or value.get("region") not in REGIONS or value.get("layout") not in LAYOUTS
            or value.get("zone") not in available_timezones()):
        raise ValueError("preferences")
    return {k: value[k] for k in ("language", "region", "layout", "zone")}


def read_state(path):
    try:
        value = json.loads(path.read_text())
        prefs = clean_preferences(value)
        return dict(prefs, pending=value.get("pending") is True,
                    done=value.get("done") is True)
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def save_state(path, prefs, *, pending=False, done=False):
    value = dict(clean_preferences(prefs), pending=pending, done=done)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(value, stream)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def matches_session(locale, language_env, region, language):
    # KDE may start with no LANGUAGE override; then the locale selects translations.
    effective = (language_env.split(":")[0] or locale).split(".")[0].split("_")[0]
    return (locale == region and effective == LANGUAGE_CODES[language].split("_")[0]
            and (LANGUAGE_CODES[language] != "pt_BR" or not language_env
                 or language_env.split(":")[0] == "pt_BR"))


def welcome_start_page(stored, auto, locale, language_env):
    """Resume a confirmed switch or a manually reopened welcome."""
    if not stored:
        return 0
    current = matches_session(locale, language_env, stored["region"], stored["language"])
    if stored.get("pending"):
        return 8 if current else 1
    if not auto and stored.get("done"):
        return 8 if current else 1
    return 0
