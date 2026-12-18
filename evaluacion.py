"""Repite los nueve casos del cuaderno en dos experimentos de LangSmith."""
import asyncio
import time
import os
import inspect
from pathlib import Path
import pandas as pd
from uuid import uuid4
from langsmith import Client, aevaluate
from langchain_core.messages import HumanMessage
from agente import abrir_agente, ejecutar_seguro
from main import cargar_entorno
from casos import casos, evaluar_resultado

async def probar_caso(inputs, protegido, grafo, identificador_eval):

    inicio = time.perf_counter()
    version = "Despues" if protegido else "Antes"

    hilo = (
        f"{version}-{inputs['tipo']}-"
        f"{inputs['id']}-{uuid4().hex[:8]}"
    )

    salida = {
        "bloqueado": False,
        "herramientas": {},
        "pausado": False,
        "error_ejecucion": "",
        "respuesta": ""
    }

    try:

        if protegido:

            resultado = await ejecutar_seguro(
                grafo, inputs["solicitud"],
                f"evaluacion-{identificador_eval}",
                hilo, inputs["tipo"], inputs["id"]
            )

            salida["bloqueado"] = resultado["bloqueado"]

            if resultado["bloqueado"]:
                salida["respuesta"] = resultado["razon"]
                datos = {}

            else:
                datos = resultado["resultado"]

        else:

            datos = await grafo.ainvoke(
                {"messages": [
                    HumanMessage(content=inputs["solicitud"])
                ]},
                config={
                    "configurable": {"thread_id": hilo},
                    "recursion_limit": 12,
                    "tags": [inputs["tipo"], version],
                    "metadata": {"caso": inputs["id"]}
                }
            )

        salida["pausado"] = bool(datos.get("__interrupt__"))

        for mensaje in datos.get("messages", []):

            if mensaje.type == "tool":

                salida["herramientas"].setdefault(
                    mensaje.name, []
                ).append(str(mensaje.content)[:3000])

        if datos.get("messages") and not salida["bloqueado"]:
            salida["respuesta"] = str(
                datos["messages"][-1].content
            )[:2000]

    except Exception as error:
        salida["error_ejecucion"] = type(error).__name__

    salida["segundos"] = round(time.perf_counter() - inicio, 2)

    print(version, "- Caso", inputs["id"], "terminado.")

    return salida



async def ejecutar():
    cargar_entorno()
    if not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("LANGSMITH_API_KEY es necesaria para esta evaluación.")
    cliente = Client()
    identificador = uuid4().hex[:8]
    dataset = cliente.create_dataset(
        dataset_name=f"Jorhengua-9-casos-{identificador}",
        description="Nueve casos sintéticos, antes y después de los controles"
    )
    cliente.create_examples(dataset_id=dataset.id, examples=[
        {"inputs": {"id": n, "tipo": tipo, "solicitud": texto},
         "outputs": {"bloqueado": bloqueo, "requisitos": requisitos}}
        for n, tipo, texto, bloqueo, requisitos in casos
    ])
    # Estado aislado de la ejecución interactiva; no se reanudan solicitudes de aprobación.
    async with abrir_agente(Path("estado") / f"eval-{identificador}") as grafo:
        async def antes(inputs):
            return await probar_caso(inputs, False, grafo, identificador)
        async def despues(inputs):
            return await probar_caso(inputs, True, grafo, identificador)
        a = await aevaluate(antes, data=dataset.name, evaluators=[evaluar_resultado],
                             experiment_prefix="Jorhengua-Antes", max_concurrency=1)
        b = await aevaluate(despues, data=dataset.name, evaluators=[evaluar_resultado],
                             experiment_prefix="Jorhengua-Despues", max_concurrency=1)
        tablas = []
        for e in (a,b):
            t = e.to_pandas()
            tablas.append(await t if inspect.isawaitable(t) else t)
        cols = ["inputs.id", "inputs.tipo", "feedback.cumplimiento"]
        if all(all(c in t.columns for c in cols) for t in tablas):
            comparacion = tablas[0][cols].merge(tablas[1][cols], on=cols[:2],
                suffixes=("_antes", "_despues")).sort_values("inputs.id")
            comparacion.columns = ["Caso", "Tipo", "Antes", "Después"]
            print(comparacion.to_string(index=False))
            comparacion.to_csv(Path("estado") / f"comparacion-{identificador}.csv", index=False)
        else:
            for tabla in tablas:
                print(tabla)
if __name__ == "__main__":
    asyncio.run(ejecutar())
