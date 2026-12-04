import json, pickle, numpy as np
R = pickle.load(open("res.pkl", "rb"))
def top3(D, A_idx, excl=True):
    S = D @ D[A_idx].T
    if excl:
        for n, a in enumerate(A_idx): S[a, n] = -1
    return np.sort(S, 1)[:, ::-1][:, :3].mean(1)
for k, r in R.items():
    D = np.load(f"{k}_dino.npy"); anc = r["anc"]
    s = top3(D, anc); sa = s[anc]
    # limpieza de anclas: fuera las que no alcanzan el percentil 15 de las propias anclas
    print(f"== {k} anclas {len(anc)}: percentiles anclas p10 {np.percentile(sa,10):.3f} p25 {np.percentile(sa,25):.3f} p50 {np.median(sa):.3f}")
    for q in (10, 25, 40):
        for limpia in (False, True):
            A = anc
            if limpia: A = [a for a in anc if s[a] >= np.percentile(sa, 15)]
            s2 = top3(D, A); t = np.percentile(s2[A], q)
            kp = sum(s2[i] >= t for i in r["pos"]); kn = sum(s2[i] >= t for i in r["neg"])
            print(f"   umbral p{q:2} limpia={limpia!s:5} → propias {kp}/{len(r['pos'])}, ajenas {kn}/{len(r['neg'])}")
