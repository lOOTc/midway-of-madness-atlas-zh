"""Rebuild the Chinese monster, encounter, sideshow and achievement catalog for 7022.

Run python -B scripts/encounter_build.py. Set DOTA_GAME to the installation's
game directory; the original Chinese text is read through its public VPK index.
"""
import json
import re
from collections import defaultdict
from html import unescape
from encounter_sources import NPC, SCRIPTS, LOC, REPO, PROJECT, fetch, kv3, kv1, walk, localization, chinese_localizations
from encounter_notes import MECHANICS, MORPH_TACTICS, combat_fields

DIFFICULTIES = ["小丑","王牌小丑","宫廷小丑","花衣小丑","木偶王","疯魔"]
VALUE_LABELS = {
    "damage":"伤害","duration":"持续（秒）","radius":"半径","impact_radius":"打击半径","explosion_radius":"爆炸半径",
    "damage_per_second":"每秒伤害","stun_duration":"眩晕（秒）","root_duration":"定身（秒）","interval":"间隔（秒）",
    "projectile_speed":"弹道速度","speed":"速度","width":"宽度","projectile_width":"弹道宽度","range":"距离",
    "attack_damage_pct":"攻击伤害比例（%）","damage_pct":"伤害比例（%）","slow_duration":"减速（秒）",
    "damage_interval":"伤害间隔（秒）","wave_count":"波数","split_count":"分裂数量","angle":"角度",
    "jump_range":"跳跃距离","bonus_attack_speed":"攻击速度加成","explosion_damage":"爆炸伤害",
    "life_count":"生命掉落数量","attack_damage":"攻击伤害","knockback_distance":"击退距离","damage_per_drop":"每次掉落所需伤害",
    "healing_reduction":"治疗削减","knockback_duration":"击退（秒）","status_resist":"状态抗性（%）",
    "attacks_to_destroy":"摧毁所需攻击次数","web_radius":"蛛网半径","egg_count":"产卵数量","hatch_time":"孵化（秒）",
    "web_count":"蛛网数量","spiderlings_per_egg":"每枚卵孵化数","wave_interval":"波次间隔（秒）",
    "attackspeed_slow":"攻击减速","gold_per_bag":"每袋金钱","total_gold":"总金钱上限","bags_per_drop":"每次数量",
    "AbilityCooldown":"冷却（秒）","AbilityCastRange":"施法距离","AbilityCastPoint":"施法前摇（秒）",
    "AbilityDuration":"持续（秒）","health_threshold_pct":"生命阈值（%）","attack_interval":"攻击间隔（秒）",
}
FALLBACK = {
    "npc_dota_bug_melee_creep_giant":"巨型甲壳虫","npc_dota_dark_carnival_naga_siren":"海妖束缚者",
    "npc_dota_sandstinger":"沙刺蝎","npc_dota_exploding_swarm_beetle":"自爆甲虫","npc_dota_cosmic_roshan":"宇宙肉山",
    "npc_dota_toothy_toothums":"齿牙怪","npc_dota_boss_aghanim_crystal":"阿哈利姆的水晶","npc_dota_boss_aghanim_spear":"阿哈利姆的长矛",
    "npc_dota_creature_aghanim_minion":"阿哈利姆的仆从","npc_dota_cogliacci_bounce_ball":"弹跳球","npc_dota_cogliacci_impalement_dagger":"飞刀",
    "npc_dota_cogliacci_howling_mass":"哀嚎聚合体","npc_dota_dark_carnival_morphling_homing_missile":"复制的追踪导弹",
    "npc_dota_dark_carnival_morphling_aether_remnant":"复制的残阴","npc_dota_dark_carnival_morphling_venomancer_plague_ward":"复制的瘟疫守卫",
    "npc_dota_dark_carnival_morphling_mars_soldier":"复制的竞技场士兵","npc_dota_dark_carnival_mystery_box_landmine":"箱中地雷",
    "npc_dota_dark_carnival_ringmaster_box":"百戏大王的箱子","combat_12_gaolers":"狱卒围场","starting_room":"后台准备区",
    "combat_1_slime_launchers":"烂泥发射阵","combat_3_nyx_bugs":"穿刺虫群","combat_2_exploding_bugs":"自爆虫群",
    "combat_12_sandstinger":"沙刺蝎巢穴","combat_6_bug":"虫群第 6 遭遇","combat_7_bug":"虫群第 7 遭遇",
    "combat_8_bug":"虫群第 8 遭遇","combat_11_bug":"虫群第 11 遭遇",
}
FAMILY = {"Cosmic":"宇宙","Clown":"小丑","Bug":"虫群","Frog":"蛙群"}
SPECIAL_TIPS = {
    "npc_dota_boss_cogliacci":"聚光灯移动时与队友沿同一方向跟灯。轮墙出现先找缝，队友被锁箱时及时转火救人。",
    "npc_dota_boss_aghanim":"光束扫来时沿切线绕开，碎晶阶段停在两条弹道之间。出现可攻击的水晶与传送门时先辨认目标再交爆发。",
    "npc_dota_pugna_automaton":"分散站位处理守卫。首领换位后重新找它，队友被持续汲取时转火打断。",
    "npc_dota_lich_automaton":"冰柱会扩大连环霜冻的威胁范围。安排能快速普攻的队员清柱，其他人分散躲开直线冰弹。",
    "npc_dota_morphling_automaton":"注意变体打击和波浪形态交替，复制英雄技能时先辨认弹道或落点，再重新靠近。",
    "npc_dota_sven_automaton":"锤子锁定时远离队友，劈砍波横移躲避，近战避开环绕护盾后从侧面输出。",
    "npc_dota_tidehunter_automaton":"被船锚拴住时先拆锚，保留位移避开毁灭。正面水流会减甲，后排不要和前排站成一条线。",
    "npc_dota_life_stealer_automaton":"横向避开挥爪，扑击落地后利用动作间隙回击。狂暴或寄生爆炸期间拉开。",
    "npc_dota_creature_primal_beast":"侧移躲冲撞，践踏期间边撤边打。一人被抓时其余人离开砸地区。",
    "npc_dota_dark_carnival_broodmother":"优先处理未孵化的卵。队友被掳走时集中火力打断，无需全队追着小蜘蛛跑。",
    "npc_dota_dark_carnival_undying_clown":"先处理墓碑抑制僵尸，再回到本体；移动输出可同时避开腐朽。",
    "npc_dota_dark_carnival_frog_mystic":"蛙灵术士能给周围敌人加速并上盾，队伍集中攻击施法者，注意抛起的泡泡落点。",
    "npc_dota_dark_carnival_gaoler":"先走出重砸范围，再观察向外扩展的冲击。避免全队挤在同一退路。",
    "npc_dota_dark_carnival_splitting_horror_large":"预留范围伤害应对分裂；被牵引的英雄向外移动，其他人从侧面打本体。",
    "npc_dota_jester_archer":"横移穿过箭阵的空隙，避开魔盒落点的减速区。",
    "npc_dota_snail_trebuchet":"第一块石头落地后仍有后续碎石，等最后一波过后再回到原位。",
    "npc_dota_dark_carnival_undead_tusk":"骨球会越滚越大，提前向两侧散开。击退会打乱队形，留意身后是否有危险地面。",
    "npc_dota_dark_carnival_cosmic_jelly":"击杀前给近战队友留退路，爆炸过后走出残留的酸池。",
}
SUMMONS = {
    "npc_dota_boss_cogliacci":["cogliacci_box_clown","cogliacci_summon_box","cogliacci_bounce_ball","cogliacci_impalement_dagger","cogliacci_weak_man_tonic_vessel","cogliacci_howling_mass"],
    "npc_dota_boss_aghanim":["boss_aghanim_crystal","boss_aghanim_spear","creature_aghanim_minion"],
    "npc_dota_pugna_automaton":["pugna_nether_ward"],
    "npc_dota_morphling_automaton":["dark_carnival_morphling_homing_missile","dark_carnival_morphling_aether_remnant","dark_carnival_morphling_venomancer_plague_ward","dark_carnival_morphling_mars_soldier"],
    "npc_dota_sven_automaton":["dark_carnival_sven_automaton_warcry_orbit_shield"],
    "npc_dota_dark_carnival_broodmother":["dark_carnival_broodmother_egg","dark_carnival_broodmother_spiderling"],
    "npc_dota_dark_carnival_gaoler":["dark_carnival_gaoler_lamp"],
    "npc_dota_dark_carnival_nyx_assassin":["dark_carnival_zealot_scarab","dark_carnival_zealot_mound"],
    "npc_dota_dark_carnival_undying_clown":["dark_carnival_undying_clown_zombie","dark_carnival_undying_clown_tombstone"],
    "npc_dota_jester_archer":["jester_jack_in_the_box"],
}
EXTRAS = ["npc_dota_"+s for s in ["axe_automaton","cosmic_roshan","clown_melee_creep_resistant","exploding_mech_donkey",
    "exploding_mech_donkey_large","exploding_mech_donkey_giga","creature_bonus_chicken","dark_carnival_mystery_box_landmine"]]
