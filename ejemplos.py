#!/usr/bin/env python3
"""
ejemplos.py
===========
Demostraciones rápidas del simulador, sin menús. Ejecuta varios
enfrentamientos históricos célebres y un mini-ranking GOAT.

Uso:
    python ejemplos.py            # todos los ejemplos
    python ejemplos.py 3          # solo el ejemplo nº 3
"""

from __future__ import annotations
import sys

from ciclismo import (BaseDatos, simular, formato_tiempo, monte_carlo,
                      ranking_goat, rutas)


def _cab(txt):
    print("\n" + "═" * 66)
    print(f"  {txt}")
    print("═" * 66)


def _clasif(res, ruta, top=8):
    print(f"  Recorrido: {ruta.nombre}  "
          f"({ruta.distancia_km:.1f} km, +{ruta.desnivel_positivo_m:.0f} m)")
    for rc in res.clasificacion[:top]:
        gap = "ganador" if rc.posicion == 1 else f"+{rc.gap_s:6.1f}s"
        print(f"    {rc.posicion:2d}. {rc.nombre:<22}"
              f"{formato_tiempo(rc.tiempo_s):>11}  {gap:>10}  "
              f"{rc.pot_media:4.0f}W")


def _selec(db, *nombres):
    return [db.obtener(n) for n in nombres]


# --------------------------------------------------------------------------
def ejemplo_1(db):
    """Duelo de escaladores en el Angliru: Pantani vs los modernos."""
    _cab("1 · ANGLIRU — Pantani vs Pogačar vs Vingegaard vs Contador")
    corr = _selec(db, "Marco Pantani", "Tadej Pogačar", "Jonas Vingegaard",
                  "Alberto Contador", "Chris Froome", "Nairo Quintana")
    res = simular(corr, rutas.obtener("angliru"), semilla=7)
    _clasif(res, rutas.obtener("angliru"))


def ejemplo_2(db):
    """Crono llana: los relojes de distintas épocas."""
    _cab("2 · CONTRARRELOJ 30 km — Induráin vs Cancellara vs Evenepoel")
    corr = _selec(db, "Miguel Induráin", "Fabian Cancellara",
                  "Remco Evenepoel", "Chris Froome", "Primož Roglič")
    res = simular(corr, rutas.obtener("crono_llana"), semilla=3)
    _clasif(res, rutas.obtener("crono_llana"))


def ejemplo_3(db):
    """Sprint masivo en etapa llana: el pelotón llega junto."""
    _cab("3 · ETAPA LLANA — sprint: Cavendish vs Cipollini vs Sagan")
    corr = _selec(db, "Mark Cavendish", "Mario Cipollini", "Peter Sagan",
                  "Tom Boonen", "Tadej Pogačar", "Marco Pantani")
    res = simular(corr, rutas.obtener("etapa_llana"), semilla=11)
    _clasif(res, rutas.obtener("etapa_llana"))


def ejemplo_4(db):
    """Clásica del pavé: París-Roubaix, donde mandan los nórdicos."""
    _cab("4 · PARÍS-ROUBAIX — pavé: Cancellara vs Boonen vs Sagan")
    corr = _selec(db, "Fabian Cancellara", "Tom Boonen", "Peter Sagan",
                  "Mark Cavendish", "Tadej Pogačar")
    res = simular(corr, rutas.obtener("paris_roubaix"), semilla=5)
    _clasif(res, rutas.obtener("paris_roubaix"))


def ejemplo_5(db):
    """El gran duelo: Induráin vs Pogačar en alta montaña."""
    _cab("5 · ALPE D'HUEZ — Induráin vs Pogačar (eras enfrentadas)")
    corr = _selec(db, "Miguel Induráin", "Tadej Pogačar", "Eddy Merckx",
                  "Bernard Hinault", "Marco Pantani")
    res = simular(corr, rutas.obtener("alpe_dhuez"), semilla=1)
    _clasif(res, rutas.obtener("alpe_dhuez"))


def ejemplo_6(db):
    """Probabilidades: 120 simulaciones del Mont Ventoux (demo rápida)."""
    _cab("6 · MONTE CARLO — Mont Ventoux (120 simulaciones)")
    corr = _selec(db, "Marco Pantani", "Tadej Pogačar", "Jonas Vingegaard",
                  "Chris Froome", "Miguel Induráin", "Alberto Contador")
    ruta = rutas.obtener("mont_ventoux")
    stats = monte_carlo(corr, ruta, n=120)
    print(f"  Recorrido: {ruta.nombre}")
    print(f"    {'Corredor':<22}{'Victoria':>10}{'Podio':>9}{'Pos.med':>9}")
    for e in stats:
        print(f"    {e.nombre:<22}{e.prob_victoria:>8.1f}%"
              f"{e.prob_podio:>8.1f}%{e.posicion_media:>9.1f}")


def ejemplo_7(db):
    """Mini-ranking GOAT sobre 4 terrenos (demo rápida; usa main.py para más)."""
    _cab("7 · RANKING GOAT — calendario reducido (15 sim/ruta)")
    corr = db.todos()
    calendario = [rutas.obtener(k) for k in
                  ("alpe_dhuez", "crono_llana", "etapa_llana", "paris_roubaix")]
    tabla = ranking_goat(corr, calendario, n_por_ruta=15)
    print("  Calendario: Alpe d'Huez · Crono · Llano · Roubaix")
    print(f"    {'#':>2}  {'Corredor':<22}{'Puntos':>8}")
    for pos, (nombre, pts, _det) in enumerate(tabla[:10], 1):
        print(f"    {pos:>2}. {nombre:<22}{pts:>8.0f}")


EJEMPLOS = [ejemplo_1, ejemplo_2, ejemplo_3, ejemplo_4,
            ejemplo_5, ejemplo_6, ejemplo_7]


def main():
    db = BaseDatos()
    db.sembrar_si_vacia()
    try:
        if len(sys.argv) > 1 and sys.argv[1].isdigit():
            idx = int(sys.argv[1])
            if 1 <= idx <= len(EJEMPLOS):
                EJEMPLOS[idx - 1](db)
            else:
                print(f"Ejemplo fuera de rango (1-{len(EJEMPLOS)}).")
        else:
            for fn in EJEMPLOS:
                fn(db)
        print()
    finally:
        db.cerrar()


if __name__ == "__main__":
    main()
