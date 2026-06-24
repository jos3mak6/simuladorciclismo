"""
modelos.py
==========
Definiciones de datos centrales del simulador (dataclasses puras, sin lógica
de simulación). Todo el resto del proyecto depende de estas estructuras.

Filosofía del modelo
---------------------
El resultado de una carrera NO se decide con una "tirada de dados" sobre
atributos. Se decide con FÍSICA. Por eso cada ciclista guarda dos bloques:

  1) Datos FISIOLÓGICOS reales que alimentan el motor físico
     (masa, perfil de potencia-duración). Esto es lo que de verdad
     determina quién llega antes.

  2) Atributos descriptivos 0-100 que alimentan la TÁCTICA y la IA
     (cuándo atacar, agresividad, técnica en descenso, colocación...),
     y que modulan parámetros físicos secundarios (CdA, Crr).

Así, que Pantani escale mejor que Cipollini no está "hardcodeado":
emerge de que Pantani pesa 57 kg con ~6,2 W/kg y Cipollini 84 kg con ~4 W/kg.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


# ---------------------------------------------------------------------------
# Personalidades tácticas
# ---------------------------------------------------------------------------
class Personalidad(str, Enum):
    ATACANTE = "atacante"
    CONSERVADOR = "conservador"
    CONTRARRELOJISTA = "contrarrelojista"
    ESCALADOR_PURO = "escalador_puro"
    SPRINTER = "sprinter"
    CLASICOMANO = "clasicomano"


# ---------------------------------------------------------------------------
# Atributos descriptivos (0-100) -> alimentan táctica y modulan física menor
# ---------------------------------------------------------------------------
@dataclass
class Atributos:
    escalada: int
    contrarreloj: int
    sprint: int
    resistencia: int
    recuperacion: int          # modula la velocidad de recarga de W'
    aerodinamica: int          # modula el CdA efectivo
    aceleracion: int
    descenso: int              # modula la velocidad máxima segura en bajada
    tecnica: int
    colocacion: int
    inteligencia_tactica: int
    regularidad: int           # menos varianza día a día
    agresividad: int           # propensión a atacar / a relevar
    trabajo_equipo: int


# ---------------------------------------------------------------------------
# Perfil de potencia-duración (vatios sostenibles a distintas duraciones)
# Es el corazón fisiológico: de aquí se derivan CP (potencia crítica) y W'.
# ---------------------------------------------------------------------------
@dataclass
class PerfilPotencia:
    p5s: float        # potencia neuromuscular (sprint puro)
    p1min: float      # capacidad anaeróbica
    p5min: float      # VO2max
    p20min: float     # umbral ~
    ftp: float        # potencia funcional de umbral (~1h)

    @property
    def vo2max_estimado(self) -> float:
        """VO2max (ml/kg/min) estimado desde la P5min relativa (aprox. de Storer)."""
        # Aproximación de divulgación; el motor no la usa para nada crítico.
        return self.p5min  # se divide por masa al consultarse (ver Ciclista)


# ---------------------------------------------------------------------------
# Ciclista
# ---------------------------------------------------------------------------
@dataclass
class Ciclista:
    nombre: str
    nacionalidad: str
    anio_mejor: int          # temporada de referencia (su mejor momento)
    edad: int
    altura_cm: float
    peso_kg: float
    personalidad: Personalidad
    atributos: Atributos
    potencia: PerfilPotencia
    nota: str = ""           # asterisco histórico, contexto, etc.

    # --- propiedades derivadas -------------------------------------------
    @property
    def masa_total_kg(self) -> float:
        """Masa del sistema corredor + bici + equipamiento (~8 kg)."""
        return self.peso_kg + 8.0

    @property
    def ftp_relativa(self) -> float:
        return self.potencia.ftp / self.peso_kg

    @property
    def vo2max(self) -> float:
        """ml/kg/min, estimación de divulgación (~10.8 * W5min/kg + 7)."""
        return 10.8 * (self.potencia.p5min / self.peso_kg) + 7.0

    @property
    def cda_base(self) -> float:
        """
        Área frontal aerodinámica (m^2) en posición sobre el manillar.
        Depende del tamaño corporal y se afina con el atributo aerodinámica.
        Rango típico pro: ~0.30 (aero) a ~0.40 (grande/poco aero).
        """
        # Escala con la superficie corporal (~altura*peso) y mejora con el atributo
        base = 0.32 + (self.altura_cm - 178) * 0.0018 + (self.peso_kg - 68) * 0.0009
        ajuste_aero = (50 - self.atributos.aerodinamica) * 0.0009
        return max(0.27, base + ajuste_aero)

    @property
    def cda_crono(self) -> float:
        """CdA en posición de contrarreloj (mucho más baja)."""
        return self.cda_base * (0.72 - self.atributos.aerodinamica * 0.0006)


# ---------------------------------------------------------------------------
# Terreno y rutas
# ---------------------------------------------------------------------------
class TipoRuta(str, Enum):
    LLANA = "llana"
    MEDIA_MONTANA = "media_montana"
    ALTA_MONTANA = "alta_montana"
    CRONO = "contrarreloj"
    CLASICA_PAVE = "clasica_pave"
    CLASICA_ARDENAS = "clasica_ardenas"
    MONUMENTO = "monumento"


@dataclass
class Segmento:
    """Un tramo homogéneo de la ruta."""
    longitud_m: float
    pendiente: float          # fracción (0.08 = 8%); negativa en bajada
    altitud_m: float = 200.0  # altitud media (afecta densidad del aire)
    pave: bool = False        # adoquín (penaliza Crr y exige técnica)

    @property
    def longitud_km(self) -> float:
        return self.longitud_m / 1000.0


@dataclass
class Ruta:
    nombre: str
    tipo: TipoRuta
    descripcion: str
    segmentos: list[Segmento] = field(default_factory=list)
    viento_ms: float = 0.0        # >0 viento de cara (de frente)
    temperatura_c: float = 20.0

    @property
    def distancia_km(self) -> float:
        return sum(s.longitud_m for s in self.segmentos) / 1000.0

    @property
    def desnivel_positivo_m(self) -> float:
        return sum(s.longitud_m * s.pendiente for s in self.segmentos if s.pendiente > 0)

    @property
    def pendiente_media(self) -> float:
        subidas = [s for s in self.segmentos if s.pendiente > 0]
        if not subidas:
            return 0.0
        d = sum(s.longitud_m for s in subidas)
        return sum(s.longitud_m * s.pendiente for s in subidas) / d if d else 0.0
