'use strict';
window.renderBattle = (root,c,page,id,params) => {
  const {data,maps,levels,path,icon,title,group,escape:e,src,matches}=c;
  const rules=data.difficulty_rules, captains=data.captains, combat=data.combat_scaling;
  const enemies=maps.monsters, rooms=maps.encounters;
  const affixes=new Map(captains.affixes.map(x=>[x.id,x]));
  const tabs={monsters:'全部怪物',captains:'精英与队长',bosses:'首领',affixes:'邪异词缀',encounters:'按遭遇'};
  const tab=Object.hasOwn(tabs,params.get('tab'))?params.get('tab'):'monsters';
  const selected=params.get('level');
  let level=/^[0-5]$/.test(selected)?Number(selected):page==='monsters'?null:0;
  let layer=Number(params.get('layer')||1);
  if(!Number.isSafeInteger(layer)||layer<1||layer>99999)layer=1;
  function url(target,key='',opts={}){
    const q=new URLSearchParams(),n=Object.hasOwn(opts,'level')?opts.level:level;
    if(opts.tab&&opts.tab!=='monsters')q.set('tab',opts.tab);
    if(n!==null)q.set('level',String(n));
    if(n===5&&(opts.layer??layer)>1)q.set('layer',String(opts.layer??layer));
    if(opts.q)q.set('q',opts.q);
    if(opts.category)q.set('category',opts.category);
    if(opts.include)q.set('extra','1');
    return path(target,key)+(q.size?'?'+q:'');
  }
  const levelName=i=>`D${i+1} ${levels[i]}`;
  const tag=t=>`<span class="tag">${e(t)}</span>`;
  const pct=v=>(v>0?'+':'')+Number(v.toFixed(2))+'%';
  const list=rows=>rows?.length?`<ul>${rows.map(x=>`<li>${e(x)}</li>`).join('')}</ul>`:'';
  const facts=rows=>rows.length?`<div class="facts">${rows.map(tag).join('')}</div>`:'';
  const ref=(kind,key,text)=>{
    const record=({monster:enemies,encounter:rooms,affix:affixes})[kind]?.get(key);
    return record?`<a class="chip" href="${url(kind,key)}">${e(text||record.name)}</a>`:'';
  };
  const sourceLinks=entries=>`<div class="sources">${entries.filter(x=>x&&typeof x.url==='string'&&x.url.startsWith('https://')).map(x=>src(x.url,x.label)).join('')}</div>`;
  function tierControls(all=false){
    return `<div class="battle-controls"><label>挑战难度 <select id="battle-level">${all?`<option value="" ${level===null?'selected':''}>全部难度</option>`:''}${levels.map((_,i)=>`<option value="${i}" ${level===i?'selected':''}>${levelName(i)}</option>`).join('')}</select></label>${level===5?`<label>疯魔第 <input type="number" id="battle-layer" min="1" max="99999" step="1" value="${layer}" aria-label="疯魔阶数"> 阶</label><small class="hint">首次进入记为第 1 阶</small>`:''}</div>`;
  }
  function bindTier(){
    const target=()=>page==='monsters'?{tab,q:root.querySelector('#worldq')?.value,category:root.querySelector('#category')?.value,include:root.querySelector('#show-extra')?.checked}:{};
    const sel=root.querySelector('#battle-level');
    if(sel)sel.onchange=()=>{location.hash=url(page,id,{...target(),level:sel.value===''?null:Number(sel.value),layer:1});};
    const box=root.querySelector('#battle-layer');
    if(box)box.onchange=()=>{const n=box.valueAsNumber;if(!box.checkValidity()||!Number.isSafeInteger(n)){box.reportValidity();return;}location.hash=url(page,id,{...target(),level:5,layer:n});};
  }
  function scaling(index,n=1){
    const s=rules.scaling,asc=index===5?4+n:index;
    const fullSteps=Math.min(asc,s.reducedFromAscension-1);
    const reducedSteps=(asc-fullSteps)*s.reducedFactor;
    return {health:(fullSteps+reducedSteps)*s.healthStepPct,damage:(fullSteps+reducedSteps)*s.damageStepPct,bossHealth:reducedSteps*s.healthStepPct,bossDamage:reducedSteps*s.damageStepPct};
  }
  const roomInfo=key=>rules.encounters[key];
  function roomAvailability(key){
    const info=roomInfo(key);
    if(!info)return null;
    if(level!==null)return info.byLevel[level].available;
    return info.status==='rotation'?true:null;
  }
  function unitAvailability(x,ids=x.encounterIds){
    const states=ids.map(roomAvailability);
    return states.includes(true)?true:!states.length||states.includes(null)?null:false;
  }
  const statusText=key=>level===null?'':roomInfo(key)?.byLevel[level]?.note||'';
  function directory(){
    const key=tab==='affixes'?'affix':tab==='encounters'?'encounter':'monster';
    const base=key==='affix'?captains.affixes:key==='encounter'?data.encounters:data.monsters;
    const classOf=x=>key==='monster'?captains.units[x.id]:null;
    const typeOf=x=>key==='affix'?'邪异词缀':x.category;
    const isCaptain=x=>['captain','mixed'].includes(classOf(x)?.classification);
    const isBoss=x=>classOf(x)?.classification==='boss'||x.category.includes('首领');
    const isIncluded=x=>{
      if(level===null)return true;
      if(key==='affix')return captains.tiers[level].affixIds.includes(x.id);
      return (key==='encounter'?roomAvailability(x.id):unitAvailability(x))!==false;
    };
    const candidates=base.filter(x=>(tab!=='captains'||isCaptain(x))&&(tab!=='bosses'||isBoss(x))&&isIncluded(x));
    const categories=[...new Set(candidates.map(typeOf))];
    root.innerHTML=title('怪物与首领','按挑战难度查普通怪、队长、机关首领和邪异词缀。')+`<div class="monster-banner" role="img" aria-label="迷乱奇境战斗场景"></div>
      <nav class="battle-tabs" aria-label="敌方图鉴分类">${Object.entries(tabs).map(([k,name])=>`<a class="tab ${k===tab?'on':''}" data-mode="${k}" href="${url('monsters','',{tab:k})}">${name}</a>`).join('')}</nav>
      ${tierControls(true)}<div class="toolbar"><label class="input-wrap">${icon('search')}<input id="worldq" type="search" aria-label="筛选图鉴" placeholder="单位、招式或遭遇名称"></label>${categories.length>1?`<label>分类 <select id="category"><option value="">全部</option>${categories.map(k=>`<option>${e(k)}</option>`).join('')}</select></label>`:''}${level!==null&&tab!=='affixes'?`<label><input type="checkbox" id="show-extra" ${params.get('extra')==='1'?'checked':''}> 含隐藏、备用和触发待核实条目</label>`:''}<span class="count" id="worldcount"></span></div><div id="class-intro"></div><div id="worldgrid"></div>`;
    const intro=root.querySelector('#class-intro');
    if(tab==='captains'||tab==='affixes')intro.innerHTML=eliteIntro(tab==='captains');
    if(tab==='encounters')intro.innerHTML=`<p class="hint gap"><a href="${url('difficulties','',{level:level??0})}">按轮次查看本难度的候选房间 ${icon('arrow-right')}</a></p>`;
    const q=root.querySelector('#worldq'),cat=root.querySelector('#category');
    q.value=params.get('q')||'';if(cat&&categories.includes(params.get('category')))cat.value=params.get('category');
    let limit=48;
    function draw(){
      const extra=root.querySelector('#show-extra');
      const rows=candidates.filter(x=>{
        const state=key==='encounter'?roomAvailability(x.id):key==='monster'?unitAvailability(x,tab==='captains'?classOf(x).captainEncounterIds:undefined):true;
        return (!extra||state===true||extra.checked&&state===null)&&(!cat?.value||cat.value===typeOf(x))&&matches(x,q.value,[x.summary,x.description,classOf(x)?.label,...(x.abilities||[]).map(a=>a.name)].filter(Boolean).join(' '));
      });
      if(key==='monster')rows.sort((a,b)=>Number(isBoss(b))-Number(isBoss(a))||Number(isCaptain(b))-Number(isCaptain(a)));
      root.querySelector('#worldcount').textContent=rows.length+' 个条目';
      root.querySelector('#worldgrid').innerHTML=rows.length?`<div class="grid">${rows.slice(0,limit).map(x=>{
        const tags=[typeOf(x)];
        if(key==='monster'&&isCaptain(x))tags.push(classOf(x).classification==='mixed'?'部分刷法为队长':'队长');
        if(key==='monster'&&unitAvailability(x)===null)tags.push('特殊或备用');
        if(key==='encounter'&&roomInfo(x.id)?.minLevel>0)tags.push(levelName(roomInfo(x.id).minLevel)+'起');
        if(key==='affix')tags.push(captains.tiers[0].affixIds.includes(x.id)?'基础池':'木偶王起');
        return `<a class="tile" href="${url(key,x.id)}"><div class="rowhead">${facts(tags)}${icon('chevron-right')}</div><h3>${e(x.name)}</h3><p class="clamp">${e(x.summary||x.description||'')}</p></a>`;
      }).join('')}</div>${limit<rows.length?'<div class="pagebar"><button class="action" id="more-world">显示更多条目</button></div>':''}`:'<p class="empty">当前条件下没有符合的条目。</p>';
      const more=root.querySelector('#more-world');if(more)more.onclick=()=>{limit+=48;draw();};
    }
    const extra=root.querySelector('#show-extra');
    function filter(){limit=48;history.replaceState(null,'',url('monsters','',{tab,q:q.value,category:cat?.value,include:extra?.checked}));draw();}
    q.oninput=filter;if(cat)cat.onchange=filter;if(extra)extra.onchange=filter;bindTier();draw();
  }
  function overview(){
    const r=rules.levels[level],current=scaling(level,layer);
    const comparison=rules.levels.map((v,i)=>{
      const s=scaling(i,i===5?layer:1);
      return `<tr ${i===level?'class="battle-active"':''}><th scope="row"><a href="${url('difficulties','',{level:i})}">${levelName(i)}${i===5?' · '+layer+' 阶':''}</a></th><td>${pct(s.health)}</td><td>${pct(s.damage)}</td><td>${pct(s.bossHealth)}</td><td>${pct(s.bossDamage)}</td></tr>`;
    }).join('');
    const roundHtml=rules.rounds.map(rnd=>{
      const available=rnd.encounterIds.filter(k=>roomAvailability(k)!==false);
      if(!available.length)return '';
      const conditional=available.every(k=>roomAvailability(k)===null);
      return `<article class="round-row"><div><h3>${e(rnd.name)}</h3><p class="hint">${conditional?'隐藏触发条件':available.length+' 个候选房间'}</p></div><div><div class="pills">${available.map(k=>ref('encounter',k)).join('')}</div>${rnd.bossElite&&captains.tiers[level].bossTrigger?'<small class="hint">本轮首领半血时获得邪异词缀。</small>':''}${rnd.continuesPreviousRoom?'<small class="hint">原房间接续战斗，中间没有补给。</small>':''}</div></article>`;
    }).join('');
    root.innerHTML=title('关卡与难度','选定难度，查看敌人强度、首领机制和各轮次可能遇到的房间。')+tierControls()+
      `<section class="detailbox battle-intro"><div class="rowhead"><h2>${e(levelName(level))}${level===5?' · 第 '+layer+' 阶':''}</h2><a class="more" href="${url('monsters')}">查看敌人 ${icon('arrow-right')}</a></div><p>${e(r.intro)}</p>
       <div class="battle-metrics">${metric('普通敌人最大生命',pct(current.health))}${metric('普通敌人基础攻击',pct(current.damage))}${metric('首领最大生命',pct(current.bossHealth))}${metric('首领基础攻击',pct(current.bossDamage))}</div>
       <p class="hint">以上为全局难度加成，轮次、单位等级、技能升级与邪异词缀另算。</p></section>`+
      group('本档变化',list(r.newRules))+
      (r.activeRules?.length?`<details class="battle-details"><summary>本档生效的完整规则</summary>${list(r.activeRules)}</details>`:'')+
      `<details class="battle-details"><summary>对比六档生命与普攻修正</summary><div class="tablewrap"><table><thead><tr><th>难度</th><th>普通怪最大生命</th><th>普通怪基础攻击</th><th>首领最大生命</th><th>首领基础攻击</th></tr></thead><tbody>${comparison}</tbody></table></div><p class="hint">${e(rules.scaling.insanityNote||'')}</p></details>`+
      group('精英与队长',eliteIntro(false)+`<div class="pills gap"><a class="chip" href="${url('monsters','',{tab:'captains'})}">查看队长</a><a class="chip" href="${url('monsters','',{tab:'affixes'})}">本档可用词缀</a><a class="chip" href="${url('monsters','',{tab:'bosses'})}">查看首领</a></div>`)+
      group('按轮次查关卡',roundHtml)+sourceLinks(rules.sources);
    bindTier();
  }
  function metric(label,value){return `<div><small>${e(label)}</small><b>${e(value)}</b></div>`;}
  function skillTables(x){
    const definition=combat.skills[x.id];
    const known=definition?.parameters||[];
    if(!known.length)return '';
    return `<details class="battle-details"><summary>技能配置参数（${known.length} 项）</summary><p class="hint">多值按技能原始配置顺序显示。${definition.maxLevel?'技能定义的最高等级为 '+e(definition.maxLevel)+'。':''}不同难度的已确认特例单独标明。</p><div class="tablewrap"><table><thead><tr><th>参数</th><th>配置值</th></tr></thead><tbody>${known.map(n=>`<tr><th>${e(n.label)}</th><td>${e(n.values.join(' / '))}</td></tr>`).join('')}</tbody></table></div></details>`;
  }
  function skills(x){
    return x.abilities.map(a=>`<article class="lineitem"><h3>${e(a.name)}</h3><p>${e(a.description)}</p>${facts((a.values||[]).map(v=>v.label+' '+v.value))}${[['前兆',a.telegraph],['目标',a.target],['打断',a.interrupt],['应对',a.counter]].filter(([,v])=>v).map(([k,v])=>`<p class="hint"><b>${k}</b> · ${e(v.replace(/^[^：]{1,7}：/,''))}</p>`).join('')}${skillTables(a)}</article>`).join('');
  }
  function waves(x){
    const layouts=data.spawn_waves.encounters[x.id];
    function quantities(counts){return Object.entries(counts).map(([key,n])=>ref('monster',key,(enemies.get(key)?.name||key)+' ×'+n)).join(' ');}
    if(!layouts?.length)return '';
    const displayKey=k=>({arena:'竞技场',linear:'线性地图'}[k]||k);
    return group('刷怪时间表',`<p class="hint">数量为单个地图模板的配置量。开场、定时增援和出口增援分开计数；D1 前三场的减量会影响实战数量。</p>`+
      layouts.map((l,i)=>{
        if(!Object.keys(l.opening).length&&!l.timed.length&&!Object.keys(l.flood).length)return '<p class="hint gap">本场由事件逻辑生成敌人，请参见遭遇机制。</p>';
        const line=(when,rows)=>`<div class="wave-line"><b>${e(when)}</b><div class="pills">${quantities(rows)}</div></div>`;
        const leaders=captains.encounters[x.id].groups.filter(v=>v.template===l.key);
        const leaderTable=leaders.length?`<details class="battle-details"><summary>队长与首领在本模板的配置数量</summary><div class="tablewrap"><table><thead><tr><th>单位</th><th>判定</th><th>开场</th><th>定时合计</th><th>出口增援</th></tr></thead><tbody>${leaders.map(v=>`<tr><th>${ref('monster',v.monsterId)}</th><td>${v.role==='boss'?'首领':'队长'}</td><td>${e(v.opening)}</td><td>${e(v.timed)}</td><td>${e(v.flood)}</td></tr>`).join('')}</tbody></table></div></details>`:'';
        return `<details class="battle-details" ${i===0?'open':''}><summary>${e(displayKey(l.key))} · ${l.maps.length} 张地图</summary><p class="hint map-keys">${e(l.maps.join(' / '))}</p>${leaderTable}${Object.keys(l.opening).length?line('开场',l.opening):''}${l.timed.map(w=>line(w.sec+' 秒',w.units)).join('')}${Object.keys(l.flood).length?line('出口增援',l.flood):''}</details>`;
      }).join(''));
  }
  function encounterStrength(x,roles){
    if(!x.monsterIds.length||roomAvailability(x.id)===false)return '';
    const s=scaling(level,layer);
    const rows=x.monsterIds.map(key=>{
      const unit=combat.units[key],cls=captains.units[key],boss=unit.modifierGroup==='boss';
      const role=roles.bossIds.includes(key)?'首领':roles.captainIds.includes(key)?(cls.soldierEncounterIds.includes(x.id)?'队长／普通':'队长'):cls.classification==='summon'?'召唤物／机关':enemies.get(key).category;
      const applies=unit.modifierGroup!=='special',hp=boss?s.bossHealth:s.health,atk=boss?s.bossDamage:s.damage;
      const base=unit.base.find(v=>v.key==='hp');
      const projected=unit.projectionAllowed&&base?(Number(base.value)*(1+hp/100)).toLocaleString('zh-CN',{maximumFractionDigits:2}):'—';
      return `<tr><th>${ref('monster',key)}</th><td>${e(role)}</td><td>${applies?pct(hp):'—'}</td><td>${applies?pct(atk):'—'}</td><td>${projected}</td></tr>`;
    }).join('');
    return group('本关敌人强度',`<div class="tablewrap"><table><thead><tr><th>单位</th><th>本场身份</th><th>生命修正</th><th>普攻修正</th><th>模板生命 × 难度</th></tr></thead><tbody>${rows}</tbody></table></div><p class="hint">参考生命只计通用难度修正。实际生命还受单位等级和特殊机制影响。点击单位可查技能档位、成长和打法。</p>`);
  }
  function encounter(x){
    const meta=roomInfo(x.id),units=captains.encounters[x.id],guide=data.room_tactics[x.id];
    const inRounds=meta.roundIndices.map(i=>rules.rounds.find(r=>r.index===i)).filter(Boolean);
    root.innerHTML=`<a class="back" href="${url('difficulties')}">${icon('arrow-left')} 关卡与难度</a>`+title(x.name,x.summary)+tierControls()+
      group('本难度的遭遇条件',`<p>${e(statusText(x.id))}</p>${facts([x.category,...x.stages,...(x.duration?[x.duration+' 秒']:[])])}<p class="gap">${e(x.tip)}</p>${inRounds.some(r=>r.bossElite)&&captains.tiers[level].bossTrigger?`<p class="battle-note">本轮机关首领在生命降至 ${e(captains.tiers[level].bossTrigger)}% 时获得邪异词缀。点击具体首领可查它的词缀池。</p>`:''}`)+
      (guide?group('本房间怎么打',`<p><b>优先处理</b> · ${e(guide.priority)}</p><p><b>站位与分工</b> · ${e(guide.position)}</p>${list(guide.levelTips.filter(v=>level>=v.minLevel&&level<=(v.maxLevel??5)).map(v=>v.text))}`):'')+
      encounterStrength(x,units)+group('本场队长与首领',[...(units?.captainIds||[]),...(units?.bossIds||[])].map(k=>ref('monster',k)).join(' ')+
        (units?.holdoutHeavyTimes?`<p>${e(rules.scaling.holdoutNote)}</p><p>出口增援分 ${e(units.holdoutFloodGroups)} 组，每组抽取 ${e(units.holdoutFloodCaptainsPerGroup)} 名队长。</p>`:''))+
      group('轮次设置',inRounds.map(r=>`<div class="lineitem"><h3>${e(r.name)}</h3>${facts([r.goldPool!=null?'每人金币池 '+r.goldPool:'',r.xpPool!=null?'每人经验池 '+r.xpPool:'',r.eliteTrashHealthFloor!=null?'邪异杂兵生命下限 '+r.eliteTrashHealthFloor:'',r.continuesPreviousRoom?'接续上一房间':''].filter(Boolean))}</div>`).join(''))+
      group('登场敌人与召唤物',x.monsterIds.map(k=>ref('monster',k)).join(' '))+waves(x)+
      (x.eventId?group('小游戏规则',`<a href="${path('event',x.eventId)}">${e(maps.events.get(x.eventId)?.name)}</a>`):'')+
      sourceLinks([{label:'遭遇与刷怪配置',url:x.source},...rules.sources.slice(0,1)]);
    bindTier();
  }
  function eliteIntro(detailed){
    const tier=level===null?null:captains.tiers[level];
    let html=tier?`<p>${e(tier.note)}</p><p class="hint">本档邪异词缀池共 ${tier.affixIds.length} 种。${tier.doubleFrequency?'邪异敌人出现频率翻倍。':''}单只敌人的可选范围还取决于单位类型。</p>`:'<p class="hint">查看队长判定型的出场关卡，或切换到邪异词缀查看具名精英的额外能力。</p>';
    if(tier&&level!==5)html+=`<p class="hint">三幕邪异生成的基础期望参数依次为 ${tier.expectedByAct.join(' / ')}，单局数量由实际抽取决定。</p>`;
    if(detailed||page==='difficulties')html+=`<details class="battle-details"><summary>邪异属性、刷出规则与宝箱</summary>${captains.rules.map(r=>`<div class="lineitem"><b>${e(r.name)}</b><p>${e(r.description)}</p></div>`).join('')}</details>`;
    return html;
  }
  const ascension=()=>level===5?4+layer:level;
  function ruleText(r){
    let text=r.text||'';
    if(Number.isFinite(r.base)&&Number.isFinite(r.perAscension))
      text+=' 本档参数 '+Number((r.base+r.perAscension*ascension()).toFixed(2)).toLocaleString('zh-CN')+(r.unit||'')+'。';
    return text;
  }
  const enabledRule=r=>ascension()>=(r.minAscension??0)&&ascension()<=(r.maxAscension??Infinity);
  function unitRules(unit){
    const rows=unit.rules||[];
    if(!rows.length)return '<p class="hint">已核对的配置未列出这只单位按挑战难度新增或替换的专属招式。各技能自身的参数见下方技能表。</p>';
    return rows.map(r=>`<article class="lineitem"><div class="pills"><h3>${e(r.label)}</h3>${tag(enabledRule(r)?'本档适用':'本档未触发')}</div><p>${e(enabledRule(r)?ruleText(r):r.text)}</p>${r.source?`<small>${src(r.source,'机制出处')}</small>`:''}</article>`).join('');
  }
  function percentPanel(unit){
    if(unit.modifierGroup==='special')return '';
    const boss=unit.modifierGroup==='boss',s=scaling(level,layer),hp=boss?s.bossHealth:s.health,damage=boss?s.bossDamage:s.damage;
    let preview='';
    if(unit.projectionAllowed){
      const baseline=unit.base.filter(n=>n.key==='hp'||n.key==='attack');
      const rows=baseline.map(n=>{
        const rate=n.key==='hp'?hp:damage;
        const parts=n.value.split(/[–—]/).map(Number);
        if(!parts.length||parts.some(v=>!Number.isFinite(v)))return '';
        const projected=parts.map(v=>(v*(1+rate/100)).toLocaleString('zh-CN',{maximumFractionDigits:2})).join('–');
        return `<tr><th>${e(n.label)}</th><td>${e(n.value)}</td><td>${pct(rate)}</td><td>${e(projected)}</td></tr>`;
      }).join('');
      if(rows)preview=`<div class="tablewrap"><table><thead><tr><th>模板参数</th><th>原值</th><th>难度修正</th><th>只计难度后的参考值</th></tr></thead><tbody>${rows}</tbody></table></div>`;
    }
    return `<div class="battle-metrics">${metric('最大生命修正',pct(hp))}${metric('基础攻击修正',pct(damage))}</div>${preview}<p class="hint">${boss?'首领的此项加成从疯魔开始。':'普通敌人的难度修正作用于最大生命和基础攻击。'}单位等级、技能伤害、魔抗与邪异效果另计。</p>`;
  }
  function monster(x){
    const unit=combat.units[x.id],cls=captains.units[x.id],allowed=captains.tiers[level].affixIds;
    const bossPool=cls.bossAffixIds||[],currentRules=(unit.rules||[]).filter(enabledRule);
    const spawnRooms=ids=>ids.map(k=>ref('encounter',k,rooms.get(k).name+(roomAvailability(k)===false?'（本档未开放）':''))).join(' ');
    let variants=facts([cls.label,...(cls.cannotBeElite?['不可邪异化']:[])])+list(cls.notes);
    if(cls.captainEncounterIds?.length)variants+='<h3>队长身份出场的遭遇</h3>'+spawnRooms(cls.captainEncounterIds);
    if(cls.classification==='mixed')variants+='<h3>普通身份出场的遭遇</h3>'+spawnRooms(cls.soldierEncounterIds);
    if(bossPool.length){
      variants+=`<h3>机关首领半血词缀</h3><p>${captains.tiers[level].bossTrigger?'本档在对应终章战中触发。':'从花衣小丑起在对应终章战中触发。'}</p>`+bossPool.map(k=>ref('affix',k)).join(' ');
    }else if(!cls.cannotBeElite&&cls.trashAffixIds?.length){
      variants+='<h3>杂兵形态可获得的词缀</h3>'+cls.trashAffixIds.filter(k=>allowed.includes(k)).map(k=>ref('affix',k)).join(' ');
    }
    if(!cls.cannotBeElite&&['captain','mixed'].includes(cls.classification))variants+=`<p class="gap"><a href="${url('monsters','',{tab:'affixes'})}">查本档邪异词缀与应对 ${icon('arrow-right')}</a></p>`;
    const skillRows=x.abilities.map(a=>{
      const relatedRules=currentRules.filter(r=>r.abilityId===a.id);
      return skills({abilities:[a]})+(relatedRules.length?`<div class="battle-note">${relatedRules.map(r=>`<p><b>${e(r.label)}</b> · ${e(ruleText(r))}</p>`).join('')}</div>`:'');
    }).join('');
    const fieldTable=rows=>rows?.length?`<div class="facts">${rows.map(r=>tag(r.label+' '+r.value)).join('')}</div>`:'';
    root.innerHTML=`<a class="back" href="${url('monsters')}">${icon('arrow-left')} 怪物与首领</a>`+title(x.name,x.summary)+tierControls()+
      group(levelName(level)+' · 单位强度',percentPanel(unit)+list(unit.notes))+
      group('本体机制与难度条件',unitRules(unit))+
      group('身份与邪异效果',variants)+
      group('应对方法',list(x.strategy?.length?x.strategy:[x.tip]))+
      group('技能与机制',skillRows||'<p class="hint">单位配置未列出独立技能。</p>')+
      group('单位基础属性与成长',`<h3>单位模板${unit.level!=null?' · 配置等级 '+unit.level:''}</h3>${fieldTable(unit.base)||facts(Object.entries(x.stats).map(([k,v])=>k+' '+v))}${unit.growth?.length?'<h3>单位每级成长</h3>'+fieldTable(unit.growth):''}`)+
      group('相关单位',[...(x.parentId?[x.parentId]:[]),...(x.summonIds||[])].map(k=>ref('monster',k)).join(' '))+
      group('出现的遭遇',spawnRooms(x.encounterIds))+
      sourceLinks([{label:'单位原始配置',url:x.source},{label:'难度参数定义',url:rules.sources.find(s=>s.url.includes('schemas'))?.url},...(x.additionalSources||[]).map(url=>({label:'补充来源',url}))]);
    bindTier();
  }
  function affix(x){
    const active=captains.tiers[level].affixIds.includes(x.id);
    const bosses=Object.entries(captains.units).filter(([,v])=>v.bossAffixIds.includes(x.id)).map(([k])=>ref('monster',k));
    root.innerHTML=`<a class="back" href="${url('monsters','',{tab:'affixes'})}">${icon('arrow-left')} 邪异词缀</a>`+title(x.name,x.en)+tierControls()+
      group('生效条件',facts([levelName(x.minLevel)+'起',active?'本档已进入词缀池':'本档尚未开放',x.allowedOnTrash?'允许出现在杂兵上':'不可施加于杂兵'])+`<p class="gap">${e(x.description)}</p>`)+
      group('词缀参数',facts(x.values.map(v=>v.label+' '+v.value)))+
      group('应对方法',`<p>${e(x.tactic)}</p>`)+
      group('可在半血获得此词缀的机关首领',bosses.length?bosses.join(' '):'<p class="hint">六个机关首领的半血词缀池均未列入这项能力。</p>')+
      `<p class="hint">${e(x.translation)}</p>`+sourceLinks(captains.sources.slice(0,2).map((url,i)=>({url,label:i?'模式配置':'词缀配置'})));
    bindTier();
  }
  if(page==='difficulties'){overview();return;}
  if(page==='monsters'){directory();return;}
  const record=({monster:enemies,encounter:rooms,affix:affixes})[page]?.get(id);
  if(!record){root.innerHTML=title('找不到这个条目')+`<a href="#/monsters">返回怪物与首领</a>`;return;}
  if(page==='encounter')encounter(record);else if(page==='monster')monster(record);else affix(record);
};
