"""Validate cross-links and write the portable data bundle used by GitHub Pages and file://."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
NAMES = "heroes items encounters monsters events achievements stats teams".split()

def read(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))

def main():
    records = {name: read(name) for name in NAMES}
    maps = {}
    for name in NAMES[:6]:
        entries = records[name]
        maps[name] = {entry["id"]: entry for entry in entries}
        assert len(maps[name]) == len(entries), f"Duplicate ID in {name}"
    h, it, enc, monsters, events, ach = [maps[n] for n in NAMES[:6]]
    assert [len(h), len(enc), len(events), len(ach)] == [31, 53, 7, 28]
    for hero in h.values():
        assert list(hero["pools"]) and len(hero["pools"]) == 4 and hero["abilities"], hero["id"]
        assert {str(i) for i in range(6)} == set(hero["tiers"])
        assert all(x["grade"] in list("SABCD") and x["reason"] for x in hero["tiers"].values())
        for pool in hero["pools"].values():
            assert set(pool) <= it.keys(), hero["id"]
    antiques = {x for hero in h.values() for x in hero["pools"]["antiques"]}
    assert len(antiques) == 25 and all(it[x]["recipes"] for x in antiques)
    for item in it.values():
        assert item["description"] and item["name"], item["id"]
        for recipe in item["recipes"]:
            assert set(recipe["ingredients"]) <= it.keys(), item["id"]
            assert recipe["ingredients"] and recipe["cost"] >= 0, item["id"]
        assert set(item["heroes"]) <= h.keys()
    assert len(it["item_dc_trident"]["recipes"]) == 4
    assert any(max(Counter(r["ingredients"]).values()) > 1 for r in it["item_dc_vambrace"]["recipes"])
    for row in enc.values():
        assert set(row["monsterIds"]) <= monsters.keys()
        assert not row["eventId"] or row["eventId"] in events
    for row in monsters.values():
        assert set(row["encounterIds"]) <= enc.keys() and set(row["summonIds"]) <= monsters.keys()
    assert all(e["encounterId"] in enc for e in events.values())
    assert len([e for e in events if enc[e]["inRoundPool"]]) == 6
    for a in ach.values():
        assert set(a["monsterIds"]) <= monsters.keys() and set(a["eventIds"]) <= events.keys()
        assert set(a["itemIds"]) <= it.keys(), (a["id"],set(a["itemIds"])-it.keys())
    artwork = read("artwork")
    for kind in ("items","heroes"):
        assert set(artwork[kind]) == set(maps[kind]), f"Artwork does not match {kind}"
        for key, file in artwork[kind].items():
            assert (ROOT/file).is_file(), file
            maps[kind][key]["image"] = file
    bundle = "window.ATLAS=" + json.dumps(records, ensure_ascii=False, separators=(",", ":")) + ";\n"
    temp = DATA / "atlas.js.tmp"
    temp.write_text(bundle, encoding="utf-8")
    temp.replace(DATA / "atlas.js")
    print("Validated", ", ".join(f"{n}={len(maps[n])}" for n in maps), f", antiques={len(antiques)}.")

if __name__ == "__main__":
    main()
