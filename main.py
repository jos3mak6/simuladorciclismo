#!/usr/bin/env python3
"""
main.py
=======
Interfaz de línea de comandos del Simulador Histórico de Ciclismo.

Permite elegir corredores y recorrido, lanzar una carrera, ejecutar el
modo GOAT (Monte Carlo sobre un calendario) y generar gráficos.

Uso:
    python main.py
"""

from __future__ import annotations
import sys

from ciclismo import (BaseDatos, simular, formato_tiempo, monte_carlo,
                      ranking_goat, rutas, graficos, replay)


# --------------------------------------------------------------------------
# Utilidades de consola
# --------------------------------------------------------------------------
def _linea(c="─", n=64):
    print(c * n)


def _titulo(txt):
    _linea("═")
    print(f"  {txt}")
    _linea("═")


def _pedir_int(prompt, lo, hi, defecto=None):
    while True:
        bruto = input(prompt).strip()
        if bruto == "" and defecto is not None:
            return defecto
        try:
            v = int(bruto)
            if lo <= v <= hi:
                return v
        except ValueError:
            pass
        print(f"  → Introduce un número entre {lo} y {hi}.")


def _pausa():
    input("\n  (pulsa Intro para continuar) ")


# --------------------------------------------------------------------------
# Selección de corredores y rutas
# --------------------------------------------------------------------------
def elegir_corredores(db: BaseDatos):
    nombres = db.nombres()
    _titulo("CORREDORES DISPONIBLES")
    for i, n in enumerate(nombres, 1):
        print(f"  {i:2d}. {n}")
    print("\n  Escribe los números separados por comas (p. ej. 1,4,8).")
    print("  Deja vacío para usar TODOS los corredores.")
    bruto = input("  Selección: ").strip()
    if not bruto:
        return db.todos()
    elegidos = []
    for tok in bruto.split(","):
        tok = tok.strip()
        if tok.isdigit() and 1 <= int(tok) <= len(nombres):
            elegidos.append(db.obtener(nombres[int(tok) - 1]))
    if len(elegidos) < 2:
        print("  → Hacen falta al menos 2 corredores; uso todos.")
        return db.todos()
    return elegidos


def elegir_ruta():
    b = rutas.biblioteca()
    claves = list(b.keys())
    _titulo("RECORRIDOS DISPONIBLES")
    for i, k in enumerate(claves, 1):
        r = b[k]
        print(f"  {i:2d}. {r.nombre:<34} "
              f"{r.distancia_km:5.1f} km  +{r.desnivel_positivo_m:4.0f} m  "
              f"[{r.tipo.name}]")
    idx = _pedir_int("\n  Elige recorrido (número): ", 1, len(claves))
    return b[claves[idx - 1]]


# --------------------------------------------------------------------------
# Acciones del menú
# --------------------------------------------------------------------------
def accion_carrera(db: BaseDatos):
    corredores = elegir_corredores(db)
    ruta = elegir_ruta()
    print(f"\n  Simulando «{ruta.nombre}» con {len(corredores)} corredores…")
    res = simular(corredores, ruta, dt=1.0)
    _mostrar_clasificacion(res, ruta)

    if input("\n  ¿Generar gráfico del análisis? [s/N] ").strip().lower() == "s":
        salida = "data/carrera.png"
        graficos.panel_resultado(res, ruta, salida=salida)
        print(f"  → Gráfico guardado en {salida}")
    _pausa()


def _mostrar_clasificacion(res, ruta, top=15):
    _titulo(f"RESULTADO · {ruta.nombre}")
    print(f"  {'Pos':>3}  {'Corredor':<24}{'Tiempo':>12}{'Dif':>11}"
          f"{'Pmed':>7}{'kJ':>7}")
    _linea()
    for rc in res.clasificacion[:top]:
        gap = "—" if rc.posicion == 1 else f"+{rc.gap_s:.1f}s"
        print(f"  {rc.posicion:>3}  {rc.nombre:<24}"
              f"{formato_tiempo(rc.tiempo_s):>12}{gap:>11}"
              f"{rc.pot_media:>6.0f}W{rc.energia_kj:>6.0f}")


