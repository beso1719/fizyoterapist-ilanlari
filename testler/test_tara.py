import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import tara
T = "2026-12-29T08:00:00+00:00"
def il(id, **k): return {**dict(id=id, son="", kaynak="a", tur="ozel", bolge="diger", ilk="2026-12-20T08:00:00+00:00", gorulme="2026-12-20T08:00:00+00:00", baslik="F", kurum="K"+id, sehir="S"), **k}
class Test(unittest.TestCase):
    def test_uygun(self):
        self.assertTrue(tara.uygun("FİZYOTERAPİST", "İzmir"))
        self.assertFalse(tara.uygun("Fizyoterapist Yardımcısı", "Gaziantep"))
        self.assertTrue(tara.uygun("Pilates Eğitmeni", "Gaziantep - Şehitkamil"))
        self.assertFalse(tara.uygun("Pilates Eğitmeni", "İstanbul"))
        self.assertFalse(tara.uygun("Fizik Tedavi Teknikeri", "Gaziantep"))
    def test_bolge(self):
        self.assertEqual([tara.bolge(x) for x in ("GAZİANTEP", "Şanlıurfa", "Ankara")], ["antep", "yakin", "diger"])
    def test_kurum_ili(self):
        self.assertEqual(tara.kurum_ili("Gaziantep Üniversitesi"), "Gaziantep")
        self.assertEqual(tara.kurum_ili("Gazi Üniversitesi"), "Ankara")
        self.assertEqual(tara.kurum_ili("Van Yüzüncü Yıl Üniversitesi"), "Van")
        self.assertEqual(tara.kurum_ili("Sağlık Bakanlığı"), "Türkiye geneli")
    def test_ilk_gorulme_korunur(self):
        r = tara.birlestir({"ilanlar": [il("1")]}, [("a", True, "", [il("1", ilk="x")])], T)
        self.assertEqual(r[0]["ilk"], "2026-12-20T08:00:00+00:00")
    def test_dusen_silinir_bozuk_kaynak_korunur(self):
        self.assertEqual(tara.birlestir({"ilanlar": [il("1")]}, [("a", True, "", [])], T), [])
        self.assertEqual(len(tara.birlestir({"ilanlar": [il("1")]}, [("a", False, "x", [])], T)), 1)
    def test_suresi_gecen_silinir(self):
        self.assertEqual(tara.birlestir({"ilanlar": [il("1", son="2026-12-28")]}, [("a", False, "", [])], T), [])
    def test_kopya_tek_kalir(self):
        r = tara.birlestir({}, [("a", True, "", [il("1", kurum="K"), il("2", kurum="K"), il("3", kurum="Gizli"), il("4", kurum="Gizli")])], T)
        self.assertEqual(len(r), 3)
unittest.main()
