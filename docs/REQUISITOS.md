# Requisitos del sistema de control de asistencia

Documento vivo: cuando cambie un requisito, se edita aquí y se anota en el
[historial de cambios](#historial-de-cambios). Luego se revisa la columna
"Dónde se implementa" para saber qué código tocar.

## Requisitos funcionales

| ID  | Requisito                         | Criterio de aceptación                                                                                                                                                                                                                         | Dónde se implementa                                                                                 |
|-----|-----------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| REQ-F01 | Registrar estudiantes             | Se guarda código, nombres, apellidos, CI y fecha de nacimiento (obligatorios) y complemento del CI, correo y teléfono (opcionales). El CI y su complemento se registran en campos separados y se muestran juntos (ej: `1234567-1A`). Cada dato cumple las [reglas de validación](#reglas-de-validación-por-campo). No se repite el código ni la combinación CI + complemento. El registro tiene su propia página (`/estudiantes/nuevo`), separada de la lista. | `asistencia/estudiantes.py` → `registrar_estudiante`, `validar_datos_estudiante` |
| REQ-F02 | Registrar asistencia              | Se registra el estado (PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO) de un estudiante existente en una fecha válida. Un solo registro por estudiante y fecha (se puede sobrescribir de forma explícita). | `asistencia/registro_asistencia.py` → `validar_datos_asistencia`, `registrar_asistencia` |
| REQ-F03 | Consultar historial               | Dado un estudiante, lista sus asistencias de la más reciente a la más antigua, con filtro opcional "desde / hasta". Un rango incoherente se rechaza con un mensaje claro. | `asistencia/historial.py` → `consultar_historial` |
| REQ-F04 | Calcular porcentaje de asistencia | Porcentaje = asistidas / clases × 100. PRESENTE suma 1; TARDANZA suma `PESO_TARDANZA` (0.5); AUSENTE suma 0; JUSTIFICADO no cuenta como clase. Sin clases contables → sin porcentaje. Indica si cumple el mínimo (`UMBRAL_ASISTENCIA`, 80 %). | `asistencia/calculo_porcentaje.py` → `calcular_porcentaje_desde_estados`, `calcular_porcentaje` |
| REQ-F05 | Modificar datos de un estudiante  | Se pueden corregir nombres, apellidos, CI, fecha de nacimiento, correo y teléfono con las mismas validaciones que el registro. El código no cambia. La combinación CI + complemento no puede coincidir con la de otro estudiante. | `asistencia/estudiantes.py` → `actualizar_estudiante`; ruta `/estudiantes/<codigo>/editar` |

## Requisitos no funcionales

| ID   | Requisito                                           | Criterio / cómo se cumple                                                                                                                                                                                                                       | Dónde se implementa                                                                                                  |
|------|-----------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| REQ-NF01 | Integridad de datos                                 | Las reglas se aplican en Python **y** en la base de datos: `UNIQUE` (código, CI+complemento, estudiante+fecha), `CHECK` (estado válido, formato de fecha, largos), `NOT NULL`, `FOREIGN KEY` activada y escrituras en transacciones. Respaldo consistente. Las filas heredadas incompletas se completan al editarlas. | `asistencia/db.py`, transacciones `with conn:` en `estudiantes.py` y `registro_asistencia.py`, `scripts/respaldo.py` |
| REQ-NF02 | Disponibilidad del sistema durante horas académicas | Horario en `config.HORARIO_ACADEMICO` (supuesto: lunes a sábado, 07:00–22:00; **editable**). `/salud` responde 200 si todo funciona y 503 si falla la base de datos. Respaldos y mantenimiento fuera de ese horario. | `asistencia/disponibilidad.py`, ruta `/salud` en `asistencia/web.py`, `config.py` |
| REQ-NF03 | Validación y robustez de datos de entrada           | Ningún dato incorrecto entra al sistema: toda entrada se valida en el servidor (nunca solo en el navegador), acepta cualquier tipo de valor sin romperse, y un error devuelve un mensaje claro sin dañar los datos. Envíos enormes se rechazan. | `asistencia/validaciones.py`, validadores de `estudiantes.py`/`registro_asistencia.py`, manejadores de error en `web.py` |
| REQ-USAB01 | Usabilidad de los formularios                    | Cada campo muestra un ejemplo de formato discreto y una ayuda corta; el navegador avisa antes de enviar (pattern, min, max); si el servidor rechaza el envío, el formulario conserva lo escrito y explica el motivo. Registrar y consultar estudiantes están en páginas separadas, con acceso desde la barra de navegación. La página `/requisitos` muestra estos requisitos. | `asistencia/templates/` (`_macros.html`, `_form_estudiante.html`, `estudiantes.html`, `nuevo_estudiante.html`, `requisitos.html`), `asistencia/requisitos.py` |

> Nota REQ-NF02: un valor medible típico es "99 % de disponibilidad dentro del horario
> académico". Está por definir con el docente; el proyecto proporciona monitoreo
> (`/salud`), pero no garantiza ni mide ese porcentaje.

## Requisitos de dominio

| ID | Requisito | Criterio verificable | Dónde se implementa |
|----|-----------|----------------------|---------------------|
| REQ-DOM01 | Unicidad de asistencia | Para cada par estudiante-fecha se conserva como máximo una fila. Un reenvío duplicado se rechaza; la sobrescritura explícita actualiza la fila existente sin crear otra. | `asistencia/registro_asistencia.py`; `UNIQUE (estudiante_id, fecha)` en `asistencia/db.py` |
| REQ-DOM02 | Estados de asistencia | Solo se aceptan y persisten PRESENTE, TARDANZA, AUSENTE y JUSTIFICADO. La lista visible y la validación del servidor usan los mismos valores; SQLite rechaza otros. | `asistencia/config.py`, `asistencia/registro_asistencia.py`, `asistencia/templates/asistencia.html`, `asistencia/db.py` |
| REQ-DOM03 | Valor de tardanza | En el cálculo, cada TARDANZA aporta exactamente 0.5 asistencias completas y cuenta como una clase. | `asistencia/config.py` (`PESO_TARDANZA`); `asistencia/calculo_porcentaje.py` |
| REQ-DOM04 | Porcentaje mínimo de asistencia | El cumplimiento se determina comparando el porcentaje calculado con 80 % o más. | `asistencia/config.py` (`UMBRAL_ASISTENCIA`); `asistencia/calculo_porcentaje.py` |
| REQ-DOM05 | Rango de edad | Se registra un estudiante solo si su edad cumplida en la fecha de validación está entre 14 y 100 años, inclusive; no se acepta una fecha futura. | `asistencia/validaciones.py` (`calcular_edad`, `validar_fecha_nacimiento`); `asistencia/config.py` |
| REQ-DOM06 | Identificación del estudiante | CI y complemento se almacenan en columnas/campos separados. La pareja CI + complemento es única; un complemento distinto permite reutilizar el número de CI. | `asistencia/estudiantes.py`, `asistencia/db.py`, formularios de estudiante |

## Matriz de trazabilidad

En **entrada** se enumeran requisitos que referencian o imponen una condición al
requisito de la fila; en **salida**, los requisitos que este requisito necesita o
cuyas reglas aplica. La columna **relacionados** reúne las relaciones directas
en ambas direcciones. REQ-NF01 y REQ-NF03 son transversales a los datos y validaciones
indicados. REQ-NF02 es una condición transversal del sistema; no es una dependencia
funcional. “Implementación / verificación” distingue el código existente de lo
que está cubierto por pruebas.

| ID | Descripción | Tipo | Prioridad | Requisitos relacionados | Trazabilidad de entrada | Trazabilidad de salida | Implementación / verificación |
|----|-------------|------|-----------|-------------------------|-------------------------|------------------------|-------------------------------|
| REQ-F01 | Registrar estudiantes. | REQ-F | Alta | REQ-NF01, REQ-NF03, REQ-USAB01, REQ-DOM05, REQ-DOM06 | REQ-NF01, REQ-NF03, REQ-USAB01 | REQ-DOM05, REQ-DOM06 | Implementado; validación y persistencia cubiertas por pruebas. |
| REQ-F02 | Registrar asistencia de un estudiante en una fecha válida. | REQ-F | Alta | REQ-F01, REQ-NF01, REQ-NF03, REQ-USAB01, REQ-DOM01, REQ-DOM02 | REQ-F01, REQ-NF01, REQ-NF03, REQ-USAB01, REQ-DOM01, REQ-DOM02 | REQ-F01, REQ-DOM01, REQ-DOM02 | Implementado; validación, duplicados y estados probados; unicidad reforzada en SQLite. |
| REQ-F03 | Consultar historial de asistencia con filtro de fechas. | REQ-F | Alta | REQ-F02 | REQ-F02 | REQ-F02 | Implementado y probado (orden, filtro y rango inválido). |
| REQ-F04 | Calcular porcentaje y determinar cumplimiento. | REQ-F | Alta | REQ-F02, REQ-DOM02, REQ-DOM03, REQ-DOM04 | REQ-F02, REQ-DOM02, REQ-DOM03, REQ-DOM04 | REQ-F02, REQ-DOM02, REQ-DOM03, REQ-DOM04 | Implementado en un único módulo; ponderación y umbral probados. |
| REQ-F05 | Modificar los datos de un estudiante. | REQ-F | Media | REQ-NF01, REQ-NF03, REQ-USAB01, REQ-DOM06 | REQ-NF01, REQ-NF03, REQ-USAB01, REQ-DOM06 | REQ-DOM06 | Implementado; edición y rechazo de CI duplicado probados. |
| REQ-NF01 | Mantener integridad en estudiantes y asistencias mediante restricciones, claves foráneas y transacciones. | REQ-NF | Alta | REQ-F01, REQ-F02, REQ-F05, REQ-DOM01, REQ-DOM06 | REQ-F01, REQ-F02, REQ-F05, REQ-DOM01, REQ-DOM06 | REQ-F01, REQ-F02, REQ-F05, REQ-DOM01, REQ-DOM06 | Restricciones comprobadas en SQLite y parte de ellas probada; respaldo consistente implementado, restauración no cubierta por esta suite. |
| REQ-NF02 | Disponibilidad del sistema durante las horas académicas establecidas. | REQ-NF | Media | Sistema completo (condición transversal) | — | — | Parcial: horario configurable y `/salud` implementados; no se garantiza ni mide un porcentaje de disponibilidad. |
| REQ-NF03 | Validar entradas en servidor y responder a datos inválidos con errores claros. | REQ-NF | Alta | REQ-F01, REQ-F02, REQ-F05, REQ-DOM01, REQ-DOM02, REQ-DOM05, REQ-DOM06 | REQ-F01, REQ-F02, REQ-F05, REQ-DOM01, REQ-DOM02, REQ-DOM05, REQ-DOM06 | REQ-F01, REQ-F02, REQ-F05, REQ-DOM01, REQ-DOM02, REQ-DOM05, REQ-DOM06 | Implementado; pruebas de validación y formularios existentes. |
| REQ-USAB01 | Facilitar el registro/modificación con ayudas, validación visual y conservación de valores ante errores. | REQ-USAB | Media | REQ-F01, REQ-F02, REQ-F05 | REQ-F01, REQ-F02, REQ-F05 | REQ-F01, REQ-F02, REQ-F05 | Implementado en formularios y página de requisitos; probado el mensaje y conservación de valores. |
| REQ-DOM01 | Impedir más de una asistencia por estudiante y fecha. | REQ-DOM | Alta | REQ-F02, REQ-NF01, REQ-NF03 | REQ-F02, REQ-NF01, REQ-NF03 | REQ-F02, REQ-NF01, REQ-NF03 | Implementado en servicio y SQLite; la ruta normal y la restricción se prueban. |
| REQ-DOM02 | Limitar los estados a PRESENTE, TARDANZA, AUSENTE y JUSTIFICADO. | REQ-DOM | Alta | REQ-F02, REQ-F04, REQ-NF01, REQ-NF03 | REQ-F02, REQ-F04, REQ-NF01, REQ-NF03 | REQ-F02, REQ-F04, REQ-NF01, REQ-NF03 | Implementado en selección, validación, cálculo y CHECK de SQLite; rechazo probado. |
| REQ-DOM03 | Asignar valor 0.5 a TARDANZA. | REQ-DOM | Alta | REQ-F04 | REQ-F04 | REQ-F04 | Implementado mediante el peso central `PESO_TARDANZA`; probado en el cálculo. |
| REQ-DOM04 | Usar 80 % como umbral mínimo de cumplimiento. | REQ-DOM | Alta | REQ-F04 | REQ-F04 | REQ-F04 | Implementado mediante `UMBRAL_ASISTENCIA`; probado en el cálculo. |
| REQ-DOM05 | Aceptar edades cumplidas entre 14 y 100 años, inclusive. | REQ-DOM | Alta | REQ-F01, REQ-NF03 | REQ-F01, REQ-NF03 | REQ-F01, REQ-NF03 | Implementado en validación por fecha de nacimiento; límites y edades fuera de rango probados. |
| REQ-DOM06 | Mantener CI/complemento separados y única su combinación. | REQ-DOM | Alta | REQ-F01, REQ-F05, REQ-NF01, REQ-NF03 | REQ-F01, REQ-F05, REQ-NF01, REQ-NF03 | REQ-F01, REQ-F05, REQ-NF01, REQ-NF03 | Implementado en interfaz, validación, migración y SQLite; separación y unicidad probadas. |

## Revisión de categorías

Se identifican requisitos funcionales (REQ-F01–REQ-F05, tipo REQ-F), no funcionales
(REQ-NF01–REQ-NF03, tipo REQ-NF), de dominio (REQ-DOM01–REQ-DOM06) y de usabilidad
(REQ-USAB01). REQ-NF02 trata la disponibilidad, pero se conserva como requisito
no funcional REQ-NF02, según la clasificación acordada; no se crea un requisito
REQ-DISP adicional. REQ-NF01 tampoco se reclasifica como seguridad.

No se ha identificado evidencia para requisitos separados de interfaces con
sistemas externos (REQ-INT), usuario (REQ-U), sistema (REQ-SYS), seguridad
(REQ-SEG), rendimiento (REQ-REN), mantenimiento (REQ-MNT), disponibilidad
(REQ-DISP) o portabilidad (REQ-PORT). No se inventan requisitos para esas
categorías.

## Reglas de validación por campo

Todas están en `asistencia/validaciones.py` (límites en `asistencia/config.py`).
Las de formato también se muestran en el HTML como ayuda, pero la validación real es la del servidor.

### Estudiante (REQ-F01, REQ-F05, REQ-DOM05, REQ-DOM06)

| Campo            | Obligatorio | Regla                                                                                         | Válido                      | Inválido                          |
|------------------|-------------|-----------------------------------------------------------------------------------------------|-----------------------------|-----------------------------------|
| Código           | Sí          | 3–15 caracteres: letras, números y guion; sin espacios. Se guarda en mayúsculas. Único.       | `E001`, `EST-12`            | `E 1`, `E_1`, `AB`                |
| Nombres          | Sí          | 2–50 caracteres; solo letras (con tildes y ñ), espacio, guion y apóstrofe. **Sin números.**   | `María José`, `O'Brien`     | `Ana2`, `Ana!`, `A`               |
| Apellidos        | Sí          | Igual que nombres.                                                                            | `Mamani Quispe`             | `Mamani3`                         |
| CI               | Sí          | 6–9 dígitos, solo números (sin complemento ni guion).                                         | `1234567`                   | `123`, `ABC1234`, `1234567-1A`    |
| Complemento      | No          | 1 o 2 letras o números, sin guion. Se guarda en mayúsculas. El CI + complemento no se repite. | `1A`, `1`                   | `1-A`, `ABC`, `-1A`               |
| Fecha nacimiento | Sí          | `AAAA-MM-DD`, fecha real, no futura, edad entre 14 y 100 años.                                | `2004-05-17`                | `17/05/2004`, `2004-02-30`, futura |
| Correo           | No          | Formato de correo válido, máx. 100 caracteres. Se guarda en minúsculas.                       | `ana@correo.com`            | `ana@`, `ana.correo.com`          |
| Teléfono         | No          | 7 u 8 dígitos, solo números.                                                                  | `71234567`                  | `123`, `7123-4567`                |

### Asistencia (REQ-F02, REQ-DOM01, REQ-DOM02)

| Campo       | Regla                                                                                                                                       |
|-------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| Estudiante  | Código con formato válido y que exista.                                                                                                     |
| Fecha       | `AAAA-MM-DD`, real, **no futura**, no anterior al 2000-01-01, solo **día académico** (lunes a sábado), no anterior al nacimiento del estudiante. |
| Estado      | Uno de: PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO.                                                                                           |
| Observación | Opcional, máx. 200 caracteres, sin caracteres de control.                                                                                   |
| Duplicado   | No se permite otro registro del mismo estudiante y fecha, salvo "sobrescribir".                                                             |

### Consultas (REQ-F03, REQ-F04)

| Campo         | Regla                                                                                  |
|---------------|----------------------------------------------------------------------------------------|
| Desde / Hasta | Opcionales. `AAAA-MM-DD`, reales, no futuras, no anteriores al 2000-01-01.             |
| Rango         | **"Desde" no puede ser posterior a "Hasta".** Si el filtro es inválido se avisa y se muestra el historial completo. |

## Supuestos y decisiones de diseño

- Una sola materia/curso: no hay tabla de materias ni de sesiones de clase. Una "clase" es una fecha con registro de asistencia.
- La tardanza cuenta la mitad (REQ-DOM03, valor central en `config.PESO_TARDANZA`); el umbral mínimo es 80 % (REQ-DOM04, `config.UMBRAL_ASISTENCIA`).
- Los días académicos son los de `config.HORARIO_ACADEMICO["dias"]` (lunes a sábado); no se registra asistencia fuera de ellos (feriados no contemplados).
- Formato de CI pensado para Bolivia: el número va en un campo y el complemento (opcional) en otro; dos estudiantes pueden tener el mismo número si su complemento es distinto.
- Sin login de usuarios (fuera del alcance de este proyecto).
- Una base de datos de una versión anterior se actualiza sola al arrancar: los estudiantes de la 1.0 quedan con CI y nacimiento vacíos hasta que se editen (REQ-F05), y los CI de la 1.1 escritos como `1234567-1A` se separan en CI y complemento.
- La lista de requisitos de la página `/requisitos` sale de `asistencia/requisitos.py`; si se cambia un requisito, hay que actualizar también este documento (una prueba avisa si falta algún ID).

## Cómo agregar o cambiar requisitos

1. Añadir/editar el requisito en su categoría y actualizar esta matriz (por ejemplo `REQ-F06`, `REQ-NF04`, `REQ-DOM07`...).
2. Anotarlo en el historial de cambios.
3. Actualizar el código indicado en "Dónde se implementa" y las pruebas (`tests/`).

## Historial de cambios

| Fecha      | Versión | Cambio                                                                                                                                              |
|------------|---------|-----------------------------------------------------------------------------------------------------------------------------------------------------|
| 2026-12-11 | 1.0     | Versión inicial: REQ-F01–REQ-F04, REQ-NF01–REQ-NF02.                                                                                               |
| 2026-12-13 | 1.1     | REQ-F01 ampliado (CI, fecha de nacimiento, correo, teléfono). Nuevos: REQ-F05 (editar estudiante), REQ-NF03 (validación de entradas), requisito de usabilidad (reclasificado como REQ-USAB01 en 1.3). Reglas de validación por campo; asistencia solo en días académicos y no anterior al nacimiento. |
| 2026-12-14 | 1.2     | El complemento del CI pasa a ser un campo aparte y opcional (se muestra junto al CI). Nueva página `/requisitos`. Registrar estudiante se separa de la lista de estudiantes (`/estudiantes/nuevo`) y se agrega a la barra de navegación. |
| 2026-12-14 | 1.3     | Reclasifica el requisito de usabilidad a REQ-USAB01, incorpora REQ-DOM01–REQ-DOM06, matriz de trazabilidad y revisión de categorías. Verifica implementación existente y amplía pruebas de límites de dominio. |
| 2026-12-14 | 1.4     | Normaliza los identificadores de requisitos al formato `REQ-<TIPO><NN>` con consecutivos de dos dígitos en documentación, aplicación y pruebas. |
