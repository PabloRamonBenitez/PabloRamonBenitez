"""Recoger lo que se escribe en la pantalla (la base de datos del artefacto, colección «medidas») y dejarlo en los archivos del proyecto,
donde la vuelta siguiente lo lee: una medida de Google Earth va a `google_earth.json`; un «aquí no se puede», a `no_se_puede.json`. Cada
fila se recoge una sola vez (se apunta su id). Lo que va al tablero es factor × lo medido: de lado a lado se mide el ancho entero y el
tablero guarda la mitad (proceso/proyecto.py, pasos_google_earth).

Uso (desde producto/): python -m pantalla.recoger FILAS.json casos/   (FILAS.json: la lista de filas leída de la base de datos, cada una con
su "id" y lo que guardó la pantalla: edificio, paso, pieza, variable, factor, medido, margen_medido, nota, tipo, motivo, creada).
Escribe en cada proyecto y dice qué filas ha recogido, para marcarlas como recogidas en la pantalla."""
import json, os, sys


def _lee(f, vacio):
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else vacio


def _num(x):
    try: return float(str(x).replace(",", "."))
    except (TypeError, ValueError): return None


def recoger(filas, raiz_casos, quien="Pablo, en la pantalla"):
    """Devuelve {edificio: [ids recogidos]} y los motivos de lo que no se ha podido recoger."""
    hechas, malas = {}, []
    for f in sorted(filas, key=lambda r: r.get("creada") or 0):
        ed, fid = f.get("edificio"), f.get("id")
        carpeta = os.path.join(raiz_casos, str(ed or ""))
        if not ed or not fid or not os.path.isdir(carpeta) or os.path.basename(os.path.normpath(carpeta)) != ed: malas.append((fid, "no dice de qué edificio es, o ese edificio no existe")); continue
        if f.get("recogida"): continue
        if f.get("tipo") == "no_se_puede":
            ruta = os.path.join(carpeta, "no_se_puede.json"); N = _lee(ruta, dict(formato=1, respuestas=[]))
            if any(r.get("fila") == fid for r in N.get("respuestas", [])): continue
            N.setdefault("respuestas", []).append(dict(fuente="google_earth", pieza=f.get("pieza"), variables=[f.get("variable")] if f.get("variable") else [], herramienta="medir_en_google_earth",
                                                       motivo=(f.get("motivo") or "no se puede medir en Google Earth").strip(), fila=fid, quien=quien))
            json.dump(N, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        else:
            v, m, k = _num(f.get("medido")), _num(f.get("margen_medido")), _num(f.get("factor")) or 1.0
            if v is None or v <= 0 or not f.get("pieza") or not f.get("variable"): malas.append((fid, "la medida no es un número positivo, o no dice de qué pieza y qué medida es")); continue
            m = m if m is not None and m >= 0 else 0.5
            ruta = os.path.join(carpeta, "google_earth.json"); G = _lee(ruta, dict(formato=1, quien=quien, medidas=[]))
            if any(r.get("fila") == fid for r in G.get("medidas", [])): continue
            G.setdefault("medidas", []).append(dict(pieza=f["pieza"], variable=f["variable"], valor=round(k * v, 3), margen=round(k * m, 3),
                                                    como=(f.get("nota") or f"medido en la pantalla: {v:g} m ± {m:g}" + (f" (el tablero guarda {k:g} × lo medido)" if k != 1 else "")).strip(), fila=fid))
            json.dump(G, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        hechas.setdefault(ed, []).append(fid)
    return hechas, malas


if __name__ == "__main__":
    filas = json.load(open(sys.argv[1], encoding="utf-8")); filas = filas.get("docs") or filas.get("filas") or filas if isinstance(filas, dict) else filas
    hechas, malas = recoger(filas, sys.argv[2])
    for ed, ids in hechas.items(): print(f"{ed}: {len(ids)} recogidas: {', '.join(ids)}")
    for fid, motivo in malas: print(f"  NO {fid}: {motivo}")
