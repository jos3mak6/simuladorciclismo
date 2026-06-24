#!/usr/bin/env python3
"""
visualizar.py
=============
Genera un reproductor web (HTML autónomo) de una carrera y lo abre en el
navegador. Reutiliza el motor de simulación del paquete `ciclismo`.

Uso:
    python visualizar.py                         # demo (Angliru, varios escaladores)
    python visualizar.py angliru Pogačar Pantani Vingegaard
    python visualizar.py etapa_llana             # con todos los corredores
    python visualizar.py --salida data/mi_carrera.html crono_llana Induráin Cancellara

El primer argumento (no-opción) es la clave del recorrido; el resto, nombres
de corredores. Si no se indican corredores, se usan todos.
"""

from __future__ import annotations
import sys
import os
import webbrowser

from ciclismo import BaseDatos, rutas
from ciclismo import replay


def main(argv):
    salida = "data/replay.html"
    abrir = True
    args = []
    it = iter(argv)
    for a in it:
        if a in ("--salida", "-o"):
            salida = next(it, salida)
        elif a in ("--no-abrir",):
            abrir = False
        else:
            args.append(a)

    clave = args[0] if args else "angliru"
    biblio = rutas.biblioteca()
    if clave not in biblio:
        print(f"Recorrido «{clave}» desconocido. Disponibles:")
        for k in biblio:
            print("  -", k)
        return 1
    ruta = biblio[clave]

    db = BaseDatos(); db.sembrar_si_vacia()
    nombres = args[1:]
    if nombres:
        disponibles = set(db.nombres())
        corr = []
        for n in nombres:
            elegido = next((d for d in disponibles if n.lower() in d.lower()), None)
            if elegido:
                corr.append(db.obtener(elegido))
            else:
                print(f"  (aviso) corredor «{n}» no encontrado, se omite")
        if len(corr) < 2:
            print("Hacen falta al menos 2 corredores válidos.")
            db.cerrar(); return 1
    else:
        corr = db.todos()

    print(f"Simulando «{ruta.nombre}» con {len(corr)} corredores…")
    replay.exportar_replay(corr, ruta, salida=salida)
    db.cerrar()

    ruta_abs = os.path.abspath(salida)
    print(f"Visor generado: {ruta_abs}")
    if abrir:
        webbrowser.open("file://" + ruta_abs)
        print("Abriendo en el navegador… (si no se abre, ábrelo a mano)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
