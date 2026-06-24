"""
graficos.py
===========
Visualización de resultados con matplotlib. Genera PNG con:
  - perfil de la etapa
  - evolución de velocidad
  - diferencias de tiempo (gaps) a lo largo del recorrido
  - potencia desarrollada
  - fatiga acumulada (W'bal restante)

No requiere entorno gráfico (usa backend 'Agg', guarda a archivo).
"""

from __future__ import annotations
import os

from .modelos import Ruta
from .simulador import Resultado


def _perfil_xy(ruta: Ruta):
    xs, ys, x, y = [0.0], [0.0], 0.0, 0.0
    for s in ruta.segmentos:
        x += s.longitud_km
        y += s.longitud_m * s.pendiente
        xs.append(x)
        ys.append(y)
    return xs, ys


def panel_resultado(res: Resultado, ruta: Ruta, salida: str = "data/carrera.png",
                    top: int = 6):
    # matplotlib se importa aquí (no al cargar el módulo) para que el resto del
    # paquete y la web funcionen solo con la biblioteca estándar.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    nombres = [rc.nombre for rc in res.clasificacion[:top]]
    estados = res.estados

    fig, axs = plt.subplots(3, 2, figsize=(15, 12))
    fig.suptitle(f"Simulación — {ruta.nombre}", fontsize=16, fontweight="bold")

    # 1) Perfil de etapa
    xs, ys = _perfil_xy(ruta)
    axs[0, 0].fill_between(xs, ys, color="#8d6e63", alpha=0.6)
    axs[0, 0].plot(xs, ys, color="#5d4037")
    axs[0, 0].set_title("Perfil de la etapa")
    axs[0, 0].set_xlabel("km"); axs[0, 0].set_ylabel("altitud relativa (m)")

    # 2) Velocidad
    for nm in nombres:
        e = estados[nm]
        axs[0, 1].plot(e.serie_pos, e.serie_v, label=nm, linewidth=1.3)
    axs[0, 1].set_title("Evolución de la velocidad")
    axs[0, 1].set_xlabel("km"); axs[0, 1].set_ylabel("km/h")
    axs[0, 1].legend(fontsize=7)

    # 3) Diferencias de tiempo (gap respecto al líder de cada instante por posición)
    for nm in nombres:
        e = estados[nm]
        axs[1, 0].plot(e.serie_t, e.serie_pos, label=nm, linewidth=1.3)
    axs[1, 0].set_title("Progreso (km recorridos vs tiempo)")
    axs[1, 0].set_xlabel("tiempo (s)"); axs[1, 0].set_ylabel("km")
    axs[1, 0].legend(fontsize=7)

    # 4) Potencia
    for nm in nombres:
        e = estados[nm]
        axs[1, 1].plot(e.serie_pos, e.serie_pot, label=nm, linewidth=1.0, alpha=0.8)
    axs[1, 1].set_title("Potencia desarrollada")
    axs[1, 1].set_xlabel("km"); axs[1, 1].set_ylabel("vatios")
    axs[1, 1].legend(fontsize=7)

    # 5) Fatiga (W'bal restante)
    for nm in nombres:
        e = estados[nm]
        axs[2, 0].plot(e.serie_pos, [w * 100 for w in e.serie_wbal],
                       label=nm, linewidth=1.3)
    axs[2, 0].set_title("Fatiga: reserva anaeróbica W'bal restante")
    axs[2, 0].set_xlabel("km"); axs[2, 0].set_ylabel("W'bal (%)")
    axs[2, 0].legend(fontsize=7)

    # 6) Tabla de clasificación
    axs[2, 1].axis("off")
    filas = [["Pos", "Corredor", "Tiempo", "Gap"]]
    from .simulador import formato_tiempo
    for rc in res.clasificacion[:top]:
        gap = "—" if rc.posicion == 1 else f"+{rc.gap_s:.1f}s"
        filas.append([str(rc.posicion), rc.nombre, formato_tiempo(rc.tiempo_s), gap])
    tabla = axs[2, 1].table(cellText=filas, loc="center", cellLoc="left")
    tabla.auto_set_font_size(False); tabla.set_fontsize(9); tabla.scale(1, 1.6)
    axs[2, 1].set_title("Clasificación final")

    plt.tight_layout(rect=[0, 0, 1, 0.97])
    plt.savefig(salida, dpi=110)
    plt.close(fig)
    return salida
