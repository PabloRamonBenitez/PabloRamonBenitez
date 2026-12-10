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

Todo está en [Producto edificios 3D](https://drive.google.com/drive/folders/1LqPwUWWf6Uu7goL9gmW3-x7hHbe3OdH5), la carpeta del Drive de Pablo.
- Los enlaces solo abren para Pablo: los archivos son privados aunque el repositorio sea público.
- Las copias de Drive son del 07/12 por la mañana: si no coinciden con el repositorio, manda el repositorio.
- El [LÉEME de Drive](https://docs.google.com/document/d/1j0zPflksHcKpw9xnqfHc_kXphyIxdycHeGoQliD30lM/edit) es de antes de subir los vídeos. Este es el que está al día.

### [01 Specs](https://drive.google.com/drive/folders/1Q1TdJwR66HwaMEmDar5Zz9elIqAkKOa3): copia para revisar

- [00 Índice de los specs (sus enlaces internos están rotos: usa los de aquí)](https://docs.google.com/document/d/1YyrMFH9SHP3BJnKcQ_Mllu-U_EsHgk4TLGBI9Sj3ros/edit)
- [A1 · Un solo camino, de punta a punta](https://docs.google.com/document/d/11AZLOk7P7byqCwMNV12c4XYBB7teKERczDozgaCIJ4E/edit)
- [A2 · El agente busca y clasifica para el método](https://docs.google.com/document/d/1t0mkHrdnGrwyIlWFuq4Ecv_vLl7ai6fjcU0W0LYYi0U/edit)
- [A3 · El algoritmo entrenado, dentro del camino](https://docs.google.com/document/d/1HXh_ZZXcZshgK8mYBkhR4_glwJKJiFS6cLYJfZKyX9o/edit)
- [A4 · Una sola manera de hacer cada cosa](https://docs.google.com/document/d/1AQs3o1fhonyAbFCkk8olw2sdBf97G-9dWDfnWwy7jnI/edit)
- [A5 · El mapa del producto, siempre al día](https://docs.google.com/document/d/1qqESsGPfa91XERCtXAcGxDUNcBDNszHypnKD8JxN5Es/edit)
- [M · La memoria del proyecto](https://docs.google.com/document/d/1rmnMWZpwcEkbBkdlEkF-vJoBZLS96DuEAGe9qOq6Ouw/edit)
- [E1 · La puerta no aprueba lo que no ha mirado](https://docs.google.com/document/d/1OuD_p56kSuRnry2m9aduJ9YIBVChEAkeRs6QSnUSg1k/edit)
- [E2 · La cámara por anillos, bien hecha](https://docs.google.com/document/d/1Z8Ib-lFss-eYGlM7isjhzt8IMawj2bs-KphfnjTtaDQ/edit)
- [E3 · Fotos estiradas y recortadas](https://docs.google.com/document/d/1wL-0ujS2g-lJNUht6IZ58zE5NzbJ-DpdHWws-_2NgjY/edit)
- [E4 · Cada medida a su profundidad](https://docs.google.com/document/d/1HSxkDBBswVCrtMEqj07Yws60ihYn-GI7ug21o7nMvR8/edit)
- [E5 · La foto contra el volumen, coherente](https://docs.google.com/document/d/12_rxmcJlNlRReCLOjg5elYyR5GSy9uaAzF9ux3WeCbw/edit)
- [E6 · Procedencia y supuestos con datos](https://docs.google.com/document/d/1KO9q0BDsKE2DV6Isx1cctE_Ae8q21dh9JdUH_DDGCHs/edit)
- [E7 · El examen mide el método](https://docs.google.com/document/d/13VHwncVLi3AUSGEP-5Lz7nLlex1kFAxMqK8hwSZvS48/edit)
- [E8 · Examen sintético](https://docs.google.com/document/d/19GUBEqc_ma2B5zh3ht0xVYbiWtnot-iBsne6fqkqfk0/edit)

### [02 Documentación](https://drive.google.com/drive/folders/1Vmqd4G0OfNUyeQlMfcDrCr-XJr9pvtkP)

**[Vivos](https://drive.google.com/drive/folders/1QYYg0JKfO0Qy_-CADkyRZq81DeYr1Jo0):**
- [ARQUITECTURA: cómo es el producto y cómo se hablan las piezas](https://docs.google.com/document/d/1njCmbIvy5MKUzCHDhrn3RviHRT-YL3FdpoUeSl9pn4s/edit)
- [CLAUDE.md: las reglas que mandan](https://docs.google.com/document/d/1NkFOyQqN1sFK5y_27sqx57Kop0ScmuKD5FvOe1gi7Y8/edit)
- [Correcciones de Pablo (82, y cuáles tienen comprobación)](https://docs.google.com/document/d/1MF7vkMT1fj01LgQgF4WeINNU4JlPbeMDVyH2F8OksUQ/edit)
- [RELEVO (desfasado: solo vale su apartado 2)](https://docs.google.com/document/d/116UKN9ZYcvuH_wCIrTagYzwUO3A_Y39E8imF-zV-7oA/edit)
- [Documentación del producto (desfasado)](https://docs.google.com/document/d/1erZrqecrbIsVPdyVv_baQfPIhX6TcA9MmfyTFc4QM7E/edit)
- [LEEME del producto (desfasado)](https://docs.google.com/document/d/1bQAHaQLjWQwNeyhdtAXIFwO4AcCDCTv2HXA5HIfi9gA/edit)

**[Memoria](https://drive.google.com/drive/folders/166LUlum1qSf6N2o6xYxA6raXCElhzrq5):** [la auditoría de la memoria](https://docs.google.com/document/d/1LMZvfQT0GkV00jF4YzlZNMBYqg24zz-5O_EH4CfYnuQ/edit).

**[Histórico](https://drive.google.com/drive/folders/11U-SiEO61-60aShNVKOfts6J90AXdCSv)** (por fecha):
- [29/11 · MVP con IA: el encargo](https://docs.google.com/document/d/1dgcSEvvURaSpltEhX9sh5HzHuVigXK8thIpDBvA-n_Y/edit)
- [30/11 · Tabla automático frente a manual](https://docs.google.com/document/d/1AhjHyygczfOApK09t6ne6VU4h_5AugWHAyav5XNCcOI/edit)
- [01/12 · Definición del producto](https://docs.google.com/document/d/1KVamsYS3mHgejJT8xb8ElO3zOsCJD6oTLc6Rvsyy__U/edit)
- [01/12 · Especificación del agente (versión del repositorio)](https://docs.google.com/document/d/1YYB_992EfMvY6DLBrBo-Yo_GdfGKP7QWpkSA0ZxMH8E/edit)
- [01/12 · Encargo a Fable](https://docs.google.com/document/d/1y__7z-Qsxi-prSEkjNbYhb6IWGXwftQTi5tH0FVyrGw/edit)
- [01/12 · LEEME para Fable](https://docs.google.com/document/d/1U1UWtBdpf0gogVF8qBoaH53wi1NZPlhVqcGtSGf4zaY/edit)
- [01/12 · Informe](https://docs.google.com/document/d/1XAPcq6adbjaHjJnrdw-L4XmP1cQOleLMCh1Vatz0_Qk/edit)
- [01/12 · Investigación de la conversación](https://docs.google.com/document/d/1tKQJUQ6jubBOV5Q3T_aElxSQ9YI1HO4C5xZvdaDnmaI/edit)
- [01/12 · Proceso del buscaminas](https://docs.google.com/document/d/1k9j2al-J3bMaFo4rd9LW57Avy_Tq-a1jPAX7YRiXBDM/edit)
- [01/12 · Interfaz del buscaminas](https://docs.google.com/document/d/1krKx2A4OTswi2FWhIJ7o3KxZMfmI4OKOXhXiDvYALQg/edit)
- [01/12 · Spec de la lectura completa](https://docs.google.com/document/d/1dU-omJPbVy_4jvGh4uPemmcgQG5xRvJdXOyMAO34Oq0/edit)
- [01/12 · Hoja de ruta (ROADMAP)](https://docs.google.com/document/d/1GTE145-Hxy4atgO8zTqoKXdJdH_WE2dfjJMBOBRh8Tw/edit)
- [01/12 · Revisión](https://docs.google.com/document/d/1BM21xuvuSgb8MyoGaaDVPZCT_ARv6w97JkngfnRT4d0/edit)
- [01/12 · Mapa del producto (página)](https://drive.google.com/file/d/17X4lo1P09WOTfi5z7V_eAUdcS052Hqjl/view)
- [04/12 · Mapa del producto (página)](https://drive.google.com/file/d/1pgs67hRzxLF4a7SvkfIfw0rb8Ism0tnH/view)
- [04/12 · Spec de la fusión de fuentes](https://docs.google.com/document/d/12Ps8x-WlLIXCRnS511K9lV6EPLs3Naz-jCexlaIAuYM/edit)
- [04/12 · Problema planteado a un modelo externo](https://docs.google.com/document/d/18mmxL0-oSHkK-G-DswszZkKXNrkvx1W9n7dcdlNtVdo/edit)
- [05/12 · Auditoría 1](https://docs.google.com/document/d/1MQVvnq1x8JRn0tSPlNRYaxMrssrZjtY-4hyGAQv_qEY/edit)
- [05/12 · Auditoría 2](https://docs.google.com/document/d/1kiZEFDNTEZ5Xu8Hz-3KrgS9e06WFg7njgEc1ebBVb0s/edit)
- [05/12 · Auditoría 3](https://docs.google.com/document/d/1R0wdTSzhUKrD04evy01Uy9se8LNzVTDXh45FigMqcHw/edit)
- [05/12 · Auditoría 4](https://docs.google.com/document/d/1X-c1_f3zlAN1gprNhwY7KIhBS2dgwoOXDldA7cRqRNM/edit)
- [05/12 · Mapa del producto (página)](https://drive.google.com/file/d/1Iw6gKHPO56I1GDWCZO25mZ1SxyACpUMN/view)
- [05/12 · Diseño: piezas giradas y plantas de polígono](https://docs.google.com/document/d/1YVIvFoIhXk-7EyzXaDDdc8k4ZLkGjxU_MXuOF8RdRpg/edit)
- [06/12 · Encargo de la revisión completa](https://docs.google.com/document/d/1suHECKh8Bvupj6RNdEfCyqfD45Ar74p5kOwtfkYPn-A/edit)
- [06/12 · Auditoría 5](https://docs.google.com/document/d/1yAEZtDWiaYAfQznm2ryNekDADhMKFUSaMgLi9FkQH5Y/edit)
- [06/12 · Cola de trabajo](https://docs.google.com/document/d/12IPhRvrWv9TpAYUUs0QRP4mdmme4RkxndkKorVPQFNc/edit)
- [06/12 · Estado y hoja de ruta](https://docs.google.com/document/d/1mAGGsBkYgoL479DVDrA3rUl52-c6KtdpgChVt6v-vQQ/edit)
- [06/12 · Mapa del producto (página)](https://drive.google.com/file/d/1ogYudj68_6m57L65PDnU-NuS3XtWaGB6/view)
- [06/12 · Diagrama de la arquitectura (imagen)](https://drive.google.com/file/d/1-ee2UrpEpMiq0p5mxwnJz_GvMdCIcB6o/view)

### [03 Aportes de Pablo](https://drive.google.com/drive/folders/1_PQpyvFBLWtleSA3KdQ39WPotkg00DjG)

- [01/12 · Tu especificación del agente](https://docs.google.com/document/d/1FIqOYMAUkXjIcflsL5GreiMjs5jTFRwUp57rPYGwNIw/edit)
- [01/12 · La conversación completa de la semana del Salut](https://drive.google.com/file/d/1xkWFQuSW6z2ekgNbtEts04CwctVbvgfu/view)
- [04/12 · archiscan, tu tratamiento de los planos (zip)](https://drive.google.com/file/d/1L5EAPr33_syPsiGWtT1Ap0nfRpV4FDrB/view)
- [06/12 · Tu visor STL](https://drive.google.com/file/d/1lYCECq4q8qzUkdBTMtcEqdFG6PAI2oKF/view)
- [06/12 · Tu empaquetador STL](https://drive.google.com/file/d/19_R-XNWqbaaZbXsBe44JfqQTX-KQW8w1/view)
- [07/12 · El PDF de LingBot-Map](https://drive.google.com/file/d/1hKAdkDWJ-s7GXOAnFur5L_DQt2AFk1lN/view)
- [07/12 · LingBot-Map: ¿nos sirve? (la lectura del PDF)](https://docs.google.com/document/d/1F9KQ7DcpTWbpcB1lvOpYdNcSc6tRb4d-RlRYrtoXLjU/edit)
- [07/12 · Tus mensajes de esta sesión, sin claves](https://docs.google.com/document/d/1rsN6Ze6IeaNCBn5wAGR6Dl_Z9XcpuNCX_sfEV3nVzw8/edit)
- [Capturas que has mandado](https://drive.google.com/drive/folders/10as4Ut-4pNYM8z0LE8IkPERBuevbBxde): [04/12 21.46 (1)](https://drive.google.com/file/d/1DXzP1g8nJRIAYc7UQhuQAv6HgjSEbr3X/view) · [04/12 21.46 (2)](https://drive.google.com/file/d/1vfdUwp48GqM9cYBcxuFyCC988kpdnDPE/view) · [04/12 21.46 (3)](https://drive.google.com/file/d/1L659_yQWwS-trp64GTKt85a62wHqf-rD/view) · [04/12 22.06](https://drive.google.com/file/d/1Aw5JrLMUmhgzEMvAEDnGF91idP4j7MRY/view) · [05/12 11.09](https://drive.google.com/file/d/1KzyOkV3Zg6TzfrDhD3DycN8J3a0pA3gC/view) · [05/12 15.29](https://drive.google.com/file/d/1f2lU7HZ2slTkZrlV7ta-D3RU-mT3zKgw/view) · [06/12 06.57 (1)](https://drive.google.com/file/d/1Oiu8K9nkQbgSbl97zSaaMLR-jXB-Cv1O/view) · [06/12 06.57 (2)](https://drive.google.com/file/d/1l21GiQKvD6EcM4yA5JMvBwB8MZFCyW5T/view) · [06/12 06.57 (3)](https://drive.google.com/file/d/1eBdg1MTMeDhQ6muy7hXMwEC2XUkKuo_F/view) · [06/12 22.19](https://drive.google.com/file/d/16EPo7hRmK2noO7p_ttZDz7gPXWovi5qM/view) · [06/12 22.47](https://drive.google.com/file/d/1xrLApRmmR50Tbm6y7UqyTP0fBq_jp5gn/view) · [07/12 06.07](https://drive.google.com/file/d/12jpo7o2t8_yQXQvWFaHLqDkHFq4EPx3W/view)
- [Vídeos del dron del Crematorio](https://drive.google.com/drive/folders/16JI-pT9WU6NIq_tc4_WQrRNxkVrGDpbo), cada uno en trozos que se ven solos:
  - dron 02: [1](https://drive.google.com/file/d/1Nubm3k2rPfnvq1W6jRBMGtptIKRyTEIp/view) · [2](https://drive.google.com/file/d/1yD0wkQ5BJNseqVKyrhrRDKDq7Xup3u5S/view) · [3](https://drive.google.com/file/d/19sFws28kNBTKLGJqUIf8Knt0PzKDcFXA/view) · [4](https://drive.google.com/file/d/1hdm68chXU006naeCsACC2EpzyuKdz4e5/view) · [5](https://drive.google.com/file/d/1nbEm5SYS8qgrHMQojGnE1Ygc4enMqL3I/view) · [6](https://drive.google.com/file/d/1YIysq7pLMeBLbBbZfRa8TMclxHz9a2pC/view) · [7](https://drive.google.com/file/d/14not295BymQOJen_2EbD1i8_49ydnDuS/view) · [8](https://drive.google.com/file/d/1LJW_69XJcAEPNAVOR-xoukDL2wdyKSeJ/view)
  - dron 04: [1](https://drive.google.com/file/d/178OmUzsRdC1OppZYBsq1X6mRwjcF-aqQ/view) · [2](https://drive.google.com/file/d/1ZXkhfutL5HkXrWJqR0HVTP_NTMC_y9Ap/view) · [3](https://drive.google.com/file/d/1UATIe_J6PwfBlCSVnbQkPLBunnmSvkfY/view) · [4](https://drive.google.com/file/d/11NcpsLKtBuZBpJ-m_ux_WyhxjCkziR1p/view) · [5](https://drive.google.com/file/d/1hz0tY9c1Juq-tyIwPMDMGW0cnFQwYwKI/view) · [6](https://drive.google.com/file/d/1V8w1BRIiz0EZRHoCs4i4YqyeyOzzmZeO/view)
  - dron 05: [1](https://drive.google.com/file/d/1ZVyUTOHt1r2aomJnWSqfaz9Cvrw-yRe4/view) · [2](https://drive.google.com/file/d/1PHic1lNDhBkQtrtR6SVlTCwKdpCVtnM_/view) · [3](https://drive.google.com/file/d/1nV_DUAhuwUXtBYrEsNZlmvDK2aVMf3Ic/view) · [4](https://drive.google.com/file/d/1Mb7Zrz60meNKuSqiPIp6LHReRRdZeGd4/view) · [5](https://drive.google.com/file/d/1gZN6668NxTbBXdXVSqs5eVBr5oSOoj51/view)
  - dron 06: [1](https://drive.google.com/file/d/1WAFRroE3WGh1zEXZlpFcwsmD8Kzv1jIz/view) · [2](https://drive.google.com/file/d/1mSAD0kI4hj2nFaZYoKKu4heqlju56L41/view) · [3](https://drive.google.com/file/d/1VehuT9qPWKeTvdsqizD85o9TAXz0Pyc4/view) · [4](https://drive.google.com/file/d/1QOP_iVEFNuWTCaKcakRp1T0Y6TKTpvPR/view) · [5](https://drive.google.com/file/d/1i1IrhA1KTjWZxtwsJJ_lNvBY5bDA1_VY/view) · [6](https://drive.google.com/file/d/1froqs6hA8RoWgp930W5mWNRHwHZYSaPF/view)
  - dron 07: [1](https://drive.google.com/file/d/17bBooh_49E6CiiGZBGHPHWuuXpjwoNpR/view) · [2](https://drive.google.com/file/d/1mn8eQCroT3j3CmzXUPMjFddyPSvHwqyb/view) · [3](https://drive.google.com/file/d/1nHU6siW7rH3VkgzN5IFmLxPxFgDlsVTH/view) · [4](https://drive.google.com/file/d/1SSmie-NjwF9kCLnWzRN7mlxZeISxgDKH/view) · [5](https://drive.google.com/file/d/1rmuBB0Y2nQ3S0aupTiT59ePz-aZThh4s/view)
  - dron 08: [1](https://drive.google.com/file/d/19viSVj5XwhMYjYV753RKObjOTBgs55kG/view) · [2](https://drive.google.com/file/d/1E9FoFgb1wQBYNAt5OIB6APftWoqtvA6E/view) · [3](https://drive.google.com/file/d/1BZOCE5zE9lDUeDw_OnmJHXeUE9QpG3dI/view) · [4](https://drive.google.com/file/d/1wUvy9te2plXYCt1hhHaLI6M9n6HeOCxR/view) · [5](https://drive.google.com/file/d/10VI2TJc3dZ1Ccyyg3clFLwgfdY2osQTZ/view)

### [04 Fotos por edificio](https://drive.google.com/drive/folders/1hmcjqfCoJU8IW8MBEMY9hwzhi2dyUE35)

- [Salut](https://drive.google.com/drive/folders/11UonN4v-cMYsqpbuLufy8_lQRLlHZ71H): [ALAMY](https://drive.google.com/file/d/1UE52PHPXjealz9QTbRXzhCN8Ft8kcD6c/view) · [F01](https://drive.google.com/file/d/1kgH4i8nYg7DomEeKLiGW9mMF4i70J3-E/view) · [F02](https://drive.google.com/file/d/1RMMVF0I0Lkks6F4com6I1KAJUzkpRkPV/view) · [F09](https://drive.google.com/file/d/1TwgVbgY1WCD-1VP54FlbdIEaWni65hB_/view) · [F14](https://drive.google.com/file/d/1PUTsymCwRPgIq5VWB5L2zT271182oK5Z/view) · [F15](https://drive.google.com/file/d/1Qqp_0jHSWrIhTJ3DuU8C9b07qNZN1muk/view) · [F18](https://drive.google.com/file/d/137HIx28GYH-frPJbZGDbMgq1bR-brL6k/view) · [F23](https://drive.google.com/file/d/1uCDv7vyiMf5oAag3mg7pR-MCUHOUsGPi/view) · [F47](https://drive.google.com/file/d/1fIvSduJsCufT0LrQU0yFTe9BDegFf8Ef/view) · [F50](https://drive.google.com/file/d/1trOhCzSGRsPTIOWkCpPdgMMf_RfYuuPO/view) · [F70](https://drive.google.com/file/d/1tn4OIX9yFJzXeJ40JSbIK7m5aQT1L6re/view) · [F71](https://drive.google.com/file/d/1iZtPfSS81W67TTVxETtLDXKLNug_ynwz/view) · [F72](https://drive.google.com/file/d/16QXQXBiCAqEaJtzOIVZs2clq2a4qg3tH/view) · [F73](https://drive.google.com/file/d/1A_YF87NtAeHl3OTRDm_Uinod_ZU1F3KR/view) · [F76](https://drive.google.com/file/d/128vD8yZ_ra-tPwpBqSLmO-n_B_i8s4pl/view) · [F78](https://drive.google.com/file/d/1ogoasxL3rm9EZNGlx16GLi2beV_gcUIE/view)
- [Instituto](https://drive.google.com/drive/folders/1tvcTlTpj2CU-zht_bzpV57Kbm7uEV0yP): [inst5](https://drive.google.com/file/d/1WUjZrxwqYJGEU6eoecpZjFKF6ht0SjbZ/view) · [inst10](https://drive.google.com/file/d/1BhKKQrJobiqFa6S_JNOiEkGP6YNbM3qH/view) · [la aérea de época](https://drive.google.com/file/d/18KNDxQk38EGu4O7PSZ_73_9GewQGaBzq/view) · [el alzado principal](https://drive.google.com/file/d/1QUqP7pME7Uh1dpWv8vmCBsTzypNxTwse/view)
- Crematorio: no se copian. Son de Wikimedia y se bajan otra vez con los enlaces de `casos/crematorio/fuentes.json`.

### [05 Datos de evaluación](https://drive.google.com/drive/folders/1z3LlPYKFhO5saqd3eniAKr4yVSlPiyGd)

Las 91 fotos del Crematorio con las que se midió el agente: [parte 1 de 3](https://drive.google.com/file/d/1IHJz28IyZ6DH5t8ZhSO1fDOdGuG2J3ET/view) · [parte 2 de 3](https://drive.google.com/file/d/1f5IthCOQL9OYhQjvMDhOX2Ryuc8_gT2L/view) · [parte 3 de 3](https://drive.google.com/file/d/1ryppFKH4diqvRK3LLoz9EmdRbJ27HI9j/view).

### Se pueden borrar

Están en Drive por error y repetidas. No se borran sin Pablo:
- [la copia del diagrama convertida en documento por error](https://docs.google.com/document/d/1QQ3hCTy3vZuhNDly44nqYdKxd6UOGEDdMxMJ-ajhQEI/edit)
- [un trozo suelto de una prueba anterior (dron 02)](https://drive.google.com/file/d/1BQBkPuFjlvU5UuJF_cJKoQVnfwv3saBt/view)
- [un trozo suelto de una prueba anterior (dron 04)](https://drive.google.com/file/d/1lydQ4_uzmlzwwT3Yv5DAKYcQDrrctLtF/view)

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
