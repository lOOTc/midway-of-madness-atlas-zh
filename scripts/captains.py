"""Build captain spawn classifications and Eldritch modifiers from the 7022 snapshot."""
import json
from collections import defaultdict
from pathlib import Path

from encounter_sources import LOC, NPC, PROJECT, REPO, SCRIPTS, kv1, kv3, localization
from hero_items_sources import text


DIFFICULTIES = ["小丑", "王牌小丑", "宫廷小丑", "花衣小丑", "木偶王", "疯魔"]
MODE = SCRIPTS + ".vdata"
ENCOUNTERS = SCRIPTS + "_encounters.vdata"
MODIFIERS = SCRIPTS + "_modifiers.vdata"
UNITS = NPC + "npc_units_custom.txt"
MODE_EN = LOC + "dark_carnival_game_mode_english.txt"

# The first ten names are official Chinese strings from the installed client.
# The final ten were added in 7020. Keep their English names alongside the translations.
GUIDES = {
    "extra_strong": ("致命", "全部输出伤害提高 25%。", "前排接第一击时留好减伤，远程成员从侧后输出。"),
    "extra_fast": ("迅捷", "提高移速和施法速度，具备不可减速及无单位碰撞状态。", "提前与它拉开距离，留位移躲招；仅靠减速或用身体堵路很难保护后排。"),
    "shock": ("电击", "电波附带减速，周期性的落雷带有预警并造成短暂眩晕。", "躲电波时要同时留意脚下落点。队员适当分散，让落雷少覆盖一个人。"),
    "burning": ("燃烧的", "行动会留下持续的火池，近身还会受到灼烧光环伤害。", "沿房间边缘引开，在火池以外重新集合。近战短进短出，以免连续站在火上。"),
    "freezing": ("冻人", "冰冻效果降低移动、攻击速度与恢复，死亡时会在身边留下冰区。", "残血时让近战先后撤，留位移出冰区，再治疗或救队友。"),
    "meteoric": ("大步流星", "引导后落下陨石，对落点周围目标造成伤害与眩晕。", "观察引导起手与地面落点，横移离开半径后再恢复输出。"),
    "flicker": ("闪亮", "目标接近触发距离时可以闪烁，能力受冷却限制。", "远程输出给身后留路，等它闪现后再投入需要预判位置的技能。"),
    "bulwark": ("护身甲盾", "前方扇区的物理减伤为 75%，侧面减伤参数为 0%。", "一人正面牵制，其余物理输出绕侧后方攻击。"),
    "shell": ("外壳", "获得按最大生命计算的屏障，并能周期性触发法术反制。", "留意反制窗口，反制结束再交关键指向法术，队友同时消耗屏障。"),
    "swarm": ("虫群", "周期性在周围生成缩小的复制体，复制体有独立的属性比例和数量上限。", "给本体做标记，范围伤害兼顾复制体，避免四人各打一个目标。"),
    "disable": ("封禁", "向附近目标发射控制波。命中后施加控制并造成伤害。", "横移离开波的行进路线，队员分开站位，避免一条直线多人被控。"),
    "frenzy": ("狂热", "提供攻击速度、移动速度和吸血光环，使周围怪群的持续输出与回复增强。", "拉开带光环的本体与其余怪物，优先集火光环来源。"),
    "revival": ("复生", "死亡触发复生相关效果，带有延迟及一组骷髅参数，骷髅数量随难度提高。", "击倒后先留一次范围技能处理骷髅，观察复生窗口再转火。"),
    "decay": ("衰败", "在光环范围内持续抽取力量，配置限制了最低剩余比例，并设有力量恢复速度。", "近战轮流进出光环；前排血量下降时拉出范围，再组织下一轮集火。"),
    "glimmer": ("隐光", "周期性进入隐身，含渐隐起手时间。", "在渐隐前标记其位置，隐身阶段保留范围技能，重新显形时集中爆发。"),
    "clumsy": ("绊足", "周期性投掷束缚网，命中后缠绕并造成伤害。", "留意网的弹道，避开地面持续伤害区，给被缠住的队友留下救援空间。"),
    "explosive": ("爆裂", "攻击带范围溅射，死亡后一段延迟会产生范围爆炸。", "被攻击者与后排分开。残血时改为远程收尾，近战及时撤出死爆范围。"),
    "drunk": ("酩酊", "移动速度提高 50%，获得 40% 闪避。", "物理队注意普攻落空，给队友的法术输出留安全站位。"),
    "stone": ("石化凝视", "近距离触发朝向判定，持续面向施法者可能被石化，石化时承受额外物理伤害。", "进入凝视阶段后转身背对目标，等凝视结束再转身输出。"),
    "unstable": ("不稳定", "近距离触发引信，倒计时后产生范围爆炸和眩晕。", "有人触发引信后散开，别把爆炸带到正在引导或救人的队友身边。"),
}

