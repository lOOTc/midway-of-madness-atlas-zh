"""Read version-pinned Valve KV1 / KV3 data and local Steam localization."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import os
import re
import struct
import tempfile
import time

import requests


REV = 'c0aed141f65e'
BASE = f'https://raw.githubusercontent.com/SteamTracking/GameTracking-Dota2/{REV}/game/'
CACHE = Path(tempfile.gettempdir()) / ('midway-catalog-' + REV)
BASE_GAME = Path(os.environ.get('DOTA_GAME_DIR', r'C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game'))
NPC = 'dota_addons/dark_carnival/scripts/npc/'
SCRIPT = 'dota/pak01_dir/scripts/'
LOC = 'dota/pak01_dir/resource/localization/'


def get(url):
    if not url.startswith('https:'):
        url = BASE + url
    CACHE.mkdir(exist_ok=True)
    cache = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if cache.is_file():
        return cache.read_bytes()
    for attempt in range(4):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            part = cache.with_suffix('.part')
            part.write_bytes(response.content)
            part.replace(cache)
            return response.content
        except (requests.RequestException, OSError):
            if attempt == 3:
                raise
            time.sleep(0.4 * (attempt + 1))


def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    return data.decode('utf-8-sig', errors='replace')


def text(path):
    return decode(get(path))


def kv(raw):
    raw = re.sub(r'^\s*#(?:base|include)[^\r\n]*', '', raw, flags=re.M)
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|//[^\r\n]*|[{}]|[^\s{}"]+', raw)
    tokens = [t for t in tokens if not t.startswith('//')]
    i = 0

    def unquote(k):
        return k[1:-1].replace(r'\"', '"') if k.startswith('"') else k

    def obj():
        nonlocal i
        result = {}
        while i < len(tokens) and tokens[i] != '}':
            key = unquote(tokens[i])
            i += 1
            if i == len(tokens):
                break
            if tokens[i] == '{':
                i += 1
                value = obj()
                i += 1
            else:
                value = unquote(tokens[i])
                i += 1
            result[key] = value
        return result

    return obj()


def fields(path):
    doc = kv(text(path))
    return next(iter(doc.values()))


def loc_tokens(raw):
    pattern = r'^\s*"([^"\n]+)"\s+"((?:\\.|[^"\\])*)"'
    return {key.casefold(): value.replace(r'\"', '"') for key, value in re.findall(pattern, raw, re.M)}


def vpk_files(directory):
    """Yield matching text file bytes, including VPK preload data."""
    index = directory / 'pak01_dir.vpk'
    if not index.exists():
        return
    buf = index.read_bytes()
    magic, version, size = struct.unpack_from('<III', buf)
    if magic != 0x55AA1234 or version not in (1, 2):
        raise ValueError(index)
    start = 28 if version == 2 else 12
    pos = start

    def readstr():
        nonlocal pos
        end = buf.index(b'\0', pos)
        value = buf[pos:end].decode('utf8')
        pos = end + 1
        return value

    while ext := readstr():
        while folder := readstr():
            while name := readstr():
                _, preload, archive, offset, length, terminator = struct.unpack_from('<IHHIIH', buf, pos)
                assert terminator == 0xffff
                pos += 18
                head = buf[pos:pos + preload]
                pos += preload
                if ext != 'txt' or 'schinese' not in name or 'localization' not in folder:
                    continue
                if not re.match(r'^(?:abilities|items|dota|dark_carnival_game_mode)_schinese$', name):
                    continue
                if archive == 0x7fff:
                    data = buf[start + size + offset:start + size + offset + length]
                else:
                    with (directory / f'pak01_{archive:03}.vpk').open('rb') as stream:
                        stream.seek(offset)
                        data = stream.read(length)
                yield folder + '/' + name, decode(head + data)


def locales(with_base=False):
    en = {}
    zh = {}
    regular = {}
    locs = ['abilities', 'items', 'dota', 'dark_carnival_game_mode']
    for raw in ThreadPoolExecutor(4).map(text, [LOC + p + '_english.txt' for p in locs] + ['dota_addons/dark_carnival/resource/addon_english.txt']):
        en.update(loc_tokens(raw))
    for folder in ['dota', 'dota_schinese']:
        for name, raw in sorted(vpk_files(BASE_GAME / folder), key=lambda p: 'dark_carnival_game_mode' in p[0]):
            tokens=loc_tokens(raw)
            zh.update(tokens)
            if name.endswith('/abilities_schinese'):
                regular.update(tokens)
    return (zh,en,regular) if with_base else (zh,en)
