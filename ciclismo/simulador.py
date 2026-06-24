"""
simulador.py
============
Motor de simulación de carrera. Integra física + fisiología + táctica
en un bucle temporal. Modela el pelotón como GRUPOS con cohesión real:
el corredor de cabeza ("puller") da la cara al viento y marca el ritmo;
los demás van a rueda (rebufo) y solo se descuelgan si no pueden sostener
la velocidad del grupo. De ahí emerge que en llano el pelotón llega junto
al sprint, mientras que en montaña la gravedad selecciona por W/kg.

Salida: clasificación final + estadísticas + series temporales para gráficos.
"""

from __future__ import annotations
import random
from dataclasses import dataclass, field

from .modelos import Ciclista, Ruta, TipoRuta
from .fisiologia import BalanceWPrime
from . import fisica, tactica

# Parámetros del modelo de grupo / rebufo
COHESION_M = 20.0          # separación máxima para pertenecer al mismo grupo
GAP_ESCAPADO_M = 25.0      # gap mínimo para considerarse en solitario
AHORRO_REBUFO = 0.40       # 40% menos de arrastre aerodinámico yendo a rueda


@dataclass
class EstadoCorredor:
    ciclista: Ciclista
    bal: BalanceWPrime
    pos_m: float = 0.0
    tiempo_s: float = 0.0
    terminado: bool = False
    atacando: bool = False
    forma: float = 1.0          # multiplicador de forma del día (acotado ±15%)
    en_crisis_hasta: float = -1.0
    # estadísticas
    energia_kj: float = 0.0
    pot_suma: float = 0.0
    pot_n: int = 0
    pot_max: float = 0.0
    ataques: int = 0
    tiempo_liderando_s: float = 0.0
    # series para gráficos
    serie_t: list = field(default_factory=list)
    serie_v: list = field(default_factory=list)
    serie_pot: list = field(default_factory=list)
    serie_wbal: list = field(default_factory=list)
    serie_pos: list = field(default_factory=list)

    @property
    def pot_media(self) -> float:
        return self.pot_suma / self.pot_n if self.pot_n else 0.0


@dataclass
class ResultadoCorredor:
    nombre: str
    posicion: int
    tiempo_s: float
    gap_s: float
    pot_media: float
    pot_max: float
    energia_kj: float
    ataques: int
    tiempo_liderando_s: float
    energia_restante_frac: float


@dataclass
class Resultado:
    ruta: str
    clasificacion: list[ResultadoCorredor]
    estados: dict          # nombre -> EstadoCorredor (para gráficos)

    @property
    def ganador(self) -> str:
        return self.clasificacion[0].nombre


def _forma_del_dia(c: Ciclista, rng: random.Random) -> float:
    """Forma del día acotada a ±15% (mejor regularidad => menos dispersión)."""
    dev = 0.15 * (1.0 - max(0.0, (c.atributos.regularidad - 50)) / 130.0)
    dev = min(0.15, dev)
    return 1.0 + rng.uniform(-dev, dev)


def _segmento_en(ruta: Ruta, pos_m: float):
    """Devuelve el segmento en el que se encuentra una posición dada."""
    acum = 0.0
    for s in ruta.segmentos:
        if pos_m < acum + s.longitud_m:
            return s
        acum += s.longitud_m
    return ruta.segmentos[-1]


def _entorno(ruta: Ruta, e: EstadoCorredor):
    """Condiciones físicas en la posición actual del corredor."""
    seg = _segmento_en(ruta, e.pos_m)
    crr = fisica.crr_efectivo(0.004, seg.pave, e.ciclista.atributos.tecnica)
    rho = fisica.densidad_aire(seg.altitud_m, ruta.temperatura_c)
    v_max = fisica.velocidad_max_descenso(seg.pendiente, e.ciclista.atributos.descenso)
    return seg, crr, rho, v_max


def _objetivo_modulado(c, e, ctx, rng, dt, t):
    """Potencia que el corredor INTENTA, ya modulada por forma/ruido/crisis."""
    atacando_antes = e.atacando
    objetivo = tactica.potencia_objetivo(c, e, ctx)
    if e.atacando and not atacando_antes:
        e.ataques += 1

    # forma del día + ruido acotado (nunca supera el ±15%)
    ruido = 1.0 + rng.uniform(-0.02, 0.02)
    factor = max(0.85, min(1.15, e.forma * ruido))
    objetivo *= factor

    # posible crisis ("pájara"): rara, breve y acotada
    if e.en_crisis_hasta > t:
        objetivo *= 0.9
    elif (e.bal.fraccion < 0.05 and ctx["pendiente"] > 0.05
          and rng.random() < 0.002 * dt):
        e.en_crisis_hasta = t + 90.0
    return objetivo


