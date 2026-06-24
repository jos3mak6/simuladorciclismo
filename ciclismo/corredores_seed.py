"""
corredores_seed.py
===================
Base de datos inicial: 20 ciclistas en su mejor temporada.

IMPORTANTE sobre los datos
--------------------------
La mayoría de potencias reales del pelotón NO son públicas, y los corredores
históricos (Merckx, Hinault, Induráin) compitieron antes de los potenciómetros.
Por tanto, los valores de potencia son APROXIMACIONES RAZONADAS a partir de
rendimientos conocidos (tiempos en puertos, palmarés, especialidad y morfología),
calibradas para que el simulador produzca resultados creíbles. No son datos
oficiales medidos. Son fácilmente editables en este archivo o vía la BD.

Atributos en orden:
  escalada, contrarreloj, sprint, resistencia, recuperacion, aerodinamica,
  aceleracion, descenso, tecnica, colocacion, intel_tactica, regularidad,
  agresividad, trabajo_equipo
Potencia en orden: p5s, p1min, p5min, p20min, ftp
"""

from .modelos import (Ciclista, Atributos, PerfilPotencia, Personalidad)


def _c(nombre, nac, anio, edad, alt, peso, pers, attrs, pot, nota=""):
    return Ciclista(
        nombre=nombre, nacionalidad=nac, anio_mejor=anio, edad=edad,
        altura_cm=alt, peso_kg=peso, personalidad=pers,
        atributos=Atributos(*attrs), potencia=PerfilPotencia(*pot), nota=nota,
    )


