import os, sys, subprocess, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
os.makedirs("images", exist_ok=True)
items = []
for l in open("list.txt", encoding="utf-8"):
    p = l.strip().split(" ", 1)
    if len(p) == 2 and p[0]:
        items.append((p[0], p[1].strip()))
def fix(u):
    s = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((s.scheme, s.netloc, urllib.parse.quote(s.path, safe="/%:@"), s.query, ""))
def work(it):
    url, name = it
    dst = "images/" + name
    if os.path.exists(dst) and os.path.getsize(dst) > 2000:
        return name, True, ""
    try:
        req = urllib.request.Request(fix(url), headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=60).read()
        if len(data) <= 2000:
            return name, False, "tiny %d" % len(data)
        open(dst, "wb").write(data)
        if len(data) > 300000:
            try:
                im = Image.open(dst); im.load()
                ext = name.rsplit(".", 1)[-1].lower()
                im.thumbnail((1000, 1000))
                if ext in ("jpg", "jpeg"):
                    im.convert("RGB").save(dst, "JPEG", quality=82, optimize=True)
                elif ext == "webp":
                    im.save(dst, "WEBP", quality=82)
                else:
                    im.save(dst, "PNG", optimize=True)
            except Exception as e:
                print("COMPRESS_FAIL", name, e)
        return name, True, ""
    except Exception as e:
        if os.path.exists(dst): os.remove(dst)
        return name, False, str(e)[:80]
ok = {}
CH = 400
for i in range(0, len(items), CH):
    chunk = items[i:i + CH]
    with ThreadPoolExecutor(10) as ex:
        for name, good, err in ex.map(work, chunk):
            ok[name] = good
            if not good: print("FAIL", name, err)
    open("manifest.txt", "w").write("".join(n + "\n" for n in dict.fromkeys(x[1] for x in items) if ok.get(n)))
    subprocess.run("git config user.name photo-bot; git config user.email photo-bot@users.noreply.github.com; git add images manifest.txt; git commit -qm 'images %d'; git pull -q --rebase origin $GITHUB_REF_NAME || true; git push -q origin HEAD" % i, shell=True)
    print("CHUNK", i, "MB", subprocess.run("du -sm images", shell=True, capture_output=True, text=True).stdout.split()[0], flush=True)
print("OK_COUNT", sum(ok.values()), "OF", len(items))
