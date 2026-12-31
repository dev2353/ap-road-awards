"""data.json -> a folder to upload: a small core loads first, work descriptions on demand."""
import hashlib
import json
import shutil
from datetime import date

from .config import ROOT, SITE_URL
from .page import render

STATIC = ROOT / "site" / "static"
MARKER = ".pipeline-site"          # only a folder holding this file may be deleted
EPOCH = date(2016, 1, 1)
MAX_BYTES = 25 * 1024 * 1024       # Cloudflare Pages limits
MAX_FILES = 20_000


def pack(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def split(data):
    """data.json -> (core with works as columns, {tender_id: text fields}, {shard name: the same})."""
    works = sorted(data["works"], key=lambda w: w[0])
    ids = [w[0] for w in works]
    column = lambda i: [w[i] for w in works]
    columns = {
        "id": ids[:1] + [b - a for a, b in zip(ids, ids[1:])],
        "day": [(date.fromisoformat(w[2]) - EPOCH).days for w in works],
        "ty": column(4), "off": column(5), "est": column(6), "q": column(7), "c": column(8), "g": column(9),
        "pl": column(11), "d": column(12),
        "later": [[i, w[13]] for i, w in enumerate(works) if len(w) > 13 and w[13]],
    }
    text, shards = {}, {}
    for w in works:
        key, entry = str(w[0]), [w[1], w[3], w[10]]
        text[key] = entry
        district = "x" if w[12] < 0 else w[12]
        shards.setdefault(f"{district}-{w[2][:4]}", {})[key] = entry
    return {**data, "works": columns}, text, shards


def clear(folder):
    """Remove an earlier build. Anything this pipeline did not make is left alone."""
    if not folder.exists():
        return
    if folder.is_symlink() or not folder.is_dir() or (any(folder.iterdir()) and not (folder / MARKER).is_file()):
        raise RuntimeError(f"{folder} was not made by this pipeline; move or delete it yourself")
    shutil.rmtree(folder)


def check_limits(folder):
    files = [p for p in folder.rglob("*") if p.is_file()]
    if len(files) > MAX_FILES:
        raise RuntimeError(f"{len(files):,} files in {folder}; Cloudflare Pages allows {MAX_FILES:,}")
    for p in files:
        if p.stat().st_size > MAX_BYTES:
            raise RuntimeError(f"{p} is over 25 MiB, the Cloudflare Pages limit for one file")


def build_site(cfg):
    """Returns (folder, path of core.json)."""
    core, text, shards = split(json.loads((cfg.gold / "data.json").read_text(encoding="utf-8")))
    core_bytes, text_bytes = pack(core), pack(text)
    version = hashlib.sha256(core_bytes + text_bytes).hexdigest()[:10]

    folder = cfg.site
    clear(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / MARKER).write_text("Built by python -m pipeline; rebuilt from scratch on every run.\n", encoding="utf-8")

    base = f"data/{version}"
    (folder / base / "t").mkdir(parents=True)
    (folder / base / "core.json").write_bytes(core_bytes)
    (folder / base / "text.json").write_bytes(text_bytes)
    for name, entries in shards.items():
        (folder / base / "t" / f"{name}.json").write_bytes(pack(entries))

    hosted = json.dumps({"core": f"{base}/core.json", "all": f"{base}/text.json", "dir": f"{base}/t/"},
                        separators=(",", ":"))
    (folder / "index.html").write_text(render(cfg, hosted=hosted), encoding="utf-8")

    shutil.copytree(STATIC, folder, dirs_exist_ok=True)
    for source in STATIC.rglob("*"):
        if source.suffix in (".txt", ".xml", ".html"):
            target = folder / source.relative_to(STATIC)
            target.write_text(source.read_text(encoding="utf-8").replace("__SITE_URL__", SITE_URL), encoding="utf-8")

    check_limits(folder)
    return folder, folder / base / "core.json"
