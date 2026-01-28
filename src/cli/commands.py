"""Comandos CLI para el sistema de optimización curricular."""

import typer
from pathlib import Path
from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from ..models import Carrera, Materia, MallaCurricular
from ..algorithms import OptimizadorCurricular
from ..data import CarreraLoader, ProgresoEstudiante

# Configuración
DATA_DIR = Path(__file__).parent.parent.parent / "data"
console = Console()

# Aplicación CLI
app = typer.Typer(
    name="malla",
    help="Sistema de Optimización de Trayectoria Curricular UPDS",
    add_completion=False,
)

# Sub-aplicaciones
carrera_app = typer.Typer(help="Gestión de carreras")
materia_app = typer.Typer(help="Gestión de materias")

app.add_typer(carrera_app, name="carrera")
app.add_typer(materia_app, name="materia")


def get_loader() -> CarreraLoader:
    return CarreraLoader(DATA_DIR)


def get_progreso() -> ProgresoEstudiante:
    return ProgresoEstudiante()


def get_carrera_activa() -> Optional[Carrera]:
    progreso = get_progreso()
    if not progreso.carrera_activa:
        return None
    return get_loader().cargar(progreso.carrera_activa)


# ================== COMANDOS PRINCIPALES ==================


@app.command()
def siguiente(
    top: int = typer.Option(5, "--top", "-t", help="Número de recomendaciones"),
):
    """Recomienda la siguiente mejor materia a cursar."""
    carrera = get_carrera_activa()
    if not carrera:
        console.print("[red]No hay carrera activa. Usa 'carrera usar <codigo>'[/red]")
        raise typer.Exit(1)

    progreso = get_progreso()
    malla = MallaCurricular(carrera)
    optimizador = OptimizadorCurricular(malla)

    recomendaciones = optimizador.recomendar(progreso.aprobadas, top_n=top)

    if not recomendaciones:
        console.print(Panel(
            "[green]¡Felicidades! Has completado todas las materias.[/green]",
            title="Carrera Completada",
            border_style="green",
        ))
        return

    # Mostrar recomendación principal
    mejor = recomendaciones[0]

    panel_content = Text()
    panel_content.append(f"1. {mejor.nombre}", style="bold cyan")
    if mejor.en_camino_critico:
        panel_content.append(" ⭐ CAMINO CRÍTICO", style="bold yellow")
    panel_content.append(f"\n   └─ Código: {mejor.codigo}")
    panel_content.append(f"\n   └─ Desbloquea: {mejor.peso_desbloqueo} materias")
    panel_content.append(f"\n   └─ Semestre sugerido: {mejor.semestre_sugerido}")

    if mejor.materias_desbloqueadas:
        desbloqueadas = ", ".join(mejor.materias_desbloqueadas[:3])
        if len(mejor.materias_desbloqueadas) > 3:
            desbloqueadas += f" (+{len(mejor.materias_desbloqueadas) - 3} más)"
        panel_content.append(f"\n   └─ Habilita: {desbloqueadas}")

    console.print(Panel(
        panel_content,
        title="[bold]PRÓXIMA MATERIA RECOMENDADA[/bold]",
        border_style="cyan",
        box=box.DOUBLE,
    ))

    # Mostrar otras opciones
    if len(recomendaciones) > 1:
        console.print("\n[dim]Otras opciones:[/dim]")
        for i, rec in enumerate(recomendaciones[1:], 2):
            critico = " ⭐" if rec.en_camino_critico else ""
            console.print(
                f"  {i}. {rec.nombre} [dim](desbloquea: {rec.peso_desbloqueo}){critico}[/dim]"
            )


@app.command()
def aprobar(
    materias: List[str] = typer.Argument(..., help="Códigos de materias aprobadas"),
):
    """Marca materias como aprobadas."""
    carrera = get_carrera_activa()
    if not carrera:
        console.print("[red]No hay carrera activa. Usa 'carrera usar <codigo>'[/red]")
        raise typer.Exit(1)

    progreso = get_progreso()
    codigos_validos = {m.codigo for m in carrera.materias}

    aprobadas = []
    no_encontradas = []

    for codigo in materias:
        codigo_upper = codigo.upper()
        if codigo_upper in codigos_validos:
            aprobadas.append(codigo_upper)
        else:
            no_encontradas.append(codigo)

    if aprobadas:
        progreso.aprobar(*aprobadas)
        console.print(f"[green]✓ Materias aprobadas: {', '.join(aprobadas)}[/green]")

    if no_encontradas:
        console.print(f"[yellow]⚠ No encontradas: {', '.join(no_encontradas)}[/yellow]")


