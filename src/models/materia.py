from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Materia:
    """Representa una materia en la malla curricular."""

    codigo: str
    nombre: str
    semestre_sugerido: int
    creditos: int = 4
    prerequisitos: List[str] = field(default_factory=list)
    corequisitos: List[str] = field(default_factory=list)

    def __hash__(self):
        return hash(self.codigo)

    def __eq__(self, other):
        if isinstance(other, Materia):
            return self.codigo == other.codigo
        return False

    def to_dict(self) -> dict:
        return {
            "codigo": self.codigo,
            "nombre": self.nombre,
            "semestre_sugerido": self.semestre_sugerido,
            "creditos": self.creditos,
            "prerequisitos": self.prerequisitos,
            "corequisitos": self.corequisitos,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Materia":
        return cls(
            codigo=data["codigo"],
            nombre=data["nombre"],
            semestre_sugerido=data.get("semestre_sugerido", 1),
            creditos=data.get("creditos", 4),
            prerequisitos=data.get("prerequisitos", []),
            corequisitos=data.get("corequisitos", []),
        )

    def __repr__(self):
        return f"Materia({self.codigo}: {self.nombre})"
