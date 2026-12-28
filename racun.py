"""Crta racun iz kafica Anteiku sa trenutnom statistikom MAL profila.

Procita javni profil, upise brojeve u racun.html, slika ga Chrome-om i pravi
1-anime.gif, 2-manga.png i 3-instagram.png. Ako bilo sta nije u redu, prekida
rad pre nego sto dirne stare slike.
"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from PIL import Image, ImageChops

PROFIL = "animemotivatio25"
OVDE = Path(__file__).resolve().parent
SIRINA, VISINA, REZ1, REZ2 = 798, 968, 498, 858
TRAJANJE = [2800, 60, 60, 210, 90, 620, 80, 80, 80, 80]      # kadrovi zenice, u ms
BOJE = ["#4fb884", "#e6bd55", "#5b8def", "#dc2f48", "#eef1f5"]
NAZIVI = {"anime": ["Watching", "On hold", "Completed", "Dropped", "Plan to watch"],
          "manga": ["Reading", "On hold", "Completed", "Dropped", "Plan to read"]}


def stranica():
    zahtev = urllib.request.Request(f"https://myanimelist.net/profile/{PROFIL}", headers={"User-Agent": "Mozilla/5.0"})
    for pokusaj in range(4):
        try:
            with urllib.request.urlopen(zahtev, timeout=30) as o:
                return o.read().decode("utf-8")
        except Exception as g:
            print(f"MAL, pokusaj {pokusaj + 1}: {g}")
            time.sleep(15 * (pokusaj + 1) if pokusaj < 3 else 0)
    sys.exit("MAL nije odgovorio, stare slike ostaju.")


def statistika(t):
    broj = lambda s: int(s.replace(",", ""))
    izlaz = {}
    for vrsta in ("anime", "manga"):
        m = re.search(rf'<div class="stats {vrsta}">([\s\S]*?)<div class="updates {vrsta}', t)
        if not m:
            sys.exit(f"Na profilu nema dela sa statistikom ({vrsta}). MAL je mozda promenio stranicu.")
        b = m.group(1)
        n = [broj(x) for x in re.findall(r'<span class="di-ib fl-r lh10">([\d,]+)</span>', b)]
        ukupno = re.search(r"Total Entries</span>\s*<span[^>]*>([\d,]+)<", b)
        dani = re.search(r"Days: </span>\s*([\d.,]+)", b)
        prosek = re.search(r"score-label[^>]*>([\d.]+)", b)
        if len(n) != 5 or not (ukupno and dani and prosek) or sum(n) != broj(ukupno.group(1)):
            sys.exit(f"Brojevi se ne slazu ({vrsta}): {n}. Stare slike ostaju.")
        n = [n[0], n[2], n[1], n[3], n[4]]                    # redosled kao na listi
        izlaz[vrsta] = {"d": [{"n": a, "v": v, "c": c} for a, v, c in zip(NAZIVI[vrsta], n, BOJE)],
                        "t": sum(n), "dani": dani.group(1), "prosek": prosek.group(1)}
    return izlaz


def datum():
    try:
        from zoneinfo import ZoneInfo
        d = datetime.datetime.now(ZoneInfo("Europe/Belgrade"))
    except Exception:
        d = datetime.datetime.now()
    return f"{d.day} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[d.month - 1]} {d.year}"


def chrome():
    for p in (os.environ.get("CHROME"), "google-chrome", "chromium", "chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        n = p and (shutil.which(p) or (p if os.path.exists(p) else None))
        if n:
            return n
    sys.exit("Chrome nije nadjen.")


def pokreni(adresa, rad, *dodatno):
    k = [chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--no-first-run",
         f"--user-data-dir={rad / 'chrome'}", f"--window-size={SIRINA},1200", "--virtual-time-budget=10000", *dodatno, adresa]
    if os.environ.get("GITHUB_ACTIONS"):
        k.insert(1, "--no-sandbox")
    return subprocess.run(k, capture_output=True, timeout=120).stdout.decode("utf-8", "replace")


def kadrovi(podaci, rad):
    strana = rad / "racun.html"
    t = (OVDE / "racun.html").read_text(encoding="utf-8")
    strana.write_text(t.replace("/*PODACI*/null", json.dumps(podaci).replace("<", "\\u003c")), encoding="utf-8")
    for pokusaj in range(3):
        if 'data-font="ok"' in pokreni(strana.as_uri(), rad, "--dump-dom"):
            break
        time.sleep(5)
    else:
        sys.exit("Font Archivo nije ucitan, stare slike ostaju.")
    izlaz = []
    for i in range(len(TRAJANJE)):
        f = rad / f"{i}.png"
        pokreni(f"{strana.as_uri()}#{i}", rad, f"--screenshot={f}")
        s = Image.open(f).convert("RGB")
        if s.width != SIRINA or s.height < VISINA or s.getpixel((790, 700)) != (196, 24, 47):
            sys.exit(f"Slika {i} nije ispravna ({s.size}), stare slike ostaju.")
        izlaz.append(s.crop((0, 0, SIRINA, VISINA)))
    return izlaz


def paleta(slike):
    """256 boja, s tim da su najcesce potpuno tacne, da se spoj sa donjom slikom ne vidi."""
    uzorak = Image.new("RGB", (SIRINA, REZ1 * 3))
    for i, s in enumerate((slike[0], slike[len(slike) // 2], slike[-1])):
        uzorak.paste(s, (0, i * REZ1))
    p = uzorak.quantize(256, method=Image.Quantize.MEDIANCUT).getpalette()[:768]
    p += [0] * (768 - len(p))
    zauzeto = set()
    for _, b in sorted(uzorak.getcolors(1 << 24), reverse=True)[:20]:
        i = min((i for i in range(256) if i not in zauzeto), key=lambda i: sum((p[3 * i + j] - b[j]) ** 2 for j in range(3)))
        zauzeto.add(i)
        p[3 * i:3 * i + 3] = b
    r = Image.new("P", (1, 1))
    r.putpalette(p)
    return r


def snimi(slike, gde):
    gore = [s.crop((0, 0, SIRINA, REZ1)) for s in slike]
    p = paleta(gore)
    izlaz = [gore[0].quantize(palette=p, dither=Image.Dither.NONE)]
    for a, b in zip(gore, gore[1:]):                          # menjaju se samo pikseli koji su se pomerili
        maska = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 2 else 0)
        c = izlaz[-1].copy()
        c.paste(b.quantize(palette=p, dither=Image.Dither.NONE), (0, 0), maska)
        izlaz.append(c)
    izlaz[0].save(gde / "1-anime.gif", save_all=True, append_images=izlaz[1:], duration=TRAJANJE, loop=0, disposal=1, optimize=False)
    slike[0].crop((0, REZ1, SIRINA, REZ2)).save(gde / "2-manga.png", optimize=True)
    slike[0].crop((0, REZ2, SIRINA, VISINA)).save(gde / "3-instagram.png", optimize=True)


def main():
    podaci = statistika(stranica())
    podaci["datum"] = datum()
    for v in ("anime", "manga"):
        print(v, {x["n"]: x["v"] for x in podaci[v]["d"]}, "ukupno", podaci[v]["t"], "dani", podaci[v]["dani"], "prosek", podaci[v]["prosek"])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as r:
        rad = Path(r)
        slike = kadrovi(podaci, rad)
        (rad / "gotovo").mkdir()
        snimi(slike, rad / "gotovo")
        for f in (rad / "gotovo").iterdir():
            shutil.copyfile(f, OVDE / f.name)
            print(f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