def _avanzar(e: EstadoCorredor, v: float, potencia: float, total_m: float,
             t: float, dt: float):
    """Mueve al corredor, actualiza fisiología y estadísticas."""
    avance = v * dt
    if e.pos_m + avance >= total_m:
        frac = (total_m - e.pos_m) / max(0.01, avance)
        e.tiempo_s = t + frac * dt
        e.pos_m = total_m
        e.terminado = True
    else:
        e.pos_m += avance
        e.tiempo_s = t + dt
    e.bal.actualizar(potencia, dt)
    e.energia_kj += potencia * dt / 1000.0
    e.pot_suma += potencia
    e.pot_n += 1
    e.pot_max = max(e.pot_max, potencia)


def _muestrear(e: EstadoCorredor, t: float, v: float, potencia: float, dt: float):
    if e.pot_n % max(1, int(5 / dt)) == 0 or e.terminado:
        e.serie_t.append(t)
        e.serie_v.append(v * 3.6)              # km/h
        e.serie_pot.append(potencia)
        e.serie_wbal.append(max(0.0, e.bal.fraccion))
        e.serie_pos.append(e.pos_m / 1000.0)    # km


def _formar_grupos(activos: list[EstadoCorredor]) -> list[list[EstadoCorredor]]:
    """Agrupa corredores contiguos cuya separación <= COHESION_M."""
    grupos = [[activos[0]]]
    for e in activos[1:]:
        if grupos[-1][-1].pos_m - e.pos_m <= COHESION_M:
            grupos[-1].append(e)
        else:
            grupos.append([e])
    return grupos


def simular(corredores: list[Ciclista], ruta: Ruta, dt: float = 1.0,
            semilla: int | None = None, guardar_series: bool = True) -> Resultado:
    """
    Simula una carrera entre `corredores` sobre `ruta`.
    `dt` = paso temporal en segundos (1 s da buena resolución).
    """
    rng = random.Random(semilla)
    total_m = sum(s.longitud_m for s in ruta.segmentos)
    es_crono = (ruta.tipo == TipoRuta.CRONO)

    estados = {}
    for c in corredores:
        e = EstadoCorredor(ciclista=c, bal=BalanceWPrime(c))
        e.forma = _forma_del_dia(c, rng)
        estados[c.nombre] = e
    lista = list(estados.values())

    t = 0.0
    MAX_T = 7 * 3600  # tope de seguridad
    while t < MAX_T and any(not e.terminado for e in lista):
        activos = [e for e in lista if not e.terminado]
        activos.sort(key=lambda e: e.pos_m, reverse=True)

        if es_crono:
            _paso_crono(activos, ruta, total_m, t, dt, rng, guardar_series)
        else:
            _paso_grupo(activos, ruta, total_m, t, dt, rng, guardar_series)
        t += dt

    # --- clasificación ---
    fin = sorted(lista, key=lambda e: e.tiempo_s if e.terminado else 9e9)
    t_ganador = fin[0].tiempo_s
    clasif = []
    for idx, e in enumerate(fin, 1):
        clasif.append(ResultadoCorredor(
            nombre=e.ciclista.nombre, posicion=idx, tiempo_s=e.tiempo_s,
            gap_s=e.tiempo_s - t_ganador, pot_media=e.pot_media,
            pot_max=e.pot_max, energia_kj=e.energia_kj, ataques=e.ataques,
            tiempo_liderando_s=e.tiempo_liderando_s,
            energia_restante_frac=max(0.0, e.bal.fraccion)))
    return Resultado(ruta=ruta.nombre, clasificacion=clasif, estados=estados)


def _paso_crono(activos, ruta, total_m, t, dt, rng, guardar_series):
    """Contrarreloj: cada corredor solo, sin rebufo."""
    for e in activos:
        c = e.ciclista
        seg, crr, rho, v_max = _entorno(ruta, e)
        dist_restante = total_m - e.pos_m
        ctx = {
            "pendiente": seg.pendiente, "pave": seg.pave, "es_crono": True,
            "dist_restante_m": dist_restante, "frac_carrera": e.pos_m / total_m,
            "en_grupo": False, "va_escapado": True,
            "es_final": dist_restante < 350.0, "paso_dt": dt,
        }
        objetivo = _objetivo_modulado(c, e, ctx, rng, dt, t)
        disponible = e.bal.potencia_disponible(dt, c)
        potencia = max(c.potencia.ftp * 0.45, min(objetivo, disponible))
        v = fisica.velocidad_para_potencia(
            potencia, c.masa_total_kg, c.cda_crono, crr, seg.pendiente, rho,
            ruta.viento_ms, v_max)
        _avanzar(e, v, potencia, total_m, t, dt)
        if guardar_series:
            _muestrear(e, t, v, potencia, dt)


