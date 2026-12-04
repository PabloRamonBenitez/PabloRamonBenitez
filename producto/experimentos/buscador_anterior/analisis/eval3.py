import sys, json, pickle, numpy as np, torch
from PIL import Image
from transformers import AutoModel, AutoImageProcessor
R = pickle.load(open("res.pkl", "rb"))
dm = AutoModel.from_pretrained("facebook/dinov2-small").eval(); dp = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
for k, r in R.items():
    d = f"/tmp/buscador/ciegas/{k}"; ids = json.load(open(f"{k}_ids.json")); cat = {x["id"]: x for x in json.load(open(f"{d}/catalogo.json"))}
    D = []
    for i in ids:
        with torch.no_grad(): o = dm(**dp(images=Image.open(f"{d}/{cat[i]['min']}").convert("RGB"), return_tensors="pt"))
        v = torch.cat([o.last_hidden_state[:, 0], o.last_hidden_state[:, 1:].mean(1)], 1)[0].numpy(); D.append(v / np.linalg.norm(v))
    np.save(f"{k}_dino.npy", np.stack(D)); print(k, flush=True)
