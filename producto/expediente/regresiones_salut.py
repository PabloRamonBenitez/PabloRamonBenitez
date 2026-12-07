"""Prueba de regresiones del Hotel Salut (paso 4 del roadmap): se reintroducen A PROPÓSITO errores que ya se corrigieron, uno a uno,
en una copia del modelo (nunca en maqueta_salut/), se exporta el expediente y se mira si el comprobador lo detecta.
«Detectado» = alguna medida pasa a NO ENCAJA o alguna decisión cerrada deja de cumplirse, respecto al modelo de hoy.
Uso (desde producto/): python -m expediente.regresiones_salut   → escribe examen/salut/regresiones.md"""
import os, sys, tempfile
from .exportar_salut import exportar, RAIZ
from .verificador import revisar, comprobar_decisiones, NO

# (id, qué error fue, cómo se reintroduce {clave de cotas.py: valor erróneo}, de dónde sale el valor erróneo)
ERRORES = [
    ("R01", "Distancia X del ala corta antigua (22,74 m en vez de 17,76)", {"L_C": 23.85}, "git 4432b23 (28/11): L_C 23,85 → 18,87"),
    ("R02", "Ala larga de 94,8 m (Google) en vez de 97,4", {"L_L": 94.8}, "git 7771326 (28/11)"),
    ("R03", "Visera de radio 12,9 en vez de 12,23", {"R_V": 12.9}, "git aa89f43 (28/11)"),
    ("R04", "Banda acristalada de radio 9,45 en vez de 9,7", {"R_G": 9.45}, "git 7be880c (28/11)"),
    ("R05", "Cuello de radio 9,0 en vez de 8,6", {"R_CU": 9.0}, "git 7be880c (28/11)"),
    ("R06", "Garaje de 2,6 m en vez de 3,5", {"GAR_W": 2.6}, "git edd371c (28/11)"),
    ("R07", "Saliente del testero quitado (0 en vez de 0,60)", {"ESQ_D": 0.0}, "git 8b13d1b (28/11)"),
    ("R08", "Remate descentrado (+0,6 m en vez de centrado)", {"OR_X": 0.6}, "conversación 26/11, hipótesis H3: «el modelo tiene +0,6»"),
    ("R09", "Banda desplazada −0,5 (nunca medida) en vez de −1,7", {"OB_X": -0.5}, "conversación 26/11, hipótesis H2: «el modelo tiene −0,5»"),
    ("R10", "Fila baja del ala larga con 10 ventanas en vez de 7", {"N_VEN_B": 10}, "METODO_VERIFICACION.md: «el plano tiene 10 + puerta»"),
    ("R11", "Letrero recto, sin arco", {"SIG_AW": 0.0}, "conversación 22/11: «las letras están rectas» (reintroducido como arco nulo)"),
    ("R12", "Pirámide de la visera fuera del espacio de la banda (Y −13,06 en vez de −6,6)", {"LUC_Y": -13.06}, "git edd371c (28/11)"),
]


def fallos(ex):
    filas, _ = revisar(ex)
    return ({f["cota"]["id"] for f in filas if f["estado"] == NO}, {d["id"] for d, v, ok in comprobar_decisiones(ex) if ok is False})


def ejecutar():
    base = fallos(exportar(tempfile.mkdtemp(prefix="reg_base_")))
    res = []
    for rid, que, parches, fuente in ERRORES:
        ex = exportar(tempfile.mkdtemp(prefix=f"reg_{rid}_"), parches=parches)
        cotas, decs = fallos(ex); nuevas_c, nuevas_d = sorted(cotas - base[0]), sorted(decs - base[1])
        nom = {c["id"]: f"{c['id']} {c['nombre']}" for c in ex.cotas}
        res.append(dict(id=rid, que=que, parches=parches, fuente=fuente, detectado=bool(nuevas_c or nuevas_d),
                        por=[nom[c] for c in nuevas_c] + nuevas_d))
    return base, res


def escribir(base, res, ruta):
    n = sum(r["detectado"] for r in res)
    md = ["# Prueba de regresiones: Hotel Salut", "", "Generado por `producto/expediente/regresiones_salut.py`. No se edita a mano.", "",
          "Cada fila reintroduce en una **copia** del modelo un error que ya se había corregido, exporta el expediente y comprueba si el sistema "
          "lo detecta: alguna medida pasa a NO ENCAJA o alguna decisión cerrada deja de cumplirse.", "",
          f"**Detectados: {n} de {len(res)}.**", "",
          "| Id | Error reintroducido | Cómo | De dónde sale | Detectado | Lo detecta |", "|---|---|---|---|---|---|"]
    for r in res:
        como = ", ".join(f"{k} = {v}" for k, v in r["parches"].items())
        md.append(f"| {r['id']} | {r['que']} | `{como}` | {r['fuente']} | {'sí' if r['detectado'] else '**NO**'} | {'; '.join(r['por']) or '—'} |")
    md += ["", "Errores históricos que no se pueden reintroducir así (cambiaban la geometría, no un valor de `cotas.py`, o son anteriores al 26/11, "
           "cuando `cotas.py` aún no estaba en git): el ángulo de 90° de la parte de atrás, el tacón y el zapato del testero, la «T» del cuello, "
           "los planos antiguos reenviados. Sus decisiones sí están en el expediente y se comprueban."]
    open(ruta, "w", encoding="utf-8").write("\n".join(md) + "\n")


if __name__ == "__main__":
    base, res = ejecutar()
    escribir(base, res, os.path.join(RAIZ, "producto", "examen", "salut", "regresiones.md"))
    print("modelo de hoy: medidas NO", sorted(base[0]), "decisiones NO", sorted(base[1]))
    for r in res: print(r["id"], "sí" if r["detectado"] else "NO", "|", r["que"], "|", "; ".join(r["por"]))
    print("detectados:", sum(r["detectado"] for r in res), "de", len(res))
