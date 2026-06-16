# Cómo ejecutar el API Gateway de Python

## Opción 1: Usando el script start.py (Recomendado)

```bash
# Activar el entorno virtual
.venv\Scripts\activate

# Ejecutar el servidor
python start.py
```

El servidor se ejecutará en: **http://localhost:5000**

## Opción 2: Usando uvicorn directamente

```bash
# Activar el entorno virtual
.venv\Scripts\activate

# Ejecutar con uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```

## Opción 3: Usando el archivo run.bat (Windows)

```bash
run.bat
```

## Verificar que el servidor está funcionando

Abre tu navegador en:
- **Swagger UI**: http://localhost:5000/swagger
- **Health Check**: http://localhost:5000/health

## Endpoints disponibles

| Método | Ruta               | Descripción                                      |
|--------|--------------------|--------------------------------------------------|
| GET    | `/mfa-model/token` | Valida Fortitoken y emite JWT                    |
| GET    | `/auth/me`         | Devuelve identidad del usuario desde el token    |
| GET    | `/health`          | Health check                                     |
| GET    | `/swagger`         | Documentación interactiva (solo desarrollo)      |

## Headers requeridos para `/mfa-model/token`

```
Authorization-Fortitoken: <tu_token_mfa>
clientId: <tu_client_id>
```

## Configuración CORS

El servidor está configurado para aceptar peticiones desde:
- http://localhost:4200
- https://localhost:4200
- http://localhost:4201
- https://localhost:4201

Si necesitas agregar más orígenes, edita el archivo `.env` y agrega:
```
CORS_ORIGINS=http://localhost:4200,http://localhost:3000
```