def accion_goat(db: BaseDatos):
    corredores = db.todos()
    _titulo("MODO GOAT · ¿quién es el mejor de la historia?")
    print("  Se simula un calendario variado (montaña, crono, llano,")
    print("  clásicas) muchas veces y se reparten puntos por posición.")
    print("\n  1.    100 simulaciones por ruta  (rápido)")
    print("  2.  1 000 simulaciones por ruta  (equilibrado)")
    print("  3. 10 000 simulaciones por ruta  (exhaustivo, lento)")
    op = _pedir_int("\n  Nivel [1-3]: ", 1, 3, 1)
    n = {1: 100, 2: 1000, 3: 10000}[op]

    calendario = [rutas.obtener(k) for k in
                  ("alpe_dhuez", "angliru", "crono_llana", "etapa_llana",
                   "paris_roubaix", "lieja", "media_montana", "lombardia")]

    def progreso(hecho, total):
        pct = 100 * hecho / total
        print(f"\r  Progreso: {pct:5.1f}%  ({hecho}/{total})", end="", flush=True)

    print(f"\n  Calculando ranking GOAT ({n} sim/ruta × "
          f"{len(calendario)} rutas)…")
    tabla = ranking_goat(corredores, calendario, n_por_ruta=n, progreso=progreso)
    print()

    _titulo("RANKING GOAT")
    print(f"  {'#':>3}  {'Corredor':<24}{'Puntos':>9}   Victorias por ruta")
    _linea()
    for pos, (nombre, pts, detalle) in enumerate(tabla[:15], 1):
        top_rutas = sorted(detalle.items(), key=lambda kv: kv[1], reverse=True)[:2]
        resumen = ", ".join(f"{r.split('(')[0].strip()}×{int(v)}"
                            for r, v in top_rutas) or "—"
        print(f"  {pos:>3}  {nombre:<24}{pts:>9.0f}   {resumen}")
    _pausa()


def accion_montecarlo(db: BaseDatos):
    corredores = elegir_corredores(db)
    ruta = elegir_ruta()
    _titulo("PROBABILIDADES (Monte Carlo)")
    print("  1.   100 simulaciones\n  2.  1 000 simulaciones"
          "\n  3. 10 000 simulaciones")
    op = _pedir_int("\n  Nivel [1-3]: ", 1, 3, 1)
    n = {1: 100, 2: 1000, 3: 10000}[op]

    def progreso(hecho, total):
        print(f"\r  Progreso: {100*hecho/total:5.1f}%", end="", flush=True)

    print(f"\n  Lanzando {n} simulaciones de «{ruta.nombre}»…")
    stats = monte_carlo(corredores, ruta, n=n, progreso=progreso)
    print()
    _titulo(f"PROBABILIDADES · {ruta.nombre}  ({n} simulaciones)")
    print(f"  {'Corredor':<24}{'Victoria':>10}{'Podio':>9}{'Pos.med':>9}")
    _linea()
    for e in stats[:15]:
        print(f"  {e.nombre:<24}{e.prob_victoria:>8.1f}%"
              f"{e.prob_podio:>8.1f}%{e.posicion_media:>9.1f}")
    _pausa()


def accion_visor(db: BaseDatos):
    import os
    import webbrowser
    corredores = elegir_corredores(db)
    ruta = elegir_ruta()
    salida = "data/replay.html"
    print(f"\n  Simulando «{ruta.nombre}» y generando reproductor web…")
    replay.exportar_replay(corredores, ruta, salida=salida)
    ruta_abs = os.path.abspath(salida)
    print(f"  → Reproductor generado en: {ruta_abs}")
    print("    Ábrelo en tu navegador (doble clic) para ver la carrera animada.")
    if input("  ¿Abrir ahora en el navegador? [s/N] ").strip().lower() == "s":
        try:
            webbrowser.open("file://" + ruta_abs)
        except Exception:
            print("  (no se pudo abrir automáticamente; ábrelo a mano)")
    _pausa()


def accion_listar(db: BaseDatos):
    _titulo("PLANTILLA DE CORREDORES")
    print(f"  {'Corredor':<24}{'País':<14}{'Año':>5}{'Peso':>6}"
          f"{'FTP':>6}{'CP/kg':>7}")
    _linea()
    from ciclismo.fisiologia import calcular_cp_wprime
    for c in db.todos():
        cp, _ = calcular_cp_wprime(c)
        print(f"  {c.nombre:<24}{c.nacionalidad:<14}{c.anio_mejor:>5}"
              f"{c.peso_kg:>5.0f}k{c.potencia.ftp:>5.0f}W"
              f"{cp / c.masa_total_kg:>6.2f}")
    _pausa()


# --------------------------------------------------------------------------
# Bucle principal
# --------------------------------------------------------------------------
MENU = """
  1. Simular una carrera
  2. Probabilidades de una carrera (Monte Carlo)
  3. Modo GOAT (mejor de la historia)
  4. Reproductor web de una carrera (HTML animado)
  5. Ver plantilla de corredores
  6. Salir
"""


def main():
    db = BaseDatos()
    db.sembrar_si_vacia()
    print("\n  🚴  SIMULADOR HISTÓRICO DE CICLISMO PROFESIONAL  🚴")
    print("  Física y fisiología reales · corredores de todas las épocas")

    acciones = {
        1: accion_carrera,
        2: accion_montecarlo,
        3: accion_goat,
        4: accion_visor,
        5: accion_listar,
    }
    try:
        while True:
            _titulo("MENÚ PRINCIPAL")
            print(MENU)
            op = _pedir_int("  Elige una opción [1-6]: ", 1, 6)
            if op == 6:
                print("\n  ¡Hasta la próxima etapa! 🏁\n")
                break
            acciones[op](db)
    except (KeyboardInterrupt, EOFError):
        print("\n\n  Interrumpido. ¡Hasta luego! 🏁\n")
    finally:
        db.cerrar()


if __name__ == "__main__":
    sys.exit(main())
