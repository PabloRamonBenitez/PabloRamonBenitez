"""La pantalla de un proyecto de fotos (curador/proyecto.py): escribir el sitio y el nombre, ver lo que busca y propone el agente, subir
fotos propias, aceptar o quitar cada una y hacer la carpeta con las mejores.
Uso (desde producto/): python -m pantalla.proyecto [--puerto 8765] [--carpeta DIR]   y abrir http://localhost:8765
Las fotos viven en la carpeta del proyecto, fuera del repositorio (por defecto ~/edificios/<nombre>)."""
import json, mimetypes, os, sys, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
from curador import proyecto as PR

ESTADO = dict(carpeta=None)


class Pantalla(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _json(self, x, codigo=200):
        b = json.dumps(x, ensure_ascii=False).encode(); self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def _cuerpo(self):
        n = int(self.headers.get("Content-Length") or 0); return self.rfile.read(n) if n else b""

    def _proyecto(self):
        c = ESTADO["carpeta"]
        if not c: return None
        P = PR.leer(c); return dict(P, resumen=PR.resumen(P), registro=PR.registro_de_la_busqueda(c), carpeta=c,
                                    fotos=[dict(f, archivo=None, ver=f"/foto/{f['id']}") for f in P["fotos"]])

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ("/", "/index.html"):
            b = open(os.path.join(AQUI, "proyecto.html"), "rb").read(); self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        if u.path == "/api/proyecto": return self._json(self._proyecto() or {})
        if u.path.startswith("/foto/") and ESTADO["carpeta"]:
            ident = urllib.parse.unquote(u.path[6:]); P = PR.leer(ESTADO["carpeta"])
            f = next((x for x in P["fotos"] if x["id"] == ident), None)
            if f and f.get("archivo") and os.path.exists(f["archivo"]):
                b = open(f["archivo"], "rb").read(); self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(f["archivo"])[0] or "image/jpeg"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        self._json(dict(error="no existe"), 404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path == "/api/crear":
                d = json.loads(self._cuerpo() or b"{}"); ESTADO["carpeta"] = PR.crear(d.get("nombre", ""), d.get("sitio", ""), d.get("carpeta") or None)
                if d.get("buscar", True): PR.buscar_en_segundo_plano(ESTADO["carpeta"])
                return self._json(self._proyecto())
            if not ESTADO["carpeta"]: return self._json(dict(error="primero escribe el sitio y el nombre del edificio"), 400)
            if u.path == "/api/subir":
                PR.subir(ESTADO["carpeta"], urllib.parse.unquote(self.headers.get("X-Nombre", "foto.jpg")), self._cuerpo()); return self._json(self._proyecto())
            if u.path == "/api/decidir":
                d = json.loads(self._cuerpo()); PR.decidir(ESTADO["carpeta"], d["id"], d.get("decision")); return self._json(self._proyecto())
            if u.path == "/api/aceptar_propuestas": PR.aceptar_lo_propuesto(ESTADO["carpeta"]); return self._json(self._proyecto())
            if u.path == "/api/buscar": PR.buscar_en_segundo_plano(ESTADO["carpeta"]); return self._json(self._proyecto())
            if u.path == "/api/carpeta":
                F = PR.hacer_carpeta(ESTADO["carpeta"]); return self._json(dict(self._proyecto(), hecha=dict(fotos=len(F["imagenes"]), donde=os.path.join(ESTADO["carpeta"], "mejores"))))
        except (ValueError, KeyError) as e: return self._json(dict(error=str(e).strip("'\"")), 400)
        self._json(dict(error="no existe"), 404)


def servir(puerto=8765, carpeta=None):
    if carpeta and os.path.exists(os.path.join(carpeta, "proyecto.json")): ESTADO["carpeta"] = carpeta
    s = ThreadingHTTPServer(("127.0.0.1", puerto), Pantalla); print(f"Abre http://localhost:{puerto}"); s.serve_forever()


if __name__ == "__main__":
    a = sys.argv[1:]; opc = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    servir(int(opc("--puerto", 8765)), opc("--carpeta"))
