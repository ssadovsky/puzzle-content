# Собирает сайт из папки img/ в папку _site/: сжатые jpg + catalog.json для игры.
# Запускает его GitHub сам (см. .github/workflows/publish.yml). Имена файлов любые, можно по-русски.
import hashlib, json, os, shutil, subprocess, sys
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, "img"), os.path.join(HERE, "_site")
MAX_SIDE, QUALITY = 1536, 90


def added(path):
    """Когда файл впервые попал в репозиторий: старые картинки идут первыми, новые - в конец."""
    r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%ct", "--", path],
                       cwd=HERE, capture_output=True, text=True)
    t = r.stdout.split()
    return int(t[-1]) if r.returncode == 0 and t else int(os.path.getmtime(path))


shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, "img"))
files = [f for f in os.listdir(SRC) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
files.sort(key=lambda f: (added(os.path.join(SRC, f)), f))

items, seen, bad = [], set(), []
for f in files:
    p = os.path.join(SRC, f)
    # id = отпечаток содержимого: заменили картинку - игра скачает новую; дубликаты отбрасываются
    pid = hashlib.sha1(open(p, "rb").read()).hexdigest()[:16]
    if pid in seen:
        print("дубликат, пропуск:", f)
        continue
    try:
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    except Exception as e:
        bad.append(f)
        print("НЕ ЧИТАЕТСЯ:", f, e)
        continue
    seen.add(pid)
    im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    im.save(os.path.join(OUT, "img", pid + ".jpg"), quality=QUALITY)
    items.append({"id": pid, "file": "img/" + pid + ".jpg", "title": os.path.splitext(f)[0]})
    print("ok", im.size, f)

with open(os.path.join(OUT, "catalog.json"), "w", encoding="utf-8") as h:
    json.dump({"version": 1, "puzzles": items}, h, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as h:
    h.write('<!DOCTYPE html><meta charset="utf-8"><title>Puzzle content</title><p>Pictures for the puzzle game: %d</p>' % len(items))
pol = os.path.join(HERE, "privacy.html")
if os.path.exists(pol):
    if "CONTACT_EMAIL" in open(pol, encoding="utf-8").read():
        print("privacy.html НЕ опубликован: не вписаны имя и email")
    else:
        shutil.copy(pol, OUT)
print("Готово:", len(items), "картинок")
if bad:
    sys.exit("Есть битые файлы: " + ", ".join(bad))
