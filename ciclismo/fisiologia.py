"""
fisiologia.py
=============
Modelo fisiológico del esfuerzo. Aquí vive la ciencia que hace creíble
todo lo demás: el modelo de Potencia Crítica (CP) y de capacidad
anaeróbica (W'), junto con el balance dinámico W'bal de Skiba (2012).

Conceptos
---------
- CP  (Critical Power): potencia teóricamente sostenible mucho tiempo.
       Aproxima al FTP. Por encima de CP "quemas cerillas".
- W'  (W-prime): reserva anaeróbica finita en julios. Se gasta al ir por
       encima de CP y se recarga (lentamente) al ir por debajo.
- W'bal: cuánto te queda de W' en cada instante de la carrera.

Referencias: Monod & Scherrer (1965), Skiba et al. (2012).
"""

from __future__ import annotations
import math
from .modelos import Ciclista


def calcular_cp_wprime(c: Ciclista) -> tuple[float, float]:
    """
    Deriva (CP, W') de un ciclista a partir de su perfil de potencia.

    CP se estima con el modelo de 2 parámetros usando los puntos más
    aeróbicos (5 y 20 min), que dan la mejor estimación de la asíntota:

        P = CP + W'/t   ->   con t1=300 s y t2=1200 s

    W' se recalcula desde el extremo corto (capacidad real de "cerillas"
    en un esfuerzo máximo de 1 min sobre CP), que es lo que de verdad
    importa para modelar ataques y sprints.
    """
    p = c.potencia
    # --- CP desde 5 y 20 min ---
    # P5 = CP + W'/300 ; P20 = CP + W'/1200
    # P5 - P20 = W'(1/300 - 1/1200) = W'/400  ->  W'_aer = 400*(P5-P20)
    w_aer = 400.0 * max(1.0, p.p5min - p.p20min)
    cp = p.p20min - w_aer / 1200.0
    cp = max(cp, p.ftp * 0.97)  # no dejar que baje del FTP declarado

    # --- W' "de carrera" desde el esfuerzo de 1 min sobre CP ---
    w_prime = max(8000.0, (p.p1min - cp) * 60.0)
    return cp, w_prime


def potencia_maxima_sostenible(c: Ciclista, segundos: float) -> float:
    """
    Potencia máxima que el ciclista puede sostener durante `segundos`,
    interpolando su perfil en escala logarítmica del tiempo.
    Útil para que la táctica fije objetivos de ritmo coherentes.
    """
    p = c.potencia
    anclas = [(5, p.p5s), (60, p.p1min), (300, p.p5min),
              (1200, p.p20min), (3600, p.ftp)]
    segundos = max(1.0, segundos)
    if segundos <= anclas[0][0]:
        return p.p5s
    if segundos >= anclas[-1][0]:
        # extrapola suave por debajo del FTP para esfuerzos muy largos
        return p.ftp * (1.0 - 0.04 * math.log10(segundos / 3600.0))
    for (t0, w0), (t1, w1) in zip(anclas, anclas[1:]):
        if t0 <= segundos <= t1:
            f = (math.log(segundos) - math.log(t0)) / (math.log(t1) - math.log(t0))
            return w0 + f * (w1 - w0)
    return p.ftp


class BalanceWPrime:
    """
    Lleva la cuenta del W'bal de un ciclista durante la carrera.

    - Si P > CP : se gasta W' a razón de (P - CP) julios/segundo.
    - Si P < CP : se recarga con la constante de tiempo tau de Skiba,
                  modulada por el atributo de recuperación del corredor.
    """

    def __init__(self, c: Ciclista):
        self.cp, self.w_prime = calcular_cp_wprime(c)
        self.w_bal = self.w_prime
        # Mejor recuperación -> tau más corta -> recargas antes.
        self._factor_rec = 1.0 - (c.atributos.recuperacion - 50) * 0.005

    def tau(self, potencia: float) -> float:
        """Constante de tiempo de recarga (Skiba 2012), s."""
        d_cp = max(1.0, self.cp - potencia)        # cuánto por debajo de CP
        base = 546.0 * math.exp(-0.01 * d_cp) + 316.0
        return base * self._factor_rec

    def actualizar(self, potencia: float, dt: float) -> None:
        if potencia >= self.cp:
            self.w_bal -= (potencia - self.cp) * dt
        else:
            objetivo = self.w_prime
            self.w_bal = objetivo - (objetivo - self.w_bal) * math.exp(-dt / self.tau(potencia))
        self.w_bal = min(self.w_prime, self.w_bal)

    @property
    def fraccion(self) -> float:
        """Fracción de reserva anaeróbica restante (puede ser <0 si reventado)."""
        return self.w_bal / self.w_prime

    def potencia_disponible(self, dt: float, c: Ciclista) -> float:
        """
        Potencia máxima que el corredor puede aplicar AHORA dado su W'bal.
        Con W'bal lleno puede llegar a su sprint; agotado, queda anclado a CP.
        """
        if self.w_bal <= 0:
            # En crisis: ligeramente por debajo de CP hasta que recupere algo.
            return self.cp * 0.95
        # Puede volcar W' disponible repartido en ~10 s, con techo neuromuscular.
        techo = self.cp + self.w_bal / 10.0
        return min(c.potencia.p5s, techo)
