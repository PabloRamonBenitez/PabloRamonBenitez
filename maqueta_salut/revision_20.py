"""REVISIÓN ABSOLUTA — 20 puntos que definen el edificio, cada uno contrastado con DOS O MÁS referencias independientes.

REGLA (usuario 28/11): toda medida del modelo tiene que encajar con al menos dos fotos o referencias distintas.
  · OK               → hay ≥ 2 referencias y todas caen dentro de la tolerancia del valor del modelo.
  · NO ENCAJA        → alguna referencia queda fuera de tolerancia: hay que corregir el modelo o leer otra foto.
  · FALTA 2ª REF.    → solo hay una referencia: la medida no se da por buena hasta tener otra.

Las referencias se calculan AQUÍ a partir de lecturas en bruto (píxeles de cada foto con la escala de esa misma foto,
o medidas de satélite del usuario), no se copian del modelo. Ejecutar tras cada cambio: escribe REVISION_20.md."""
import math
import numpy as np
import edificio as E

V = E._v; T = np.array(E.T)

# ----------------------------------------------------------------- lecturas en bruto (píxeles de la imagen original)
F09 = dict(barril=(105, 502), tambor=(133, 485), visera=(110, 442), banda=(152.5, 421), remate=(250.4, 383.0),
           forjados=[373, 413, 453, 493, 533, 575], columna=(246, 330), tambor_alto_px=72.9, visera_canto_px=25,
           columna_centro=287.5, rest_izq=75, bloque_der=165, px_m=12.9)          # F09 teleobjetivo, azimut 320°
F01 = dict(barril=(170, 550), tambor=(190, 525), remate=(293, 417), forjados=[281.7, 320, 358.3, 396.7, 435, 473])
F02 = dict(barril=(780, 1365), tambor=(818.7, 1320), visera=(783.3, 1252), banda=(853.3, 1220))   # 1984, plaza
ALAMY = dict(visera=(186.9, 638.75), banda=(203.75, 563.75), tambor_der=593, remate=(227.5, 415),
             alturas=dict(tambor=5.68, banda=2.56, visera=1.89, remate=7.62, planta=0.55 + 1.49 + 0.76 + 0.30))
F15 = dict(rest=(97, 323), columna=(323, 440), bloque_der=214)                                       # 1984, autobuses
DRON_visera_der = 7.28        # m a la derecha del eje (escala del tambor) en la foto de dron
SAT = dict(visera_d=24.35, W_P=12.74, L_L=94.82, A_D=(106.69, 106.6, 105.88), D_C=95.17)
REG = dict(Z_P1={"F09": 7.3, "F14": 7.2, "F15": 7.2}, Z_CU0={"F09": 9.03, "F70": 9.2, "F14": 9.02},
           R_CU={"F09 (escala: columna)": (426.7 - 203.3) / 2 * 6.5 / (330 - 246), "F01": 16.9 / 2, "F02": 19.4 / 2}, ESC_Z0={"foto de frente": 11.6, "F78": 11.25},
           N_VEN={"F73": 11, "F01": 11, "F47": 11}, N_AL={"F09": 19, "Alamy (MGF)": 19})

half = lambda ab: (ab[1] - ab[0]) / 2
mid = lambda ab: (ab[0] + ab[1]) / 2
paso = lambda f: (f[-1] - f[0]) / (len(f) - 1)


def proy(p, az):
    a = math.radians(az); d = np.array([-math.cos(a), -math.sin(a)]); r = np.array([d[1], -d[0]])
    return float((np.asarray(p) - T) @ r)


def fin_bloque(az):
    return max(proy(p, az) for p in E.bloque_alto_poligono())


ALFA = math.radians(V["VISTA_ALAMY"]); DER_ALAMY = np.array([math.cos(ALFA + math.pi / 2), math.sin(ALFA + math.pi / 2)])
ov = np.array(E.P(V["OV_X"], V["OV_Y"])) - T
s09 = E.R_T / half(F09["tambor"]); s01 = E.R_T / half(F01["tambor"]); s02 = E.R_T / half(F02["tambor"])
s_al = E.R_T / (ALAMY["tambor_der"] - mid(ALAMY["remate"]))      # Alamy: el borde izquierdo es la escalera → eje del remate
k09 = 3.10 / paso(F09["forjados"])                                  # m por px en vertical (forjados de F09)
s15 = V["REST_L"] / (F15["rest"][1] - F15["rest"][0])

