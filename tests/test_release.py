"""Checks of the files HACS and Home Assistant rely on.

This file is the same in every ha-* repository.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import struct
from typing import Any

import pytest

ROOT = Path(__file__).parent.parent
INTEGRATION = next((ROOT / "custom_components").glob("*/manifest.json")).parent
MANIFEST = json.loads((INTEGRATION / "manifest.json").read_text("utf-8"))


def _texts(data: dict[str, Any], prefix: str = "") -> dict[str, str]:
    """Flatten a translation file to {"config.step.user.title": "..."}."""
    texts: dict[str, str] = {}
    for key, value in data.items():
        if isinstance(value, dict):
            texts.update(_texts(value, f"{prefix}{key}."))
        else:
            texts[f"{prefix}{key}"] = value
    return texts


def _translation(language: str) -> dict[str, str]:
    path = INTEGRATION / "translations" / f"{language}.json"
    return _texts(json.loads(path.read_text("utf-8")))


def test_hacs_installs_the_release_zip() -> None:
    """The file name has to match the archive built by the release workflow."""
    hacs = json.loads((ROOT / "hacs.json").read_text("utf-8"))
    assert hacs["zip_release"] is True
    assert hacs["hide_default_branch"] is True
    assert hacs["filename"] == f"{MANIFEST['domain']}.zip"


def test_manifest() -> None:
    """The manifest is complete and matches the folder name."""
    assert MANIFEST["domain"] == INTEGRATION.name
    for key in (
        "codeowners",
        "documentation",
        "integration_type",
        "iot_class",
        "issue_tracker",
        "name",
        "version",
    ):
        assert MANIFEST[key], key


def test_czech_translation_is_complete() -> None:
    """Czech has the same texts and placeholders as English."""
    english, czech = _translation("en"), _translation("cs")
    assert czech.keys() == english.keys()
    for key, text in english.items():
        assert set(re.findall(r"{\w+}", czech[key])) == set(
            re.findall(r"{\w+}", text)
        ), key


@pytest.mark.parametrize(("suffix", "size"), [("", 256), ("@2x", 512)])
def test_brand_icon_size(suffix: str, size: int) -> None:
    """Icons are square PNGs of the size Home Assistant asks for."""
    icon = INTEGRATION / "brand" / f"icon{suffix}.png"
    if suffix and not icon.is_file():
        pytest.skip("The high resolution icon is optional")
    header = icon.read_bytes()[:24]
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", header[16:24]) == (size, size)
