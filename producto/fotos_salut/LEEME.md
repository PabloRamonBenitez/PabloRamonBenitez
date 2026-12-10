# Fotos del Hotel Salut para medir fachadas

**Las fotos NO están en este repositorio.** El repositorio es público y son fotos de terceros (Alamy, fotógrafos,
capturas). Están en un artefacto **privado** del usuario:

<https://claude.ai/artifact/YVsvHEafpYTWgTcu8WPyxF>

Cómo leerlas desde otra sesión: herramienta `Artifact`, acción `read`, con `url` = la de arriba y `paths` =
`["fotos/F09.webp", "fotos/F01.webp", "fotos/F02.webp", "fotos/F73.webp", "lecturas_manuales.json"]` (hasta 256 a la vez).
Se guardan como ficheros locales. **No las subas a GitHub.**

`lecturas_manuales.json` (esta carpeta): lista de las 17 fotos (código, archivo, tamaño, qué muestran), las lecturas manuales en
píxeles de `maqueta_salut/revision_20.py` (lo que `medir_fachada.py` debe sustituir) y la verdad de terreno verificada.

Pruebas mínimas: paso entre forjados con `--planta-m 3.10` en F09, F01 y F02 (±3 %), y 11 ventanas arriba / 7 abajo en F73.
