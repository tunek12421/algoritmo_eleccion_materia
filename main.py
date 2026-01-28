#!/usr/bin/env python3
"""
Sistema de Optimización de Trayectoria Curricular
UPDS - Universidad Privada Domingo Savio

Uso:
    python main.py siguiente          # Recomienda la siguiente materia
    python main.py estado             # Muestra progreso
    python main.py proyeccion         # Orden óptimo completo
    python main.py carrera list       # Lista carreras
    python main.py materia list       # Lista materias
"""

from src.cli.commands import app

if __name__ == "__main__":
    app()
