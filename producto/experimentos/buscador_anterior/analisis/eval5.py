import json, pickle, numpy as np
R = pickle.load(open("res.pkl", "rb")); lab = json.load(open("lab.json"))
def auc(p, n): return np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n])
def top3(D, A, k=3):
    S = D @ D[A].T
    for n, a in enumerate(A): S[a, n] = -1
    return np.sort(S, 1)[:, ::-1][:, :k].mean(1)
for k, r in R.items():
    D = np.load(f"{k}_dino.npy"); ids = json.load(open(f"{k}_ids.json")); ix = {i: n for n, i in enumerate(ids)}
    pos = [ix[i] for i, v in lab[k].items() if v == 1 and i in ix]; neg = [ix[i] for i, v in lab[k].items() if v == 0 and i in ix]
    anc = r["anc"]; out = []
    def ev(nombre, s, A):
        t = np.percentile(s[A], 10); out.append(f"{nombre}: AUC {auc(s[pos], s[neg]):.2f} pasan propias {np.mean(s[pos] >= t):.0%} ajenas {np.mean(s[neg] >= t):.0%}")
    ev("top3", top3(D, anc), anc)
    # centralidad: parecido medio de cada ancla con TODAS las demás
    G = D[anc] @ D[anc].T; np.fill_diagonal(G, np.nan); cen = np.nanmean(G, 1)
    for q in (30, 50):
        A2 = [a for a, c in zip(anc, cen) if c >= np.percentile(cen, q)]; ev(f"top3 anclas centrales (fuera {q}%)", top3(D, A2), A2)
    c = D[anc].mean(0); c /= np.linalg.norm(c); ev("centroide", D @ c, anc)
    # iterativo: centroide → quitar 30% menos parecido → recalcular
    A3 = list(anc)
    for _ in range(3):
        c = D[A3].mean(0); c /= np.linalg.norm(c); s = D[A3] @ c; A3 = [a for a, v in zip(A3, s) if v >= np.percentile(s, 20)]
    ev("top3 anclas por centroide iterado", top3(D, A3), A3)
    print(f"== {k} ({len(pos)} propias, {len(neg)} ajenas)"); print("   " + "\n   ".join(out))
