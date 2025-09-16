# Puzzle8.py 
from Entorno import Entorno

class Puzzle8(Entorno):
    def __init__(self):
        super().__init__()

    def get_percepciones(self, agente):
        agente.programa()  # el agente ya hace todo

    def ejecutar(self, agente):
        acciones = agente.get_acciones()
        print("== PLAN ENCONTRADO ==")
        print("Pasos:", len(acciones)-1)
        for i in range(len(acciones)-1):
            print(f" {i:02d}: {acciones[i]} -> {acciones[i+1]}")
        mr = agente.get_medida_rendimiento()
        print(f"Costo total (movs): {mr['costo']}")
        print(f"Nodos expandidos: {mr['operaciones']}")
        print(f"Nodos generados: {mr.get('generados', 'N/A')}")
        print(f"Tiempo (s): {mr.get('tiempo', 0.0):.6f}")
        agente.inhabilitar()
