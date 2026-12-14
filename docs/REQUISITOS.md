# Requisitos del sistema de control de asistencia

Documento vivo: cuando cambie un requisito, se edita aquí y se anota en el
[historial de cambios](#historial-de-cambios). Luego se revisa la columna
"Dónde se implementa" para saber qué código tocar.

## Requisitos funcionales

| ID  | Requisito                    | Criterio de aceptación                                                                                                   | Dónde se implementa                                            |
|-----|------------------------------|--------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------|
| RF1 | Registrar estudiantes        | Se guarda código, nombres y apellidos. Todos son obligatorios. No se permiten dos estudiantes con el mismo código.        | `asistencia/estudiantes.py` → `registrar_estudiante`           |
| RF2 | Registrar asistencia         | Se registra el estado (PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO) de un estudiante existente en una fecha. No acepta fechas futuras ni formatos inválidos. Un solo registro por estudiante y fecha (se puede sobrescribir de forma explícita). | `asistencia/registro_asistencia.py` → `validar_datos_asistencia`, `registrar_asistencia` |
| RF3 | Consultar historial          | Dado un estudiante, lista sus asistencias de la más reciente a la más antigua, con filtro opcional por rango de fechas.   | `asistencia/historial.py` → `consultar_historial`              |
| RF4 | Calcular porcentaje de asistencia | Porcentaje = asistidas / clases × 100. PRESENTE suma 1; TARDANZA suma `PESO_TARDANZA` (0.5); AUSENTE suma 0; JUSTIFICADO no cuenta como clase. Sin clases contables → sin porcentaje. Indica si cumple el mínimo (`UMBRAL_ASISTENCIA`, 80 %). | `asistencia/calculo_porcentaje.py` → `calcular_porcentaje_desde_estados`, `calcular_porcentaje` |

## Requisitos no funcionales

| ID   | Requisito                                           | Criterio / cómo se cumple                                                                                                                                                                                  | Dónde se implementa                                   |
|------|-----------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------|
| RNF1 | Integridad de datos                                 | Las reglas se aplican en Python **y** en la base de datos: `UNIQUE` (código; estudiante+fecha), `CHECK` (estado válido, formato de fecha, textos no vacíos), `FOREIGN KEY` activada y escrituras dentro de transacciones. Respaldo consistente disponible. | `asistencia/db.py` (esquema), transacciones `with conn:` en `estudiantes.py` y `registro_asistencia.py`, `scripts/respaldo.py` |
| RNF2 | Disponibilidad del sistema durante horas académicas | Horario definido en `config.HORARIO_ACADEMICO` (supuesto: lunes a sábado, 07:00–22:00; **editable**). El sistema expone `/salud` (200 si todo responde, 503 si falla la base de datos) para monitoreo. Los respaldos y mantenimiento se hacen fuera de ese horario. | `asistencia/disponibilidad.py`, ruta `/salud` en `asistencia/web.py`, `config.py` |

> Nota RNF2: un valor medible típico es "99 % de disponibilidad dentro del horario
> académico". Está por definir con el docente; hoy el proyecto da la herramienta de
> monitoreo (`/salud`) pero no mide el porcentaje.

## Supuestos y decisiones de diseño

- Una sola materia/curso: no hay tabla de materias ni de sesiones de clase. Una "clase" es una fecha con registro de asistencia.
- El código de estudiante se guarda en mayúsculas y sin espacios sobrantes.
- La tardanza cuenta la mitad (valor en `config.PESO_TARDANZA`).
- Sin login de usuarios (fuera del alcance de este proyecto).

## Cómo agregar o cambiar requisitos

1. Añadir/editar la fila en las tablas de arriba (nuevo ID: `RF5`, `RNF3`...).
2. Anotarlo en el historial de cambios.
3. Actualizar el código indicado en "Dónde se implementa" y las pruebas (`tests/`).

## Historial de cambios

| Fecha      | Cambio                                         |
|------------|------------------------------------------------|
| 2026-12-11 | Versión inicial: RF1–RF4, RNF1–RNF2.           |
