"""Edificios inventados, con su verdad exacta, para las pruebas de los specs (producto/specs/).

Regla: todo lo que aquí se dibuja sale de una cámara de agujero escrita en este archivo, sin usar ninguna función del método
(proceso/). Si una prueba fabricara sus marcas con las mismas funciones con las que el método ajusta, un fallo de esas funciones se
taparía a sí mismo: es lo que pasó con el punto «cerca» de los anillos (specs/E2).

Ejes del lugar: X al este, Y al norte, Z hacia arriba, en metros."""
import json, math, os
import numpy as np


# ---------------------------------------------------------------------------------------------------------------------------------
# La cámara
# ---------------------------------------------------------------------------------------------------------------------------------
class Camara:
    """Cámara de agujero.
    C: dónde está (m). mira_a: el punto al que apunta el centro de la imagen. f: focal en píxeles. tam: (ancho, alto) de la imagen.
    alabeo: giro alrededor de la dirección en la que mira (grados). centro: cuánto está corrido el centro óptico respecto del centro
    de la imagen, en píxeles (una foto recortada). aspecto: cuánto está estirada la imagen en vertical (1,05 = un 5 % más alta)."""

    def __init__(self, C, mira_a, f, tam, alabeo=0.0, centro=(0.0, 0.0), aspecto=1.0):
        self.C = np.asarray(C, float); self.f = float(f); self.tam = (int(tam[0]), int(tam[1])); self.aspecto = float(aspecto)
        self.centro = np.array([self.tam[0] / 2.0 + centro[0], self.tam[1] / 2.0 + centro[1]])
        z = np.asarray(mira_a, float) - self.C; z /= np.linalg.norm(z)
        x = np.cross(z, [0.0, 0.0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x)          # x a la derecha, y hacia abajo
        a = math.radians(alabeo); x, y = math.cos(a) * x + math.sin(a) * y, -math.sin(a) * x + math.cos(a) * y
        self.R = np.vstack([x, y, z])

    def en_camara(self, X):
        return (np.atleast_2d(np.asarray(X, float)) - self.C) @ self.R.T

    def proyecta(self, X):
        p = self.en_camara(X)
        if np.any(p[:, 2] <= 0): raise ValueError("un punto queda detrás de la cámara")
        return np.c_[self.centro[0] + self.f * p[:, 0] / p[:, 2], self.centro[1] + self.aspecto * self.f * p[:, 1] / p[:, 2]]

    def dentro(self, uv, margen=0.0):
        uv = np.atleast_2d(uv)
        return (uv[:, 0] >= margen) & (uv[:, 0] < self.tam[0] - margen) & (uv[:, 1] >= margen) & (uv[:, 1] < self.tam[1] - margen)


def camara_hacia(rumbo, distancia, altura, mira_a, f, tam, **k):
    """Una cámara a `distancia` m del origen en planta, en la dirección `rumbo` (grados desde +X hacia +Y: 270 = al sur), a `altura`
    m, mirando a `mira_a`."""
    a = math.radians(rumbo)
    return Camara((distancia * math.cos(a), distancia * math.sin(a), altura), mira_a, f, tam, **k)


def girar_mirada(cam, grados):
    """La misma cámara mirando `grados` más a la derecha (el edificio queda corrido hacia la izquierda de la foto)."""
    z = cam.R[2]; a = math.radians(-grados); c, s = math.cos(a), math.sin(a)
    z2 = np.array([c * z[0] - s * z[1], s * z[0] + c * z[1], z[2]])
    return Camara(cam.C, cam.C + 100.0 * z2, cam.f, cam.tam, centro=tuple(cam.centro - np.array(cam.tam) / 2.0), aspecto=cam.aspecto)


# ---------------------------------------------------------------------------------------------------------------------------------
# Lo que marcaría un buen lector
# ---------------------------------------------------------------------------------------------------------------------------------
def arco_visible(cam, centro, r, z, n=241):
    """Los puntos de un anillo (centro en planta, radio, cota) que la cámara ve como borde de un cuerpo redondo: el arco del lado de
    la cámara, entre los dos puntos donde ese borde toca la silueta (las tangentes desde la cámara, en planta)."""
    c = np.asarray(centro, float); d = cam.C[:2] - c; D = float(np.linalg.norm(d)); fi = math.atan2(d[1], d[0])
    al = math.acos(min(1.0, r / D)); a = np.linspace(fi - al, fi + al, n)
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, float(z))]


