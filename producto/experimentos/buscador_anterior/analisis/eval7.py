import json, pickle, numpy as np, torch
from PIL import Image
from transformers import AutoModel, AutoImageProcessor
R = pickle.load(open("res.pkl", "rb")); lab = json.load(open("lab.json"))
dm = AutoModel.from_pretrained("facebook/dinov2-small").eval(); dp = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
def parches(p):
    with torch.no_grad(): o = dm(**dp(images=Image.open(p).convert("RGB"), return_tensors="pt"))
    x = o.last_hidden_state[0, 1:].numpy(); return x / np.linalg.norm(x, axis=1, keepdims=True)
def auc(p, n): return np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n])
for k, r in R.items():
    d = f"/tmp/buscador/ciegas/{k}"; ids = json.load(open(f"{k}_ids.json")); ix = {i: n for n, i in enumerate(ids)}
    cat = {x["id"]: x for x in json.load(open(f"{d}/catalogo.json"))}; tit = {x.get("titulo"): x for x in cat.values() if x.get("min")}
    sem = [tit[t] for t in json.load(open(f"{k}_semillas.json")) if t in tit]
    D = np.load(f"{k}_dino.npy"); anc = r["anc"]; Sm = np.load(f"{k}_semillas.npy"); ss = (D @ Sm.T).max(1)
    banco_ids = [x["id"] for x in sem] + [ids[a] for a in sorted(anc, key=lambda a: -ss[a])[:15]]
    banco = np.vstack([parches(f"{d}/{cat[i]['min']}") for i in dict.fromkeys(banco_ids)])
    pos = [i for i, v in lab[k].items() if v == 1 and i in ix and i not in banco_ids]; neg = [i for i, v in lab[k].items() if v == 0 and i in ix and i not in banco_ids]
    def f(i, tau):
        P = parches(f"{d}/{cat[i]['min']}"); m = (P @ banco.T).max(1); return {t: float((m > t).mean()) for t in tau}
    taus = (0.5, 0.6, 0.7); fp = [f(i, taus) for i in pos]; fn = [f(i, taus) for i in neg]
    print(f"== {k}: banco {len(dict.fromkeys(banco_ids))} imágenes, {len(pos)} propias, {len(neg)} ajenas")
    for t in taus: print(f"   parches > {t}: AUC {auc([x[t] for x in fp], [x[t] for x in fn]):.2f}")
