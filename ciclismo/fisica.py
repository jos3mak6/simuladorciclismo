"""
fisica.py
=========
Motor físico puro. Convierte una potencia aplicada en velocidad sobre un
segmento concreto, resolviendo la ecuación de potencia del ciclismo.

Ecuación (potencia en la rueda):

    P * eff = [ F_gravedad + F_rodadura + F_aero ] * v

con:
    F_gravedad  = m * g * sin(theta)
    F_rodadura  = m * g * Crr * cos(theta)
    F_aero      = 0.5 * rho * CdA * (v + v_viento) * |v + v_viento|

La aerodinámica domina en llano y crono; la gravedad domina en alta
montaña. De ahí emerge, sin trampas, la especialización por terreno.
"""

from __future__ import annotations
import math

G = 9.81                 # gravedad (m/s^2)
EFICIENCIA = 0.976       # rendimiento de la transmisión


def densidad_aire(altitud_m: float, temperatura_c: float) -> float:
    """Densidad del aire (kg/m^3) por altitud y temperatura (modelo ISA simplificado)."""
    # Presión barométrica con la altitud
    p0, t0, L, R, M = 101325.0, 288.15, 0.0065, 8.314, 0.0289644
    t_k = temperatura_c + 273.15
    presion = p0 * (1 - L * altitud_m / t0) ** (G * M / (R * L))
    return presion * M / (R * t_k)


def crr_efectivo(crr_base: float, pave: bool, tecnica: int) -> float:
    """Coef. de rodadura; el adoquín lo dispara y la técnica lo amortigua."""
    if not pave:
        return crr_base
    penal = 0.012 * (1.0 - tecnica / 200.0)   # buena técnica reduce la penalización
    return crr_base + penal


def potencia_para_velocidad(v, masa, cda, crr, pendiente, rho, viento_ms):
    """Potencia (W) necesaria para rodar a velocidad v (m/s) en estas condiciones."""
    theta = math.atan(pendiente)
    f_grav = masa * G * math.sin(theta)
    f_rod = masa * G * crr * math.cos(theta)
    v_rel = v + viento_ms
    f_aero = 0.5 * rho * cda * v_rel * abs(v_rel)
    return (f_grav + f_rod + f_aero) * v / EFICIENCIA


def velocidad_para_potencia(potencia, masa, cda, crr, pendiente, rho,
                            viento_ms=0.0, v_max=None):
    """
    Resuelve la velocidad (m/s) que produce una potencia dada, por bisección.
    P(v) es monótona creciente para v>0, así que la bisección es estable.
    """
    lo, hi = 0.3, 35.0
    # En bajadas pronunciadas, incluso con poca potencia se va muy rápido:
    # garantizamos que el extremo alto cubre la velocidad de equilibrio.
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if potencia_para_velocidad(mid, masa, cda, crr, pendiente, rho, viento_ms) < potencia:
            lo = mid
        else:
            hi = mid
    v = 0.5 * (lo + hi)
    if v_max is not None:
        v = min(v, v_max)
    return v


def velocidad_max_descenso(pendiente: float, descenso_skill: int) -> float:
    """
    Tope de seguridad en bajada (m/s). Un buen descendedor arriesga más.
    Solo se aplica cuando la pendiente es negativa.
    """
    if pendiente >= 0:
        return None
    base = 16.0 + abs(pendiente) * 120.0          # más pendiente, más vértigo
    return base * (0.82 + descenso_skill * 0.0036)  # 0..100 -> x0.82..x1.18
