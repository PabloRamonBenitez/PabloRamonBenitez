"""Exactitud del triaje sobre las miniaturas F01–F46 etiquetadas a mano (etiquetas_F01_F46.json, fijadas antes)."""
import json, os, collections
from recortar_laminas import miniaturas
from triaje import clasifica
AQUI = os.path.dirname(os.path.abspath(__file__))
E = json.load(open(os.path.join(AQUI, "etiquetas_F01_F46.json"))); gt = {f: c for c, l in E.items() if not c.startswith("_") and c != "excluidas_ambiguas" for f in l}
mini = miniaturas(); filas = []; ok = 0; cm = collections.Counter()
for f, c in sorted(gt.items()):
    r = clasifica(mini[f]); ok += r["clase"] == c; cm[(c, r["clase"])] += 1; filas.append(dict(foto=f, verdad=c, triaje=r["clase"], prob=r["prob"]))
res = dict(n=len(gt), acierto=round(ok / len(gt), 3), por_clase={c: f"{sum(v for (a, b), v in cm.items() if a == c and b == c)}/{sum(v for (a, b), v in cm.items() if a == c)}" for c in set(gt.values())},
           errores=[x for x in filas if x["verdad"] != x["triaje"]])
json.dump(dict(resumen=res, filas=filas), open(os.path.join(AQUI, "resultado_triaje.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
