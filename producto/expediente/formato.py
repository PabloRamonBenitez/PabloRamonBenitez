"""Carga y validación del expediente (versión 1 del formato, ver FORMATO.md)."""
import json, os
from dataclasses import dataclass, field

FORMATO = 1
ARCHIVOS = ("edificio", "evidencias", "cotas", "lecturas", "ordenes", "magnitudes", "decisiones", "camaras", "zonas", "matriz")
OPERADORES = {"==", "<=", ">=", "<", ">"}
ARCHIVOS_DICT = {"edificio", "zonas", "matriz"}      # archivos que son un objeto y no una lista
ESTADOS_CELDA = {"OK", "≈", "NO", "?", "–"}
TIPOS_EVIDENCIA = {"foto", "satelite", "mapa", "plano", "maqueta", "usuario", "documento"}
UNIDADES = {"m", "n", "cociente"}


@dataclass
class Expediente:
    carpeta: str
    edificio: dict = field(default_factory=dict)
    evidencias: list = field(default_factory=list)
    cotas: list = field(default_factory=list)
    lecturas: list = field(default_factory=list)
    ordenes: list = field(default_factory=list)
    magnitudes: list = field(default_factory=list)   # valores sacados del modelo para comprobar decisiones
    decisiones: list = field(default_factory=list)   # decisiones cerradas del usuario, con su comprobación
    camaras: list = field(default_factory=list)     # cámaras aproximadas de algunas fotos (orientativas, no verifican)
    zonas: dict = field(default_factory=dict)       # {zonas, juntas, columnas}
    matriz: dict = field(default_factory=dict)      # {fecha_base, cotas_base, celdas, conflictos}

    def lecturas_de(self, cota_id):
        return [l for l in self.lecturas if l["cota"] == cota_id]


def cargar(carpeta):
    ex = Expediente(carpeta=carpeta)
    for nombre in ARCHIVOS:
        ruta = os.path.join(carpeta, f"{nombre}.json")
        if not os.path.exists(ruta):
            continue
        d = json.load(open(ruta, encoding="utf-8"))
        if d.get("formato") != FORMATO:
            raise ValueError(f"{ruta}: formato {d.get('formato')!r}, se esperaba {FORMATO}")
        setattr(ex, nombre, {k: x for k, x in d.items() if k != "formato"} if nombre in ARCHIVOS_DICT else d.get(nombre, []))
    ruta = os.path.join(carpeta, "lecturas_proceso.json")          # lecturas que sacaba el ciclo antiguo (retirado el 06/12), marcadas origen="proceso"
    if os.path.exists(ruta): ex.lecturas = ex.lecturas + json.load(open(ruta, encoding="utf-8")).get("lecturas", [])
    return ex


