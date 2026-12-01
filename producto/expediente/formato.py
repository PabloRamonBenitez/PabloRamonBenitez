"""Carga y validación del expediente (versión 1 del formato, ver FORMATO.md)."""
import json, os
from dataclasses import dataclass, field

FORMATO = 1
ARCHIVOS = ("edificio", "evidencias", "cotas", "lecturas", "ordenes")
TIPOS_EVIDENCIA = {"foto", "satelite", "mapa", "plano", "maqueta", "usuario"}
UNIDADES = {"m", "n", "cociente"}


@dataclass
class Expediente:
    carpeta: str
    edificio: dict = field(default_factory=dict)
    evidencias: list = field(default_factory=list)
    cotas: list = field(default_factory=list)
    lecturas: list = field(default_factory=list)
    ordenes: list = field(default_factory=list)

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
        setattr(ex, nombre, d if nombre == "edificio" else d.get(nombre, []))
    return ex


def guardar(ex, carpeta=None):
    carpeta = carpeta or ex.carpeta; os.makedirs(carpeta, exist_ok=True)
    for nombre in ARCHIVOS:
        v = getattr(ex, nombre)
        if nombre == "edificio":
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
        evs = l.get("evidencias") or []
        if not evs: err.append(f"lectura {l.get('id')!r}: sin evidencias")
        for e in evs:
            if e not in ids_ev: err.append(f"lectura {l.get('id')!r}: evidencia {e!r} no existe")
    return err
