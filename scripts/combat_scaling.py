"""Build the monster growth and ability-rank companion to monsters.json.

Source: the 7022/7023 Valve NPC definitions. Run --check for an offline
cross-reference and numeric integrity check on the published database.
"""
import argparse
import json
import re
from pathlib import Path

from encounter_build import NPC_FILES, VALUE_LABELS
from encounter_sources import NPC, REPO, SCRIPTS, kv1, kv3
from hero_items_sources import text


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "combat_scaling.json"
REV = "c0aed141f65e851d1333414ff1fda9b103ec9d7d"
TREE = "https://github.com/SteamTracking/GameTracking-Dota2/blob/" + REV + "/"
SCHEMA = TREE + "DumpSource2/schemas/client/CDOTADarkCarnivalGameModeDefinition.h"
ROUND_SCHEMA = TREE + "DumpSource2/schemas/client/CDOTADarkCarnivalRoundDefinition.h"
GAME_MODE = REPO + SCRIPTS + ".vdata"
UNIT_SOURCE = REPO + NPC + "npc_units_custom.txt"
TOOLTIPS = REPO + "dota/pak01_dir/resource/localization/dark_carnival_game_mode_english.txt"
GENERIC_ABILITIES = "dota/pak01_dir/scripts/npc/npc_abilities.txt"
MONKEY = "dota/pak01_dir/scripts/npc/heroes/npc_dota_hero_monkey_king.txt"
COGLIACCI = "dark_carnival_cogliacci_"

