"""
Unit tests for oscal_user_toolkit/settings.py.

scan_oscal_versions() was extracted out of app.py (previously
OSCALApp._scan_oscal_versions(), a private method with no widget/self
dependency at all) specifically because it's pure filesystem scanning —
these tests are the payoff for that extraction.
"""

import json
import zipfile
from pathlib import Path

from oscal_user_toolkit.component_tab import COMPONENT_TYPES
from oscal_user_toolkit.models import DEFAULT_OSCAL_VERSION
from oscal_user_toolkit.settings import scan_oscal_versions
from oscal_user_toolkit.ssp_tab import SSP_COMPONENT_TYPES


def test_scan_oscal_versions_missing_dir_returns_empty(tmp_path):
    labels, paths = scan_oscal_versions(tmp_path / "does-not-exist")
    assert labels == []
    assert paths == {}


def test_scan_oscal_versions_empty_dir_returns_empty(tmp_path):
    labels, paths = scan_oscal_versions(tmp_path)
    assert labels == []
    assert paths == {}


def test_scan_oscal_versions_ignores_non_zip_and_non_oscal_files(tmp_path):
    (tmp_path / "readme.txt").write_text("not a zip")
    (tmp_path / "oscal-1.0.0.zip").write_bytes(b"not actually a valid zip")
    labels, paths = scan_oscal_versions(tmp_path)
    assert labels == []
    assert paths == {}


def test_scan_oscal_versions_sorts_newest_first(tmp_path):
    import zipfile

    for version in ("1.1.2", "1.2.2", "1.2.0"):
        with zipfile.ZipFile(tmp_path / f"oscal-{version}.zip", "w") as zf:
            zf.writestr("marker.txt", "placeholder")

    labels, paths = scan_oscal_versions(tmp_path)

    assert labels == ["v1.2.2", "v1.2.0", "v1.1.2"]
    assert set(paths.keys()) == {"1.2.2", "1.2.0", "1.1.2"}
    assert paths["1.2.2"].name == "oscal-1.2.2.zip"


# ── OSCAL version support ─────────────────────────────────────────────────────
# These tests read the REAL bundled schema zips in oscal/, so they fail if the
# app's default version or its component-type drop-downs drift away from them.

OSCAL_DIR = Path(__file__).parent.parent / "oscal"


def _schema_type_enum(schema_file, definition):
    """Return the list of preset `type` values the bundled schema allows."""
    zip_path = OSCAL_DIR / f"oscal-{DEFAULT_OSCAL_VERSION}.zip"
    with zipfile.ZipFile(zip_path) as zf:
        schema = json.load(zf.open(f"json/schema/{schema_file}"))
    # `type` is anyOf [any string, one of these presets]; we want the presets.
    return schema["definitions"][definition]["properties"]["type"]["anyOf"][1]["enum"]


def test_default_oscal_version_has_a_bundled_schema_zip():
    labels, paths = scan_oscal_versions(OSCAL_DIR)
    assert DEFAULT_OSCAL_VERSION in paths


def test_component_type_dropdown_offers_every_schema_type():
    enum = _schema_type_enum(
        "oscal_component_schema.json",
        "oscal-component-definition-oscal-component-definition:defined-component",
    )
    assert set(enum) <= set(COMPONENT_TYPES)


def test_ssp_component_type_dropdown_offers_every_schema_type():
    enum = _schema_type_enum(
        "oscal_ssp_schema.json",
        "oscal-ssp-oscal-implementation-common:system-component",
    )
    # "this-system" is the special entry for the system itself, created by the
    # SSP builder rather than picked from the drop-down.
    assert set(enum) - {"this-system"} <= set(SSP_COMPONENT_TYPES)
