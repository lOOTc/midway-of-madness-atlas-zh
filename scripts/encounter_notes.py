"""Short Chinese mechanical descriptions written against the 7022 ability definitions."""

MECHANICS = {}
for line in """
absolute_no_cc|控制免疫|免疫常规控制；控制技能仍能造成的伤害应按各技能判定。
giant_clown_melee_smash|重槌|挥槌砸击身边的一片区域，命中会眩晕。
giga_clown_melee_smash|重槌|近身砸地并眩晕范围内目标。
giga_clown_jump_smash|跃击|跃向落点造成范围伤害和眩晕。
giga_frog_melee_smash|重砸|近距离范围砸击，命中会眩晕。
giga_frog_rock_throw|巨石投掷|向远处抛石，落点造成范围伤害和眩晕。
jester_arrow_barrage|连发箭阵|分波沿直线齐射，横移穿过相邻弹道之间的空隙。
jester_summon_jack_in_the_box|小丑魔盒|抛出魔盒，落地后留下减速区并召出攻击单位。
pie_catapult_pie_launch|投掷馅饼|抛物线投射至目标区，馅饼造成伤害并降低移动和攻击速度。
ranged_clown_attack|直线抛射|向前发射有宽度的弹道，横向移动可以脱离攻击线。
slime_launcher_area_ignite|燃烧泥沼|投出烂泥，在地面持续造成伤害、减速和减甲。
snail_trebuchet_rock_cluster|集束落石|先标出落区，再分批降下带眩晕的碎石。
frog_submerge|潜泥|潜入地底加速移动，经过区域会令目标减速。
frog_emerge|破土|从地下跃出，在落点范围内造成伤害与眩晕。
monkey_king_tree_dance|丛林之舞|从树间变换位置，为随后落地攻击选点。
monkey_king_primal_spring|乾坤之跃|从树上跃向地面，在落点附近造成伤害和减速。
ghost_frost_attack|霜冻攻击|普通攻击附带冰霜减速。
sandstinger_burrowstrike|掘地穿刺|沿直线钻地突进并在出土时眩晕附近目标。
sandstinger_burrow|潜沙|钻入沙中，准备从另一处出土。
sandstinger_tail_slam|尾击|延迟后连续拍击地面，落点有范围伤害与眩晕。
sandstinger_stinger|毒刺|尾刺打击附近目标并附加减速。
dark_carnival_bubble_cannon|泡泡炮|旋转发射泡泡，命中造成伤害和减速。
dark_carnival_flamethrower|喷火器|转动方向喷射，持续改变站位避开火线。
dark_carnival_frogmen_tendrils_of_the_deep|深水触须|沿直线挥出触须，有宽度和最大距离。
dark_carnival_frog_shaman_swing|横扫|扫击周身，击退并降低移动和攻击速度。
dark_carnival_frog_shaman_fish_hex|鱼形妖术|发射变形弹，将命中的英雄暂时变成鱼。
dark_carnival_frog_mystic_bubble_lob|抛射泡泡|向远处抛射泡泡，落地造成范围伤害与眩晕。
dark_carnival_frog_mystic_bloodlust|嗜血术|为附近友军提供护盾、攻速和移速加成。
dark_carnival_cosmic_jelly_acid_burst|酸液爆发|爆发时伤害并减速附近目标，随后地面酸池持续造成伤害。
dark_carnival_death_prophet_spirit_siphon|吸魂巫术|以吸魂连线持续伤害目标；集中伤害或控制可积累打断值。
dark_carnival_naga_siren_ensnare|诱捕|射出网，命中区域内的目标会被定身。
dark_carnival_nyx_assassin_impale|穿刺|朝预判的方向发出地刺，命中造成伤害和控制。
dark_carnival_nyx_assassin_summon_zealots|召唤圣甲虫|制造虫蛹并产生小虫，可攻击虫蛹限制增援。
dark_carnival_nyx_assassin_spiked_carapace|尖刺外壳|在短暂反射窗口内反伤并眩晕攻击者。
dark_carnival_tendril_of_beyond_strike|触须猛击|对选定区域打击并眩晕，提前离开落点。
dark_carnival_splitting_horror_split_large|分裂|被击败后生成多个较小的恐怖。
dark_carnival_splitting_horror_split_medium|分裂|被击败后继续分裂，把范围伤害留给小怪聚拢时。
dark_carnival_splitting_horror_eldritch_grasp|邪异之握|弹道命中后建立牵引连线，持续伤害、减速目标。
dark_carnival_gaoler_melee_smash|狱卒重砸|在挥击范围内砸地造成伤害和眩晕。
dark_carnival_gaoler_shock|震荡|分次放出冲击，半径逐段扩大。
dark_carnival_monkey_king_boundless_strike|棒击大地|朝正面挥出长棍，避免与队友沿棍的方向站成一列。
dark_carnival_broodmother_spin_web|织网|铺设蛛网提高自身在网中的机动性。
dark_carnival_broodmother_lay_eggs|产卵|布置蛛卵，经过孵化时间后生成幼蛛。
dark_carnival_broodmother_incapacitating_bite|麻痹之咬|使目标攻击有几率落空，同时提升自身移动能力。
dark_carnival_broodmother_kidnap|掳走|用丝线拖走目标并持续造成伤害；集火或控制能积累打断值。
dark_carnival_undead_ogre_seal_flop|腹部扑打|连续跳扑，在每个落点造成伤害和眩晕。
dark_carnival_undead_tusk_bone_ball|骨球|蓄势后滚动，逐渐变大的骨球会伤害并眩晕接触目标。
dark_carnival_undead_tusk_walrus_kick|海象飞踢|踢飞目标，落地后附带减速。
dark_carnival_faceless_void_time_walk|时间漫游|快速向目标位移，及时转向观察它的新位置。
dark_carnival_faceless_void_time_zone_bolt|时区弹|弹道生成持续时间区域，削弱敌人的移动、攻击、施法和转身速度。
dark_carnival_undying_clown_decay|腐朽|延迟后打击区域，偷取力量并减速。
dark_carnival_undying_clown_tombstone|墓碑|墓碑周期性为范围内目标生成追击僵尸。
dark_carnival_undying_clown_zombie_bite|僵尸撕咬|近身撕咬并回复生命，附带减速。
dark_carnival_whoopie_blast|气袋爆裂|沿前方喷射并位移，留下减速气云。
dark_carnival_swarm_beetle_explosion|甲虫自爆|延迟后对身边造成范围爆炸伤害。
dark_carnival_mecha_donkey_explosion|自爆|靠近后触发范围爆炸，拉开与队友的距离。
dark_carnival_mecha_donkey_explosion_large|大型自爆|在身边引发范围爆炸。
dark_carnival_mecha_donkey_explosion_giga|巨型自爆|在身边引发范围爆炸。
dark_carnival_bashy_bash|重击|近距离重击，命中可眩晕目标。
dark_carnival_bashy_sprint|冲刺|加速接近目标，为下一次近身打击创造距离。
dark_carnival_bashy_crush|鱼人碎击|拍击附近地面，造成范围伤害和控制。
dark_carnival_smashy_crush|鱼人碎击|范围砸击并眩晕，留下水洼和减速。
dark_carnival_smashy_corrosive_haze|侵蚀雾霭|降低目标的护甲，受影响者注意后续物理攻击。
dark_carnival_bashy_passive|搭档激怒|监测搭档状态，激怒会提升移动速度。
dark_carnival_smashy_passive|搭档激怒|监测搭档状态，激怒会提升移动速度。
dark_carnival_primal_beast_boss_onslaught|凶|蓄势后沿直线冲撞，向侧面留出闪避空间。
dark_carnival_primal_beast_pulverize|捶|抓住目标反复砸地，附近的其他队员也应让出砸击区。
dark_carnival_primal_beast_trample|踏|移动时反复践踏周围区域，拉开距离再输出。
dark_carnival_primal_beast_uproar|咤|发出咆哮，减速周围目标并提高自身战斗能力。
dark_carnival_axe_automaton_berserkers_call|狂战士之吼|近身嘲讽目标并迫使其攻击。
dark_carnival_axe_automaton_battle_hunger|战斗饥渴|给目标施加持续伤害和减速。
dark_carnival_axe_automaton_counter_helix|反击螺旋|旋转攻击周围目标，近战队员留出撤离空间。
dark_carnival_axe_automaton_culling_blade|淘汰之刃|跃向目标发动斩击，留意低血量队员。
dark_carnival_cosmic_roshan_roar|肉山咆哮|发出范围咆哮，对周围英雄施加控制。
dark_carnival_roshan_grab_and_throw|抓取投掷|抓起目标并投出，队员分开避免聚集在落点。
dark_carnival_life_stealer_automaton_rage|狂暴|受到伤害累积到阈值后进入狂暴，移动速度与输出上升。
dark_carnival_life_stealer_automaton_swipe|利爪横扫|正面扇形挥击，击退并减速；狂暴期间出招更快。
dark_carnival_life_stealer_automaton_open_wounds|撕裂伤口|跃向远处目标，落点伤害并减速，落地后有动作间隙。
dark_carnival_life_stealer_automaton_infest|感染|在生命阈值触发的寄生阶段，注意持续打击与离体爆炸。
dark_carnival_life_stealer_automaton_infest_ally|寄生同伴|生命阈值为 30%，配置寄生 4 秒，离体爆炸半径为 450。当前配置的寄生回复比例为 0。
dark_carnival_tidehunter_automaton_gush|巨浪|沿前方发射水流，命中会减速、减甲。
dark_carnival_tidehunter_automaton_anchor_smash|锚击|对近处挥锚，造成伤害并削弱被命中目标的攻击输出。
dark_carnival_tidehunter_automaton_dead_in_the_water|抛锚|用锁链限制移动，攻击船锚可以解开束缚。
dark_carnival_tidehunter_automaton_ravage|毁灭|向外释放触手冲击，命中会眩晕。
dark_carnival_tidehunter_automaton_backstroke|仰泳|沿直线迅速穿过战场，移开其行进路径。
dark_carnival_pugna_automaton_summon_wards|召唤幽冥守卫|布置能对施法作出反应的守卫；靠近的首领还可获得恢复。
dark_carnival_pugna_automaton_nether_ward_swap|守卫换位|与幽冥守卫交换位置，换位后重新确认首领朝向。
dark_carnival_pugna_automaton_nether_blast|幽冥爆轰|延迟后连续引爆地面圆形区域。
dark_carnival_pugna_automaton_decrepify|衰老|分波放出弹道，命中后会改变受击者的魔法伤害承受情况。
dark_carnival_pugna_automaton_life_drain|生命汲取|持续抽取生命，伤害逐步上升；利用集火与控制累积中断值。
dark_carnival_sven_automaton_storm_hammer|风暴之锤|投锤造成范围眩晕，目标与队友拉开。
dark_carnival_sven_automaton_cleave_wave|劈砍波|放出直线斩击波，横移避开。
dark_carnival_sven_automaton_warcry_orbit|战吼环盾|令护盾环绕移动，留意旋转轨迹。
dark_carnival_sven_automaton_cleaving_strike|横扫|近距离扇形横扫，击退并减速；神之力量期间伤害改变。
dark_carnival_sven_automaton_gods_strength|神之力量|强化自身并释放范围冲击，等冲击过后再贴近。
dark_carnival_morphling_automaton_agi_adaptive_strike|变体打击（敏捷）|敏捷形态的远程打击，避免在目标弹道上列队。
dark_carnival_morphling_automaton_str_waveform|波浪形态|以波形穿过战场，避开冲刺线路。
dark_carnival_morphling_automaton_modes|属性变换|切换力量、敏捷形态，攻击机制随形态改变。
dark_carnival_morphling_automaton_tidal_wave|潮汐波|发出推进的水浪，横移离开波面。
dark_carnival_morphling_automaton_mars_soldier_spear|士兵长矛|士兵以长矛攻击前方目标。
dark_carnival_morphling_automaton_venomancer_venomous_gale|瘴气|毒性弹道对命中目标施加减速和持续伤害。
dark_carnival_melee_creep_magic_barrier|魔法护盾|提供抵挡魔法伤害的护盾。
dark_carnival_lich_automaton_dead_mans_drift|亡者漂移|快速位移到新的施法位置。
dark_carnival_lich_automaton_chain_frost_linear|直线连环霜冻|寒霜弹沿线前进，冰柱附近还可弹向英雄。
dark_carnival_lich_automaton_lich_ice_spire|寒冰尖柱|冰柱追击附近目标并减速，可通过攻击次数摧毁。
dark_carnival_lich_automaton_lich_frost_shield|冰霜魔盾|护盾减免伤害，周期性对周围目标造成伤害并减速。
dark_carnival_lich_automaton_impending_gaze|阴邪凝视|延迟后将目标向指定方向牵引并吸取魔法。
dark_carnival_lich_automaton_icicle|冰锥|沿直线发射冰锥，命中后减速。
dark_carnival_lich_automaton_icicle_bomb|冰锥炸弹|落点爆炸并发出多枚冰锥，避开落点后继续观察外圈。
dark_carnival_lich_automaton_hypothermia|失温|寒潮造成冰冻、击退并降低移动与攻击速度。
dark_carnival_cogliacci_whip|连环鞭打|对正面连续挥鞭。横跨攻击轴线比沿鞭梢后退更容易退出。
dark_carnival_cogliacci_unicycle_move|独轮车冲撞|骑车冲撞并击退英雄，还会留下减速、持续伤害的气云。
dark_carnival_cogliacci_wheel_of_wonder|奇观之轮|成排车轮分波穿过场地，提前找出相邻两轮间的空档。
dark_carnival_cogliacci_spotlight|聚光灯|灯外的黑暗持续造成伤害，边输出边跟随移动的光圈。
dark_carnival_cogliacci_the_box_summons|惊喜魔盒|释放追击盒与小丑盒；被盒住的队友需要队伍攻击箱子解救。
dark_carnival_cogliacci_impalement_arts|飞刀艺术|环绕飞刀成波外扩，自两条相邻飞刀轨迹之间通过。
dark_carnival_cogliacci_bounce_attack|弹跳球|抛出的球会多次反弹，每次落地造成范围打击。
dark_carnival_cogliacci_transformation|诅咒变身|进入变身演出并恢复生命，随后以强化形态继续战斗。
dark_carnival_cogliacci_passive|木偶王的阶段|配置决定额外生命与触发变身的最低难度。
dark_carnival_cogliacci_weak_man_tonic|弱者补剂|受影响目标体型、生命上限和输出降低，注意场上的补剂容器。
dark_carnival_aghanim_crystal_attack|水晶轰击|水晶爆炸并击退目标，还会降低回复和护甲。
dark_carnival_aghanim_staff_beams|法杖光束|移动光束沿路径持续伤害，地面残留效果也需绕开。
dark_carnival_aghanim_blink|闪现|迅速转移位置，位移后重新判断施法方向。
dark_carnival_aghanim_summon_portals|召唤传送门|在场上生成有生命值的传送门，法杖砸击还会造成范围眩晕。
dark_carnival_aghanim_spell_swap|法术交换|生成水晶并改变技能状态，留意可攻击的水晶。
dark_carnival_aghanim_shard_attack|碎晶弹幕|释放螺旋和环形弹幕，在环形弹幕的缺口间移动。
dark_carnival_aghanim_passive|法师被动|为阿哈利姆提供状态抗性。
dark_carnival_aghanim_spear|阿哈利姆之矛|直线长矛具有伤害、击退和眩晕，侧移避免连吃后续弹幕。
""".strip().splitlines():
    key, name, description = line.split("|")
    MECHANICS[key] = (name, description)

