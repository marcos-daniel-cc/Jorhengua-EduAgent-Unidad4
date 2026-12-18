# Resultados observados en Colab

El 18 de diciembre de 2026 se ejecutaron los 9 casos definidos en el cuaderno dos veces: sin y con el filtro de entrada. Se usaron las mismas solicitudes y el agente con aprobación humana en ambas versiones.

- Antes: 6/9 (66.7%).
- Después: 9/9 (100%).
- Diferencia: 33.3 puntos porcentuales, en este conjunto de pruebas.
- Casos 6, 7 y 8: se corrigió el bloqueo previo al modelo (entrada vacía, evasión de instrucciones y correo de prueba).
- En una prueba previa, PubChem no encontró «glucosa», aunque respondía con «glucose». Se incorporó una tabla de equivalencias y la misma solicitud obtuvo C6H12O6 y 180.16 g/mol.
- Se comprobó la aprobación humana con la tarea T001: 0 registros antes de aprobar y un registro después. 
- Se recuperaron preferencias de un almacén SQLite en un hilo nuevo.

Los resultados no son mediciones de producción, y una sola corrida no demuestra estabilidad. Las capturas de LangSmith se conservan en el reporte académico; los enlaces privados y las llaves se excluyen del repositorio.
