#!/usr/bin/env python3
"""Validate the battery platform datasets. No third-party dependencies."""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

VERDICTS = {
    "native",
    "one_way",
    "not_compatible",
    "adapter_official",
    "adapter_third_party",
    "disputed",
}
CONFIDENCE = {"high", "medium", "low"}
CLASSES = {"compact", "mid", "high", "outdoor", "equipment"}

errors: list[str] = []


def err(where: str, message: str) -> None:
    errors.append(f"{where}: {message}")


def load(name: str) -> dict:
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        err(name, f"invalid JSON — {exc.msg} at line {exc.lineno}")
        return {}


def validate_platforms(doc: dict) -> set[str]:
    name = "platforms.json"
    items = doc.get("platforms")
    if not isinstance(items, list) or not items:
        err(name, "missing or empty 'platforms'")
        return set()

    try:
        date.fromisoformat(doc.get("last_verified", ""))
    except (ValueError, TypeError):
        err(name, "last_verified must be an ISO date")

    ids: set[str] = set()
    for i, p in enumerate(items):
        where = f"{name}[{i}] {p.get('id', '?')}"
        pid = p.get("id", "")
        if not re.fullmatch(r"[a-z0-9-]+", pid):
            err(where, f"id must be lowercase-kebab, got {pid!r}")
        if pid in ids:
            err(where, "duplicate id")
        ids.add(pid)

        for field in ("brand", "name", "nominal_volts", "rated_volts", "class",
                      "status", "confidence"):
            if field not in p:
                err(where, f"missing field {field!r}")

        if p.get("class") not in CLASSES:
            err(where, f"unexpected class {p.get('class')!r}")
        if p.get("confidence") not in CONFIDENCE:
            err(where, f"unexpected confidence {p.get('confidence')!r}")
        if p.get("status") not in {"current", "discontinued"}:
            err(where, f"unexpected status {p.get('status')!r}")

        nom, rated = p.get("nominal_volts"), p.get("rated_volts")
        for label, v in (("nominal_volts", nom), ("rated_volts", rated)):
            if not isinstance(v, (int, float)) or not 0 < v <= 120:
                err(where, f"{label} is not a plausible voltage: {v!r}")
        if isinstance(nom, (int, float)) and isinstance(rated, (int, float)) and rated > nom:
            err(where, "rated_volts cannot exceed nominal_volts")

        year = p.get("introduced")
        if year is not None and not (1990 <= year <= date.today().year):
            err(where, f"implausible 'introduced' year {year!r}")

    return ids


def validate_compatibility(doc: dict, known: set[str]) -> None:
    name = "compatibility.json"
    pairs = doc.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        err(name, "missing or empty 'pairs'")
        return

    declared = set(doc.get("verdicts", {}))
    if declared != VERDICTS:
        err(name, f"verdict glossary does not match the validator: {declared ^ VERDICTS}")

    seen: set[tuple[str, str]] = set()
    for i, pair in enumerate(pairs):
        b, t = pair.get("battery_platform"), pair.get("tool_platform")
        where = f"{name}[{i}] {b} -> {t}"

        for side, value in (("battery_platform", b), ("tool_platform", t)):
            if value not in known:
                err(where, f"{side} references unknown platform {value!r}")
        if (b, t) in seen:
            err(where, "duplicate pair")
        seen.add((b, t))
        if b == t:
            err(where, "a platform paired with itself is implied, not data")

        verdict = pair.get("verdict")
        if verdict not in VERDICTS:
            err(where, f"unexpected verdict {verdict!r}")
        if pair.get("confidence") not in CONFIDENCE:
            err(where, f"unexpected confidence {pair.get('confidence')!r}")

        if verdict == "adapter_official" and not pair.get("adapter"):
            err(where, "adapter_official requires an 'adapter' part number")
        if verdict == "disputed":
            if len(pair.get("conflicting_claims", [])) < 2:
                err(where, "disputed requires at least two conflicting_claims")
            if not pair.get("resolution_needed"):
                err(where, "disputed requires 'resolution_needed'")
            if pair.get("confidence") != "low":
                err(where, "a disputed pair cannot be high or medium confidence")

        # A one-way claim is only meaningful if the reverse is also recorded.
        if verdict == "one_way" and (t, b) not in {(p.get("battery_platform"),
                                                   p.get("tool_platform")) for p in pairs}:
            err(where, "one_way claims must also record the reverse direction")


def main() -> int:
    ids = validate_platforms(load("platforms.json"))
    validate_compatibility(load("compatibility.json"), ids)

    if errors:
        print(f"{len(errors)} problem(s) found:\n")
        for e in errors:
            print(f"  {e}")
        return 1
    print("all datasets valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