NPC_FILES = ["npc_units_custom","npc_abilities_custom","npc_abilities_cogliacci_boss","npc_abilities_pugna_boss",
    "npc_abilities_morphling_boss","npc_abilities_event_rounds","npc_abilities_axe_automaton"]

def clean(text):
    text = re.sub(r"<br\s*/?>"," ",str(text),flags=re.I)
    return unescape(re.sub(r"<[^>]+>","",text)).strip()

def localized(dictionary,key):
    key = key.lower()
    return clean(dictionary.get(key) or dictionary.get(key+":n") or "")

def nice(key):
    return key.removeprefix("npc_dota_").removeprefix("dark_carnival_").replace("_"," ").title()

def make_catalog():
    root = SCRIPTS + ".vdata"
    enc_file = SCRIPTS + "_encounters.vdata"
    ach_file = SCRIPTS + "_achievements.vdata"
    resources = fetch([root,enc_file,ach_file]+[NPC+n+".txt" for n in NPC_FILES]+
                      [LOC+n+"_english.txt" for n in ["abilities","dark_carnival_game_mode","dota"]])
    zh = localization(chinese_localizations().values())
    en = localization([body for path,body in resources.items() if path.startswith(LOC)])
    mode = next(iter(kv3(resources[root]).values()))
    encounter_defs = kv3(resources[enc_file])
    achieve_defs = kv3(resources[ach_file])
    unit_defs = kv1(resources[NPC+"npc_units_custom.txt"])
    ability_defs = {}
    for filename in NPC_FILES[1:]:
        ability_defs.update({k:v for k,v in kv1(resources[NPC+filename+".txt"]).items() if isinstance(v,dict)})
    def name(key):
        return localized(zh,key) or FALLBACK.get(key) or localized(en,key) or nice(key)
    def english(key):
        return localized(en,key) or nice(key)

    def ability(key,unit_id=None,immune=False):
        token = "DOTA_Tooltip_ability_" + key
        d = ability_defs.get(key,{})
        numbers = {k:v for k,v in d.items() if k.startswith("Ability") and isinstance(v,str)}
        numbers.update({k:v.get("value", "") if isinstance(v,dict) else v for k,v in d.get("AbilityValues",{}).items()})
        note = MECHANICS.get(key,("",""))
        morph=key.split("_automaton_morph_",1)[1] if "_automaton_morph_" in key else None
        morph_name="变形："+MORPH_TACTICS[morph][0] if morph in MORPH_TACTICS else ""
        title = localized(zh,token) or note[0] or morph_name or localized(en,token) or nice(key)
        description = localized(zh,token+"_Description") or note[1]
        if description and re.search(r"%\w+%",description) and not d and note[1]:
            description=note[1]
        if not description:
            description = localized(en,token+"_Description")
        if not description and morph in MORPH_TACTICS:
            duration=numbers.get("morph_max_duration")
            description = "元素模仿机变形施展"+MORPH_TACTICS[morph][0]+"。"+(f"该形态最长持续 {duration} 秒。" if duration else "")
        if not description:
            raise ValueError(f"Missing skill description {key} / {title}")
        def resolve(match):
            k = match.group(1)
            value = numbers.get(k,numbers.get(k.lower(),""))
            return str(value).strip().replace(" "," / ") if value != "" else "〔"+VALUE_LABELS.get(k,k)+"〕"
        description = re.sub(r"%([A-Za-z0-9_]+)%",resolve,description).replace("%%","%")
        vals = [{"label":label,"value":str(numbers[k]).strip().replace(" "," / ")}
                for k,label in VALUE_LABELS.items() if k in numbers and numbers[k] != ""]
        details=combat_fields(key,d,numbers,unit_id,immune,description) if unit_id else {}
        return dict(id=key,name=title,en=localized(en,token) or nice(key),description=description,values=vals,**details)

    stages = defaultdict(list)
    round_names = mode["m_vecRoundNameLocTokens"]
    for index,row in enumerate(mode["m_vecRounds"]):
        stage = "后台" if index == 0 else name(round_names[index-1]) if index <= len(round_names) else "隐藏首领"
        for k in row.get("m_vecEncounterNames",[]):
            stages[k].append(stage)
    encounter_units = {}
    direct_at = defaultdict(set)
    encounter_at = defaultdict(set)
    for k,row in encounter_defs.items():
        direct = list(dict.fromkeys(x["m_sEnemyName"] for x in walk(row) if "m_sEnemyName" in x))
        if k == "bonus_chicken":
            direct.append("npc_dota_creature_bonus_chicken")
        if k == "bonus_mystery_box":
            direct.append("npc_dota_dark_carnival_mystery_box_landmine")
        encounter_units[k] = list(direct)
        for unit in direct:
            direct_at[unit].add(k)
            for sub in SUMMONS.get(unit,[]):
                if "npc_dota_"+sub not in encounter_units[k]:
                    encounter_units[k].append("npc_dota_"+sub)
        for unit in encounter_units[k]:
            encounter_at[unit].add(k)
    summons_of = {"npc_dota_"+s:k for k,ss in SUMMONS.items() for s in ss}
    monsters = []
    for k in sorted(set(encounter_at) | set(EXTRAS)):
        unit = unit_defs[k]
        ids = [v for x,v in unit.items() if re.fullmatch(r"Ability\d+",x) and v and v != "no_health_bar"]
        if k == "npc_dota_morphling_automaton":
            ids += [a for a in ability_defs if a.startswith("dark_carnival_morphling_automaton_morph_")]
        if k == "npc_dota_boss_cogliacci":
            ids.append("dark_carnival_cogliacci_weak_man_tonic")
        skills = [ability(i,k,"absolute_no_cc" in ids) for i in dict.fromkeys(ids)]
        origin = summons_of.get(k)
        if k == "npc_dota_boss_aghanim":
            category = "隐藏首领"
        elif k == "npc_dota_boss_cogliacci":
            category = "最终首领"
        elif unit.get("IsBossCreature") == "1":
            category = "机关首领"
        elif origin:
            category = "召唤物与机关"
        elif k in EXTRAS:
            category = "特殊单位"
        elif skills:
            category = "特殊敌人"
        else:
            category = "基础敌人"
        attack_type = {"DOTA_UNIT_CAP_MELEE_ATTACK":"近战","DOTA_UNIT_CAP_RANGED_ATTACK":"远程","DOTA_UNIT_CAP_NO_ATTACK":"无普通攻击"}.get(unit.get("AttackCapabilities"),"")
        if origin:
            intro = f"由{name(origin)}的遭遇机制产生。"
        elif k == "npc_dota_creature_bonus_chicken":
            intro = "受击会抖落金袋，移动速度逐渐提高。"
        elif not encounter_at[k]:
            intro = "活动客户端有独立单位配置，常规轮次刷怪表未指定登场地点。"
        elif not any(stages[e] for e in encounter_at[k]):
            intro = "收录于备用遭遇配置，常规轮次表未列出该遭遇。"
        else:
            intro = "可在"+"、".join(name(e) for e in sorted(encounter_at[k]) if stages[e])+"中遇到。"
        signature = [s for s in skills if s["id"]!="absolute_no_cc"]
        tip = SPECIAL_TIPS.get(k) or (signature[0]["description"] if signature else
              "先随队处理场上能控制或远程输出的敌人，范围伤害覆盖这些近战单位。" if attack_type=="近战" else
              "与队伍保持可支援的距离，处理场上召唤源并及时观察新出现的单位。")
        stats = {n:unit[a] for a,n in [("StatusHealth","基础生命"),("ArmorPhysical","基础护甲"),("MagicalResistance","基础魔抗（%）"),
                ("MovementSpeed","基础移速")] if a in unit}
        if attack_type:
            stats["攻击方式"] = attack_type
        if attack_type and attack_type!="无普通攻击" and "AttackDamageMin" in unit:
            stats["基础攻击"] = unit["AttackDamageMin"]+"–"+unit.get("AttackDamageMax",unit["AttackDamageMin"])
        core_name = name(k)
        if k=="npc_dota_boss_cogliacci":
            core_name = "科里奥克奇 · 木偶王"
        extra_strategy={
            "npc_dota_boss_cogliacci":["D1–D3 先处理常态轮墙、挥鞭与聚光灯。变身的最低难度配置为 D4 花衣小丑；其安可房间延续上一房间。",
                "聚光灯基础半径按档位为 305 / 290 / 275 / 260 / 245 / 230，变身后的聚光灯还会削减 50% 治疗。留机动技能跟灯。",
                "出现关箱复活提示时，队友先转火救援箱。高难度后续车轮更密，治疗与爆发分轮使用。"],
            "npc_dota_boss_aghanim":["队友被结晶时，官方提示要求打碎水晶才能复活；水晶所需命中数按六档为 12 / 14 / 17 / 19 / 22 / 24，可分配高攻速队员救人。",
                "场上多门同时出现时集中打一个，保持光束和碎晶环弹的退路；长矛出手时横移。此房间属于隐藏战，抵达与击败分别计成就。"],
            "npc_dota_life_stealer_automaton":["狂暴条的伤害阈值配置为自身最大生命的 35%，触发后狂暴 6 秒。躲开加速的横扫，避免堵住队友的撤退方向。",
                "生命阈值 50% 与 30% 分别对应两种寄生。基础时长分别为 3 秒和 4 秒，两者离体爆炸半径均为 450。"],
            "npc_dota_morphling_automaton":["敏捷形态有 10 护甲和 25% 魔抗，力量形态为 15 护甲和 50% 魔抗，这是形态配置值。形态改变后再决定是否交魔法爆发。",
                "复制技能各有独立登场时间与时长；按下列变形招式查对应走位。"],
            "npc_dota_pugna_automaton":["汲取每 0.25 秒结算一次，标注的伤害打断阈值为 2000，控制每秒对应 10% 失衡。被抓后及时转火。",
                "守卫仍在时首领可能换位；一人负责拆守卫，其余人保留伤害打断下一轮连线。"],
            "npc_dota_lich_automaton":["冰柱会追人并为直线连环霜冻提供弹跳点，先分开清柱；即将凝视的延迟为 4 秒，牵引阶段持续 2 秒。"],
        }.get(k,[])
        monsters.append(dict(id=k,name=core_name,en=english(k),category=category,summary=intro,tip=tip,
            strategy=[tip]+extra_strategy,encounterIds=sorted(encounter_at[k]),directEncounterIds=sorted(direct_at[k]),parentId=origin,
            summonIds=["npc_dota_"+s for s in SUMMONS.get(k,[])],abilities=skills,stats=stats,
            source=REPO+NPC+"npc_units_custom.txt",basis="配置基础值，实战会随难度、等级和增益变化。"))
    m_index = {m["id"]:m for m in monsters}
    events = build_events(encounter_defs,stages,name,english,ability,REPO+NPC+"npc_abilities_event_rounds.txt")
    chicken = next(x for x in events if x["id"]=="bonus_chicken")
    crate_gold = [r["m_nCrateBonusChickenGold"] for r in mode["m_vecRounds"] if "m_nCrateBonusChickenGold" in r]
    chicken["rules"].append(f"另一种遇法是在战斗轮次开箱遇见奖励鸡，该机制持续 {float(mode['m_flCrateBonusChickenDuration']):g} 秒。独立奖励场的配置时限则为 30 秒。")
    chicken["scoring"].append(f"箱子奖励鸡有独立的轮次奖池：首个战斗轮为 {crate_gold[0]} 金，终场轮为 {crate_gold[-1]} 金。刷出概率的单位未公开。")
    chicken["additionalSources"]=[REPO+root]
    events_by_id = {x["id"]:x for x in events}
    encounters = []
    for k,d in encounter_defs.items():
        category = "常规战斗"
        if k in events_by_id:
            category = events_by_id[k]["category"]
        elif not stages[k]:
            category = "备用遭遇"
        elif k == "starting_room":
            category = "准备区"
        elif k == "combat_13_holdout_stadium":
            category = "坚守战"
        elif "aghanim" in k:
            category = "隐藏首领"
        elif "cogliacci" in k:
            category = "最终首领"
        elif "automaton" in k:
            category = "机关首领"
        duration = d.get("m_nDuration")
        if duration and duration >= 9999:
            duration = None
        mons = encounter_units[k]
        if k in events_by_id:
            summary,tip = (events_by_id[k][x] for x in ("summary","tip"))
        elif mons:
            active = [m_index[u] for u in mons if k in direct_at[u]]
            summary = "主要敌人："+"、".join(m["name"] for m in active)+"。"
            special = next((m for m in active if "首领" in m["category"]), None) or next((m for m in active if any(s["id"]!="absolute_no_cc" for s in m["abilities"])),active[0])
            tip = special["tip"]
        elif k == "combat_13_holdout_stadium":
            summary = "在竞技场抵挡持续刷新的敌人。配置时限为 120 秒，重型敌人的刷新时间为 60 秒和 90 秒。"
            tip = "与队伍沿同一方向移动，把持续范围伤害放在怪物汇集处，留技能给两波重型单位。"
        else:
            summary = "起始后台，队伍在进入第一场战斗前做准备。"
            tip = "离开前确认四人的分工和第一场战斗的集合位置。"
        encounters.append(dict(id=k,name=name(k),en=english(k),category=category,summary=summary,tip=tip,
             monsterIds=mons,duration=duration,gameId=d["m_unEncounterID"],stages=stages[k],inRoundPool=bool(stages[k]),
             family=FAMILY.get(d.get("m_sEncounterType"),""),eventId=k if k in events_by_id else None,
             minAscension=d.get("m_nRequiredAscension",3 if k=="combat_16_cogliacci_transformed" else None),
             source=REPO+enc_file))
    achievements=build_achievements(achieve_defs,zh,en,REPO+ach_file)
    rubick=next(n for n in mode["m_vecScheduledAirlockEventNPCs"] if n["m_sEventNPCName"].endswith("_rubick"))
    assert rubick["m_bRequiresHiddenRound"] and rubick["m_bReturnVisit"]
    hidden_note=(f"拉比克的后台排程要求 D{rubick['m_nMinAscensionLevel']+1} 并已满足隐藏关条件；"
                f"配置在第 {rubick['m_vecRounds'][0]} 轮作 {float(rubick['m_flSpawnChance']):g}% 出现判定，回访间隔为 {rubick['m_nReturnVisitRoundDelay']} 轮。"
                "触发隐藏关条件的完整操作顺序仍待实战复核。")
    m_index["npc_dota_boss_aghanim"]["strategy"].append(hidden_note)
    m_index["npc_dota_boss_aghanim"]["additionalSources"]=[REPO+root,REPO+NPC+"npc_abilities_event_rounds.txt"]
    hidden_encounter=next(e for e in encounters if e["id"]=="combat_15_aghanim")
    hidden_encounter["tip"]+=" "+hidden_note
    hidden_encounter["additionalSources"]=[REPO+root]
    for ach in achievements:
        if ach["id"] in ("reach_aghanim","beat_aghanim"):
            ach["tip"]+=" "+hidden_note
            ach["additionalSources"]=[REPO+root]
    return dict(encounters=encounters,monsters=monsters,events=events,achievements=achievements)


