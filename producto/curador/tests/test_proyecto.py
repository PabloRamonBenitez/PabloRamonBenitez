"""El proyecto de fotos (curador/proyecto.py): del sitio y el nombre a una carpeta con las mejores fotos, con lo que propone el agente
y lo que acepta el usuario. Sin red: la búsqueda del agente se sustituye por una de prueba."""
import io, json, os
import pytest
from PIL import Image
from curador import proyecto as PR


def _jpg(color):
    b = io.BytesIO(); Image.new("RGB", (64, 48), color).save(b, "JPEG"); return b.getvalue()


def _curar_de_prueba(carpeta_trabajo):
    """Lo que devolvería el agente: tres candidatas descargadas (una propuesta, una descartada, una que sobra) y nada pagado."""
    def curar(nombre, sitio, salida, **k):
        os.makedirs(salida, exist_ok=True); C = []
        for i, (sel, rech) in enumerate([(True, None), (False, "no parece el edificio (0,21)"), (False, None)]):
            r = os.path.join(salida, f"c{i}.jpg"); open(r, "wb").write(_jpg((40 * i, 90, 120)))
            C.append(dict(id=f"c{i}", source="commons", source_url=f"https://ejemplo.invalid/{i}", local_path=r, title=f"foto {i}", license="CC BY 4.0",
                          year=2001 + i, selected=sel, rejected=rech, azimuth_deg=90.0 * i, elevation_band="street"))
        return None, C, [C[0]], dict(busquedas_de_pago=dict(usadas=0))
    return curar


def test_el_proyecto_vive_fuera_del_repositorio(tmp_path):
    with pytest.raises(ValueError, match="fuera del repositorio"):
        PR.crear("Un edificio", "Una ciudad", os.path.join(PR.REPO, "producto", "proyecto_prueba"))


def test_del_nombre_a_la_carpeta(tmp_path):
    c = PR.crear("Un edificio", "Una ciudad", str(tmp_path / "p"))
    P = PR.buscar(c, curar=_curar_de_prueba(tmp_path))
    assert P["busqueda"]["estado"] == "hecha" and P["busqueda"]["pago"] == 0
    R = PR.resumen(P); assert R["encontradas"] == 3 and R["propuestas"] == 1
    prop = {f["id"]: f["propone"] for f in P["fotos"]}; assert prop == {"c0": "aceptar", "c1": "quitar", "c2": "quitar"}
    assert "no parece" in next(f for f in P["fotos"] if f["id"] == "c1")["por_que"]
    with pytest.raises(ValueError, match="ninguna foto aceptada"): PR.hacer_carpeta(c)        # lo que nadie ha mirado no entra
    PR.subir(c, "mia.jpg", _jpg((200, 10, 10)))
    PR.aceptar_lo_propuesto(c)                                                               # c0 y la mía, aceptadas; c1 y c2, quitadas
    PR.decidir(c, "c2", "aceptar")                                                           # el usuario manda sobre la propuesta
    F = PR.hacer_carpeta(c)
    ids = [im["id"] for im in F["imagenes"]]; assert len(ids) == 3 and "c1" not in ids and "c2" in ids
    assert F["formato"] == 2 and all(im["acepto"] == "usuario" for im in F["imagenes"])
    assert next(im for im in F["imagenes"] if im["id"] == "c2")["propuso"] == "nadie"
    assert len([n for n in os.listdir(os.path.join(c, "mejores")) if n.endswith(".jpg")]) == 3
    from proceso import esquema
    assert esquema.validar_archivo("fuentes.json", json.load(open(os.path.join(c, "mejores", "fuentes.json"), encoding="utf-8")), c) == []


def test_buscar_otra_vez_no_borra_lo_decidido_ni_lo_subido(tmp_path):
    c = PR.crear("Un edificio", "Una ciudad", str(tmp_path / "p")); cur = _curar_de_prueba(tmp_path)
    PR.buscar(c, curar=cur); PR.subir(c, "mia.png", _jpg((1, 2, 3))); PR.decidir(c, "c1", "aceptar")
    P = PR.buscar(c, curar=cur)
    assert next(f for f in P["fotos"] if f["id"] == "c1")["decision"] == "aceptar" and PR.resumen(P)["subidas"] == 1


def test_un_archivo_que_no_es_imagen_no_entra(tmp_path):
    c = PR.crear("Un edificio", "Una ciudad", str(tmp_path / "p"))
    with pytest.raises(ValueError, match="no es una imagen"): PR.subir(c, "notas.txt", b"hola")


def test_la_pantalla_responde(tmp_path):
    """La pantalla: crear, subir, decidir y hacer la carpeta por su API."""
    import threading, urllib.request
    from http.server import ThreadingHTTPServer
    from pantalla import proyecto as PP
    s = ThreadingHTTPServer(("127.0.0.1", 0), PP.Pantalla); threading.Thread(target=s.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{s.server_port}"
    def post(ruta, cuerpo, cab=None):
        r = urllib.request.Request(base + ruta, data=cuerpo, headers=cab or {"Content-Type": "application/json"}, method="POST")
        return json.loads(urllib.request.urlopen(r).read())
    try:
        assert b"Fotos del edificio" in urllib.request.urlopen(base + "/").read()
        P = post("/api/crear", json.dumps(dict(nombre="Un edificio", sitio="Una ciudad", carpeta=str(tmp_path / "p"), buscar=False)).encode())
        assert P["nombre"] == "Un edificio"
        P = post("/api/subir", _jpg((9, 9, 9)), {"X-Nombre": "mia.jpg"}); ident = P["fotos"][0]["id"]
        assert urllib.request.urlopen(base + P["fotos"][0]["ver"]).read()[:2] == b"\xff\xd8"
        post("/api/decidir", json.dumps(dict(id=ident, decision="aceptar")).encode())
        R = post("/api/carpeta", b"{}"); assert R["hecha"]["fotos"] == 1
    finally: s.shutdown()
