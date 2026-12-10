"""Sonda lineal sobre CLIP (regresión logística) para el triaje, evaluada con validación cruzada deja-uno-fuera
sobre las miniaturas etiquetadas (ninguna foto se clasifica con un modelo que la haya visto). Guarda la sonda final (todas las fotos)."""
import json, os, collections, numpy as np, torch, joblib
from sklearn.linear_model import LogisticRegression
from recortar_laminas import miniaturas
import triaje as T
AQUI = os.path.dirname(os.path.abspath(__file__))
E = json.load(open(os.path.join(AQUI, "etiquetas_F01_F46.json"))); gt = {f: c for c, l in E.items() if not c.startswith("_") and c != "excluidas_ambiguas" for f in l}
mini = miniaturas(); fs = sorted(gt); M = T._modelo()


def emb(img):
    with torch.no_grad():
        f = T._vec(M["m"].get_image_features(**M["p"](images=img.convert("RGB"), return_tensors="pt")))
    return (f / f.norm(dim=-1, keepdim=True))[0].numpy()


X = np.stack([emb(mini[f]) for f in fs]); y = np.array([gt[f] for f in fs]); pred = []
for i in range(len(fs)):
    m = np.arange(len(fs)) != i
    clf = LogisticRegression(C=10, max_iter=2000).fit(X[m], y[m]); pred.append(clf.predict(X[i:i + 1])[0])
pred = np.array(pred); cm = collections.Counter(zip(y, pred))
res = dict(n=len(fs), acierto_deja_uno_fuera=round(float((pred == y).mean()), 3),
           por_clase={c: f"{cm[(c, c)]}/{int((y == c).sum())}" for c in sorted(set(y))},
           errores=[dict(foto=f, verdad=a, sonda=b) for f, a, b in zip(fs, y, pred) if a != b])
print(json.dumps(res, ensure_ascii=False, indent=1))
joblib.dump(LogisticRegression(C=10, max_iter=2000).fit(X, y), os.path.join(AQUI, "sonda_triaje.joblib"))
json.dump(res, open(os.path.join(AQUI, "resultado_sonda.json"), "w"), ensure_ascii=False, indent=1)