def build_events(defs,stages,name,english,ability,source):
    # Scores are the event ability's base awards, before any scoreboard bonuses.
    event_rules = [
      ("unicycle_race","UnicycleRace",["unicycle_race_summon_unicycle","unicycle_race_speed_boost","unicycle_race_slow_down","unicycle_race_bananas"],
        ["沿赛道完成整圈，途中可拾取金币。碰香蕉会打滑，撞树也会损失速度。","高速时转向较慢，进弯前可以减速。"],
        ["每枚金币 10 金。","每完成一圈 200 金。"],"先认清弯道再加速，直线路段连吃金币。为一枚弯外金币掉头通常会损失整圈时间。"),
      ("tight_rope","TightRope",["dark_carnival_tight_rope_jump","dark_carnival_tight_rope_shield"],
        ["在相邻钢索间跳跃，兼顾飞刀轨迹、金币与落脚点。","有 3 次尝试，剩余尝试次数是结算项目。"],
        ["每枚金币 40 金。","结算另统计剩余尝试次数。"],"跳跃落点在相邻钢索上；前后夹击时把战盾留给无法避开的飞刀。"),
      ("rolling_globe","RollingGlobe",["dark_carnival_rolling_globe_mad_dash"],
        ["利用滚球接住掉落的金币，避开炸弹。球有惯性，阵风会改变运动轨迹。","冲刺期间方向锁定，结束后有喘息时间。"],
        ["每枚金币 30 金。"],"在场地中部预判金币落点，阵风来时提前向内侧调整，避免被推下边缘。"),
      ("player_battle","PlayerBattle",[],
        ["玩家相互交战直到倒计时结束。","结算记录伤害与金钱，最后存活者可触发独立成就。"],
        ["游戏以每造成 100 点伤害为一个计分项目。","金钱结算包含领取金钱与第一名奖励。"],"想刷存活成就时，保留保命技能应对最后一人；刷伤害时抓住对手技能空档再追击。"),
      ("hero_cannonball","HeroCannonball",["dark_carnival_hero_cannonball_fire"],
        ["调整朝向，用发射技能把自己打向移动靶。","普通靶和金靶加分，红靶扣分。"],
        ["普通靶 +4 分，金靶 +25 分，红靶 −10 分。","每分基础换算 10 金。"],"先看目标的移动方向，提前量瞄金靶；红靶即将切入射线时等其经过再发射。"),
      ("mystery_box","MysteryBox",["dark_carnival_mystery_box_open"],
        ["观察最初展示的内容，随后跟踪移动的箱子。","每人可打开 3 个箱子，箱内也可能藏有地雷。"],
        ["大金币 500 金，小金币 150 金。","每名玩家有 3 次开箱机会。"],"开局只追一两个确定有大金币的箱子，队员分别记住不同位置，洗牌结束再报点。"),
      ("chicken","",["dark_carnival_bonus_chicken"],["持续攻击咯咯鸡使其掉落金袋，掉落后及时捡取。","奖励鸡不会死亡，每掉一个金袋移动就会更快。"],
        ["两个技能档的掉落阈值分别为 200 / 400 伤害，每次掉落 3 袋。","每袋 20 / 40 金，本事件技能表内总上限为 2500 / 4000 金。"],
        "安排一人沿鸡的移动方向捡袋，其余人持续输出。该独立配置未列入两轮常规杂耍的候选名单。"),
    ]
    result=[]
    for short,prefix,keys,rules,scoring,tip in event_rules:
        key="bonus_"+short
        description = name("darkcarnival_event_"+prefix+"_objective") if prefix else "追赶不会死亡的奖励鸡，靠造成伤害获取金袋。"
        if stages[key]:
            scoring=scoring+["杂耍结算的收集金钱会发给所有队员；如出现第一名奖励，并列时分摊该奖励。"]
        teamwork={
          "unicycle_race":"队员可分跑赛道内外侧，避免争抢同一串金币或撞在一起。",
          "tight_rope":"队员走相邻绳索，领先者报飞刀方向，给后方留出换绳落点。",
          "rolling_globe":"分别负责不同的落币区，给转向和刹球留出余地，不要为了同一枚金币互相碰撞。",
          "player_battle":"这是玩家间对战；需要最后存活成就的队员应优先保证存活，其他人仍可通过输出累计结算金钱。",
          "hero_cannonball":"不同炮位分别追踪不同金靶，避免两人同时瞄准一个将被打掉的靶。",
          "mystery_box":"四人分别报自己盯住的箱子，先开已确认的金币箱，再处理未确定的位置。",
        }.get(short)
        if teamwork:
            tip+=" "+teamwork
        result.append(dict(id=key,name=name(key),en=english(key),category="幕间小游戏" if stages[key] else "奖励事件",
          summary=description,tip=tip,encounterId=key,rules=rules,scoring=scoring,abilities=[ability(x) for x in keys],
          duration=defs[key]["m_nDuration"],stages=stages[key],source=source,
          additionalSources=[REPO+LOC+"dark_carnival_game_mode_english.txt"]))
    return result


