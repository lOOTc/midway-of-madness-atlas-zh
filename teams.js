(() => {
  "use strict";
  const pageSize = 12;
  const number = new Intl.NumberFormat("zh-CN");
  const localTime = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai", month: "2-digit", day: "2-digit", hour: "2-digit",
    minute: "2-digit", second: "2-digit", hour12: false
  });
  const alias = {
    windranger: "windrunner", timbersaw: "shredder", bex_and_bogg: "bex",
    bex_bogg: "bex", bexandbogg: "bex", kotl: "keeper_of_the_light"
  };
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
    ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const canon = key => {
    const short = String(key || "").replace(/^npc_dota_hero_/, "").replaceAll("-", "_");
    return alias[short] || short;
  };
  const pct = (wins, games) => (wins * 100 / games).toFixed(1) + "%";
  const lower95 = (wins, games) => {
    const p = wins / games;
    const z2 = 1.96 ** 2;
    return (p + z2 / (2 * games) - 1.96 * Math.sqrt((p * (1-p) + z2 / (4 * games)) / games)) / (1 + z2 / games);
  };
  const options = (values, selected) => values.map(([key, name]) =>
    `<option value="${esc(key)}"${String(key) === String(selected) ? " selected" : ""}>${esc(name)}</option>`).join("");
  const selectedFromRoute = () => {
    const [path, query] = window.location.hash.split("?");
    const params = new URLSearchParams(query);
    const ids = params.get("heroes") || params.get("hero") || path.split("/")[2] || "";
    return [...new Set(ids.split(",").map(canon).filter(Boolean))].slice(0, 3);
  };

  // 固定所选英雄，给四个岗位各分配一名英雄。在同等分工下沿用对应难度的实战打法。
  function fillTeam(selected, guides, roles) {
    const exemplars = guides.map(g => g.members);
    const candidates = [...new Set([...selected, ...exemplars.flat()])].filter(id => roles[id]);
    let best = null;
    function assign(lineup, score) {
      if (lineup.length === 4) {
        if (!selected.every(hero => lineup.includes(hero))) return;
        const overlap = Math.max(0, ...exemplars.map(team => lineup.filter(hero => team.includes(hero)).length));
        const value = score + overlap;
        if (!best || value > best.value) best = {members: [...lineup], value};
        return;
      }
      const slot = lineup.length;
      const slotsLeft = 4 - slot;
      const awaiting = selected.filter(id => !lineup.includes(id));
      for (const id of awaiting.length === slotsLeft ? awaiting : candidates) {
        if (lineup.includes(id)) continue;
        const fit = roles[id][slot];
        assign([...lineup, id], score + (fit ? fit * 5 : -30));
      }
    }
    assign([], 0);
    return best?.members || [];
  }

  window.renderTeams = function renderTeams(root, ctx) {
    const stats = ctx.data.stats;
    const advice = ctx.data.teams;
    const heroes = new Map(ctx.data.heroes.map(h => [canon(h.id), h]));
    const name = id => {
      const h = heroes.get(id);
      return h?.name || h?.zh || h?.name_zh || id;
    };
    const hero = id => {
      const h = heroes.get(id);
      if (!h) return `<span class="tm-hero">${esc(name(id))}</span>`;
      const picture = h.image || h.portrait || h.icon;
      const thumb = typeof picture === "string" && picture ? `<img src="${esc(picture)}" alt="" loading="lazy">` : "";
      return `<a class="tm-hero" href="#/hero/${encodeURIComponent(h.id)}">${thumb}<span>${esc(name(id))}</span></a>`;
    };
    const state = {selected: selectedFromRoute().filter(id => heroes.has(id)), level: 0, minimum: 30, order: "rate", page: 1};
    const rows = stats.rows.map(row => ({
      lineup: row.slice(0, 4).map(id => canon(stats.heroIds[id])), games: row[4],
      wins: row[5], rate: row[5] / row[4], lower: lower95(row[5], row[4])
    }));
    const heroOptions = [...heroes.keys()].sort((a,b) => name(a).localeCompare(name(b),"zh-CN"));
    let lastFillKey = "", lastFill = [];
    const page = document.createElement("div");
    root.replaceChildren(page);
    page.innerHTML = `
      <div class="pagehead"><h1>阵容与通关率</h1><p>锁定已选英雄，查找实测四人阵容，或按挑战难度补齐队伍。</p></div>
      <section class="tm-controls panel" aria-label="配队条件">
        <label>挑战难度<select data-tm="level">${options([[0,"全部难度"],...advice.difficulties.map(d => [d.id, d.id+" · "+d.name])],0)}</select></label>
        <label>已选英雄（最多三名）<select data-tm="add" aria-label="添加已选英雄"></select></label>
        <div class="tm-chips" data-output="chips"></div>
      </section>
      <div data-output="rank"></div><div data-output="guide"></div>`;
    const out = key => root.querySelector('[data-output="'+key+'"]');

    function drawChips() {
      const add = root.querySelector('[data-tm="add"]');
      add.disabled = state.selected.length === 3;
      add.innerHTML = options([["",add.disabled ? "已选满三名" : "添加英雄…"],...heroOptions.filter(id => !state.selected.includes(id)).map(id => [id,name(id)])],"");
      out("chips").innerHTML = state.selected.map(id =>
        `<button type="button" class="tm-chip" data-remove="${esc(id)}" aria-label="移除${esc(name(id))}">${esc(name(id))} <span aria-hidden="true">×</span></button>`).join("");
    }
    function drawRank() {
      if (state.level) {
        out("rank").innerHTML = "";
        return;
      }
      const filtered = rows.filter(r => r.games >= state.minimum && state.selected.every(id => r.lineup.includes(id)));
      const value = {rate:"rate",games:"games",wins:"wins",lower:"lower"}[state.order];
      filtered.sort((a,b) => b[value] - a[value] || b.games - a.games || b.wins - a.wins);
      const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
      state.page = Math.min(pages, Math.max(1, state.page));
      const index = (state.page - 1) * pageSize;
      const tableRows = filtered.slice(index, index+pageSize).map((r, i) => `
        <tr><td class="tm-rank-no">${number.format(index+i+1)}</td>
          <td><div class="tm-lineup">${r.lineup.map(hero).join("")}</div></td>
          <td class="tm-rate">${pct(r.wins,r.games)}</td>
          <td class="tm-num">${number.format(r.wins)} / ${number.format(r.games)}</td></tr>`).join("");
      const filterOptions = [1,5,30,50,100].map(i => [i,"至少 "+i+" 场"]);
      out("rank").innerHTML = `<section class="tm-section panel">
        <div class="tm-heading"><div><h2>实测阵容排行</h2><p>全难度混合 · ${number.format(stats.games)} 场公开对局，${number.format(stats.wins)} 场通关</p></div>
        <div class="tm-table-actions"><label>样本门槛<select data-tm="min">${options(filterOptions,state.minimum)}</select></label>
        <label>排序<select data-tm="order">${options([["rate","实测通关率"],["lower","95% 区间下限"],["games","总场数"],["wins","通关场数"]],state.order)}</select></label></div></div>
        <p class="tm-window">开局时间 · 北京时间 ${esc(localTime.format(new Date(stats.windowStart)))} 至 ${esc(localTime.format(new Date(stats.windowEnd)))}</p>
        ${tableRows ? `<div class="tm-table-wrap"><table class="tm-table"><thead><tr><th scope="col">排名</th><th scope="col">四人组合</th><th scope="col">通关率</th><th scope="col">通关 / 总场</th></tr></thead><tbody>${tableRows}</tbody></table></div>` : `<p class="tm-empty">当前条件下没有达到门槛的阵容。可降低样本门槛，或移除一名已选英雄。</p>`}
        <div class="tm-pager"><span aria-live="polite">${number.format(filtered.length)} 组 · 第 ${number.format(state.page)} / ${number.format(pages)} 页</span>
        <button type="button" data-page="-1" ${state.page<=1?"disabled":""}>上一页</button><button type="button" data-page="1" ${state.page>=pages?"disabled":""}>下一页</button></div>
        <details class="tm-method"><summary>统计方法与样本范围</summary>
          <p>按四个英雄的无序组合统计，通关率为通关场数除以总场数。采样期为 2026 年 12 月 10 日新版上线后的开局时间，结束点不计入。保留短败局和失败记录，窗口结束后等待已开局比赛结算，再提取快照。</p>
          <p>数据来自 OpenDota 的 public_matches，筛选活动模式 19、大厅 12、天辉四名不同英雄、夜魇空队且胜负有记录。共 ${number.format(rows.length)} 个阵容。${esc(stats.source)} 缺少本模式的难度和疯魔层数，队伍熟练度、永久升级及解锁进度也会影响结果。</p>
          <p>少量对局容易出现极高或极低的比例。选择“95% 区间下限”会按 Wilson 二项区间下限排序，表格仍显示原始通关率。</p>
          <p>公开索引在部分时段有缺口，以上均为收录样本。可核对本期两场逐局记录。</p>
          <div class="tm-sources"><a href="https://api.opendota.com/api/explorer" target="_blank" rel="noopener">OpenDota Explorer ↗</a><a href="https://api.opendota.com/api/matches/9131218116" target="_blank" rel="noopener">07:30 通关样本 ↗</a><a href="https://api.opendota.com/api/matches/9131252919" target="_blank" rel="noopener">08:00 失败样本 ↗</a></div></details>
        </section>`;
    }
    function drawGuide() {
      const d = advice.difficulties.find(x => x.id === state.level);
      const guides = advice.guides.filter(g => !d || g.levels.includes(d.id));
      const matched = guides.filter(g => state.selected.every(id => g.members.includes(id)));
      const articles = matched.map((g,i) => `<details class="tm-guide" ${i === 0 ? "open" : ""}>
        <summary><span>${esc(g.name)}</span><small>${g.levels.map(n => advice.difficulties[n-1].name).join(" · ")}</small></summary>
        <div class="tm-deck">${g.members.map((id,j) => `<div>${hero(id)}<small>${esc(g.jobs[j])}</small></div>`).join("")}</div>
        <dl><dt>打法</dt><dd>${esc(g.plan)}</dd><dt>配合条件</dt><dd>${esc(g.depends)}</dd><dt>关卡风险</dt><dd>${esc(g.risk)}</dd><dt>替换选择</dt><dd>${hero(g.swap[0])} 可换 ${hero(g.swap[1])}。 ${esc(g.swap[2])}</dd></dl></details>`).join("");
      let fill = "";
      if (!matched.length && state.selected.length) {
        const cacheKey = [state.level,...state.selected].join("/");
        if (cacheKey !== lastFillKey) {
          lastFill = fillTeam(state.selected,guides,advice.roles);
          lastFillKey = cacheKey;
        }
        if (lastFill.length) {
          const gaps = lastFill.flatMap((id,i) => advice.roles[id][i] === 0 ? [advice.roleNames[i]] : []);
          fill = `<div class="tm-guide tm-auto"><h3>按分工补齐的队伍</h3><p>保留你选的英雄，按英雄技能和四个岗位匹配队友。此组合属于推演建议。</p>
            <div class="tm-deck">${lastFill.map((id,i) => `<div>${hero(id)}<small>${advice.roles[id][i] ? advice.roleNames[i] : "灵活位"}</small></div>`).join("")}</div>
            ${gaps.length ? `<p><strong>需要兼顾</strong> · ${esc(gaps.join("、"))}。进场前约定由哪位队友或哪件装备补上。</p>` : "<p>前排先接敌，清场位处理增援，首领输出保留安全射角，救援或控场位为队友留一次应急技能。</p>"}</div>`;
        }
      }
      out("guide").innerHTML = `<section class="tm-section panel"><div class="tm-heading"><div><h2>${d ? esc(d.name)+"配队建议" : "按打法选阵容"}</h2>
        <p>${d ? "公开样本缺少逐局难度，以下按该难度机制推荐。" : "下列搭配按分工和关卡机制推荐，展开可查打法、风险与替代英雄。"}</p></div></div>
        ${d ? `<p class="tm-level-tip">${esc(d.tip)}</p>` : ""}${articles || fill || '<p class="tm-empty">暂无对应这组英雄的打法记录。</p>'}
        <details class="tm-method"><summary>打法参考来源</summary><div class="tm-sources">${advice.sources.map(s => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)} ↗</a>`).join("")}</div></details></section>`;
    }
    function updateAll() { drawChips(); drawRank(); drawGuide(); }
    page.onchange = event => {
      const el = event.target;
      if (!el.dataset.tm) return;
      switch(el.dataset.tm) {
        case "add": if (el.value && state.selected.length < 3 && !state.selected.includes(el.value)) state.selected.push(el.value); break;
        case "level": state.level = Number(el.value); break;
        case "min": state.minimum = Number(el.value); break;
        case "order": state.order = el.value; break;
        default: return;
      }
      state.page = 1;
      if (el.dataset.tm === "min" || el.dataset.tm === "order") { drawRank(); root.querySelector('[data-tm="'+el.dataset.tm+'"]')?.focus(); }
      else updateAll();
    };
    page.onclick = event => {
      const remove = event.target.closest("[data-remove]");
      if (remove) {
        state.selected = state.selected.filter(id => id !== remove.dataset.remove);
        state.page = 1;
        updateAll();
        root.querySelector('[data-tm="add"]').focus();
      }
      const pager = event.target.closest("[data-page]");
      if (pager && !pager.disabled) {
        state.page += Number(pager.dataset.page);
        drawRank();
        root.querySelector('[data-output="rank"] h2')?.scrollIntoView({block:"start"});
      }
    };
    updateAll();
  };
})();
