"""Rebuild the difficulty and round guide from Valve's public 7023 definition files."""
from concurrent.futures import ThreadPoolExecutor
import json
import urllib.request

from encounter_sources import PROJECT, kv1, kv3, localization


REVISION = "1a22075c2b5392332161d2ba95e0580f3cff2ca6"
REPOSITORY = "https://github.com/SteamTracking/GameTracking-Dota2"
RAW = f"https://raw.githubusercontent.com/SteamTracking/GameTracking-Dota2/{REVISION}/"
SCRIPT = "game/dota/pak01_dir/scripts/dark_carnival_game_mode"
MODE = SCRIPT + ".vdata"
ENCOUNTERS = SCRIPT + "_encounters.vdata"
BOSS = "game/dota_addons/dark_carnival/scripts/npc/npc_abilities_cogliacci_boss.txt"
ENGLISH = "game/dota/pak01_dir/resource/localization/dark_carnival_game_mode_english.txt"
SCHEMA = "DumpSource2/schemas/client/CDOTADarkCarnivalGameModeDefinition.h"
ROUND_SCHEMA = "DumpSource2/schemas/client/CDOTADarkCarnivalRoundDefinition.h"
NAMES = ["小丑", "王牌小丑", "宫廷小丑", "花衣小丑", "木偶王", "疯魔"]
ENCORE = "combat_16_cogliacci_transformed"
HIDDEN = "combat_15_aghanim"
HOLDOUT = "combat_13_holdout_stadium"


def load_source(path):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(RAW + path, timeout=30) as response:
                return response.read().decode("utf-8-sig")
        except OSError:
            if attempt == 2:
                raise


