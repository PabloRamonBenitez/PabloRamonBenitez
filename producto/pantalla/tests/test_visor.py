"""El paquete del visor de edificios (pantalla/visor.py), con un proyecto inventado en una carpeta temporal: cada pieza del 3D lleva lo
que le queda, lo que no se puede dibujar va aparte con lo que le falta, los pasos de Google Earth pasan tal cual, el STL sale con todas
las piezas, nunca se escribe dentro del repositorio, y la página solo carga lo que puede cargar un artefacto. La página en sí se prueba
en un navegador con pantalla/prueba_visor.js."""
import json, os, re, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from pantalla.visor import empaquetar, RAIZ, AQUI


def _m(pieza, var, val, fuente, metodo): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo)


def _proyecto(carpeta, nombre="Edificio de prueba"):
    """Una nave medida con dos fuentes (sale en 3D) y una torre de la que solo se sabe dónde empieza y su ancho (no sale)."""
    carpeta.mkdir()
    bien = [m for var, val in dict(x=0, W=10, y=0, D=5, z=0, zt=3).items() for m in (_m("nave", var, val, "plano", "cota"), _m("nave", var, val, "satelite", "teselas"))]
    T = dict(formato=1, piezas=[dict(id="nave", nombre="Nave", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")],
             medidas=bien + [_m("torre", "x", 2, "F1", "lectura"), _m("torre", "W", 3, "F1", "lectura")], reglas=[])
    paso = dict(id="torre.D", pieza="torre", variable="D", factor=1.0, pide="el fondo de Torre", como="desde arriba, con la regla: de su fachada a la de atrás")
    json.dump(T, open(carpeta / "tablero.json", "w")); json.dump(dict(nombre=nombre), open(carpeta / "edificio.json", "w"))
    json.dump(dict(imagenes=[]), open(carpeta / "fuentes.json", "w"))
    json.dump(dict(formato=1, encargos=[dict(id="medir_en_google_earth:torre", herramienta="medir_en_google_earth", pieza="torre", pasos=[paso])]),
              open(carpeta / "encargos.json", "w"))
    return str(carpeta)


def test_datos_del_visor_juntan_el_3d_con_lo_que_le_queda(tmp_path):
    a, b = _proyecto(tmp_path / "bloques"), _proyecto(tmp_path / "otro", "Otro edificio")
    salida = tmp_path / "salida"
    D = empaquetar(str(salida), [a, b])
    assert D == json.load(open(salida / "datos.json", encoding="utf-8"))
    assert D["formato"] == 1 and D["generado"] and [e["id"] for e in D["edificios"]] == ["bloques", "otro"]      # en el orden dado
    e = D["edificios"][0]
    assert e["nombre"] == "Edificio de prueba" and "de" in e["frase"] and e["resumen"]["en_3d"] == 1 and set(e) >= {"ultima_vuelta", "yo", "bloqueos"}
    nave = e["piezas"][0]
    assert nave["id"] == "nave" and nave["estado"] == "cerrada" and nave["malla"]["v"] and nave["medidas"]
    assert {"siguiente", "quien", "quien_dicho"} <= set(nave) and nave["quien_dicho"]                       # lo que le queda, en cada pieza
    torre = e["fuera"][0]
    assert torre["id"] == "torre" and torre["falta"] and torre["quien"] != "nada" and torre["quien_dicho"] and "malla" not in torre
    assert e["para_ti"][0]["id"] == "torre.D" and e["para_ti"][0]["sirve_para"] == ["Torre"] and e["para_ti"][0]["factor"] == 1.0
    import trimesh
    assert len(trimesh.load(str(salida / "bloques.stl")).faces) == len(nave["malla"]["f"]) // 3 == 12
    assert (salida / "visor.html").read_bytes() == open(os.path.join(AQUI, "visor.html"), "rb").read()


def test_no_escribe_dentro_del_repositorio(tmp_path):
    dentro = os.path.join(RAIZ, "producto", "visor_tmp_prueba")
    with pytest.raises(SystemExit):
        empaquetar(dentro, [_proyecto(tmp_path / "bloques")])
    assert not os.path.exists(dentro)
    with pytest.raises(SystemExit):                       # dos carpetas con el mismo nombre se pisarían en datos.json y en el STL
        empaquetar(str(tmp_path / "salida"), [_proyecto(tmp_path / "bloques2"), str(tmp_path / "bloques2")])


def test_la_pagina_solo_carga_lo_que_puede_cargar_un_artefacto():
    """Contenido sin esqueleto, scripts solo de jsdelivr y fijados como en la pantalla anterior, letras solo de Google Fonts, los datos
    con fetch y nunca como HTML, y nada que el entorno ignora (alert, confirm, prompt, <a download>)."""
    H = open(os.path.join(AQUI, "visor.html"), encoding="utf-8").read()
    assert "<title>Visor de edificios</title>" in H and 'name="claude:viewport-fit-sides" content="cover"' in H
    assert not re.search(r"<(!doctype|html|head|body)\b", H, re.I)
    assert re.findall(r'<script src="([^"]+)"', H) == ["https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js",
                                                        "https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"]
    assert all(u.startswith("https://fonts.googleapis.com/") for u in re.findall(r'<link[^>]+href="([^"]+)"', H))
    assert not re.search(r"https?://(?!cdn\.jsdelivr\.net/npm/three@0\.128\.0/|fonts\.googleapis\.com/|www\.w3\.org/2000/svg\")", H)   # el espacio de nombres SVG no se descarga
    assert 'fetch("datos.json")' in H and not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", H)
    assert not re.search(r"\b(alert|confirm|prompt)\(|<a [^>]*download", H)
    assert re.search(r"@media \(prefers-color-scheme: dark\)\{:root:not\(\[data-theme=\"light\"\]\)", H) and ':root[data-theme="dark"]' in H