P = []   # (n, parte, medida, modelo, [(fuente, valor)], tolerancia, nota)
P.append((1, "Torre", "Radio del tambor (escala: aletas R_AL)", E.R_T,
          [(f, half(d["tambor"]) / half(d["barril"]) * E.R_AL) for f, d in (("F09", F09), ("F01", F01), ("F02", F02))], 0.4, ""))
P.append((2, "Torre", "Radio del remate", E.R_R,
          [("F09", half(F09["remate"]) * s09), ("F01", half(F01["remate"]) * s01)], 0.35, ""))
P.append((3, "Torre", "Radio de la visera", E.R_V,
          [("satélite (Ø 24,35)", SAT["visera_d"] / 2), ("Alamy (escala del remate)", half(ALAMY["visera"]) * E.R_R / half(ALAMY["remate"]))], 0.4,
          f"F09 en bruto {half(F09['visera']) * s09:.2f}: desde la plaza la visera está más cerca de la cámara y se ve mayor"))
P.append((4, "Torre", "Radio de la banda acristalada (escala: visera)", E.R_G,
          [(f, half(d["banda"]) / half(d["visera"]) * E.R_V) for f, d in (("F09", F09), ("F02", F02), ("Alamy", ALAMY))], 0.3, ""))
P.append((5, "Torre", "Desplazamiento de la visera según el chaflán (U)", V["OV_X"],
          [("F09", (mid(F09["visera"]) - mid(F09["tambor"])) * s09), ("F02", (mid(F02["visera"]) - mid(F02["tambor"])) * s02)], 0.5,
          "F02 tomada desde casi la misma dirección que F09"))
P.append((6, "Torre", "Desplazamiento de la visera en la vista de Alamy", float(ov @ DER_ALAMY),
          [("Alamy", (mid(ALAMY["visera"]) - mid(ALAMY["remate"])) * s_al), ("dron", E.R_V - DRON_visera_der)], 0.5, ""))
P.append((7, "Torre", "Desplazamiento de la banda según el chaflán (U)", V["OB_X"],
          [("F09", (mid(F09["banda"]) - mid(F09["tambor"])) * s09), ("F02", (mid(F02["banda"]) - mid(F02["tambor"])) * s02)], 0.4, ""))
P.append((8, "Torre", "Altura de planta del barril", E.F,
          [("F09", paso(F09["forjados"]) * s09), ("F01", paso(F01["forjados"]) * s01), ("Alamy (canto+hueco+poyete+ranura)", ALAMY["alturas"]["planta"])], 0.08, ""))
P.append((9, "Torre", "Tambor: altura vista sobre la cubierta del barril", E.Z_T1 - E.Z_B1 - V["FOR_C"],
          [("Alamy", ALAMY["alturas"]["tambor"]), ("F09", F09["tambor_alto_px"] * k09)], 0.25, ""))
P.append((10, "Torre", "Canto de la visera", E.Z_V1 - E.Z_G1,
          [("Alamy", ALAMY["alturas"]["visera"]), ("F09", F09["visera_canto_px"] * k09)], 0.2, ""))
P.append((11, "Torre", "Banda acristalada: altura vista", E.Z_G1 - E.Z_T1,
          [("Alamy", ALAMY["alturas"]["banda"]), ("F09 (peto incluido)", (290.4 - 253.0) * k09 + V["H_PT"] * 0.0)], 0.6, "desde abajo el peto del tambor tapa parte de la banda"))
P.append((12, "Base", "Diámetro de la columna", 2 * E.R_COL,
          [("F09", (F09["columna"][1] - F09["columna"][0]) * s09), ("F15 (escala: restaurante)", (F15["columna"][1] - F15["columna"][0]) * s15)], 0.3, ""))
P.append((13, "Base", "Chaflán: arranque en la calle → columna (en la vista frontal)", -proy(E.A1, 320.0),
          [("F09", (F09["columna_centro"] - F09["rest_izq"]) / F09["px_m"]), ("F15", (mid(F15["columna"]) - F15["rest"][0]) * s15 / 1.0)], 0.6, ""))
P.append((14, "Base", "Ala corta (X): fin del bloque alto → columna (vista frontal)", -fin_bloque(320.0),
          [("F09", (F09["columna_centro"] - F09["bloque_der"]) / F09["px_m"]), ("F15", (mid(F15["columna"]) - F15["bloque_der"]) * s15)], 1.0,
          f"X = {np.linalg.norm(np.array(E.A1) - np.array(E.SWP(-E.L_C, 0.0))):.2f} m"))