def build_achievements(defs,zh,en,source):
    corrected = {
        "beat_ascension_5":"在疯魔难度下击败科里奥克奇",
        "reach_aghanim":"抵达巅峰法师阿哈利姆",
        "beat_aghanim":"击败巅峰法师阿哈利姆",
        "beat_ascension_3_all_heroes":"使用每一名英雄在木偶王或更高难度下击败科里奥克奇",
        "discover_all_antiques":"打造 22 种不同的古董",
        "win_with_all_souvenirs":"收集每种纪念品，持有该纪念品的对局至少击败第一位首领",
        "big_top_brawl_last_standing":"在马戏团大乱斗中存活到最后",
    }
    tips={
        "play_the_mode":"完成一局后检查模式的成就面板。",
        "reach_aghanim":"记录抵达阿哈利姆房间的对局；抵达与击败是两个成就。",
        "beat_aghanim":"预留位移与持续输出给最后的水晶、长矛和光束阶段。",
        "beat_ascension_3_all_heroes":"在车队档案按英雄勾选木偶王或疯魔通关，以免漏刷。更低难度的胜场不会满足此门槛。",
        "discover_an_antique":"在英雄物品池里选定一件古董，按配方收集组件和卷轴。",
        "discover_all_antiques":"成就配置列出 26 个可计数物品 ID，完成其中 22 种即可。同一件重复合成不会增加种类。",
        "win_with_all_souvenirs":"优先选择尚未登记的纪念品，并让该局至少通过第一位首领。",
        "beat_ascension_3_no_lives":"从宫廷小丑难度起，整局避免购买生命，最后击败科里奥克奇。",
        "million_damage":"统计取自单局获胜记录。确保达到伤害门槛的那一局也击败了科里奥克奇。",
        "three_stars_all_rooms":"每间房结算都检查星数，并在同一局击败最终首领。",
        "ability_level_8":"把升级集中在同一项基础技能或终极技能上。",
        "big_top_brawl_last_standing":"在第二次杂耍遇到大乱斗时，保留位移或防御技能争取成为最后存活者。",
        "egg_keeper_double_or_nothing":"在后台遇到蛋叔时参与翻倍或零蛋，记录获胜结果。",
        "kill_10000_enemies":"模式按累计击杀数记录，可跨局完成。",
        "heal_1000000":"模式按累计治疗量记录，可跨局完成。",
        "earn_1000000_gold":"模式按累计获得金钱记录，可跨局完成。",
        "unlock_a_hero":"在英雄解锁界面使用活动资源解锁一名英雄。",
        "unlock_all_heroes":"把尚处于锁定状态的英雄列作下次解锁目标。",
        "all_achievements":"优先核对全英雄、古董、纪念品以及隐藏首领条目。",
    }
    result=[]
    for key,d in defs.items():
        tag=d["m_sLocDescription"].lstrip("#").lower()
        req=d["m_vecRequirements"][0]
        title=corrected.get(key) or localized(zh,tag)
        assert title
        minimum=req.get("m_nMinAscension")
        kind=req["m_eType"].split("_")[-1]
        category="难度通关" if minimum is not None or key.endswith("aghanim") else "收集与养成" if (
            "Collection" in kind or key.startswith(("upgrade","unlock","discover","ability_level"))) else "战斗挑战"
        if key in ("big_top_brawl_last_standing","egg_keeper_double_or_nothing"):
            category="事件挑战"
        if key in ("all_achievements","play_the_mode"):
            category="里程碑"
        conditions=[title]
        if minimum is not None:
            conditions.append(f"配置最低难度为 D{minimum+1} {DIFFICULTIES[minimum]}。")
        if d.get("m_bRequiresAct2Chapter2",False):
            conditions.append("此成就属于第二幕第二章解锁的内容。")
        if key=="million_damage":
            conditions.append("伤害与击败首领必须发生在同一局。")
        tip=tips.get(key)
        if not tip and key.startswith("upgrade_points"):
            tip="在升级点数界面检查累计点数，达到目标后领取进度。"
        if not tip and minimum is not None:
            tip=f"选择 D{minimum+1} {DIFFICULTIES[minimum]}完成最终首领战，在结算界面检查通关进度。"
        assert tip, key
        event_ids=["bonus_player_battle"] if key=="big_top_brawl_last_standing" else []
        monster_ids=["npc_dota_boss_aghanim"] if key.endswith("aghanim") else ["npc_dota_boss_cogliacci"] if (
            minimum is not None or key in ("million_damage","three_stars_all_rooms")) else []
        result.append(dict(id=key,gameId=d["m_unAchievementID"],name=title,en=localized(en,tag),
            category=category,summary=title,tip=tip,requirements=conditions,minAscension=minimum,
            chapterGate=bool(d.get("m_bRequiresAct2Chapter2",False)),target=req.get("m_nTarget"),
            wholeCollection=bool(req.get("m_bRequireWholeCollection",False)),itemIds=req.get("m_vecItemNames",[]),
            monsterIds=monster_ids,eventIds=event_ids,source=source))
    return result


