"""将 Valve 物品纹理和英雄肖像转成小尺寸 WebP，生成 data/artwork.json 的对应关系。

python scripts/artwork.py           更新素材和清单
python scripts/artwork.py --check   离线检查完整覆盖及图片可读性
可用 DOTA_GAME_DIR 指定含 dota/pak01_dir.vpk 的 game 目录。
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import os
from pathlib import Path
import re
import struct
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent.parent
GAME = Path(os.environ.get("DOTA_GAME_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game"))
CDN = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/"
MIRROR = "https://raw.githubusercontent.com/bigfatpenguinQ/M2/382fc4e9e8c66fc8ec836eba64ace827ed595f6c/"
MAP = ROOT / "data/artwork.json"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def http(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as response:
                return response.read()
        except (OSError, TimeoutError) as error:
            if attempt == 2 or isinstance(error, HTTPError) and 400 <= error.code < 500 and error.code != 429:
                raise
            time.sleep(1 + attempt)


def raster(payload):
    with Image.open(BytesIO(payload)) as im:
        im.load()
        return im.convert("RGBA")


def validate(im):
    if min(im.size) < 24 or max(im.size) > 4096:
        raise ValueError(f"unexpected artwork dimensions {im.size}")
    # 获取边界框同时可拦住只有透明像素的空图。
    if not im.getbbox():
        raise ValueError("empty artwork")
    colors = im.convert("RGB").resize((16, 16)).getcolors(256)
    if len(colors) < 8:
        raise ValueError("empty or solid-color artwork")


def texture_name(entry):
    if entry["id"] in ("item_recipe_dagon", "item_recipe_necronomicon"):
        return "items/recipe"
    url = entry.get("image", "")
    if "/dota_react/abilities/" in url:
        return "spellicons/" + url.rsplit("/", 1)[1].removesuffix(".png")
    texture = url.split("/dota_react/items/")[-1].removesuffix(".png")
    if texture.startswith("file://{images}/spellicons/"):
        return "spellicons/" + texture.rsplit("/", 1)[1].removesuffix(".png")
    texture = texture.removeprefix("item_") if texture.startswith("item_dark_carnival_game_mode/") else texture
    return "items/" + texture


def vpk_index(directory, keys):
    """只索引所请求的 Panorama 图标，包体逐张读取。"""
    index = directory / "pak01_dir.vpk"
    if not index.exists():
        return {}
    buf = index.read_bytes()
    magic, version, size = struct.unpack_from("<III", buf)
    if magic != 0x55AA1234 or version not in (1, 2):
        raise ValueError(f"不支持的 VPK：{index}")
    pos = start = 28 if version == 2 else 12
    def string():
        nonlocal pos
        end = buf.index(0, pos)
        text = buf[pos:end].decode()
        pos = end + 1
        return text

    result = {}
    while ext := string():
        while folder := string():
            while name := string():
                _, preload, archive, offset, length, terminator = struct.unpack_from("<IHHIIH", buf, pos)
                if terminator != 65535:
                    raise ValueError("无效的 VPK 索引")
                pos += 18 + preload
                key = folder.removeprefix("panorama/images/") + "/" + name.removesuffix("_png")
                if ext != "vtex_c" or not folder.startswith("panorama/images/") or key not in keys:
                    continue
                archive_path = index if archive == 0x7fff else directory / f"pak01_{archive:03}.vpk"
                body_offset = start + size + offset if archive == 0x7fff else offset
                result[key] = (archive_path, body_offset, length, buf[pos-preload:pos])
    return result


def decode_vtex(ref):
    path, offset, length, head = ref
    with path.open("rb") as source:
        source.seek(offset)
        buf = head + source.read(length)
    data_start, _, _, table_offset, tables = struct.unpack_from("<IHHII", buf)
    for i in range(tables):
        entry = 8 + table_offset + 12 * i
        kind, relative, _ = struct.unpack_from("<4sII", buf, entry)
        if kind != b"DATA":
            continue
        header = entry + 4 + relative
        width, height, depth, fmt, mip_count = struct.unpack_from("<HHHBB", buf, header + 20)
        pixels = buf[data_start:]
        if depth != 1 or mip_count != 1:
            raise ValueError("unsupported VTEX dimension")
        if fmt in (15, 16, 17, 18, 29, 30):
            return raster(pixels)
        if fmt in (1, 2):
            block_bytes = 8 if fmt == 1 else 16
            if len(pixels) != ((width+3)//4) * ((height+3)//4) * block_bytes:
                raise ValueError("compressed VTEX payload")
            image = Image.frombytes("RGBA", (width, height), pixels, "bcn", (1 if fmt == 1 else 3,))
            # Panorama colour icons can store two chroma channels, scale and luminance in BC3.
            if fmt == 2 and b"YCoCg" in buf[:data_start]:
                co, cg, scale, y = np.moveaxis(np.asarray(image, dtype=np.float32), -1, 0)
                scale = 1 + scale / 8
                co, cg = (co - 128) / scale, (cg - 128) / scale
                rgb = np.stack((y + co - cg, y + cg, y - co - cg), axis=-1)
                return Image.fromarray(rgb.round().clip(0, 255).astype("uint8"))
            return image
        if fmt in (4, 28) and len(pixels) == width*height*4:
            return Image.frombytes("RGBA", (width, height), pixels, "raw", "RGBA" if fmt == 4 else "BGRA")
        raise ValueError(f"unsupported VTEX format {fmt}")
    raise ValueError("VTEX lacks DATA")


def assert_coverage(manifest, entries):
    for kind, records in entries.items():
        missing = set(x["id"] for x in records) - manifest[kind].keys()
        if missing:
            raise ValueError(f"{kind} 缺少 {len(missing)} 张：{', '.join(sorted(missing))}")
        for path in manifest[kind].values():
            with Image.open(ROOT / path) as im:
                if im.format != "WEBP":
                    raise ValueError(f"unexpected output format: {path}")
                im.load()
                validate(im)


def build(entries):
    keys = {texture_name(e) for e in entries["items"]}
    keys.update("heroes/npc_dota_hero_" + h["id"] for h in entries["heroes"])
    files = vpk_index(GAME / "dota", keys)
    folders = {"heroes": "portraits", "items": "equipment"}
    for folder in folders.values():
        (ROOT / "assets" / folder).mkdir(parents=True, exist_ok=True)
    mirror_entries = {}
    manifest = {"heroes": {}, "items": {}}
    tally = Counter()

    def resolve(task):
        kind, row = task
        id_ = row["id"]
        if not re.fullmatch(r"[a-z0-9_]+", id_):
            raise ValueError("invalid asset ID")
        key = "heroes/npc_dota_hero_" + id_ if kind == "heroes" else texture_name(row)
        cdn_key = ("heroes/" + id_ if kind == "heroes" else key.replace("spellicons/", "abilities/"))
        # 首选高清英雄肖像，以及装备 AbilityTextureName 指向的本机原版纹理。
        sources = []
        if kind == "heroes" or key not in files:
            sources.append(("Valve CDN", lambda: raster(http(CDN + cdn_key + ".png"))))
        if key in files:
            sources.append(("Valve VPK", lambda: decode_vtex(files[key])))
        if kind == "items" and key in files:
            sources.append(("Valve CDN", lambda: raster(http(CDN + cdn_key + ".png"))))
        if mirror_entries.get(id_):
            sources.append(("7022 texture export", lambda: raster(http(MIRROR + mirror_entries[id_]))))
        for source, obtain in sources:
            try:
                im = obtain()
                validate(im)
            except (OSError, ValueError, URLError, TimeoutError):
                continue
            im.thumbnail((320, 192) if kind == "heroes" else (128, 128), Image.Resampling.LANCZOS)
            path = Path("assets", folders[kind], id_ + ".webp")
            dest = ROOT / path
            tmp = dest.with_suffix(".tmp")
            im.save(tmp, format="WEBP", quality=90, method=4)
            tmp.replace(dest)
            return kind, id_, path.as_posix(), source
        return kind, id_, None, ""

    tasks = [(kind, row) for kind, records in entries.items() for row in records]
    def collect(jobs):
        failed = []
        with ThreadPoolExecutor(max_workers=8) as pool:
            for task, result in zip(jobs, pool.map(resolve, jobs)):
                kind, id_, path, source = result
                if path:
                    manifest[kind][id_] = path
                    tally[(kind, source)] += 1
                else:
                    failed.append(task)
        return failed

    failed = collect(tasks)
    if failed:
        # 仅按同一版本配置的精确条目 ID 映射原版导出图，避免错用相似名称的图标。
        exports = json.loads(http(MIRROR + "catalog.json"))
        if exports["version"] != "7022":
            raise ValueError("artwork database version mismatch")
        mirror_entries.update({e["id"]:e["icon"] for e in exports["entries"] if e.get("icon")})
        collect(failed)
    assert_coverage(manifest, entries)
    tmp = MAP.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(MAP)
    return tally


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    records = {key: read_json(ROOT / "data" / (key + ".json")) for key in ("heroes", "items")}
    if args.check:
        assert_coverage(read_json(MAP), records)
    else:
        print(dict(build(records)))
    print(f"Verified {len(records['heroes'])} portraits, {len(records['items'])} equipment icons.")
