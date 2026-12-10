import os, sys, json, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from curador import geo, seleccion as S, investigacion as I, colectores as C
from curador.modelos import Candidata, Edificio


class Geo(unittest.TestCase):
    def test_bearing(self):
        self.assertAlmostEqual(geo.bearing(0, 0, 1, 0), 0, 3); self.assertAlmostEqual(geo.bearing(0, 0, 0, 1), 90, 3)
    def test_sector(self):
        self.assertEqual(geo.sector(0), 0); self.assertEqual(geo.sector(359), 0); self.assertEqual(geo.sector(22.5), 1); self.assertEqual(geo.sector(180), 8)


class Seleccion(unittest.TestCase):
    def test_cubre_sectores_antes_que_repetir(self):
        b = Edificio(name="x", city="y", centroid_lat=50, centroid_lon=30)
        cs = []
        for i in range(12):   # 10 fotos desde el sur (mejor calidad) y 2 desde el norte
            lat = 49.999 if i < 10 else 50.001
            cs.append(Candidata(id=str(i), source="t", source_url="", image_url="", local_path="x", cam_lat=lat, cam_lon=30, elevation_band="street", quality_score=0.9 if i < 10 else 0.5))
        S.acimutes(cs, b); el = S.seleccionar(cs, (2, 2))
        self.assertEqual({geo.sector(c.azimuth_deg) for c in el}, {0, 8})
    def test_pastvu_direccion(self):
        b = Edificio(name="x", city="y"); c = Candidata(id="a", source="pastvu", source_url="", image_url="", heading_deg=0)
        S.acimutes([c], b); self.assertEqual(c.azimuth_deg, 180)


class Outreach(unittest.TestCase):
    def test_no_inventa_correos(self):
        b = Edificio(name="x", city="y", names={"en": ["zzzz-no-existe-qq"]})
        leads = I.custodios(b, [], {"licitaciones": []}, [])
        self.assertTrue(all((not l["email"]) or l["email_verified"] for l in leads))


class Inbox(unittest.TestCase):
    def test_manual_inbox(self):
        d = tempfile.mkdtemp(); from PIL import Image
        Image.new("RGB", (800, 600)).save(os.path.join(d, "a.jpg")); json.dump(dict(source="instagram", autor="@foto", permiso="cedida por correo"), open(os.path.join(d, "a.json"), "w"))
        cs = C.manual_inbox(d); self.assertEqual(len(cs), 1); self.assertEqual(cs[0].source, "manual_inbox:instagram"); self.assertEqual(cs[0].license, "cedida por correo")


if __name__ == "__main__":
    unittest.main()


def test_verificacion_geometrica_rechaza_ajena(tmp_path):
    """Una vista desplazada de la misma escena encaja; una escena distinta no."""
    import numpy as np, cv2
    from curador.modelos import Candidata
    from curador import verificacion as V
    rng = np.random.default_rng(0)
    base = (rng.random((900, 1200)) * 255).astype(np.uint8)
    base = cv2.GaussianBlur(base, (5, 5), 0)
    for _ in range(300):
        x, y = rng.integers(0, 1150), rng.integers(0, 850)
        cv2.rectangle(base, (int(x), int(y)), (int(x) + 40, int(y) + 30), int(rng.integers(0, 255)), -1)
    otra = cv2.GaussianBlur((np.random.default_rng(9).random((900, 1200)) * 255).astype(np.uint8), (5, 5), 0)
    M = np.float32([[1, 0.05, 30], [0.02, 1, 20]])
    vista = cv2.warpAffine(base, M, (1200, 900))
    rutas = {}
    for n, im in (("raiz", base), ("misma", vista), ("ajena", otra)):
        rutas[n] = str(tmp_path / f"{n}.png"); cv2.imwrite(rutas[n], im)
    cands = [Candidata(id=n, source="t", source_url="", image_url="", local_path=p) for n, p in rutas.items()]
    r = V.verificar(cands, ["raiz"])
    assert r["misma"][0] and not r["ajena"][0]


def test_consultas_del_tablero_por_turnos_sin_repetir_y_con_tope():
    from curador.planificador import consultas_del_tablero
    P = [dict(tipo="buscar", estado="acotada", para_el_buscador=dict(consultas=["a1", "a2", "a3"])),
         dict(tipo="buscar", estado="niebla", para_el_buscador=dict(consultas=["n1", "n2", "a1"])),
         dict(tipo="leer", estado="niebla"), dict(tipo="resolver")]
    assert consultas_del_tablero(P) == ["n1", "a1", "n2", "a2", "a3"]                 # primero lo que no se sabe; una de cada, por turnos; sin repetir
    assert consultas_del_tablero(P, max_consultas=2) == ["n1", "a1"] and consultas_del_tablero([]) == []
