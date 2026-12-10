"""Evaluación ÚNICA del curador: cruza las fotos seleccionadas con las etiquetas a ojo (evaluacion/lab.json) y cuenta
propias / ajenas / sin etiquetar. Las etiquetas se hicieron con el buscador antiguo; su id era md5(url_imagen)[:16],
así que se cruzan por URL sin necesitar los catálogos.
Uso (desde producto/):  python3 -m curador.evaluar SALIDA_DEL_CURADOR [edificio]"""
import sys, os, json, hashlib, collections

LAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evaluacion", "lab.json")


def id_de(url):
    return hashlib.md5(url.encode()).hexdigest()[:16]


def evalua(salida, edificio=None):
    lab = json.load(open(LAB)); est = json.load(open(os.path.join(salida, "estado.json")))
    cands = est["candidates"]; etiq = lab.get(edificio, {}) if edificio else {}
    sel = [c for c in cands if c.get("selected")]
    cuenta = collections.Counter()
    for c in sel:
        v = etiq.get(id_de(c["image_url"]))
        cuenta["propia" if v == 1 else "ajena" if v == 0 else "sin_etiqueta"] += 1
    tot = len(sel); etiquetadas = cuenta["propia"] + cuenta["ajena"]
    print(f"seleccionadas {tot}: propias {cuenta['propia']}, ajenas {cuenta['ajena']}, sin etiqueta {cuenta['sin_etiqueta']}")
    if etiquetadas: print(f"  de las etiquetadas, ajenas {cuenta['ajena']}/{etiquetadas} ({100 * cuenta['ajena'] / etiquetadas:.0f} %)")
    tipos = collections.Counter(c.get("media_type") for c in sel)
    print("  tipos:", dict(tipos))
    return cuenta


if __name__ == "__main__":
    evalua(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
