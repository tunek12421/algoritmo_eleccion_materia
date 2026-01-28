"""Funciones para cargar y guardar datos."""

import json
from pathlib import Path
from typing import Optional, Set, List, Dict
from ..models import Carrera, Materia


class CarreraLoader:
    """Carga y guarda carreras desde/hacia archivos JSON."""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.carreras_dir = data_dir / "carreras"
        self.carreras_dir.mkdir(parents=True, exist_ok=True)

    def guardar(self, carrera: Carrera) -> Path:
        """Guarda una carrera en un archivo JSON."""
        filename = f"{carrera.codigo.lower()}.json"
        filepath = self.carreras_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(carrera.to_dict(), f, ensure_ascii=False, indent=2)

        return filepath

    def cargar(self, codigo: str) -> Optional[Carrera]:
        """Carga una carrera desde un archivo JSON."""
        filename = f"{codigo.lower()}.json"
        filepath = self.carreras_dir / filename

        if not filepath.exists():
            return None

        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        return Carrera.from_dict(data)

    def listar(self) -> List[str]:
        """Lista los códigos de todas las carreras disponibles."""
        carreras = []
        for filepath in self.carreras_dir.glob("*.json"):
            carreras.append(filepath.stem.upper())
        return sorted(carreras)

    def existe(self, codigo: str) -> bool:
        """Verifica si una carrera existe."""
        filename = f"{codigo.lower()}.json"
        filepath = self.carreras_dir / filename
        return filepath.exists()


class ProgresoEstudiante:
    """Gestiona el progreso del estudiante (materias aprobadas)."""

    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path.home() / ".sistema_eleccion"
        self.config_dir = config_dir
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.progreso_file = self.config_dir / "progreso.json"
        self._data: Dict = self._cargar()

    def _cargar(self) -> Dict:
        """Carga el progreso desde el archivo."""
        if not self.progreso_file.exists():
            return {"carrera_activa": None, "aprobadas": []}

        with open(self.progreso_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _guardar(self) -> None:
        """Guarda el progreso en el archivo."""
        with open(self.progreso_file, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    @property
    def carrera_activa(self) -> Optional[str]:
        """Obtiene el código de la carrera activa."""
        return self._data.get("carrera_activa")

    @carrera_activa.setter
    def carrera_activa(self, codigo: str) -> None:
        """Establece la carrera activa."""
        self._data["carrera_activa"] = codigo
        self._guardar()

    @property
    def aprobadas(self) -> Set[str]:
        """Obtiene el conjunto de materias aprobadas."""
        return set(self._data.get("aprobadas", []))

    def aprobar(self, *codigos: str) -> None:
        """Marca materias como aprobadas."""
        aprobadas = set(self._data.get("aprobadas", []))
        for codigo in codigos:
            aprobadas.add(codigo.upper())
        self._data["aprobadas"] = sorted(list(aprobadas))
        self._guardar()

    def desaprobar(self, *codigos: str) -> None:
        """Quita materias de las aprobadas."""
        aprobadas = set(self._data.get("aprobadas", []))
        for codigo in codigos:
            aprobadas.discard(codigo.upper())
        self._data["aprobadas"] = sorted(list(aprobadas))
        self._guardar()

    def reiniciar(self) -> None:
        """Reinicia todo el progreso."""
        self._data = {"carrera_activa": None, "aprobadas": []}
        self._guardar()

    def estadisticas(self, total_materias: int) -> Dict:
        """Calcula estadísticas del progreso."""
        aprobadas = len(self.aprobadas)
        return {
            "aprobadas": aprobadas,
            "pendientes": total_materias - aprobadas,
            "porcentaje": round((aprobadas / total_materias) * 100, 1) if total_materias > 0 else 0,
        }