def marcas_de_anillo(cam, centro, r, z, n_puntos=0):
    """Lo que marca un buen lector en el borde de un cuerpo redondo:
    izq y der: donde el borde toca la silueta, a la izquierda y a la derecha EN LA IMAGEN;
    cerca: el punto del arco que más se separa de la recta izq–der (en la foto, el más alto o el más bajo del arco);
    puntos: si se piden, n_puntos repartidos por el arco."""
    uv = cam.proyecta(arco_visible(cam, centro, r, z))
    i, j = (0, len(uv) - 1) if uv[0, 0] < uv[-1, 0] else (len(uv) - 1, 0)
    t = uv[j] - uv[i]; nrm = np.array([-t[1], t[0]]) / np.linalg.norm(t); k = int(np.argmax(np.abs((uv - uv[i]) @ nrm)))
    out = dict(izq=uv[i].tolist(), der=uv[j].tolist(), cerca=uv[k].tolist())
    if n_puntos:
        out["puntos"] = uv[np.linspace(0, len(uv) - 1, n_puntos).round().astype(int)].tolist()
    return out


def con_ruido(marcas, sigma, rng):
    """Las mismas marcas movidas al azar (sigma en píxeles, en cada coordenada)."""
    out = {}
    for k, v in marcas.items():
        a = np.asarray(v, float); out[k] = (a + rng.normal(0.0, sigma, a.shape)).tolist()
    return out


def borde_recto(cam, A, B, n=12):
    """n puntos de la arista recta A–B (en metros, en el lugar) vista desde la cámara."""
    t = np.linspace(0.0, 1.0, n)[:, None]; return cam.proyecta(np.asarray(A, float) * (1 - t) + np.asarray(B, float) * t)


def circulo_vertical(cam, centro, r, normal, n=24):
    """Un círculo de radio r en un plano vertical (normal horizontal, en planta), visto desde la cámara: n puntos de su borde."""
    nx, ny = np.asarray(normal, float) / np.linalg.norm(normal); u = np.array([-ny, nx, 0.0]); w = np.array([0.0, 0.0, 1.0])
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return cam.proyecta(np.asarray(centro, float) + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))


# ---------------------------------------------------------------------------------------------------------------------------------
# Una torre redonda (la clase del Salut): piezas, la vista «foto» para el método y el documento
# ---------------------------------------------------------------------------------------------------------------------------------
# id: (centro en planta, radio, cota de abajo, cota de arriba)
TORRE = {
    "fuste": ((0.0, 0.0), 4.0, 0.0, 11.0),
    "barril": ((0.0, 0.0), 15.0, 11.0, 29.0),
    "tambor": ((0.0, 0.0), 13.0, 29.0, 32.0),
    "visera": ((0.0, 0.0), 12.0, 32.0, 34.0),
    "remate": ((0.0, 0.0), 5.0, 34.0, 41.0),
}
VUELOS = ("barril", "visera")                       # piezas que vuelan sobre lo de debajo (declarado, como en el edificio real)
ANILLOS_VISIBLES = [("fuste", "abajo"), ("barril", "abajo"), ("barril", "arriba"), ("tambor", "arriba"), ("visera", "arriba"), ("remate", "arriba")]