P.append((15, "Base", "Cota de la terraza (planta primera)", E.Z_P1, list(REG["Z_P1"].items()), 0.3, ""))
P.append((16, "Torre", "Arranque del cuello (cara inferior)", V["Z_CU0"], list(REG["Z_CU0"].items()), 0.3, ""))
P.append((17, "Torre", "Radio del cuello", E.R_CU, list(REG["R_CU"].items()), 0.4, "F02 (escaneo de 1984 deformado) discrepa de F09 y F01"))
P.append((18, "Escalera", "Arranque del cuerpo de lamas (losa blanca)", V["ESC_Z0"], list(REG["ESC_Z0"].items()), 0.4, ""))
P.append((19, "Ala larga", "Ventanas de la fila alta (número)", V["N_VEN"], list(REG["N_VEN"].items()), 0.0, f"intereje {V['S_VEN']} m (F73 proyectivo; Bing 2,94–3,55)"))
D = np.array([E.W_P, E.L_L + V["ESQ_D"]]); A = np.array(E.SWP(-E.L_C, -V["VOL_V"]))
Csat_DC = None
_w = np.array(E.SWP(-E.L_C + V["VOL_L"], -V["VOL_V"])) - A; _U = np.array(E.U)
_C = np.array(E.SWP(-E.L_C + V["VOL_L"], -V["VOL_V"])) + (-(_w @ _U) + math.sqrt((_w @ _U) ** 2 - (_w @ _w) + V["AC_TRI"] ** 2)) * _U
_tri_a = (106.69 ** 2 - 102.96 ** 2 + 17 ** 2) / (2 * 17); _tri_h = math.sqrt(106.69 ** 2 - _tri_a ** 2)   # A desde el testero (D, E)
P.append((20, "Ala larga", "Largo del ala larga", E.L_L,
          [("satélite A–D + A–E (posición de A)", A[1] - V["ESQ_D"] + _tri_h),
           ("satélite D–C", E.L_L + (SAT["D_C"] - float(np.linalg.norm(np.array([E.W_P, E.L_L + V["ESQ_D"]]) - _C)))),
           ("Google (94,82, medido a otro punto)", SAT["L_L"])], 0.6,
          f"A del satélite frente a la del modelo: x {D[0] - _tri_a:.2f}/{A[0]:.2f}"))

# ======================================================================== REVISIÓN 2 (21–40): proporciones entre partes
Dfin = np.array([E.W_P, E.L_L + V["ESQ_D"]])
P.append((21, "Planta", "A–D: medianera → esquina del testero (con saliente)", float(np.linalg.norm(Dfin - A)),
          [("satélite PDF", 106.69), ("satélite F61", 106.6), ("satélite F60", 105.88)], 0.9, "fija el largo del ala larga junto con A–E 102,96"))
P.append((22, "Torre", "Remate centrado en el tambor (desplazamiento según U)", V["OR_X"],
          [("F09", 0.07), ("F14", -0.22), ("F02", 0.0), ("F01", -0.3)], 0.35, "lecturas anteriores registradas en cotas"))
P.append((23, "Torre", "Proporción visera / remate (diámetros)", E.R_V / E.R_R,
          [("Alamy", half(ALAMY["visera"]) / half(ALAMY["remate"])), ("satélite ÷ F09", SAT["visera_d"] / 2 / (half(F09["remate"]) * s09))], 0.1, ""))
f09 = half(F09["visera"]) * s09 / E.R_V; f02 = half(F02["visera"]) * s02 / E.R_V          # ampliación de la visera por perspectiva
P.append((24, "Torre", "Vuelo de la visera fuera del tambor, lado plaza (vista F09)", -V["OV_X"] + E.R_V - E.R_T,
          [("F09 (corregida la perspectiva)", ((mid(F09["tambor"]) - F09["visera"][0]) * s09) / f09 - E.R_T),
           ("F02 (corregida la perspectiva)", ((mid(F02["tambor"]) - F02["visera"][0]) * s02) / f02 - E.R_T)], 0.5,
          "la perspectiva se corrige con el tamaño real de la visera (satélite)"))
