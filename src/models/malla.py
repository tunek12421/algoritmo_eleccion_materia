from typing import List, Dict, Set, Optional, Tuple
from .materia import Materia
from .carrera import Carrera
import networkx as nx


class MallaCurricular:
    """
    Representa la malla curricular como un grafo dirigido acíclico (DAG).
    Permite calcular dependencias y optimizar el orden de cursado.
    """

    def __init__(self, carrera: Carrera):
        self.carrera = carrera
        self.grafo: nx.DiGraph = nx.DiGraph()
        self._construir_grafo()

    def _construir_grafo(self) -> None:
        """Construye el grafo de dependencias."""
        # Agregar todos los nodos (materias)
        for materia in self.carrera.materias:
            self.grafo.add_node(
                materia.codigo,
                materia=materia,
                nombre=materia.nombre,
                semestre=materia.semestre_sugerido,
            )

        # Agregar aristas (prerrequisitos -> materia)
        for materia in self.carrera.materias:
            for prereq_codigo in materia.prerequisitos:
                if prereq_codigo in self.grafo:
                    # prereq habilita a materia
                    self.grafo.add_edge(prereq_codigo, materia.codigo)

    def obtener_prerequisitos(self, codigo: str) -> List[str]:
        """Obtiene los prerrequisitos directos de una materia."""
        if codigo not in self.grafo:
            return []
        return list(self.grafo.predecessors(codigo))

    def obtener_dependientes(self, codigo: str) -> List[str]:
        """Obtiene las materias que dependen directamente de esta."""
        if codigo not in self.grafo:
            return []
        return list(self.grafo.successors(codigo))

    def obtener_todos_dependientes(self, codigo: str) -> Set[str]:
        """
        Obtiene TODAS las materias que dependen de esta (directa e indirectamente).
        Esto representa el "peso de desbloqueo" de la materia.
        """
        if codigo not in self.grafo:
            return set()

        dependientes = set()
        cola = list(self.grafo.successors(codigo))

        while cola:
            dep = cola.pop(0)
            if dep not in dependientes:
                dependientes.add(dep)
                cola.extend(self.grafo.successors(dep))

        return dependientes

    def calcular_peso_desbloqueo(self, codigo: str) -> int:
        """Calcula cuántas materias desbloquea esta materia (peso de desbloqueo)."""
        return len(self.obtener_todos_dependientes(codigo))

    def obtener_camino_critico(self) -> List[str]:
        """
        Encuentra el camino crítico: la secuencia más larga de prerrequisitos.
        Las materias en este camino deben priorizarse.
        """
        if not self.grafo.nodes():
            return []

        # Encontrar el camino más largo en el DAG
        camino_mas_largo = []

        for nodo in self.grafo.nodes():
            # Calcular la longitud del camino más largo desde este nodo
            for destino in self.grafo.nodes():
                try:
                    for camino in nx.all_simple_paths(self.grafo, nodo, destino):
                        if len(camino) > len(camino_mas_largo):
                            camino_mas_largo = camino
                except nx.NetworkXNoPath:
                    continue

        return camino_mas_largo

    def obtener_materias_disponibles(self, aprobadas: Set[str]) -> List[str]:
        """
        Obtiene las materias que el estudiante puede cursar.
        Una materia está disponible si:
        - No ha sido aprobada
        - Todos sus prerrequisitos han sido aprobados
        """
        disponibles = []

        for codigo in self.grafo.nodes():
            if codigo in aprobadas:
                continue

            prerequisitos = self.obtener_prerequisitos(codigo)
            if all(prereq in aprobadas for prereq in prerequisitos):
                disponibles.append(codigo)

        return disponibles

    def recomendar_siguiente(
        self,
        aprobadas: Set[str],
        top_n: int = 5
    ) -> List[Tuple[str, Dict]]:
        """
        Recomienda las mejores materias para cursar a continuación.

        Retorna una lista de tuplas (codigo, info) ordenada por prioridad.
        info contiene: nombre, peso_desbloqueo, en_camino_critico, semestre
        """
        disponibles = self.obtener_materias_disponibles(aprobadas)

        if not disponibles:
            return []

        camino_critico = set(self.obtener_camino_critico())

        recomendaciones = []
        for codigo in disponibles:
            materia = self.grafo.nodes[codigo]["materia"]
            peso = self.calcular_peso_desbloqueo(codigo)
            en_critico = codigo in camino_critico

            # Calcular prioridad
            # Fórmula: peso_desbloqueo * 0.6 + camino_critico * 0.3 + (10 - semestre) * 0.1
            prioridad = (
                peso * 0.6 +
                (10 if en_critico else 0) * 0.3 +
                (10 - materia.semestre_sugerido) * 0.1
            )

            recomendaciones.append((
                codigo,
                {
                    "nombre": materia.nombre,
                    "peso_desbloqueo": peso,
                    "en_camino_critico": en_critico,
                    "semestre_sugerido": materia.semestre_sugerido,
                    "prioridad": prioridad,
                }
            ))

        # Ordenar por prioridad descendente
        recomendaciones.sort(key=lambda x: x[1]["prioridad"], reverse=True)

        return recomendaciones[:top_n]

    def generar_proyeccion_completa(self, aprobadas: Set[str]) -> List[str]:
        """
        Genera el orden óptimo para cursar TODAS las materias restantes.
        Utiliza ordenamiento topológico considerando prioridades.
        """
        restantes = set(self.grafo.nodes()) - aprobadas
        orden_optimo = []
        aprobadas_simuladas = aprobadas.copy()

        while restantes:
            # Obtener materias disponibles
            disponibles = []
            for codigo in restantes:
                prerequisitos = self.obtener_prerequisitos(codigo)
                if all(prereq in aprobadas_simuladas for prereq in prerequisitos):
                    disponibles.append(codigo)

            if not disponibles:
                break

            # Ordenar por peso de desbloqueo
            disponibles.sort(
                key=lambda c: self.calcular_peso_desbloqueo(c),
                reverse=True
            )

            # Tomar la mejor opción
            mejor = disponibles[0]
            orden_optimo.append(mejor)
            aprobadas_simuladas.add(mejor)
            restantes.remove(mejor)

        return orden_optimo

    def obtener_estadisticas(self) -> Dict:
        """Obtiene estadísticas de la malla curricular."""
        return {
            "total_materias": len(self.carrera.materias),
            "total_semestres": self.carrera.total_semestres,
            "materias_sin_prerequisitos": len([
                m for m in self.carrera.materias
                if not m.prerequisitos
            ]),
            "longitud_camino_critico": len(self.obtener_camino_critico()),
        }
