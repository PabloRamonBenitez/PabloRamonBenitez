"""De lo que falta en el tablero a una petición concreta, con un edificio inventado: bloque conocido, torre de la que no se sabe casi nada."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from legado.proceso_antiguo.tablero import resolver
from legado.proceso_antiguo.jugadas import peticiones, caras_listas


def _m(pieza, var, val, fuente, metodo): return dict(id=f"{pieza}.{var}.{fuente}", pieza=pieza, variable=var, valor=val, margen=0.03, fuente=fuente, metodo=metodo)


def _tablero():
    M = []
    for var, val in dict(x=0, W=60, y=0, D=14, z=0, zt=8).items(): M += [_m("bloque", var, val, "plano", "cota_escrita"), _m("bloque", var, val, "satelite", "escala_de_teselas")]
    return dict(formato=1, piezas=[dict(id="bloque", nombre="Bloque", forma="prisma"), dict(id="torre", nombre="Torre", forma="prisma")], medidas=M, reglas=[])


def _im(i, vista, partes, es="si"): return dict(id=i, vista=vista, partes=partes, es_el_edificio=es)


def _pet(T, F, **k):
    return peticiones(T, resolver(T).informe(), F, **k)


def test_sin_fuentes_pide_al_buscador_con_lado_altura_y_palabras():
    P = _pet(_tablero(), None, nombres=["Edificio inventado"])
    y = next(p for p in P if p["pieza"] == "torre" and p["eje"] == "Y"); z = next(p for p in P if p["pieza"] == "torre" and p["eje"] == "Z")
    assert y["tipo"] == "buscar" and y["para_el_buscador"]["altura_de_camara"] == "top_down" and y["para_el_buscador"]["lado"] == "de costado"
    assert any("Edificio inventado" in q and "aerial" in q for q in y["para_el_buscador"]["consultas"])
    assert z["para_el_buscador"]["altura_de_camara"] == "street" and "Torre" in z["texto"] and not any(c in z["texto"] for c in "_{}[]")


def test_si_ya_hay_una_imagen_que_sirve_la_jugada_es_leerla_y_dice_como():
    F = dict(imagenes=[_im("f1", "suelo", ["torre", "bloque"]), _im("f2", "cenital", ["torre"]), _im("f3", "suelo", ["torre"], es="no"), _im("f4", "interior", ["torre"])])
    P = _pet(_tablero(), F)
    y = next(p for p in P if p["pieza"] == "torre" and p["eje"] == "Y"); assert y["tipo"] == "leer" and y["fuente"] == "f2" and "escala" in y["como"]     # para la planta, antes lo de arriba
    z = next(p for p in P if p["pieza"] == "torre" and p["eje"] == "Z"); assert z["tipo"] == "leer" and z["fuente"] == "f1" and "de Bloque" in z["como"] and "abatiendo" in z["como"]
    assert not any(p.get("fuente") in ("f3", "f4") for p in P)                                         # ni lo que no es el edificio ni un interior


def test_una_fuente_ya_leida_no_se_vuelve_a_ofrecer_y_el_hueco_cambia():
    T = _tablero(); F = dict(imagenes=[_im("f2", "cenital", ["torre"])])
    T["medidas"] += [_m("torre", "y", 2.0, "f2", "escala_de_teselas"), _m("torre", "D", 10.0, "f2", "escala_de_teselas")]
    P = _pet(T, F); y = [p for p in P if p["pieza"] == "torre" and p["eje"] == "Y"]
    assert len(y) == 1 and y[0]["estado"] == "acotada" and y[0]["tipo"] == "buscar"                    # ya no es niebla: falta una segunda fuente


def test_caras_que_sirven_de_referencia_y_minas():
    T = _tablero(); E = resolver(T).informe(); C = caras_listas(E, T["piezas"])
    assert {(c["pieza"], c["cara"]) for c in C} == {("bloque", "frente"), ("bloque", "lado"), ("bloque", "cubierta")} and all(c["firme"] for c in C)
    T["medidas"].append(_m("bloque", "W", 75.0, "foto", "objeto_de_escala")); T["medidas"] = [m for m in T["medidas"] if not (m["variable"] == "W" and m["fuente"] == "satelite")]
    assert _pet(T, None)[0]["tipo"] == "resolver"


def test_solo_propone_abatir_si_la_pieza_esta_en_el_plano_de_la_cara():
    F = dict(imagenes=[_im("f1", "suelo", ["torre", "bloque"])])
    z = lambda T: next(p for p in _pet(T, F) if p["pieza"] == "torre" and p["eje"] == "Z")
    T = _tablero(); assert "si Torre está en su mismo plano (no se sabe)" in z(T)["como"]                # no se sabe a qué fondo está la torre
    T["medidas"] += [_m("torre", "y", 0.0, "planta", "cota_escrita")]; assert z(T)["como"].startswith("abatiendo la fachada de frente de Bloque, que ya se conoce")
    T = _tablero(); T["medidas"] += [_m("torre", "y", 6.0, "planta", "cota_escrita")]; assert "el costado de Bloque, si Torre" in z(T)["como"]   # de frente no; de costado, no se sabe
    T["medidas"] += [_m("torre", "x", 10.0, "planta", "cota_escrita")]; assert "no está en el plano de ninguna" in z(T)["texto"]        # ni de frente ni de costado
    T = _tablero(); T["piezas"][1]["forma"] = "revolucion"; assert "no está en el plano de ninguna" in z(T)["texto"]                    # un cuerpo redondo no tiene cara en el plano


def test_las_peticiones_iguales_se_juntan_en_una_frase():
    from legado.proceso_antiguo.jugadas import agrupar
    T = _tablero(); T["piezas"].append(dict(id="anexo", nombre="Anexo", forma="prisma"))
    F = dict(imagenes=[_im("f2", "cenital", ["torre", "anexo"])]); P = _pet(T, F); G = agrupar(P, {p["id"]: p["nombre"] for p in T["piezas"]})
    assert len(G) < len(P)
    una = next(g for g in G if g["tipo"] == "leer" and "Torre" in g["texto"] and "Anexo" in g["texto"]); assert "escala" in una["texto"] and not any(c in una["texto"] for c in "_{}[]")


# ---------- elegir la fuente que da el dato antes y mejor ----------
def test_se_elige_primero_el_dibujo_acotado_y_solo_para_los_ejes_que_ensena():
    from legado.proceso_antiguo.tablero import resolver
    from legado.proceso_antiguo.jugadas import peticiones
    P = [dict(id="nave", nombre="Nave", forma="prisma")]
    F = dict(imagenes=[dict(id="foto_calle", es_el_edificio="si", vista="suelo", partes=["nave"], epoca="hoy"),
                       dict(id="aerea", es_el_edificio="si", vista="aerea_oblicua", partes=["nave"], epoca="1960"),
                       dict(id="alzado", es_el_edificio="si", vista="dibujo", acotado=True, ejes=["X", "Z"], partes=["nave"], epoca="1960")])
    T = dict(piezas=P, medidas=[], reglas=[], epoca="1960"); J = {p["eje"]: p for p in peticiones(T, resolver(T).informe(), F)}
    assert J["Z"]["fuente"] == "alzado" and J["X"]["fuente"] == "alzado" and "dibujo acotado" in J["Z"]["texto"]      # lo que tiene el número escrito, antes que cualquier foto
    assert J["Y"]["fuente"] == "aerea"                                                                               # un alzado no enseña el fondo: no se ofrece para eso
    # que el alzado ya haya dado el ancho no lo retira para el alto: una fuente solo está leída para lo que ya dio
    T["medidas"] = [dict(id="a", pieza="nave", variable="W", valor=30, margen=0.02, fuente="alzado", metodo="cota_escrita", mecanismo="proyecto:plano@alzado"),
                    dict(id="b", pieza="nave", variable="x", valor=0, margen=0.02, fuente="alzado", metodo="cota_escrita", mecanismo="proyecto:plano@alzado")]
    J = {p["eje"]: p for p in peticiones(T, resolver(T).informe(), F)}; assert J["Z"]["fuente"] == "alzado" and J["X"]["fuente"] != "alzado"