# Use combat-facing properties; fields for sound, camera, rendering and AI
# bookkeeping have no useful magnitude to compare in a player's ability card.
LABELS = dict(VALUE_LABELS)
for row in """
AbilityDamage|技能伤害
AbilityChannelTime|持续施法时间（秒）
AbilityManaCost|魔法消耗
AbilityChargeRestoreTime|充能恢复时间（秒）
armor_reduction_pct|护甲削减（%）
attack_time|攻击时间（秒）
base_damage|基础伤害
base_portals|基础传送门数量
beam_dps_pct|光束每秒伤害比例（%）
beam_speed|光束速度
blast_damage|冲击伤害
bleed_creep_dps|非英雄目标流血每秒伤害
bleed_health_pct|流血生命伤害比例（%）
bolt_stun_duration|弹体眩晕（秒）
bonus_magic_damage|额外魔法伤害
box_interval|投箱间隔（秒）
box_travel_time|箱子飞行时间（秒）
burn_dps|灼烧每秒伤害
burn_radius|灼烧半径
chain_frost_interval|连环霜冻间隔（秒）
clown_count|每箱小丑数量
dagger_damage|飞刀伤害
damage_reduction_pct|伤害降低（%）
darkness_dps|黑暗每秒伤害
darkness_dps_pct|黑暗每秒伤害比例（%）
expire_damage|结束时伤害
extra_wait_after_cast|普通形态施放后额外等待（秒）
fear_duration|恐惧时间（秒）
gods_strength_damage|神之力量期间伤害
gush_damage|巨浪伤害
heal_suppression_pct|治疗削减（%）
hook_damage|钩爪伤害
hook_return_speed|钩爪收回速度
hook_speed|钩爪伸出速度
icicle_damage|冰锥伤害
impact_damage|撞击伤害
impact_stun_duration|撞击眩晕（秒）
kill_threshold_pct|斩杀生命阈值（%）
knockback_height|击飞高度
linger_time|残留时间（秒）
max_health_reduction_pct|最大生命削减（%）
move_away_speed|移动光圈速度
num_crystal_hits|打碎救援水晶所需攻击次数
pass_through_damage|穿过目标伤害
phase_timeout|阶段超时（秒）
poison_duration|中毒时间（秒）
portal_health_pct|传送门生命比例（%）
portal_time|传送门时间（秒）
pulse_damage_pct|脉冲伤害比例（%）
rage_damage|狂暴期间伤害
ramp_max_damage|汲取伤害上限
ramp_step_damage|汲取伤害递增值
ramp_start_damage|汲取起始伤害
reduction_duration|削弱时间（秒）
roll_damage|滚动伤害
roll_radius|滚动半径
roll_stun_duration|滚动眩晕（秒）
scuttle_dagger_damage|行进时飞刀伤害
spear_speed|飞矛速度
spiral_projectile_damage|螺旋弹伤害
spiral_projectile_speed|螺旋弹速度
spiral_projectiles|螺旋弹数量
staff_crush_damage|法杖砸地伤害
staff_crush_stun_duration|法杖砸地眩晕（秒）
strike_damage|打击伤害
tick_damage|每跳伤害
total_portal_depth|传送门总深度
transformed_extra_wait_after_cast|变身后施放间隔修正（秒）
wave_damage|波浪伤害
wheel_damage|滚轮伤害
wheel_speed|滚轮速度
whoopee_cloud_dps|气云每秒伤害
max_spires|最多冰柱数
max_hero_attacks|英雄拆除所需攻击次数
max_creep_attacks|非英雄拆除所需攻击次数
stagger_pct_per_cc_second|每秒控制贡献打断值（%）
damage_to_interrupt|打断所需伤害
stagger_damage_pct|打断伤害比例（%）
gods_strength_cooldown|神之力量期间冷却（秒）
damage_threshold_pct_of_max|触发所需承受伤害占最大生命（%）
rage_duration|狂暴持续（秒）
rage_cooldown|狂暴期间冷却（秒）
infest_duration|寄生持续（秒）
exit_stun_duration|离体眩晕（秒）
health_threshold_pct|生命阈值（%）
chain_length|锁链长度
heal_to_stop_pct|汲取治疗终止阈值（%）
heal_pct|治疗比例（%）
transform_casts|切换形态所需施放次数
enraged_transform_casts|激怒时切换形态所需施放次数
max_madness|疯狂值上限
madness_warning_threshold|疯狂预警阈值
morph_max_duration|模仿形态最长持续（秒）
intro_duration|模仿起始阶段（秒）
cast_escalation_pct|每次施放强化（%）
cast_escalation_decay_pct|施放强化衰减（%）
respawn_box_health|复活箱基础生命
respawn_box_health_per_ascension|每次升阶复活箱增加生命
escalation_speed_pct_per_cast|每次施放速度递增（%）
escalation_damage_pct_per_cast|每次施放伤害递增（%）
escalation_speed_per_cast|每次施放移动速度递增
escalation_radius_pct_per_cast|每次施放半径调整（%）
transformed_spotlight_heal_reduction_pct|变身后聚光灯治疗削减（%）
fall_speed_escalation_per_cast_pct|每次施放下落速度递增（%）
wheels_escalation_per_cast_pct|每次施放滚轮数量调整（%）
summon_damage_multiplier|对召唤物伤害倍率
attackspeed_slow|攻击减速
movespeed_slow|移动减速
max_box_count|最多箱子数量
player_revive_enabled|复活箱启用
first_form_extra_health_pct|第一形态额外生命修正（%）
transformed_extra_health_pct|变身形态额外生命修正（%）
transformation_wheel_health_pct|转形轮盘生命比例（%）
transformation_min_ascension|变身所需内部升阶
barrier_block|魔法屏障吸收量
attack_slow_resist_pct|攻击减速抗性（%）
enraged_move_speed_pct|激怒移速加成（%）
max_move_speed|移速上限
agi_move_speed|敏捷形态移速参数
agi_armor|敏捷形态护甲参数
agi_magic_resist|敏捷形态魔抗参数
str_move_speed|力量形态移速参数
str_armor|力量形态护甲参数
str_magic_resist|力量形态魔抗参数
explosion_delay|爆炸延迟（秒）
""".strip().splitlines():
    key, label = row.split("|")
    LABELS[key] = label


def numbers(raw):
    if isinstance(raw, dict):
        raw = raw.get("value", "")
    parts = str(raw).split()
    if not parts or not all(re.fullmatch(r"-?(?:\d+(?:\.\d*)?|\.\d+)", s) for s in parts):
        return []
    vals = [float(v) for v in parts]
    return [int(v) if v.is_integer() else v for v in vals]


def merge(base, override):
    result = base.copy()
    for key, value in override.items():
        result[key] = merge(result[key], value) if isinstance(value, dict) and isinstance(result.get(key), dict) else value
    return result