# Preserve the raw engine keys in the output for verification. The display units
# here only describe what the source actually specifies.
LABELS = {
    "MODIFIER_PROPERTY_TOTALDAMAGEOUTGOING_PERCENTAGE": "全部输出伤害（%）",
    "MODIFIER_PROPERTY_MOVESPEED_BONUS_PERCENTAGE": "移动速度加成（%）",
    "MODIFIER_PROPERTY_SLOW_RESISTANCE_STACKING": "减速抗性（%）",
    "MODIFIER_PROPERTY_CASTTIME_PERCENTAGE": "施法速度参数（%）",
    "MODIFIER_PROPERTY_EVASION_CONSTANT": "闪避（%）",
    "MODIFIER_STATE_UNSLOWABLE": "不可减速", "MODIFIER_STATE_NO_UNIT_COLLISION": "无单位碰撞",
    "windup_time":"预备时间（秒）","radius":"半径","speed":"速度","damage_min":"最低伤害",
    "damage_max":"最高伤害","slow_min":"最低减速（%）","slow_max":"最高减速（%）",
    "slow_duration":"减速持续（秒）","bolt_interval":"落雷间隔（秒）","bolt_spawn_radius":"落雷生成半径",
    "bolt_radius":"落雷作用半径","bolt_telegraph_time":"落雷预警（秒）","bolt_damage":"落雷伤害",
    "bolt_stun_duration":"落雷眩晕（秒）","tree_radius":"树木作用半径","pool_duration":"火池持续（秒）",
    "damage_pct_per_second":"每秒伤害比例（%）","damage_per_level_per_second":"每等级每秒伤害",
    "tick_interval":"结算间隔（秒）","burn_linger_duration":"灼烧残留（秒）",
    "burn_movement_speed":"灼烧移速参数","movement_speed":"移速参数","aura_radius":"光环半径",
    "aura_damage_per_second":"光环每秒伤害","aura_tick_interval":"光环结算间隔（秒）",
    "movement_slow":"移动减速（%）","attack_slow":"攻击减速","restoration_reduction":"恢复削减（%）",
    "death_radius":"死亡影响半径","death_duration":"死亡区域持续（秒）",
    "death_damage_pct_per_second":"死亡区域每秒伤害比例（%）","death_tick_interval":"死亡区域结算间隔（秒）",
    "death_stun_duration":"死亡区域眩晕（秒）","cooldown":"冷却（秒）","search_radius":"寻敌半径",
    "impact_radius":"落点半径","channel_duration":"引导时间（秒）","land_time":"落地时间（秒）",
    "stun_duration":"眩晕（秒）","impact_damage_pct":"冲击伤害比例（%）","trigger_range":"触发距离",
    "blink_range":"闪烁距离","think_interval":"检查间隔（秒）","physical_damage_reduction":"正面物理减伤（%）",
    "physical_damage_reduction_side":"侧面物理减伤（%）","forward_angle":"正面角度（度）",
    "side_angle":"侧面角度（度）","barrier_max_health_pct":"屏障占最大生命（%）",
    "counterspell_interval":"法术反制间隔（秒）","counterspell_duration":"反制持续（秒）",
    "counterspell_trigger_range":"反制触发距离","model_scale_pct":"模型缩放变化（%）",
    "spawn_interval":"生成间隔（秒）","spawn_radius":"生成半径","max_copies":"复制体上限",
    "copy_stat_pct":"复制体属性比例（%）","interval":"间隔（秒）","wave_speed":"波速","wave_distance":"波行进距离",
    "wave_radius":"波作用半径","disable_duration":"控制时间（秒）","damage_pct":"伤害比例（%）",
    "attack_speed":"攻击速度","move_speed_pct":"移速比例（%）","lifesteal_pct":"吸血（%）",
    "revive_time":"复生时间（秒）","skeleton_count":"基础骷髅数","skeleton_count_per_ascension":"每档额外骷髅",
    "skeleton_base_ascension":"骷髅数起算的内部难度","skeleton_radius":"骷髅生成半径",
    "skeleton_health_pct":"骷髅生命比例（%）","skeleton_damage_pct":"骷髅伤害比例（%）",
    "strength_drain_per_second":"每秒抽取力量","min_strength_pct":"最低剩余力量（%）",
    "strength_recovery_per_second":"每秒恢复力量","invis_duration":"隐身时间（秒）",
    "fade_time":"渐隐时间（秒）","net_speed":"网投射速度","root_duration":"缠绕（秒）",
    "splash_radius":"溅射半径","splash_damage_pct":"溅射伤害比例（%）",
    "death_delay":"死亡爆炸延迟（秒）","death_damage_pct":"死亡爆炸伤害比例（%）",
    "initial_cooldown":"初始冷却（秒）","trigger_radius":"触发半径","gaze_duration":"凝视持续（秒）",
    "gaze_radius":"凝视半径","vision_cone":"朝向阈值（原始系数）","face_duration":"朝向累计（秒）",
    "stone_duration":"石化持续（秒）","bonus_physical_damage":"额外物理伤害（%）",
    "initial_delay":"初始延迟（秒）","fuse_time":"引信时间（秒）",
}