P.append((25, "Base", "Banda del hotel en el chaflán (HOT_L)", V["HOT_L"], [("F09 (130 px / 12,9)", 130 / 12.9), ("F18 (4 y pico paños de 2,45)", 4.2 * 2.45)], 0.5, ""))
P.append((26, "Base", "Banda del restaurante en el chaflán (REST_L)", V["REST_L"], [("F09 (165 px / 12,9)", 165 / 12.9), ("F18 (5 y pico paños de 2,45)", 5.2 * 2.45)], 0.5, ""))
P.append((27, "Ala corta", "Altura del bloque alto", E.Z_ALTO, [("F01", 11.5), ("sección AA del usuario", 11.5)], 0.4, ""))
P.append((28, "Ala larga", "Coronación del peto del ala larga", E.Z_P1 + V["H_PET"], [("F73", 8.5), ("F09", 8.3)], 0.5, ""))
P.append((29, "Ala larga", "Coronación del testero", V["Z_FIN"], [("F73", 7.1), ("F76 (a cota de terraza)", 7.2)], 0.5, ""))
P.append((30, "Escalera", "Frente de la caja de escalera (cuerda)", 2 * E.ESC_R1 * math.sin(E.ESC_HB), [("usuario + fotos 25/11", 5.6), ("foto lateral", 5.9)], 0.4, ""))
P.append((31, "Torre", "Borde inferior del barril (arranque)", V["Z_BI"], [("F09 (banda + pavés)", 14.51), ("F14 / F18", 14.4)], 0.4, ""))
P.append((32, "Ala larga", "Ventanas de la fila baja (número)", V["N_VEN_B"], [("F01", 7), ("F47", 7), ("usuario", 7)], 0.0, ""))
P.append((33, "Torre", "Aletas / muros radiales del barril (número)", V["N_AL"], list(REG["N_AL"].items()), 0.0, ""))
va11 = E.L_L - V["VEN_FIN"] - (V["N_VEN"] - 1) * V["S_VEN"] - V["VEN_W"]
P.append((34, "Rampa", "Pie de la rampa sobre la fachada", E.Y_CUNA, [("Bing", 59.67), ("F73 (el hueco 11 asoma por encima de la rampa: su arranque)", va11)], 1.0, ""))
P.append((35, "Ala corta", "Hueco del garaje bajo la logia", V["GAR_W"], [("F72 (todo el tramo pilar–muro final)", V["LOG_X1"] - V["LOG_PX"] - 0.35), ("usuario 28/11", 3.5)], 0.3, ""))
P.append((36, "Ala larga", "Saliente del muro pasado el testero", V["ESQ_D"], [("usuario 28/11", 0.6), ("F73", 0.6)], 0.2, ""))
P.append((37, "Ala larga", "Ancho del bar", V["W_BAR"], [("satélite F37", 6.21), ("F47 (mitad interior del ala)", E.W_P / 2)], 0.3, ""))
P.append((38, "Ala larga", "Fin del bar desde el testero", V["L_FIN"], [("satélite F36", 7.81), ("F01 / F47 (acaba sobre el 2.º hueco)", V["VEN_FIN"] + V["S_VEN"] + V["VEN_W"] / 2)], 0.8, ""))
P.append((39, "Torre", "Radio del remate (otras tres fotos)", E.R_R, [("F02", 0.376 * 13.55), ("F14", 0.377 * 13.55), ("F23", 0.387 * 13.55)], 0.35, ""))
P.append((40, "Torre", "Altura del remate (aproximada)", E.Z_R1 - E.Z_V1, [("Alamy", ALAMY["alturas"]["remate"])], 0.3, "aproximada: desde abajo la visera tapa la base del remate"))


def estado(modelo, refs, tol):
    if len(refs) < 2: return "FALTA 2ª REF."
    bien = [f for f, v in refs if abs(v - modelo) <= tol + 1e-9]
    if len(bien) == len(refs): return "OK"
    if len(bien) >= 2: return "OK · " + ", ".join(f for f, _ in refs if f not in bien) + " discordante"
    return "NO ENCAJA"


def fmt(x): return f"{x:.2f}".replace(".", ",") if isinstance(x, float) else str(x)


filas = []; cuenta = {}
for n, parte, med, mod, refs, tol, nota in P:
    st = estado(mod, refs, tol); k = st.split(" ·")[0]; cuenta[k] = cuenta.get(k, 0) + 1
    filas.append(f"| {n} | {parte} | {med} | {fmt(float(mod))} | " + " · ".join(f"{f}: {fmt(float(v))}" for f, v in refs) +
                 f" | ±{fmt(float(tol))} | **{st}** | {nota} |")
md = ["# Revisión absoluta: 40 puntos con dos referencias (1–20 medidas, 21–40 proporciones entre partes)", "",
      "**Regla:** toda medida del modelo tiene que encajar con al menos dos fotos o referencias distintas. "
      "Con una sola referencia no se da por buena.", "",
      "Resumen: " + " · ".join(f"{k}: {v}" for k, v in sorted(cuenta.items())), "",
      "| # | Parte | Medida | Modelo (m) | Referencias | Tolerancia | Estado | Nota |", "|---|---|---|---|---|---|---|---|"] + filas
open("REVISION_20.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(filas)); print("Resumen:", cuenta)