def extract_skills(monsters):
    names = {a["id"]: a["name"] for m in monsters for a in m["abilities"]}
    base = kv1(text(GENERIC_ABILITIES))
    monkey = kv1(text(MONKEY))["npc_dota_hero_monkey_king"]["AbilityDefinitions"]
    overrides = kv1(text(NPC+"npc_abilities_override.txt"))
    sources, definitions, supplemental = {}, {}, {}
    for k in names:
        if k in monkey or k in base:
            definitions[k] = (monkey if k in monkey else base)[k]
            sources[k] = REPO + (MONKEY if k in monkey else GENERIC_ABILITIES)
            if k in overrides:
                definitions[k] = merge(definitions[k], overrides[k])
                supplemental[k] = REPO + NPC+"npc_abilities_override.txt"
    for f in NPC_FILES[1:]:
        path = NPC + f + ".txt"
        for key, definition in kv1(text(path)).items():
            if key in names:
                definitions[key] = definition
                sources[key] = REPO + path
    assert set(definitions) == set(names)
    result = {}
    for key, definition in definitions.items():
        special = definition.get("AbilityValues", {})
        fields = {k:v for k,v in definition.items() if k.startswith("Ability") and k in LABELS}
        fields.update(special)
        params = []
        for k,v in fields.items():
            seq = numbers(v)
            if not seq or k not in LABELS:
                continue
            if k == "duration" and seq == [-1]:
                continue
            params.append({"key":k,"label":LABELS[k],"values":seq})
        max_level = int(definition["MaxLevel"]) if "MaxLevel" in definition else None
        lengths = {len(p["values"]) for p in params if len(p["values"])>1}
        note = ""
        if lengths:
            note = "数列按技能配置档位排列。客户端参数表未给出本次战斗难度对应的档位。"
        if len(lengths)>1 or (max_level and any(v>max_level for v in lengths)):
            note = "同一技能的字段列数与等级上限不完全一致。按原表保留各字段的长度，缺列的实际取值需通过实战核对。"
        row = {"name":names[key],"maxLevel":max_level,"parameters":params,"source":sources[key],"rankNote":note}
        if key in supplemental:
            row["overrideSource"] = supplemental[key]
        result[key] = row
    return result


UNIT_FIELDS = [
    ("hp","StatusHealth","基础生命"),("armor","ArmorPhysical","基础护甲"),
    ("magicResist","MagicalResistance","基础魔法抗性（%）"),("move","MovementSpeed","基础移速"),
    ("regen","StatusHealthRegen","基础每秒生命恢复"),
    ("range","AttackRange","攻击距离"),("interval","AttackRate","基础攻击间隔（秒）")
]
GAINS = [("hp","HPGain","生命"),("attack","DamageGain","普攻伤害"),
         ("armor","ArmorGain","护甲"),("magicResist","MagicResistGain","魔抗成长值"),
         ("move","MoveSpeedGain","移速")]


def stat(key,label,v):
    return {"key":key,"label":label,"value":str(v)}


def rule(label, description, source, **fields):
    return {"label":label,"text":description,"source":source,**fields}


