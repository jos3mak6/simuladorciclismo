# 🚴 Simulador Histórico de Ciclismo Profesional

Un simulador que enfrenta a ciclistas de **cualquier época** (cada uno en su
mejor momento) sobre recorridos reales y decide quién ganaría… pero **sin
tiradas de dados sobre estadísticas**: el resultado **emerge de la física y la
fisiología reales** de cada corredor. Inspirado en *Pro Cycling Manager*, pero
con un motor de simulación basado en ciencia del rendimiento.

¿Quién ganaría un Angliru entre Pantani y Pogačar? ¿Aguantaría Induráin la rueda
de Vingegaard en el Tourmalet, o le sacaría dos minutos en una crono? Este
proyecto responde a esas preguntas simulando segundo a segundo la carrera.

## 🌐 Aplicación web interactiva (lo más rápido para empezar)

```bash
python server.py
```

Eso arranca un servidor local y abre el navegador en `http://localhost:8000`.
Desde ahí, **eliges la etapa y los corredores con el ratón, pulsas «Simular» y
ves la carrera animada**: los corredores suben por el perfil del puerto (coloreado
por dureza, estilo road-book), con la clasificación reordenándose en vivo y las
barras de potencia y de reserva anaeróbica (W′). También puedes pedir las
probabilidades de victoria (Monte Carlo) de ese mismo grupo.

No necesita instalar nada: el servidor usa **solo la biblioteca estándar de
Python**. El motor de simulación corre en el servidor y el navegador solo pinta.

### Publicarla en internet (Render)

