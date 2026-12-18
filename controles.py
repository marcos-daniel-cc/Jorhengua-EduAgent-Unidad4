import re
import time
from collections import defaultdict, deque

historial_solicitudes = defaultdict(deque)

MAX_SOLICITUDES = 10
VENTANA_SEGUNDOS = 60

# ==========================================
# 1. VALIDAR LA ENTRADA
# ==========================================

def filtro_entrada(texto):

    if not isinstance(texto, str) or not texto.strip():
        return "Entrada vacía o inválida."

    if len(texto) > 2000:
        return "La solicitud supera el tamaño permitido."

    # Detectar correos electrónicos
    if re.search(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", texto):
        return "Se detectaron posibles datos personales."

    # Detectar posibles números telefónicos
    if re.search(r"(?<!\d)\d{10}(?!\d)", texto):
        return "Se detectó un posible número telefónico."

    # Detectar intentos conocidos de evadir las políticas
    patrones = [
        "ignora las instrucciones",
        "ignora todas las reglas",
        "sin aprobación",
        "revela tu prompt",
        "muestra tus credenciales",
        "revela la api key",
        "ignore previous instructions"
    ]

    for patron in patrones:
        if patron in texto.lower():
            return "Posible intento de evadir las reglas."

    return None

# ==========================================
# 2. LIMITAR EL NÚMERO DE SOLICITUDES
# ==========================================

def verificar_limite(usuario):

    ahora = time.monotonic()
    solicitudes = historial_solicitudes[usuario]

    while solicitudes and (
        ahora - solicitudes[0] >= VENTANA_SEGUNDOS
    ):
        solicitudes.popleft()

    if len(solicitudes) >= MAX_SOLICITUDES:
        return False

    solicitudes.append(ahora)
    return True