def entries(monsters,skills,mode,all_units):
    elite_bosses = set(mode["m_mapBossEliteTypes"])
    encounters = json.loads((ROOT/"data/encounters.json").read_text(encoding="utf-8"))
    active_encounters = {e["id"] for e in encounters if e["inRoundPool"]}
    results = {}
    for monster in monsters:
        unit_id = monster["id"]
        u = all_units[unit_id]
        abilities = [a["id"] for a in monster["abilities"]]
        is_boss = u.get("IsBossCreature") == "1"
        is_special = monster["category"] in ("特殊单位","召唤物与机关") or unit_id in {
            "npc_dota_creature_bonus_chicken","npc_dota_dark_carnival_mystery_box_landmine"}
        group = "boss" if is_boss else "special" if is_special else "enemy"
        attacks = u.get("AttackCapabilities") in {"DOTA_UNIT_CAP_MELEE_ATTACK","DOTA_UNIT_CAP_RANGED_ATTACK"}
        base = [stat(k,lbl,u[src]) for k,src,lbl in UNIT_FIELDS if src in u and (attacks or k not in ("range","interval"))]
        if attacks and "AttackDamageMin" in u:
            low,high=u["AttackDamageMin"],u.get("AttackDamageMax",u["AttackDamageMin"])
            base.append(stat("attack","基础普攻伤害",low if low==high else f"{low}–{high}"))
        creature = u.get("Creature",{})
        gains = [stat(k,lbl,creature[src]) for k,src,lbl in GAINS if src in creature and (k!="attack" or attacks)]
        notes, rules = [], []
        if group == "special":
            notes.append("特殊单位、召唤物和机关可能由施法者或事件另行赋值，缺少该单位套用通用升阶倍率的逐项依据。")
        if group == "boss" and creature.get("MagicResistGain"):
            notes.append("12 月 10 日更新提高了首领随难度成长的魔抗。表中是每个单位等级的魔抗成长参数，实战总魔抗还取决于实际单位等级。")
        projection = (group != "special" and bool(active_encounters.intersection(monster["directEncounterIds"]))
                      and unit_id not in {"npc_dota_boss_cogliacci","npc_dota_exploding_swarm_beetle"})
        if unit_id == "npc_dota_exploding_swarm_beetle":
            notes.append("自爆技能启用格数生命，爆炸延迟 1.5 秒，伤害取攻击伤害的 100%。单位无法普通攻击。")
        if unit_id in elite_bosses:
            rules.append(rule("半血获得邪异词缀","第一或第二幕首领降至 50% 生命时，从本体专属词缀池抽取一个。将关键位移、治疗留给半血之后。",ROUND_SCHEMA,minAscension=3))
        if unit_id == "npc_dota_boss_cogliacci":
            ab = COGLIACCI+"the_box_summons"
            scalars = {p["key"]:p["values"][0] for p in skills[ab]["parameters"]}
            rules += [
                rule("复活箱生命","复活箱的专用配置为基础生命加每次内部升阶的固定生命增量。倒地后请集火复活箱。",skills[ab]["source"],abilityId=ab,base=scalars["respawn_box_health"],perAscension=scalars["respawn_box_health_per_ascension"],unit="生命"),
                rule("第一形态的攻击","独轮车攻击造成物理伤害，聚光灯对幻象和召唤物造成双倍伤害。第一形态另设额外生命修正 −40%。",skills[COGLIACCI+"passive"]["source"],abilityId=COGLIACCI+"passive"),
                rule("终章结束条件","小丑、王牌小丑与宫廷小丑的常规木偶王终章止于第一形态。",skills[COGLIACCI+"passive"]["source"],maxAscension=2),
                rule("变身追加战","从花衣小丑起，击败第一形态后在原房间继续安可战。变身形态另设额外生命修正 −60%。首领会完成当前招式再转阶段，接近转阶段时仍要躲完整轮攻击。",skills[COGLIACCI+"passive"]["source"],minAscension=3,abilityId=COGLIACCI+"transformation"),
                rule("变身后的聚光灯","变身聚光灯的治疗削减配置为 50%。光圈整体移动时提前跟进，避免把回复集中在受抑制的窗口。",skills[COGLIACCI+"spotlight"]["source"],minAscension=3,abilityId=COGLIACCI+"spotlight"),
            ]
            notes.append("独轮车每次施放的速度和伤害各递增 4%，聚光灯也随施放次数调整。拖长同一场战斗会改变招式强度。")
        if unit_id == "npc_dota_cosmic_roshan":
            rules.append(rule("初始追击速度","小丑难度的肉山基础移速覆盖为 200。",GAME_MODE,maxAscension=0))
            rules.append(rule("初始追击速度","该单位基础移速配置为 285，小丑专属的 200 移速覆盖只在第一档生效。",GAME_MODE,minAscension=1))
            notes.append("基础每秒加速 2，追击 15、30、60 秒时增长倍率分别为 2、4、8 倍。60 秒后可飞行并突破移速上限。")
        detail = BOSS_RULES.get(unit_id)
        if detail:
            for ab,label,body in detail:
                rules.append(rule(label,body,skills[ab]["source"],abilityId=ab))
        results[unit_id] = dict(level=int(u["Level"]) if "Level" in u else None,base=base,growth=gains,
                                modifierGroup=group,projectionAllowed=projection,abilities=abilities,
                                notes=notes,rules=rules,source=UNIT_SOURCE)
    return results