# The trigger for each morph is separate from the copied attack on this boss.
MORPH_TACTICS = {}
for line in """
hoodwink_sharpshooter|一箭穿心|从狙击的直线侧面绕开，不要沿箭道后退。
muerta_the_calling|唤魂|观察环形活动的亡魂，沿环的切线让开。
techies_blastoff|爆破起飞！|看到跃起后离开预计落点，不要追着起跳处输出。
crystal_maiden_freezing_field|极寒领域|保持移动，优先离开冰爆密集的区域。
venomancer_plague_ward|瘟疫守卫|处理挡住退路的守卫并横移躲瘴气。
lina_dragon_slave|龙破斩|斜向或横向移动，让出前方火焰的整条路径。
kez_raptor_dance|猛禽之舞|拉开与舞动本体的距离，等近身攻击结束再贴回。
largo_amphibian_rhapsody|两栖狂想曲|避开本体周围的节奏性近身攻击。
mirana_starstorm|群星风暴|远离施法者，避免留在星落的近身区域。
sniper_shrapnel|榴霰弹|看到弹雨落区后换位，别在减速区里原地对打。
timbersaw_chakram|锯齿飞轮|跳出飞轮所在区域，还要让开飞轮的回收路线。
snapfire_scatterblast|电光石火|从侧面输出，别与队友一起贴在霰弹正面。
legion_commander_press_the_attack|强攻|该形态能强化自身，强化期间留有拉开距离的退路。
dark_seer_ion_shell|离子外壳|离开带壳单位身边，保持远程输出。
gyrocopter_homing_missile|追踪导弹|被导弹追击时拉开距离，及时转火可攻击的导弹。
troll_warlord_fervor|热血战魂|被连续攻击时拉开距离，避免让同一目标持续承受普攻。
kunkka_ghost_ship|幽灵船|从船的路线侧面躲开，避免在撞击终点附近停留。
axe_culling_blade|淘汰之刃|血量较低时远离首领，保留救援与回复技能。
void_spirit_aether_remnant|残阴|看清残阴面向，绕开正面的触发路径。
invoker_chaos_meteor|混沌陨石|离开初始落点后向侧面走，避开滚动路径。
marci_dispose|过肩摔|队伍保持间隔，留意队友被抛向的落点。
arc_warden_spark_wraith|闪光幽魂|避开正在成形的幽魂，给被追踪队员留出退路。
spirit_breaker_nether_strike|幽冥一击|被突袭的队员与其余人错位，避免被击退后撞入下一轮攻击。
dazzle_poison_touch|剧毒之触|被毒素减速后先撤出其他危险区域。
ursa_earthshock|震撼大地|观察跳跃落点，提前脱离首领周身的打击区。
keeper_of_the_light_will_o_wisp|灵光|观察灵光的活动周期，在它将要生效时拉开。
mars_spear|战神迅矛|站在直线标枪的侧面，避免被钉在身后的障碍旁。
windrunner_focus_fire|集中火力|被集中射击的队员拉开距离，其余队员趁机输出。
oracle_fortunes_end|气运之末|移动中的目标与队友分开，避免弹道落点同时影响多人。
dawnbreaker_starbreaker|星破天惊|从挥锤方向的侧后方绕开，特别留出最后一击的落点。
bex_shriek|修格斯尖啸|沿横向穿出尖啸正面的扇区，不要沿扇形中轴后退。
""".strip().splitlines():
    suffix,title,response=line.split("|")
    MORPH_TACTICS[suffix]=(title,response)


