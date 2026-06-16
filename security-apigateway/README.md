# security-apigateway

**API Gateway de seguridad en Python (FastAPI)**  
Migrado desde ASP.NET Core — valida identidad MFA (Fortitoken) y emite JWT propios antes de delegar peticiones a backends internos.

---

## Arquitectura

```
security-apigateway/
├── app/
│   ├── main.py                  # Punto de entrada, pipeline FastAPI
│   ├── core/
│   │   ├── config.py            # Settings (pydantic-settings + .env)
│   │   ├── dependencies.py      # Inyección de dependencias (DI)
│   │   └── exceptions.py        # Excepciones de dominio
│   ├── models/
│   │   └── schemas.py           # Modelos Pydantic (request / response)
│   ├── services/
│   │   ├── mfa_service.py       # Validación MFA Fortitoken → proveedor externo
│   │   ├── jwt_service.py       # Generación y validación de JWT
│   │   └── gateway_client.py    # Orquestador principal (flujo completo)
│   ├── routers/
│   │   └── security_router.py   # Endpoints REST
│   └── middleware/
│       └── cors_logging.py      # Logging CORS + cabeceras de seguridad
└── tests/
    ├── test_models.py
    └── test_services.py
```

### Equivalencias .NET → Python

| .NET (ASP.NET Core)        | Python (FastAPI)                     |
|----------------------------|--------------------------------------|
| `Program.cs`               | `app/main.py`                        |
| `appsettings.json`         | `app/core/config.py` + `.env`        |
| `ServiceController.cs`     | `app/routers/security_router.py`     |
| `Client.cs`                | `app/services/gateway_client.py`     |
| `mfaService.cs`            | `app/services/mfa_service.py`        |
| `JwtTokenService.cs`       | `app/services/jwt_service.py`        |
| `UResult.cs`               | `app/models/schemas.py::GatewayResponse` |
| `ExternalActException.cs`  | `app/core/exceptions.py`             |
| `middleware.cs`            | `app/middleware/cors_logging.py`      |
| `InitCertService.cs`       | `ssl_verify=False` en `httpx.AsyncClient` |
| `AddTransient<T>()`        | `Depends()` en `app/core/dependencies.py` |
| `[Authorize]`              | `Depends(get_current_user)`          |
| `Moq`                      | `unittest.mock` + `respx`            |

---

## Endpoints

| Método | Ruta               | Auth         | Descripción                                      |
|--------|--------------------|--------------|--------------------------------------------------|
| GET    | `/mfa-model/token` | Ninguna      | Valida Fortitoken y emite JWT                    |
| GET    | `/auth/me`         | Bearer JWT   | Devuelve identidad del usuario desde el token    |
| GET    | `/health`          | Ninguna      | Health check                                     |
| GET    | `/swagger`         | Dev only     | Documentación interactiva (Swagger UI)           |

### Headers requeridos en `/mfa-model/token`

| Header                    | Descripción                         |
|---------------------------|-------------------------------------|
| `Authorization-Fortitoken`| Token MFA emitido por Fortitoken    |
| `clientId`                | Identificador del cliente OAuth     |

---

## Configuración

Copia `.env.example` a `.env` y rellena los valores:

```bash
cp .env.example .env
```

Variables clave:

| Variable                    | Descripción                                        |
|-----------------------------|----------------------------------------------------|
| `JWT_SECRET_KEY`            | Clave HMAC-SHA256 (mín. 32 caracteres)             |
| `JWT_ISSUER`                | Emisor del JWT                                     |
| `JWT_AUDIENCE`              | Audiencia del JWT                                  |
| `JWT_EXPIRATION_MINUTES`    | Tiempo de vida del token (minutos)                 |
| `URL_VALIDATE_FORTITOKEN`   | Endpoint externo de validación MFA                 |
| `URL_INFO_USER`             | Endpoint externo de info de usuario                |
| `GROUPS_APP`                | Grupos autorizados, separados por coma             |
| `CORS_ORIGINS`              | Orígenes CORS permitidos (vacío = localhost dev)   |
| `SSL_VERIFY`                | `false` = omite verificación SSL (solo desarrollo) |

---

## Inicio rápido

```bash
# 1. Crear entorno virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/macOS

# 2. Instalar dependencias
pip install -e ".[dev]"

# 3. Configurar variables
cp .env.example .env
# editar .env con los valores reales

# 4. Levantar el servidor
uvicorn app.main:app --reload --port 5000

# 5. Swagger UI (modo desarrollo)
# http://localhost:5000/swagger
```

---

## Tests

```bash
pytest --cov=app --cov-report=term-missing
```

---

## Notas de seguridad

- `SSL_VERIFY=false` reproduce el comportamiento de `InitCertService.cs` en .NET.  
  **En producción**, establece `SSL_VERIFY=true` y provee los certificados del proveedor MFA.
- El `JWT_SECRET_KEY` del `.env.example` es de ejemplo. Genera uno seguro en producción:
  ```python
  python -c "import secrets; print(secrets.token_hex(32))"
  ```
