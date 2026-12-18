"""Genera el requirements.txt con las versiones instaladas en el entorno actual."""
from importlib.metadata import version
from pathlib import Path

PAQUETES = [
    "langgraph", "langchain", "langchain-core", "langchain-google-genai",
    "langgraph-checkpoint-sqlite", "langchain-mcp-adapters", "langsmith",
    "requests", "python-dotenv", "pandas"
]

if __name__ == "__main__":
    contenido = "\n".join(f"{p}=={version(p)}" for p in PAQUETES) + "\n"
    Path("requirements.txt").write_text(contenido, encoding="utf-8")
    print(contenido)
