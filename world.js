'use strict';
window.renderWorld=(root,c,page,id,params)=>{
  const {data,maps,levels,path,icon,title,back,group,matches,src,escape:e}=c;
  const pagename={events:'小游戏与事件',achievements:'成就攻略'};
  const asList=v=>Array.isArray(v)?v:v?[v]:[];
  const list=v=>asList(v).length?`<ul>${asList(v).map(x=>`<li>${e(x)}</li>`).join('')}</ul>`:'';
  const related=(section,type,ids=[])=>ids.map(id=>{const x=maps[section].get(id);return x?`<a class="chip" href="${path(type,id)}">${e(x.name)}</a>`:'';}).join(' ');
  const label=v=>v==null?'':levels[v]||String(v);
  function browse(){
    const mode=page;
    let query='',category='',max=48;
    function layout(){
      const cat=[...new Set(data[mode].map(x=>x.category).filter(Boolean))];
      root.innerHTML=title(pagename[page],{events:'查看六种常规奖励事件的操作、得分与队伍分工，以及特殊事件的触发记录。',achievements:'按游戏判定核对目标、难度和队员进度。'}[page])+
        (page==='events'?'<div class="event-banner" role="img" aria-label="迷乱奇境游乐场"></div>':'')+
        `<div class="toolbar"><label class="input-wrap">${icon('search')}<input id="worldq" type="search" placeholder="输入名称或关键词" aria-label="筛选条目"></label><label>分类 <select id="category"><option value="">全部</option>${cat.map(v=>`<option>${e(v)}</option>`).join('')}</select></label><span class="count" id="worldcount"></span></div><div id="worldgrid"></div>`;
      const q=root.querySelector('#worldq');q.value=query;q.oninput=()=>{query=q.value;max=48;draw();};
      const catSel=root.querySelector('#category');catSel.value=category;catSel.onchange=()=>{category=catSel.value;max=48;draw();};draw();
    }
    function draw(){
      const rows=data[mode].filter(x=>(!category||category===x.category)&&matches(x,query,[x.summary,...(x.abilities||[]).map(a=>a.name)].join(' ')));
      const type={events:'event',achievements:'achievement'}[mode];
      root.querySelector('#worldcount').textContent=rows.length+' 个条目';
      root.querySelector('#worldgrid').innerHTML=rows.length?`<div class="grid">${rows.slice(0,max).map(x=>`<a class="tile" href="${path(type,x.id)}"><div class="rowhead"><span class="tag">${e(x.category)}</span><i class="bi bi-chevron-right muted"></i></div><h3>${e(x.name)}</h3><p class="clamp">${e(x.summary||x.requirements?.join('；')||'')}</p></a>`).join('')}</div>${rows.length>max?`<div class="pagebar"><button class="action" id="more-world">继续显示（${max} / ${rows.length}）</button></div>`:''}`:'<p class="empty">没有符合条件的条目。</p>';
      const more=root.querySelector('#more-world');if(more)more.onclick=()=>{max+=48;draw();};
    }layout();
  }
  if(page in pagename){browse();return;}
  const type={event:'events',achievement:'achievements'}[page], x=maps[type].get(id);
  const parent=type;
  if(!x){root.innerHTML=title('找不到这个条目')+back('home','返回图鉴总览');return;}
  let html=back(parent,pagename[type])+`<div class="pagehead"><div class="minirow"><span class="tag">${e(x.category)}</span><span class="hint">${e(x.en||'')}</span></div><h1>${e(x.name)}</h1><p>${e(x.summary||'')}</p></div>`;
  function skills(abilities){return asList(abilities).map(a=>`<article class="lineitem"><h3>${e(a.name)}</h3><p>${e(a.description||'')}</p>${(a.values||[]).length?`<div class="facts">${a.values.map(v=>`<span class="tag">${e(v.label)} ${e(v.value)}</span>`).join('')}</div>`:''}${[['前兆',a.telegraph],['目标',a.target],['打断',a.interrupt],['应对',a.counter]].filter(([,v])=>typeof v==='string'&&v).map(([k,v])=>`<p class="hint"><b>${k}</b> · ${e(v.replace(/^[^：]{1,7}：/,''))}</p>`).join('')}</article>`).join('');}
  if(page==='event'){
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
