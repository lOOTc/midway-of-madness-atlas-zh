'use strict';
(() => {
  const data = window.ATLAS;
  const main = document.querySelector('#main');
  if (!data) { main.innerHTML = '<h1>图鉴数据未能载入</h1><p>请保持 index.html 与 data 目录在同一位置，重新打开网页。</p>'; return; }
  const levels = ['小丑','王牌小丑','宫廷小丑','花衣小丑','木偶王','疯魔'];
  const nav = [
    ['home','图鉴总览','compass-fill','导航'],
    ['heroes','英雄强度榜','shield-shaded','通关图鉴'],['teams','四人阵容','people-fill'],['items','装备与古董','gem'],
    ['difficulties','关卡与难度','map-fill'],['monsters','怪物与首领','fire'],['events','小游戏与事件','dice-5-fill'],['achievements','成就攻略','trophy-fill'],
    ['profiles','车队档案','journal-bookmark-fill','我的车队'],['sources','数据与版本','layers-fill']
  ];
  const uniquePage = {hero:'heroes',item:'items',monster:'monsters',encounter:'difficulties',affix:'monsters',event:'events',achievement:'achievements'};
  const types = [
    ['heroes','hero','英雄'],['items','item','物品'],['monsters','monster','怪物'],['encounters','encounter','遭遇'],
    ['events','event','事件'],['achievements','achievement','成就']
  ];
  const maps = Object.fromEntries(types.map(([k])=>[k,new Map(data[k].map(x=>[x.id,x]))]));
  const escape = x => String(x ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const icon = n => `<i aria-hidden="true" class="bi bi-${escape(n)}"></i>`;
  const path = (type,id='') => '#/'+type+(id?'/'+encodeURIComponent(id):'');
  const go = (type,id) => { location.hash = String(type).startsWith('#/')?type:path(type,id); };
  const link = (type,id,label) => `<a href="${path(type,id)}">${escape(label)}</a>`;
  const img = (x,cls='art') => {
    const url=x?.image || '';
    return url?`<img class="${escape(cls)}" src="${escape(url)}" alt="" loading="lazy" decoding="async">`:`<span class="placeholder ${escape(cls)}">${icon('gem')}</span>`;
  };
  document.addEventListener('error',e=>{
    const node=e.target;
    if(node.tagName==='IMG' && !node.dataset.fallback){
      const s=document.createElement('span');s.className='placeholder '+node.className;s.innerHTML=icon(node.classList.contains('art')?'gem':'shield-shaded');node.replaceWith(s);
    }
  },true);
  const heroLink = id => link('hero',id,maps.heroes.get(id)?.name||id);
  const chip = (id,number=1) => { const x=maps.items.get(id);return x?`<a class="itemchip" href="${path('item',id)}">${img(x)}${escape(x.name)}${number>1?' ×'+number:''}</a>`:escape(id); };
  const grade = s => `<span class="grade ${escape(s)}">${escape(s||'—')}</span>`;
  const title = (name,sub='') => `<div class="pagehead"><h1>${escape(name)}</h1>${sub?`<p>${escape(sub)}</p>`:''}</div>`;
  const back = (page,label) => `<a class="back" href="${path(page)}">${icon('arrow-left')} ${escape(label)}</a>`;
  const group = (name,html) => html?`<section class="detailbox"><h2>${escape(name)}</h2>${html}</section>`:'';
  const options = (labels,selected=0) => labels.map((v,i)=>`<option value="${i}" ${Number(selected)===i?'selected':''}>${escape(v)}</option>`).join('');
  const norm = s => String(s??'').normalize('NFKC').toLowerCase().replace(/[\s_\-’']/g,'');
  const matches = (x,q,extra='') => !q || norm([x.name,x.en,x.id,...(x.aliases||[]),extra].join(' ')).includes(norm(q));
  const repo = 'https://github.com/SteamTracking/GameTracking-Dota2/tree/c0aed141f65e';
  const gameSources={configuration:repo+'/game/dota/pak01_dir/scripts',npc:repo+'/game/dota_addons/dark_carnival/scripts/npc',official:'https://store.steampowered.com/news/app/570/view/689775938650508005?l=schinese'};
  const src = (href,label)=>`<a href="${escape(href)}" target="_blank" rel="noopener noreferrer">${escape(label)} ${icon('arrow-up-right')}</a>`;
  const ctx={data,maps,levels,escape,go,path,icon,img,grade,heroLink,chip,title,back,group,options,matches,src,gameSources};
  document.querySelector('#side').innerHTML=`<a class="brand" href="#/home"><img src="assets/mark.png" alt=""><div><strong>迷乱奇境</strong><small>MIDWAY OF MADNESS</small></div></a>${nav.map(([k,n,i,g])=>`${g?`<div class="navgroup">${g}</div>`:''}<a class="navlink" href="#/${k}" data-page="${k}">${icon(i)} ${n}</a>`).join('')}<div class="edition"><small>DOTA 2 · PVE</small>客户端 7022 · 简体中文</div>`;
  const toggleNav = on => {document.body.classList.toggle('navopen',on);document.querySelector('#shade').hidden=!on;document.querySelector('#menu').setAttribute('aria-expanded',String(on));};
  document.querySelector('#menu').onclick=()=>toggleNav(!document.body.classList.contains('navopen'));
  document.querySelector('#side').addEventListener('click',e=>{if(e.target.closest('a'))toggleNav(false)});
  document.querySelector('#shade').onclick=()=>toggleNav(false);
  const dialog=document.querySelector('#search-dialog'), q=document.querySelector('#global-q'), results=document.querySelector('#results');
  function search(){
    const query=q.value.trim();
    if(!query){results.innerHTML='<p class="hint">搜索所有英雄、装备、怪物、遭遇、小游戏与成就。</p>';return;}
    const found=types.flatMap(([key,type,label])=>data[key].filter(x=>matches(x,query)).map(x=>({x,type,label})));
    for(const x of data.captains.affixes)if(matches(x,query,'邪异词缀'))found.push({x,type:'affix',label:'精英词缀'});
    found.sort((a,b)=>Number(!norm(a.x.name).startsWith(norm(query)))-Number(!norm(b.x.name).startsWith(norm(query))));
    results.innerHTML=`<p class="hint">${found.length?`找到 ${found.length} 个条目${found.length>60?'，显示前 60 个':''}`:'没有找到对应条目，请试试其他名称。'}</p>`+found.slice(0,60).map(({x,type,label})=>`<a class="result" href="${path(type,x.id)}"><span>${escape(x.name)} <small>${escape(x.en||'')}</small></span><small>${label}</small></a>`).join('');
  }
  function openSearch(){if(!dialog.open)dialog.showModal();q.value='';search();q.focus();}
  document.querySelector('#open-search').onclick=openSearch;document.querySelector('#close-search').onclick=()=>dialog.close();q.oninput=search;
  results.onclick=e=>{if(e.target.closest('a'))dialog.close()};
  q.onkeydown=e=>{if(e.key==='Enter')results.querySelector('a')?.click()};
  document.addEventListener('keydown',e=>{if(e.key==='/'&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)){e.preventDefault();openSearch();}if(e.key==='Escape')toggleNav(false);});
  const getTier=(h,i)=>{const r=h.tiers?.[i];return typeof r==='string'?{grade:r,reason:h.reason}:r||{grade:h.tier||'—',reason:h.reason};};
  ctx.getTier=getTier;
  function home(){
    const ranked=[...data.heroes].sort((a,b)=>'SABCD'.indexOf(getTier(a,4).grade)-'SABCD'.indexOf(getTier(b,4).grade));
    const feature=maps.items.get('item_dc_trident')||data.items.find(i=>i.recipes?.length);
    const quick=[['heroes','shield-shaded','查英雄','强度、技能与随机池',''],['teams','people-fill','配四人阵容','通关率与队友搭配','green'],['achievements','trophy-fill','刷成就','条件、打法与队员进度','purple']];
    main.innerHTML=`<section class="banner"><div><div class="cap">MIDWAY OF MADNESS</div><h1>迷乱奇境图鉴</h1><p>从挑选英雄到击败木偶王的四人通关手册</p><div class="meta"><span class="pill"><span class="dot"></span> 客户端 7022</span><span>2026.12.10 更新</span></div></div></section>
    <section class="quick" aria-label="快速入口">${quick.map(([k,i,n,s,c])=>`<a href="#/${k}"><span class="qicon ${c}">${icon(i)}</span><span><b>${n}</b><small>${s}</small></span><em>${icon('arrow-right')}</em></a>`).join('')}</section>
    <div class="homegrid"><section class="panel"><div class="panelhead"><h2><span class="section-icon">${icon('bar-chart-fill')}</span>英雄强度榜</h2><a class="more" href="#/heroes?level=4">完整榜单 ${icon('chevron-right')}</a></div><p class="hint">木偶王难度 · 四人稳定通关机制评级</p>${ranked.slice(0,4).map(h=>`<a class="previewrow" href="${path('hero',h.id)}?level=4">${img(h,'avatar')}<b>${escape(h.name)}</b><small>${escape(h.role||'')}</small>${grade(getTier(h,4).grade)}</a>`).join('')}</section>
    <section class="panel"><div class="panelhead"><h2><span class="section-icon">${icon('gem')}</span>隐藏古董配方</h2><a class="more" href="#/items?tab=antiques">全部古董 ${icon('chevron-right')}</a></div>${feature?`<a class="featureitem" href="${path('item',feature.id)}">${img(feature)}<span><b>${escape(feature.name)}</b><small>${escape(feature.en||'')} · ${feature.recipes.length} 条合成路线</small></span></a><p class="hint">其中一条路线</p><div class="recipeline">${(feature.recipes[0]?.ingredients||[]).map(id=>chip(id)).join('<span>+</span>')}</div><p class="gap"><a class="more" href="${path('item',feature.id)}">展开材料与卷轴费用 ${icon('arrow-right')}</a></p>`:''}</section></div>
    <section class="homeextras"><h2 class="sectiontitle">探索图鉴</h2><div class="grid">${[['difficulties','map-fill','关卡与难度','六档敌人强度、关卡轮次与首领机制'],['monsters','fire','怪物与首领',data.monsters.length+' 种单位 · 查队长、词缀和技能'],['events','dice-5-fill','小游戏与事件','查看操作、计分与组队分工'],['profiles','journal-bookmark-fill','车队档案','核对队友的英雄通关和成就进度']].map(([k,i,n,s])=>`<a class="tile" href="#/${k}"><i class="tile-icon bi bi-${i}"></i><h3>${n}</h3><p>${s}</p></a>`).join('')}</div></section>`;
  }
  function sources(){
    main.innerHTML=title('数据与版本','2026 年 12 月 10 日 · 图鉴基线 7022 · 关卡与难度复核至 7023')+group('游戏资料',`<p>英雄名单、技能覆盖、商店与物品池、遭遇、奖励轮次及成就按同一客户端提交整理。名称使用官方简体中文，个别缺少译文的条目保留英文或标注译名来源。</p><div class="sources">${src(gameSources.official,'官方更新公告')}${src(gameSources.configuration,'7022 模式配置')}${src(gameSources.npc,'单位、技能与装备')}</div>`)+group('评级与对局统计','<p>英雄 S–D 为四人通关机制评级，各难度分别评估清怪、首领输出、生存救场及成型依赖。实测阵容来自有胜负结果的公开对局；查询窗口、样本规模与归属见阵容页。</p><div class="sources">'+src('https://www.opendota.com/explorer','OpenDota Explorer')+'<a href="#/teams">查看实测榜</a></div>')+group('关卡、队长与首领',`<p>客户端 7023（Steam Build 27279890）与 7022 的相关模式、刷怪与单位配置已核对。技能的多列数值依原配置保留；按挑战难度触发的条件在对应单位页列出。</p><div class="sources">${data.difficulty_rules.sources.map(r=>src(r.url,r.label)).join('')}</div>`)+group('图片与图标','游戏宣传画、英雄和物品图像来自 Valve。界面使用 Bootstrap Icons。<div class="sources">'+src('https://www.dota2.com/cosmicchaos?l=schinese','活动官网')+src('https://icons.getbootstrap.com/','Bootstrap Icons')+'</div>');
  }
  function render(){
    const raw=location.hash.replace(/^#\/?/,'')||'home', [parts,query='']=raw.split('?'), [page,encoded='']=parts.split('/');
    let id;try{id=decodeURIComponent(encoded);}catch{id='';}
    const navpage=uniquePage[page]||page,label=nav.find(n=>n[0]===navpage)?.[1]||'页面未找到';
    document.querySelector('#crumb').textContent=label;document.title=label+' · 迷乱奇境图鉴';
    document.querySelectorAll('.navlink').forEach(a=>{a.classList.toggle('active',a.dataset.page===navpage);if(a.dataset.page===navpage)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
    main.replaceChildren();toggleNav(false);window.scrollTo(0,0);const params=new URLSearchParams(query);
    if(page==='home')home();
    else if(page==='sources')sources();
    else if(page==='teams')window.renderTeams(main,ctx);
    else if(page==='profiles')window.renderProfiles(main,ctx,params);
    else if(['heroes','hero','items','item'].includes(page))window.renderCatalog(main,ctx,page,id,params);
    else if(['difficulties','monsters','monster','encounter','affix'].includes(page))window.renderBattle(main,ctx,page,id,params);
    else if(['events','event','achievements','achievement'].includes(page))window.renderWorld(main,ctx,page,id,params);
    else main.innerHTML=title('页面未找到')+back('home','返回图鉴总览');
    const heading=main.querySelector('h1');if(heading)document.title=page==='home'?'迷乱奇境图鉴 · Dota 2':heading.textContent+' · 迷乱奇境图鉴';
  }
  document.querySelector('.skip').onclick=e=>{e.preventDefault();main.focus()};
  window.addEventListener('hashchange',render);render();
})();