def torre(corrimiento_visera=(0.0, 0.0), escala_alturas=1.0):
    """La torre, con la visera corrida si se pide y, si se pide, todas sus alturas multiplicadas por `escala_alturas`."""
    T = {}
    for k, (c, r, z0, z1) in TORRE.items():
        c = tuple(np.add(c, corrimiento_visera)) if k == "visera" else c
        T[k] = (c, r, z0 * escala_alturas, z1 * escala_alturas)
    return T


def cota_de(T, pieza, borde):
    c, r, z0, z1 = T[pieza]; return z1 if borde == "arriba" else z0


def anillos_para_el_metodo(cam, T, formato="izq_der_cerca", ruido=0.0, semilla=0, cero=("fuste", "abajo"), escala=("visera", "arriba"),
                           cota_del_cero=None, cuales=None):
    """Los anillos de una vista «foto», como los escribiría un lector: la visera con su radio conocido (la escala, de Google Earth) y un
    borde con su cota conocida (el cero); de los demás, nada. formato: "izq_der_cerca" o "puntos" (nueve puntos por anillo)."""
    rng = np.random.default_rng(semilla); out = []
    for pieza, borde in (cuales or ANILLOS_VISIBLES):
        c, r, z0, z1 = T[pieza]; z = z1 if borde == "arriba" else z0
        m = marcas_de_anillo(cam, c, r, z, n_puntos=9 if formato == "puntos" else 0)
        m = {"puntos": m["puntos"]} if formato == "puntos" else {k: m[k] for k in ("izq", "der", "cerca")}
        if ruido: m = con_ruido(m, ruido, rng)
        a = dict(pieza=pieza, borde=borde, radio=r if (pieza, borde) == escala else None,
                 cota=(z if cota_del_cero is None else cota_del_cero) if (pieza, borde) == cero else None, marcas=m)
        if any(abs(x) > 1e-9 for x in c): a["centro"] = list(map(float, c))
        out.append(a)
    return out


def vista_foto(cam, anillos, rumbo=270.0, **camara):
    """Una vista «foto» del método, situada por anillos."""
    c = dict(anillos=anillos, eje=[0.0, 0.0], z0=0.0, escala_de="google:visera", error_px=1.0)
    if rumbo is not None: c["rumbo"] = rumbo
    c.update(camara)
    return dict(tipo="foto", fuente="F1 (foto inventada)", archivo="F1.jpg", tamano=list(cam.tam), camara=c)


def circulo(cx, cy, r, n=96):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); return np.c_[cx + r * np.cos(a), cy + r * np.sin(a)].round(4).tolist()


