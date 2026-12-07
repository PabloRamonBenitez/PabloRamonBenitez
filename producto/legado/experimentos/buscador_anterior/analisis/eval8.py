import sys, json, numpy as np, torch
sys.path.insert(0, "/home/user/PabloRamonBenitez/producto/experimentos/triaje"); import triaje as T
lab = json.load(open("lab.json")); M = T._modelo()
CIUDAD = ["a wide panoramic view over a city skyline with many buildings, seen from a high rooftop or window",
          "a view of a city from above, with dozens of buildings and no single main building", "a cloudy sky over a distant city"]
EDIF = ["a photo of one building, the building fills most of the picture", "an aerial photo of a single building and its surroundings",
        "a close-up of a building facade", "an old black and white photo of a building"]
with torch.no_grad():
    t = T._vec(M["m"].get_text_features(**M["p"](text=CIUDAD + EDIF, return_tensors="pt", padding=True))); t = (t / t.norm(dim=-1, keepdim=True)).numpy()
for k in lab:
    E = np.load(f"{k}.npy"); ids = json.load(open(f"{k}_ids.json")); ix = {i: n for n, i in enumerate(ids)}
    cat = {x["id"]: x for x in json.load(open(f"/tmp/buscador/ciegas/{k}/catalogo.json"))}
    s = 100 * E @ t.T; p = np.exp(s - s.max(1, keepdims=True)); p /= p.sum(1, keepdims=True); pc = p[:, :len(CIUDAD)].sum(1)
    pos = [ix[i] for i, v in lab[k].items() if v == 1]; neg = [ix[i] for i, v in lab[k].items() if v == 0]
    print(f"== {k}: P(panorámica) >0,5 → propias {np.mean(pc[pos] > .5):.0%} ({[cat[ids[i]]['tipo_info'] for i in pos if pc[i] > .5]}), ajenas {np.mean(pc[neg] > .5):.0%}")
import pickle
R = pickle.load(open("res.pkl", "rb"))
def auc(p, n): return np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n])
def top3(D, A):
    S = D @ D[A].T
    for n, a in enumerate(A): S[a, n] = -1
    return np.sort(S, 1)[:, ::-1][:, :3].mean(1)
print("--- anclas sin panorámicas")
for k, r in R.items():
    E = np.load(f"{k}.npy"); D = np.load(f"{k}_dino.npy"); ids = json.load(open(f"{k}_ids.json")); ix = {i: n for n, i in enumerate(ids)}
    s = 100 * E @ t.T; p = np.exp(s - s.max(1, keepdims=True)); p /= p.sum(1, keepdims=True); pc = p[:, :len(CIUDAD)].sum(1)
    pos = [ix[i] for i, v in lab[k].items() if v == 1]; neg = [ix[i] for i, v in lab[k].items() if v == 0]
    for nombre, A in (("sin panorámicas", [a for a in r["anc"] if pc[a] <= .5]),):
        sc = top3(D, A)
        for q in (10, 20, 30):
         u = np.percentile(sc[A], q)
         print(f"  q{q} {k:9} {nombre:16} ({len(A)}): AUC {auc(sc[pos], sc[neg]):.2f}; con umbral p10: propias {np.mean(sc[pos] >= u):.0%}, ajenas {np.mean(sc[neg] >= u):.0%}")
