"""One-off: download pbs.twimg.com and notion.so images into content/attachments
and rewrite Markdown links to the bare filename (Obsidian/Quartz 'shortest')."""
import hashlib, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path("content")
DEST = ROOT / "attachments"
DEST.mkdir(parents=True, exist_ok=True)
PAT = re.compile(r"\]\((https?://(?:pbs\.twimg\.com/media|www\.notion\.so/image)/[^)\s]+)\)")
EXT = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}

def name_for(url):
    u = urllib.parse.urlparse(url)
    if u.netloc == "pbs.twimg.com":
        return "twimg-" + u.path.rsplit("/", 1)[1], urllib.parse.parse_qs(u.query).get("format", [None])[0]
    return "notion-" + hashlib.sha1(url.encode()).hexdigest()[:12], None

cache, failed = {}, []
def fetch(url):
    if url in cache: return cache[url]
    base, fmt = name_for(url)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                ctype = r.headers.get_content_type(); data = r.read()
            if not ctype.startswith("image/") or len(data) < 200: raise ValueError(f"bad response {ctype} {len(data)}B")
            fn = f"{base}.{fmt or EXT.get(ctype, 'img')}"
            (DEST / fn).write_bytes(data); cache[url] = fn
            print(f"ok   {fn} {len(data)//1024}KB"); return fn
        except Exception as e:
            err = e; time.sleep(2)
    print(f"FAIL {url[:90]} {err}"); failed.append(url); cache[url] = None; return None

for md in sorted(ROOT.rglob("*.md")):
    t = md.read_text(encoding="utf-8")
    new = PAT.sub(lambda m: f"]({fetch(m.group(1)) or m.group(1)})", t)
    if new != t: md.write_text(new, encoding="utf-8")
print(f"downloaded {sum(1 for v in cache.values() if v)}, failed {len(failed)}")
