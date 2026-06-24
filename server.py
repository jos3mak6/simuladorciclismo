#!/usr/bin/env python3
"""
server.py
=========
Servidor web del Simulador Histórico de Ciclismo. Sirve una aplicación web
de una sola página y una pequeña API JSON que ejecuta el motor de simulación
del paquete `ciclismo`.

No requiere dependencias externas: usa solo la biblioteca estándar de Python.

Uso:
    python server.py                 # arranca en http://localhost:8000 y abre el navegador
    python server.py --port 9000     # otro puerto
    python server.py --no-abrir      # no abrir el navegador automáticamente
"""

from __future__ import annotations
import json
import os
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ciclismo import BaseDatos, rutas, replay, monte_carlo
from ciclismo.fisiologia import calcular_cp_wprime

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, "web")

_ROL = {
    "ESCALADOR_PURO": "Escalador",
    "ATACANTE": "Atacante",
    "CONTRARRELOJISTA": "Contrarrelojista",
    "SPRINTER": "Sprinter",
    "CLASICOMANO": "Clásico",
    "CONSERVADOR": "Rouleur",
}

_MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}

# Base de datos compartida (con candado: SQLite y el motor se serializan)
_DB = BaseDatos(check_same_thread=False)
_DB.sembrar_si_vacia()
_LOCK = threading.RLock()


def _corredores_payload():
    out = []
    with _LOCK:
        corredores = _DB.todos()
    for c in corredores:
        cp, _ = calcular_cp_wprime(c)
        out.append({
            "nombre": c.nombre, "nac": c.nacionalidad, "anio": c.anio_mejor,
            "personalidad": c.personalidad.name,
            "rol": _ROL.get(c.personalidad.name, "—"),
            "peso": c.peso_kg, "altura": c.altura_cm,
            "ftp": c.potencia.ftp, "cp": round(cp),
            "cp_kg": round(cp / c.masa_total_kg, 2),
            "vo2max": round(c.vo2max, 1),
            "nota": getattr(c, "nota", ""),
        })
    return out


def _rutas_payload():
    out = []
    for clave, r in rutas.biblioteca().items():
        xs, ys = replay._perfil_xy(r)
        perfil = [[round(x, 3), round(y, 1)] for x, y in zip(xs, ys)]
        segs, x = [], 0.0
        for s in r.segmentos:
            x0 = x; x += s.longitud_km
            segs.append({"x0": round(x0, 3), "x1": round(x, 3),
                         "pend": round(s.pendiente, 4), "pave": bool(s.pave)})
        out.append({
            "clave": clave, "nombre": r.nombre, "tipo": r.tipo.name,
            "distancia_km": round(r.distancia_km, 1),
            "desnivel_m": round(r.desnivel_positivo_m),
            "pendiente_media": round(r.pendiente_media * 100, 1),
            "descripcion": getattr(r, "descripcion", ""),
            "viento": r.viento_ms, "temp": r.temperatura_c,
            "perfil": perfil, "segmentos": segs,
        })
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "CiclismoWeb/1.0"

    def log_message(self, *a):
        pass  # silencio en consola

    # ---------- utilidades ----------
    def _json(self, obj, code=200):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _error(self, msg, code=400):
        self._json({"error": msg}, code)

    def _estatico(self, ruta_rel):
        if ruta_rel in ("", "/"):
            ruta_rel = "index.html"
        ruta_rel = ruta_rel.lstrip("/")
        destino = os.path.normpath(os.path.join(WEB, ruta_rel))
        if not destino.startswith(WEB) or not os.path.isfile(destino):
            self._error("No encontrado", 404); return
        ext = os.path.splitext(destino)[1]
        with open(destino, "rb") as f:
            cuerpo = f.read()
        self.send_response(200)
        self.send_header("Content-Type", _MIME.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer_json(self):
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def _resolver_corredores(self, nombres):
        with _LOCK:
            disponibles = {n: n for n in _DB.nombres()}
            return [_DB.obtener(n) for n in nombres if n in disponibles]

    # ---------- GET ----------
    def do_GET(self):
        ruta = self.path.split("?", 1)[0]
        if ruta == "/api/corredores":
            self._json({"corredores": _corredores_payload()})
        elif ruta == "/api/rutas":
            self._json({"rutas": _rutas_payload()})
        else:
            self._estatico(ruta)

    # ---------- POST ----------
    def do_POST(self):
        ruta = self.path.split("?", 1)[0]
        try:
            datos = self._leer_json()
        except Exception:
            self._error("JSON inválido"); return

        if ruta == "/api/simular":
            self._simular(datos)
        elif ruta == "/api/montecarlo":
            self._montecarlo(datos)
        else:
            self._error("Ruta desconocida", 404)

    def _simular(self, datos):
        nombres = datos.get("corredores", [])
        clave = datos.get("ruta", "")
        semilla = datos.get("semilla", None)
        biblio = rutas.biblioteca()
        if clave not in biblio:
            self._error(f"Recorrido «{clave}» desconocido"); return
        corr = self._resolver_corredores(nombres)
        if len(corr) < 2:
            self._error("Elige al menos 2 corredores"); return
        with _LOCK:
            rep = replay.datos_replay(corr, biblio[clave], semilla=semilla)
        self._json(rep)

    def _montecarlo(self, datos):
        nombres = datos.get("corredores", [])
        clave = datos.get("ruta", "")
        n = int(datos.get("n", 50))
        n = max(10, min(400, n))   # acotado para no bloquear demasiado
        biblio = rutas.biblioteca()
        if clave not in biblio:
            self._error(f"Recorrido «{clave}» desconocido"); return
        corr = self._resolver_corredores(nombres)
        if len(corr) < 2:
            self._error("Elige al menos 2 corredores"); return
        with _LOCK:
            stats = monte_carlo(corr, biblio[clave], n=n)
        self._json({"ruta": biblio[clave].nombre, "n": n, "stats": [
            {"nombre": e.nombre, "prob_victoria": round(e.prob_victoria, 1),
             "prob_podio": round(e.prob_podio, 1),
             "posicion_media": round(e.posicion_media, 2)}
            for e in stats]})


def main(argv):
    # En un hosting como Render, la plataforma fija el puerto en la variable
    # de entorno PORT y el proceso debe escuchar en 0.0.0.0. En local usamos
    # 127.0.0.1 y abrimos el navegador automáticamente.
    en_servidor = "PORT" in os.environ
    port = int(os.environ.get("PORT", 8000))
    host = "0.0.0.0" if en_servidor else "127.0.0.1"
    abrir = not en_servidor
    it = iter(argv)
    for a in it:
        if a in ("--port", "-p"):
            port = int(next(it, port))
        elif a in ("--host",):
            host = next(it, host)
        elif a == "--no-abrir":
            abrir = False

    srv = ThreadingHTTPServer((host, port), Handler)
    url = f"http://localhost:{port}/"
    print("🚴  Simulador Histórico de Ciclismo — servidor web")
    print(f"    Escuchando en {host}:{port}")
    if not en_servidor:
        print(f"    Abre en tu navegador:  {url}")
    print("    (Ctrl+C para detener)")
    if abrir:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n    Servidor detenido. ¡Hasta la próxima! 🏁")
    finally:
        srv.server_close()
        _DB.cerrar()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
