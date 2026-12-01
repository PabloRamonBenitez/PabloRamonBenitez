import sys, json, numpy as np
sys.path.insert(0, "/home/user/PabloRamonBenitez/producto/buscador"); import fuentes as F
AJ = {'torres':[7,9,10,21,24,25,28,29,31,37,39],'narkomfin':[7,8,14,20,29,40],'panorama':[6,7,9,18,21,38,39],'copan':[2,4,10,12,13,14,17,22,23,30,36,37]}
DU = {'torres':[4,5,11,19,33],'narkomfin':[15,19,24,34,36,39],'panorama':[12,13,22,35,36],'copan':[6,15,29,31,34,39,40]}
CL = {'torres':['torres blancas'],'narkomfin':['narkomfin','наркомфин','наркомфина'],'panorama':['panorama'],'copan':['copan']}
def auc(p, n):
    return np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n]) if p and n else float('nan')
res = {}
for k in AJ:
    d = f"/tmp/buscador/ciegas/{k}"; cat = {x["id"]: x for x in json.load(open(f"{d}/catalogo.json"))}
    E = np.load(f"{k}.npy"); ids = json.load(open(f"{k}_ids.json")); ix = {i: n for n, i in enumerate(ids)}
    ords = sorted([x for x in cat.values() if x.get('puntos') is not None], key=lambda x: -x['puntos'])[:40]
    lab = {x["id"]: (0 if n + 1 in AJ[k] else None if n + 1 in DU[k] else 1) for n, x in enumerate(ords)}
    anc = [ix[i] for i, x in cat.items() if i in ix and (x.get("consulta", "").startswith("categoría") or (x["fuente"] == "pastvu" and F.nombra(x.get("titulo") or "", CL[k])))]
    A = E[anc]; S = E @ A.T
    for n, a in enumerate(anc): S[a, n] = -1   # sin contarse a sí misma
    Ss = np.sort(S, 1)[:, ::-1]
    cen = A.mean(0); cen /= np.linalg.norm(cen)
    reglas = {"max": Ss[:, 0], "top3": Ss[:, :3].mean(1), "top5": Ss[:, :5].mean(1), "centroide": E @ cen}
    pos = [ix[i] for i, l in lab.items() if l == 1]; neg = [ix[i] for i, l in lab.items() if l == 0]
    print(f"== {k}: anclas {len(anc)}, top40 propias {len(pos)}, ajenas {len(neg)}")
    for r, v in reglas.items():
        print(f"  {r:9} AUC {auc(list(v[pos]), list(v[neg])):.2f}  propias p10 {np.percentile(v[pos],10):.3f} med {np.median(v[pos]):.3f} | ajenas med {np.median(v[neg]):.3f} p90 {np.percentile(v[neg],90):.3f}")
    res[k] = dict(E=E, reglas=reglas, pos=pos, neg=neg, anc=anc)
import pickle; pickle.dump({k: {kk: vv for kk, vv in v.items() if kk != "E"} for k, v in res.items()}, open("res.pkl", "wb"))
