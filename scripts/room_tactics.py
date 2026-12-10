"""Build per-room combat advice, checking editorial references against the shipped roster."""
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[1] / "data"

# Encounter suffix, recommended targets, target priority, positioning.
# Target order is advice. Room membership and per-difficulty access are verified separately.
ROOMS = [
    ("1_melee_clowns", "clown_melee_creep_medium clown_melee_creep",
     "先让前排接住俏皮话大王，硬核段子手围上来后用同一轮范围技能清掉。两者的单位栏均没有独立施法技能。",
     "后排向前排身后收，不要朝不同方向各拉一群。怪群围住前排时，在外圈留一条后撤路线。"),
    ("1_bubble_frogs", "dark_carnival_bubble_frog frog_melee_creep",
     "先点杀正在释放泡泡炮的两栖法师，再收近身的重装步兵。旋转泡泡一旦减速，会妨碍下一次躲弹。",
     "不要贴着法师绕圈。站在能看清两条泡泡轨迹的位置横移，让前排把步兵挡在侧面。"),
    ("1_cosmic_horrors", "dark_carnival_cosmic_jelly dark_carnival_cosmic_horror",
     "把团块投掷机拉离近战队员再击杀；它的酸液爆发会造成伤害并留下酸池。用范围伤害顺带处理宇宙恐怖。",
     "从已出现的酸池向同一侧撤，等怪群走出残留地面再接下一轮输出。"),
    ("2_ranged_clowns", "ranged_clown clown_melee_creep",
     "前排接住硬核段子手，让后排把伤害投向正在直线抛射的众包工人。",
     "被瞄准时横移，别沿弹道一直后退。其他队员从侧面输出，避免同一发贯穿队形。"),
    ("2_stun_frogs", "dark_carnival_stun_frog frog_melee_creep",
     "优先处理能使用深水触须的长鞭。让重装步兵跟着前排移动，把范围技能留在长鞭附近。",
     "看到长鞭朝队伍转身时向两侧散开。远程队员和前排错开一条线，避免一鞭同时扫过。"),
    ("2_cosmic_siphon", "dark_carnival_death_prophet dark_carnival_cosmic_horror",
     "灵魂幽灵开始吸魂连线后，队友对施法者集中伤害或控制，积累打断值。先救连线目标，再清宇宙恐怖。",
     "被吸魂者沿空地移动，其余人保留对幽灵的攻击角度。避免全队追着普通怪离开连线现场。"),
    ("3_giant_clowns", "giant_melee_clown clown_melee_creep",
     "前排把大群段子手带到滑稽小丑旁，但不要硬吃重槌。重槌落地后再贴回去集火大怪。",
     "近战分在小丑的侧面，抬槌时一起退出近身范围。远程保持间距，别堵住近战的退路。"),
    ("3_frog_shaman", "dark_carnival_frog_shaman frog_melee_creep",
     "优先集火变形蝌蚪。鱼形妖术弹命中会让一名队员暂时失去正常操作，近身横扫还会击退、减速。",
     "分开进入射程，变鱼的队友身边留一名保护位。近战不在蝌蚪抬手时同时贴过去。"),
    ("3_cosmic_impale", "dark_carnival_nyx_assassin dark_carnival_zealot_mound",
     "穿刺圣甲虫施放召唤后先打可攻击的虫蛹，限制后续小虫；没有虫蛹时回头集火本体。",
     "接近虫蛹时斜向走，先让开圣甲虫正面的穿刺方向，再停下来连续普攻。"),
    ("3_cosmic_tentacle_valley", "dark_carnival_tendril_of_beyond dark_carnival_cosmic_jelly",
     "先清威胁走位路线的彼岸触须，再从远处击杀团块投掷机。触须猛击的落点会眩晕，酸池则会持续封路。",
     "不要把残血团块留在预定退路上。横向绕开猛击落点，选一侧干净地面连续推进。"),
    ("4_pugna_automaton", "pugna_automaton pugna_nether_ward",
     "幽冥守卫能协助首领回复和换位，留一人拆守卫。有人被生命汲取时，其他人先集火首领积累打断值。",
     "四人从不同方向接近，避开连续幽冥爆轰。首领换位后先确认本体与守卫的新位置，再交高伤技能。"),
    ("4_tidehunter_automaton", "tidehunter_automaton",
     "抛锚限制队友移动时先攻击船锚解链，避免目标在原地接毁灭。其余窗口从侧面输出本体。",
     "巨浪会减甲，后排不要站在前排正后方。观察仰泳穿场路线，留一条横向撤离通道。"),
    ("4_life_stealer_automaton", "life_stealer_automaton",
     "按狂暴与寄生窗口分段输出。生命降到约 50% 和 30% 时留位移应对两次寄生，宿主离体时有范围爆炸。",
     "平时站在横扫的侧后方，首领狂暴时拉开扇形范围。寄生期间散开，别围着宿主等它现身。"),
    ("6_acrobat", "dark_carnival_monkey_king dark_carnival_whoopie_clown",
     "先盯住会在树间换位的小丑猴。乾坤之跃落地后集中火力，同时留意气袋小丑喷射留下的减速气云。",
     "不要同时穿过气云回头追猴。树上有敌人准备跳下时，往没有气云的一侧分开，留意落点及后续棒击。"),
    ("6_submerge", "dark_carnival_submerge_frog dark_carnival_bubble_frog",
     "泥潜蛙消失时队伍转打两栖法师。追踪地下移动路线，现身的范围眩晕结束后再转火泥潜蛙。",
     "后排持续走侧线，避开泡泡炮旋转方向；泥潜蛙经过的减速区域会让下一次落点更难躲。"),
    ("6_splitting_horrors", "dark_carnival_splitting_horror_large dark_carnival_splitting_horror_medium dark_carnival_cosmic_jelly",
     "先约定击杀哪只大恐怖，再用范围伤害清分裂体。被邪异之握牵住的人报位置，其他人集中对付连线来源。",
     "把分裂点留在队伍正面，避开团块投掷机的酸池。近战向外拉而非追着分裂体踩进池子。"),
    ("7_pie_catapults", "pie_catapult clown_melee_creep_medium",
     "先拆投挞机以停止持续投掷。俏皮话大王等近战敌人交给前排牵走，留出后排攻击器械的角度。",
     "被馅饼瞄准时横向走出落点，不沿着队友的输出位置移动。减速后先保持移动，再重新站定。"),
    ("7_broodmother", "dark_carnival_broodmother dark_carnival_broodmother_egg",
     "蛛卵出现先分一人清卵；织丝者掳走队友时全队转向本体，伤害和控制可帮助打断拖拽。",
     "别在蛛网中背对本体追幼蛛。留中距离输出看守卵区，前排把本体带离被泡泡炮覆盖的路线。"),
    ("7_cosmic_ogre_seals", "dark_carnival_undead_ogre_seal dark_carnival_cosmic_horror",
     "优先处理连续腹部扑打的腐烂怪。它落地后还会继续跳，等连扑路径清楚再投入需要站定的技能。",
     "连续横移离开落点，不沿它的前进方向后退。另一名队员把宇宙恐怖带去侧面，免得堵住躲扑的路线。"),
    ("8_jester_archers", "jester_archer jester_jack_in_the_box",
     "优先打弓击人。小丑魔盒落地会留下减速区并唤出攻击单位，挡住撤离路线时分人清理。",
     "连发箭阵从正面穿过，先找箭线间的空隙再横移，避免从一处减速区直接走进下一波。"),
    ("8_frog_mystics", "dark_carnival_frog_mystic frog_melee_creep_medium",
     "优先处理能用嗜血术给周围敌人加盾、提攻速和移速的蛙灵术士，避免先把全队技能打进被强化的蛙群。",
     "盯住远距离抛射泡泡的落点。被蛙群追赶者绕侧边移动，让队友仍能瞄准术士。"),
    ("8_cosmic_tusks", "dark_carnival_undead_tusk dark_carnival_cosmic_horror",
     "看到翻滚幽魂蓄骨球先让开滚动路线，别为打最后一发钻到球前。等球滚过再夹击幽魂。",
     "后排站侧面，不与被追目标处在同一条走廊。留意海象飞踢的击退方向，在身后预留空地。"),
    ("9_lich_automaton", "lich_automaton",
     "把拆寒冰尖柱的任务给高攻速队员，减少直线连环霜冻的弹跳点。首领施放冰盾时，近战先让出护盾脉冲范围。",
     "冰柱与队友间保持间距。冰锥炸弹落地后仍会向外发射冰锥，横移离开第一圈后继续看外围弹道。"),
    ("9_sven_automaton", "sven_automaton",
     "被风暴之锤锁定的队员先和队友拉开间距。首领强化后的横扫和战吼环盾会覆盖近身位置，先保住远程的攻击空间。",
     "朝劈砍波侧面移动，别沿着波的方向拉距离。近战从环盾之间短暂进入，神之力量冲击时先撤。"),
    ("9_morphling_automaton", "morphling_automaton",
     "先辨认当前力量、敏捷或模仿形态。力量形态的魔抗更高，可把法术爆发留到安全且更容易生效的窗口。",
     "分散面对本体，波浪穿场和潮汐波出现时向侧面移动。进入模仿形态时，按当前复制技能调整间距。"),
    ("11_undying", "dark_carnival_undying_clown dark_carnival_undying_clown_tombstone dark_carnival_death_prophet",
     "墓碑出现就转火，压住僵尸补充后再处理腐烂小丑。灵魂幽灵施放吸魂巫术时，留一组人给连线来源打断值。",
     "清墓碑的人避开腐朽预警，其他人把僵尸拉到侧面。团块投掷机死亡后，别沿酸池绕回墓碑。"),
    ("11_giga_frog", "giga_melee_frog dark_carnival_frog_mystic dark_carnival_frog_shaman",
     "先清提供护盾和加速的蛙灵术士，再找牛蛙每次重砸后的输出窗口。有人被变鱼时，其他人留意远程巨石落点。",
     "近战看重砸，远程看投石，不要全部绕到牛蛙正后方重叠。给泥潜蛙现身和泡泡落点留间隔。"),
    ("11_primal_beast", "creature_primal_beast ranged_clown_flamethrower",
     "远程先处理正在持续喷火的吐槽大师；压轴大毛兽开始冲撞或践踏时，让被追队员拉到空地。",
     "侧移躲开直冲，践踏时边撤边打。队友被抓住后其余人远离砸地点，别把喷火路线引过来。"),
    ("12_clown_confluence", "giga_melee_clown ranged_clown_flamethrower dark_carnival_whoopie_clown",
     "先清妨碍走位的吐槽大师与气袋小丑，再打爆笑小丑。看到大怪跃击时保留位移，落地后还要防重槌。",
     "给跃击落点和旋转火线各留出侧向空间，不要退到气袋留下的减速区域或其他小丑的重槌范围。"),
    ("12_gaolers", "dark_carnival_naga_siren dark_carnival_gaoler dark_carnival_frog_mystic",
     "先处理能诱捕的海妖束缚者，让队友有机会躲开狱卒的连续震荡。遇到给敌方加盾的术士，可由远程先点掉。",
     "不要全队挤在同一扇出口。重砸之后的冲击会分段扩大，观察下一圈边缘再进场。"),
    ("12_cosmic_voids", "dark_carnival_faceless_void dark_carnival_cosmic_jelly",
     "太空时光时间漫游后先重新定位本体。逆转时空区域会拖慢多种动作，先离开区域再追击，避免在酸池边缘接战。",
     "让队友从另一侧保持火力，别全员一起穿过时间区域。团块在身边时从远处补最后一击，留出酸池空位。"),
    ("13_holdout_stadium", "",
     "这场坚守按本局已出现的种类补充敌人。进入前回想前面最危险的控制单位，指定人处理；把一轮爆发留给 60 秒和 90 秒的重型敌人。",
     "四人沿同一方向轮转，让补进来的杂兵集中到队伍一侧。前排绕开刚入场的重型，后排保持可打到它的角度。"),
    ("15_cogliacci", "boss_cogliacci cogliacci_summon_box",
     "惊喜魔盒锁住队友后转火救援；聚光灯移动时全队先跟灯，再找空当攻击本体。",
     "连环鞭打横向穿出攻击轴线。奇观之轮到来时先找相邻车轮间的空档，不朝队友的躲避路线逆行。"),
    ("16_cogliacci_transformed", "boss_cogliacci cogliacci_bounce_ball cogliacci_impalement_dagger",
     "安可战延续上一房间。弹跳球会反复落地，飞刀成波外扩；先在聚光灯内找到能持续移动的路线，再安排主要输出。",
     "移动时看下一次球落点，并从相邻飞刀的轨迹间穿过。变身聚光灯会削减治疗，队伍尽量避免同时承伤。"),
    ("15_aghanim", "boss_aghanim boss_aghanim_crystal",
     "队员被结晶时优先用高速普攻打碎水晶。传送门出现后指定一个目标集中处理，避免同时分散火力。",
     "远离长矛正面与光束扫过后的残留地面。碎晶弹幕期间沿环形弹道的空隙移动，闪现后重新确认首领的位置。"),
]


