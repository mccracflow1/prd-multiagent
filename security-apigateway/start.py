"""
Script de inicio del servidor de desarrollo.
Ejecuta: python start.py
"""
import sys
import os

# Asegurar que estamos usando el entorno virtual
venv_python = os.path.join(os.path.dirname(__file__), ".venv", "Scripts", "python.exe")
if os.path.exists(venv_python) and sys.executable != venv_python:
    print(f"Reiniciando con el Python del entorno virtual: {venv_python}")
    os.execv(venv_python, [venv_python] + sys.argv)

import uvicorn

if __name__ == "__main__":
    print("Iniciando servidor en http://0.0.0.0:5000")
    print("Swagger UI disponible en: http://localhost:5000/swagger")
    print("Presiona CTRL+C para detener el servidor")
    print("-" * 60)
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info",
    )
