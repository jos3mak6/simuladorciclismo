"""
replay.py
=========
Puente entre el motor de simulación y el reproductor web. Ejecuta una
carrera, empaqueta el "replay" (perfil del recorrido + trayectoria de cada
corredor segundo a segundo: posición, velocidad, potencia y W'bal) y lo
inyecta en una plantilla HTML autónoma que anima la carrera en el navegador.

El visor resultante es un único archivo .html sin dependencias externas:
se abre con doble clic o se puede subir a un hosting estático (Netlify, ...).
"""

from __future__ import annotations
import json
import os

from .modelos import Ciclista, Ruta
from .simulador import simular

# Paleta de colores estable para los maillots de los corredores
_PALETA = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4",
    "#f032e6", "#bfef45", "#fabed4", "#469990", "#dcbeff", "#9a6324",
    "#800000", "#aaffc3", "#808000", "#000075", "#a9a9a9", "#ffd8b1",
    "#00a86b", "#e6beff",
]

# Ruta de la plantilla del visor
_PLANTILLA = os.path.join(os.path.dirname(__file__), "assets", "visor.html")


def _perfil_xy(ruta: Ruta):
    """Perfil de altitud acumulada (km, m) a partir de los segmentos."""
    xs, ys, x, y = [0.0], [0.0], 0.0, 0.0
    for s in ruta.segmentos:
        x += s.longitud_km
        y += s.longitud_m * s.pendiente
        xs.append(x)
        ys.append(y)
    return xs, ys


def _iniciales(nombre: str) -> str:
    partes = [p for p in nombre.replace("-", " ").split() if p]
    if len(partes) >= 2:
        return (partes[0][0] + partes[-1][0]).upper()
    return nombre[:2].upper()


def datos_replay(corredores: list[Ciclista], ruta: Ruta,
                 semilla: int | None = None, dt: float = 1.0) -> dict:
    """Simula la carrera y devuelve un dict serializable con todo el replay."""
    res = simular(corredores, ruta, dt=dt, semilla=semilla, guardar_series=True)

    xs, ys = _perfil_xy(ruta)
    perfil = [[round(x, 4), round(y, 1)] for x, y in zip(xs, ys)]

    # segmentos con pendiente y pavé (para colorear la carretera por dureza)
    segmentos, x = [], 0.0
    for s in ruta.segmentos:
        x0 = x
        x += s.longitud_km
        segmentos.append({"x0": round(x0, 4), "x1": round(x, 4),
                          "pend": round(s.pendiente, 4), "pave": bool(s.pave)})

    # clasificación final indexada por nombre (posición y gap)
    clas = {rc.nombre: rc for rc in res.clasificacion}

    corredores_out = []
    for i, c in enumerate(corredores):
        e = res.estados[c.nombre]
        rc = clas[c.nombre]
        corredores_out.append({
            "nombre": c.nombre,
            "nac": c.nacionalidad,
            "anio": c.anio_mejor,
            "ini": _iniciales(c.nombre),
            "color": _PALETA[i % len(_PALETA)],
            "t": [round(v, 1) for v in e.serie_t],
            "pos_km": [round(v, 4) for v in e.serie_pos],
            "v": [round(v, 1) for v in e.serie_v],
            "pot": [round(v) for v in e.serie_pot],
            "wbal": [round(v, 3) for v in e.serie_wbal],
            "t_final": round(rc.tiempo_s, 2),
            "posicion": rc.posicion,
            "gap_s": round(rc.gap_s, 1),
            "pot_media": round(rc.pot_media),
            "ataques": rc.ataques,
        })

    duracion = max((c["t_final"] for c in corredores_out), default=0.0)

    return {
        "ruta": {
            "nombre": ruta.nombre,
            "tipo": ruta.tipo.name,
            "descripcion": getattr(ruta, "descripcion", ""),
            "distancia_km": round(ruta.distancia_km, 2),
            "desnivel_m": round(ruta.desnivel_positivo_m),
            "perfil": perfil,
            "segmentos": segmentos,
        },
        "duracion_s": round(duracion, 2),
        "corredores": corredores_out,
        "clasificacion": [
            {"pos": rc.posicion, "nombre": rc.nombre,
             "t": round(rc.tiempo_s, 2), "gap": round(rc.gap_s, 1)}
            for rc in res.clasificacion
        ],
    }


def exportar_html(datos: dict, salida: str = "data/replay.html") -> str:
    """Inyecta los datos del replay en la plantilla y escribe un HTML autónomo."""
    with open(_PLANTILLA, encoding="utf-8") as f:
        plantilla = f.read()
    payload = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    html = plantilla.replace("/*__DATOS__*/null", payload)
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    with open(salida, "w", encoding="utf-8") as f:
        f.write(html)
    return salida


def exportar_replay(corredores: list[Ciclista], ruta: Ruta,
                    salida: str = "data/replay.html",
                    semilla: int | None = None, dt: float = 1.0) -> str:
    """Atajo: simula la carrera y genera directamente el visor HTML."""
    datos = datos_replay(corredores, ruta, semilla=semilla, dt=dt)
    return exportar_html(datos, salida)
