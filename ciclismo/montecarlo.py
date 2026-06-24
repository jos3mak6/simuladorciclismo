"""
montecarlo.py
=============
Modo "¿Quién fue el mejor de la historia?". Ejecuta N simulaciones de la
misma carrera variando la forma del día y la aleatoriedad, y agrega:

  - victorias, podios y top-5 de cada corredor
  - tiempo medio y probabilidad de victoria

Se puede correr sobre una sola ruta o sobre un CALENDARIO de rutas
(p. ej. todos los monumentos + grandes puertos) para un ranking GOAT global.
"""

from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from .modelos import Ciclista, Ruta
from .simulador import simular


@dataclass
class EstadisticasCorredor:
    nombre: str
    simulaciones: int = 0
    victorias: int = 0
    podios: int = 0
    top5: int = 0
    suma_tiempo: float = 0.0
    suma_posicion: float = 0.0

    @property
    def prob_victoria(self) -> float:
        return 100.0 * self.victorias / self.simulaciones if self.simulaciones else 0.0

    @property
    def prob_podio(self) -> float:
        return 100.0 * self.podios / self.simulaciones if self.simulaciones else 0.0

    @property
    def tiempo_medio(self) -> float:
        return self.suma_tiempo / self.simulaciones if self.simulaciones else 0.0

    @property
    def posicion_media(self) -> float:
        return self.suma_posicion / self.simulaciones if self.simulaciones else 0.0


def monte_carlo(corredores: list[Ciclista], ruta: Ruta, n: int = 1000,
                dt: float = 1.0, progreso=None) -> list[EstadisticasCorredor]:
    """N simulaciones sobre una ruta. Devuelve estadísticas ordenadas."""
    acum = {c.nombre: EstadisticasCorredor(c.nombre) for c in corredores}
    for i in range(n):
        r = simular(corredores, ruta, dt=dt, semilla=i, guardar_series=False)
        for rc in r.clasificacion:
            e = acum[rc.nombre]
            e.simulaciones += 1
            e.suma_tiempo += rc.tiempo_s
            e.suma_posicion += rc.posicion
            if rc.posicion == 1:
                e.victorias += 1
            if rc.posicion <= 3:
                e.podios += 1
            if rc.posicion <= 5:
                e.top5 += 1
        if progreso and (i + 1) % max(1, n // 20) == 0:
            progreso(i + 1, n)
    return sorted(acum.values(), key=lambda e: e.victorias, reverse=True)


def ranking_goat(corredores: list[Ciclista], rutas: list[Ruta],
                 n_por_ruta: int = 200, dt: float = 1.0,
                 puntos_top10=(25, 20, 16, 13, 11, 10, 9, 8, 7, 6),
                 progreso=None) -> list[tuple[str, float, dict]]:
    """
    Ranking GOAT global sobre un calendario de rutas variadas.
    Cada corredor suma puntos por posición (estilo puntos de etapa) a lo
    largo de N simulaciones en cada ruta. Premia la VERSATILIDAD: quien
    rinde en montaña, crono, llano y clásicas escala el ranking.
    """
    puntos = defaultdict(float)
    detalle = defaultdict(lambda: defaultdict(float))  # nombre -> ruta -> victorias
    total = len(rutas) * n_por_ruta
    hecho = 0
    for ruta in rutas:
        for i in range(n_por_ruta):
            r = simular(corredores, ruta, dt=dt, semilla=i, guardar_series=False)
            for rc in r.clasificacion:
                if rc.posicion <= len(puntos_top10):
                    puntos[rc.nombre] += puntos_top10[rc.posicion - 1]
                if rc.posicion == 1:
                    detalle[rc.nombre][ruta.nombre] += 1
            hecho += 1
            if progreso and hecho % max(1, total // 30) == 0:
                progreso(hecho, total)
    orden = sorted(puntos.items(), key=lambda kv: kv[1], reverse=True)
    return [(nombre, pts, dict(detalle[nombre])) for nombre, pts in orden]
