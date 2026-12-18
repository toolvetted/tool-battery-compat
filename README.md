# tool-battery-compat

**Machine-readable compatibility data for cordless power tool battery platforms.**

17 platforms across DeWalt, Milwaukee, Makita, Ryobi, Bosch, Craftsman, Metabo HPT,
RIDGID and Hilti. Directional compatibility between them, with a confidence level on
every claim and an explicit `disputed` verdict for the cases where published sources
contradict each other.

Plain JSON. No dependencies. Python 3.10+ only for the helper scripts.

```bash
python examples/check.py dewalt-flexvolt dewalt-20v-max
python examples/check.py craftsman-v20 dewalt-20v-max
python examples/check.py --list
```

---

## Why this exists

Battery compatibility is genuinely messy data, and almost every page about it online is
a voltage table that gets the hard parts wrong. Four things trip people up:

**The same pack is sold under two different voltages.** DeWalt's 20V MAX in North America
is the 18V XR in Europe. Identical battery, different marketing number. Matching on
voltage alone gives you the wrong answer immediately.

**Compatibility has a direction.** A DeWalt FLEXVOLT pack runs a 20V MAX tool. A 20V MAX
pack does not run a 60V tool. Most charts show one cell for the pair and lose half the
information. Here, direction is the primary key:

```
$ python examples/check.py craftsman-v20 dewalt-20v-max

Craftsman V20  battery  ->  DeWalt 20V MAX  tool

  NO   (confidence: high)

  Same parent company, same voltage rating, different physical connector.
  The most frequently assumed compatibility in the category, and it is wrong.
```

**Same owner does not mean same battery.** Craftsman V20 and DeWalt 20V MAX are both
Stanley Black & Decker, both rated 20V, and completely incompatible.

**Sources disagree and nobody admits it.** Makita's ADP10 adapter is described in some
places as letting 40V XGT tools run on two 18V LXT packs, and in others as a charging
adapter only. Rather than pick whichever reads better, that pair is marked `disputed`
with both claims recorded and a note on what would settle it.

---

## The data

| File | What it holds |
| --- | --- |
| [`data/platforms.json`](data/platforms.json) | 17 platforms: brand, platform name, the name it is sold under in other regions, nominal vs rated voltage, class, status, year introduced, confidence. |
| [`data/compatibility.json`](data/compatibility.json) | Directional pairs with a verdict, a confidence level, adapter part numbers where an official one exists, and a safety note on third-party adapters. |

### Verdicts

| Verdict | Meaning |
| --- | --- |
| `native` | Same platform. Designed to work. |
| `one_way` | Works in this direction only. The reverse is recorded separately. |
| `not_compatible` | Does not fit or does not work. No manufacturer path. |
| `adapter_official` | Works through an adapter the manufacturer sells. Carries the part number. |
| `adapter_third_party` | Aftermarket only. Unsupported, may void warranty. |
| `disputed` | Published sources contradict each other. Unresolved on purpose. |

### What the validator enforces

Not just shape — logic:

- A `one_way` claim is rejected unless the reverse direction is also recorded, because
  half a one-way claim is the bug this dataset exists to avoid
- `adapter_official` requires an actual part number
- `disputed` requires at least two conflicting claims, a note on what would resolve it,
  and `confidence: low` — you cannot be confident and disputed at once
- `rated_volts` cannot exceed `nominal_volts`
- Every compatibility pair must reference a platform that exists

---

## Using it

```python
import json, urllib.request

BASE = "https://raw.githubusercontent.com/toolvetted/tool-battery-compat/main/data"
pairs = json.load(urllib.request.urlopen(f"{BASE}/compatibility.json"))["pairs"]

lookup = {(p["battery_platform"], p["tool_platform"]): p for p in pairs}
print(lookup[("craftsman-v20", "dewalt-20v-max")]["verdict"])   # not_compatible
```

Absence of a pair is not a claim. Two different platforms with no entry are almost
certainly incompatible, but this dataset does not assert what it has not checked, and
the example script says so rather than guessing.

---

## A warning worth repeating

Third-party adapters bypass the electronic handshake between pack and tool. That
handshake is what enforces current limits and thermal cutoff. It usually survives a
gentle test and fails under a high-draw tool, which is the opposite of how people
evaluate them.

The dataset records that these adapters exist because pretending otherwise helps nobody.
It does not recommend them.

---

## Accuracy and corrections

Manufacturer documentation is the authority. Where this dataset and a manufacturer
disagree, the manufacturer is right and the entry is a bug.

Most useful contributions, in order:

1. A manufacturer citation that resolves a `disputed` pair
2. A correction with a source
3. A missing platform, with voltage and the name it is sold under in other regions
4. An official adapter part number

Run `python scripts/validate.py` before opening a pull request. CI runs it too.

## Licence

MIT. Compatibility is a matter of fact, not of authorship — use it however you like.

Maintained alongside [ToolVetted](https://toolvetted.com), independent tool reviews
and buying guides.
