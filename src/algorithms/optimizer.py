"""Optimizador de trayectoria curricular."""

from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
import networkx as nx

from ..models import Carrera, Materia, MallaCurricular
from .critical_path import encontrar_camino_critico


@dataclass
class RecomendacionMateria:
    """Representa una recomendación de materia a cursar."""

    codigo: str
    nombre: str
    peso_desbloqueo: int
    en_camino_critico: bool
    semestre_sugerido: int
    prioridad: float
    materias_desbloqueadas: List[str]


class OptimizadorCurricular:
    """
    Optimizador que recomienda el orden óptimo para cursar materias.

    Prioriza materias que:
    1. Desbloquean más materias futuras (peso de desbloqueo)
    2. Están en el camino crítico
    3. Son de semestres anteriores (no saltar semestres innecesariamente)
    """

    # Pesos para la fórmula de prioridad
    PESO_DESBLOQUEO = 0.6
    PESO_CAMINO_CRITICO = 0.3
    PESO_SEMESTRE = 0.1

    def __init__(self, malla: MallaCurricular):
        self.malla = malla
        self._cache_camino_critico: Optional[Set[str]] = None
        self._cache_pesos: Dict[str, int] = {}

    @property
    def camino_critico(self) -> Set[str]:
        """Obtiene el camino crítico (con caché)."""
        if self._cache_camino_critico is None:
            camino = encontrar_camino_critico(self.malla.grafo)
            self._cache_camino_critico = set(camino)
        return self._cache_camino_critico

    def obtener_peso_desbloqueo(self, codigo: str) -> int:
        """Obtiene el peso de desbloqueo con caché."""
        if codigo not in self._cache_pesos:
            self._cache_pesos[codigo] = self.malla.calcular_peso_desbloqueo(codigo)
        return self._cache_pesos[codigo]

    def calcular_prioridad(self, materia: Materia) -> float:
        """
        Calcula la prioridad de una materia.

        Fórmula:
        prioridad = peso_desbloqueo * 0.6 + camino_critico * 0.3 + (10 - semestre) * 0.1
        """
        peso = self.obtener_peso_desbloqueo(materia.codigo)
        en_critico = materia.codigo in self.camino_critico

        prioridad = (
            peso * self.PESO_DESBLOQUEO +
            (10 if en_critico else 0) * self.PESO_CAMINO_CRITICO +
            (10 - materia.semestre_sugerido) * self.PESO_SEMESTRE
        )

        return prioridad

    def obtener_materias_disponibles(self, aprobadas: Set[str]) -> List[Materia]:
        """
        Obtiene las materias que el estudiante puede cursar.
        """
        disponibles = []

        for materia in self.malla.carrera.materias:
            # Ya aprobada
            if materia.codigo in aprobadas:
                continue

            # Verificar prerequisitos
            prerequisitos_cumplidos = all(
                prereq in aprobadas
                for prereq in materia.prerequisitos
            )

            if prerequisitos_cumplidos:
                disponibles.append(materia)

        return disponibles

    def recomendar(
        self,
        aprobadas: Set[str],
        top_n: int = 5
    ) -> List[RecomendacionMateria]:
        """
        Genera recomendaciones ordenadas por prioridad.
        """
        disponibles = self.obtener_materias_disponibles(aprobadas)

        if not disponibles:
            return []

        recomendaciones = []

        for materia in disponibles:
            peso = self.obtener_peso_desbloqueo(materia.codigo)
            en_critico = materia.codigo in self.camino_critico
            prioridad = self.calcular_prioridad(materia)

            # Obtener materias que desbloquea directamente
            desbloqueadas = self.malla.obtener_dependientes(materia.codigo)

            recomendaciones.append(RecomendacionMateria(
                codigo=materia.codigo,
                nombre=materia.nombre,
                peso_desbloqueo=peso,
                en_camino_critico=en_critico,
                semestre_sugerido=materia.semestre_sugerido,
                prioridad=prioridad,
                materias_desbloqueadas=desbloqueadas,
            ))

        # Ordenar por prioridad descendente
        recomendaciones.sort(key=lambda r: r.prioridad, reverse=True)

        return recomendaciones[:top_n]

    def generar_proyeccion(self, aprobadas: Set[str]) -> List[RecomendacionMateria]:
        """
        Genera el orden óptimo completo para cursar todas las materias restantes.
        Simula el proceso de aprobación materia por materia.
        """
        proyeccion = []
        aprobadas_simuladas = aprobadas.copy()
        total_materias = len(self.malla.carrera.materias)

        while len(aprobadas_simuladas) < total_materias:
            recomendaciones = self.recomendar(aprobadas_simuladas, top_n=1)

            if not recomendaciones:
                break

            mejor = recomendaciones[0]
            proyeccion.append(mejor)
            aprobadas_simuladas.add(mejor.codigo)

        return proyeccion

    def obtener_progreso(self, aprobadas: Set[str]) -> Dict:
        """Calcula el progreso del estudiante."""
        total = len(self.malla.carrera.materias)
        aprobadas_count = len(aprobadas)

        return {
            "total_materias": total,
            "materias_aprobadas": aprobadas_count,
            "materias_pendientes": total - aprobadas_count,
            "porcentaje_avance": round((aprobadas_count / total) * 100, 1) if total > 0 else 0,
            "meses_restantes": total - aprobadas_count,  # 1 materia por mes
        }
