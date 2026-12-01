import json, pickle
R = pickle.load(open("res.pkl", "rb")); lab = {}
NUEVO = {"torres": ([9,12,17,24,26,30], [22,34]), "copan": ([2,6,7,8,10,11,12,13,18,25,28,29,34,35,36,37,40], [3,15,20,24,31])}
for k, r in R.items():
    ids = json.load(open(f"{k}_ids.json")); cat = {x["id"]: x for x in json.load(open(f"/tmp/buscador/ciegas/{k}/catalogo.json"))}
    L = {ids[i]: 1 for i in r["pos"]}; L.update({ids[i]: 0 for i in r["neg"]})
    t = lambda i: cat[i].get("titulo") or ""
    for i in list(L):
        if k == "copan" and "Consolação (2804028995)" in t(i): L[i] = 1
        if k == "copan" and "COPAN 3" in t(i): del L[i]
        if k == "panorama" and any(w in t(i) for w in ("Oberhof", "Teplice", "liečebný")): L[i] = 0
        if k == "panorama" and "Sb61" in t(i): del L[i]
    if k in NUEVO:
        top = sorted([x for x in cat.values() if x.get("puntos") is not None], key=lambda x: -x["puntos"])[:40]
        aj, du = NUEVO[k]
        for n, x in enumerate(top):
            if n + 1 in du: L.pop(x["id"], None)
            else: L[x["id"]] = 0 if n + 1 in aj else 1
    lab[k] = L; print(k, "propias", sum(L.values()), "ajenas", len(L) - sum(L.values()))
json.dump(lab, open("lab.json", "w"))
