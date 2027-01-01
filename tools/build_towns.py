#!/usr/bin/env python3
"""Build towns/<map>.json, the small per-map town list the game reads, from maps/<map>.map.

A .map file is CRLF-delimited records. Record 14 is the list of states (countries) and record 15 the
list of burgs (towns); both are JSON arrays whose index 0 is a placeholder. A country's ``name`` on the
map is its game slug (e.g. "regio-aurelia"), which is how the game matches them.

Output shape (keys sorted, towns listed capital first then by population, largest first):

    {"map": "signyland",
     "countries": {"regio-aurelia": {"name": "Regio Aurelia",
                                      "towns": [{"name": "Princeps Aurelia", "capital": true,
                                                 "port": false, "population": 18856}]}}}

``population`` is the map's own figure for the town as a whole number of inhabitants (the map stores
thousands). Removed towns and countries, the neutral "country" 0 and placeholder "unknownia" countries
are left out. Run with no arguments to rebuild every map, or pass .map paths.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATES_RECORD, BURGS_RECORD = 14, 15
PLACEHOLDER_SLUGS = {"unknownia"}


def build(map_path: Path) -> dict:
    records = map_path.read_bytes().split(b"\r\n")
    states = json.loads(records[STATES_RECORD])
    burgs = json.loads(records[BURGS_RECORD])
    live = {}
    for state in states:
        if not isinstance(state, dict) or not state.get("i") or state.get("removed"):
            continue
        slug = (state.get("name") or "").strip()
        if slug and slug.lower() not in PLACEHOLDER_SLUGS:
            live[state["i"]] = (slug, state.get("fullName") or slug)
    countries: dict[str, dict] = {}
    for burg in burgs:
        if not isinstance(burg, dict) or burg.get("removed") or burg.get("state") not in live:
            continue
        name = (burg.get("name") or "").strip()
        if not name:
            continue
        slug, full_name = live[burg["state"]]
        entry = countries.setdefault(slug, {"name": full_name, "towns": []})
        entry["towns"].append(
            {
                "name": name,
                "capital": bool(burg.get("capital")),
                "port": bool(burg.get("port")),
                "population": round(float(burg.get("population") or 0) * 1000),
            }
        )
    for entry in countries.values():
        entry["towns"].sort(key=lambda t: (not t["capital"], -t["population"], t["name"]))
    return {"map": map_path.stem.lower(), "countries": dict(sorted(countries.items()))}


def main(argv: list[str]) -> None:
    paths = [Path(a) for a in argv] or sorted((ROOT / "maps").glob("*.map"))
    out_dir = ROOT / "towns"
    out_dir.mkdir(exist_ok=True)
    for path in paths:
        data = build(path)
        target = out_dir / f"{data['map']}.json"
        target.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8"
        )
        towns = sum(len(c["towns"]) for c in data["countries"].values())
        print(f"{target.name}: {len(data['countries'])} countries, {towns} towns")


if __name__ == "__main__":
    main(sys.argv[1:])
