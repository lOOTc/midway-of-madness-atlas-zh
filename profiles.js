'use strict';
window.renderProfiles=(root,c,params)=>{
  const {data,maps,levels,escape:e,icon,title,group,options,path}=c;
  const KEY='midway-atlas.crew.v1';
  const newState=()=>({version:1,members:[],active:'',squad:[]});
  const validId=v=>typeof v==='string'&&/^[\w-]{1,80}$/.test(v);
  const newId=()=>globalThis.crypto?.randomUUID?.()||('p-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2));
  const requestedFriends=[...new Set((params.get('friends')||'').split(',').map(s=>s.trim()).filter(s=>/^[1-9]\d{0,9}$/.test(s)&&Number(s)<=4294967295))];
  const hasFriend=(s,code)=>s.members.some(p=>p.id==='steam-'+code||p.name===code);
  function parseState(text){
    const s=JSON.parse(text);
    if(s?.version!==1||!Array.isArray(s.members)||!Array.isArray(s.squad)||s.squad.length>4)throw Error('文件版本或车队结构不受支持。');
    const ids=new Set();
    const members=s.members.map(p=>{
      if(!p||!validId(p.id)||ids.has(p.id)||typeof p.name!=='string'||!p.name.trim()||p.name.length>50||!Array.isArray(p.achievements)||!p.heroes||Array.isArray(p.heroes)||typeof p.heroes!=='object')throw Error('档案中有无效的队员。');
      ids.add(p.id);
      if(p.achievements.some(id=>!maps.achievements.has(id)))throw Error('档案含无法识别的成就。');
      const heroes={};for(const [id,v] of Object.entries(p.heroes)){
        if(!maps.heroes.has(id)||!v||!Array.isArray(v.clear)||v.clear.some(l=>!Number.isInteger(l)||l<0||l>5)||!Number.isSafeInteger(v.insanity)||v.insanity<0||v.insanity>999999)throw Error('档案中有无效的通关或层数。');
        heroes[id]={clear:[...new Set(v.clear)],insanity:v.insanity};
      }
      return {id:p.id,name:p.name.trim(),achievements:[...new Set(p.achievements)],heroes};
    });
    if(s.squad.some(id=>!ids.has(id))||new Set(s.squad).size!==s.squad.length)throw Error('出战名单包含无效队员。');
    return {version:1,members,active:ids.has(s.active)?s.active:members[0]?.id||'',squad:[...s.squad]};
  }
  let storageError='',state=newState(),safe=true,flash='',focusHero=params.get('hero')||'', focusAch=params.get('achievement')||'';
  let panel=focusAch?'achievements':'heroes',level=4,compareTab='heroes';
  try{const s=localStorage.getItem(KEY);if(s)state=parseState(s);}
  catch(err){storageError='浏览器档案无法读取：'+err.message+'。可用备份恢复。';safe=false;}
  function latest(){const s=localStorage.getItem(KEY);return s?parseState(s):newState();}
  function change(fn){
    try{if(!safe)throw Error('请先导入有效档案。');const s=latest();const message=fn(s);localStorage.setItem(KEY,JSON.stringify(s));state=s;flash=typeof message==='string'?message:'';draw();}
    catch(err){flash='未保存。'+err.message;draw();}
  }
  const member=s=>s.members.find(p=>p.id===s.active);
  const heroRec=(p,id)=>p.heroes[id]||(p.heroes[id]={clear:[],insanity:0});
  const checkbox=(value,checked,attrs,label)=>`<input type="checkbox" value="${e(value)}" ${checked?'checked':''} ${attrs} aria-label="${e(label)}">`;
  const selOpts=(s)=>s.members.map(p=>`<option value="${e(p.id)}" ${p.id===s.active?'selected':''}>${e(p.name)}</option>`).join('');
  function draw(){
    const p=member(state),active=state.members.filter(p=>state.squad.includes(p.id));
    const pending=requestedFriends.filter(code=>!hasFriend(state,code));
    root.innerHTML=`<div class="profiles">${title('车队档案','在这台设备上登记每名队员的进度，选择最多四名队员对照本次刷取目标。')}
    ${requestedFriends.length?group('按 Steam 好友号加入车队',`<div class="pills">${requestedFriends.map(code=>'<span class="chip">'+e(code)+(hasFriend(state,code)?' · 已登记':'')+'</span>').join('')}</div>${pending.length?'<button type="button" class="action primary gap" id="add-friends">将 '+pending.length+' 位队员加入本机档案</button>':'<p class="hint gap">名单中的队员均已登记。</p>'}`):''}
    <div class="toolbar"><form id="new-profile" class="toolrow"><label>队员名 <input id="pname" type="text" required maxlength="50" placeholder="输入昵称"></label><button class="action primary">${icon('person-plus')} 添加队员</button></form>
    <button class="action" id="save-file">${icon('download')} 导出备份</button><button class="action" id="load-file">${icon('upload')} 导入备份</button><input id="file" type="file" accept=".json,application/json" hidden></div>
    <p class="${storageError?'bad':'hint'}" aria-live="polite">${e(flash||storageError||'进度自动保存在当前浏览器。换设备前请导出 JSON 备份。')}</p>
    ${p?`<section class="detailbox"><div class="toolbar"><label>当前队员 <select id="member">${selOpts(state)}</select></label><button class="action" id="rename">修改昵称</button><button class="action warn" id="remove">删除队员</button></div>
    <div class="pills profiletabs"><button class="tab ${panel==='heroes'?'active':''}" data-panel="heroes">英雄通关</button><button class="tab ${panel==='achievements'?'active':''}" data-panel="achievements">成就 ${p.achievements.length} / ${data.achievements.length}</button></div><div id="personal"></div></section>
    ${group('四人队伍进度对照',`<div class="pills">${state.members.map(v=>`<label class="chip chk">${checkbox(v.id,state.squad.includes(v.id),'data-squad',v.name)} ${e(v.name)}</label>`).join('')}</div>${active.length?`<div class="toolbar gap"><label>查看 <select id="compareTab"><option value="heroes" ${compareTab==='heroes'?'selected':''}>英雄通关</option><option value="achievements" ${compareTab==='achievements'?'selected':''}>成就完成</option></select></label>${compareTab==='heroes'?`<label>难度 <select id="cmpLevel">${options(levels,level)}</select></label>`:''}</div><div class="tablewrap"><table><thead><tr><th>${compareTab==='heroes'?'英雄':'成就'}</th>${active.map(v=>`<th>${e(v.name)}</th>`).join('')}</tr></thead><tbody>${(compareTab==='heroes'?data.heroes:data.achievements).map(x=>`<tr><td><a href="${path(compareTab==='heroes'?'hero':'achievement',x.id)}">${e(x.name)}</a></td>${active.map(v=>{const ok=compareTab==='heroes'?v.heroes[x.id]?.clear.includes(level):v.achievements.includes(x.id);return `<td class="${ok?'yes':'muted'}">${ok?'已完成':'待完成'}${level===5&&compareTab==='heroes'&&v.heroes[x.id]?.insanity?' · '+v.heroes[x.id].insanity+' 层':''}</td>`;}).join('')}</tr>`).join('')}</tbody></table></div>`:'<p class="hint gap">勾选本次一起游戏的队员后，即可查看各自缺少的英雄或成就。</p>'}`)}`:'<div class="empty gap">添加第一名队员，即可登记英雄通关与成就。</div>'}</div>`;
    root.querySelector('#new-profile').onsubmit=ev=>{ev.preventDefault();const name=root.querySelector('#pname').value.trim();if(!name)return;change(s=>{const id=newId();s.members.push({id,name,achievements:[],heroes:{}});s.active=id;if(s.squad.length<4)s.squad.push(id);});};
    const addFriends=root.querySelector('#add-friends');
    if(addFriends)addFriends.onclick=()=>change(s=>{
      const missing=requestedFriends.filter(code=>!hasFriend(s,code));
      for(const code of missing){
        const id='steam-'+code;
        s.members.push({id,name:code,achievements:[],heroes:{}});
        if(!s.active)s.active=id;
        if(s.squad.length<4)s.squad.push(id);
      }
      return '已加入 '+missing.length+' 名队员，可在当前队员栏修改昵称。';
    });
    root.querySelector('#save-file').onclick=()=>{
      try{const s=latest();const url=URL.createObjectURL(new Blob([JSON.stringify(s,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='迷乱奇境-车队档案.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
      catch(err){flash='导出未完成。'+err.message;draw();}
    };
    const file=root.querySelector('#file');root.querySelector('#load-file').onclick=()=>file.click();file.onchange=async()=>{
      const f=file.files[0];if(!f)return;
      try{if(f.size>5e6)throw Error('文件超过 5 MB。');const imported=parseState(await f.text());
        if((state.members.length||!safe)&&!window.confirm('用备份中的 '+imported.members.length+' 名队员替换本机档案？')){file.value='';return;}
        localStorage.setItem(KEY,JSON.stringify(imported));safe=true;state=imported;storageError='';flash='已导入 '+imported.members.length+' 名队员。';
      }catch(err){flash='导入未完成。'+err.message;}draw();
    };
    if(!p)return;
    root.querySelector('#member').onchange=ev=>change(s=>{s.active=ev.target.value});
    root.querySelector('#rename').onclick=()=>{const name=prompt('输入队员昵称',p.name)?.trim();if(name&&name.length<=50)change(s=>{s.members.find(v=>v.id===p.id).name=name;});};
    root.querySelector('#remove').onclick=()=>{if(confirm('删除「'+p.name+'」及其本机进度？'))change(s=>{s.members=s.members.filter(v=>v.id!==p.id);s.squad=s.squad.filter(id=>id!==p.id);s.active=s.members[0]?.id||'';});};
    root.querySelectorAll('[data-panel]').forEach(b=>b.onclick=()=>{panel=b.dataset.panel;draw();});
    root.querySelectorAll('[data-squad]').forEach(b=>b.onchange=()=>change(s=>{if(b.checked&&s.squad.length>=4)throw Error('本次出战最多四人。');s.squad=b.checked?[...new Set([...s.squad,b.value])]:s.squad.filter(id=>id!==b.value);}));
    const comp=root.querySelector('#compareTab');if(comp)comp.onchange=()=>{compareTab=comp.value;draw();};
    const cmpLevel=root.querySelector('#cmpLevel');if(cmpLevel)cmpLevel.onchange=()=>{level=Number(cmpLevel.value);draw();};
    personal(p);
  }
  function personal(p){
    const box=root.querySelector('#personal');
    if(panel==='heroes'){
      const heroes=focusHero?data.heroes.filter(x=>x.id===focusHero):data.heroes;
      box.innerHTML=`<div class="toolrow gap"><label>英雄 <select id="hero-focus"><option value="">全部英雄</option>${data.heroes.map(h=>`<option value="${e(h.id)}" ${focusHero===h.id?'selected':''}>${e(h.name)}</option>`).join('')}</select></label></div><div class="tablewrap"><table><thead><tr><th>英雄</th>${levels.map(l=>`<th>${l}</th>`).join('')}<th>疯魔最高层</th></tr></thead><tbody>${heroes.map(h=>{const rec=p.heroes[h.id];return `<tr><td><a href="${path('hero',h.id)}">${e(h.name)}</a></td>${levels.map((l,i)=>`<td>${checkbox(i,rec?.clear.includes(i),`data-clear="${e(h.id)}"`,h.name+' '+l)}</td>`).join('')}<td><input data-layer="${e(h.id)}" type="number" min="0" max="999999" value="${rec?.insanity||0}" aria-label="${e(h.name)}疯魔最高层"></td></tr>`;}).join('')}</tbody></table></div>`;
      box.querySelector('#hero-focus').onchange=ev=>{focusHero=ev.target.value;personal(p);};
      box.querySelectorAll('[data-clear]').forEach(b=>b.onchange=()=>change(s=>{const rec=heroRec(s.members.find(v=>v.id===p.id),b.dataset.clear),level=Number(b.value);rec.clear=b.checked?[...new Set([...rec.clear,level])]:rec.clear.filter(v=>v!==level);if(!b.checked&&level===5)rec.insanity=0;}));
      box.querySelectorAll('[data-layer]').forEach(b=>b.onchange=()=>change(s=>{const v=Number(b.value);if(!Number.isInteger(v)||v<0||v>999999)throw Error('层数应为 0 到 999999 的整数。');const rec=heroRec(s.members.find(v=>v.id===p.id),b.dataset.layer);rec.insanity=v;if(v>0&&!rec.clear.includes(5))rec.clear.push(5);}));
    }else{
      const ordered=[...data.achievements].sort((a,b)=>Number(b.id===focusAch)-Number(a.id===focusAch));
      box.innerHTML=ordered.map(a=>`<div class="lineitem spread toolrow"><label class="chk">${checkbox(a.id,p.achievements.includes(a.id),'data-ach',a.name)} ${e(a.name)}</label><a class="more" href="${path('achievement',a.id)}">判定与攻略 ${icon('chevron-right')}</a></div>`).join('');
      box.querySelectorAll('[data-ach]').forEach(b=>b.onchange=()=>change(s=>{const v=s.members.find(v=>v.id===p.id);v.achievements=b.checked?[...new Set([...v.achievements,b.value])]:v.achievements.filter(id=>id!==b.value);}));
    }
  }
  draw();
};
