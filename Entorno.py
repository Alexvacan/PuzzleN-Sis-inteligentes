# ******************************************************************
# * Clase: Entorno                                                 *
# * Autor: Victor Estevez                                          *
# * Version: v2023.03.29                                           *
# * Descripcion: Implementacion del entorno, proporciona           *
# *              percepciones a los agentes y ejecuta las acciones *
# *              de cada agente  que se encuentra en el            *
# ******************************************************************


class Entorno:

    def __init__(self):
        # podemos tener varios agetnes en el entorno
        self.__agentes = []

    # El entorno entrega percepciones (datos) del entorno
    def get_percepciones(self, agente):
        raise Exception("No existe implementacion")

    def get_agentes(self):
        return self.__agentes

    # todos los egentes ejecutan sus acciones en el entorno
    def ejecutar(self, agente):
        raise Exception("No existe implementacion")

    # percibo, llamo al programa agente ejecuto las acciones
    def evolucionar(self):
        if not self.finalizar():
            for agente in self.__agentes:
                self.get_percepciones(agente)
                self.ejecutar(agente)

    def run(self):
        while True:
            if self.finalizar():
                break
            self.evolucionar()

    def finalizar(self):
        return any(not agente.esta_habilitado() for agente in self.__agentes)

    def insertar(self, agente):
        self.__agentes.append(agente)
