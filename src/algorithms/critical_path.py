"""Algoritmos para encontrar el camino crítico en la malla curricular."""

from typing import List, Set, Tuple
import networkx as nx


def encontrar_camino_critico(grafo: nx.DiGraph) -> List[str]:
    """
    Encuentra el camino crítico (secuencia más larga de dependencias).

    El camino crítico representa la secuencia de materias que determina
    el tiempo mínimo para completar la carrera.
    """
    if not grafo.nodes():
        return []

    # Encontrar todos los caminos más largos usando programación dinámica
    # Calcular la longitud del camino más largo terminando en cada nodo

    # Orden topológico
    try:
        orden_topologico = list(nx.topological_sort(grafo))
    except nx.NetworkXUnfeasible:
        # Hay ciclos, no podemos calcular camino crítico
        return []

    # dist[nodo] = (longitud_max, predecesor)
    dist = {nodo: (0, None) for nodo in grafo.nodes()}

    for nodo in orden_topologico:
        for sucesor in grafo.successors(nodo):
            if dist[nodo][0] + 1 > dist[sucesor][0]:
                dist[sucesor] = (dist[nodo][0] + 1, nodo)

    # Encontrar el nodo con la distancia máxima
    nodo_final = max(dist.keys(), key=lambda x: dist[x][0])

    # Reconstruir el camino
    camino = []
    nodo_actual = nodo_final
    while nodo_actual is not None:
        camino.append(nodo_actual)
        nodo_actual = dist[nodo_actual][1]

    camino.reverse()
    return camino


def encontrar_todos_caminos_criticos(grafo: nx.DiGraph) -> List[List[str]]:
    """
    Encuentra todos los caminos de longitud máxima.
    Puede haber múltiples caminos críticos de igual longitud.
    """
    if not grafo.nodes():
        return []

    try:
        orden_topologico = list(nx.topological_sort(grafo))
    except nx.NetworkXUnfeasible:
        return []

    # Calcular longitud máxima para cada nodo
    dist = {nodo: 0 for nodo in grafo.nodes()}

    for nodo in orden_topologico:
        for sucesor in grafo.successors(nodo):
            dist[sucesor] = max(dist[sucesor], dist[nodo] + 1)

    longitud_max = max(dist.values()) if dist else 0

    # Encontrar todos los caminos de esa longitud
    caminos_criticos = []

    def buscar_caminos(nodo_actual: str, camino_actual: List[str], longitud_objetivo: int):
        if dist[nodo_actual] == 0 and len(camino_actual) == longitud_objetivo + 1:
            caminos_criticos.append(camino_actual[:])
            return

        for predecesor in grafo.predecessors(nodo_actual):
            if dist[predecesor] == dist[nodo_actual] - 1:
                camino_actual.insert(0, predecesor)
                buscar_caminos(predecesor, camino_actual, longitud_objetivo)
                camino_actual.pop(0)

    # Iniciar búsqueda desde nodos finales
    nodos_finales = [n for n in grafo.nodes() if dist[n] == longitud_max]
    for nodo_final in nodos_finales:
        buscar_caminos(nodo_final, [nodo_final], longitud_max)

    return caminos_criticos


def es_materia_critica(codigo: str, grafo: nx.DiGraph) -> bool:
    """Verifica si una materia está en algún camino crítico."""
    camino = encontrar_camino_critico(grafo)
    return codigo in camino
