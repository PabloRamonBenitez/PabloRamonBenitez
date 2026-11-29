"""Puente con maqueta_salut/revision_20.py: lecturas automáticas (medir_fachada → JSON) frente a las manuales de F09/F01.
Uso: python integracion_revision20.py   (lee entrenamiento/salida_salut/*.json, escribe TABLA_AUTO_VS_MANUAL.md)
Escala: las lecturas manuales están en píxeles de la foto ORIGINAL (no disponible); las automáticas, en miniaturas de ~280 px.
Se compara por tanto lo adimensional: nº de plantas y cociente paso/ancho de barril."""
import json, os
Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entrenamiento", "salida_salut")
# manuales de revision_20.py (px originales): forjados y ancho del barril
MAN = {"F09": dict(forjados=[373, 413, 453, 493, 533, 575], barril=(105, 502)), "F01": dict(forjados=[281.7, 320, 358.3, 396.7, 435, 473], barril=(170, 550))}
filas = ["| Foto | Plantas manual | Plantas auto | Paso manual (px orig.) | Paso auto (px miniatura) | Paso/ancho barril manual | Nota |", "|---|---|---|---|---|---|---|"]
for k in ["F01", "F02", "F09", "F14", "F15", "F18"]:
    r = json.load(open(f"{Q}/{k}.json")); m = MAN.get(k)
    pm = (m["forjados"][-1] - m["forjados"][0]) / (len(m["forjados"]) - 1) if m else None
    rel = pm / (m["barril"][1] - m["barril"][0]) if m else None
    nota = {"F15": "no es vista del barril (base): no aplica", "F18": "panorámica oblicua: el ritmo medido no es el del barril"}.get(k, "")
    filas.append(f"| {k} | {len(m['forjados']) if m else '6 (verdad)' if k in ('F02','F14') else '—'} | {r['plantas']} | {f'{pm:.1f}' if pm else '—'} | {r['paso_forjado_px']} | {f'{rel:.4f}' if rel else '—'} | {nota} |")
open(os.path.join(os.path.dirname(Q), "..", "TABLA_AUTO_VS_MANUAL.md"), "w").write("\n".join(filas) + "\n"); print("\n".join(filas))
