"""El edificio inventado del examen sintético (specs/E8): una torre redonda con la visera corrida, junto a un cuerpo bajo, y lo que
marcaría en sus fotos un lector que no se equivoca (con medio píxel de pulso). Todo sale de la cámara de escena.py, nunca del método.

Ejes del lugar: X al este, Y al norte, Z hacia arriba; el origen, el eje de la torre."""
import math
import numpy as np
from escena import Camara, borde_recto, camara_hacia, marcas_de_anillo

# id: (centro en planta, radio, cota de abajo, cota de arriba)
REDONDAS = {
    "fuste": ((0.0, 0.0), 4.0, 0.0, 11.0),
    "barril": ((0.0, 0.0), 15.0, 11.0, 29.0),
    "tambor": ((0.0, 0.0), 13.0, 29.0, 32.0),
    "visera": ((-2.5, -5.0), 12.0, 32.0, 34.0),
    "remate": ((0.0, 0.0), 5.0, 34.0, 41.0),
}
CUERPO_BAJO = dict(x=(-45.0, -18.0), y=(-10.0, 10.0), z=(0.0, 8.0))
VUELOS = ("barril", "visera")
GOOGLE = [dict(id="visera", pieza="visera", que="diametro", metros=24.0)]

# Satélite: visto desde la vertical, 0,2 m por píxel (el método no lo sabe: lo saca de la visera), el norte arriba
SAT_TAM, SAT_M, SAT_ORIGEN = (1000, 1000), 0.2, (600.0, 500.0)


def al_satelite(X, Y):
    return [round(SAT_ORIGEN[0] + X / SAT_M, 2), round(SAT_ORIGEN[1] - Y / SAT_M, 2)]


def camaras(aspecto_f2=1.0):
    """F1 de frente desde el sur; F2 desde el sureste, inclinada hacia arriba; F3 desde el aire, desde el suroeste."""
    F1 = camara_hacia(270.0, 150.0, 1.6, (-5.0, 0.0, 18.0), 1800.0, (1600, 1200))
    F2 = camara_hacia(315.0, 140.0, 1.6, (0.0, 0.0, 22.0), 1500.0, (1600, 1200), aspecto=aspecto_f2)
    F3 = camara_hacia(225.0, 120.0, 70.0, (-20.0, 0.0, 5.0), 1500.0, (1600, 1200))
    return dict(F1=F1, F2=F2, F3=F3)


ANILLOS = {
    "F1": [("fuste", "abajo"), ("barril", "abajo"), ("barril", "arriba"), ("tambor", "arriba"), ("visera", "arriba"), ("remate", "arriba")],
    "F2": [("fuste", "abajo"), ("barril", "abajo"), ("barril", "arriba"), ("tambor", "arriba"), ("visera", "arriba"), ("remate", "arriba")],
    "F3": [("fuste", "abajo"), ("barril", "abajo"), ("barril", "arriba"), ("visera", "arriba"), ("remate", "arriba")],
}
ARISTAS = {   # aristas de arriba del cuerpo bajo que ve cada foto: (lado, de, a)
    "F1": [("sur", (-45.0, -10.0), (-18.0, -10.0)), ("este", (-18.0, -10.0), (-18.0, 10.0))],
    "F2": [],
    "F3": [("sur", (-45.0, -10.0), (-18.0, -10.0)), ("oeste", (-45.0, -10.0), (-45.0, 10.0)), ("norte", (-45.0, 10.0), (-18.0, 10.0)),
           ("este", (-18.0, -10.0), (-18.0, 10.0))],
}


def _ruido(P, rng, sigma):
    P = np.asarray(P, float); return (P + rng.normal(0.0, sigma, P.shape)).round(2).tolist()