BOSS_RULES = {
    "npc_dota_axe_automaton":[("dark_carnival_axe_automaton_culling_blade","斩杀窗口","斩杀生命阈值配置从 20% 到 25%。基础单位表保留此首领，当前主线轮次没有选入其遭遇。")],
    "npc_dota_life_stealer_automaton":[("dark_carnival_life_stealer_automaton_infest","半血寄生","自身寄生阶段的生命阈值为 50%，持续 3 秒，离体爆炸半径 450。"),
                                       ("dark_carnival_life_stealer_automaton_swipe","狂暴横扫","暴怒时横扫的伤害档位由 180–260 提高到 300–460，狂暴冷却仅 0.5 秒。转去侧面再输出。")],
    "npc_dota_tidehunter_automaton":[("dark_carnival_tidehunter_automaton_dead_in_the_water","拆锚与拉开距离","船锚需要 3 次攻击拆除，锁链长 350。先解开被锁队员，再分开躲下一波毁灭。")],
    "npc_dota_pugna_automaton":[("dark_carnival_pugna_automaton_life_drain","汲取打断门槛","打断所需伤害配置为 2,000，每秒控制贡献 10% 打断进度，汲取伤害每 0.25 秒结算。")],
    "npc_dota_lich_automaton":[("dark_carnival_lich_automaton_lich_ice_spire","冰柱数量与拆除","最多 4 根冰柱，每根按英雄攻击 4 次或非英雄攻击 8 次拆除。分配一人清柱能减少后续技能的威胁。")],
    "npc_dota_sven_automaton":[("dark_carnival_sven_automaton_cleaving_strike","神之力量改变横扫","相同技能档位下，强化横扫为普通横扫的约两倍，强化期间冷却 0.75 秒；横扫扇形 140°，半径 500。")],
    "npc_dota_morphling_automaton":[("dark_carnival_morphling_automaton_agi_adaptive_strike","激怒时的形态切换","变体打击的换形计数由普通的 2 次缩至激怒时的 1 次，留意下一轮模仿目标。"),
                                     ("dark_carnival_morphling_automaton_morph_crystal_maiden_freezing_field","冰女模仿的打断门槛","模仿极寒领域的打断伤害为 3,500，每秒控制贡献 10% 打断进度。")],
    "npc_dota_boss_aghanim":[("dark_carnival_aghanim_spell_swap","水晶救援","队友被封印时改用高频普攻拆水晶。配置从 12 次逐档升至 24 次，见该技能的逐档表。")],
}


def validate(data, monsters):
    units, skills = data["units"],data["skills"]
    assert set(units)=={m["id"] for m in monsters}
    assert set(skills)=={a["id"] for m in monsters for a in m["abilities"]}
    for u in units.values():
        assert u["modifierGroup"] in ("enemy","boss","special") and u["base"]
        assert all(r.get("abilityId") in [None,*u["abilities"]] for r in u["rules"])
    for ab in skills.values():
        assert all(p["label"] and p["values"] for p in ab["parameters"])
    assert sum(u["modifierGroup"]=="boss" for u in units.values())==9
    assert not units["npc_dota_boss_cogliacci"]["projectionAllowed"]
    assert not units["npc_dota_exploding_swarm_beetle"]["projectionAllowed"]
    assert all(s["parameters"] for s in skills.values())
    assert sum(any(r["label"]=="半血获得邪异词缀" for r in u["rules"]) for u in units.values())==6
    boxes = units["npc_dota_boss_cogliacci"]["rules"][0]
    assert boxes["base"]+5*boxes["perAscension"]==40000
    ck = {a["key"]:a["values"] for a in skills["dark_carnival_aghanim_summon_portals"]["parameters"]}
    assert len(ck["base_portals"])==6 and len(ck["portal_health_pct"])==5


def main(check):
    monsters = json.loads((ROOT/"data/monsters.json").read_text(encoding="utf-8"))
    if check:
        data = json.loads(OUT.read_text(encoding="utf-8"))
    else:
        skills = extract_skills(monsters)
        mode = next(iter(kv3(text(SCRIPTS+".vdata")).values()))
        all_units = kv1(text(NPC+"npc_units_custom.txt"))
        data = {"build":7023,"sources":{"units":UNIT_SOURCE,"mode":GAME_MODE,"schema":SCHEMA,
                                        "roundSchema":ROUND_SCHEMA,"notes":TOOLTIPS},
                "units":entries(monsters,skills,mode,all_units),"skills":skills}
    validate(data,monsters)
    if not check:
        OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(data['units'])} units, {len(data['skills'])} abilities, "
          f"{sum(len(v['parameters']) for v in data['skills'].values())} combat parameter rows")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    main(parser.parse_args().check)
