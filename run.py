"""Arranca el servidor:  python run.py   ->  http://localhost:5000"""
from asistencia.web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
