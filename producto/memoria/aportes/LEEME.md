# Lo que ha dado Pablo, y dónde está a salvo

Al día el 07/12/2026. Antes, todo esto vivía solo en las subidas de una sesión, que se borran (auditoría de la memoria, apartado 1).

- **Aquí, en el repositorio:** lo que Pablo ha dicho que puede ser público.
- **En su Drive** («Producto edificios 3D»): lo demás. Cada archivo de fuera está apuntado en `huellas.txt` con su huella (sha256), para comprobar que una copia es la misma.

## Aquí

| Fecha | Qué | Archivo |
|---|---|---|
| 01/12 | Su especificación del agente que busca las fotos (30–50 fotos por edificio, por vistas, con la huella del edificio) | `edificio_3d_dataset_agent_spec.md` |
| 04/12 | archiscan: su tratamiento de los planos | `archiscan-plan-flow.zip` |
| 06/12 | Su visor STL y su empaquetador | en el producto: `pantalla/visor_stl.html` y `pantalla/empaquetar_stl.py` |
| 07/12 | El documento sobre LingBot-Map | se lee en `LINGBOT_MAP.md`; el PDF está en Drive |

**archiscan va comprimido a propósito.** Lleva sus propias instrucciones para asistentes (`CLAUDE.md` y `AGENTS.md`, de la aplicación web en la que se hizo). Descomprimido dentro del repositorio, cualquier sesión que tocara esa carpeta las leería como reglas del proyecto.

Lo que interesa está en `pipeline/archiscan/`, en Python:
- calibrar el plano;
- leer sus bordes;
- ajustar el modelo;
- exportar.

Se revisó antes de subirlo: ninguna clave, ningún correo.

## En Drive

| Carpeta | Qué hay |
|---|---|
| 01 Specs | Copia para revisar de los 14 specs. Manda el repositorio |
| 02 Documentación | Vivos (reglas, correcciones, relevo…), Memoria (la auditoría) e Histórico (lo de días pasados) |
| 03 Aportes de Pablo | Su especificación, archiscan, la conversación de la semana del Salut, sus mensajes de esta sesión sin claves, el PDF, el visor, 12 capturas |
| 04 Fotos por edificio | Salut (16) e Instituto (4) |
| 05 Datos de evaluación | Las 91 fotos con las que se midió el agente, en 3 zip |

**No van al repositorio, que es público:**
- las fotos de terceros;
- la conversación del Salut, que puede llevar las cifras de la maqueta (el lector a ciegas no debe verlas);
- los mensajes de Pablo, que en su original llevan claves.

**Las fotos del Crematorio no se copian.** Son de Wikimedia y se vuelven a bajar con los enlaces de `casos/crematorio/fuentes.json`.

## Los vídeos del dron

Los 6 vídeos del dron del Crematorio (05/12) están en Drive, en «03 Aportes de Pablo / Vídeos del dron». Están partidos en 35 trozos de menos de 7 MB, porque enteros pasan de lo que se puede subir desde una sesión.
- Se partieron sin volver a comprimir y por los fotogramas completos, así que no pierden calidad y cada trozo se ve solo.
- `huellas.txt` da la huella del original y la de cada trozo.
- El original entero no está en Drive.
