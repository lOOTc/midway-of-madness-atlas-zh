# Dota 2 迷乱奇境图鉴

**[进入迷乱奇境在线图鉴 →](https://lootc.github.io/midway-of-madness-atlas-zh/)**

[查英雄](https://lootc.github.io/midway-of-madness-atlas-zh/#/heroes) · [配四人阵容](https://lootc.github.io/midway-of-madness-atlas-zh/#/teams) · [刷成就](https://lootc.github.io/midway-of-madness-atlas-zh/#/achievements)

[关卡与难度](https://lootc.github.io/midway-of-madness-atlas-zh/#/difficulties) · [精英与队长](https://lootc.github.io/midway-of-madness-atlas-zh/#/monsters?tab=captains) · [首领图鉴](https://lootc.github.io/midway-of-madness-atlas-zh/#/monsters?tab=bosses)

简体中文玩家图鉴，基线为北京时间 2026 年 12 月 10 日的客户端 7022。电脑和手机均可浏览。离线使用时，下载并解压整个项目，再用浏览器打开 `index.html`。

## 查阅与记进度

- 关卡与难度已复核至客户端 7023。选择难度或疯魔阶数，逐轮查看候选遭遇、打法、刷怪时间、单位强度与首领半血词缀。各怪物详情保留技能原始配置档，并注明已核实的挑战难度条件。
- 在英雄强度榜切换六档难度，打开英雄查看技能改动、推荐装备及四类随机池。物品详情支持反查英雄、多路线合成树和材料反查。
- 四人阵容页默认展示本次更新后、样本至少 30 场的组合。可指定最多三名英雄筛选队伍。公开样本未提供难度，分难度的推荐来自打法分析。
- 车队档案在当前浏览器保存队员昵称、各英雄的难度通关与疯魔层数、成就勾选。换设备、切换浏览器或从本地文件迁移到公网前，可先导出 JSON，再在新位置导入。
- 英雄评级为编辑机制初评，疯魔以初入层为参照。未验证的隐藏事件条件与打断机制在条目中标明。

## 数据与构建

基础数据存放在 `data/`，`data/atlas.js` 是用于直接打开网页的可移植数据包。使用 Python 3.11 或更新版本，在项目根目录运行以下命令即可离线校验并重建。

```text
python scripts/build.py
python scripts/stats_collect.py --check
```

需要重新采集时，`scripts/hero_items.py` 和 `scripts/encounter_build.py` 读取固定版本的 Valve 配置与本机 Dota 2 简体中文本地化。`scripts/artwork.py` 构建图片映射，`--check` 校验覆盖和图像有效性。采集使用 requests、Pillow 和 NumPy。本机 Steam 安装不在默认目录时，按相应脚本说明指定游戏目录。阵容采集的时间窗口与去重规则见 `scripts/stats_collect.py --help`。

- [Valve 活动更新](https://store.steampowered.com/news/app/570/view/689775938650508005?l=schinese)
- [7022 模式配置与物品池](https://github.com/SteamTracking/GameTracking-Dota2/tree/c0aed141f65e/game/dota/pak01_dir/scripts)
- [7022 英雄、技能、怪物与装备](https://github.com/SteamTracking/GameTracking-Dota2/tree/c0aed141f65e/game/dota_addons/dark_carnival/scripts/npc)
- [OpenDota Explorer](https://www.opendota.com/explorer)

## 发布到 GitHub Pages

项目使用静态文件和 `main` 分支根目录发布，支持 GitHub 项目子路径。安装 Git、GitHub CLI 和 Python 后，在项目目录运行：

```text
python scripts/publish.py --login
```

在 GitHub 官方页面完成账号授权。脚本验证数据、提交网站、在该账号下创建公开仓库、推送并启用 Pages，随后检查公网页面和数据。已配置的本机也可以使用项目缓存中的 GitHub CLI。再次发布使用 `python scripts/publish.py`。个人车队数据仅存于浏览器，不在发布文件内。

游戏图像和名称归 Valve 所有。界面图标使用 Bootstrap Icons，许可文件在 `assets/icons-LICENSE.txt`。