def guardar(ex, carpeta=None):
    carpeta = carpeta or ex.carpeta; os.makedirs(carpeta, exist_ok=True)
    for nombre in ARCHIVOS:
        v = getattr(ex, nombre)
        if nombre == "lecturas": v = [l for l in v if l.get("origen") != "proceso"]      # las del ciclo viven en su propio archivo
        if nombre in ARCHIVOS_DICT:
            if not v: continue                                  # zonas y matriz son opcionales
            d = {"formato": FORMATO, **{k: x for k, x in v.items() if k != "formato"}}
        else:
            d = {"formato": FORMATO, nombre: v}
        with open(os.path.join(carpeta, f"{nombre}.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1); f.write("\n")


def validar(ex):
    """Devuelve la lista de errores (vacía si el expediente es coherente)."""
    err = []

    def unicos(lista, nombre):
        vistos = set()
        for x in lista:
            if "id" not in x:
                err.append(f"{nombre}: elemento sin id: {x}"); continue
            if x["id"] in vistos: err.append(f"{nombre}: id repetido {x['id']!r}")
            vistos.add(x["id"])
        return vistos

    ids_ev = unicos(ex.evidencias, "evidencias"); ids_co = unicos(ex.cotas, "cotas"); unicos(ex.lecturas, "lecturas"); unicos(ex.ordenes, "ordenes")
    for e in ex.evidencias:
        if e.get("tipo") not in TIPOS_EVIDENCIA: err.append(f"evidencia {e.get('id')!r}: tipo {e.get('tipo')!r} desconocido")
    for c in ex.cotas:
        for k in ("nombre", "valor", "unidad", "tolerancia"):
            if k not in c: err.append(f"cota {c.get('id')!r}: falta {k!r}")
        if c.get("unidad") not in UNIDADES: err.append(f"cota {c.get('id')!r}: unidad {c.get('unidad')!r} desconocida")
        if isinstance(c.get("tolerancia"), (int, float)) and c["tolerancia"] < 0: err.append(f"cota {c['id']!r}: tolerancia negativa")
    for l in ex.lecturas:
        if l.get("cota") not in ids_co: err.append(f"lectura {l.get('id')!r}: cota {l.get('cota')!r} no existe")
        if not isinstance(l.get("valor"), (int, float)): err.append(f"lectura {l.get('id')!r}: valor no numérico")
        if l.get("base", "literal") not in ("literal", "escala_modelo", "interna"): err.append(f"lectura {l.get('id')!r}: base {l.get('base')!r} desconocida")
        evs = l.get("evidencias") or []
        if not evs: err.append(f"lectura {l.get('id')!r}: sin evidencias")
        for e in evs:
            if e not in ids_ev: err.append(f"lectura {l.get('id')!r}: evidencia {e!r} no existe")
    ids_mag = unicos(ex.magnitudes, "magnitudes"); unicos(ex.decisiones, "decisiones")
    for d in ex.decisiones:
        if d.get("vigente") and (d.get("magnitud") not in ids_mag or d.get("op") not in OPERADORES):
            err.append(f"decisión {d.get('id')!r}: magnitud {d.get('magnitud')!r} u operador {d.get('op')!r} no válidos")
    unicos(ex.camaras, "camaras")
    for c in ex.camaras:
        if c.get("evidencia") not in ids_ev: err.append(f"cámara {c.get('id')!r}: evidencia {c.get('evidencia')!r} no existe")
        for k in ("az", "el", "dist", "tx", "ty", "tz", "fov", "roll", "error_px"):
            if not isinstance(c.get(k), (int, float)): err.append(f"cámara {c.get('id')!r}: {k!r} no numérico")
        if not isinstance(c.get("usable"), bool): err.append(f"cámara {c.get('id')!r}: 'usable' debe ser verdadero o falso")
    err += _validar_matriz(ex, ids_ev, ids_co)
    return err


def _validar_matriz(ex, ids_ev, ids_co):
    err = []
    if not ex.zonas and not ex.matriz: return err
    zs = ex.zonas.get("zonas", []); cols = ex.zonas.get("columnas", [])
    ids_z = {z.get("id") for z in zs}; ids_c = {c.get("id") for c in cols}
    if len(ids_z) != len(zs): err.append("zonas: ids repetidos")
    if len(ids_c) != len(cols): err.append("columnas: ids repetidos")
    for z in zs:
        for c in z.get("cotas", []):
            if c not in ids_co: err.append(f"zona {z['id']!r}: cota {c!r} no existe")
    for c in cols:
        for e in c.get("evidencias", []):
            if e not in ids_ev: err.append(f"columna {c['id']!r}: evidencia {e!r} no existe")
    for j in ex.zonas.get("juntas", []):
        for z in j.get("zonas", []):
            if z not in ids_z: err.append(f"junta {j.get('zonas')}: zona {z!r} no existe")
    vistos = set()
    for ce in ex.matriz.get("celdas", []):
        k = (ce.get("zona"), ce.get("columna"))
        if k in vistos: err.append(f"celda repetida {k}")
        vistos.add(k)
        if ce.get("zona") not in ids_z: err.append(f"celda {k}: zona no existe")
        if ce.get("columna") not in ids_c: err.append(f"celda {k}: columna no existe")
        if ce.get("estado") not in ESTADOS_CELDA: err.append(f"celda {k}: estado {ce.get('estado')!r} no válido")
        for c in (ce.get("con") or {}):
            if c not in ids_co: err.append(f"celda {k}: 'con' cita la cota {c!r}, que no existe")
    return err