def crear_base_inicial() -> list[Ciclista]:
    return [
        # ---------------- Grandes campeones históricos ----------------
        _c("Eddy Merckx", "Bélgica", 1972, 27, 184, 74, Personalidad.ATACANTE,
           (95, 96, 88, 99, 95, 82, 90, 88, 92, 90, 95, 96, 99, 70),
           (1350, 845, 522, 489, 462),
           "El Caníbal. Dominante en todo terreno; referencia del 'mejor de la historia'."),

        _c("Bernard Hinault", "Francia", 1982, 27, 174, 62, Personalidad.ATACANTE,
           (92, 93, 84, 95, 90, 80, 88, 90, 90, 88, 94, 90, 97, 72),
           (1250, 795, 469, 436, 412),
           "El Tejón. Todoterreno agresivo, gran crono y carácter."),

        _c("Miguel Induráin", "España", 1994, 30, 188, 80, Personalidad.CONTRARRELOJISTA,
           (88, 99, 70, 96, 92, 96, 78, 88, 90, 88, 90, 98, 74, 78),
           (1300, 845, 554, 521, 495),
           "Motor descomunal contra el crono; defendía el Tour controlando la montaña."),

        _c("Marco Pantani", "Italia", 1998, 28, 172, 57, Personalidad.ESCALADOR_PURO,
           (99, 70, 62, 90, 88, 70, 95, 92, 88, 80, 84, 76, 98, 60),
           (900, 575, 430, 397, 374),
           "Il Pirata. Escalador explosivo puro; demoledor en rampas duras."),

        _c("Lance Armstrong", "EE. UU.", 2004, 32, 177, 75, Personalidad.CONSERVADOR,
           (90, 92, 72, 96, 90, 86, 82, 84, 86, 90, 90, 92, 80, 80),
           (1150, 745, 514, 481, 456),
           "Incluido SOLO como dato histórico. Títulos del Tour anulados por dopaje (USADA, 2012)."),

        # ---------------- Escaladores / GC modernos ----------------
        _c("Alberto Contador", "España", 2009, 26, 176, 62, Personalidad.ATACANTE,
           (94, 88, 74, 92, 86, 80, 96, 90, 90, 86, 90, 84, 98, 74),
           (1000, 640, 458, 425, 402),
           "Pistolero. Ataques explosivos en montaña, danzarín sobre los pedales."),

        _c("Chris Froome", "Reino Unido", 2015, 30, 186, 69, Personalidad.CONSERVADOR,
           (92, 94, 64, 97, 88, 88, 80, 78, 84, 88, 90, 94, 78, 82),
           (1000, 675, 496, 463, 438),
           "Diésel de ritmo altísimo; gran crono y vatios sostenidos."),

        _c("Tadej Pogačar", "Eslovenia", 2024, 26, 176, 66, Personalidad.ATACANTE,
           (98, 92, 80, 96, 94, 86, 96, 92, 92, 90, 92, 90, 99, 76),
           (1100, 700, 490, 457, 432),
           "Fenómeno todoterreno; gana clásicas y grandes vueltas. Ataca de lejos."),

        _c("Jonas Vingegaard", "Dinamarca", 2023, 26, 175, 60, Personalidad.ESCALADOR_PURO,
           (97, 90, 66, 97, 92, 84, 86, 86, 86, 88, 90, 94, 84, 80),
           (950, 615, 454, 421, 398),
           "Escalador finísimo con gran crono; W/kg de élite."),

        _c("Primož Roglič", "Eslovenia", 2020, 30, 177, 65, Personalidad.CONTRARRELOJISTA,
           (95, 92, 78, 94, 86, 86, 92, 88, 88, 88, 88, 86, 86, 78),
           (1050, 685, 469, 436, 412),
           "Exsaltador de esquí; explosivo y gran crono."),

        _c("Remco Evenepoel", "Bélgica", 2023, 23, 171, 61, Personalidad.CONTRARRELOJISTA,
           (90, 97, 72, 94, 84, 90, 88, 80, 86, 86, 88, 88, 92, 76),
           (1100, 715, 458, 425, 402),
           "Crono espectacular para su tamaño; gana clásicas de las Ardenas y grandes vueltas."),

        _c("Nairo Quintana", "Colombia", 2016, 26, 167, 58, Personalidad.ESCALADOR_PURO,
           (97, 80, 60, 95, 90, 76, 84, 82, 84, 84, 86, 88, 86, 78),
           (880, 555, 432, 399, 376),
           "Escalador de altura; muy ligero y resistente en cotas largas."),

        _c("Alejandro Valverde", "España", 2018, 38, 178, 61, Personalidad.CLASICOMANO,
           (88, 84, 86, 94, 88, 82, 92, 88, 90, 92, 94, 90, 84, 80),
           (1150, 695, 436, 403, 380),
           "El Imbatido. Punchéur con sprint de grupo reducido; rey de las Ardenas."),

        _c("Joaquim Rodríguez", "España", 2013, 34, 169, 62, Personalidad.ATACANTE,
           (96, 76, 78, 90, 86, 76, 97, 84, 86, 88, 88, 84, 95, 76),
           (1050, 680, 436, 403, 380),
           "Purito. Acelerón letal en cotas cortas y empinadas."),

        _c("Jan Ullrich", "Alemania", 1997, 23, 183, 73, Personalidad.CONTRARRELOJISTA,
           (88, 95, 74, 95, 84, 90, 80, 86, 88, 86, 84, 88, 78, 78),
           (1250, 800, 514, 481, 456),
           "Motorazo de crono y ritmo; rival de época de Armstrong."),

        # ---------------- Clásicos / sprinters ----------------
        _c("Peter Sagan", "Eslovaquia", 2016, 26, 184, 78, Personalidad.CLASICOMANO,
           (78, 80, 94, 90, 88, 84, 90, 92, 95, 94, 92, 88, 90, 76),
           (1650, 945, 439, 406, 384),
           "Versátil total: sprint, pavé y media montaña. Tricampeón del mundo."),

        _c("Mark Cavendish", "Reino Unido", 2011, 26, 175, 70, Personalidad.SPRINTER,
           (60, 62, 58, 84, 82, 80, 98, 78, 88, 96, 86, 84, 76, 72),
           (1820, 800, 384, 351, 330),
           "Misil. El mejor rematador a meta de la historia; nulo en alta montaña."),

        _c("Mario Cipollini", "Italia", 1999, 32, 191, 84, Personalidad.SPRINTER,
           (58, 60, 56, 80, 78, 78, 96, 74, 86, 94, 82, 80, 78, 74),
           (1880, 845, 404, 371, 350),
           "Re Leone. Sprinter potentísimo y pesado; intratable en llano lanzado."),

        _c("Fabian Cancellara", "Suiza", 2010, 29, 186, 82, Personalidad.CONTRARRELOJISTA,
           (74, 96, 80, 92, 84, 92, 84, 88, 92, 88, 86, 88, 88, 76),
           (1400, 895, 524, 491, 466),
           "Spartacus. Crono y pavé descomunales; motor de gran potencia absoluta."),

        _c("Tom Boonen", "Bélgica", 2005, 24, 192, 82, Personalidad.CLASICOMANO,
           (70, 86, 90, 90, 84, 86, 90, 86, 94, 92, 90, 86, 88, 78),
           (1650, 915, 474, 441, 418),
           "Tornado. Rey del pavé con sprint potente; las clásicas del norte."),
    ]