def levels(mode, transform, english):
    """D1 is internal ascension 0. The first Insanity challenge is ascension 5."""
    first_insanity = mode["m_nAscensionReducedScalingStartLevel"]
    health = float(mode["m_flAscensionBonusHealthPerLevel"])
    attack = float(mode["m_flAscensionBonusDamagePerLevel"])
    factor = float(mode["m_flAscensionReducedScalingFactor"])
    hp_reduced = round(health * factor, 4)
    atk_reduced = round(attack * factor, 4)
    count_rounds = mode["m_nAscensionZeroReducedEnemyCombatRounds"]
    reduction = abs(float(mode["m_flAscensionZeroEnemyCountPct"]))
    flood = float(mode["m_flAirlockFloodSpawnInterval"])
    flood_easy = flood + float(mode["m_flAscensionZeroAirlockFloodBonusSpawnInterval"])
    threshold = mode["m_nBossEliteHealthPct"]
    assert transform == 3 and first_insanity == 5
    assert mode["m_nSouvenirEldritchStartingAscension"] == mode["m_nAugmentEldritchStartingAscension"] == 2
    text = [
        [f"前 {count_rounds} 场战斗的敌人数降低 {reduction:g}%。",
         f"开局保护期间，闸门增援间隔由 {flood:g} 秒延长到 {flood_easy:g} 秒，"
         f"暂免平常的 +{mode['m_nAirlockFloodBonusLevels']} 怪物等级；追击肉山的基础移速为 {float(mode['m_flAscensionZeroRoshanBaseMoveSpeed']):g}。"],
        ["过关后技能冷却不再刷新，圣坛无法将全队回满；进入下一个房间前分配治疗和爆发。",
         "第一幕的四个宇宙遭遇开始进入候选。小丑难度的开场减怪和闸门增援宽限结束。"],
        ["门奖与炸毛怪提供的纪念品可以携带邪异修正。商店开始为普通强化提供对应的邪异强化选项。"],
        [f"第一、第二幕的机关首领降至 {threshold}% 生命时，从该单位自己的池中获得一项随机邪异词缀。",
         "科里奥克奇进入变身后的安可战；在原房间直接续战，中间没有结算或闸门补给。"],
        ["邪异敌人的生成量翻倍，并获得更难应付的修正。提前分配清场与单点集火，给下一只邪异敌人留冷却。"],
        ["击败木偶王后开放疯魔。每次通关继续提高下次挑战难度，组队按队员中的最低进度确定可挑战层数。",
         f"从内部升阶 {first_insanity} 开始，每再进一阶，普通敌人与首领的难度加成均约增加 {hp_reduced:g} 个生命百分点和 {atk_reduced:g} 个基础攻击百分点。"],
    ]
    descriptions = [
        "首幕敌人较少，适合练习集合、闸门撤离和首领预警。",
        "第一幕增加宇宙敌人，房间间开始考验恢复和冷却管理。",
        "关卡池沿用王牌小丑，邪异强化和纪念品开始改变队伍的打法。",
        "两幕机关首领半血强化，盛大终场后进入变身安可。",
        "邪异敌人更频繁，需同时应对强词缀、场地技能和增援。",
        "五个固定难度后的无尽模式。表中数值为首次疯魔挑战，更高层使用递增公式。",
    ]
    progression = []
    for i, name in enumerate(NAMES):
        full = min(i, first_insanity - 1)
        reduced = max(0, i - first_insanity + 1)
        modifier_key = "infinite" if i == 5 else str(i)
        assert f"dota_darkcarnivalgamemode_ascensionmodifier_{modifier_key}" in english
        if i:
            progression.extend(text[i])
        output = {
            "index": i, "name": name, "intro": descriptions[i],
            "newRules": text[i], "activeRules": list(progression) if i else text[0],
            "healthBonusPct": round((full + factor * reduced) * health, 3),
            "damageBonusPct": round((full + factor * reduced) * attack, 3),
            "bossHealthBonusPct": round(factor * reduced * health, 3),
            "bossDamageBonusPct": round(factor * reduced * attack, 3),
            "lifePrice": min(mode["m_nLifePrice"] + i * mode["m_nLifePriceIncreasePerAscension"], mode["m_nLifeMaxPrice"]),
            "rolloverPct": max(mode["m_nRollOverMinPct"], 100 - i * mode["m_nRollOverPctReductionPerAscension"]),
            "cogBonusPct": min(100, int(float(mode["m_flCarnivalTicketsBonusPctPerAscensionLevel"]) * i)),
            "meleeBlockAtLevelOne": mode["m_nInnateMeleeDamageBlockAmount"],
            "meleeBlockPerHeroLevel": mode["m_nInnateMeleeDamageBlockPerLevel"] + i * mode["m_nInnateMeleeDamageBlockPerLevelPerAscension"],
        }
        yield output


def route(rooms, enc, transform):
    indices = {key: [] for key in enc}
    for i, room in enumerate(rooms):
        for key in room["m_vecEncounterNames"]:
            indices[key].append(i)
    result = {}
    for key, definition in enc.items():
        round_indices = indices[key]
        status = "hidden" if key == HIDDEN else "rotation" if round_indices else "unlisted"
        minimum = (transform if key == ENCORE else definition.get("m_nRequiredAscension", 0)) if status == "rotation" else None
        by_level = []
        for i in range(6):
            if status == "hidden":
                available, note = None, "隐藏首领房间。只有满足隐藏路线条件才可能登场，完整开启条件待核实。"
            elif status == "unlisted":
                available, note = None, "有独立配置，当前 17 个轮次的候选名单没有引用该遭遇。"
                if key == "bonus_chicken":
                    note += "战斗开箱遇到奖励鸡另有独立触发配置。"
            elif i < minimum:
                available, note = False, "需要 D" + str(minimum + 1) + " " + NAMES[minimum] + "或更高。"
            else:
                available, note = True, "列入当前难度的轮次候选。"
                if key == ENCORE:
                    note = "在盛大终场后接续同一房间，直接挑战变身科里奥克奇。"
                elif key == HOLDOUT:
                    note = "坚守敌群从本局已经遇过的种类中选取，重型敌人按定时点加入。"
                elif i == 0 and any(n in (1, 2, 3) for n in round_indices):
                    note = "本房间可出现，小丑难度前三场的敌人数额外减少 10%。"
                elif i >= transform and any(rooms[n].get("m_bBossesBecomeElite") for n in round_indices):
                    note = "机关首领半血时获得一项本体可用的随机邪异词缀。"
            by_level.append({"available": available, "note": note})
        result[key] = dict(roundIndices=round_indices, minLevel=minimum, maxLevel=None, status=status, byLevel=by_level)
    return result


