import sys, json, pickle, numpy as np, torch, cv2
sys.path.insert(0, "/home/user/PabloRamonBenitez/producto/experimentos/triaje"); import triaje as T
from PIL import Image
from transformers import AutoModel, AutoImageProcessor
R = pickle.load(open("res.pkl", "rb"))
TXT = {'torres': "a photo of Torres Blancas, residential tower in Madrid", 'narkomfin': "a photo of the Narkomfin Building in Moscow",
       'panorama': "a photo of Hotel Panorama in Štrbské Pleso, Slovakia", 'copan': "a photo of the Edifício Copan building in São Paulo"}
M = T._modelo(); dm = AutoModel.from_pretrained("facebook/dinov2-small").eval(); dp = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
sift = cv2.SIFT_create(1000); bf = cv2.BFMatcher()
def auc(p, n): return np.mean([(a > b) + 0.5 * (a == b) for a in p for b in n])
for k, r in R.items():
    d = f"/tmp/buscador/ciegas/{k}"; ids = json.load(open(f"{k}_ids.json")); cat = {x["id"]: x for x in json.load(open(f"{d}/catalogo.json"))}
    E = np.load(f"{k}.npy"); paths = [f"{d}/{cat[i]['min']}" for i in ids]
    with torch.no_grad():
        t = T._vec(M["m"].get_text_features(**M["p"](text=[TXT[k]], return_tensors="pt"))); t = (t / t.norm())[0].numpy()
    txt = E @ t
    need = sorted(set(r["pos"] + r["neg"] + r["anc"]))
    D = {}
    for i in need:
        with torch.no_grad(): o = dm(**dp(images=Image.open(paths[i]).convert("RGB"), return_tensors="pt"))
        v = torch.cat([o.last_hidden_state[:, 0], o.last_hidden_state[:, 1:].mean(1)], 1)[0].numpy(); D[i] = v / np.linalg.norm(v)
    A = np.stack([D[a] for a in r["anc"]])
    def dino(i):
        s = A @ D[i]; s[[n for n, a in enumerate(r["anc"]) if a == i]] = -1; return np.sort(s)[::-1][:3].mean()
    kp = {}
    def feat(i):
        if i not in kp:
            g = cv2.imread(paths[i], cv2.IMREAD_GRAYSCALE); kp[i] = sift.detectAndCompute(g, None)
        return kp[i]
    def inl(i, j):
        k1, d1 = feat(i); k2, d2 = feat(j)
        if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8: return 0
        m = [a for a, b in (x for x in bf.knnMatch(d1, d2, k=2) if len(x) == 2) if a.distance < 0.75 * b.distance]
        if len(m) < 8: return len(m)
        p1 = np.float32([k1[a.queryIdx].pt for a in m]); p2 = np.float32([k2[a.trainIdx].pt for a in m])
        try: F_, mask = cv2.findFundamentalMat(p1, p2, cv2.FM_RANSAC, 2.0, 0.999)
        except cv2.error: return 0
        return int(mask.sum()) if mask is not None else 0
    def sif(i):   # 2.º mejor nº de inliers contra las 15 anclas más parecidas (DINO): exige verificación con >= 2 anclas
        s = A @ D[i]; o = [r["anc"][n] for n in np.argsort(-s) if r["anc"][n] != i][:15]
        v = sorted((inl(i, j) for j in o), reverse=True); return v[1]
    out = {"clip_top3": r["reglas"]["top3"], "texto": txt}
    print(f"== {k}")
    for nombre, f in [("clip_top3", lambda i: r["reglas"]["top3"][i]), ("texto", lambda i: txt[i]), ("dino_top3", dino), ("sift_2o", sif)]:
        p = [f(i) for i in r["pos"]]; n = [f(i) for i in r["neg"]]
        print(f"  {nombre:9} AUC {auc(p, n):.2f}  propias p10 {np.percentile(p,10):.3f} med {np.median(p):.3f} | ajenas med {np.median(n):.3f} max {max(n):.3f}", flush=True)