def _paso_grupo(activos, ruta, total_m, t, dt, rng, guardar_series):
    """Carrera en ruta: pelotón con grupos cohesionados y rebufo."""
    grupos = _formar_grupos(activos)

    for gi, grupo in enumerate(grupos):
        # gap del grupo respecto al grupo de detrás (para saber si va escapado)
        siguiente = grupos[gi + 1][0].pos_m if gi + 1 < len(grupos) else None

        # ---- 1) PULLER: cabeza del grupo, paga el aire y marca el ritmo ----
        puller = grupo[0]
        c = puller.ciclista
        seg, crr, rho, v_max = _entorno(ruta, puller)
        dist_restante = total_m - puller.pos_m
        solo = (len(grupo) == 1)
        gap_detras = (puller.pos_m - siguiente) if siguiente is not None else 1e9
        va_escapado = solo and gap_detras > GAP_ESCAPADO_M
        es_final = dist_restante < 350.0
        # Un pelotón numeroso que no va escapado ni encara el final rueda
        # CONTROLADO (ritmo de grupo), no a tope: así no descuelga a los
        # sprinters en llano. En cuanto hay rampa, fuga o final, se aprieta.
        bunch_controlado = (len(grupo) > 1) and not va_escapado and not es_final
        ctx_p = {
            "pendiente": seg.pendiente, "pave": seg.pave, "es_crono": False,
            "dist_restante_m": dist_restante, "frac_carrera": puller.pos_m / total_m,
            "en_grupo": bunch_controlado, "va_escapado": va_escapado,
            "es_final": es_final, "paso_dt": dt,
        }
        obj_p = _objetivo_modulado(c, puller, ctx_p, rng, dt, t)
        disp_p = puller.bal.potencia_disponible(dt, c)
        pot_p = max(c.potencia.ftp * 0.45, min(obj_p, disp_p))
        group_speed = fisica.velocidad_para_potencia(
            pot_p, c.masa_total_kg, c.cda_base, crr, seg.pendiente, rho,
            ruta.viento_ms, v_max)
        _avanzar(puller, group_speed, pot_p, total_m, t, dt)
        if len(grupo) > 1:
            puller.tiempo_liderando_s += dt
        if guardar_series:
            _muestrear(puller, t, group_speed, pot_p, dt)

        # ---- 2) MIEMBROS: van a rueda; aguantan o se descuelgan ----
        for e in grupo[1:]:
            c = e.ciclista
            seg, crr, rho, v_max = _entorno(ruta, e)
            dist_restante = total_m - e.pos_m
            ctx = {
                "pendiente": seg.pendiente, "pave": seg.pave, "es_crono": False,
                "dist_restante_m": dist_restante, "frac_carrera": e.pos_m / total_m,
                "en_grupo": True, "va_escapado": False,
                "es_final": dist_restante < 350.0, "paso_dt": dt,
            }
            deseo = _objetivo_modulado(c, e, ctx, rng, dt, t)
            disponible = e.bal.potencia_disponible(dt, c)
            cda_draft = c.cda_base * (1.0 - AHORRO_REBUFO)

            # velocidad que querría a su potencia deseada (yendo a rueda)
            v_deseada = fisica.velocidad_para_potencia(
                deseo, c.masa_total_kg, cda_draft, crr, seg.pendiente, rho,
                ruta.viento_ms, v_max)

            # Solo se va de cabeza si hay intención real: rampa (selección por
            # W/kg), descenso, final (sprint) o ataque lanzado. En llano
            # controlado va a rueda y ahorra, aunque pudiera ir más rápido.
            puede_empujar = (seg.pendiente > 0.03 or seg.pendiente < -0.02
                             or ctx["es_final"] or e.atacando)

            if puede_empujar and v_deseada >= group_speed:
                # empuja: ataca / releva / sprinta, se va de cabeza a su velocidad
                potencia = min(deseo, disponible)
                v = fisica.velocidad_para_potencia(
                    potencia, c.masa_total_kg, cda_draft, crr, seg.pendiente,
                    rho, ruta.viento_ms, v_max)
            else:
                # intenta aguantar la rueda a la velocidad del grupo
                pot_aguante = fisica.potencia_para_velocidad(
                    group_speed, c.masa_total_kg, cda_draft, crr,
                    seg.pendiente, rho, ruta.viento_ms)
                if pot_aguante <= disponible:
                    potencia = max(c.potencia.ftp * 0.45, pot_aguante)
                    v = group_speed
                else:
                    # se descuelga: pierde la rueda (sin rebufo) y va a tope posible
                    potencia = disponible
                    v = fisica.velocidad_para_potencia(
                        potencia, c.masa_total_kg, c.cda_base, crr,
                        seg.pendiente, rho, ruta.viento_ms, v_max)

            _avanzar(e, v, potencia, total_m, t, dt)
            if guardar_series:
                _muestrear(e, t, v, potencia, dt)


def formato_tiempo(seg: float) -> str:
    h = int(seg // 3600)
    m = int((seg % 3600) // 60)
    s = seg % 60
    return f"{h}:{m:02d}:{s:05.2f}" if h else f"{m}:{s:05.2f}"