# Indices are 0-based. These are encounter-specific applications of verified difficulty changes.
LEVEL_TIPS = {
    "1_melee_clowns":[(0,0,"小丑难度首三战减怪 10%，可趁包围较松时练习聚怪；大怪接近前先确定后排退路。")],
    "1_bubble_frogs":[(0,0,"本档首三战的敌人数减少 10%，泡泡炮仍会旋转扫射，不要用前排人数判断安全方向。")],
    "3_giant_clowns":[(0,0,"此房仍处在小丑难度的前三战减怪范围内。怪群较稀时也要先躲重槌。")],
    "1_cosmic_horrors":[(1,1,"首次进入王牌小丑后才可能抽到这间首幕房，提前约好把酸池留在哪一侧。")],
    "2_cosmic_siphon":[(1,1,"此房从王牌小丑起进入轮换；过关后技能不再全刷，清完最后一个幽灵后可以留一次救援技能。")],
    "3_cosmic_impale":[(1,1,"穿刺房从王牌小丑起进入第一幕候选。留一轮快速普攻清虫蛹，避免进首领房前耗尽冷却。")],
    "3_cosmic_tentacle_valley":[(1,1,"从本档起第一幕可抽到宇宙花园。绕酸池时给下个触须落点留一条侧向出口。")],
    "4_pugna_automaton":[(3,None,"半血后可能抽到雷击、冰冻或陨石。拆守卫的人与打断汲取的人分开站，以免两项任务同时中断。")],
    "4_tidehunter_automaton":[(3,None,"半血会额外取得邪异词缀；如场地同时有词缀技能和毁灭，先帮被船锚束缚的队友解链。")],
    "4_life_stealer_automaton":[(3,None,"半血时既要处理寄生，又进入随机邪异强化阶段。保留一次团队位移或自保应对连续机制。")],
    "9_lich_automaton":[(3,None,"半血后首领还可能带雷击、燃烧、冰冻或陨石。拆冰柱的队员留意脚下预警，再回原位输出。")],
    "9_sven_automaton":[(3,None,"半血强化后重新辨认额外词缀。若词缀要求移动，被风暴之锤瞄准的人仍要绕开队友，避免多人同时被眩晕。")],
    "9_morphling_automaton":[(3,None,"进入半血后记住首领抽到的邪异词缀，再判断当下模仿形态的弹道、范围或召唤物。")],
    "6_splitting_horrors":[(4,None,"木偶王及以上的邪异敌人更常见。一旦词缀与恐怖分裂同场，先清已分裂的小怪，再击杀下一只大恐怖。")],
    "8_frog_mystics":[(4,None,"邪异敌人出现更频繁。遇到邪异敌人被嗜血术加盾时，让远程转火给盾的术士，近战避开抛射泡泡。")],
    "12_gaolers":[(4,None,"高频邪异敌人与诱捕、震荡同场时，优先保住移动空间。被网者报点，其他人不要同时去贴狱卒。")],
    "15_cogliacci":[(3,None,"花衣小丑起接续安可，无闸门补给。第一形态收尾时先聚队，保留下一形态需要的治疗与位移。")],
    "16_cogliacci_transformed":[(5,None,"疯魔开始，首领额外获得随阶数增长的生命与基础攻击修正。长时间跟灯时，治疗与保命技能分轮使用。")],
    "15_aghanim":[(5,None,"若疯魔局进入隐藏房，首领另获疯魔段的生命和基础攻击加成。把救水晶的任务留给能持续普攻的人。")],
}


def main():
    encounters = {r["id"]:r for r in json.loads((ROOT/"encounters.json").read_text(encoding="utf-8"))}
    result = {}
    for suffix, targets, priority, position in ROOMS:
        key = "combat_"+suffix
        unit_ids = ["npc_dota_"+unit for unit in targets.split()]
        assert key not in result and set(unit_ids)<=set(encounters[key]["monsterIds"]), (key,unit_ids)
        tips = []
        for minimum, maximum, text in LEVEL_TIPS.get(suffix, []):
            tip = {"minLevel":minimum,"text":text}
            if maximum is not None:
                tip["maxLevel"]=maximum
            tips.append(tip)
        result[key] = {"priority":priority,"position":position,"levelTips":tips,"unitIds":unit_ids}
    active={e["id"] for e in encounters.values() if e["inRoundPool"] and e["id"].startswith("combat_")}
    assert result.keys()==active and len(result)==35, (active-result.keys(),result.keys()-active)
    assert set(LEVEL_TIPS) <= {row[0] for row in ROOMS}
    (ROOT/"room_tactics.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Verified tactical guides for {len(result)} combat rooms.")


if __name__=="__main__":
    main()
