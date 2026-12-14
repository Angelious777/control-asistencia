"""Lista de requisitos que muestra la página /requisitos.

Para agregar o cambiar un requisito: editar esta lista y también docs/REQUISITOS.md
(la prueba tests/test_requisitos.py avisa si algún ID quedó fuera del documento).
"""

FUNCIONALES = [
    {"id": "RF1", "nombre": "Registrar estudiantes",
     "descripcion": "Guarda código, nombres, apellidos, CI (con complemento opcional) y fecha de "
                    "nacimiento; correo y teléfono son opcionales. Código y CI no se repiten."},
    {"id": "RF2", "nombre": "Registrar asistencia",
     "descripcion": "Registra PRESENTE, TARDANZA, AUSENTE o JUSTIFICADO de un estudiante en una fecha "
                    "válida (día académico, no futura). Un solo registro por estudiante y fecha."},
    {"id": "RF3", "nombre": "Consultar historial",
     "descripcion": "Lista las asistencias de un estudiante, de la más reciente a la más antigua, "
                    "con filtro opcional por rango de fechas."},
    {"id": "RF4", "nombre": "Calcular porcentaje de asistencia",
     "descripcion": "Porcentaje = asistidas / clases × 100. La tardanza cuenta la mitad y lo "
                    "justificado no cuenta como clase. Indica si cumple el mínimo exigido."},
    {"id": "RF5", "nombre": "Modificar datos de un estudiante",
     "descripcion": "Permite corregir los datos del estudiante con las mismas validaciones del "
                    "registro. El código no se puede cambiar."},
]

NO_FUNCIONALES = [
    {"id": "RNF1", "nombre": "Integridad de datos",
     "descripcion": "Las reglas se aplican en el programa y en la base de datos (únicos, "
                    "restricciones, claves foráneas y transacciones)."},
    {"id": "RNF2", "nombre": "Disponibilidad durante horas académicas",
     "descripcion": "El sistema debe estar disponible en el horario académico definido. La ruta "
                    "/salud permite monitorear que responde."},
    {"id": "RNF3", "nombre": "Validación y robustez de datos de entrada",
     "descripcion": "Ningún dato incorrecto entra al sistema: todo se valida en el servidor y los "
                    "errores se explican con mensajes claros."},
    {"id": "RNF4", "nombre": "Usabilidad de los formularios",
     "descripcion": "Cada campo muestra un ejemplo de formato y una ayuda corta; los formularios "
                    "conservan lo escrito si hay un error; registrar y consultar están en páginas separadas."},
]
