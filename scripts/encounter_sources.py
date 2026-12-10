"""Read public 7022 KV snapshots and Valve's installed Chinese translations."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os
import re
import struct
import urllib.request

REV = "c0aed141f65e851d1333414ff1fda9b103ec9d7d"
PROJECT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/SteamDatabase/GameTracking-Dota2/blob/" + REV + "/game/"
RAW = "https://raw.githubusercontent.com/SteamDatabase/GameTracking-Dota2/" + REV + "/game/"
NPC = "dota_addons/dark_carnival/scripts/npc/"
SCRIPTS = "dota/pak01_dir/scripts/dark_carnival_game_mode"
LOC = "dota/pak01_dir/resource/localization/"
GAME = Path(os.environ.get("DOTA_GAME", r"C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game"))


def get_text(path):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(RAW + path, timeout=35) as response:
                return response.read().decode("utf-8-sig")
        except OSError:
            if attempt == 2:
                raise


def fetch(paths):
    paths = list(paths)
    with ThreadPoolExecutor(max_workers=8) as executor:
        return dict(zip(paths, executor.map(get_text, paths)))


def chinese_localizations():
    root = GAME / "dota"
    index = (root / "pak01_dir.vpk").read_bytes()
    signature, version, tree_size = struct.unpack_from("<III", index)
    assert signature == 0x55AA1234 and version == 2
    i = 28

    def token():
        nonlocal i
        start = i
        i = index.index(0, start) + 1
        return index[start:i-1].decode("utf-8")

    names = {n + "_schinese" for n in ["abilities", "dota", "dark_carnival_game_mode", "items"]}
    result = {}
    while ext := token():
        while parent := token():
            while name := token():
                _, preload, archive, offset, length, end = struct.unpack_from("<IHHIIH", index, i)
                i += 18
                head = index[i:i+preload]
                i += preload
                if parent != "resource/localization" or name not in names or ext != "txt":
                    continue
                assert end == 0xffff
                if archive == 0x7fff:
                    payload = index[28+tree_size+offset:28+tree_size+offset+length]
                else:
                    with (root / f"pak01_{archive:03}.vpk").open("rb") as source:
                        source.seek(offset)
                        payload = source.read(length)
                data = head + payload
                result[name] = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    if set(result) != names:
        raise ValueError(f"Missing localization files: {names-set(result)}")
    return result


def unquote(s):
    if not s.startswith('"'):
        return s
    return s[1:-1].replace(r'\"', '"').replace(r'\n', '\n').replace(r'\t', '\t').replace(r'\\','\\')


def localization(files):
    loc = {}
    pair = re.compile(r'^\s*"((?:\\.|[^"\\])+)"\s+("(?:\\.|[^"\\])*")', re.M)
    for body in files:
        for key, value in pair.findall(body):
            loc[key.lower()] = unquote(value)
    return loc


def kv1(body):
    tokens = re.findall(r'//[^\n]*|"(?:\\.|[^"\\])*"|[{}]|[^\s{}"]+',body)
    stack = [{}]
    key = None
    skip_base = False
    for t in tokens:
        if t.startswith("//"):
            continue
        if t == "#base":
            skip_base = True
            continue
        if skip_base:
            skip_base = False
            continue
        if t == "{":
            value = {}
            stack[-1][key] = value
            stack.append(value)
            key = None
        elif t == "}":
            stack.pop()
            key = None
        elif key is None:
            key = unquote(t)
        else:
            stack[-1][key] = unquote(t)
            key = None
    return next(iter(stack[0].values()))


def kv3(body):
    # Valve's published text snapshot contains plain scalars and nested arrays/maps.
    body = body[body.index("-->")+3:]
    tokens = re.findall(r'//[^\n]*|"(?:\\.|[^"\\])*"|[{}\[\],=]|[^\s{}\[\],="]+',body)
    tok = [x for x in tokens if not x.startswith("//") and x != ","]
    i = 0
    def value():
        nonlocal i
        t = tok[i]
        i += 1
        if t == "{":
            result = {}
            while tok[i] != "}":
                key = unquote(tok[i])
                assert tok[i+1] == "=", (key,tok[i:i+4])
                i += 2
                result[key] = value()
            i += 1
            return result
        if t == "[":
            result = []
            while tok[i] != "]":
                result.append(value())
            i += 1
            return result
        if t.endswith(":") and tok[i].startswith('"'):
            return t + value()
        if t in ("true","false"):
            return t == "true"
        if re.fullmatch(r"-?\d+", t):
            return int(t)
        return unquote(t)
    result = value()
    result.pop("generic_data_type",None)
    return result


def walk(obj):
    if isinstance(obj,dict):
        yield obj
        for val in obj.values():
            yield from walk(val)
    if isinstance(obj,list):
        for val in obj:
            yield from walk(val)
