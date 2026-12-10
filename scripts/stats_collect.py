"""采集迷乱奇境对局快照。python scripts/stats_collect.py --check 可离线验算。"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "stats.json"
EXPLORER = "https://api.opendota.com/api/explorer"
HERO_SOURCE = "https://raw.githubusercontent.com/odota/dotaconstants/master/build/heroes.json"
RELEASE = "2026-12-09T22:08:52Z"


def fetch_json(url):
    for attempt in range(5):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=50) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == 4 or isinstance(exc, HTTPError) and exc.code not in (429, 502, 503, 504):
                raise
            delay = 2 ** (attempt + 1)
            if isinstance(exc, HTTPError) and exc.code == 429:
                delay = max(30, int(exc.headers.get("Retry-After", 60)))
            time.sleep(delay)


def query(sql):
    result = fetch_json(EXPLORER + "?" + urlencode({"sql": sql}))
    if result.get("err") or not isinstance(result.get("rows"), list):
        raise ValueError("OpenDota 查询失败：" + str(result.get("err")))
    return result["rows"]


def unix_time(iso):
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if dt.utcoffset() is None:
        raise ValueError("时间参数须含 UTC 时区。")
    return int(dt.timestamp())


def validate(data):
    seen = set()
    for *lineup, games, wins in data["rows"]:
        assert len(lineup) == len(set(lineup)) == 4 and lineup == sorted(lineup)
        assert tuple(lineup) not in seen
        assert all(str(hero) in data["heroIds"] for hero in lineup)
        assert isinstance(games, int) and isinstance(wins, int) and 0 <= wins <= games and games > 0
        seen.add(tuple(lineup))
    assert len(seen) > 0
    assert sum(row[-2] for row in data["rows"]) == data["games"]
    assert sum(row[-1] for row in data["rows"]) == data["wins"]
    assert unix_time(data["windowStart"]) < unix_time(data["windowEnd"])


def collect(args):
    start, end = unix_time(args.start), unix_time(args.end)
    if end <= start or args.max_id < args.min_id:
        raise ValueError("采样窗口或比赛 ID 范围无效。")
    if start < unix_time(RELEASE):
        raise ValueError("本统计规则适用于 2026-12-10 北京时间的英雄更新之后。")
    match_games = Counter()
    match_wins = Counter()
    # public_matches 一行对应一场；记录从开局起算。短败局也纳入，避免时长筛选偏向通关。
    conditions = f"""
        start_time >= {start} AND start_time < {end}
        AND game_mode = 19 AND lobby_type = 12 AND radiant_win IS NOT NULL
        AND cardinality(radiant_team) = 4 AND coalesce(cardinality(dire_team), 0) = 0
        AND NOT (0 = ANY(radiant_team))
        AND ARRAY(SELECT DISTINCT h FROM unnest(radiant_team) h ORDER BY h)
            = ARRAY(SELECT h FROM unnest(radiant_team) h ORDER BY h)
    """
    coverage = {
        "matchIdMin": args.min_id, "matchIdMax": args.max_id,
        "gameMode": 19, "lobbyType": 12, "minDuration": None,
    }
    total_games = total_wins = 0
    for first in range(args.min_id, args.max_id + 1, 125000):
        last = min(first + 124999, args.max_id)
        where = f"match_id BETWEEN {first} AND {last} AND {conditions}"
        # 每段用独立的总计对照，若接口截断分组则中止，保留已有快照。
        totals = query(f"""
            WITH pool AS (
                SELECT ARRAY(SELECT h FROM unnest(radiant_team) h ORDER BY h) AS comp, radiant_win
                FROM public_matches WHERE {where}
            ), grouped AS (
                SELECT comp, count(*) AS n, count(*) FILTER (WHERE radiant_win) AS w
                FROM pool GROUP BY comp
            )
            SELECT (SELECT count(*) FROM pool) AS n,
                (SELECT count(*) FROM pool WHERE radiant_win) AS w,
                (SELECT json_agg(comp || ARRAY[n::integer, w::integer]) FROM grouped) AS groups
        """)[0]
        grouped = totals["groups"] or []
        n, w = int(totals["n"]), int(totals["w"])
        if (sum(r[-2] for r in grouped), sum(r[-1] for r in grouped)) != (n, w):
            raise RuntimeError(f"比赛 {first}–{last} 分组与独立总计不符，请缩小分段。")
        for *comp, games, wins in grouped:
            key = tuple(comp)
            match_games[key] += games
            match_wins[key] += wins
        total_games += n
        total_wins += w
        print(f"{first}–{last}: {n} attempts, {w} clears", flush=True)

    heroes = fetch_json(HERO_SOURCE)
    ids = sorted({hero for group in match_games for hero in group})
    data = {
        "windowStart": args.start, "windowEnd": args.end,
        "fetchedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "OpenDota Explorer · public_matches", "sourceUrl": EXPLORER,
        "releasePost": "https://www.dota2.com/bex",
        "filter": coverage, "games": total_games, "wins": total_wins,
        "heroIds": {str(hero): heroes[str(hero)]["name"].removeprefix("npc_dota_hero_") for hero in ids},
        "rowFormat": ["hero1", "hero2", "hero3", "hero4", "attempts", "clears"],
        "rows": [[*group, match_games[group], match_wins[group]] for group in sorted(match_games)],
    }
    validate(data)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUTPUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    tmp.replace(OUTPUT)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--start", default=RELEASE)
    parser.add_argument("--end", default="2026-12-10T00:30:00Z")
    parser.add_argument("--min-id", type=int, default=9131100000)
    parser.add_argument("--max-id", type=int, default=9131380000)
    args = parser.parse_args()
    result = json.loads(OUTPUT.read_text(encoding="utf-8")) if args.check else collect(args)
    validate(result)
    print(f"{result['wins']}/{result['games']} clears, {len(result['rows'])} lineups verified.")
