"""Lo escrito en la pantalla llega a los archivos del proyecto (pantalla/recoger.py): una medida de Google Earth, con su factor (de lado a
lado se mide el ancho entero y el tablero guarda la mitad); un «aquí no se puede»; cada fila una sola vez; y lo que no es una medida, no."""
import json, os
from pantalla.recoger import recoger


def test_las_medidas_de_la_pantalla_llegan_al_proyecto_una_sola_vez(tmp_path):
    os.makedirs(tmp_path / "torre")
    filas = [dict(id="a1", edificio="torre", paso="sala.semiancho", pieza="sala", variable="semiancho", factor=0.5, medido="21,2", margen_medido="0,6", tipo="medida", creada=2),
             dict(id="a2", edificio="torre", paso="podio.H", pieza="podio", variable="H", factor=1, medido=1.4, margen_medido=0.2, nota="borde del podio sobre el terreno", tipo="medida", creada=1),
             dict(id="a3", edificio="torre", pieza="podio", variable="z", tipo="no_se_puede", motivo="los árboles tapan el pie", creada=3),
             dict(id="a4", edificio="torre", pieza="podio", variable="H", medido="mucho", tipo="medida", creada=4),
             dict(id="a5", edificio="otro", pieza="x", variable="H", medido=3, tipo="medida", creada=5)]
    hechas, malas = recoger(filas, str(tmp_path))
    assert hechas == {"torre": ["a2", "a1", "a3"]} and {m[0] for m in malas} == {"a4", "a5"}
    G = json.load(open(tmp_path / "torre" / "google_earth.json"))["medidas"]
    assert [(g["pieza"], g["variable"], g["valor"], g["margen"]) for g in G] == [("podio", "H", 1.4, 0.2), ("sala", "semiancho", 10.6, 0.3)]
    N = json.load(open(tmp_path / "torre" / "no_se_puede.json"))["respuestas"]
    assert N[0]["herramienta"] == "medir_en_google_earth" and N[0]["variables"] == ["z"] and "árboles" in N[0]["motivo"]
    hechas, _ = recoger(filas, str(tmp_path)); assert hechas == {}                                   # ya estaban: no se repiten
    assert len(json.load(open(tmp_path / "torre" / "google_earth.json"))["medidas"]) == 2
