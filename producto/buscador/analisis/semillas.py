import sys, json, io, numpy as np, torch
sys.path.insert(0, "/home/user/PabloRamonBenitez/producto/buscador"); import fuentes as F
from PIL import Image
from transformers import AutoModel, AutoImageProcessor
dm = AutoModel.from_pretrained("facebook/dinov2-small").eval(); dp = AutoImageProcessor.from_pretrained("facebook/dinov2-small")
QID = {"torres": "Q3995702"}
def emb(im):
    with torch.no_grad(): o = dm(**dp(images=im.convert("RGB"), return_tensors="pt"))
    v = torch.cat([o.last_hidden_state[:, 0], o.last_hidden_state[:, 1:].mean(1)], 1)[0].numpy(); return v / np.linalg.norm(v)
for k in ["torres", "narkomfin", "panorama", "copan"]:
    r = json.load(open(f"/tmp/buscador/ciegas/{k}/resumen.json")); q = r["wikidata"]
    e = F._entidad(q); urls = set()
    for x in e.get("claims", {}).get("P18", []):
        urls.add("File:" + x["mainsnak"]["datavalue"]["value"].replace("_", " "))
    for sk, v in e.get("sitelinks", {}).items():
        if not sk.endswith("wiki") or sk == "commonswiki": continue
        lang = sk[:-4].replace("_", "-")
        try:
            j = F._get(f"https://{lang}.wikipedia.org/w/api.php", params=dict(action="query", format="json", titles=v["title"], prop="pageimages", piprop="name")).json()
            for p in j["query"]["pages"].values():
                if p.get("pageimage"): urls.add("File:" + p["pageimage"].replace("_", " "))
        except Exception as ex: print("  !", lang, ex)
    cat = {x.get("titulo"): x for x in json.load(open(f"/tmp/buscador/ciegas/{k}/catalogo.json")) if x.get("min")}
    E = []; json.dump(sorted(urls), open(f"{k}_semillas.json", "w"), ensure_ascii=False)
    for u in sorted(urls):
        if u in cat: E.append(emb(Image.open(f"/tmp/buscador/ciegas/{k}/{cat[u]['min']}"))); print("  ", k, "local", u[:60])
        else:
            try:
                c = F._commons_info([u], "semilla")[0]; E.append(emb(Image.open(io.BytesIO(F._get(c["url_miniatura"] or c["url_imagen"], intentos=3).content)))); print("  ", k, "bajada", u[:60])
            except Exception as ex: print("  ", k, "FALLA", u[:50], str(ex)[:60])
    np.save(f"{k}_semillas.npy", np.stack(E))
