#!/usr/bin/env python3
"""Will this battery run that tool?

    python examples/check.py dewalt-flexvolt dewalt-20v-max
    python examples/check.py craftsman-v20 dewalt-20v-max
    python examples/check.py --list
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

platforms = {p["id"]: p for p in json.loads((DATA / "platforms.json").read_text())["platforms"]}
compat_doc = json.loads((DATA / "compatibility.json").read_text())
pairs = {(p["battery_platform"], p["tool_platform"]): p for p in compat_doc["pairs"]}

VERDICT_LABEL = {
    "native": "YES — same platform",
    "one_way": "YES — in this direction only",
    "not_compatible": "NO",
    "adapter_official": "ONLY with the manufacturer's adapter",
    "adapter_third_party": "ONLY with a third-party adapter — unsupported",
    "disputed": "UNRESOLVED — sources disagree",
}


def main() -> int:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0

    if args[0] == "--list":
        for pid, p in sorted(platforms.items()):
            flag = "" if p["status"] == "current" else "  (discontinued)"
            print(f"  {pid:<26} {p['brand']} {p['name']} — {p['nominal_volts']}V{flag}")
        return 0

    if len(args) != 2:
        print("need exactly two platform ids; try --list")
        return 2

    battery, tool = args
    for side, value in (("battery", battery), ("tool", tool)):
        if value not in platforms:
            print(f"unknown {side} platform {value!r}; try --list")
            return 2

    b, t = platforms[battery], platforms[tool]
    print(f"{b['brand']} {b['name']}  battery  ->  {t['brand']} {t['name']}  tool\n")

    if battery == tool:
        print("  YES — same platform")
        return 0

    pair = pairs.get((battery, tool))
    if not pair:
        print("  NOT RECORDED")
        print("  Different platforms with no entry are almost always incompatible,")
        print("  but this dataset does not assert it. Open an issue if you know.")
        return 0

    print(f"  {VERDICT_LABEL[pair['verdict']]}   (confidence: {pair['confidence']})")
    if pair.get("adapter"):
        print(f"  adapter: {pair['adapter']}")
    if pair.get("note"):
        print(f"\n  {pair['note']}")
    for claim in pair.get("conflicting_claims", []):
        print(f"    - claim: {claim}")
    if pair.get("resolution_needed"):
        print(f"    needed: {pair['resolution_needed']}")
    if pair["verdict"] == "adapter_third_party":
        print(f"\n  {compat_doc['safety_note']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
