import json, pickle, numpy as np
R = pickle.load(open("res.pkl", "rb")); lab = json.load(open("lab.json"))
def auc(p, n): return np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n])
def topk(D, B, k=3, excl=None):
    S = D @ B.T
    if excl is not None:
        for n, a in enumerate(excl): S[a, n] = -1
    return np.sort(S, 1)[:, ::-1][:, :k].mean(1)
for k, r in R.items():
    D = np.load(f"{k}_dino.npy"); Sm = np.load(f"{k}_semillas.npy"); ids = json.load(open(f"{k}_ids.json")); ix = {i: n for n, i in enumerate(ids)}
    pos = [ix[i] for i, v in lab[k].items() if v == 1 and i in ix]; neg = [ix[i] for i, v in lab[k].items() if v == 0 and i in ix]
    anc = r["anc"]; out = []
    def ev(nombre, s, ref):
        t = np.percentile(ref, 10); out.append(f"{nombre:38}: AUC {auc(s[pos], s[neg]):.2f} pasan propias {np.mean(s[pos] >= t):.0%} ajenas {np.mean(s[neg] >= t):.0%}")
    s0 = topk(D, D[anc], excl=anc); ev("top3 anclas (actual)", s0, s0[anc])
    sem = (D @ Sm.T).max(1); out.append(f"{'parecido a semillas':38}: AUC {auc(sem[pos], sem[neg]):.2f}")
    for q in (30, 50):   # anclas verificadas: las que más se parecen a la semilla
        A = [a for a in anc if sem[a] >= np.percentile(sem[anc], q)]; s = topk(D, D[A], excl=A); ev(f"top3 anclas verif. semilla (fuera {q}%)", s, s[A])
    # crecimiento desde la semilla: ancla entra si su top3 con el conjunto actual >= p10 del conjunto
    A = []; B = Sm.copy()
    for _ in range(6):
        s = topk(D, B, k=min(3, len(B))); t = np.percentile(s[A], 10) if len(A) > 5 else np.percentile(s[anc], 50)
        A = [a for a in anc if s[a] >= t]; B = np.vstack([Sm, D[A]])
    s = topk(D, D[A], excl=A); ev(f"crecimiento desde semilla ({len(A)}/{len(anc)} anclas)", s, s[A])
    print(f"== {k} ({len(pos)} propias, {len(neg)} ajenas, {len(Sm)} semillas)"); print("   " + "\n   ".join(out))
