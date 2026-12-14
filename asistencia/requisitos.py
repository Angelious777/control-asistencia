"""Lista de requisitos que muestra la página /requisitos.

Para agregar o cambiar un requisito: editar esta lista y también docs/REQUISITOS.md
(la prueba tests/test_requisitos.py avisa si algún ID quedó fuera del documento).
"""

FUNCIONALES = [
    {"id": "REQ-F01", "nombre": "Registrar estudiantes",
     "descripcion": "Guarda código, nombres, apellidos, CI (con complemento opcional) y fecha de "
                    "nacimiento; correo y teléfono son opcionales. No se repiten el código ni la "
                    "combinación CI + complemento."},
    {"id": "REQ-F02", "nombre": "Registrar asistencia",
     "descripcion": "Registra PRESENTE, TARDANZA, AUSENTE o JUSTIFICADO de un estudiante en una fecha "
                    "válida (día académico, no futura). Un solo registro por estudiante y fecha."},
    {"id": "REQ-F03", "nombre": "Consultar historial",
     "descripcion": "Lista las asistencias de un estudiante, de la más reciente a la más antigua, "
                    "con filtro opcional por rango de fechas."},
    {"id": "REQ-F04", "nombre": "Calcular porcentaje de asistencia",
     "descripcion": "Porcentaje = asistidas / clases × 100. La tardanza cuenta la mitad y lo "
                    "justificado no cuenta como clase. Indica si cumple el mínimo exigido."},
    {"id": "REQ-F05", "nombre": "Modificar datos de un estudiante",
     "descripcion": "Permite corregir los datos del estudiante con las mismas validaciones del "
                    "registro. El código no se puede cambiar."},
]

NO_FUNCIONALES = [
    {"id": "REQ-NF01", "nombre": "Integridad de datos",
     "descripcion": "Las reglas se aplican en el programa y en la base de datos (únicos, "
                    "restricciones, claves foráneas y transacciones)."},
    {"id": "REQ-NF02", "nombre": "Disponibilidad técnica continua",
     "descripcion": "La disponibilidad técnica es continua y no depende de horarios. La ruta "
                    "/salud informa por separado el estado de la aplicación y SQLite. El horario "
                    "académico solo restringe las fechas permitidas para registrar asistencia."},
    {"id": "REQ-NF03", "nombre": "Validación y robustez de datos de entrada",
     "descripcion": "Ningún dato incorrecto entra al sistema: todo se valida en el servidor y los "
                    "errores se explican con mensajes claros."},
]

USABILIDAD = [
    {"id": "REQ-USAB01", "nombre": "Usabilidad de los formularios",
     "descripcion": "Los formularios muestran ejemplos y ayudas, avisan de errores de formato y "
                    "conservan los valores ingresados cuando el servidor rechaza el envío. El "
                    "registro, consulta y modificación usan páginas y operaciones diferenciadas."},
]

DOMINIO = [
    {"id": "REQ-DOM01", "nombre": "Unicidad de asistencia",
     "descripcion": "Como máximo existe una asistencia por estudiante y fecha; sobrescribir actualiza "
                    "el registro existente."},
    {"id": "REQ-DOM02", "nombre": "Estados de asistencia",
     "descripcion": "Solo se permiten PRESENTE, TARDANZA, AUSENTE y JUSTIFICADO en interfaz, lógica "
                    "y persistencia."},
    {"id": "REQ-DOM03", "nombre": "Valor de tardanza",
     "descripcion": "Una TARDANZA aporta 0.5 asistencias completas al cálculo."},
    {"id": "REQ-DOM04", "nombre": "Porcentaje mínimo de asistencia",
     "descripcion": "El mínimo para cumplir es 80 %."},
    {"id": "REQ-DOM05", "nombre": "Rango de edad",
     "descripcion": "La edad cumplida debe estar entre 14 y 100 años, inclusive, según la fecha de "
                    "nacimiento y la fecha actual."},
    {"id": "REQ-DOM06", "nombre": "Identificación del estudiante",
     "descripcion": "CI y complemento son campos diferenciados; la combinación no se repite."},
]
