# Requisitos del sistema de control de asistencia

Documento vivo: cuando cambie un requisito, se edita aquí y se anota en el
[historial de cambios](#historial-de-cambios). Luego se revisa la columna
"Dónde se implementa" para saber qué código tocar.

## Requisitos funcionales

| ID  | Requisito                         | Criterio de aceptación                                                                                                                                                                                                                         | Dónde se implementa                                                                                 |
|-----|-----------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| RF1 | Registrar estudiantes             | Se guarda código, nombres, apellidos, CI y fecha de nacimiento (obligatorios) y complemento del CI, correo y teléfono (opcionales). El CI y su complemento se registran en campos separados y se muestran juntos (ej: `1234567-1A`). Cada dato cumple las [reglas de validación](#reglas-de-validación-por-campo). No se repite el código ni la combinación CI + complemento. El registro tiene su propia página (`/estudiantes/nuevo`), separada de la lista.                   | `asistencia/estudiantes.py` → `registrar_estudiante`, `validar_datos_estudiante`                    |
| RF2 | Registrar asistencia              | Se registra el estado (PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO) de un estudiante existente en una fecha válida. Un solo registro por estudiante y fecha (se puede sobrescribir de forma explícita).                                              | `asistencia/registro_asistencia.py` → `validar_datos_asistencia`, `registrar_asistencia`            |
| RF3 | Consultar historial               | Dado un estudiante, lista sus asistencias de la más reciente a la más antigua, con filtro opcional "desde / hasta". Un rango incoherente se rechaza con un mensaje claro.                                                                       | `asistencia/historial.py` → `consultar_historial`                                                   |
| RF4 | Calcular porcentaje de asistencia | Porcentaje = asistidas / clases × 100. PRESENTE suma 1; TARDANZA suma `PESO_TARDANZA` (0.5); AUSENTE suma 0; JUSTIFICADO no cuenta como clase. Sin clases contables → sin porcentaje. Indica si cumple el mínimo (`UMBRAL_ASISTENCIA`, 80 %). | `asistencia/calculo_porcentaje.py` → `calcular_porcentaje_desde_estados`, `calcular_porcentaje`     |
| RF5 | Modificar datos de un estudiante  | Se pueden corregir nombres, apellidos, CI, fecha de nacimiento, correo y teléfono con las mismas validaciones que el registro. El código no cambia. El CI no puede coincidir con el de otro estudiante.                                         | `asistencia/estudiantes.py` → `actualizar_estudiante`; ruta `/estudiantes/<codigo>/editar`          |

## Requisitos no funcionales

| ID   | Requisito                                           | Criterio / cómo se cumple                                                                                                                                                                                                                       | Dónde se implementa                                                                                                  |
|------|-----------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| RNF1 | Integridad de datos                                 | Las reglas se aplican en Python **y** en la base de datos: `UNIQUE` (código, CI, estudiante+fecha), `CHECK` (estado válido, formato de fecha, largos), `NOT NULL`, `FOREIGN KEY` activada y escrituras en transacciones. Respaldo consistente.   | `asistencia/db.py`, transacciones `with conn:` en `estudiantes.py` y `registro_asistencia.py`, `scripts/respaldo.py` |
| RNF2 | Disponibilidad del sistema durante horas académicas | Horario en `config.HORARIO_ACADEMICO` (supuesto: lunes a sábado, 07:00–22:00; **editable**). `/salud` responde 200 si todo funciona y 503 si falla la base de datos. Respaldos y mantenimiento fuera de ese horario.                              | `asistencia/disponibilidad.py`, ruta `/salud` en `asistencia/web.py`, `config.py`                                    |
| RNF3 | Validación y robustez de datos de entrada           | Ningún dato incorrecto entra al sistema: toda entrada se valida en el servidor (nunca solo en el navegador), acepta cualquier tipo de valor sin romperse, y un error devuelve un mensaje claro sin dañar los datos. Envíos enormes se rechazan. | `asistencia/validaciones.py`, validadores de `estudiantes.py`/`registro_asistencia.py`, manejadores de error en `web.py` |
| RNF4 | Usabilidad de los formularios                       | Cada campo muestra un ejemplo de formato discreto y una ayuda corta; el navegador avisa antes de enviar (pattern, min, max); si el servidor rechaza el envío, el formulario conserva lo escrito y explica el motivo. Registrar y consultar estudiantes están en páginas separadas, con acceso desde la barra de navegación. La página `/requisitos` muestra estos requisitos.                             | `asistencia/templates/` (`_macros.html`, `_form_estudiante.html`, `estudiantes.html`, `nuevo_estudiante.html`, `requisitos.html`), `asistencia/requisitos.py`                                        |

> Nota RNF2: un valor medible típico es "99 % de disponibilidad dentro del horario
> académico". Está por definir con el docente; hoy el proyecto da la herramienta de
> monitoreo (`/salud`) pero no mide el porcentaje.

## Reglas de validación por campo

Todas están en `asistencia/validaciones.py` (límites en `asistencia/config.py`).
Las de formato también se muestran en el HTML como ayuda, pero la validación real es la del servidor.

### Estudiante (RF1, RF5)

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

### Asistencia (RF2)

| Campo       | Regla                                                                                                                                       |
|-------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| Estudiante  | Código con formato válido y que exista.                                                                                                     |
| Fecha       | `AAAA-MM-DD`, real, **no futura**, no anterior al 2000-01-01, solo **día académico** (lunes a sábado), no anterior al nacimiento del estudiante. |
| Estado      | Uno de: PRESENTE, TARDANZA, AUSENTE, JUSTIFICADO.                                                                                           |
| Observación | Opcional, máx. 200 caracteres, sin caracteres de control.                                                                                   |
| Duplicado   | No se permite otro registro del mismo estudiante y fecha, salvo "sobrescribir".                                                             |

### Consultas (RF3, RF4)

| Campo         | Regla                                                                                  |
|---------------|----------------------------------------------------------------------------------------|
| Desde / Hasta | Opcionales. `AAAA-MM-DD`, reales, no futuras, no anteriores al 2000-01-01.             |
| Rango         | **"Desde" no puede ser posterior a "Hasta".** Si el filtro es inválido se avisa y se muestra el historial completo. |

## Supuestos y decisiones de diseño

- Una sola materia/curso: no hay tabla de materias ni de sesiones de clase. Una "clase" es una fecha con registro de asistencia.
- La tardanza cuenta la mitad (valor en `config.PESO_TARDANZA`).
- Los días académicos son los de `config.HORARIO_ACADEMICO["dias"]` (lunes a sábado); no se registra asistencia fuera de ellos (feriados no contemplados).
- Formato de CI pensado para Bolivia: el número va en un campo y el complemento (opcional) en otro; dos estudiantes pueden tener el mismo número si su complemento es distinto.
- Sin login de usuarios (fuera del alcance de este proyecto).
- Una base de datos de una versión anterior se actualiza sola al arrancar: los estudiantes de la 1.0 quedan con CI y nacimiento vacíos hasta que se editen (RF5), y los CI de la 1.1 escritos como `1234567-1A` se separan en CI y complemento.
- La lista de requisitos de la página `/requisitos` sale de `asistencia/requisitos.py`; si se cambia un requisito, hay que actualizar también este documento (una prueba avisa si falta algún ID).

## Cómo agregar o cambiar requisitos

1. Añadir/editar la fila en las tablas de arriba (nuevo ID: `RF6`, `RNF5`...).
2. Anotarlo en el historial de cambios.
3. Actualizar el código indicado en "Dónde se implementa" y las pruebas (`tests/`).

## Historial de cambios

| Fecha      | Versión | Cambio                                                                                                                                              |
|------------|---------|-----------------------------------------------------------------------------------------------------------------------------------------------------|
| 2026-12-11 | 1.0     | Versión inicial: RF1–RF4, RNF1–RNF2.                                                                                                                |
| 2026-12-13 | 1.1     | RF1 ampliado (CI, fecha de nacimiento, correo, teléfono). Nuevos: RF5 (editar estudiante), RNF3 (validación de entradas), RNF4 (usabilidad). Reglas de validación por campo; asistencia solo en días académicos y no anterior al nacimiento. |
| 2026-12-14 | 1.2     | El complemento del CI pasa a ser un campo aparte y opcional (se muestra junto al CI). Nueva página `/requisitos`. Registrar estudiante se separa de la lista de estudiantes (`/estudiantes/nuevo`) y se agrega a la barra de navegación. |
