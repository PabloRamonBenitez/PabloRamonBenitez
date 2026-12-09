import sys, json, numpy as np, torch
sys.path.insert(0, "/home/user/PabloRamonBenitez/producto/experimentos/triaje"); import triaje as T
from PIL import Image
M = T._modelo()
for k in ["torres", "narkomfin", "panorama", "copan"]:
    d = f"/tmp/buscador/ciegas/{k}"; c = [x for x in json.load(open(f"{d}/catalogo.json")) if x.get("min")]
    E = []
    for x in c:
        im = Image.open(f"{d}/{x['min']}").convert("RGB")
        with torch.no_grad(): f = T._vec(M["m"].get_image_features(**M["p"](images=im, return_tensors="pt")))
        E.append((f / f.norm(dim=-1, keepdim=True))[0].numpy())
    np.save(f"{k}.npy", np.stack(E)); json.dump([x["id"] for x in c], open(f"{k}_ids.json", "w")); print(k, len(c), flush=True)
