"""Escala sacada de objetos reconocibles de tamaño conocido que salen en una foto (personas, coches, puertas, escalones…).

Cada objeto tiene una medida típica y un margen (desviación típica): la medida que sale de él arrastra ese margen, más el error de
lectura en píxeles. Solo vale para medir cosas que estén a la MISMA distancia de la cámara que el objeto (mismo plano de fachada,
o el objeto pegado al elemento que se mide); si no, la perspectiva cambia la escala y hay que decirlo.
Las medidas típicas son de referencia general (Europa); se pueden ajustar por país."""
import math

OBJETOS = {
    # nombre: (medida, margen, qué se mide, nota)
    "persona_adulta": (1.70, 0.10, "altura de pie", "media de adultos; un niño o una persona sentada no sirven"),
    "turismo_largo": (4.40, 0.35, "largo", "coche de turismo común"),
    "turismo_alto": (1.50, 0.08, "alto", "turismo; un todoterreno o furgoneta es más alto"),
    "turismo_rueda": (0.65, 0.04, "diámetro de la rueda", "turismo"),
    "furgoneta_alto": (2.10, 0.25, "alto", ""),
    "furgoneta_techo_alto": (2.70, 0.15, "alto, del suelo al techo (sin lo que lleve encima)", "furgoneta o microbús de techo alto, tipo Mercedes Sprinter o Volkswagen Crafter"),
    "microbus_largo": (7.0, 0.5, "largo", "microbús urbano (marshrutka)"),
    "autobus_largo": (12.0, 0.6, "largo", "autobús urbano rígido"),
    "puerta_paso": (2.10, 0.10, "alto del paso de una puerta corriente", "las puertas de servicio y de vivienda; un portón no sirve"),
    "escalon_contrahuella": (0.17, 0.015, "alto de un escalón", "escaleras exteriores de uso público"),
    "escalon_huella": (0.30, 0.03, "fondo de un escalón", ""),
    "bordillo": (0.15, 0.03, "alto del bordillo", ""),
    "barandilla": (1.00, 0.08, "alto de la barandilla", ""),
    "ladrillo_ue_largo": (0.24, 0.01, "largo del ladrillo (España)", "en la antigua URSS es 0,25"),
    "ladrillo_urss_largo": (0.25, 0.005, "largo del ladrillo soviético (GOST 530)", ""),
    "plaza_aparcamiento_ancho": (2.50, 0.15, "ancho de una plaza de aparcamiento", ""),
}


def medir(px_objeto, px_medida, objeto, err_px=2.0):
    """Medida en metros de algo que mide px_medida píxeles, con un objeto de escala que mide px_objeto píxeles en la misma foto y
    a la misma distancia. Devuelve (valor, margen) con el margen propagado (relativo del objeto + lectura en píxeles de los dos)."""
    m, s, _, _ = OBJETOS[objeto]
    v = px_medida / px_objeto * m
    rel = math.sqrt((s / m) ** 2 + (err_px / px_objeto) ** 2 + (err_px / px_medida) ** 2)
    return v, v * rel


def combinar(medidas):
    """Media ponderada de varias medidas [(valor, margen)] independientes, con su margen."""
    w = [1 / s ** 2 for _, s in medidas]; v = sum(x * wi for (x, _), wi in zip(medidas, w)) / sum(w)
    return v, math.sqrt(1 / sum(w))
