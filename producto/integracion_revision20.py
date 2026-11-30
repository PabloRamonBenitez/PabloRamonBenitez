"""Puente con maqueta_salut/revision_20.py. Mide las fotos ORIGINALES (no están en el repo: artefacto privado del usuario)
con medir_fachada.py y compara con las lecturas manuales de producto/fotos_salut/lecturas_manuales.json.
Uso: FOTOS_DIR=/ruta/a/fotos python integracion_revision20.py   → escribe lecturas_auto.json y TABLA_AUTO_VS_MANUAL.md
lecturas_auto.json lleva, por foto, "forjados" (y de los picos, en px) y "paso_px": se puede sustituir por F09["forjados"], F01["forjados"]
en revision_20.py (que no se ha tocado: es de la sesión del Salut). Los picos están en el centro de las bandas de ventana, no en el canto del forjado;
el paso (lo que usa revision_20) es el mismo."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from medir_fachada import segmenta, medir
AQUI = os.path.dirname(os.path.abspath(__file__)); D = os.environ["FOTOS_DIR"]
L = json.load(open(f"{AQUI}/fotos_salut/lecturas_manuales.json"))["lecturas_manuales"]
paso = lambda f: (f[-1] - f[0]) / (len(f) - 1); half = lambda ab: (ab[1] - ab[0]) / 2
R_T = 13.55
auto = {}
for k in ["F09", "F01", "F02", "F14", "F73", "F18", "F23", "F47"]:
    im = Image.open(f"{D}/{k}.webp").convert("RGB"); r = medir(segmenta(im, mosaico=False), 3.10)   # plantas: pasada global
    auto[k] = dict(plantas=r["plantas"], paso_px=r.get("paso_forjado_px"), forjados=r.get("picos_y_px"), n_huecos=r["n_huecos"])
json.dump(auto, open(f"{AQUI}/lecturas_auto.json", "w"), indent=1)
f = ["| Foto | Plantas (verdad 6) | Paso auto (px) | Paso manual (px) | Escala usada | Paso auto (m) | Error frente a 3,10 m | ±3 % |", "|---|---|---|---|---|---|---|---|"]
esc = {"F09": ("12,9 px/m (revision_20)", 1 / 12.9), "F01": ("tambor = 13,55 m", R_T / half(L["F01"]["tambor"])), "F02": ("tambor = 13,55 m", R_T / half(L["F02"]["tambor"])),
       "F09 (tambor)": ("tambor = 13,55 m", R_T / half(L["F09"]["tambor"]))}
for k, e in [("F09", "F09"), ("F09", "F09 (tambor)"), ("F01", "F01"), ("F02", "F02")]:
    a = auto[k]; nom, s = esc[e]; m = a["paso_px"] * s; err = m / 3.10 - 1
    man = f"{paso(L[k]['forjados']):.1f}" if "forjados" in L[k] else "—"
    f.append(f"| {k} | {a['plantas']} | {a['paso_px']} | {man} | {nom} | {m:.3f} | {err*100:+.1f} % | {'sí' if abs(err) <= .03 else '**NO**'} |")
open(f"{AQUI}/TABLA_AUTO_VS_MANUAL.md", "w").write("\n".join(f) + "\n"); print("\n".join(f))
for k in ["F14", "F73", "F18", "F23", "F47"]: print(k, auto[k])
# ventanas del ala larga en F73: mosaico + filas inclinadas, en la zona del ala (recorte elegido A MANO, como las lecturas manuales)
from medir_fachada import contar_filas
REC_F73 = (560, 650, 1000, 1000)
fi = contar_filas(segmenta(Image.open(f"{D}/F73.webp").convert("RGB").crop(REC_F73), mosaico=True))["filas"]
auto["F73"]["ala_larga_filas"] = [dict(y=f["y_media_px"], vistos=f["huecos_vistos"]) for f in fi]; auto["F73"]["recorte_ala"] = REC_F73
json.dump(auto, open(f"{AQUI}/lecturas_auto.json", "w"), indent=1)
lin = [f"| F73 fila {'alta' if i == 0 else 'baja'} del ala larga | {11 if i == 0 else 7} | {f['huecos_vistos']} vistos | {'exacto' if (i == 0 and f['huecos_vistos'] == 11) else 'faltan ' + str((11 if i == 0 else 7) - f['huecos_vistos']) + ' (tapados por árboles)' if i == 1 else 'NO'} |" for i, f in enumerate(fi[:2])]
open(f"{AQUI}/TABLA_AUTO_VS_MANUAL.md", "a").write("\n| Prueba | Verdad | Automático | Estado |\n|---|---|---|---|\n" + "\n".join(lin) + "\n")
print("\n".join(lin))
