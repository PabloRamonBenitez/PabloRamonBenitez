"""Fases 3.4 (opcional) y selección final: acimut por posición de cámara, rejilla 16 sectores × 3 bandas y muestreo
voraz con restricción de cobertura (sección 4, fase 3.4). Sin GPU no se estiman poses 3D: se usa la posición de cámara
cuando existe (Commons, PastVu) y la diversidad VPR para las fotos sin posición."""
from . import geo


def poses_3d(cands, b):
    """VGGT/MASt3R + GLOMAP si están instalados y hay GPU; si no, se registra que no se ejecutó."""
    try:
        import torch
        if not torch.cuda.is_available(): return "no ejecutado: sin GPU (sección 15)"
        import vggt  # noqa: F401
    except ImportError:
        return "no ejecutado: VGGT no instalado"
    return "pendiente: integración VGGT (hay GPU)"


def acimutes(cands, b):
    for c in cands:
        if c.cam_lat is not None and c.cam_lon is not None:
            d = geo.dist_m(b.centroid_lat, b.centroid_lon, c.cam_lat, c.cam_lon)
            if 8 < d < 2000:
                c.azimuth_deg = round(geo.bearing(b.centroid_lat, b.centroid_lon, c.cam_lat, c.cam_lon), 1); c.azimuth_source = f"posición de cámara ({c.source}, {d:.0f} m)"
            if c.elevation_band is None and d < 2000: pass
        elif c.heading_deg is not None:                       # PastVu da la dirección de la toma: la cámara está en sentido opuesto
            c.azimuth_deg = (c.heading_deg + 180) % 360; c.azimuth_source = "dirección de la toma (PastVu)"


def seleccionar(cands, objetivo=(30, 50)):
    vivos = [c for c in cands if not c.rejected and not c.auxiliary and c.local_path]
    elegidos, celdas = [], {}
    def celda(c): return (geo.sector(c.azimuth_deg) if c.azimuth_deg is not None else None, c.elevation_band)
    def puntos(c):
        k = celda(c); n = celdas.get(k, 0)
        gan = (1.5 if n == 0 else 0.2 / (1 + n)) if k[0] is not None else (0.6 if n < 4 else 0.05)
        banda = {"street": 0.0, "elevated_oblique": 0.4, "top_down": 0.6}.get(c.elevation_band, 0)
        return gan + banda + 0.8 * c.quality_score - 0.6 * c.occlusion_score + 0.3 * (c.is_target or 0)
    while vivos and len(elegidos) < objetivo[1]:
        c = max(vivos, key=puntos); vivos.remove(c); c.selected = True; elegidos.append(c); celdas[celda(c)] = celdas.get(celda(c), 0) + 1
    return elegidos


def cobertura(elegidos, b, objetivo=(30, 50)):
    con_az = [c for c in elegidos if c.azimuth_deg is not None]
    sec = sorted({geo.sector(c.azimuth_deg) for c in con_az})
    bandas = {k: sum(1 for c in elegidos if c.elevation_band == k) for k in ("street", "elevated_oblique", "top_down")}
    vacios = [s for s in range(16) if s not in sec]
    estado = "complete" if len(elegidos) >= objetivo[0] and len(sec) >= 13 and bandas["top_down"] > 0 else ("partial_archival" if b.building_status == "demolished" else "partial")
    return dict(selected_count=len(elegidos), completeness_status=estado, azimuth_bins_covered=f"{len(sec)}/16 (solo fotos con posición de cámara: {len(con_az)})",
                empty_sectors=vacios, empty_sector_streets={s: b.streets_by_sector.get(s, []) for s in vacios if b.streets_by_sector.get(s)},
                elevation_bands=bandas, regime_used=b.regime, poses_3d=None)
