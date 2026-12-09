"""Triaje combinado: 0,5·CLIP sin entrenar (sin la clase 'irrelevante') + 0,5·sonda lineal. Evaluado deja-uno-fuera.
Variante elegida DESPUÉS de ver que cada método fallaba en clases distintas (no es una prueba ciega)."""
import json, os, collections, numpy as np, torch
from sklearn.linear_model import LogisticRegression
from recortar_laminas import miniaturas
import triaje as T
from sonda import emb, gt, fs, X, y
CL = sorted(set(y)); mini = miniaturas()
Z = []
for f in fs:
    p = T.clasifica(mini[f])["probs"]; v = np.array([p[c] for c in CL]); Z.append(v / v.sum())
Z = np.array(Z); pred = []
for i in range(len(fs)):
    m = np.arange(len(fs)) != i; clf = LogisticRegression(C=10, max_iter=2000).fit(X[m], y[m])
    ps = clf.predict_proba(X[i:i + 1])[0]; ps = np.array([ps[list(clf.classes_).index(c)] if c in clf.classes_ else 0 for c in CL])
    pred.append(CL[int((0.5 * Z[i] + 0.5 * ps).argmax())])
pred = np.array(pred); cm = collections.Counter(zip(y, pred))
res = dict(n=len(fs), acierto_deja_uno_fuera=round(float((pred == y).mean()), 3), por_clase={c: f"{cm[(c, c)]}/{int((y == c).sum())}" for c in CL},
           errores=[dict(foto=f, verdad=a, combinado=b) for f, a, b in zip(fs, y, pred) if a != b])
print(json.dumps(res, ensure_ascii=False, indent=1)); json.dump(res, open("resultado_combinado.json", "w"), ensure_ascii=False, indent=1)
