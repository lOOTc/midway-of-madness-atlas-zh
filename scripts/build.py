"""Validate cross-links and write the portable data bundle used by GitHub Pages and file://."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BATTLE_FILES = ["difficulty_rules", "captains", "combat_scaling", "spawn_waves", "room_tactics"]
NAMES = "heroes items encounters monsters events achievements stats teams".split() + BATTLE_FILES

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
    validate_battles(records, enc, monsters)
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

def validate_battles(records, encounters, monsters):
    rules, caps, combat, waves, tactics = (records[n] for n in BATTLE_FILES)
    assert set(rules["encounters"]) == set(waves["encounters"]) == set(caps["encounters"]) == encounters.keys()
    assert set(combat["units"]) == set(caps["units"]) == monsters.keys()
    skills = {s["id"] for m in monsters.values() for s in m["abilities"]}
    assert set(combat["skills"]) == skills
    assert [r["index"] for r in rules["levels"]] == list(range(6))
    assert all(len(r["byLevel"]) == 6 for r in rules["encounters"].values())
    assert rules["encounters"]["combat_16_cogliacci_transformed"]["minLevel"] == 3
    assert rules["encounters"]["combat_2_cosmic_siphon"]["minLevel"] == 1
    ids = {v["id"] for v in caps["affixes"]}
    assert all(set(t["affixIds"]) <= ids for t in caps["tiers"])
    assert all(set(u["bossAffixIds"] + u["trashAffixIds"]) <= ids for u in caps["units"].values())
    assert all(set(room["unitIds"]) <= set(encounters[key]["monsterIds"]) for key, room in tactics.items())
    combat_rooms = {k for round_ in rules["rounds"] for k in round_["encounterIds"] if k.startswith("combat_")}
    assert set(tactics) == combat_rooms
    for row in rules["rounds"]:
        assert set(row["encounterIds"]) <= encounters.keys()
    for layouts in waves["encounters"].values():
        for layout in layouts:
            assert layout["maps"]
            for counts in [layout["opening"], layout["flood"], *(w["units"] for w in layout["timed"])]:
                assert set(counts) <= monsters.keys() and all(v > 0 for v in counts.values())

if __name__ == "__main__":
    main()