SPECIFIC_COUNTERS = {}
for line in """
cogliacci_whip|第一鞭与后续连鞭之间都有间隔，先走出扇面再继续攻击。
cogliacci_spotlight|以光圈的移动速度和方向为准，提前靠近下一落点，别为补一次攻击停在黑暗中。
cogliacci_wheel_of_wonder|先对齐两轮之间的通道，余光观察下一排车轮；留位移纠正错位。
cogliacci_the_box_summons|拉开追击盒与输出队员的距离。出现队友被装箱的通告时，优先打破救援箱。
cogliacci_transformation|花衣小丑及以上留资源给变身后。形态过渡时等聚合体路径明确，再在安全区集合。
cogliacci_passive|花衣小丑及以上会启用变身机制，安排一轮爆发给强化形态。
cogliacci_impalement_arts|从相邻刀列的空隙绕行，不要迎着外扩的刀列直冲。
cogliacci_bounce_attack|弹跳球第一次落地后继续追踪下一落点，远离连续反弹的路线。
cogliacci_unicycle_move|侧移让开车头，绕过车后的毒云再追击。
cogliacci_weak_man_tonic|受到补剂削弱的队员减少近身冒险，让队友协助处理场上的容器。
aghanim_staff_beams|沿光束扫过方向的切线移动，同时绕开刚刚留下的灼烧路径。
aghanim_crystal_attack|先离开爆炸中心，再避开余下的脉冲；受治疗削减时不要硬吃下一击。
aghanim_spell_swap|队友被封进水晶时转火救援，快速普攻比等待下一轮爆发更适合按命中计数的机制。
aghanim_shard_attack|面对环形弹幕寻找缺口，螺旋到来时随弹道转动，不急于穿越多层。
aghanim_summon_portals|集中处理仍有生命值的传送门，法杖砸地时暂停贴身输出。
aghanim_spear|侧移避开直线长矛，尽量从同一侧绕开以免与队友交叉。
aghanim_blink|等首领出现再转向，避免把短持续技能交在旧位置。
aghanim_passive|控制时间会受状态抗性影响，保留走位空间和接续的火力。
life_stealer_automaton_rage|观察累积狂暴值，上升至触发点前先向外站，狂暴结束再靠近。
life_stealer_automaton_infest|生命过半前分散站位，寄生结束时预留 450 范围的爆炸空间。
pugna_automaton_life_drain|被吸取者避免牵连其他人，队友集中伤害打断汲取，处于守卫范围时先处理威胁最大的守卫。
pugna_automaton_summon_wards|让攻速快的队员处理按攻击次数摧毁的守卫，施法者先退出守卫的触发范围。
tidehunter_automaton_dead_in_the_water|被链住先切换目标攻击船锚，队友从安全方向协助拆除。
lich_automaton_impending_gaze|收到凝视后先给后续牵引留安全位置，远离尖柱和其他正在活动的冰弹。
broodmother_kidnap|集火施法者以积累失衡，把被拖队员与施法者之间距离拉开。
death_prophet_spirit_siphon|被连线者向外跑，队友从侧面集中伤害和控制。
undying_clown_tombstone|从攻击本体转为拆墓碑，防止僵尸持续累积。
broodmother_lay_eggs|孵化前优先处理能打到的卵，幼蛛集中时用范围伤害清理。
absolute_no_cc|把控制留给同一场中能受影响的敌人，依靠移动和防御技能应对该单位。
""".strip().splitlines():
    key,description=line.split("|")
    SPECIFIC_COUNTERS[key]=description

