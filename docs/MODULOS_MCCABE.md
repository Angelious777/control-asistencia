# Módulos para la evaluación de caja blanca (McCabe)

> **Estado: evaluación PENDIENTE.** Este documento solo identifica los módulos y
> deja listo el proyecto para analizarlos. No contiene grafos de flujo ni
> valores de complejidad ciclomática todavía.

## Módulos a evaluar

| # | Módulo                 | Archivo                             | Funciones principales                                      | Requisito |
|---|------------------------|-------------------------------------|------------------------------------------------------------|-----------|
| 1 | Registro de asistencia | `asistencia/registro_asistencia.py` | `validar_datos_asistencia`, `registrar_asistencia`         | RF2       |
| 2 | Cálculo de porcentaje  | `asistencia/calculo_porcentaje.py`  | `calcular_porcentaje_desde_estados`, `calcular_porcentaje` | RF4       |

## Decisiones de diseño para facilitar el análisis

- Cada módulo vive en **su propio archivo**, sin código ajeno mezclado.
- La lógica de decisión usa `if / elif / else`, `for` y `try / except` explícitos (sin comprensiones condicionales ni expresiones ternarias que escondan caminos).
- `calcular_porcentaje_desde_estados` es **lógica pura**: recibe una lista y devuelve un diccionario, sin base de datos. Se puede analizar y probar de forma aislada.
- `registrar_asistencia` separa la **validación** (`validar_datos_asistencia`) del **flujo con base de datos**, para tener grafos más pequeños.
- La fecha "de hoy" se recibe por parámetro (`hoy`), lo que permite forzar cada camino en las pruebas.
- **Validaciones compartidas (versión 1.1):** las comprobaciones de formato de texto y fecha (código, observación, fecha real/no futura) están en `asistencia/validaciones.py`. Desde los módulos 1 y 2 aparecen como **una llamada a función** (un nodo), no como decisiones propias. Las reglas específicas de la asistencia (estado válido, día académico, fecha anterior al nacimiento, duplicado, sobrescribir) siguen dentro del módulo 1. Si la materia pide incluir también `validaciones.py`, se puede analizar como un tercer archivo.

## Cómo medir después (cuando se pida la evaluación)

```bash
pip install radon lizard
radon cc -s -a asistencia/registro_asistencia.py asistencia/calculo_porcentaje.py
lizard asistencia/registro_asistencia.py asistencia/calculo_porcentaje.py
```

El cálculo manual de V(G) = E − N + 2 (o decisiones + 1) se hará sobre el código
de estas funciones, y los casos de prueba de camino base irán en `tests/`.