def number(value):
    val = float(value)
    return int(val) if val.is_integer() else val


def catalog(name):
    return json.loads((PROJECT/"data"/(name + ".json")).read_text(encoding="utf-8"))


def collect_affixes(modifiers, translations):
    result = []
    for key, row in modifiers.items():
        if row.get("m_eModifierType") != "ModifierTypeElite":
            continue
        suffix = key.removeprefix("elite_")
        name, description, tactic = GUIDES[suffix]
        values = [(k,number(v)) for k,v in row.get("m_mapModifierFunctions",{}).items()]
        values += [(k,"是" if v else "否") for k,v in row.get("m_mapModifierStates",{}).items()]
        values += [(v["m_sName"],number(v["m_flValue"])) for v in row.get("m_ExtraModifierParams",{}).get("m_vecValues",[])]
        result.append(dict(id=key,name=name,en=translations[row["m_sTitleLocToken"].lower()],
            minLevel=row.get("m_nEliteRequiredAscension",0),allowedOnTrash=row.get("m_bAllowedOnTrash",False),
            type=row["m_eEliteType"],description=description,tactic=tactic,
            translation="攻略译名" if row.get("m_nEliteRequiredAscension")==4 else "客户端简中",
            values=[dict(key=k,label=LABELS[k],value=v) for k,v in values]))
    return result


def collect_encounters(definitions, units, catalog_rows):
    per_unit = defaultdict(lambda: defaultdict(set))
    result = {}
    stages = {r["id"]:r["stages"] for r in catalog_rows}
    for eid, encounter in definitions.items():
        live_templates = {m.get("m_sSpawnInfoName") for m in encounter.get("m_vecMapList",[]) if m.get("m_bEnabled")}
        groups = []
        for template, setup in encounter.get("m_mapSpawnInfo",{}).items():
            if template not in live_templates:
                continue
            spawns = [("开场",0,setup.get("m_InitialSpawnDef",{}))]
            spawns += [("定时",s.get("m_nSpawnTime",0),s) for s in setup.get("m_vecSpawnDefs",[])]
            spawns.append(("撤离增援",None,setup.get("m_AirlockFloodSpawnDef",{})))
            aggregate = {}
            for phase, time, spawn in spawns:
                for group in spawn.get("m_vecEnemyGroups",[]):
                    for entry in group["m_vecEnemiesInGroup"]:
                        mid=entry["m_sEnemyName"]
                        unit=units[mid]
                        if entry.get("m_bBossUnit") or unit.get("IsBossCreature")=="1":
                            role="boss"
                        elif entry.get("m_bConsideredHero") or unit.get("ConsideredHero")=="1":
                            role="captain"
                        else:
                            role="soldier"
                        per_unit[mid][eid].add(role)
                        if role=="soldier":
                            continue
                        key=(mid,role)
                        row=aggregate.setdefault(key,dict(monsterId=mid,role=role,template=template,opening=0,timed=0,flood=0,times=[]))
                        n=group.get("m_nGroupsToSpawn",1)*entry.get("m_nEnemiesPerGroup",1)
                        row[{"开场":"opening","定时":"timed","撤离增援":"flood"}[phase]]+=n
                        if phase=="定时" and time not in row["times"]:
                            row["times"].append(time)
            groups.extend(aggregate.values())
        result[eid]=dict(captainIds=sorted({g["monsterId"] for g in groups if g["role"]=="captain"}),
            bossIds=sorted({g["monsterId"] for g in groups if g["role"]=="boss"}),groups=groups,
            stages=stages[eid],inRotation=bool(stages[eid]))
    return result, per_unit


