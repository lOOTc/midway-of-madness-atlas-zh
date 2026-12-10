'use strict';
window.renderCatalog = (root,c,page,id,params)=>{
  const {data,maps,levels,path,icon,img,grade,heroLink,chip,title,back,group,options,matches,src,gameSources,getTier,escape:e}=c;
  const cats = ['普通装备','古董','纪念品','额外纪念品'];
  const pools = h => h.poolGroups?.length?h.poolGroups:Object.entries(h.pools||{}).map(([key,ids],i)=>({key,label:cats[i],ids}));
  const antiques = new Set(data.heroes.flatMap(h=>h.pools.antiques||[]));
  const official = `<div class="sources">客户端 7022 · ${src(gameSources.npc,'技能与装备配置')}${src(gameSources.configuration,'英雄物品池')}</div>`;
  const level0 = Number(params.get('level')??4);
  let lev = Number.isInteger(level0)&&level0>=0&&level0<6?level0:4;
  const levelControl=()=>`<label>难度 <select id="level">${options(levels,lev)}</select></label>`;
  const input=(placeholder)=>`<label class="input-wrap">${icon('search')}<input id="filter" type="search" aria-label="${placeholder}" placeholder="${placeholder}"></label>`;
  function paged(list,draw,target,batch=48){
    let limit=batch;
    function update(){target.innerHTML=list.length?`<div class="grid">${list.slice(0,limit).map(draw).join('')}</div>`:'<p class="empty">没有符合条件的条目。</p>';if(limit<list.length){target.insertAdjacentHTML('beforeend',`<div class="pagebar"><button class="action" id="more">继续显示（${limit} / ${list.length}）</button></div>`);target.querySelector('#more').onclick=()=>{limit+=batch;update();};}}update();
  }
  const itemLink=(id)=>{const x=maps.items.get(id);return x?`<a href="${path('item',id)}">${e(x.name)}</a>`:e(id);};
  const counts=ids=>{const m=new Map();(ids||[]).forEach(x=>m.set(x,(m.get(x)||0)+1));return m;};
  const role=h=>Array.isArray(h.role)?h.role.join(' / '):h.role||'';
  const textValue=v=>Array.isArray(v)?v.join('；'):typeof v==='string'?v:'';
  if(page==='heroes'){
    root.innerHTML=title('英雄强度榜','按难度评估四人通关稳定性。点击英雄查看评级理由、技能改动与随机物品池。')+`<div class="toolbar">${input('筛选英雄名、英文名或简称')}${levelControl()}<span class="count" id="counter"></span></div><details><summary>S–D 评级口径</summary><p class="hint">S 优先围绕其组队；A 能稳定胜任岗位；B 需要补足装备或队伍条件；C 对配合和执行要求高；D 在该难度下难以稳定完成岗位任务。各档按机制判断，不设人数配额。</p></details><div id="hero-list"></div>`;
    function draw(){
      const q=root.querySelector('#filter').value, filtered=data.heroes.filter(h=>matches(h,q,role(h)));
      root.querySelector('#counter').textContent=filtered.length+' 名英雄 · 机制评级';
      root.querySelector('#hero-list').innerHTML='SABCD'.split('').map(g=>{
        const hs=filtered.filter(h=>getTier(h,lev).grade===g);if(!hs.length)return '';
        return `<section class="list-group"><h2>${grade(g)} <span class="hint">${hs.length} 名英雄</span></h2><div class="grid hero-grid">${hs.map(h=>`<a class="tile hero-card" href="${path('hero',h.id)}?level=${lev}">${img(h,'portrait')}<div class="info"><div class="rowhead"><h3>${e(h.name)}</h3></div><small>${e(role(h))}</small><p class="clamp">${e(getTier(h,lev).reason||h.reason)}</p></div></a>`).join('')}</div></section>`;
      }).join('')||'<p class="empty">没有找到符合条件的英雄。</p>';
    }
    root.querySelector('#filter').oninput=draw;root.querySelector('#level').onchange=ev=>{lev=Number(ev.target.value);history.replaceState(null,'','#/heroes?level='+lev);draw();};draw();return;
  }
  if(page==='hero'){
    const h=maps.heroes.get(id);if(!h){root.innerHTML=title('未找到这名英雄')+back('heroes','返回英雄榜');return;}
    function skill(a){
      const upgrades=(a.upgrades||[]).map(u=>`<p class="hint"><b>${e(u.name)}</b> · ${e(u.effect)}</p>`).join('');
      const compare=(a.numbers||[]).filter(n=>n.normal!==n.mode);
      const change=a.change&&a.change!==a.base?a.change:'';
      const note=a.note&&a.note!==a.base&&a.note!==change?a.note:'';
      return `<article class="lineitem"><h3>${e(a.name||a.id)}</h3>${a.base?`<p class="hint">常规${a.baseName&&a.baseName!==a.name?' · '+e(a.baseName):''} · ${e(textValue(a.base))}</p>`:''}${change?`<p><b>迷乱奇境</b> · ${e(change)}</p>`:''}${note?`<p>${e(note)}</p>`:''}${compare.length?`<div class="tablewrap"><table class="skill-diff"><thead><tr><th>参数</th><th>常规</th><th>迷乱奇境</th></tr></thead><tbody>${compare.map(n=>`<tr><td>${e(n.label)}</td><td>${e(n.normal||'—')}</td><td>${e(n.mode)}</td></tr>`).join('')}</tbody></table></div>`:''}${upgrades}</article>`;
    }
    function detail(){
      root.innerHTML=back('heroes?level='+lev,'英雄强度榜')+`<div class="detailhead">${img(h,'avatar')}<div><div class="hint">${e(h.en)} · ${e(role(h))}</div><h1>${e(h.name)}</h1><div class="pills">${(h.aliases||[]).slice(0,5).map(a=>`<span class="tag">${e(a)}</span>`).join('')}</div></div></div><div class="toolbar">${levelControl()}<a class="action" href="${path('teams',h.id)}">${icon('people-fill')} 用此英雄配队</a><a class="action" href="#/profiles?hero=${encodeURIComponent(h.id)}">${icon('clipboard-check')} 记录通关</a></div>
        ${group('通关评级',`<div class="minirow">${grade(getTier(h,lev).grade)}<b>${levels[lev]}</b><span class="tag">机制初评</span></div><p>${e(getTier(h,lev).reason)}</p>${h.summary?`<p class="gap">${e(textValue(h.summary))}</p>`:''}${h.build?`<p class="hint">出装与配合 · ${e(textValue(h.build))}</p>`:''}${h.buildItemIds?.length?`<div class="pills gap">${h.buildItemIds.map(i=>chip(i)).join('')}</div>`:''}${h.unlock?`<p class="hint">解锁 · ${e(textValue(h.unlock))}</p>`:''}${lev===5?'<p class="hint">疯魔以初入层为评级参照。更高层数需另看实战记录。</p>':''}`)}
        ${group('技能改动',(h.abilities||[]).map(skill).join('')||'<p class="hint">未读取到本模式特殊技能。</p>')}
        ${group('英雄随机物品池',pools(h).map((g,i)=>`<article class="lineitem"><h3>${e(g.label||cats[i])} <small class="hint">${g.ids.length} 件</small></h3><div class="pills">${g.ids.map(x=>chip(x)).join('')}</div></article>`).join(''))}${official}`;
      root.querySelector('#level').onchange=ev=>{lev=Number(ev.target.value);history.replaceState(null,'',path('hero',id)+'?level='+lev);detail();};
    }detail();return;
  }
  if(page==='items'){
    let tab=params.get('tab')||'all', inventory=new Map(),query='',category=params.get('category')||'';
    const recipeItems=data.items.filter(x=>x.recipes?.length);
    const components=[...new Set(recipeItems.flatMap(x=>x.recipes.flatMap(r=>r.ingredients)))].map(id=>maps.items.get(id)).filter(Boolean).sort((a,b)=>a.name.localeCompare(b.name,'zh'));
    function inventoryView(){
      const stock=root.querySelector('#stock');if(!stock)return;
      const comparable = recipeItems.flatMap(item=>item.recipes.map((r,i)=>{
        const required=counts(r.ingredients);
        const missing=[...required].map(([id,n])=>[id,Math.max(0,n-(inventory.get(id)||0))]).filter(([,n])=>n);
        const shared=[...required.keys()].some(id=>inventory.has(id));
        return {item,r,i,missing,shared,need:missing.reduce((n,[,k])=>n+k,0)};
      })).filter(x=>x.shared).sort((a,b)=>a.need-b.need||a.item.name.localeCompare(b.item.name,'zh'));
      stock.innerHTML=`<div class="detailbox"><h2>用现有材料反查</h2><div class="toolrow"><label>材料 <select id="mat">${components.map(x=>`<option value="${e(x.id)}">${e(x.name)}</option>`).join('')}</select></label><button class="action" id="addmat">添加一件</button></div><div class="pills gap">${[...inventory].map(([id,n])=>`<button class="chip" data-minus="${e(id)}" title="点击减一件">${e(maps.items.get(id).name)} ×${n} −</button>`).join('')}</div><div class="hint">${inventory.size?'点击已选材料可减少一件。显示单步合成，另计卷轴费用。':'选择背包中的材料，即可查看可完成的路线和还缺的部件。'}</div>${comparable.map(({item,r,i,missing})=>`<div class="lineitem">${chip(item.id)} <span class="tag">路线 ${i+1}</span> ${missing.length?'还缺 '+missing.map(([id,n])=>itemLink(id)+' ×'+n).join('、'):'<b class="yes">材料齐全</b>'} <small class="hint">卷轴 ${e(r.cost??0)} 金</small></div>`).join('')}</div>`;
      stock.querySelector('#addmat').onclick=()=>{const id=stock.querySelector('#mat').value;if(!id)return;inventory.set(id,(inventory.get(id)||0)+1);inventoryView();stock.querySelector('#mat').value=id;};
      stock.querySelectorAll('[data-minus]').forEach(b=>b.onclick=()=>{const id=b.dataset.minus;const n=inventory.get(id)-1;if(n)inventory.set(id,n);else inventory.delete(id);inventoryView();});
    }
    function show(){
      const modes=[['all','全部物品'],['antiques','古董'],['recipes','合成配方'],['reverse','材料反查']];
      root.innerHTML=title('装备与古董','查看装备效果、随机池归属和全部替代合成路线。')+`<div class="toolbar">${modes.map(([k,n])=>`<button class="tab ${k===tab?'on':''}" data-tab="${k}">${n}</button>`).join('')}</div>${tab==='reverse'?'<div id="stock"></div>':`<div class="toolbar">${input('筛选装备、古董或纪念品')}<label>来源 <select id="itemcategory"><option value="">全部</option>${(tab==='antiques'?['英雄随机古董池','池外隐藏配方','其他配置古董']:[...new Set(data.items.map(i=>i.category))]).map(k=>`<option>${e(k)}</option>`).join('')}</select></label><span id="counter" class="count"></span></div><div id="item-list"></div>`}`;
      root.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;category='';history.replaceState(null,'','#/items?tab='+tab);show();});
      if(tab==='reverse'){inventoryView();return;}
      const f=root.querySelector('#filter');f.value=query;
      const cat=root.querySelector('#itemcategory');cat.value=category;cat.onchange=()=>{category=cat.value;filter();};
      function filter(){query=f.value;const items=data.items.filter(x=>matches(x,query,x.category)&&(tab!=='antiques'||x.isAntique)&&(tab!=='recipes'||x.recipes?.length)&&(!category||(tab==='antiques'?(category==='英雄随机古董池'?antiques.has(x.id):!antiques.has(x.id)&&(category==='池外隐藏配方'?x.hidden&&x.recipes.length:!(x.hidden&&x.recipes.length))):x.category===category)));
        root.querySelector('#counter').textContent=items.length+' 件物品';paged(items,x=>`<a class="tile" href="${path('item',x.id)}"><div class="tile-hero">${img(x)}<span><b>${e(x.name)}</b><small> ${e(x.category||'')}</small></span></div><p class="clamp">${e(x.description||x.en||'')}</p></a>`,root.querySelector('#item-list'));}
      f.oninput=filter;filter();
    }show();return;
  }
  const x=maps.items.get(id);if(!x){root.innerHTML=title('未找到物品')+back('items','返回装备图鉴');return;}
  function formula(r){return [...counts(r.ingredients)].map(([id,n])=>chip(id,n)).join(' <span class="muted">+</span> ');}
  function branches(item,seen=new Set()){
    if(!item?.recipes?.length||seen.has(item.id))return '';
    const parents=new Set(seen).add(item.id);
    return item.recipes.map((r,i)=>`<div class="tree"><span class="hint">路线 ${i+1} · 卷轴 ${e(r.cost??0)} 金</span><div class="recipeline">${formula(r)}</div>${[...counts(r.ingredients).keys()].map(id=>{const child=maps.items.get(id);return child?.recipes?.length&&!parents.has(id)?`<details><summary>展开${e(child.name)}的材料</summary>${branches(child,parents)}</details>`:'';}).join('')}</div>`).join('');
  }
  const users=data.heroes.filter(h=>pools(h).some(g=>g.ids.includes(id)));
  const reverse=data.items.filter(item=>item.recipes?.some(r=>r.ingredients.includes(id)));
  const obtain=[x.acquisition||x.obtain,users.length?'已列入下方英雄的随机池。':'',x.limitedOffer?'属于限时或关卡供应清单。':'',x.recipes?.length?'可按下列配方合成。':'',reverse.length?'可作为其他装备的合成材料。':''].filter(Boolean);
  root.innerHTML=back('items','装备与古董')+`<div class="detailhead">${img(x)}<div><div class="hint">${e(x.category)} · ${e(x.en)}</div><h1>${e(x.name)}</h1></div></div>${group('效果与获取',`<p class="textlist">${e(x.description||'')}</p>${(x.stats||[]).length?`<div class="facts gap">${x.stats.map(s=>`<span class="tag">${e(s.label)} ${e(s.value)}</span>`).join('')}</div>`:''}<p class="hint">${e(obtain.join(' '))}</p>`)}${group('合成路线',branches(x))}${group('可随机到的英雄',users.length?`<div class="pills">${users.map(h=>heroLink(h.id)).join(' · ')}</div>`:'<p class="hint">当前 31 名英雄的四类随机物品池中均未列出此物品。</p>')}${reverse.length?group('可合成为',`<div class="pills">${reverse.map(t=>chip(t.id)).join('')}</div>`):''}${official}`;
};
