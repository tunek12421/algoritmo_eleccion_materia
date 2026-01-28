from dataclasses import dataclass, field
from typing import List, Dict, Optional
from .materia import Materia


@dataclass
class Carrera:
    """Representa una carrera universitaria con su malla curricular."""

    codigo: str
    nombre: str
    sede: str
    total_semestres: int
    materias: List[Materia] = field(default_factory=list)

    def agregar_materia(self, materia: Materia) -> None:
        """Agrega una materia a la carrera."""
        if materia not in self.materias:
            self.materias.append(materia)

    def obtener_materia(self, codigo: str) -> Optional[Materia]:
        """Obtiene una materia por su código."""
        for materia in self.materias:
            if materia.codigo == codigo:
                return materia
        return None

    def obtener_materias_por_semestre(self, semestre: int) -> List[Materia]:
        """Obtiene todas las materias de un semestre específico."""
        return [m for m in self.materias if m.semestre_sugerido == semestre]

    def to_dict(self) -> dict:
        return {
            "codigo": self.codigo,
            "nombre": self.nombre,
            "sede": self.sede,
            "total_semestres": self.total_semestres,
            "materias": [m.to_dict() for m in self.materias],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Carrera":
        materias = [Materia.from_dict(m) for m in data.get("materias", [])]
        return cls(
            codigo=data["codigo"],
            nombre=data["nombre"],
            sede=data.get("sede", ""),
            total_semestres=data.get("total_semestres", 8),
            materias=materias,
        )

    def __repr__(self):
        return f"Carrera({self.codigo}: {self.nombre} - {len(self.materias)} materias)"