def classify(monsters, units, spawns, mode, affixes):
    by_type={a["type"]:a["id"] for a in affixes}
    result={}
    for m in monsters:
        mid=m["id"]
        unit=units[mid]
        seen=spawns[mid]
        roles=set().union(*seen.values()) if seen else set()
        role="special"
        if "boss" in roles or unit.get("IsBossCreature")=="1":
            role="boss"
        elif roles=={"captain","soldier"}:
            role="mixed"
        elif "captain" in roles:
            role="captain"
        elif "soldier" in roles:
            role="soldier"
        elif m.get("parentId"):
            role="summon"
        kinds={"boss":("首领","首领身份按单位与遭遇标记核对，邪异词缀还取决于首领轮和单位白名单。"),
            "captain":("队长判定型","按战斗刷怪组或单位的类英雄标志归入队长类。具体的技能触发仍取决于该技能的目标条件。"),
            "mixed":("普通／队长两种刷法","同一单位有普通编队，也有遭遇脚本单独标记为类英雄的队长编队。"),
            "soldier":("普通刷怪","此单位的直接刷怪组及单位配置均未标记为首领或类英雄。"),
            "summon":("召唤物／机关","在首领或怪物机制中登场，未按常规房间的队长刷怪统计。"),
            "special":("特殊单位","启用的遭遇刷怪模板没有常规队长出场记录。")}
        label,note=kinds[role]
        elite_tags=mode["m_mapBossEliteTypes"].get(mid,{}).get("m_vecEliteTypes",[])
        boss_affixes=[by_type[t] for t in elite_tags]
        notes=[note]
        if unit.get("DarkCarnivalCannotBeElite")=="1":
            notes.append("单位有专属禁用标志，不能变为邪异敌人。")
        elif role in {"soldier","mixed"}:
            notes.append("普通杂兵形态只有明确允许施加在杂兵上的邪异词缀可供参考。")
        if boss_affixes:
            notes.append("花衣小丑或更高难度，在对应机关首领轮降至 50% 生命时从本体词缀池获得邪异效果。")
        result[mid]=dict(classification=role,label=label,notes=notes,encounterIds=sorted(seen),
            captainEncounterIds=sorted(k for k,v in seen.items() if "captain" in v),
            soldierEncounterIds=sorted(k for k,v in seen.items() if "soldier" in v),
            bossAffixIds=boss_affixes,cannotBeElite=unit.get("DarkCarnivalCannotBeElite")=="1",
            trashAffixIds=[a["id"] for a in affixes if a["allowedOnTrash"]] if role in {"soldier","mixed"} and unit.get("DarkCarnivalCannotBeElite")!="1" else [])
    return result


