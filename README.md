# Sistema de control de asistencia

Proyecto de la materia de Ingeniería de Software (versión 1.5).
Permite registrar estudiantes, tomar asistencia, consultar el historial y calcular el
porcentaje de asistencia. Hecho con Python, Flask y SQLite.

## Contenido

1. [Requisitos que cubre](#requisitos-que-cubre)
2. [Instalación](#instalación)
3. [Uso](#uso)
4. [Pruebas](#pruebas)
5. [Estructura del proyecto](#estructura-del-proyecto)
6. [Configuración](#configuración)
7. [Respaldo de datos](#respaldo-de-datos)
8. [Documentación](#documentación)

## Requisitos que cubre

| ID   | Requisito                                           |
|------|-----------------------------------------------------|
| REQ-F01 | Registrar estudiantes                             |
| REQ-F02 | Registrar asistencia                              |
| REQ-F03 | Consultar historial                                |
| REQ-F04 | Calcular porcentaje de asistencia                  |
| REQ-F05 | Modificar datos de un estudiante                   |
| REQ-NF01 | Integridad de datos                               |
| REQ-NF02 | Disponibilidad técnica continua y diagnósticos |
| REQ-NF03 | Validación y robustez de datos de entrada         |
| REQ-USAB01 | Usabilidad de los formularios                    |
| REQ-DOM01 | Unicidad de asistencia                            |
| REQ-DOM02 | Estados permitidos de asistencia                  |
| REQ-DOM03 | Tardanza equivale al 50 %                         |
| REQ-DOM04 | Mínimo de asistencia del 80 %                     |
| REQ-DOM05 | Edad entre 14 y 100 años                          |
| REQ-DOM06 | CI y complemento diferenciados y únicos           |

El detalle de cada uno (criterios, reglas de validación y dónde se implementa) está en
[`docs/REQUISITOS.md`](docs/REQUISITOS.md).

## Instalación

Necesitas Python 3.9 o superior.

```bash
# 1. Crear y activar un entorno virtual
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt
```

## Uso

```bash
# Opcional: cargar estudiantes y asistencias de ejemplo
python scripts/cargar_demo.py

# Iniciar el sistema
python run.py
```

Abre <http://localhost:5000> en el navegador.

| Ruta                           | Qué hace                                  | Req.     |
|--------------------------------|-------------------------------------------|----------|
| `/estudiantes`                 | Lista de estudiantes (con botón de registro) | —     |
| `/estudiantes/nuevo`           | Registrar un estudiante                   | REQ-F01  |
| `/estudiantes/<codigo>/editar` | Corregir datos de un estudiante           | REQ-F05  |
| `/asistencia`                  | Registrar asistencia                      | REQ-F02  |
| `/historial/<codigo>`          | Historial, filtro por fechas y porcentaje | REQ-F03, REQ-F04 |
| `/porcentajes`                 | Porcentaje de todos los estudiantes       | REQ-F04  |
| `/requisitos`                  | Requisitos del sistema                    | —        |
| `/salud`                       | Estado del sistema (JSON)                 | REQ-NF02 |

Si tienes una base de datos de una versión anterior, se actualiza sola al iniciar.

## Pruebas

```bash
python -m unittest discover -s tests -t . -v
```

Son pruebas de humo y de validación: comprueban que cada requisito funciona.
**No** son la evaluación de caja blanca (McCabe), que está pendiente.

## Estructura del proyecto

```
control-asistencia/
├── run.py                       arranca el servidor
├── requirements.txt             dependencias (Flask)
├── README.md
├── asistencia/                  código del sistema
│   ├── config.py                reglas, límites de validación y horario
│   ├── validaciones.py          validadores reutilizables            (REQ-NF03)
│   ├── db.py                    esquema SQLite y migración           (REQ-NF01)
│   ├── estudiantes.py           registrar y editar estudiantes       (REQ-F01, REQ-F05)
│   ├── registro_asistencia.py   registrar asistencia                 (REQ-F02)  ← módulo McCabe 1
│   ├── historial.py             consultar historial                  (REQ-F03)
│   ├── calculo_porcentaje.py    calcular porcentaje                  (REQ-F04)  ← módulo McCabe 2
│   ├── requisitos.py            lista que muestra la página /requisitos
│   ├── disponibilidad.py        horario académico y salud            (REQ-NF02)
│   ├── web.py                   rutas de la interfaz web
│   └── templates/               páginas HTML                         (REQ-USAB01)
├── scripts/
│   ├── cargar_demo.py           datos de ejemplo
│   └── respaldo.py              copia de seguridad de la base de datos
├── tests/                       pruebas de humo y de validación
├── datos/                       aquí se crea la base de datos (asistencia.db)
└── docs/
    ├── REQUISITOS.md            requisitos, reglas de validación e historial de cambios
    └── MODULOS_MCCABE.md        módulos a evaluar (evaluación pendiente)
```

## Configuración

Los valores del sistema están en `asistencia/config.py`:

| Valor                    | Por defecto                  | Para qué sirve                                   |
|--------------------------|------------------------------|--------------------------------------------------|
| `PESO_TARDANZA`          | 0.5                          | Cuánto cuenta una tardanza en el porcentaje      |
| `UMBRAL_ASISTENCIA`      | 80                           | Porcentaje mínimo exigido                        |
| `HORARIO_ACADEMICO`      | lunes a sábado, 07:00–22:00  | Días académicos válidos; no bloquea la disponibilidad técnica |
| `EDAD_MINIMA` / `EDAD_MAXIMA` | 14 / 100                | Rango de edad válido para un estudiante          |

Variables de entorno opcionales:

- `ASISTENCIA_DB`: ruta de la base de datos (por defecto `datos/asistencia.db`).
- `ASISTENCIA_SECRET`: clave de sesión de Flask (conviene cambiarla fuera de las pruebas).

## Respaldo de datos

```bash
python scripts/respaldo.py
```

Crea una copia consistente en `datos/respaldos/`, incluso con el sistema en uso.
Conviene programarla fuera del horario académico.

La disponibilidad técnica no está condicionada por ese horario: `/salud` distingue
el estado de la aplicación y el estado de SQLite, incluye tiempo de respuesta y
puede ser consultada con el sistema activo las 24 horas.

## Documentación

- [`docs/REQUISITOS.md`](docs/REQUISITOS.md): requisitos funcionales, no funcionales, de usabilidad y dominio; matriz de trazabilidad, reglas de validación por campo e historial de cambios.
- [`docs/MODULOS_MCCABE.md`](docs/MODULOS_MCCABE.md): módulos para el análisis de complejidad ciclomática y cómo medirlos.