def validate(all_data):
    enc,mon,evt,ach=([item["id"] for item in all_data[key]] for key in ("encounters","monsters","events","achievements"))
    assert len(enc)==53 and len(evt)==7 and len(ach)==28
    for ids in (enc,mon,evt,ach):
        assert len(ids)==len(set(ids))
    for x in all_data["encounters"]:
        assert set(x["monsterIds"])<=set(mon)
        assert not x["eventId"] or x["eventId"] in evt
    for m in all_data["monsters"]:
        assert set(m["encounterIds"])<=set(enc) and set(m["summonIds"])<=set(mon)
        for e in m["encounterIds"]:
            assert m["id"] in next(i["monsterIds"] for i in all_data["encounters"] if i["id"]==e)
        for skill in m["abilities"]:
            assert all(skill.get(k) for k in ("telegraph","target","interrupt","counter"))
    for rows in all_data.values():
        for row in rows:
            assert row["name"] and row["summary"] and row["en"] and row["tip"]
            for a in row.get("abilities",[]):
                assert a["description"] and not re.search(r"%[A-Za-z_]+%",a["description"])
    goals={r["id"]:r for r in all_data["achievements"]}
    assert goals["beat_ascension_3_all_heroes"]["minAscension"]==4
    assert goals["discover_all_antiques"]["target"]==22
    assert len(goals["discover_all_antiques"]["itemIds"])==26


if __name__ == "__main__":
    data=make_catalog()
    validate(data)
    destination=PROJECT/"data"
    destination.mkdir(exist_ok=True)
    for key,rows in data.items():
        (destination/(key+".json")).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(key,len(rows))