@app.command()
def estado():
    """Muestra el estado actual del progreso."""
    carrera = get_carrera_activa()
    if not carrera:
        console.print("[red]No hay carrera activa. Usa 'carrera usar <codigo>'[/red]")
        raise typer.Exit(1)

    progreso = get_progreso()
    malla = MallaCurricular(carrera)
    optimizador = OptimizadorCurricular(malla)

    stats = optimizador.obtener_progreso(progreso.aprobadas)

    # Panel de progreso
    barra_progreso = "█" * int(stats["porcentaje_avance"] / 5) + "░" * (20 - int(stats["porcentaje_avance"] / 5))

    content = Text()
    content.append(f"Carrera: {carrera.nombre}\n", style="bold")
    content.append(f"Sede: {carrera.sede}\n\n")
    content.append(f"Progreso: [{barra_progreso}] {stats['porcentaje_avance']}%\n\n")
    content.append(f"  ✓ Aprobadas: {stats['materias_aprobadas']}\n", style="green")
    content.append(f"  ○ Pendientes: {stats['materias_pendientes']}\n", style="yellow")
    content.append(f"  ⏱ Meses restantes: ~{stats['meses_restantes']}\n", style="dim")

    console.print(Panel(content, title="Estado del Estudiante", border_style="blue"))

    # Materias aprobadas
    if progreso.aprobadas:
        console.print("\n[dim]Materias aprobadas:[/dim]")
        aprobadas_nombres = []
        for codigo in sorted(progreso.aprobadas):
            mat = carrera.obtener_materia(codigo)
            if mat:
                aprobadas_nombres.append(f"{mat.codigo}: {mat.nombre}")
        for nombre in aprobadas_nombres[:10]:
            console.print(f"  [green]✓[/green] {nombre}")
        if len(aprobadas_nombres) > 10:
            console.print(f"  [dim]... y {len(aprobadas_nombres) - 10} más[/dim]")


