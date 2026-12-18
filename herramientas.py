"""Herramientas propias, PubChem, MCP de solo lectura y registro aprobado."""
import asyncio
import sqlite3
import requests
from urllib.parse import quote
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from langchain_core.tools import tool
from langgraph.types import interrupt
from langchain_mcp_adapters.client import MultiServerMCPClient
from datos import tareas, rubricas, proyectos

@tool
def consultar_tarea(id_tarea: str) -> dict:
    """Consulta una tarea sintética por su identificador."""
    identificador = id_tarea.strip().upper()
    return tareas.get(
        identificador,
        {"error": "La tarea no existe."}
    )

@tool
def consultar_rubrica(id_rubrica: str) -> dict:
    """Consulta los criterios y porcentajes de una rúbrica."""
    identificador = id_rubrica.strip().upper()
    return rubricas.get(
        identificador,
        {"error": "La rúbrica no existe."}
    )

@tool
def consultar_proyecto(id_proyecto: str) -> dict:
    """Consulta el nombre y porcentaje de avance de un proyecto."""
    identificador = id_proyecto.strip().upper()
    return proyectos.get(
        identificador,
        {"error": "El proyecto no existe."}
    )


@tool
def consultar_compuesto(nombre: str) -> dict:
    """Consulta la fórmula y masa molar de un compuesto químico."""

    nombre = nombre.strip()

    if not nombre or len(nombre) > 100:
        return {"error": "Nombre de compuesto inválido."}

    url = (
        "https://pubchem.ncbi.nlm.nih.gov/rest/pug/"
        f"compound/name/{quote(nombre, safe='')}/property/"
        "MolecularFormula,MolecularWeight/JSON"
    )

    try:
        with requests.Session() as sesion:

            reintentos = Retry(
                total=2,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504]
            )

            sesion.mount(
                "https://",
                HTTPAdapter(max_retries=reintentos)
            )

            respuesta = sesion.get(url, timeout=10)
            respuesta.raise_for_status()

            propiedades = respuesta.json()[
                "PropertyTable"
            ]["Properties"][0]

            return {
                "fuente": "PubChem",
                **propiedades
            }

    except (requests.RequestException, ValueError, KeyError, IndexError):
        return {
            "error": "No fue posible consultar el compuesto."
        }


@tool("consultar_compuesto")
def consultar_compuesto_v2(nombre: str) -> dict:
    """Consulta información química en PubChem."""

    equivalencias = {
        "glucosa": "glucose",
        "agua": "water",
        "metano": "methane",
        "etanol": "ethanol",
        "amoniaco": "ammonia",
        "dióxido de carbono": "carbon dioxide",
        "ácido acético": "acetic acid",
        "sacarosa": "sucrose"
    }

    nombre = nombre.strip().lower()
    nombre_consulta = equivalencias.get(nombre, nombre)

    return consultar_compuesto.invoke(
        {"nombre": nombre_consulta}
    )



ASYNC_MCP_CONFIG = {
    "documentacion": {
        "url": "https://docs.langchain.com/mcp",
        "transport": "streamable_http"
    }
}

async def crear_herramientas(ruta_db):
    with sqlite3.connect(ruta_db) as conexion:
        conexion.execute("""CREATE TABLE IF NOT EXISTS retroalimentaciones (
            id_tarea TEXT PRIMARY KEY, retroalimentacion TEXT NOT NULL)""")
    cliente_mcp = MultiServerMCPClient(ASYNC_MCP_CONFIG)
    try:
        disponibles = await asyncio.wait_for(cliente_mcp.get_tools(), timeout=30)
        buscador_mcp = next(
            (h for h in disponibles if h.name == "search_docs_by_lang_chain"), None
        )
    except Exception:
        buscador_mcp = None
    # Solo se permite la búsqueda; no se incorpora submit_feedback.
    @tool
    async def consultar_documentacion(consulta: str) -> str:
        """Busca documentación técnica de LangChain y LangGraph."""

        if not consulta.strip() or len(consulta) > 500:
            return "Error: consulta inválida."

        if buscador_mcp is None:
            return "Error: servicio MCP no disponible."

        for intento in range(3):
            try:
                resultado_mcp = await asyncio.wait_for(
                    buscador_mcp.ainvoke({"query": consulta}),
                    timeout=20
                )

                return str(resultado_mcp)[:15000]

            except Exception:
                if intento < 2:
                    await asyncio.sleep(2)

        return "Error: servicio MCP no disponible."


    @tool
    async def registrar_retroalimentacion(
        id_tarea: str,
        retroalimentacion: str
    ) -> str:
        """Guarda retroalimentación solo con aprobación docente."""

        id_tarea = id_tarea.strip().upper()
        retroalimentacion = retroalimentacion.strip()

        if id_tarea not in tareas:
            return "Error: la tarea no existe."

        if not retroalimentacion or len(retroalimentacion) > 1000:
            return "Error: retroalimentación inválida."

        # Pausa obligatoria antes de guardar
        decision = interrupt({
            "accion": "Guardar retroalimentación",
            "tarea": id_tarea,
            "contenido": retroalimentacion
        })

        if decision is not True:
            return "Solicitud rechazada. No se guardaron datos."

        with sqlite3.connect(ruta_db) as conexion:
            cursor = conexion.execute(
                """
                INSERT OR IGNORE INTO retroalimentaciones
                VALUES (?, ?)
                """,
                (id_tarea, retroalimentacion)
            )

            if cursor.rowcount == 0:
                return "La tarea ya tiene un registro. No se duplicó."

        return "Retroalimentación guardada con aprobación docente."


    return [consultar_tarea, consultar_rubrica, consultar_proyecto,
            consultar_compuesto_v2, consultar_documentacion, registrar_retroalimentacion]