Como la app necesita un proceso Python vivo (el motor simula en cada carrera),
**no sirve un hosting solo-estático como Netlify**; sí encaja en
[Render](https://render.com), que ejecuta servicios web en Python. Y como el
propio `server.py` ya sirve la web *y* la API, **basta con desplegar este
proyecto entero como un único servicio** (no hace falta separar frontend y
backend).

Pasos:

1. Sube el proyecto a un repositorio de GitHub.
2. En Render, pulsa «New +» → «Blueprint» y apunta a tu repositorio. Render
   detectará el archivo `render.yaml` incluido y creará el servicio solo.
   (Alternativa manual: «New +» → «Web Service», *Build Command* vacío,
   *Start Command* `python server.py`.)
3. En un par de minutos tendrás una URL pública `https://…onrender.com` que
   puedes compartir.

El servidor lee el puerto de la variable de entorno `PORT` y escucha en
`0.0.0.0` automáticamente, sin que tengas que tocar nada.

Detalles del plan gratuito de Render a tener en cuenta: el servicio **se
duerme tras 15 minutos sin visitas** y la primera petición tras dormirse tarda
**~30-60 s** en despertar (las siguientes van normales); el plan gratuito da
horas de sobra para tener una app encendida. El disco es efímero, pero aquí da
igual: la base de datos se vuelve a sembrar sola en cada arranque.

---

## ¿Por qué es distinto? El resultado emerge, no se decide

La mayoría de los juegos de gestión deciden las carreras tirando dados sobre
atributos (escalada 95 vs 88 → gana el de 95). Aquí no. Cada corredor tiene un
**perfil de potencia real** (lo que puede generar durante 5 s, 1 min, 5 min,
20 min y una hora) y una **masa**. El motor resuelve, en cada instante, la
**ecuación de potencia del ciclismo**:

```
P · η = [ F_gravedad + F_rodadura + F_aerodinámica ] · v
```

De ahí emerge todo, sin trampas:

- En **alta montaña** domina la gravedad (`m·g·sin θ`): manda la potencia por
  kilo. Por eso un escalador puro de 60 kg bate a un rouleur de 80 kg aunque
  este genere más vatios absolutos.
- En **llano y contrarreloj** domina la aerodinámica (`½·ρ·CdA·v²`): mandan los
  vatios absolutos y la posición aero. Por eso Induráin gana las cronos.
- La **fatiga** se modela con el balance de **W′** (ver abajo): quien se pasa de
  su potencia crítica vacía el depósito y acaba pagándolo.

---

## El modelo científico

### 1. Potencia Crítica (CP) y W′

Cada corredor se caracteriza por dos parámetros derivados de su perfil:

- **CP** (*Critical Power*): la potencia teóricamente sostenible de forma casi
  indefinida (muy ligada al FTP). Es el "motor de fondo".
- **W′** (*W-prime*): la reserva de energía anaeróbica por encima de CP, en
  julios. Es el "depósito de turbo" para ataques y sprints.

### 2. Balance de W′ (modelo de Skiba)

Durante la carrera llevamos la cuenta del depósito con el modelo de
**W′ balance** de Skiba et al. (2012): cuando el corredor pedalea por encima de
su CP, gasta W′; cuando baja de CP, lo recupera de forma exponencial con una
constante de tiempo τ que depende de lo lejos que esté de su CP. Si el depósito
llega a cero, sobreviene la **pájara**: la potencia disponible se desploma.

### 3. Física del ciclismo

El módulo `fisica.py` resuelve la velocidad a partir de la potencia teniendo en
cuenta gravedad, rodadura (con penalización por adoquines en las clásicas,
amortiguada por la técnica) y resistencia aerodinámica, ajustando la **densidad
del aire** por altitud y temperatura (modelo ISA). Las bajadas tienen un tope de
velocidad según la habilidad de descenso del corredor.

### 4. Modelo de grupo y rebufo (cohesión del pelotón)

Cada paso de simulación, los corredores se agrupan por cercanía. En cada grupo:

- El de cabeza (**puller**) da la cara al viento y marca la velocidad del grupo.
- Los demás van **a rueda**, con ~40 % menos de arrastre aerodinámico.
- Un corredor solo se descuelga si **no puede sostener** la velocidad del grupo
  con la potencia que le queda.

De aquí emergen los dos comportamientos clásicos: en **llano** el pelotón llega
junto y todo se decide al **sprint**; en **montaña**, la pendiente rompe el grupo
y se impone la relación vatios/kilo.

### 5. Táctica e inteligencia de carrera

Los **atributos descriptivos** (0–100: agresividad, colocación, inteligencia
táctica, trabajo en equipo, descenso, técnica…) **no deciden** la carrera: rigen
la **táctica** (cuándo atacar, a qué ritmo subir, cómo gestionar el sprint) y
modulan parámetros físicos menores (CdA según la posición, Crr según la técnica
sobre pavé). La personalidad (atacante, escalador puro, sprinter, contrarrelojista,
clasicómano, conservador) define el carácter de cada corredor.

### 6. Forma del día y Monte Carlo

Cada simulación incorpora una **forma del día** acotada a ±15 % (menos dispersa
cuanto más regular es el corredor) más un pequeño ruido. Por eso **una sola
carrera no es definitiva**: para saber quién es realmente mejor se ejecuta el
modo **Monte Carlo** (cientos o miles de simulaciones) y se miden probabilidades
de victoria y podio.

---

## Arquitectura del proyecto

```
ciclismo_historico/
├── server.py               # Servidor web (stdlib): sirve la SPA + API de simulación
├── web/                    # Aplicación web (frontend)
│   ├── index.html          #   estructura de la página
│   ├── styles.css          #   estilos (tema "telemetría de carrera")
│   ├── app.js              #   selección de etapa/corredores y llamadas a la API
│   └── player.js           #   reproductor animado de la carrera
├── main.py                 # CLI interactiva (menús)
├── ejemplos.py             # Demos: enfrentamientos históricos célebres
├── visualizar.py           # Genera un reproductor web en un HTML autónomo
├── requirements.txt
├── README.md
├── data/                   # Base de datos SQLite + gráficos/replays generados
└── ciclismo/               # Paquete principal (motor, solo biblioteca estándar)
    ├── modelos.py          # Dataclasses: Ciclista, Atributos, Ruta, Segmento…
    ├── fisiologia.py       # CP, W′ y balance de W′ (Skiba)
    ├── fisica.py           # Ecuación de potencia → velocidad
    ├── tactica.py          # IA: qué potencia intenta cada corredor y cuándo ataca
    ├── simulador.py        # Motor de carrera: bucle temporal + modelo de grupo
    ├── montecarlo.py       # N simulaciones + ranking GOAT
    ├── graficos.py         # Paneles de análisis PNG (matplotlib, opcional)
    ├── replay.py           # Exporta el "replay" e inyecta el visor HTML
    ├── base_datos.py       # Persistencia SQLite
    ├── corredores_seed.py  # Plantilla inicial de 20 ciclistas históricos
    └── assets/
        └── visor.html      # Plantilla del reproductor web autónomo
```

Las tres formas de usarlo: la **web interactiva** (`server.py`), la **CLI de
terminal** (`main.py`) y el **visor en un HTML autónomo** (`visualizar.py`, ideal
para compartir o subir a Netlify). Todas comparten el mismo motor `ciclismo/`.

El diseño es **modular y desacoplado**: la física no sabe de táctica, la táctica
no sabe de gráficos, y la base de datos es intercambiable. Esto facilita ampliar
el simulador o reutilizar el motor desde otra interfaz.

---

## Instalación y uso

Requiere **Python 3.10 o superior**. El motor de simulación funciona solo con la
biblioteca estándar; `matplotlib` y `numpy` solo hacen falta para los gráficos.

```bash
# (opcional) entorno virtual
python -m venv .venv && source .venv/bin/activate

# lanzar la aplicación web interactiva (no necesita instalar nada)
python server.py

# alternativa por terminal
python main.py

# o ver directamente las demostraciones
python ejemplos.py            # todas
python ejemplos.py 3          # solo el ejemplo nº 3 (sprint en llano)

# dependencias OPCIONALES, solo para exportar los gráficos PNG de análisis
pip install -r requirements.txt
```

La primera ejecución crea y siembra automáticamente la base de datos
`data/ciclistas.db` con los 20 corredores iniciales.

### Qué ofrece la CLI (`main.py`)

1. **Simular una carrera** — elige corredores y recorrido, ve la clasificación
   con tiempos, potencia media y energía gastada, y genera un **gráfico de
   análisis** (perfil, velocidad, potencia, balance de W′ y clasificación).
2. **Probabilidades (Monte Carlo)** — 100 / 1 000 / 10 000 simulaciones de una
   carrera para ver probabilidades de victoria y podio.
3. **Modo GOAT** — un calendario variado (montaña, crono, llano, clásicas) se
   simula muchas veces y se reparten puntos por posición. Premia la
   **versatilidad**: el mejor de la historia es quien rinde en todos los terrenos.
4. **Reproductor web (HTML animado)** — genera un archivo `.html` autónomo que
   **anima la carrera** sobre el perfil de la etapa, con clasificación en vivo,
   potencia y reserva anaeróbica (W′) en tiempo real. Ver más abajo.
5. **Ver plantilla** — la lista de corredores con su FTP y su CP por kilo.

### Reproductor web de la carrera 🎬

Además de los gráficos estáticos, puedes **ver la carrera animada en el
navegador**. El motor de Python exporta el "replay" (la trayectoria de cada
corredor segundo a segundo) y lo inyecta en una página HTML autónoma, sin
dependencias externas: los corredores se mueven por el perfil del puerto, la
clasificación se reordena en vivo y se ven las barras de potencia y de W′.

```bash
# demo rápida (Angliru con varios escaladores), se abre solo en el navegador
python visualizar.py angliru Pantani Pogačar Vingegaard Induráin

# cualquier recorrido y corredores (basta parte del nombre)
python visualizar.py crono_llana Induráin Cancellara Evenepoel
python visualizar.py etapa_llana            # con todos los corredores

# guardar en una ruta concreta sin abrir el navegador
python visualizar.py --salida data/duelo.html --no-abrir alpe_dhuez Hinault Pogačar
```

El archivo generado (`data/replay.html` por defecto) es **un único HTML** que
puedes abrir con doble clic, enviar a alguien o **subir tal cual a un hosting
estático** (Netlify, GitHub Pages…). Desde la CLI, la opción 4 hace lo mismo de
forma interactiva. El reproductor lleva controles de reproducción, velocidad
(×5 … ×120) y una barra de tiempo para moverte por la carrera.

---

## La plantilla de corredores

20 nombres legendarios de varias épocas: Merckx, Hinault, Induráin, Pantani,
Contador, Froome, Pogačar, Vingegaard, Roglič, Evenepoel, Quintana, Valverde,
Joaquim Rodríguez, Ullrich, Sagan, Cavendish, Cipollini, Cancellara, Boonen y
también Lance Armstrong.

> **⚠️ Sobre los datos de potencia.** Salvo en los corredores muy recientes, los
> ciclistas históricos no compitieron con potenciómetro. Los perfiles de potencia
> de este proyecto son **aproximaciones razonadas** a partir de marcas en puertos
> conocidos, peso, palmarés y estimaciones publicadas; **no son datos oficiales**.
> El objetivo es la **plausibilidad relativa**, no la exactitud histórica.
>
> **Sobre Lance Armstrong.** Se incluye únicamente como dato histórico. Sus siete
> Tours (1999–2005) fueron **anulados por la USADA en 2012** por dopaje, y la UCI
> ratificó la sanción. Su presencia en el simulador es estrictamente deportiva y
> no implica reconocimiento de aquellos resultados.

---

## Cómo ampliar el proyecto

- **Añadir corredores**: edita `ciclismo/corredores_seed.py` (o usa
  `BaseDatos.guardar()` en caliente) con su masa y su perfil de potencia.
- **Añadir recorridos**: añade una `Ruta` con sus `Segmento` en
  `ciclismo/rutas.py`. Cada segmento tiene longitud, pendiente, altitud y si es
  de pavé.
- **Afinar la táctica**: toda la "inteligencia" vive en `ciclismo/tactica.py`,
  aislada del motor físico.
- **Ejecutar la validación**: `python tests/test_validacion.py` comprueba que
  en montaña ganan los escaladores, en crono los especialistas y en llano se
  llega al sprint en grupo.

### Ideas para seguir ampliando

La aplicación web ya está aquí (`server.py` + `web/`). A partir de ella, algunas
extensiones naturales: simulación en streaming (ver la carrera "en directo"
mientras el servidor la calcula, vía Server-Sent Events), un modo carrera por
etapas/temporada con clasificación general acumulada, un editor de corredores y
rutas desde el navegador, y desplegar el frontend estático (la carpeta `web/`
con un replay pregenerado) en un hosting como Netlify. El formato de datos del
reproductor (`replay.datos_replay`) es el contrato sobre el que construir todo
esto.

---

## Licencia y propósito

Proyecto educativo y recreativo. Combina modelos publicados de fisiología del
ejercicio con física newtoniana básica para explorar, de forma divertida y
razonada, esos debates de "¿quién habría ganado?" que no tienen respuesta
definitiva… pero sí una simulación con la que discutir.
