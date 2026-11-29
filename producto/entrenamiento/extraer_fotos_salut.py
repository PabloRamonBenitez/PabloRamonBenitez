"""Recorta las miniaturas limpias de las láminas fotos_F01-F24.png (maqueta_salut). Las fotos originales NO están en el repo."""
from PIL import Image
L = "../../maqueta_salut/fotos_F01-F24.png"
T = {"F01": (294, 271), "F02": (294, 192), "F09": (271, 276), "F14": (282, 276), "F15": (294, 135), "F18": (294, 224)}
im = Image.open(L).convert("RGB")
for k, (w, h) in T.items():
    n = int(k[1:]) - 1; c, r = n % 6, n // 6
    im.crop((c * 300 + 3, r * 300 + 20, c * 300 + 3 + w, r * 300 + 20 + h)).save(f"fotos_salut/{k}.png")
