"""Utilidades geométricas: rumbos, sectores acimutales, bandas, distancia a polígono."""
import math

R = 6371008.8


def bearing(lat1, lon1, lat2, lon2):
    """Rumbo de (1) a (2) en grados, 0 = norte, sentido horario."""
    p1, p2 = math.radians(lat1), math.radians(lat2); dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2); y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def dist_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def angle_diff(a, b):
    return abs((a - b + 180) % 360 - 180)


def sector(az, n=16):
    return int(((az % 360) + 180 / n) // (360 / n)) % n


def to_local(lon, lat, lon0, lat0):
    return ((lon - lon0) * math.radians(1) * R * math.cos(math.radians(lat0)), (lat - lat0) * math.radians(1) * R)


def polygon_metrics(coords):
    """coords [[lon,lat],...] → centroide (lat, lon), radio máximo (m) y área (m²)."""
    lon0 = sum(c[0] for c in coords) / len(coords); lat0 = sum(c[1] for c in coords) / len(coords)
    xy = [to_local(c[0], c[1], lon0, lat0) for c in coords]
    A = 0.5 * sum(xy[i][0] * xy[i - 1][1] - xy[i - 1][0] * xy[i][1] for i in range(len(xy)))
    return (lat0, lon0), max(math.hypot(x, y) for x, y in xy), abs(A)
