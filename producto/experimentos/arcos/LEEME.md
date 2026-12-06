# Cámara por trozos de arco (aparcado el 06/12/2026)

`arcos_aparcado.patch` añade a `proceso/situar_foto.py` un método para situar la cámara de una foto con trozos de arco de varias
circunferencias de centro y radio conocidos (la plaza y la plataforma de un edificio redondo), sin necesitar sus extremos, y medir
desde ahí alturas con su margen (distancia de Sampson a la elipse, varias cámaras de partida, repetición moviendo las marcas).

Estado: con un edificio inventado, desde una cámara de partida cercana a la buena llega a la solución (error 1 px, alturas 1,24 y
2,04 m para 1,2 y 2,0); desde muchas partidas a ciegas todavía cae en soluciones falsas (4 px, alturas equivocadas). Se aparcó cuando
Pablo propuso su método de las tres vistas (planta, alzado frontal y alzado lateral), que no necesita situar la cámara y ya es una
herramienta (`proceso/alzado.py`). Regla del 05/12: no se abre un lector nuevo mientras haya otro sin probar con material real.

Para retomarlo: `git apply experimentos/arcos/arcos_aparcado.patch` (desde `producto/`) y la prueba
`test_con_trozos_de_arco_de_circunferencias_de_centros_distintos_salen_la_camara_y_las_alturas`.
