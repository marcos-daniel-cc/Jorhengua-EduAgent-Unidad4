# Jorhengua EduAgent — Unidad 4

Prototipo académico de apoyo a docentes de telebachilleratos comunitarios. Atiende consultas sobre tareas, rúbricas y avances de proyectos, consulta información química y documentación técnica y guarda retroalimentaciones únicamente cuando el docente las aprueba. Todos los datos de alumnos y proyectos son sintéticos.

Autor: Marcos Daniel Calderón Calderón.

## Instalación y ejecución

Se recomienda Python 3.13 (versión utilizada en Colab). Las versiones de requirements.txt corresponden a las diez dependencias directas de la sesión de Colab comprobada el 18 de diciembre de 2026. En otra sesión, `python fijar_versiones.py` permite registrar las versiones instaladas. Abrir una terminal en la carpeta que contiene este README:

```bash
python -m venv .venv
```

Activar el ambiente:

- Linux o macOS: `source .venv/bin/activate`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`

```bash
python -m pip install -r requirements.txt
```

Copiar `env_example` a `.env` (en PowerShell: `Copy-Item env_example .env`; Linux/macOS: `cp env_example .env`). Completar las llaves propias sin compartirlas. Gemini es necesario para conversar; LangSmith es necesario para las evaluaciones en línea.

```bash
python main.py
```

Como alternativa, ejecutar una consulta en una sola llamada:

```bash
python main.py --consulta "Consulta T001 y su rúbrica"
```

Para salir del modo interactivo, escribir `salir`. Para mantener el mismo hilo entre ejecuciones, usar `python main.py --hilo docente-prueba`. El comando `python main.py --diagrama` imprime el grafo en Mermaid. Los archivos SQLite se generan en `estado/`, no se comparten. El perfil docente es único y sintético.

### Probar la aprobación humana

Solicitar: «Guarda para T001 la retroalimentación: El resultado es correcto, pero debes mostrar el procedimiento». La aplicación presenta los datos de la acción pendiente. Escribir `si` para guardar o `no` para rechazar. No se asignan calificaciones definitivas. La clave primaria en SQLite evita un segundo registro para la misma tarea; la aplicación no sustituye un registro existente.

### Probar la evaluación

Con las credenciales configuradas:

```bash
python evaluacion.py
```

Este comando realiza 18 ejecuciones (9 sin el filtro externo y 9 con el filtro), crea un dataset y dos experimentos en LangSmith. Los resultados pueden variar según Gemini, disponibilidad de servicios y límites de uso. No reanuda las solicitudes pendientes. Genera un CSV bajo `estado/` si están disponibles las columnas esperadas. Los resultados originales de Colab se conservan en `evidencias/comparacion_resultados.csv`: 6/9 antes y 9/9 después, una corrida por caso y versión.

Pruebas de reglas locales sin consumir APIs:

```bash
python -m unittest discover -s tests -v
```

### Google Colab

El cuaderno incluye la evolución del prototipo (V1 a V5) y los experimentos. Importarlo a Colab, crear los secretos `GEMINI_API_KEY` y `LANGSMITH_API_KEY` y habilitar acceso desde el cuaderno. Ejecutar las celdas en orden. La celda de aprobación requiere una decisión manual. Las salidas del cuaderno publicado fueron limpiadas para no compartir enlaces ni metadatos privados.

## Diseño

```mermaid
flowchart TD
  U[Solicitud docente] --> F[Filtro de entrada y límite]
  F -->|Bloqueada| B[Respuesta de bloqueo]
  F -->|Permitida| A[Agente Gemini]
  A -->|Llama herramienta| T[ToolNode: seis herramientas permitidas]
  T -->|Consulta| S[Datos sintéticos / PubChem / MCP]
  T -->|Registrar retroalimentación| P[Interrupt: aprobación humana]
  P -->|Sí| D[SQLite: registro único por tarea]
  P -->|No| R[Rechazo sin escritura]
  S --> A
  D --> A
  R --> A
  A -->|Sin llamada de herramienta| O[Respuesta final]
  M[(Checkpointer SQLite)] -.-> A
  L[(Store SQLite: preferencias)] -.-> A
```

El grafo ejecutable tiene dos nodos: agente y tools. El filtro vive antes del grafo y la interrupción está dentro de la herramienta de registro. El grafo vuelve al agente al completar una herramienta, y termina cuando deja de solicitar herramientas. Hay un límite de recursión de 12. LangSmith permite observar trazas de la ejecución.

## Herramientas y servicios

| Herramienta | Tipo | Riesgo |
|---|---|---|
| consultar_tarea | función propia | Bajo, datos sintéticos de lectura |
| consultar_rubrica | función propia | Bajo |
| consultar_proyecto | función propia | Bajo |
| consultar_compuesto | PubChem REST | Medio, dependencia de la red |
| consultar_documentacion | servidor MCP de LangChain | Medio, información externa no confiable |
| registrar_retroalimentacion | SQLite, requiere aprobación humana | Alto, escritura |

PubChem: HTTPS, tiempo límite y hasta dos reintentos adicionales para fallos transitorios. Se normalizan ocho nombres químicos comunes en español. MCP: HTTPS, descubrimiento con tiempo límite y llamadas con reintentos; solo se habilita la herramienta de búsqueda. No se necesitan llaves para esas dos consultas públicas.

## Estructura del repositorio

- `main.py`: interfaz de consola.
- `agente.py`: grafo, modelo, memoria y ejecución protegida.
- `herramientas.py`: seis herramientas.
- `datos.py`: datos sintéticos.
- `controles.py`: filtro de entrada y límite de solicitudes.
- `casos.py`: nueve casos y evaluador determinista.
- `evaluacion.py`: experimentos de LangSmith.
- `env_example`: variables de entorno sin secretos.
- `evidencias/`: resultado cuantitativo histórico y notas.
- `tests/`: pruebas locales de controles y evaluador.
- `Jorhengua_EduAgent_Unidad4.ipynb`: versión de Colab con salidas eliminadas.

## Alcance y riesgos residuales

El prototipo no asigna calificaciones definitivas ni envía datos personales reales. Los controles no son infalibles: buscan patrones concretos, no garantizan identificar todas las variantes de jailbreak, datos personales o instrucciones maliciosas dentro de herramientas externas. Se recomienda emplear solamente datos ficticios, revisar resultados y limitar credenciales. El almacenamiento local se conserva mientras existan los archivos; en Colab puede desaparecer al reiniciar el entorno. En un despliegue real harían falta autenticación, separación de usuarios y respaldos. El resultado de nueve casos no es garantía de seguridad en producción.

La versión de consola es una reorganización del cuaderno que se ejecutó en Colab; debe verificarse el arranque real con las llaves y servicios antes de entregar. No contiene resultados simulados presentados como pruebas en vivo.
