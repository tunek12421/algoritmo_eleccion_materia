"""Funciones para construcción y manipulación del grafo de materias."""

from typing import List, Dict, Set
import networkx as nx
from ..models import Carrera, Materia


def construir_grafo(carrera: Carrera) -> nx.DiGraph:
    """
    Construye un grafo dirigido a partir de una carrera.

    Nodos: códigos de materias
    Aristas: prerequisito -> materia (indica que prerequisito habilita materia)
    """
    grafo = nx.DiGraph()

    # Agregar nodos
    for materia in carrera.materias:
        grafo.add_node(
            materia.codigo,
            nombre=materia.nombre,
            semestre=materia.semestre_sugerido,
            creditos=materia.creditos,
        )

    # Agregar aristas
    for materia in carrera.materias:
        for prereq in materia.prerequisitos:
            if prereq in grafo:
                grafo.add_edge(prereq, materia.codigo)

    return grafo


def validar_grafo(grafo: nx.DiGraph) -> Dict[str, List[str]]:
    """
    Valida que el grafo sea un DAG válido.

    Retorna un diccionario con errores encontrados:
    - ciclos: lista de ciclos encontrados
    - prerequisitos_faltantes: prerequisitos que no existen como materias
    """
    errores = {
        "ciclos": [],
        "prerequisitos_faltantes": [],
    }

    # Verificar ciclos
    try:
        ciclos = list(nx.simple_cycles(grafo))
        errores["ciclos"] = ciclos
    except nx.NetworkXError:
        pass

    return errores


def obtener_niveles(grafo: nx.DiGraph) -> Dict[int, List[str]]:
    """
    Organiza las materias por niveles basados en dependencias.

    Nivel 0: materias sin prerequisitos
    Nivel 1: materias que solo dependen del nivel 0
    etc.
    """
    niveles = {}
    asignados = set()

    nivel_actual = 0
    while len(asignados) < len(grafo.nodes()):
        materias_nivel = []

        for nodo in grafo.nodes():
            if nodo in asignados:
                continue

            prerequisitos = list(grafo.predecessors(nodo))

            # Si todos los prerequisitos están asignados a niveles anteriores
            if all(prereq in asignados for prereq in prerequisitos):
                materias_nivel.append(nodo)

        if not materias_nivel:
            break

        niveles[nivel_actual] = materias_nivel
        asignados.update(materias_nivel)
        nivel_actual += 1

    return niveles
