import sys, json
from PIL import Image, ImageDraw
d, salida = sys.argv[1], sys.argv[2]; modo = sys.argv[3] if len(sys.argv) > 3 else "top"
cat = json.load(open(f"{d}/catalogo.json"))
if modo == "top": L = sorted([x for x in cat if x.get("puntos") is not None], key=lambda x: -x["puntos"])[:40]
else: L = [x for x in cat if x.get("por_verificar")][:40]
W, t = 5, 260; S = Image.new("RGB", (W * t, ((len(L) - 1) // W + 1) * (t + 30)), "white"); dr = ImageDraw.Draw(S)
for i, x in enumerate(L):
    im = Image.open(f"{d}/{x['min']}").convert("RGB"); im.thumbnail((t - 6, t - 6)); X, Y = (i % W) * t, (i // W) * (t + 30)
    S.paste(im, (X + 3, Y + 3)); dr.text((X + 3, Y + t), f"{i+1} {x['fuente'][:4]} {x.get('sim_anclas')} {x.get('tipo_info','')[:8]}", fill="red")
    dr.text((X + 3, Y + t + 12), (x.get("titulo") or "").replace("File:", "")[:42], fill="black")
S.save(salida, quality=80)
