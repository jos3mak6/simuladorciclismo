import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ciclismo.base_datos import BaseDatos
from ciclismo import rutas, simular, formato_tiempo

db = BaseDatos("data/ciclistas.db").sembrar_si_vacia()
def get(*n): return [db.obtener(x) for x in n]

print("=== ANGLIRU: escaladores vs sprinter (debe ganar escalador) ===")
r = simular(get("Tadej Pogačar","Marco Pantani","Jonas Vingegaard","Mark Cavendish","Miguel Induráin"),
            rutas.obtener("angliru"), semilla=1)
for rc in r.clasificacion:
    print(f"  {rc.posicion}. {rc.nombre:20s} {formato_tiempo(rc.tiempo_s):>9s}  +{rc.gap_s:5.1f}s  Pmed {rc.pot_media:.0f}W")

print("\n=== ETAPA LLANA (sprint): debe ganar un sprinter ===")
r = simular(get("Mark Cavendish","Mario Cipollini","Tadej Pogačar","Marco Pantani","Peter Sagan"),
            rutas.obtener("etapa_llana"), semilla=2)
for rc in r.clasificacion:
    print(f"  {rc.posicion}. {rc.nombre:20s} {formato_tiempo(rc.tiempo_s):>9s}  +{rc.gap_s:5.1f}s")

print("\n=== CRONO 30km: debe ganar un crono (Induráin/Cancellara/Evenepoel) ===")
r = simular(get("Miguel Induráin","Fabian Cancellara","Remco Evenepoel","Marco Pantani","Mark Cavendish"),
            rutas.obtener("crono_llana"), semilla=3)
for rc in r.clasificacion:
    print(f"  {rc.posicion}. {rc.nombre:20s} {formato_tiempo(rc.tiempo_s):>9s}  +{rc.gap_s:5.1f}s")

print("\n=== ALPE D'HUEZ tiempo plausible (~37-42 min top) ===")
r = simular(get("Tadej Pogačar","Marco Pantani"), rutas.obtener("alpe_dhuez"), semilla=4)
for rc in r.clasificacion:
    print(f"  {rc.posicion}. {rc.nombre:20s} {formato_tiempo(rc.tiempo_s):>9s}")
