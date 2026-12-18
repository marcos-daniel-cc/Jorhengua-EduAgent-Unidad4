"""Arranque de consola; no requiere Colab."""
import argparse
import asyncio
import os
from uuid import uuid4
from dotenv import load_dotenv
from langgraph.types import Command
from agente import abrir_agente, ejecutar_seguro, configuracion

def cargar_entorno():
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Configura GEMINI_API_KEY en .env (ver README).")
    os.environ.setdefault("LANGSMITH_PROJECT", "Jorhengua-EduAgent")
    os.environ.setdefault("LANGSMITH_TRACING", "true" if os.getenv("LANGSMITH_API_KEY") else "false")

def mostrar_texto(mensaje):
    contenido = mensaje.content
    if isinstance(contenido, list):
        return "\n".join(
            b.get("text", "") if isinstance(b, dict) else str(b)
            for b in contenido
        )
    return str(contenido)

async def resolver(grafo, salida, config):
    # Cada pausa requiere una decisión explícita. Nunca se concede automáticamente.
    for _ in range(12):
        pausas = salida.get("__interrupt__", ())
        if not pausas:
            if salida.get("messages"):
                print(mostrar_texto(salida["messages"][-1]))
            return
        decisiones = {}
        for pausa in pausas:
            print("\nSOLICITUD DE APROBACIÓN:", pausa.value)
            valor = (await asyncio.to_thread(input, "¿Aprobar? (si/no): ")).strip().lower()
            decisiones[pausa.id] = valor in {"si", "sí"}
        salida = await grafo.ainvoke(Command(resume=decisiones), config=config)
    print("Se alcanzó el límite de aprobaciones.")

async def ejecutar(todo):
    async with abrir_agente(todo.estado) as grafo:
        if todo.diagrama:
            print(grafo.get_graph().draw_mermaid())
            return
        hilo = todo.hilo or uuid4().hex
        config = configuracion(hilo)
        while True:
            texto = todo.consulta if todo.consulta is not None else await asyncio.to_thread(input, "\nDocente: ")
            if texto.strip().lower() in {"salir", "exit"}:
                return
            salida = await ejecutar_seguro(grafo, texto, "docente-001", hilo)
            if salida["bloqueado"]:
                print("Bloqueado:", salida["razon"])
            else:
                await resolver(grafo, salida["resultado"], config)
            if todo.consulta is not None:
                return

def main():
    parser = argparse.ArgumentParser(description="Jorhengua EduAgent")
    parser.add_argument("--consulta")
    parser.add_argument("--hilo", help="Identificador para recuperar conversaciones")
    parser.add_argument("--estado", default="estado", help="Carpeta local de SQLite")
    parser.add_argument("--diagrama", action="store_true")
    args = parser.parse_args()
    cargar_entorno()
    try:
        asyncio.run(ejecutar(args))
    except (KeyboardInterrupt, EOFError):
        print("\nSesión finalizada.")

if __name__ == "__main__":
    main()
