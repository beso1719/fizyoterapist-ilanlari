"""Fizyoterapist ilanlarını toplar, docs/ilanlar.json dosyasına yazar. Ek paket gerekmez."""
import datetime as dt, hashlib, html, json, pathlib, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

KOK = pathlib.Path(__file__).parent
CIKTI = KOK / "docs" / "ilanlar.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}
ANA = "Gaziantep"
YAKIN = ["Kilis", "Şanlıurfa", "Kahramanmaraş", "Adıyaman", "Osmaniye", "Hatay", "Adana"]
BEKLE = 2          # aynı siteye iki istek arası (sn)
KAYIP_GUN = 2      # listeden düşen ilan bu kadar gün daha tutulur

def sade(s):
    s = s.replace("İ", "i").replace("I", "ı").lower().replace("\u0307", "")
    return s.translate(str.maketrans("çğıöşüâî", "cgiosuai"))

def temiz(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def getir(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return r.read().decode("utf-8", "replace")

def bul(p, s):
    m = re.search(p, s, re.S)
    return m[1] if m else ""

def uygun(baslik, sehir):
    b = sade(baslik)
    if "fizyoterap" in b:
        return "yardimci" not in b and "stajyer" not in b
    yerel = sade(ANA) in sade(sehir) or any(sade(y) in sade(sehir) for y in YAKIN)
    return yerel and bool(re.search(r"pilates|manuel terap|rehabilitasyon uzman", b))

def bolge(sehir):
    s = sade(sehir)
    if sade(ANA) in s: return "antep"
    return "yakin" if any(sade(y) in s for y in YAKIN) else "diger"

# --- ayrıştırıcılar: html -> [(baslik, kurum, sehir, link, yayin, ozet, son_tarih)]
def isinolsun(t):
    c = []
    for a in re.findall(r"<article.*?</article>", t, re.S):
        link = bul(r'href="(/is-ilani/[^"]+)"', a)
        if link:
            c.append((temiz(bul(r'data-job-link[^>]*>(.*?)</a>', a)), temiz(bul(r'_company"[^>]*title="([^"]*)"', a)),
                      temiz(bul(r'data-city="([^"]*)"', a)), "https://isinolsun.com" + link,
                      temiz(bul(r'data-card-status[^>]*>(.*?)</span>', a)), "", ""))
    return c

def eleman(t):
    c = []
    for a in re.split(r'id="ilan_id_', t)[1:]:
        link = bul(r'href="(https://www\.eleman\.net/is-ilani/[^"]+)"', a)
        alt = bul(r'c-showcase-box__subtitle">(.*?)</span>', a)
        p = re.split(r"<br\s*/?>", alt)
        if link:
            c.append((temiz(bul(r'<h3[^>]*>(.*?)(?:<div|</h3>)', a)), temiz(p[0]), temiz(p[1]) if len(p) > 1 else "",
                      link, "", temiz(bul(r'c-showcase-box__text[^>]*>(.*?)</span>', a)), ""))
    return c

def yenibiris(t):
    c = []
    for a in re.split(r'gtmId" data-id="', t)[1:]:
        link = bul(r'href="(https://www\.yenibiris\.com/is-ilani/[^"]+)"', a)
        if link:
            c.append((temiz(bul(r'gtmTitle"[^>]*>(.*?)</a>', a)), temiz(bul(r'jobCompanyLnk"[^>]*>(.*?)</div>', a)),
                      temiz(bul(r'gtmLocation"[^>]*>(.*?)</div>', a)), link,
                      temiz(bul(r'<div title="([^"]*)">[^<]*</div></div>', a)), "", ""))
    return c

def secretcv(t):
    c = []
    for a in re.split(r'data-job-detail-link', t)[1:]:
        link = bul(r'href="(https://www\.secretcv\.com/[^"]+-is-ilanlari-\d+)"', a)
        if link:
            c.append((temiz(bul(r'class="title[^>]*>(.*?)</a>', a)), temiz(bul(r'class="company[^>]*>(.*?)</a>', a)),
                      temiz(bul(r'bi-geo-alt-fill"></i>(.*?)</span>', a)), link,
                      temiz(bul(r"İlan Tarihi:(.*?)</small>", a)), "", ""))
    return c

UNI_IL = {"dicle": "Diyarbakır", "akdeniz": "Antalya", "hacettepe": "Ankara", "ankara": "Ankara", "gazi ": "Ankara",
          "van yuzuncu": "Van", "ataturk": "Erzurum", "ege ": "İzmir", "dokuz eylul": "İzmir", "selcuk": "Konya",
          "necmettin": "Konya", "firat": "Elazığ", "inonu": "Malatya", "erciyes": "Kayseri", "cukurova": "Adana",
          "harran": "Şanlıurfa", "sutcu imam": "Kahramanmaraş", "mustafa kemal": "Hatay", "uludag": "Bursa",
          "pamukkale": "Denizli", "suleyman demirel": "Isparta", "karadeniz teknik": "Trabzon", "celal bayar": "Manisa"}
ILLER = ("Adana Adıyaman Afyonkarahisar Ağrı Aksaray Amasya Ankara Antalya Ardahan Artvin Aydın Balıkesir Bartın Batman "
         "Bayburt Bilecik Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Düzce Edirne Elazığ "
         "Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Iğdır Isparta İstanbul İzmir Kahramanmaraş "
         "Karabük Karaman Kars Kastamonu Kayseri Kırıkkale Kırklareli Kırşehir Kilis Kocaeli Konya Kütahya Malatya Manisa "
         "Mardin Mersin Muğla Muş Nevşehir Niğde Ordu Osmaniye Rize Sakarya Samsun Siirt Sinop Sivas Şanlıurfa Şırnak "
         "Tekirdağ Tokat Trabzon Tunceli Uşak Van Yalova Yozgat Zonguldak").split()

def kurum_ili(ad):
    s = sade(ad)
    for k, v in UNI_IL.items():
        if k in s: return v
    return next((i for i in ILLER if re.search(r"\b" + sade(i), s)), "Türkiye geneli")

def memurol(t):
    c, bugun = [], dt.date.today().isoformat()
    for a in re.findall(r'<a href="/ilan/[^"]+#dept=fizyoterapist".*?</a>', t, re.S):
        son = bul(r'<time datetime="([\d-]+)"', a)
        if son and son < bugun: continue
        ad = temiz(bul(r"<h2[^>]*>(.*?)</h2>", a))
        kurum = re.split(r"\s\d", ad)[0]
        c.append(("Fizyoterapist: " + ad, kurum, kurum_ili(kurum),
                  "https://memurol.com" + bul(r'href="([^"]+)"', a), "", "", son))
    return c

def ncr(t):
    c = []
    for a in re.findall(r"<article class=\"career-job-card.*?</article>", t, re.S):
        c.append((temiz(bul(r"<h3>(.*?)</h3>", a)), "NCR International Hospital", ANA,
                  "https://ncrhospital.com" + bul(r'href="([^"]+)"', a), "", "", ""))
    return c

I = "https://isinolsun.com/is-ilanlari/"
# ad, tür, ayrıştırıcı, adresler, sayfanın gerçekten geldiğini gösteren iz
KAYNAKLAR = [
    ("isinolsun.com", "ozel", isinolsun, [I + "fizyoterapist", I + "gaziantep-fizyoterapist", I + "gaziantep"] +
        [I + sade(y) + "-fizyoterapist" for y in YAKIN], "<article"),
    ("eleman.net", "ozel", eleman, ["https://www.eleman.net/is-ilanlari/fizyoterapist",
        "https://www.eleman.net/is-ilanlari/gaziantep/fizyoterapist"], "ilan_id_"),
    ("yenibiris.com", "ozel", yenibiris, ["https://www.yenibiris.com/is-ilanlari/fizyoterapist",
        "https://www.yenibiris.com/is-ilanlari/gaziantep-fizyoterapist"], "gtmId"),
    ("secretcv.com", "ozel", secretcv, ["https://www.secretcv.com/is-ilanlari/fizyoterapist-is-ilanlari",
        "https://www.secretcv.com/is-ilanlari/gaziantep-fizyoterapist-is-ilanlari"], "Fizyoterapist İş İlanları"),
    ("memurol.com", "kamu", memurol, ["https://memurol.com/ilan/fizyoterapist-alimi-ilanlari"], "#dept=fizyoterapist"),
    ("ncrhospital.com", "ozel", ncr, ["https://ncrhospital.com/en/about/career"], "career-job"),
]

def tara(k):
    ad, tur, ayir, adresler, iz = k
    ilan, saglam, hata = {}, False, ""
    for n, u in enumerate(adresler):
        if n: time.sleep(BEKLE)
        try:
            t = getir(u)
        except Exception as e:
            hata = hata or f"{type(e).__name__}: {e}"[:120]
            if n == 0: break      # ana sayfa gelmiyorsa siteyi zorlama
            continue
        if n == 0: saglam = iz in t
        for b, kurum, sehir, link, yayin, ozet, son in ayir(t):
            if tur == "ozel" and not uygun(b, sehir): continue
            ilan[link] = dict(id=hashlib.sha1(link.encode()).hexdigest()[:12], baslik=b, kurum=kurum, sehir=sehir,
                              bolge=bolge(sehir), tur=tur, kaynak=ad, link=link, yayin=yayin, ozet=ozet, son=son)
    if not saglam and not hata: hata = "Sayfa yapısı değişmiş olabilir"
    return ad, saglam, hata, list(ilan.values())

def birlestir(eski, sonuc, simdi):
    """İlk görülme tarihini korur; bozulan kaynağın eski ilanlarını silmez."""
    once = {i["id"]: i for i in eski.get("ilanlar", [])}
    yeni, bozuk = {}, {a for a, ok, _, _ in sonuc if not ok}
    for _, _, _, ilanlar in sonuc:
        for i in ilanlar:
            yeni[i["id"]] = {**i, "ilk": once.get(i["id"], {}).get("ilk", simdi), "gorulme": simdi}
    t = dt.datetime.fromisoformat(simdi)
    for k, i in once.items():
        if k in yeni or (i["son"] and i["son"] < simdi[:10]): continue
        if i["kaynak"] in bozuk or (i["tur"] == "ozel" and t - dt.datetime.fromisoformat(i["gorulme"]) < dt.timedelta(days=KAYIP_GUN)):
            yeni[k] = i
    tek = {}                      # aynı kurumun kopya ilanlarından en eski görüleni kalır
    for i in sorted(yeni.values(), key=lambda i: (i["ilk"], i["id"])):
        anahtar = (sade(i["baslik"]), sade(i["kurum"]), sade(i["sehir"])) if i["kurum"] and "gizli" not in sade(i["kurum"]) else i["id"]
        tek.setdefault(anahtar, i)
    yeni = {i["id"]: i for i in tek.values()}
    sira = {"antep": 0, "yakin": 1, "diger": 2}
    # yeni ilan üstte, aynı anda bulunanlarda Gaziantep önce
    return sorted(sorted(yeni.values(), key=lambda i: sira[i["bolge"]]), key=lambda i: i["ilk"], reverse=True)

def main():
    simdi = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    eski = json.loads(CIKTI.read_text("utf-8")) if CIKTI.exists() else {}
    with ThreadPoolExecutor(len(KAYNAKLAR)) as p:
        sonuc = list(p.map(tara, KAYNAKLAR))
    for ad, ok, hata, il in sonuc:
        print(f"{'TAMAM' if ok else 'SORUN':6}{ad:18}{len(il):4} ilan  {hata}")
    if not any(ok for _, ok, _, _ in sonuc):
        sys.exit("Hiçbir kaynak okunamadı, eski liste korundu.")
    ilanlar = birlestir(eski, sonuc, simdi)
    CIKTI.write_text(json.dumps(dict(guncelleme=simdi, kaynaklar=[dict(ad=a, ok=o, adet=len(i)) for a, o, _, i in sonuc],
                                     ilanlar=ilanlar), ensure_ascii=False, indent=1), "utf-8")
    print("toplam", len(ilanlar), {b: sum(i["bolge"] == b for i in ilanlar) for b in ("antep", "yakin", "diger")})

if __name__ == "__main__":
    main()
