"""
rutas.py
========
Biblioteca de recorridos con perfiles simplificados pero realistas
(longitud, pendiente media y altitud aproximadas de fuentes públicas).

Cada ruta se compone de segmentos homogéneos. Los puertos se modelan con
sus rampas características; el llano y la crono, con su perfil propio.
"""

from __future__ import annotations
from .modelos import Ruta, Segmento, TipoRuta


def _puerto(nombre, desc, tramos, altitud_base=800, viento=0.0, temp=18.0):
    """tramos: lista de (longitud_km, pendiente_%)."""
    segs, alt = [], altitud_base
    for km, pct in tramos:
        segs.append(Segmento(km * 1000, pct / 100.0, altitud_m=alt))
        alt += km * 1000 * (pct / 100.0)
    return Ruta(nombre, TipoRuta.ALTA_MONTANA, desc, segs, viento, temp)


def biblioteca() -> dict[str, Ruta]:
    rutas: dict[str, Ruta] = {}

    # -------------------- SUBIDAS MÍTICAS --------------------
    rutas["alpe_dhuez"] = _puerto(
        "Alpe d'Huez", "13,8 km al 8,1% — las 21 curvas míticas del Tour.",
        [(2.0, 10.5), (2.0, 9.0), (3.0, 8.0), (3.0, 7.5), (2.0, 8.5), (1.8, 6.0)],
        altitud_base=720)

    rutas["mont_ventoux"] = _puerto(
        "Mont Ventoux", "El Gigante de la Provenza: 21 km al 7,5% hasta el desierto lunar.",
        [(5.0, 5.0), (4.0, 9.0), (4.0, 9.5), (4.0, 8.5), (4.0, 6.5)],
        altitud_base=300, temp=24.0, viento=2.0)

    rutas["angliru"] = _puerto(
        "Alto de l'Angliru", "12,5 km brutales al 10%, con rampas del 23,5% (Cueña les Cabres).",
        [(3.0, 7.5), (2.5, 9.0), (1.5, 13.5), (1.0, 17.5), (2.0, 12.0),
         (1.0, 21.0), (1.5, 8.0)],
        altitud_base=300)

    rutas["lagos_covadonga"] = _puerto(
        "Lagos de Covadonga", "12,2 km al 7,2% con La Huesera (12-15%) y el respiro de Mirador.",
        [(3.5, 7.0), (2.0, 9.5), (1.5, 13.0), (1.5, -1.5), (2.0, 11.0), (1.7, 7.0)],
        altitud_base=130, temp=16.0)

    rutas["mortirolo"] = _puerto(
        "Passo del Mortirolo", "12,4 km al 10,5%; uno de los más duros de Europa.",
        [(2.0, 9.0), (3.0, 12.0), (3.0, 11.5), (2.4, 10.0), (2.0, 9.5)],
        altitud_base=500)

    rutas["zoncolan"] = _puerto(
        "Monte Zoncolan", "10,1 km al 11,9%; el muro del Giro.",
        [(2.0, 8.0), (3.0, 13.0), (3.0, 14.0), (2.1, 11.0)],
        altitud_base=600)

    rutas["stelvio"] = _puerto(
        "Passo dello Stelvio", "21,5 km al 7,1% y 48 curvas hasta 2.758 m.",
        [(5.0, 6.0), (5.0, 7.5), (5.0, 8.0), (4.0, 7.5), (2.5, 6.0)],
        altitud_base=1250, temp=12.0)

    rutas["tourmalet"] = _puerto(
        "Col du Tourmalet", "19 km al 7,4%; el coloso de los Pirineos.",
        [(4.0, 6.0), (5.0, 7.5), (5.0, 8.5), (3.0, 8.0), (2.0, 6.5)],
        altitud_base=850, temp=15.0)

    # -------------------- ETAPA LLANA --------------------
    llano = [Segmento(20000, 0.0, 60), Segmento(4000, 0.012, 70),
             Segmento(3000, -0.012, 60), Segmento(70000, 0.0, 50),
             Segmento(3000, 0.0, 50)]  # último km llano para el sprint
    rutas["etapa_llana"] = Ruta(
        "Etapa llana del Tour", TipoRuta.LLANA,
        "100 km de transición para un final masivo al sprint.",
        llano, viento_ms=1.5, temperatura_c=26.0)

    # -------------------- CONTRARRELOJ --------------------
    crono = [Segmento(12000, 0.0, 80), Segmento(3000, 0.02, 90),
             Segmento(3000, -0.02, 80), Segmento(12000, 0.0, 70)]
    rutas["crono_llana"] = Ruta(
        "Contrarreloj individual (30 km)", TipoRuta.CRONO,
        "Crono mayormente llana con una cota intermedia. Posición aero clave.",
        crono, viento_ms=1.0, temperatura_c=22.0)

    # -------------------- MEDIA MONTAÑA --------------------
    media = [Segmento(15000, 0.0, 200), Segmento(6000, 0.055, 250),
             Segmento(4000, -0.05, 500), Segmento(8000, 0.0, 300),
             Segmento(5000, 0.06, 350), Segmento(7000, -0.045, 600),
             Segmento(10000, 0.005, 350)]
    rutas["media_montana"] = Ruta(
        "Etapa de media montaña", TipoRuta.MEDIA_MONTANA,
        "Sube y baja constante: terreno de fugas y clasicómanos.",
        media, viento_ms=0.5, temperatura_c=21.0)

    # -------------------- MONUMENTOS / CLÁSICAS --------------------
    # París-Roubaix (pavé)
    pave = [Segmento(40000, 0.0, 50)]
    for _ in range(8):
        pave += [Segmento(2500, 0.0, 50, pave=True), Segmento(5000, 0.005, 50)]
    rutas["paris_roubaix"] = Ruta(
        "París-Roubaix", TipoRuta.CLASICA_PAVE,
        "El Infierno del Norte: sectores de adoquín que premian técnica y potencia.",
        pave, viento_ms=2.5, temperatura_c=12.0)

    # Tour de Flandes (muros cortos)
    flandes = [Segmento(30000, 0.0, 30)]
    for _ in range(6):
        flandes += [Segmento(0.4 * 1000, 0.12, 40, pave=True),
                    Segmento(6000, 0.0, 30)]
    rutas["tour_flandes"] = Ruta(
        "Tour de Flandes", TipoRuta.CLASICA_PAVE,
        "Muros cortos y empinados sobre adoquín: explosividad repetida.",
        flandes, viento_ms=2.0, temperatura_c=13.0)

    # Milán-San Remo (larga, Poggio final)
    msr = [Segmento(120000, 0.0, 50), Segmento(5000, 0.04, 120),
           Segmento(3000, -0.04, 50), Segmento(3700, 0.04, 160),  # Cipressa
           Segmento(4000, -0.03, 40), Segmento(3700, 0.038, 160),  # Poggio
           Segmento(3000, -0.05, 20)]                              # bajada a meta
    rutas["milan_sanremo"] = Ruta(
        "Milán-San Remo", TipoRuta.MONUMENTO,
        "La Classicissima: 290 km y decisión en Cipressa y Poggio.",
        msr, viento_ms=1.0, temperatura_c=17.0)

    # Lieja-Bastoña-Lieja (Ardenas)
    lbl = [Segmento(60000, 0.0, 200)]
    for pct in (0.10, 0.09, 0.11, 0.085, 0.10):
        lbl += [Segmento(1800, pct, 300), Segmento(8000, -0.01, 250)]
    rutas["lieja"] = Ruta(
        "Lieja-Bastoña-Lieja", TipoRuta.CLASICA_ARDENAS,
        "La Decana: sucesión de cotas que desgastan; final para puncheurs.",
        lbl, viento_ms=1.0, temperatura_c=14.0)

    # Giro de Lombardía
    lomb = [Segmento(80000, 0.0, 200), Segmento(10000, 0.06, 600),
            Segmento(8000, -0.05, 250), Segmento(9000, 0.055, 500),
            Segmento(6000, -0.06, 200), Segmento(4000, 0.05, 300),
            Segmento(5000, -0.04, 150)]
    rutas["lombardia"] = Ruta(
        "Giro de Lombardía", TipoRuta.MONUMENTO,
        "La clásica de las hojas muertas: largas cotas, terreno de escaladores.",
        lomb, viento_ms=0.5, temperatura_c=15.0)

    return rutas


def obtener(nombre: str) -> Ruta:
    b = biblioteca()
    if nombre not in b:
        raise KeyError(f"Ruta '{nombre}' no encontrada. Disponibles: {list(b)}")
    return b[nombre]
