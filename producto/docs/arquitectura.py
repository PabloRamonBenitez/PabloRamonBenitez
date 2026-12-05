"""Dibuja el diagrama de arquitectura con el estado de cada pieza. Uso (desde producto/): python docs/arquitectura.py"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

COLOR = {"real": "#2e8b57", "inventado": "#d99a1c", "fuera": "#3b6fb6", "falta": "#b8433a", "rodeo": "#8a8a8a"}
LEYENDA = [("real", "Funciona con material real"), ("inventado", "Funciona solo con edificio inventado"), ("fuera", "Probado fuera; falta traerlo"),
           ("falta", "No existe todavía"), ("rodeo", "Hecho, pero es camino secundario")]
CAJAS = [  # (x, y, ancho, alto, título, detalle, estado)
    (0.2, 8.6, 3.4, 1.0, "FUENTES", "fotos · vídeo · planos · textos · satélite", "real"),
    (0.2, 7.2, 3.4, 1.0, "Buscador", "reúne 30–50 fuentes; nunca\nlanzado con lo que pide el tablero", "inventado"),
    (0.2, 5.8, 3.4, 1.0, "Clasificar y elegir fuente", "qué enseña cada una y con qué finura", "real"),
    (4.2, 8.6, 5.0, 1.0, "AGENTE (mira la imagen)", "clasifica · señala caras, contornos, puntos · probado 3 veces", "real"),
    (4.2, 7.2, 5.0, 1.0, "Encargos del algoritmo", "«en esta foto, señala esto»; acepta o rechaza con motivo", "real"),
    (4.2, 5.4, 2.4, 1.4, "Lectores con\nmaterial real", "plano acotado · caja en\nesquina · contorno redondo", "real"),
    (6.8, 5.4, 2.4, 1.4, "Lectores solo\ninventado", "situar · sombras · mismo\npunto · círculos planos", "inventado"),
    (4.2, 3.2, 5.0, 1.6, "TABLERO  (motor 1)", "piezas × ejes · rangos con fuente · dos fuentes para cerrar\nde lo grande a lo pequeño · contradicciones · qué falta\nda ESCALA, VERDAD y PLANOS", "real"),
    (9.9, 8.6, 4.6, 1.0, "Vídeo → planos → fotogramas", "cortar por planos, máscara, una cámara por plano", "fuera"),
    (9.9, 7.2, 4.6, 1.0, "Cámaras en el espacio", "funciona; con el vídeo mal preparado contó doble", "real"),
    (9.9, 5.8, 4.6, 1.0, "Superficie densa y malla", "un plano de 7 s → malla en 9 min, sin tarjeta gráfica", "fuera"),
    (9.9, 4.4, 4.6, 1.0, "Tallar con siluetas", "probado en inventado; en real se comió el edificio", "rodeo"),
    (9.9, 3.0, 4.6, 1.0, "MOTOR DE FORMA  (motor 2)", "da la SUPERFICIE REAL, sin escala ni garantía", "fuera"),
    (6.2, 1.3, 4.6, 1.1, "UNIR LOS DOS MOTORES", "malla de pie y en metros con el tablero;\ncontrastar con sus medidas", "falta"),
    (0.2, 3.2, 3.4, 1.6, "La pasada", "un comando por proyecto:\nqué toca, con qué fuente y\nherramienta, o dónde se para", "real"),
    (0.2, 1.3, 2.7, 1.1, "Planos y volumen\nde piezas simples", "desde el tablero", "real"),
    (3.2, 1.3, 2.7, 1.1, "Planos desde\nla malla", "cortes de la superficie", "falta"),
    (11.1, 1.3, 3.4, 1.1, "Pantalla", "enseña el tablero de 1 edificio;\nmodelo 3D aún el antiguo", "inventado"),
    (4.2, -0.2, 6.6, 0.9, "VOLUMEN FIEL + PLANOS DE CUALQUIER EDIFICIO", "ningún edificio resuelto todavía de punta a punta", "falta")]
FLECHAS = [((1.9, 8.6), (1.9, 8.2)), ((1.9, 7.2), (1.9, 6.8)), ((3.6, 6.3), (4.2, 6.3)), ((6.7, 8.6), (6.7, 8.2)), ((6.7, 7.2), (6.7, 6.8)), ((5.4, 5.4), (5.9, 4.8)), ((8.0, 5.4), (7.5, 4.8)),
           ((3.6, 9.1), (4.2, 9.1)), ((9.2, 9.1), (9.9, 9.1)), ((12.2, 8.6), (12.2, 8.2)), ((12.2, 7.2), (12.2, 6.8)), ((12.2, 5.8), (12.2, 5.4)), ((12.2, 4.4), (12.2, 4.0)), ((6.7, 3.2), (7.8, 2.4)), ((12.2, 3.0), (9.4, 2.4)),
           ((4.2, 4.0), (3.6, 4.0)), ((4.9, 3.2), (1.6, 2.4)), ((6.2, 1.85), (5.9, 1.85)), ((8.5, 1.3), (8.0, 0.7)), ((4.5, 1.3), (6.0, 0.7)), ((1.6, 1.3), (4.2, 0.4)), ((10.8, 1.85), (11.1, 1.85)), ((1.9, 4.8), (1.9, 5.8))]

fig, ax = plt.subplots(figsize=(17, 12)); ax.set_xlim(0, 14.8); ax.set_ylim(-0.6, 10.6); ax.axis("off")
ax.text(7.4, 10.25, "Diagrama de arquitectura — estado a 05/12/2026", ha="center", fontsize=17, weight="bold")
for (a, b) in FLECHAS: ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", color="#555", lw=1.3))
for x, y, w, h, t, d, e in CAJAS:
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.12", fc="white", ec=COLOR[e], lw=3))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.16), w, 0.16, boxstyle="round,pad=0.03,rounding_size=0.08", fc=COLOR[e], ec=COLOR[e], lw=0))
    nt = t.count("\n") + 1; ax.text(x + w / 2, y + h - 0.32 - 0.14 * (nt - 1), t, ha="center", va="center", fontsize=11, weight="bold")
    ax.text(x + w / 2, y + (h - 0.45 - 0.25 * (nt - 1)) / 2, d, ha="center", va="center", fontsize=8.6, color="#333")
for i, (k, txt) in enumerate(LEYENDA):
    ax.add_patch(FancyBboxPatch((0.25 + i * 2.95, 9.85), 0.3, 0.2, boxstyle="round,pad=0.02", fc=COLOR[k], ec=COLOR[k])); ax.text(0.68 + i * 2.95, 9.95, txt, va="center", fontsize=8.8)
plt.savefig(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "ARQUITECTURA.png"), dpi=110, bbox_inches="tight", facecolor="white")