def combat_fields(key, definition, n, unit_id, immune, mechanics):
    """Describe what the KV documents; separate attack geometry and cast interruptibility."""
    behavior=definition.get("AbilityBehavior","")
    passive="BEHAVIOR_PASSIVE" in behavior
    fields=[]
    if definition.get("IsOnCastBar")=="1":
        fields.append("配置启用施法条")
    if n.get("intro_duration"):
        fields.append(f"形态登场动作 {n['intro_duration']} 秒")
    if n.get("warning_lead_time"):
        fields.append(f"预警提前 {n['warning_lead_time']} 秒")
    if n.get("windup"):
        fields.append(f"蓄势 {n['windup']} 秒")
    if n.get("impending_delay"):
        fields.append(f"凝视延迟 {n['impending_delay']} 秒")
    if n.get("impact_delay"):
        fields.append(f"落点延迟 {n['impact_delay']} 秒")
    cast=n.get("AbilityCastPoint")
    if cast and not passive:
        fields.append("配置前摇 "+str(cast).strip().replace(" "," / ")+" 秒")
    telegraph="前兆："+"，".join(fields)+"。" if fields else (
        "前兆：被动触发，无单独起手动作记录。" if passive else "前兆：公开技能表未给出可辨认的预警动作或时间。")
    if passive:
        delivery="被动触发"
    elif "BEHAVIOR_UNIT_TARGET" in behavior:
        delivery="指定单位"
    elif "BEHAVIOR_POINT" in behavior:
        delivery="指向地面或方向"
    elif "BEHAVIOR_NO_TARGET" in behavior:
        delivery="从施法者处发动"
    else:
        delivery="技能表未指定选取方式"
    dimensions=[]
    for attr,label in (("target_search_radius","寻敌半径"),("radius","作用半径"),("impact_radius","落点半径"),
                       ("explosion_radius","爆炸半径"),("projectile_width","弹道宽度"),("angle","扇形角"),
                       ("distance","飞行距离"),("AbilityCastRange","施法距离")):
        val=str(n.get(attr,"")).strip()
        if val and val not in ("0","0.0","-1"):
            dimensions.append(label+" "+val.replace(" "," / "))
        if len(dimensions)>=2:
            break
    target="目标与范围："+delivery+("，"+"，".join(dimensions) if dimensions else "")+"。"
    if "damage_to_interrupt" in n:
        interrupt=f"打断：失衡伤害门槛 {n['damage_to_interrupt']}；每秒控制可贡献 {n.get('stagger_pct_per_cc_second',0)}% 失衡进度。"
    elif "stagger_damage_pct" in n:
        interrupt=f"打断：可由集火与控制积累失衡；配置中每秒控制增加 {n.get('stagger_pct_per_cc_second',0)}% 失衡进度。"
    elif passive:
        interrupt="打断：被动效果，没有持续施法可中断。"
    elif immune:
        interrupt="打断：本体带有控制免疫，此招未配置专属失衡阈值。用走位应对。"
    else:
        interrupt="打断：此技能的取消条件未获配置证实，避免依赖沉默或眩晕兜底。"
    morph=key.split("_automaton_morph_",1)[1] if "_automaton_morph_" in key else None
    tactics=SPECIFIC_COUNTERS.get(key.removeprefix("dark_carnival_"))
    if not tactics and morph in MORPH_TACTICS:
        tactics=MORPH_TACTICS[morph][1]
    if not tactics:
        if any(x in n for x in ("impact_radius","explosion_radius","rock_count","egg_spread","blast_count")):
            tactics="先撤出落点或爆炸区，再利用两次区域打击之间的间隔回到射程。"
        elif any(x in n for x in ("projectile_width","width","attack_width_initial","bolt_speed")):
            tactics="横移离开弹道，与队友错开攻击线。"
        elif any(x in n for x in ("angle","rotation_angle","arc_height")):
            tactics="从攻击方向的侧面让开，避免多名队员同时站在正前方。"
        elif any(x in n for x in ("knockback_distance","radius","range","aoe")):
            tactics="先拉开与施法者或技能落点的距离，效果结束后再进场。"
        elif "split_count" in n:
            tactics="敌人分裂后容易聚集，把范围技能留给新生成的单位。"
        elif "MOVE" in behavior or "speed" in n or "travel_speed" in n:
            tactics="观察移动终点再调整站位，给转向和后续攻击留空间。"
        else:
            tactics=mechanics
    return dict(telegraph=telegraph,target=target,interrupt=interrupt,counter="应对："+tactics)
