"""Regenerate the hero, equipment and hidden-recipe catalogue for build 7022."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from html import unescape
import json
from pathlib import Path
import re

import hero_items_sources as src
from hero_items_guides import GUIDES, EQUIPMENT
from hero_items_translations import ITEMS, RELICS

ROOT = Path(__file__).resolve().parents[1]
CDN = 'https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/'
TOOLTIP = 'dota_tooltip_ability_'
GROUPS = {'m_Items': ('items', '商店装备'), 'm_Antiques': ('antiques', '古董'),
          'm_Souvenirs': ('souvenirs', '纪念品'), 'm_FlexSouvenirPool': ('flexSouvenirs', '弹性纪念品池')}
NAMES = {
    'bloated_bilesac': '肿胀胆囊', 'curse_whistle': '诅咒之哨', 'engorgers_orb': '吞噬宝珠',
    'fertile_wraps': '滋生绷带', 'gleaming_hammer': '璀璨战锤', 'pulsar_explosion': '脉冲星爆',
    'solar_battery': '太阳蓄能器', 'sunward_armor': '向阳铠甲',
}
NEW = {
    'bloated_bilesac': '寰宇魔物死亡时爆炸，在撞击范围内造成撞击伤害、施加疯狂并减速。小型魔物的爆炸效果较弱。',
    'curse_whistle': '尖啸命中友军时，按尖啸伤害给予治疗，并暂时赋予物理和法术吸血。施放尖啸期间，小贝也获得吸血。',
    'engorgers_orb': '神嚎之沌可在1级学习，等级上限加1。形态期间，击杀附近敌人会扩大作用范围并延长持续时间；击杀队长延时不同，总延时有上限。',
    'fertile_wraps': '被邪异之握影响的敌人死亡时，有概率生成寰宇魔物。需要已经学习寰宇魔物。',
    'gleaming_hammer': '天光现世可在1级学习。上界重锤落地后可以驻留或被召回，期间以天光现世的一部分范围、伤害和治疗量周期性生效。',
    'pulsar_explosion': '天光现世可在1级学习，等级上限加1。落地后向四周发射上界重锤，随后回收并留下火径，同时叠满破晓增益。',
    'solar_battery': '可主动施放熠熠生辉，短时间内获得攻击速度，并使每次攻击都成为强化攻击。',
    'sunward_armor': '受到攻击或单次法术伤害超过门槛时，有几率用星破天惊进行横扫反击。熠熠生辉蓄满后的攻击改为重砸。'
}


def val(v):
    return str(v.get('value', '')) if isinstance(v, dict) else str(v or '')


def merged(*defs):
    result = {}
    for d in defs:
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            if isinstance(v, dict):
                before = result.get(k, {})
                if not isinstance(before, dict):
                    before = {'value': before}
                result[k] = merged(before, v)
            else:
                result[k] = v
    return result


def values(d):
    return {k.lower(): val(v) for k,v in {**d, **d.get('AbilityValues', {})}.items() if val(v)}

def numeric_equivalent(a,b):
    if a==b:
        return True
    try:
        left,right = [list(map(float,t.split())) for t in (a,b)]
        return bool(left and right) and (left==right or len(set(left+right))==1)
    except ValueError:
        return False

def tooltip_values(definition, stats, upgrade=None):
    out=dict(stats)
    for key,record in definition.get('AbilityValues',{}).items():
        if not isinstance(record,dict):
            continue
        for bonus in ([upgrade] if upgrade else ['shard','scepter']):
            mod=record.get('special_bonus_'+bonus)
            if not isinstance(mod,str):
                continue
            amount=mod.lstrip('=+')
            out['bonus_'+key.lower()]=amount
            if key.lower() not in out or out[key.lower()]=='0' or mod.startswith('='):
                out[key.lower()]=amount
    return out


def clean(s, vals=None, labels=None):
    s = unescape(s or '').replace(r'\n', '\n')
    s = re.sub(r'<(?:br\s*/?|/h[1-6])\s*>', '\n', s, flags=re.I)
    s = re.sub('<[^>]*>', '', s)
    s = re.sub(r'\{[sdf]:([^}]+)\}', lambda m: (vals or {}).get(m[1].lower(), '（随效果变化）'), s)
    def sub(m):
        t = m[1].lower()
        x = (vals or {}).get(t)
        if x:
            return '/'.join(x.split())
        label = (labels or {}).get(t, '')
        return '（' + (label.strip('：:%+ ') if label and '$' not in label else '依等级或强化而定') + '）'
    s = re.sub(r'%([a-zA-Z][a-zA-Z\d_]*)%', sub, s)
    return re.sub(r'\n{3,}', '\n\n', s.replace('%%','%')).strip()


def labels_for(id_, localization, vals):
    return {k: re.sub(r'<[^>]+>', '', localization.get(TOOLTIP + id_ + '_' + k, '')) for k in vals}


def core_label(k, loc, ab, basic):
    raw = loc.get(TOOLTIP+ab+'_'+k.lower()) or loc.get(TOOLTIP+basic+'_'+k.lower())
    dictionary = {'abilitycooldown':'冷却时间','abilitymanacost':'魔法消耗','abilitycastrange':'施法距离',
                  'abilitycastpoint':'施法前摇','duration':'持续时间','damage':'伤害','radius':'范围',
                  'abilitychanneltime':'持续施法时间','abilityduration':'持续时间','abilitycharges':'充能次数',
                  'abilitychargerestoretime':'充能恢复时间','abilitydamage':'技能伤害','attack_rate':'攻击间隔',
                  'max_level':'等级上限','maxlevel':'等级上限','heal_amount':'治疗量'}
    if raw:
        pct='%' in raw
        raw = re.sub('<[^>]+>', '', raw).strip('%+：: -')
        if raw.startswith('$'):
            raw=loc.get('dota_ability_variable_'+raw[1:].lower(), '')
        if raw and '$' not in raw:
            return raw+'（%）' if pct else raw
    return dictionary.get(k.lower(), '')


def official(url):
    return json.loads(src.get('https://www.dota2.com/datafeed/'+url))['result']['data']


def main():
    zh,en,regular_zh = src.locales(with_base=True)
    mode_loc=src.loc_tokens(src.text('dota_addons/dark_carnival/resource/addon_english.txt'))
    if not zh:
        raise RuntimeError('需要本地简体中文 Dota 2 资源包，请设置 DOTA_GAME_DIR。')
    source_names = ['npc_abilities_override','npc_abilities_custom','npc_heroes_custom','npc_items_custom','npc_items_relics','npc_items_levels_override','herolist']
    ds = dict(zip(source_names,ThreadPoolExecutor(6).map(lambda n:src.fields(src.NPC+n+'.txt'), source_names)))
    plain_items = src.fields(src.SCRIPT+'npc/items.txt')
    heroes_in_list = [n.removeprefix('npc_dota_hero_') for n,v in ds['herolist'].items() if v=='1']
    official_list = {h['name'].removeprefix('npc_dota_hero_'):h for h in official('herolist?language=schinese')['heroes']}
    mode_pools = src.text(src.SCRIPT+'dark_carnival_game_mode_item_pool.vdata')
    pools_by_hero = {}
    for hero,block in re.findall(r'^\t(\w+) =\s*\n\t\{(.*?)^\t\}', mode_pools, re.M|re.S):
        pools_by_hero[hero] = {key:re.findall(r'"(item_[\w]+)"',re.search(r'\b'+field+r' =\s*\{(.*?)\}',block,re.S)[1]) for field,(key,label) in GROUPS.items()}
    assert set(heroes_in_list) == set(pools_by_hero) == set(GUIDES)
    by_kind = defaultdict(set)
    by_hero = defaultdict(set)
    for hero, groups in pools_by_hero.items():
        for kind, ids in groups.items():
            for i in ids:
                by_kind[i].add(kind)
                by_hero[i].add(hero)
    custom = ds['npc_items_custom']
    relics = ds['npc_items_relics']
    overrides = ds['npc_abilities_override']
    levelrules = ds['npc_items_levels_override']
    defs = {i:merged(plain_items.get(i),custom.get(i),relics.get(i),overrides.get(i),levelrules.get(i)) for i in set(plain_items)|set(custom)|set(relics)}
    recipes = defaultdict(list)
    for i,d in defs.items():
        if not d.get('ItemResult') or not isinstance(d.get('ItemRequirements'),dict):
            continue
        for combination in d['ItemRequirements'].values():
            ingredients = [x.rstrip('*') for x in combination.split(';') if x]
            recipes[d['ItemResult']].append({'ingredients':ingredients, 'cost':int(d.get('ItemCost',0)), 'recipeId':i})
    antique_ids = {i for i,d in defs.items() if d.get('IsAntique')=='1'}
    hidden = {i for i in antique_ids if defs[i].get('ExcludeInCraftables')=='1' and recipes.get(i)}
    shop = src.text(src.SCRIPT+'dark_carnival_game_mode.vdata')
    common_stock = set()
    for _, b in re.findall(r'(m_LimitedTimeOffer\w+) =\s*\{\s*m_vecItemNames = (.*?)\}',shop,re.S):
        common_stock.update(re.findall(r'"(item_\w+)"',b))
    common_stock.update(re.findall(r'm_sItemName = "(item_\w+)"',shop))
    event_items = set(re.findall(r'm_sReturnVisitRequiredItem = "(item_\w+)"', shop))
    include = set(by_hero) | antique_ids | common_stock | event_items
    pending = list(include)
    while pending:
        for route in recipes[pending.pop()]:
            for component in route['ingredients']:
                if component not in include:
                    include.add(component)
                    pending.append(component)
    normal_names = {x['name']:x['name_loc'] for x in official('itemlist?language=schinese')['itemabilities']}
    items = []
    for i in sorted(include):
        d = defs.get(i,{})
        stem = i.removeprefix('item_')
        canonical = i.replace('item_dc_', 'item_')
        title = TOOLTIP+i
        relic = stem.removeprefix('dark_carnival_relic_')
        editorial = NAMES.get(relic) or ITEMS.get(i,('',''))[0]
        name = zh.get(title) or normal_names.get(i) or zh.get(TOOLTIP+canonical) or editorial or en.get(title) or stem
        eg = en.get(title) or en.get(TOOLTIP+canonical) or stem.replace('_',' ').title()
        groups = by_kind[i]
        kind = '纪念品' if groups & {'souvenirs','flexSouvenirs'} else '古董' if i in antique_ids else '商店装备' if 'items' in groups else '限时或关卡供应' if i in common_stock or i in event_items else '合成部件'
        vs = values(d)
        raw = zh.get(title+'_description') or zh.get(TOOLTIP+canonical+'_description')
        params = []
        for k,v in d.get('AbilityValues',{}).items():
            x = val(v)
            if not x or not re.fullmatch(r'[\d.\-+ ]+',x):
                continue
            lbl = core_label(k,zh,i,canonical)
            if lbl:
                params.append({'label':lbl, 'value':'/'.join(x.split())})
        desc = clean(NEW.get(relic) or RELICS.get(relic) or ITEMS.get(i, ('',''))[1] or raw,vs,labels_for(i,zh,vs))
        if not desc:
            desc = '；'.join(p['label']+' '+p['value'] for p in params[:8]) or clean(en.get(title+'_description'),vs)
        if not desc and i.startswith('item_recipe_'):
            desc = '用于合成或升级'+(zh.get(TOOLTIP+d.get('ItemResult','')) or name)+'的图纸。'
        if not desc:
            desc = clean(zh.get(title+'_lore')) or '在关卡中使用的物品；可查阅对应合成路线与英雄物品池。'
        texture = d.get('AbilityTextureName') or stem
        texture = texture.removeprefix('item_') if not '/' in texture else texture
        if texture.startswith('file://{images}/spellicons/'):
            image=CDN+'abilities/'+texture.rsplit('/',1)[1]
        else:
            image=CDN+'items/'+texture+'.png'
        if by_hero[i]:
            acquisition='列入 '+str(len(by_hero[i]))+' 名英雄的随机物品池。'
        elif i in hidden:
            acquisition='当前31名英雄的四类物品池均未列出该物品，配置提供合成路线。'
        elif i in antique_ids:
            acquisition='客户端标记为古董；当前英雄池与配方均未列出该物品，实际获取方式待核实。'
        elif i in common_stock:
            acquisition='出现在模式公共限时供应或关卡补给配置中。'
        elif i in event_items:
            acquisition='后台事件的任务物品。'
        else:
            acquisition='用于当前模式物品的合成路线。'
        items.append({'id':i,'name':name,'en':eg,'category':kind,'image':image,'acquisition':acquisition,
                      'description':desc,'descriptionEn':clean(en.get(title+'_description'),vs),'stats':params,'recipes':recipes[i],
                      'hidden':i in hidden,'isAntique':i in antique_ids,'excludedFromCraftables':d.get('ExcludeInCraftables')=='1',
                      'cost':int(float(d['ItemCost'])) if d.get('ItemCost') else None,
                      'heroes':sorted(by_hero[i]),'poolTypes':sorted(groups),'limitedOffer':i in common_stock,
                      'translation':'编译名称' if editorial and not zh.get(title) else '', 'source':'Valve 客户端 7022'})
    unlocks = {}
    for block in re.findall(r'\{([^{}]*strHero[^{}]*)\}',src.text(src.SCRIPT+'events/dark_carnival/blessings.vdata')):
        hero = re.search(r'strHero = "(\w+)"',block)[1]
        price = re.search(r'nCost = (\d+)',block)[1]
        unlocks[hero] = ('第二幕第二章开放，' if 'bRequiresAct2Chapter2 = true' in block else '')+price+' 齿轮解锁'
    custom_heroes = {v['override_hero']:v for v in ds['npc_heroes_custom'].values() if isinstance(v,dict) and 'override_hero' in v}
    def hero_row(hero):
        hdr = official_list[hero]
        full = 'npc_dota_hero_'+hero
        d=src.fields(src.SCRIPT+'npc/heroes/'+full+'.txt')[full]
        official_hero = official('herodata?language=schinese&hero_id='+str(hdr['id']))['heroes'][0]
        abapi={x['name']:x for x in official_hero['abilities']+official_hero.get('facet_abilities',[]) if 'name' in x}
        base_defs=d.get('AbilityDefinitions',{})
        replacements=custom_heroes.get(full,{})
        slots = {k:v for k,v in d.items() if re.fullmatch('Ability[0-9]+',k) and isinstance(v,str)}
        slot_keys = set(slots)|{k for k in replacements if re.fullmatch('Ability[0-9]+',k)}
        pairs = []
        for sk in sorted(slot_keys,key=lambda s:int(s[7:])):
            basic = slots.get(sk,'')
            new = replacements.get(sk,basic)
            if new and new!='generic_hidden' and not new.startswith(('special_bonus','generic_empty','attribute_bonus')) and not new.startswith('seasonal_'):
                pairs.append((basic,new))
        for aid in [*base_defs,*overrides,*ds['npc_abilities_custom']]:
            if aid.startswith(hero+'_') and not aid.startswith('special_bonus') and not any(aid in p for p in pairs) and (
               aid in overrides or (aid.endswith('_dc') and aid in ds['npc_abilities_custom'])):
                if aid.removesuffix('_dc') not in (abapi|base_defs) and aid.endswith('_dc') and aid not in replacements.values():
                    continue
                pairs.append((aid.removesuffix('_dc'),aid))
        abilities = []
        seen=set()
        for old,new in pairs:
            if new in seen:
                continue
            seen.add(new)
            if old.startswith('special_bonus') or old=='generic_hidden' or (old.startswith('generic_') and not new.startswith('generic_')):
                old=''
            b=base_defs.get(old,{})
            mode=ds['npc_abilities_custom'].get(new) or overrides.get(new,{})
            original=abapi.get(old) or {}
            vp=values(b)
            vm={**vp,**values(mode)}
            title=TOOLTIP+new
            oe=TOOLTIP+old
            nb=original.get('name_loc') or regular_zh.get(oe) or en.get(oe,'')
            name=zh.get(title) or zh.get(TOOLTIP+new.removesuffix('_dc')) or abapi.get(new,{}).get('name_loc') or nb or en.get(title)
            if not name:
                if new=='bex_unstoppable_madness_dc':
                    continue
                name=new.replace('_',' ')
            if new=='techies_suicide_launch_dc':name='提前发射'
            original_vals=tooltip_values(b,vp)
            normal=clean(original.get('desc_loc'),original_vals)
            modehint=zh.get(title+'_description','')
            modeEn=en.get(title+'_description','')
            actual=clean(modehint,tooltip_values(merged(b,mode),vm))
            highlight=re.findall(r"<span[^>]*DarkCarnivalChange[^>]*>(.*?)</span>",modehint,flags=re.I|re.S)
            diff_text=' '.join(clean(p,vm) for p in highlight if p.strip())
            if new=='bex_eldritch_grasp':diff_text='也能以敌人为施法目标，抓住它周围的其他敌人。'
            if new=='bex_madness':diff_text='对无法被控制的敌人叠满疯狂时，改为立即造成魔法伤害，伤害随英雄等级成长。'
            if new=='dawnbreaker_break_of_dawn_dc':
                diff_text='每损失一定比例的最大生命值就叠加基础攻击力。脱离伤害一段时间后，层数会逐层衰减。'
            if new=='dawnbreaker_luminosity_dc':
                diff_text='蓄满后暴击并治疗范围内友军。攻击小兵及中立单位的治疗效率较低，友军只获得相应比例的治疗量。'
            recent={
                'venomancer_noxious_plague':'持续伤害改为固定数值，每秒 %flat_damage_per_second%。首个目标死亡或效果结束后传播瘟疫，每次传播最多感染 %max_spread_targets% 个目标。',
                'axe_culling_blade_dc':'向前跃进并斩击一个小范围。普通敌人直接被击杀，队长与首领受到纯粹伤害，生命低于斩杀线时才会被处决。击杀后让附近友军短暂加速。',
                'techies_suicide_launch_dc':'提前结束爆破起飞的准备动作，立即起跳并带上已经搭乘的队友。',
                'dazzle_innate_weave':'编织对不能被控制的敌人只有 %no_cc_effect_pct%%% 效力。',
                'dazzle_shadow_wave_dc':'暗影波在友军间弹跳，每次施法最多命中同一单位 %max_hits_per_unit% 次，优先英雄，同时治疗戴泽自身并伤害受治疗单位附近的敌人。',
                'spirit_breaker_charge_of_darkness_dc':'冲刺 %windup_time% 秒后获得减益免疫。冲刺期间使用非持续施法物品不会中止冲刺，闪烁匕首和对超出施法距离的目标使用物品除外。冲刺不无视减益免疫。',
                'spirit_breaker_greater_bash_dc':'不能眩晕或击退减益免疫的敌人，但对其造成的伤害增加 %debuff_immune_bonus_damage_pct%%%。',
                'mars_gods_rebuke_dc':'神之谴戒击中队长、首领时会获得额外伤害。',
                'windrunner_shackleshot_dc':'束缚并伤害目标和它正后方一线的所有敌人，可借树木建立束缚。没有可连接的单位或树木时，眩晕时长缩短到 %fail_stun_duration% 秒。',
                'troll_warlord_berserkers_rage':'狂战士之怒的敌方控制不再无视减益免疫。',
                'troll_warlord_battle_trance':'战斗专注会优先选择英雄级小兵作为攻击目标。'
            }
            if new in recent:
                diff_text=clean(recent[new],vm)
            if new in recent or new.startswith(('bex_', 'dawnbreaker_')) and diff_text:
                actual=diff_text
            statdiff=[]
            for key,x in vm.items():
                if key in vp and numeric_equivalent(vp[key],x):continue
                if not re.fullmatch(r'[\d +.\-]+',x):continue
                label=core_label(key,zh,new,old)
                if not label:continue
                baseline=vp.get(key,'')
                statdiff.append({'key':key,'label':label,'normal':'/'.join(baseline.split()),'mode':'/'.join(x.split())})
            if not diff_text:
                if old!=new and actual:
                    diff_text=actual
                elif statdiff:
                    diff_text='；'.join(f"{p['label']} {p['normal']} → {p['mode']}" if p['normal'] else f"{p['label']} {p['mode']}" for p in statdiff[:5])
                elif mode and any('affix_' in repr(v) for v in mode.values()):
                    diff_text='模式配置为技能参数接入了装备强化。'
                elif modehint and (old!=new or 'DarkCarnivalChange' in modehint):
                    diff_text=actual
            if not normal and old:
                normal=clean(regular_zh.get(oe+'_description',''),original_vals)
            if not diff_text and not normal and not actual:
                continue
            upgrades=[]
            for suffix,label in [('shard','阿哈利姆魔晶'),('scepter','阿哈利姆神杖')]:
                k=title+'_'+suffix+'_description'
                if k not in mode_loc:
                    continue
                entry=zh.get(k,'')
                if new=='mars_arena_of_blood_dc' and suffix=='scepter':
                    entry='降低冷却并增加持续时间。竞技场内击杀队长时，玛尔斯与场内队友按最大生命和魔法的比例恢复，并获得独立计时、可叠加的攻击力增益。'
                if new=='dawnbreaker_break_of_dawn_dc' and suffix=='scepter':
                    entry='辰星破晓提供等于当前攻击力增幅的治疗增强。'
                if new=='oracle_diviners_deck_dc' and suffix=='scepter':
                    entry='每关额外抽取 %scepter_bonus_cards% 张塔罗牌。'
                if new=='mars_bulwark_dc' and suffix=='scepter':
                    entry='技能说明列有架盾时召唤无敌士兵的效果，每个敌人同一时间只会被一名士兵攻击。模式配置未给出此升级的士兵数量。'
                if entry:
                    upgrades.append({'name':label,'effect':clean(entry,tooltip_values(merged(b,mode),vm,suffix))})
            note=actual or diff_text or normal
            if upgrades:
                note+='\n'+'\n'.join(p['name']+'：'+p['effect'] for p in upgrades)
            abilities.append({'id':new,'name':name,'baseName':nb,'base':normal or ('本技能槽原为空。' if not old else '常规技能资料未列出完整说明。'),
                              'change':diff_text or '配置中未检出单独的模式机制变化。','note':note,'upgrades':upgrades,
                              'changed':bool(diff_text),'numbers':statdiff,'modeEn':clean(modeEn,vm)})
        alias,role,grades,tactic,limits=GUIDES[hero]
        pools=pools_by_hero[hero]
        context=['初次通关时，'+tactic,'普通关房间间需要管理生命与冷却。'+tactic,
                 '加入负面邪异强化后，对队伍的主要价值仍是这套打法。'+tactic,
                 '首领变强，清完小怪后的应对更重要。'+limits,
                 '邪异敌人出现更频繁。'+limits,
                 '疯魔逐层加难，本级按较低层开始的稳定性评估。'+limits]
        tiers={str(i):{'grade':g,'reason':context[i]} for i,g in enumerate(grades)}
        return {'id':hero,'name':hdr['name_loc'],'en':hdr['name_english_loc'],'aliases':alias,'role':role,
                'image':CDN+'heroes/'+hero+'.png','tier':grades[4],'tiers':tiers,'reason':limits,'summary':tactic,'build':limits,
                'pools':pools,'poolGroups':[{'key':key,'label':label,'ids':pools[key]} for key,label in GROUPS.values()],
                'abilities':abilities,'unlock':unlocks.get(hero,'初始可用'),'source':'Valve 客户端 7022，强度为四人合作攻略编辑评级'}
    heroes=list(ThreadPoolExecutor(6).map(hero_row,heroes_in_list))
    item_labels={i['id']:i['name'] for i in items}
    for entry in heroes:
        a,b,why=EQUIPMENT[entry['id']]
        picks=['item_'+a,'item_'+b]
        assert set(picks)<=set(entry['pools']['items']), (entry['id'],picks)
        entry['buildItemIds']=picks
        entry['build']='商店刷出'+item_labels[picks[0]]+'或'+item_labels[picks[1]]+'时，'+why
    assert len(heroes)==31 and all(h['abilities'] for h in heroes)
    assert all(i in include for h in heroes for v in h['pools'].values() for i in v)
    assert all(c in include for row in items for r in row['recipes'] for c in r['ingredients'])
    assert set(item_labels)==include and len(items)==len(include)
    assert len(antique_ids)==61 and len(hidden)==39
    assert sum(len(p) for h in heroes for p in h['pools'].values())==1893
    assert all(re.search('[一-鿿]',i['name']) and re.search('[一-鿿]',i['description']) for i in items)
    assert all(h['tiers'].keys()==set('012345') for h in heroes)
    assert all(a['name'] and a['base'] and a['note'] for h in heroes for a in h['abilities'])
    assert all(len([x for x in route['ingredients'] if x==route['ingredients'][0]])==2 for route in recipes['item_dc_vambrace'])
    assert len(recipes['item_dc_vambrace'])==3 and len(recipes['item_dc_trident'])==4
    out=ROOT/'data'
    out.mkdir(exist_ok=True)
    for name,arr in [('heroes',heroes),('items',items)]:
        (out/(name+'.json')).write_text(json.dumps(arr,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(heroes),'heroes;',sum(len(h['abilities']) for h in heroes),'abilities;',len(items),'items;',len(hidden),'hidden recipes')

if __name__ == '__main__':
    main()