def generate():
    mode=next(iter(kv3(text(MODE)).values()))
    definitions=kv3(text(ENCOUNTERS))
    units=kv1(text(UNITS))
    modifiers=kv3(text(MODIFIERS))
    translations=localization([text(MODE_EN)])
    affixes=collect_affixes(modifiers,translations)
    encounters,spawns=collect_encounters(definitions,units,catalog("encounters"))
    holdout=encounters["combat_13_holdout_stadium"]
    holdout["holdoutHeavyTimes"]=[number(t) for t in mode["m_vecHoldoutHeavySpawnTimes"]]
    holdout["holdoutFloodGroups"]=mode["m_nHoldoutAirlockFloodGroups"]
    holdout["holdoutFloodCaptainsPerGroup"]=mode["m_nHoldoutAirlockFloodCaptainsPerGroup"]
    monsters=classify(catalog("monsters"),units,spawns,mode,affixes)
    tiers=[]
    base=list(map(number,mode["m_ElitesPerAct"]["m_vecExpectedElites"]))
    gain=list(map(number,mode["m_ElitesPerActPerAscensionLevel"]["m_vecExpectedElites"]))
    half=mode["m_nBossEliteHealthPct"]
    assert "50%" in translations["dota_darkcarnivalgamemode_ascensionmodifier_3"]
    assert "twice" in translations["dota_darkcarnivalgamemode_ascensionmodifier_4"]
    for level,name in enumerate(DIFFICULTIES):
        pool=[a["id"] for a in affixes if level>=a["minLevel"]]
        note=("两轮机关首领达到半血后获得本体允许的词缀。" if level>=3 else "本档没有半血机关首领邪异词缀机制。")
        if level>=4:
            note+=" 邪异敌人出现频率翻倍，并开放十种更高威胁的词缀。"
        tiers.append(dict(level=level,label=name,affixIds=pool,expectedByAct=[round(b+level*g,2) for b,g in zip(base,gain)],
            bossTrigger=half if level>=3 else None,doubleFrequency=level>=4,note=note))
    floors={str(i):number(r["m_flEliteTrashHealthFloor"]) for i,r in enumerate(mode["m_vecRounds"]) if "m_flEliteTrashHealthFloor" in r}
    rules=[
        dict(name="队长与具名邪异敌人",description="结算分别统计队长和邪异敌人的击杀数。战斗房按有效刷怪模板和单位上的类英雄标志识别队长判定型；首领优先单列。具名邪异敌人另有额外属性和特殊能力。"),
        dict(name="基础邪异加成",description=f"基础额外生命 {number(mode['m_flEliteBonusHealth'])}，每轮额外生命系数 {number(mode['m_flEliteBonusHealthPerRound'])}，模型放大 {number(mode['m_flEliteBonusModelScalePct'])}%。普通精英等级加成配置为 {mode['m_nEliteBonusCreatureLevels']}，每层难度额外等级 {mode['m_nEliteBonusCreatureLevelsPerAscensionLevel']}；杂兵精英另有 {mode['m_nEliteTrashBonusCreatureLevels']} 级加成参数。"),
        dict(name="杂兵邪异的生命下限",description="各轮仅在配置给出下限时列出。"+"、".join(f"第{k}轮 {v}" for k,v in floors.items())+"。"),
        dict(name="按幕计算的生成参考",description="三幕基础期望分别为 "+"／".join(map(str,base))+"，每个内部难度等级的系数为 "+"／".join(map(str,gain))+"。表中仅列基础值加系数，不代表单局固定数量；木偶王起的倍频另按官方难度说明标示，疯魔表取入门档。"),
        dict(name="坚守战中的队长",description="本关由场景逻辑生成敌人。重型单位在第 "+"、".join(str(t) for t in holdout["holdoutHeavyTimes"])+f" 秒生成；撤离增援配置为 {holdout['holdoutFloodGroups']} 组，每组 {holdout['holdoutFloodCaptainsPerGroup']} 名队长。队长种类未在该房间的固定刷怪表中指定。"),
        dict(name="结算与宝箱",description="邪异宝箱的配置权重为纯金币 55、属性书 15、金币加强化 15、金币加生命 15，单独强化或单独生命权重为 0。掉落强化与怪物本身携带的战斗词缀分别判定。"),
        dict(name="与装备、房间效果的区别",description="宫廷小丑起出现的邪异强化与纪念品改变玩家的养成。塔罗牌或房间规则可以改变全队、敌人数量及收益。此词缀表只列赋予敌方单位的战斗效果。"),
    ]
    return dict(version=7022,source=REPO+MODIFIERS,sources=[REPO+p for p in [MODIFIERS,MODE,ENCOUNTERS,UNITS,MODE_EN]],
        tiers=tiers,rules=rules,affixes=affixes,units=monsters,encounters=encounters,
        eliteTrashHealthFloors=floors,bossRoundIndices=[i for i,r in enumerate(mode["m_vecRounds"]) if r.get("m_bBossesBecomeElite")])


def validate(data):
    ids={a["id"] for a in data["affixes"]}
    assert len(ids)==20 and sum(a["allowedOnTrash"] for a in data["affixes"])==4
    assert [len(t["affixIds"]) for t in data["tiers"]]==[10,10,10,10,20,20]
    assert data["bossRoundIndices"]==[4,9]
    assert len(data["units"])==81 and len(data["encounters"])==53
    assert len([m for m in data["units"].values() if m["bossAffixIds"]])==6
    for uid,unit in data["units"].items():
        assert set(unit["bossAffixIds"]+unit["trashAffixIds"])<=ids
        for eid in unit["captainEncounterIds"]:
            assert uid in data["encounters"][eid]["captainIds"]
    assert data["units"]["npc_dota_exploding_swarm_beetle"]["cannotBeElite"]
    assert data["units"]["npc_dota_clown_melee_creep_medium"]["classification"]=="mixed"
    assert data["units"]["npc_dota_frog_melee_creep_medium"]["classification"]=="mixed"
    assert not data["units"]["npc_dota_boss_cogliacci"]["bossAffixIds"]
    assert "elite_burning" not in data["units"]["npc_dota_pugna_automaton"]["bossAffixIds"]


if __name__=="__main__":
    payload=generate()
    validate(payload)
    target=Path(PROJECT,"data","captains.json")
    target.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(payload["affixes"]),"affixes;",len(payload["units"]),"units;",len(payload["encounters"]),"encounters")