def build():
    paths = [MODE, ENCOUNTERS, BOSS, ENGLISH, SCHEMA, ROUND_SCHEMA]
    with ThreadPoolExecutor(max_workers=len(paths)) as executor:
        source = dict(zip(paths, executor.map(load_source, paths)))
    mode = kv3(source[MODE])["dark_carnival_act2"]
    enc = kv3(source[ENCOUNTERS])
    rooms = mode["m_vecRounds"]
    english = localization([source[ENGLISH]])
    boss_defs = kv1(source[BOSS])
    transform = next(int(skill["AbilityValues"]["transformation_min_ascension"])
                     for skill in boss_defs.values() if isinstance(skill, dict)
                     and "transformation_min_ascension" in skill.get("AbilityValues", {}))
    assert "for each level at or above m_nAscensionReducedScalingStartLevel" in source[SCHEMA]
    assert "Bosses also receive the ascension modifier from this level, but only these reduced levels" in source[SCHEMA]
    assert "On ascension levels where Cogliacci transforms" in source[ROUND_SCHEMA]
    assert "uses the lowest difficulty" in english["dota_darkcarnivalgamemode_ascension_infinite_partydifficulty_tooltip"]
    assert "max 100%" in english["dota_darkcarnivalblessings_currencypostgame_tooltip_footer"]
    existing = {r["id"]:r for r in json.loads((PROJECT/"data/encounters.json").read_text(encoding="utf-8"))}
    assert set(existing) == set(enc)
    encounters = route(rooms, enc, transform)
    levels_data = list(levels(mode, transform, english))
    stages = []
    for i, room in enumerate(rooms):
        ids = room["m_vecEncounterNames"]
        name = existing[ids[0]]["stages"][0]
        assert all(name in existing[key]["stages"] for key in ids)
        kind = "战斗"
        if ids == ["starting_room"]:
            kind = "准备区"
        elif all(key.startswith("bonus_") for key in ids):
            kind = "小游戏"
        elif room.get("m_bBossesBecomeElite"):
            kind = "机关首领"
        elif ids == [ENCORE]:
            kind = "终场第二形态"
        elif ids == [HIDDEN]:
            kind = "隐藏首领"
        elif ids == [HOLDOUT]:
            kind = "坚守战"
        elif ids == ["combat_15_cogliacci"]:
            kind = "终场首领"
        stages.append(dict(index=i, name=name, kind=kind, encounterIds=ids,
                           bossElite=bool(room.get("m_bBossesBecomeElite")),
                           eliteTrashHealthFloor=room.get("m_flEliteTrashHealthFloor") and float(room["m_flEliteTrashHealthFloor"]),
                           continuesPreviousRoom=bool(room.get("m_bContinuesPreviousRoom")),
                           shrine=bool(room.get("m_bAirlockShrine")),
                           goldPool=room["m_nPerPlayerGoldPool"], xpPool=room["m_nPerPlayerXPPool"],
                           suppressesCombatRewards=bool(room.get("m_bNoCombatRewards")),
                           crateChickenGold=room.get("m_nCrateBonusChickenGold"), firstPlaceGold=room.get("m_nEventFirstPlaceGold")))
    reduced_from = mode["m_nAscensionReducedScalingStartLevel"]
    factor = float(mode["m_flAscensionReducedScalingFactor"])
    hp = float(mode["m_flAscensionBonusHealthPerLevel"])
    dmg = float(mode["m_flAscensionBonusDamagePerLevel"])
    sources = [{"label": label, "url": f"{REPOSITORY}/blob/{REVISION}/{path}"} for path, label in zip(paths, [
        "模式与轮次配置", "遭遇门槛", "科里奥克奇变身条件", "客户端难度说明",
        "难度与强度字段定义", "轮次字段定义"])]
    return {
        "version":7023, "build":27279890, "revision":REVISION, "sources": sources,
        "levels":levels_data,
        "scaling":{
            "healthStepPct":hp, "damageStepPct":dmg, "reducedFromAscension":reduced_from, "reducedFactor":factor,
            "insanityNote":"以首次疯魔挑战为第 1 阶（内部升阶 5）。从第 n 阶算，普通敌人生命约 +（36＋3n）%，基础攻击约 +（24＋2n）%；首领只取减幅段，生命约 +3n%，基础攻击约 +2n%。",
            "scope":"难度修正只作用于最大生命和基础攻击。怪物等级成长、技能伤害、魔抗以及邪异词缀另算。首领只享受从内部升阶 5 开始的减幅段。",
            "rolloverNote":"结转比例指上一战未领取的击杀和星级金币转入下一战的比例。生命价格为减价效果生效前的单条价格。",
            "eldritchNote":"客户端期待值按幕设定，实际遇到的邪异敌人数取决于抽取和难度规则。",
            "eldritchBaseByAct":list(map(float,mode["m_ElitesPerAct"]["m_vecExpectedElites"])),
            "eldritchGainByAct":list(map(float,mode["m_ElitesPerActPerAscensionLevel"]["m_vecExpectedElites"])),
            "bossEliteAtHpPct":mode["m_nBossEliteHealthPct"], "bossEliteFrom":transform,
            "holdoutNote":f"坚守按小丑等效数量维持 {mode['m_nHoldoutTrashAliveTarget']} 个杂兵，按本局已见的单位种类与比例折算。重型敌人在第 {'、'.join(str(int(float(x))) for x in mode['m_vecHoldoutHeavySpawnTimes'])} 秒加入，所有已见重型种类都出过后才重复。闸门增援每次分为 {mode['m_nHoldoutAirlockFloodGroups']} 组，共 {mode['m_nHoldoutAirlockFloodTrash']} 个等效杂兵，每组另抽 {mode['m_nHoldoutAirlockFloodCaptainsPerGroup']} 名已见队长。",
        },
        "rounds":stages, "encounters":encounters,
    }


