'use strict';
window.renderWorld=(root,c,page,id,params)=>{
  const {data,maps,levels,path,icon,title,back,group,matches,src,escape:e}=c;
  const pagename={monsters:'怪物与首领',events:'小游戏与事件',achievements:'成就攻略'};
  const asList=v=>Array.isArray(v)?v:v?[v]:[];
  const list=v=>asList(v).length?`<ul>${asList(v).map(x=>`<li>${e(x)}</li>`).join('')}</ul>`:'';
  const related=(section,type,ids=[])=>ids.map(id=>{const x=maps[section].get(id);return x?`<a class="chip" href="${path(type,id)}">${e(x.name)}</a>`:'';}).join(' ');
  const label=v=>v==null?'':levels[v]||String(v);
  function browse(){
    let mode=page==='monsters'&&params.get('tab')==='encounters'?'encounters':page;
    let query='',category='',max=48;
    function layout(){
      const cat=[...new Set(data[mode].map(x=>x.category).filter(Boolean))];
      root.innerHTML=title(pagename[page],{monsters:'查询敌人的出场遭遇、技能和首领机制。',events:'查看六种常规奖励事件的操作、得分与队伍分工，以及特殊事件的触发记录。',achievements:'按游戏判定核对目标、难度和队员进度。'}[page])+
        (page==='events'?'<div class="event-banner" role="img" aria-label="迷乱奇境游乐场"></div>':page==='monsters'?'<div class="monster-banner" role="img" aria-label="迷乱奇境战斗场景"></div>':'')+
        `<div class="toolbar">${page==='monsters'?`<button class="tab ${mode==='monsters'?'on':''}" data-mode="monsters">按怪物</button><button class="tab ${mode==='encounters'?'on':''}" data-mode="encounters">按遭遇</button>`:''}<label class="input-wrap">${icon('search')}<input id="worldq" type="search" placeholder="输入名称或关键词" aria-label="筛选条目"></label><label>分类 <select id="category"><option value="">全部</option>${cat.map(v=>`<option>${e(v)}</option>`).join('')}</select></label><span class="count" id="worldcount"></span></div><div id="worldgrid"></div>`;
      root.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;history.replaceState(null,'','#/monsters'+(mode==='encounters'?'?tab=encounters':''));query='';category='';max=48;layout();});
      const q=root.querySelector('#worldq');q.value=query;q.oninput=()=>{query=q.value;max=48;draw();};
      const catSel=root.querySelector('#category');catSel.value=category;catSel.onchange=()=>{category=catSel.value;max=48;draw();};draw();
    }
    function draw(){
      const rows=data[mode].filter(x=>(!category||category===x.category)&&matches(x,query,[x.summary,...(x.abilities||[]).map(a=>a.name)].join(' ')));
      if(mode==='monsters')rows.sort((a,b)=>Number(!a.category.includes('首领'))-Number(!b.category.includes('首领')));
      const type={monsters:'monster',encounters:'encounter',events:'event',achievements:'achievement'}[mode];
      root.querySelector('#worldcount').textContent=rows.length+' 个条目';
      root.querySelector('#worldgrid').innerHTML=rows.length?`<div class="grid">${rows.slice(0,max).map(x=>`<a class="tile" href="${path(type,x.id)}"><div class="rowhead"><span class="tag">${e(x.category)}</span><i class="bi bi-chevron-right muted"></i></div><h3>${e(x.name)}</h3><p class="clamp">${e(x.summary||x.requirements?.join('；')||'')}</p></a>`).join('')}</div>${rows.length>max?`<div class="pagebar"><button class="action" id="more-world">继续显示（${max} / ${rows.length}）</button></div>`:''}`:'<p class="empty">没有符合条件的条目。</p>';
      const more=root.querySelector('#more-world');if(more)more.onclick=()=>{max+=48;draw();};
    }layout();
  }
  if(page in pagename){browse();return;}
  const type={monster:'monsters',encounter:'encounters',event:'events',achievement:'achievements'}[page], x=maps[type].get(id);
  const parent=page==='encounter'?'monsters?tab=encounters':type;
  if(!x){root.innerHTML=title('找不到这个条目')+back('home','返回图鉴总览');return;}
  let html=back(parent,page==='encounter'?'遭遇列表':pagename[type])+`<div class="pagehead"><div class="minirow"><span class="tag">${e(x.category)}</span><span class="hint">${e(x.en||'')}</span></div><h1>${e(x.name)}</h1><p>${e(x.summary||'')}</p></div>`;
  function skills(abilities){return asList(abilities).map(a=>`<article class="lineitem"><h3>${e(a.name)}</h3><p>${e(a.description||'')}</p>${(a.values||[]).length?`<div class="facts">${a.values.map(v=>`<span class="tag">${e(v.label)} ${e(v.value)}</span>`).join('')}</div>`:''}${[['前兆',a.telegraph],['目标',a.target],['打断',a.interrupt],['应对',a.counter]].filter(([,v])=>typeof v==='string'&&v).map(([k,v])=>`<p class="hint"><b>${k}</b> · ${e(v.replace(/^[^：]{1,7}：/,''))}</p>`).join('')}</article>`).join('');}
  if(page==='monster'){
    html+=group('应对方法',list(x.strategy?.length?x.strategy:x.tip));
    html+=group('技能与机制',skills(x.abilities)||'<p class="hint">单位配置未列出独立技能。</p>');
    html+=group('单位属性',`<div class="facts">${Object.entries(x.stats||{}).map(([k,v])=>`<span class="tag">${e(k)} ${e(v)}</span>`).join('')}</div><p class="hint">${e(x.basis||'')}</p>`);
    html+=group('相关单位',related('monsters','monster',[...(x.parentId?[x.parentId]:[]),...(x.summonIds||[])]))+group('出现的遭遇',related('encounters','encounter',x.encounterIds));
  }else if(page==='encounter'){
    html+=group('遭遇与打法',`<div class="facts">${(x.stages||[]).map(k=>`<span class="tag">${e(k)}</span>`).join('')}${x.duration?`<span class="tag">配置时限 ${e(x.duration)} 秒</span>`:''}${x.minAscension!=null?`<span class="tag">${e(label(x.minAscension))}起</span>`:''}</div><p class="gap">${e(x.tip||'')}</p>`);
    html+=group('登场敌人与召唤物',related('monsters','monster',x.monsterIds))+group('小游戏规则',related('events','event',x.eventId?[x.eventId]:[]));
  }else if(page==='event'){
    html+=group('进入与操作',`<div class="facts">${(x.stages||[]).map(k=>`<span class="tag">${e(k)}</span>`).join('')}${x.duration?`<span class="tag">${e(x.duration)} 秒</span>`:''}</div>`+list(x.rules))+group('得分、胜负与奖励',list(x.scoring))+group('队伍分工与提示',list(x.tip))+group('事件技能',skills(x.abilities))+group('对应遭遇',related('encounters','encounter',[x.encounterId||x.id]));
  }else{
    html+=`<div class="toolbar"><a class="action primary" href="#/profiles?achievement=${encodeURIComponent(id)}">${icon('clipboard-check')} 登记队员进度</a></div>`;
    html+=group('完成条件',list(x.requirements)+(x.minAscension!=null?`<p class="hint">最低难度 · ${e(label(x.minAscension))}</p>`:'')+(x.chapterGate?'<p class="hint">有活动章节解锁条件。</p>':''));
    html+=group('攻略与判定',list(x.tip));
    const pairs=[['items','item',x.itemIds||x.relatedItemIds],['heroes','hero',x.heroIds],['events','event',x.eventIds],['monsters','monster',x.monsterIds],['encounters','encounter',x.encounterIds]];
    let links=pairs.map(([k,t,ids])=>related(k,t,ids)).join('');
    if(/antique|craft/.test(id))links+='<a class="chip" href="#/items?tab=antiques">全部古董配方</a>';
    if(/hero/.test(id))links+='<a class="chip" href="#/heroes">英雄强度与物品池</a>';
    if(/souvenir/.test(id))links+='<a class="chip" href="#/items?category=纪念品">纪念品与英雄归属</a>';
    if(!links&&/ascension|cogliacci/.test(id))links=related('monsters','monster',['npc_dota_boss_cogliacci']);
    html+=group('相关条目',links);
  }
  html+=`<div class="sources">客户端 7022 · ${x.source?.startsWith('https://')?src(x.source,'配置原文'):src(c.gameSources.configuration,'模式配置')}${(x.additionalSources||[]).filter(u=>typeof u==='string'&&u.startsWith('https://')).map((u,i)=>src(u,'补充来源 '+(i+1))).join('')}</div>`;root.innerHTML=html;
};