def marcas(estropear=None, sigma=0.5, semilla=0):
    """Lo que entrega el lector: solo píxeles, qué pieza y qué borde es cada cosa, y la medida de Google.
    estropear: None | "foto_dependiente" | "anillo_mal_nombrado" | "foto_estirada"."""
    rng = np.random.default_rng(semilla); C = camaras(aspecto_f2=1.05 if estropear == "foto_estirada" else 1.0)
    piezas = [dict(id=k, forma="redonda", **({"vuelo": True} if k in VUELOS else {})) for k in REDONDAS] + [dict(id="cuerpo_bajo", forma="prisma")]
    # el satélite: los contornos que se ven desde arriba
    a = np.linspace(0, 2 * math.pi, 120, endpoint=False); bordes_sat = []
    for k in ("barril", "visera", "remate"):
        (cx, cy), r, _, _ = REDONDAS[k]; P = np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]
        if k == "barril":                                                          # lo que la visera no tapa
            (vx, vy), vr, _, _ = REDONDAS["visera"]; P = P[np.hypot(P[:, 0] - vx, P[:, 1] - vy) > vr + 0.2]
        bordes_sat.append(dict(pieza=k, que="contorno", puntos=_ruido([al_satelite(x, y) for x, y in P], rng, sigma)))
    (x0, x1), (y0, y1) = CUERPO_BAJO["x"], CUERPO_BAJO["y"]
    bordes_sat.append(dict(pieza="cuerpo_bajo", que="contorno", puntos=_ruido([al_satelite(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], rng, sigma)))
    imagenes = [dict(id="SAT", tipo="satelite", tamano=list(SAT_TAM), norte="arriba", origen=list(SAT_ORIGEN), bordes=bordes_sat)]
    # las fotos
    usar = ("F1", "F2") if estropear == "foto_dependiente" else ("F1", "F2", "F3")
    for nombre in usar:
        cam = C[nombre]; bordes = []
        for pieza, borde in ANILLOS[nombre]:
            (cx, cy), r, z0, z1 = REDONDAS[pieza]; z = z1 if borde == "arriba" else z0
            nombre_pieza = "tambor" if (estropear == "anillo_mal_nombrado" and nombre == "F2" and (pieza, borde) == ("barril", "arriba")) else pieza
            bordes.append(dict(pieza=nombre_pieza, que="anillo_" + borde, puntos=_ruido(marcas_de_anillo(cam, (cx, cy), r, z, n_puntos=9)["puntos"], rng, sigma)))
        for lado, p, q in ARISTAS[nombre]:
            zt = CUERPO_BAJO["z"][1]
            bordes.append(dict(pieza="cuerpo_bajo", que="arista_arriba", lado=lado, puntos=_ruido(borde_recto(cam, (*p, zt), (*q, zt), n=12), rng, sigma)))
        im = dict(id=nombre, tipo="foto", tamano=list(cam.tam), bordes=bordes)
        if estropear == "foto_dependiente" and nombre == "F2": im["escala_de"] = "imagen:F1"
        imagenes.append(im)
    return dict(nombre="torre y cuerpo bajo (inventados)", google=GOOGLE, piezas=piezas, suelo=dict(pieza="fuste", borde="abajo"),
                origen=dict(imagen="SAT", punto=list(SAT_ORIGEN)), imagenes=imagenes)


def solido_de_verdad(segmentos=128):
    import manifold3d as m3
    partes = [m3.Manifold.cylinder(z1 - z0, r, r, segmentos).translate([c[0], c[1], z0]) for c, r, z0, z1 in REDONDAS.values()]
    (x0, x1), (y0, y1), (z0, z1) = CUERPO_BAJO["x"], CUERPO_BAJO["y"], CUERPO_BAJO["z"]
    partes.append(m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0]))
    return m3.Manifold.batch_boolean(partes, m3.OpType.Add)


def altura_de(pieza):
    if pieza == "cuerpo_bajo": return CUERPO_BAJO["z"][1] - CUERPO_BAJO["z"][0]
    c, r, z0, z1 = REDONDAS[pieza]; return z1 - z0
