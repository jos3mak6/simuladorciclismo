"""
tactica.py
==========
Inteligencia táctica de cada corredor. No mueve la bici (eso es la física):
decide CUÁNTA potencia intentar aplicar en cada instante según:

  - su personalidad (atacante, escalador, sprinter, crono, clásico, conservador)
  - el terreno (rampa, llano, pavé, final)
  - el momento de carrera (cuánto queda, voy escapado o en grupo)
  - su frescura (W'bal restante)

La potencia objetivo se expresa como múltiplo de la potencia crítica (CP)
y luego el simulador la limita por lo que el W'bal permite de verdad.
"""

from __future__ import annotations
import random
from .modelos import Ciclista, Personalidad


# Cuánto se atreve cada perfil a superar CP en montaña (factor de ataque)
_AGRESIVIDAD_ATAQUE = {
    Personalidad.ATACANTE: 1.13,
    Personalidad.ESCALADOR_PURO: 1.10,
    Personalidad.CLASICOMANO: 1.08,
    Personalidad.CONTRARRELOJISTA: 1.05,
    Personalidad.CONSERVADOR: 1.04,
    Personalidad.SPRINTER: 1.02,
}


def potencia_objetivo(c: Ciclista, estado, ctx: dict) -> float:
    """
    Devuelve la potencia (W) que el corredor INTENTA aplicar este paso.
    El simulador la recortará luego según fisiología (W'bal) y física.

    ctx contiene: pendiente, pave(bool), es_crono(bool), dist_restante_m,
    frac_carrera(0-1), en_grupo(bool), gap_lider_m, va_escapado(bool),
    es_final(bool).
    """
    cp = estado.bal.cp
    p = c.potencia
    pend = ctx["pendiente"]
    frac = ctx["frac_carrera"]
    wbal = estado.bal.fraccion

    # -------- CONTRARRELOJ: ritmo pautado, sin grupo --------
    if ctx["es_crono"]:
        # Mantener cerca del umbral; reservar un pelín al principio.
        objetivo = cp * (1.02 if frac > 0.15 else 0.97)
        # Buen crono (atributo) aprieta un poco más fino el ritmo.
        objetivo *= 1.0 + (c.atributos.contrarreloj - 80) * 0.0015
        return objetivo

    # -------- SPRINT FINAL en terreno rápido --------
    if ctx["es_final"] and pend < 0.03:
        # Los rematadores vuelcan todo; el resto lanza según su sprint.
        empuje = 0.55 + c.atributos.sprint / 200.0   # 0.55 .. 1.05
        return min(p.p5s, cp + estado.bal.w_bal / 6.0) * empuje + cp * 0.4

    # -------- SUBIDA (pendiente relevante) --------
    if pend > 0.03:
        # Base de cada perfil en montaña
        if c.personalidad in (Personalidad.SPRINTER,):
            base = cp * 0.86          # supervivencia: aguantar el corte
        elif c.personalidad in (Personalidad.CLASICOMANO,
                                Personalidad.CONTRARRELOJISTA):
            base = cp * 0.97
        else:
            base = cp * 1.00          # GC y escaladores al límite del umbral

        # ¿Ataca? Más probable cuanto más dura la rampa, más avanzada la
        # carrera, mejor frescura y más agresivo el corredor.
        prob_ataque = (ctx_factor_rampa(pend) * frac
                       * (0.4 + c.atributos.agresividad / 150.0)
                       * (0.5 + wbal))
        if wbal > 0.25 and random.random() < prob_ataque * ctx.get("paso_dt", 1.0) / 12.0:
            estado.atacando = True
        if estado.atacando and wbal < 0.12:
            estado.atacando = False    # se le acaban las cerillas

        if estado.atacando:
            return base * _AGRESIVIDAD_ATAQUE[c.personalidad]
        # Si va escapado, sostiene fuerte; si está en grupo, ahorra un poco.
        if ctx["va_escapado"]:
            return base * 1.01
        return base * (1.0 if ctx["en_grupo"] else 1.0)

    # -------- DESCENSO --------
    if pend < -0.02:
        # Poca potencia: la velocidad la pone la gravedad (y la limita la técnica).
        return cp * 0.35

    # -------- LLANO / FALSO LLANO --------
    if ctx["va_escapado"]:
        # En fuga en solitario hay que dar la cara contra el aire.
        return cp * (1.02 if c.atributos.contrarreloj > 80 else 0.97)
    if ctx["en_grupo"]:
        # A rueda se va cómodo; el ritmo lo marca el grupo (puller paga el aire).
        return cp * 0.80
    # Solo, sin grupo, en llano: ritmo de tempo.
    return cp * 0.90


def ctx_factor_rampa(pend: float) -> float:
    """Las rampas duras invitan más al ataque (cap a 1.0)."""
    return min(1.0, max(0.0, (pend - 0.03) / 0.09))


def elegir_relevista(grupo) -> object:
    """
    De un grupo, elige quién da la cara al viento (paga el aire) este tramo.
    Preferimos a quien tiene ganas (agresividad/trabajo) y frescura.
    """
    def ganas(e):
        a = e.ciclista.atributos
        return (a.agresividad + a.trabajo_equipo) / 200.0 + e.bal.fraccion
    return max(grupo, key=ganas)
