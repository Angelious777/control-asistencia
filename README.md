# Sistema de control de asistencia

Proyecto de la materia de Ingeniería de Software (versión 1.2).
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
| RF1  | Registrar estudiantes                               |
| RF2  | Registrar asistencia                                |
| RF3  | Consultar historial                                 |
| RF4  | Calcular porcentaje de asistencia                   |
| RF5  | Modificar datos de un estudiante                    |
| RNF1 | Integridad de datos                                 |
| RNF2 | Disponibilidad durante horas académicas             |
| RNF3 | Validación y robustez de datos de entrada           |
| REQ-USAB1 | Usabilidad de los formularios                  |
| REQ-DOM1 | Unicidad de asistencia                          |
| REQ-DOM2 | Estados permitidos de asistencia                 |
| REQ-DOM3 | Tardanza equivale al 50 %                         |
| REQ-DOM4 | Mínimo de asistencia del 80 %                     |
| REQ-DOM5 | Edad entre 14 y 100 años                          |
| REQ-DOM6 | CI y complemento diferenciados y únicos           |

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
| `/estudiantes/nuevo`           | Registrar un estudiante                   | RF1      |
| `/estudiantes/<codigo>/editar` | Corregir datos de un estudiante           | RF5      |
| `/asistencia`                  | Registrar asistencia                      | RF2      |
| `/historial/<codigo>`          | Historial, filtro por fechas y porcentaje | RF3, RF4 |
| `/porcentajes`                 | Porcentaje de todos los estudiantes       | RF4      |
| `/requisitos`                  | Requisitos del sistema                    | —        |
| `/salud`                       | Estado del sistema (JSON)                 | RNF2     |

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
│   ├── validaciones.py          validadores reutilizables            (RNF3)
│   ├── db.py                    esquema SQLite y migración           (RNF1)
│   ├── estudiantes.py           registrar y editar estudiantes       (RF1, RF5)
│   ├── registro_asistencia.py   registrar asistencia                 (RF2)  ← módulo McCabe 1
│   ├── historial.py             consultar historial                  (RF3)
│   ├── calculo_porcentaje.py    calcular porcentaje                  (RF4)  ← módulo McCabe 2
│   ├── requisitos.py            lista que muestra la página /requisitos
│   ├── disponibilidad.py        horario académico y salud            (RNF2)
│   ├── web.py                   rutas de la interfaz web
│   └── templates/               páginas HTML                         (REQ-USAB1)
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
| `HORARIO_ACADEMICO`      | lunes a sábado, 07:00–22:00  | Horas de disponibilidad y días de asistencia     |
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

## Documentación

- [`docs/REQUISITOS.md`](docs/REQUISITOS.md): requisitos funcionales, no funcionales, de usabilidad y dominio; matriz de trazabilidad, reglas de validación por campo e historial de cambios.
- [`docs/MODULOS_MCCABE.md`](docs/MODULOS_MCCABE.md): módulos para el análisis de complejidad ciclomática y cómo medirlos.
