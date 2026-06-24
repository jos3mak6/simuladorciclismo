"""
base_datos.py
=============
Persistencia de ciclistas en SQLite. Permite cargar/guardar la plantilla,
añadir corredores nuevos y consultarlos, sin acoplar el resto del motor a SQL.
"""

from __future__ import annotations
import sqlite3
import os
from .modelos import Ciclista, Atributos, PerfilPotencia, Personalidad
from .corredores_seed import crear_base_inicial

_ATTR_COLS = ["escalada", "contrarreloj", "sprint", "resistencia", "recuperacion",
              "aerodinamica", "aceleracion", "descenso", "tecnica", "colocacion",
              "inteligencia_tactica", "regularidad", "agresividad", "trabajo_equipo"]
_POT_COLS = ["p5s", "p1min", "p5min", "p20min", "ftp"]


class BaseDatos:
    def __init__(self, ruta: str = "data/ciclistas.db", check_same_thread: bool = True):
        self.ruta = ruta
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        self.con = sqlite3.connect(ruta, check_same_thread=check_same_thread)
        self.con.row_factory = sqlite3.Row
        self._crear_tabla()

    def _crear_tabla(self):
        cols = (["nombre TEXT PRIMARY KEY", "nacionalidad TEXT", "anio_mejor INTEGER",
                 "edad INTEGER", "altura_cm REAL", "peso_kg REAL", "personalidad TEXT",
                 "nota TEXT"]
                + [f"{c} INTEGER" for c in _ATTR_COLS]
                + [f"{c} REAL" for c in _POT_COLS])
        self.con.execute(f"CREATE TABLE IF NOT EXISTS ciclistas ({', '.join(cols)})")
        self.con.commit()

    def guardar(self, c: Ciclista):
        campos = (["nombre", "nacionalidad", "anio_mejor", "edad", "altura_cm",
                   "peso_kg", "personalidad", "nota"] + _ATTR_COLS + _POT_COLS)
        valores = [c.nombre, c.nacionalidad, c.anio_mejor, c.edad, c.altura_cm,
                   c.peso_kg, c.personalidad.value, c.nota]
        valores += [getattr(c.atributos, a) for a in _ATTR_COLS]
        valores += [getattr(c.potencia, p) for p in _POT_COLS]
        marks = ", ".join("?" * len(campos))
        self.con.execute(
            f"INSERT OR REPLACE INTO ciclistas ({', '.join(campos)}) VALUES ({marks})",
            valores)
        self.con.commit()

    def _fila_a_ciclista(self, r: sqlite3.Row) -> Ciclista:
        attrs = Atributos(*[r[a] for a in _ATTR_COLS])
        pot = PerfilPotencia(*[r[p] for p in _POT_COLS])
        return Ciclista(r["nombre"], r["nacionalidad"], r["anio_mejor"], r["edad"],
                        r["altura_cm"], r["peso_kg"], Personalidad(r["personalidad"]),
                        attrs, pot, r["nota"] or "")

    def obtener(self, nombre: str) -> Ciclista:
        r = self.con.execute("SELECT * FROM ciclistas WHERE nombre = ?", (nombre,)).fetchone()
        if not r:
            raise KeyError(f"Ciclista '{nombre}' no está en la base de datos.")
        return self._fila_a_ciclista(r)

    def todos(self) -> list[Ciclista]:
        rows = self.con.execute("SELECT * FROM ciclistas ORDER BY nombre").fetchall()
        return [self._fila_a_ciclista(r) for r in rows]

    def nombres(self) -> list[str]:
        return [r["nombre"] for r in
                self.con.execute("SELECT nombre FROM ciclistas ORDER BY nombre")]

    def sembrar_si_vacia(self):
        n = self.con.execute("SELECT COUNT(*) FROM ciclistas").fetchone()[0]
        if n == 0:
            for c in crear_base_inicial():
                self.guardar(c)
        return self

    def cerrar(self):
        self.con.close()
