"""Tek seferlik: indirilen rehber sayfalarından docs/kurumlar.json üretir. Kullanım: python kurumlar_uret.py <klasör>"""
import html, json, pathlib, re, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
D = pathlib.Path(sys.argv[1]); B = "http://www.kursunkalem.com"
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8", "replace")
def satir(t):
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", "", t, flags=re.S)
    return [x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "\n", t)).split("\n") if x.strip()]
def kisa(ad):
    ad = re.sub(r"\s*Öze?l Eğitim [Vv]e Rehabilitasyon Merkezi.*$", "", ad); return re.sub(r"^Özel ", "", ad)
def tel(s):
    s = re.sub(r"\D", "", s)[-10:]; return "+90" + s if len(s) == 10 else ""
R = {}
x = satir((D / "d3.html").read_text("utf-8"))
for i, l in enumerate(x):
    if l.startswith("+90") and "Özel" in x[i-4]:
        R[kisa(x[i-4])] = dict(ad=kisa(x[i-4]), tur="rehab", ilce="Şehitkamil", tel=tel(l), adres="")
def ilce(p):
    kod, ad = p; t = get(f"{B}/gaziantep/{kod}/egitim-ve-rehabilitasyon-merkezleri/"); c = []
    s = satir(t)
    for l in sorted(set(re.findall(rf'href="(/gaziantep/{kod}/[^"]*rehabilitasyon-merkezi/)"', t))):
        d = satir(get(B + l)); n = next((z for z in d if re.search("Rehabilitasyon Merkezi", z) and "»" not in z and "Merkezleri" not in z), "")
        n = re.sub(rf"^{ad}\s+", "", n)
        g = next((i for i, z in enumerate(s) if "»" in z and n and kisa(z.split("»")[-1].strip()) == kisa(n)), None)
        telno = next((tel(z) for z in d if re.search(r"^:?\s*\(?0?\d{3}\)", z)), "")
        c.append(dict(ad=kisa(n), tur="rehab", ilce=ad, tel=telno, adres=s[g+1] if g is not None else ""))
    return c
with ThreadPoolExecutor(3) as p:
    for c in p.map(ilce, [("sahinbey", "Şahinbey"), ("nizip", "Nizip"), ("islahiye", "İslahiye"), ("nurdagi", "Nurdağı"), ("araban", "Araban")]):
        for k in c:
            if k["ad"]: R.setdefault(k["ad"], k)
H = [("SANKO Üniversitesi Hastanesi", "+903422115000", "https://kariyer.sanshine.com.tr/Hastane"),
     ("Hatem Hastanesi", "+903422201515", "https://ulakbel.hatemhastanesi.com.tr/WebBasvuru/hatem-is-basvuru"),
     ("NCR International Hospital", "4449930", "https://ncrhospital.com/en/about/career/general"),
     ("Liv Hospital Gaziantep", "4444548", "https://www.livhospital.com/insan-kaynaklari"),
     ("Defa Life Hastanesi", "+903423353332", "https://defalife.com.tr/kurumsal/insan-kaynaklari/"),
     ("Özel Kemal Bayındır Hastanesi", "+903423602707", "https://www.ozelkemalbayindir.com/kariyer"),
     ("Düztepe Yaşam Hastanesi", "+903422117777", "https://duztepeyasamhastanesi.com/icerik.php?b=kurumsal&s=insan-kaynaklari")]
S = [dict(ad=a, tur="hastane", ilce="", tel=t, adres="", basvuru=b) for a, t, b in H]
S.append(dict(ad="Fizyomer Pilates ve Yoga Merkezi", tur="pilates", ilce="", tel="+905311041222", adres="", basvuru="https://www.fizyomeryoga.com"))
R.get("Gaziantep Doğuş", {}).update(tel="+903423363600")   # rehabilitasyon.com kurum sayfası
S += sorted(R.values(), key=lambda k: (k["tel"] == "", k["ilce"], k["ad"]))
(pathlib.Path(__file__).parent / "docs" / "kurumlar.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), "utf-8")
print(len(S), "kurum,", sum(bool(k["tel"]) for k in S), "telefonlu")
