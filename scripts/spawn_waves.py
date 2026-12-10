"""Build per-layout spawn schedules from the pinned public encounter definitions."""
from collections import Counter, defaultdict
import json
from encounter_sources import PROJECT, REPO, SCRIPTS, get_text, kv3


def units_in(wave):
    counts = Counter()
    for group in wave.get("m_vecEnemyGroups", []):
        for enemy in group["m_vecEnemiesInGroup"]:
            counts[enemy["m_sEnemyName"]] += group["m_nGroupsToSpawn"] * enemy["m_nEnemiesPerGroup"]
    return dict(counts)


def build():
    filename = SCRIPTS + "_encounters.vdata"
    definitions = kv3(get_text(filename))
    result = {}
    for encounter_id, definition in definitions.items():
        live_maps = defaultdict(list)
        for entry in definition.get("m_vecMapList", []):
            if entry["m_bEnabled"]:
                live_maps[entry.get("m_sSpawnInfoName")].append(entry["m_sMapPieceName"])
        layouts = []
        for key, config in definition.get("m_mapSpawnInfo", {}).items():
            if key not in live_maps:
                continue
            timed = defaultdict(Counter)
            for wave in config.get("m_vecSpawnDefs", []):
                timed[wave["m_nSpawnTime"]].update(units_in(wave))
            layouts.append({
                "key": key, "maps": live_maps[key],
                "opening": units_in(config.get("m_InitialSpawnDef", {})),
                "timed": [{"sec": t, "units": dict(counts)} for t, counts in sorted(timed.items()) if counts],
                "flood": units_in(config.get("m_AirlockFloodSpawnDef", {})),
            })
        result[encounter_id] = layouts
    assert len(result) == len(definitions)
    return {"source": REPO + filename, "encounters": result}


if __name__ == "__main__":
    data = build()
    (PROJECT / "data/spawn_waves.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    print(sum(len(layouts) for layouts in data["encounters"].values()), "active-map spawn templates")
