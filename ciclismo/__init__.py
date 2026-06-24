"""
Simulador histórico de ciclismo profesional.
Paquete `ciclismo`: motor físico-fisiológico + táctica + Monte Carlo.
"""
from .modelos import (Ciclista, Atributos, PerfilPotencia, Personalidad,
                      Ruta, Segmento, TipoRuta)
from .base_datos import BaseDatos
from .simulador import simular, Resultado, formato_tiempo
from .montecarlo import monte_carlo, ranking_goat
from . import rutas, graficos, replay

__all__ = ["Ciclista", "Atributos", "PerfilPotencia", "Personalidad",
           "Ruta", "Segmento", "TipoRuta", "BaseDatos", "simular",
           "Resultado", "formato_tiempo", "monte_carlo", "ranking_goat",
           "rutas", "graficos", "replay"]
__version__ = "0.1.0"
