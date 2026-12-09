"""Acceso HTTP con caché en disco (SHA-256 de la petición), reintentos y registro de fallos (sección 8, resiliencia)."""
import hashlib, json, os, time, requests
UA = "producto-curador/0.1 (investigacion patrimonial; buscador de documentacion de edificios)"
S = requests.Session(); S.headers.update({"User-Agent": UA})
import tempfile
CACHE = os.environ.get("CURADOR_CACHE") or os.path.join(tempfile.gettempdir(), "curador_cache_http")   # de paso; curar() la pone junto a su salida
FALLOS = []


def get(url, params=None, json_out=True, cache=True, timeout=45, intentos=6, method="GET", data=None, headers=None):
    key = hashlib.sha256(json.dumps([method, url, params, data], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    path = os.path.join(CACHE, key[:2], key)
    if cache and os.path.exists(path):
        raw = open(path, "rb").read(); return json.loads(raw) if json_out else raw
    err = None
    for i in range(intentos):
        try:
            r = S.request(method, url, params=params, data=data, timeout=timeout, headers=headers)
            if r.status_code in (429, 503):
                ra = r.headers.get("retry-after"); err = f"{r.status_code}"
                if ra and ra.isdigit() and int(ra) > 60: break
                time.sleep(min(60, max(int(ra) + 1 if ra and ra.isdigit() else 0, 3 * (i + 1)))); continue
            r.raise_for_status()
            if cache:
                os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "wb").write(r.content)
            return r.json() if json_out else r.content
        except (requests.RequestException, ValueError) as e:
            err = str(e)[:160]; time.sleep(1.5 * (i + 1))
    FALLOS.append((url.split("/")[2], err)); return None