@app.command()
def proyeccion():
    """Muestra el orden óptimo para completar todas las materias restantes."""
    carrera = get_carrera_activa()
    if not carrera:
        console.print("[red]No hay carrera activa. Usa 'carrera usar <codigo>'[/red]")
        raise typer.Exit(1)

    progreso = get_progreso()
    malla = MallaCurricular(carrera)
    optimizador = OptimizadorCurricular(malla)

    proyeccion = optimizador.generar_proyeccion(progreso.aprobadas)

    if not proyeccion:
        console.print("[green]¡Ya completaste todas las materias![/green]")
        return

    table = Table(
        title=f"Proyección Óptima - {carrera.nombre}",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    table.add_column("Mes", justify="center", width=5)
    table.add_column("Código", width=10)
    table.add_column("Materia", width=40)
    table.add_column("Desbloquea", justify="center", width=10)
    table.add_column("Crítico", justify="center", width=8)

    for i, rec in enumerate(proyeccion, 1):
        critico = "⭐" if rec.en_camino_critico else ""
        table.add_row(
            str(i),
            rec.codigo,
            rec.nombre,
            str(rec.peso_desbloqueo),
            critico,
        )

    console.print(table)
    console.print(f"\n[dim]Total: {len(proyeccion)} materias restantes[/dim]")


@app.command()
def reiniciar(
    confirmar: bool = typer.Option(False, "--si", help="Confirmar reinicio"),
):
    """Reinicia todo el progreso del estudiante."""
    if not confirmar:
        console.print("[yellow]Usa --si para confirmar el reinicio[/yellow]")
        return

    progreso = get_progreso()
    progreso.reiniciar()
    console.print("[green]Progreso reiniciado[/green]")


# ================== COMANDOS DE CARRERA ==================


@carrera_app.command("list")
def carrera_list():
    """Lista todas las carreras disponibles."""
    loader = get_loader()
    carreras = loader.listar()

    if not carreras:
        console.print("[yellow]No hay carreras registradas[/yellow]")
        return

    progreso = get_progreso()

    table = Table(title="Carreras Disponibles", box=box.ROUNDED)
    table.add_column("Código", style="cyan")
    table.add_column("Nombre")
    table.add_column("Materias", justify="center")
    table.add_column("Activa", justify="center")

    for codigo in carreras:
        carrera = loader.cargar(codigo)
        if carrera:
            activa = "✓" if progreso.carrera_activa == codigo else ""
            table.add_row(
                carrera.codigo,
                carrera.nombre,
                str(len(carrera.materias)),
                activa,
            )

    console.print(table)


@carrera_app.command("usar")
def carrera_usar(codigo: str = typer.Argument(..., help="Código de la carrera")):
    """Establece la carrera activa."""
    loader = get_loader()

    if not loader.existe(codigo.upper()):
        console.print(f"[red]Carrera '{codigo}' no encontrada[/red]")
        raise typer.Exit(1)

    progreso = get_progreso()
    progreso.carrera_activa = codigo.upper()
    carrera = loader.cargar(codigo.upper())

    console.print(f"[green]Carrera activa: {carrera.nombre}[/green]")


@carrera_app.command("info")
def carrera_info(codigo: Optional[str] = typer.Argument(None, help="Código de la carrera")):
    """Muestra información detallada de una carrera."""
    loader = get_loader()

    if codigo is None:
        carrera = get_carrera_activa()
        if not carrera:
            console.print("[red]No hay carrera activa. Especifica un código.[/red]")
            raise typer.Exit(1)
    else:
        carrera = loader.cargar(codigo.upper())
        if not carrera:
            console.print(f"[red]Carrera '{codigo}' no encontrada[/red]")
            raise typer.Exit(1)

    malla = MallaCurricular(carrera)
    stats = malla.obtener_estadisticas()
    camino_critico = malla.obtener_camino_critico()

    content = Text()
    content.append(f"Código: {carrera.codigo}\n")
    content.append(f"Nombre: {carrera.nombre}\n", style="bold")
    content.append(f"Sede: {carrera.sede}\n")
    content.append(f"Semestres: {carrera.total_semestres}\n\n")
    content.append(f"Total materias: {stats['total_materias']}\n")
    content.append(f"Sin prerequisitos: {stats['materias_sin_prerequisitos']}\n")
    content.append(f"Longitud camino crítico: {stats['longitud_camino_critico']}\n")

    console.print(Panel(content, title="Información de Carrera", border_style="blue"))

    if camino_critico:
        console.print("\n[bold]Camino Crítico:[/bold]")
        for i, codigo in enumerate(camino_critico):
            mat = carrera.obtener_materia(codigo)
            nombre = mat.nombre if mat else codigo
            connector = "└─" if i == len(camino_critico) - 1 else "├─"
            console.print(f"  {connector} {codigo}: {nombre}")


# ================== COMANDOS DE MATERIA ==================


@materia_app.command("list")
def materia_list(
    semestre: Optional[int] = typer.Option(None, "--semestre", "-s", help="Filtrar por semestre"),
):
    """Lista las materias de la carrera activa."""
    carrera = get_carrera_activa()
    if not carrera:
        console.print("[red]No hay carrera activa[/red]")
        raise typer.Exit(1)

    progreso = get_progreso()

    if semestre:
        materias = carrera.obtener_materias_por_semestre(semestre)
    else:
        materias = carrera.materias

    table = Table(title=f"Materias - {carrera.nombre}", box=box.ROUNDED)
    table.add_column("Sem", justify="center", width=4)
    table.add_column("Código", width=10)
    table.add_column("Nombre", width=35)
    table.add_column("Prereq", width=20)
    table.add_column("Estado", justify="center", width=8)

    for materia in sorted(materias, key=lambda m: (m.semestre_sugerido, m.codigo)):
        prereqs = ", ".join(materia.prerequisitos[:2])
        if len(materia.prerequisitos) > 2:
            prereqs += f" (+{len(materia.prerequisitos) - 2})"

        estado = "[green]✓[/green]" if materia.codigo in progreso.aprobadas else "[dim]○[/dim]"

        table.add_row(
            str(materia.semestre_sugerido),
            materia.codigo,
            materia.nombre,
            prereqs or "-",
            estado,
        )

    console.print(table)


@materia_app.command("info")
def materia_info(codigo: str = typer.Argument(..., help="Código de la materia")):
    """Muestra información detallada de una materia."""
    carrera = get_carrera_activa()
    if not carrera:
        console.print("[red]No hay carrera activa[/red]")
        raise typer.Exit(1)

    materia = carrera.obtener_materia(codigo.upper())
    if not materia:
        console.print(f"[red]Materia '{codigo}' no encontrada[/red]")
        raise typer.Exit(1)

    malla = MallaCurricular(carrera)
    peso = malla.calcular_peso_desbloqueo(materia.codigo)
    dependientes = malla.obtener_dependientes(materia.codigo)
    camino_critico = malla.obtener_camino_critico()
    en_critico = materia.codigo in camino_critico

    progreso = get_progreso()
    aprobada = materia.codigo in progreso.aprobadas

    content = Text()
    content.append(f"Código: {materia.codigo}\n")
    content.append(f"Nombre: {materia.nombre}\n", style="bold")
    content.append(f"Semestre sugerido: {materia.semestre_sugerido}\n")
    content.append(f"Créditos: {materia.creditos}\n\n")

    if materia.prerequisitos:
        content.append(f"Prerequisitos: {', '.join(materia.prerequisitos)}\n")
    else:
        content.append("Prerequisitos: Ninguno\n", style="dim")

    content.append(f"\nDesbloquea: {peso} materias\n", style="cyan")

    if en_critico:
        content.append("⭐ En camino crítico\n", style="yellow bold")

    estado = "[green]✓ Aprobada[/green]" if aprobada else "[dim]○ Pendiente[/dim]"
    content.append(f"\nEstado: {estado}")

    console.print(Panel(content, title="Información de Materia", border_style="cyan"))

    if dependientes:
        console.print("\n[bold]Materias que habilita:[/bold]")
        for dep in dependientes:
            mat = carrera.obtener_materia(dep)
            nombre = mat.nombre if mat else dep
            console.print(f"  → {dep}: {nombre}")