def rect(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def doc_de_torre(T, vistas_extra=None, trazos_extra=None, nombre="torre inventada"):
    """El documento de tres vistas de la torre T, con cada pieza hecha con un círculo en planta y un rectángulo en el alzado
    (vistas en metros, «de una medida»): sirve de volumen con el que comparar lo que miden las fotos."""
    M = lambda tipo: dict(tipo=tipo, en_metros=True, fuente="medidas de la prueba")
    vistas = {"planta": M("planta"), "frontal": M("frontal"), **(vistas_extra or {})}
    trazos, piezas = {}, []
    for k, (c, r, z0, z1) in T.items():
        trazos[k + "_p"] = dict(vista="planta", puntos=circulo(c[0], c[1], r))
        trazos[k + "_f"] = dict(vista="frontal", puntos=rect(c[0] - r, z0, c[0] + r, z1))
        p = dict(id=k, parte=k, modo="interseccion", recortes=[k + "_p", k + "_f"])
        if k in VUELOS: p["vuelo"] = True
        piezas.append(p)
    trazos.update(trazos_extra or {})
    return dict(nombre=nombre, vistas=vistas, trazos=trazos, piezas=piezas)


# ---------------------------------------------------------------------------------------------------------------------------------
# Cajas vistas de frente desde cerca (vista frontal con «distancia» y «ojo»)
# ---------------------------------------------------------------------------------------------------------------------------------
def frontal_con_camara(D=60.0, ojo=(0.0, 1.6), f=1500.0, tam=(1400, 1000), fuente="F1 (foto inventada)"):
    """Una foto hecha de frente desde D metros del plano Y = 0, con el centro de la imagen en el punto `ojo` (X, Z) de ese plano.
    Devuelve (la vista para el método, la cámara de la prueba)."""
    cam = Camara((ojo[0], -D, ojo[1]), (ojo[0], 0.0, ojo[1]), f, tam)
    s = D / f                                                                                # metros por píxel en el plano Y = 0
    v = dict(tipo="frontal", fuente=fuente, archivo="F1.jpg", tamano=list(tam), distancia=D, ojo=list(ojo),
             escala=dict(de=[tam[0] / 2.0, tam[1] / 2.0], a=[tam[0] / 2.0 + 100.0, tam[1] / 2.0], metros=100.0 * s, viene_de="google:ancho",
                         mecanismo="google_earth"),
             ancla=dict(punto=[tam[0] / 2.0, tam[1] / 2.0], vale=list(ojo)))
    return v, cam


def caja(x0, y0, z0, x1, y1, z1):
    return dict(x=(x0, x1), y=(y0, y1), z=(z0, z1))


def doc_de_cajas(cajas, cam, vista):
    """Cada caja: un rectángulo en planta (en metros) y su cara de delante (Y = y0) trazada en la foto, en píxeles."""
    vistas = {"planta": dict(tipo="planta", en_metros=True, fuente="google:planta"), "frontal": vista}; trazos = {}; piezas = []
    for k, b in cajas.items():
        (x0, x1), (y0, y1), (z0, z1) = b["x"], b["y"], b["z"]
        trazos[k + "_p"] = dict(vista="planta", puntos=rect(x0, y0, x1, y1))
        esquinas = cam.proyecta([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]])
        trazos[k + "_f"] = dict(vista="frontal", puntos=esquinas.round(2).tolist(), pieza=k)
        piezas.append(dict(id=k, parte=k, modo="interseccion", recortes=[k + "_p", k + "_f"]))
    return dict(nombre="cajas inventadas", vistas=vistas, trazos=trazos, piezas=piezas)


# ---------------------------------------------------------------------------------------------------------------------------------
# Volúmenes de verdad y casos en una carpeta temporal
# ---------------------------------------------------------------------------------------------------------------------------------
def solido_de_torre(T, segmentos=128):
    import manifold3d as m3
    partes = [m3.Manifold.cylinder(z1 - z0, r, r, segmentos).translate([c[0], c[1], z0]) for c, r, z0, z1 in T.values()]
    return m3.Manifold.batch_boolean(partes, m3.OpType.Add)


def solape(A, B):
    """Volumen común entre volumen total de los dos (1 = iguales)."""
    import manifold3d as m3
    i = m3.Manifold.batch_boolean([A, B], m3.OpType.Intersect).volume(); u = A.volume() + B.volume() - i
    return i / u if u > 0 else 1.0


def caso_temporal(carpeta, doc, **archivos):
    """Escribe un caso en `carpeta`: tres_vistas.json y los demás archivos que se pasen ({"google_earth": {...}} → google_earth.json)."""
    os.makedirs(carpeta, exist_ok=True)
    json.dump(doc, open(os.path.join(carpeta, "tres_vistas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for nombre, contenido in archivos.items():
        json.dump(contenido, open(os.path.join(carpeta, nombre + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return str(carpeta)


def hallazgos(R, comprobacion=None, gravedad=None, contiene=()):
    """Los hallazgos de unas comprobaciones que cumplen lo pedido."""
    H = R["hallazgos"] if isinstance(R, dict) else R
    return [h for h in H if (comprobacion is None or h.get("comprobacion") == comprobacion) and (gravedad is None or h.get("gravedad") == gravedad)
            and all(c.lower() in str(h.get("que", "")).lower() for c in contiene)]
