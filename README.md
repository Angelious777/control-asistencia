# Sistema de control de asistencia

Proyecto de la materia de Ingeniería de Software. Python + Flask + SQLite.

## Ejecutar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/cargar_demo.py    # opcional: datos de ejemplo
python run.py                    # abre http://localhost:5000
```

Pruebas de humo (verifican que todo funciona; **no** son la evaluación de caja blanca):

```bash
python -m unittest discover -s tests -t . -v
```

## Estructura

```
asistencia/
  config.py               reglas y horario (estados, peso de tardanza, umbral, horas académicas)
  db.py                   esquema SQLite con restricciones (RNF1)
  estudiantes.py          RF1
  registro_asistencia.py  RF2  <- módulo McCabe 1
  historial.py            RF3
  calculo_porcentaje.py   RF4  <- módulo McCabe 2
  disponibilidad.py       RNF2 (horario académico y chequeo de salud)
  web.py + templates/     interfaz web
scripts/                  respaldo.py, cargar_demo.py
tests/                    pruebas de humo
docs/
  REQUISITOS.md           requisitos RF/RNF, trazabilidad e historial de cambios
  MODULOS_MCCABE.md       módulos a evaluar (evaluación pendiente)
```

## Rutas web

| Ruta                  | Función                              |
|-----------------------|--------------------------------------|
| `/estudiantes`        | Registrar y listar estudiantes (RF1) |
| `/asistencia`         | Registrar asistencia (RF2)           |
| `/historial/<codigo>` | Historial y porcentaje (RF3, RF4)    |
| `/porcentajes`        | Porcentaje de todos (RF4)            |
| `/salud`              | Estado del sistema (RNF2)            |

## Configuración

Todo en `asistencia/config.py`. Variables de entorno opcionales:
`ASISTENCIA_DB` (ruta de la base de datos) y `ASISTENCIA_SECRET` (clave de sesión).