def validate(data):
    levels_data = data["levels"]
    assert [d["healthBonusPct"] for d in levels_data] == [0,9,18,27,36,39]
    assert [d["damageBonusPct"] for d in levels_data] == [0,6,12,18,24,26]
    assert [d["bossHealthBonusPct"] for d in levels_data] == [0,0,0,0,0,3]
    assert [d["bossDamageBonusPct"] for d in levels_data] == [0,0,0,0,0,2]
    assert [d["lifePrice"] for d in levels_data] == [500,600,700,800,800,800]
    enc = data["encounters"]
    assert len(enc) == 53 and len(data["rounds"]) == 17
    assert all(len(x["byLevel"]) == 6 for x in enc.values())
    assert len([row for row in enc.values() if row["status"]=="unlisted"]) == 11
    assert len([row for row in enc.values() if row["minLevel"]==1]) == 4
    assert [r["available"] for r in enc[ENCORE]["byLevel"]] == [False]*3+[True]*3
    assert all(x["available"] is None for x in enc[HIDDEN]["byLevel"])
    assert [x["index"] for x in data["rounds"] if x["bossElite"]] == [4,9]


if __name__ == "__main__":
    result = build()
    validate(result)
    (PROJECT/"data/difficulty_rules.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("Verified 6 difficulty profiles, 17 rounds, 53 encounter rules.")
