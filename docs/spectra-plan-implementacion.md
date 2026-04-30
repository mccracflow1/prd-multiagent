# Plan de Implementación: BotSquad Spectra

**Versión objetivo**: MVP → v1.1  
**Fecha**: Marzo 2026  
**Documento base**: `spectra-requerimientos.md`

---

## Resumen ejecutivo

Spectra se construye en **cuatro frentes de trabajo paralelos** que convergen en la fase de integración. Tres de ellos producen software real; uno produce el contenido intelectual que hace que el software tenga valor.

```
FRENTE A — Infraestructura      FRENTE B — CLI spectra
  Repos + MCP Server              Python CLI + instalador
  SpectraKnowledge DB                     │
          │                               │
          └───────────────┬───────────────┘
                          │
              FRENTE C — Contenido del Framework
                orchestrator + 11 agentes + 17 comandos
                gobierno: constitution + versiones + skills
                          │
                          │
              FRENTE D — Validación E2E
                ciclo completo greenfield + brownfield
                prueba por IDE
```

**Dependencia crítica**: el Frente D no puede arrancar hasta que A, B y C estén completos para al menos un IDE.  
**Paralelismo real**: A y B son completamente independientes entre sí. C puede arrancar desde el día uno — no depende de A ni B para redactar los archivos.

---

## Componentes a construir

| Componente | Tipo | Frente | Versión |
|---|---|---|---|
| Repositorio del gobierno | Repo git + estructura | A | MVP |
| MCP Server | Software (Python/TS) | A | MVP |
| SpectraKnowledge DB | SQLite + schema | A | MVP (schema vacío) / v1.1 (tools activos) |
| CLI `spectra` | Software (Python) | B | MVP |
| `constitution-base.md` | Contenido | C | MVP |
| `approved-versions.json` | Contenido | C | MVP |
| Arquetipos (4) | Contenido | C | MVP |
| Skills Movistar (3 iniciales) | Contenido | C | MVP |
| `orchestrator.md` | Instrucción de agente | C | MVP |
| 11 archivos de agentes | Instrucción de agente | C | MVP |
| 17 comandos × 4 IDEs | Instrucción de agente | C | MVP (13 cmds) / v1.1 (4 cmds) |

---

## Frente A — Infraestructura

### Fase A0 — Repositorio del Gobierno

- [ ] A001 Crear repositorio `botsquad-spectra-gobierno` en la plataforma git de Movistar
- [ ] A002 Configurar protección de rama `main`: PR obligatorio, al menos 1 aprobador del Frente 3
- [ ] A003 Crear estructura de carpetas base: `archetypes/`, `skills/`, `templates/`
- [ ] A004 Crear `constitution-base.md` con contenido mínimo funcional (ver sección 11 del requerimientos)
- [ ] A005 Crear `approved-versions.json` con esquema vacío y nota explicativa
- [ ] A006 Crear `SpectraKnowledge.db` con schema SQLite inicial (ver Fase A2)
- [ ] A007 Crear `.github/workflows/validate-constitution.yml` — valida formato de `constitution-base.md` en cada PR
- [ ] A008 Crear `README.md` del gobierno con: propósito, estructura de carpetas, cómo contribuir, quién es el Frente 3

### Fase A1 — MCP Server

**Tecnología**: Python (FastMCP o implementación directa del protocolo MCP). Sin dependencias externas al stdlib más `sqlite3`.

- [ ] A010 Crear proyecto `spectra-mcp-server/` con estructura: `server.py`, `resources/`, `tools/`, `tests/`
- [ ] A011 Implementar clase base `GovernmentReader` — lee archivos del repo del gobierno dado un path raíz configurable
- [ ] A012 Implementar MCP Resource `government://constitution-base` → retorna contenido de `constitution-base.md`
- [ ] A013 Implementar MCP Resource `government://approved-versions` → retorna contenido de `approved-versions.json` parseado como dict
- [ ] A014 Implementar MCP Tool `list_archetypes()` → lista nombres de carpetas bajo `archetypes/`; retorna `[{"name": str, "description": str}]`
- [ ] A015 Implementar MCP Tool `get_archetype(name: str)` → retorna dict con todos los archivos del arquetipo y su contenido; error si no existe
- [ ] A016 Implementar MCP Tool `list_skills()` → lista nombres de carpetas bajo `skills/` con descripción de una línea
- [ ] A017 Implementar MCP Tool `get_skill(name: str)` → retorna contenido completo del skill; error si no existe
- [ ] A018 Implementar health check endpoint → `{"status": "ok", "government_path": "...", "version": "..."}`
- [ ] A019 Escribir tests unitarios para cada resource y tool (mocks del filesystem)
- [ ] A020 Escribir tests de integración con el repositorio del gobierno real
- [ ] A021 Crear `Dockerfile` del MCP server para deployment containerizado
- [ ] A022 Crear `config.yaml.example` — variables de configuración: `government_repo_path`, `port`, `log_level`
- [ ] A023 Documentar en `README.md`: cómo instalar, configurar y correr el MCP server; cómo configurarlo en cada IDE

### Fase A2 — SpectraKnowledge (Schema MVP + Tools v1.1)

El schema se inicializa en MVP aunque las tools MCP del agente se activan en v1.1.

- [ ] A030 Diseñar schema SQLite completo — tablas: `observations`, índices regulares, índice FTS5
  ```sql
  CREATE TABLE observations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project      TEXT NOT NULL,
    domain       TEXT NOT NULL,
    type         TEXT NOT NULL CHECK(type IN ('bugfix','decision','pattern','gotcha','config','preference')),
    title        TEXT NOT NULL,
    content      TEXT NOT NULL,
    tags         TEXT,         -- JSON array
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by   TEXT NOT NULL
  );
  CREATE INDEX idx_project_domain ON observations(project, domain);
  CREATE INDEX idx_type ON observations(type);
  CREATE VIRTUAL TABLE observations_fts USING fts5(title, content, content=observations, content_rowid=id);
  ```
- [ ] A031 Crear script `init_db.py` — inicializa `SpectraKnowledge.db` con schema vacío
- [ ] A032 Implementar MCP Tool `search_knowledge(query: str, project: str = None, domain: str = None)` → FTS5 sobre title + content; retorna lista de observaciones con campos truncados a 500 chars
- [ ] A033 Implementar MCP Tool `save_knowledge(project, domain, type, title, content, tags=[], created_by)` → insert con validación de campos; retorna id creado
- [ ] A034 Implementar MCP Tool `get_observation(id: int)` → lectura completa por ID sin truncar
- [ ] A035 Escribir tests de las tres tools con DB en memoria (`:memory:`)
- [ ] A036 Integrar las tools en el MCP server (registrar en el servidor)

> **A032–A036**: implementar en Fase A1 pero mantener desactivados (feature flag) hasta v1.1.

### Fase A3 — Infraestructura de Deployment

- [ ] A040 Decidir dónde corre el MCP server: VM interna, container en K8s, o proceso local por dev (documentar la decisión)
- [ ] A041 Configurar el proceso de actualización: cuando `main` del gobierno recibe merge, el MCP server se reinicia o recarga la config
- [ ] A042 Definir URL del MCP server que usará el CLI al generar la config por IDE
- [ ] A043 Crear runbook de operación del MCP server: inicio, parada, logs, troubleshooting

---

## Frente B — CLI `spectra`

**Tecnología**: Python 3.11+. Sin dependencias externas al stdlib (`pathlib`, `shutil`, `subprocess`, `json`, `argparse`).  
**Distribución**: `pip install spectra-cli` o script de instalación único.

### Fase B0 — Setup del Proyecto

- [ ] B001 Crear proyecto `spectra-cli/` con estructura:
  ```
  spectra_cli/
    __init__.py
    main.py           # entrypoint
    commands/
      init.py         # spectra init
    engines/
      detector.py     # greenfield vs brownfield
      placer.py       # placement por IDE
      renderer.py     # template variables
      mcp_config.py   # generador de config MCP
    templates/        # archivos .md que se copian al proyecto
    tests/
  pyproject.toml
  ```
- [ ] B002 Configurar `pyproject.toml`: nombre `spectra-cli`, entrypoint `spectra`, Python ≥3.11
- [ ] B003 Configurar linting (`ruff`) y formatting (`black`) del proyecto
- [ ] B004 Configurar `pytest` con cobertura mínima 80%

### Fase B1 — Detección del Entorno

- [ ] B010 Implementar `detector.py::is_greenfield(repo_path: Path) -> bool`
  - `True` si el repo está vacío o solo tiene `.git/`
  - `False` si tiene archivos de código (`.py`, `.ts`, `.java`, `.go`, etc.) fuera de `spectra/` y `.spectra/`
- [ ] B011 Implementar `detector.py::detect_ide() -> str | None`
  - Detecta por archivos presentes: `.cursor/` → cursor, `.claude/` → claude, `.vscode/` → vscode, `.opencode/` → opencode
  - Retorna `None` si no detecta ninguno
- [ ] B012 Implementar `detector.py::has_spectra(repo_path: Path) -> bool`
  - Verifica si `.spectra/` ya existe → evitar reinicialización accidental
- [ ] B013 Escribir tests de `detector.py` con fixtures de directorios temporales

### Fase B2 — Motor de Placement

- [ ] B020 Implementar `placer.py::get_framework_target(ide: str, repo_path: Path) -> dict[str, Path]`
  Retorna mapa de `filename → destino` según el IDE:
  ```python
  # Claude Code
  {
    "orchestrator.md": Path("~/.claude/commands/orchestrator.md"),
    "spectra.init.md": Path("~/.claude/commands/spectra.init.md"),
    # agents van a .spectra/agents/
    "spec-writer.md": repo_path / ".spectra/agents/spec-writer.md",
    ...
  }
  # Cursor
  {
    "spectra.init.md": repo_path / ".cursor/commands/spectra.init.md",
    ...
  }
  ```
- [ ] B021 Implementar `placer.py::place_files(file_map: dict, overwrite: bool = False) -> list[str]`
  - Crea directorios si no existen
  - Respeta `overwrite=False` → no sobreescribe si ya existe
  - Retorna lista de archivos copiados / saltados
- [ ] B022 Implementar placement específico para VSCode:
  - Genera `.github/copilot-instructions.md` (concatena instrucciones del orquestador)
  - Genera `.vscode/settings.json` con la referencia al MCP server si no existe
- [ ] B023 Escribir tests de `placer.py` con filesystem temporal

### Fase B3 — Renderer de Templates

- [ ] B030 Implementar `renderer.py::render_template(template: str, variables: dict) -> str`
  Reemplaza `{{VARIABLE_NAME}}` en el contenido del template con los valores del dict.
  Variables estándar: `{{PROJECT_NAME}}`, `{{DATE}}`, `{{IDE}}`, `{{MCP_SERVER_URL}}`
- [ ] B031 Implementar `renderer.py::render_file(src: Path, dest: Path, variables: dict)`
  Lee el template, renderiza, escribe en destino
- [ ] B032 Escribir tests del renderer con templates de ejemplo

### Fase B4 — Generador de Config MCP

- [ ] B040 Implementar `mcp_config.py::generate_mcp_config(ide: str, mcp_url: str, repo_path: Path)`
  Genera el archivo de configuración MCP correcto para cada IDE:
  - **Claude Code**: agrega entrada al `~/.claude/settings.json` bajo `mcpServers`
  - **Cursor**: agrega a `.cursor/mcp.json`
  - **VSCode**: agrega a `.vscode/mcp.json` o `settings.json`
  - **OpenCode**: agrega a `.opencode/config.json`
- [ ] B041 Implementar detección de config MCP existente (no sobreescribir — mergear)
- [ ] B042 Escribir tests del generador de config MCP

### Fase B5 — Comando `spectra init`

- [ ] B050 Implementar `commands/init.py::run(agent: str, repo_path: Path, mcp_url: str)`
  Flujo completo:
  1. Verificar que no existe `.spectra/` ya (si existe: pedir confirmación)
  2. Detectar greenfield vs brownfield
  3. Crear estructura `.spectra/agents/`, `.spectra/skills/`, `spectra/changes/active/`, `spectra/changes/archive/`
  4. Render + placement de todos los archivos del framework
  5. Generar config MCP para el IDE
  6. Crear `spectra/constitution.md` a partir del template con placeholders
  7. Crear `spectra/system-spec.md` vacío (greenfield) o con instrucciones de brownfield
  8. Imprimir resumen: archivos creados, próximo paso (`/spectra.init` en el agente)
- [ ] B051 Implementar `--dry-run` flag: muestra qué haría sin ejecutar nada
- [ ] B052 Implementar `--force` flag: sobreescribe archivos existentes (con confirmación)
- [ ] B053 Escribir tests de integración de `spectra init` end-to-end con directorio temporal

### Fase B6 — Entrypoint y Distribución

- [ ] B060 Implementar `main.py` con `argparse`: `spectra init --agent [ide]`, `spectra --version`, `spectra --help`
- [ ] B061 Agregar validación de versión de Python (≥3.11) al inicio
- [ ] B062 Implementar logging: `--verbose` muestra detalle de cada operación
- [ ] B063 Crear `install.sh` — script de instalación one-liner para entornos sin pip configurado
- [ ] B064 Configurar publicación en PyPI interno de Movistar (o repositorio Nexus/Artifactory)
- [ ] B065 Crear `README.md` del CLI: instalación, uso, ejemplos, troubleshooting

---

## Frente C — Contenido del Framework

Este frente no produce código — produce los archivos `.md` que son el framework en sí. Es el frente de mayor valor intelectual y el que más esfuerzo sostenido requiere. Puede arrancar el día uno en paralelo con A y B.

### Fase C0 — Contenido del Gobierno

- [ ] C001 Redactar `constitution-base.md` versión completa
  - Sección "Principios No Negociables" (mínimo 7 principios con descripción completa de cada uno)
  - Sección "Calidad Mínima" (umbrales concretos: cobertura, gates de Sonar, linting)
  - Sección "Seguridad Mínima" (checklist de requisitos de seguridad base)
  - Sección "Estándares de Proceso" (TDD, contratos antes de implementar, aprobaciones)
  - Sección "Governance" (cómo se enmienda, quién aprueba, cómo se migran proyectos existentes)
  - Metadata: `Version: 1.0.0 | Ratified: [fecha] | Owner: Frente 3 BotSquad`

- [ ] C002 Definir `approved-versions.json` versión inicial con el stack real de Movistar
  ```json
  {
    "version": "1.0.0",
    "last_updated": "2026-03-01",
    "approved": {
      "java": ["17", "21"],
      "spring-boot": ["3.2.x"],
      "node": ["20.x LTS"],
      "python": ["3.11", "3.12"],
      ...
    }
  }
  ```

- [ ] C003 Crear arquetipo `microservicio/`:
  - `README.md` — qué es, cuándo usar, decisiones preconfiguradas
  - `structure.md` — árbol de directorios estándar con explicación de cada carpeta
  - `constitution-extension.md` — extensiones del gobierno para este tipo de proyecto
  - `checklist-init.md` — checklist de lo que debe existir antes del primer PR

- [ ] C004 Crear arquetipo `worker/` (misma estructura que C003)
- [ ] C005 Crear arquetipo `pipeline-datos/` (misma estructura que C003)
- [ ] C006 Crear arquetipo `spa/` (misma estructura que C003)

- [ ] C007 Redactar skill `autenticacion-movistar.md`:
  - Qué es: protocolo de auth corporativo (IDP, tokens, scopes)
  - Cuándo aplica: cualquier endpoint que requiera identidad del usuario
  - Cómo implementar: pasos concretos, código de referencia (pseudocódigo)
  - Errores comunes y cómo evitarlos
  - Cómo testear auth en local sin el IDP real

- [ ] C008 Redactar skill `observabilidad-movistar.md`:
  - Stack estándar: qué logger usar, cómo configurarlo
  - Estructura de logs: campos obligatorios (trace_id, service_name, timestamp, level, message)
  - Métricas: qué exponer, cómo nombrar, formato (Prometheus / custom)
  - Trazas: instrumentación estándar
  - Alertas: umbrales base para servicios nuevos

- [ ] C009 Redactar skill `contratos-api-movistar.md`:
  - Estándares de versionado de APIs
  - Estructura de responses (éxito y error)
  - Convenciones de naming (snake_case vs camelCase, fechas en ISO 8601, etc.)
  - Paginación estándar
  - Manejo de errores: estructura de `error_code`, `detail`, `request_id`

### Fase C1 — Orquestador

El orquestador es el archivo más crítico del framework. Un error aquí se propaga a todo.

- [ ] C010 Redactar `orchestrator.md` — primera versión:
  - Rol y responsabilidades (qué coordina, qué nunca ejecuta)
  - Protocolo de delegación paso a paso (8 pasos del requerimientos, con detalle)
  - Protocolo de aprobación: cómo solicitar, cómo registrar, qué hacer si el LO rechaza
  - Manejo de rechazos: máximo 3 intentos, qué hacer al tercer intento
  - Resolución de skills: algoritmo exacto (proyecto → Movistar → Context7)
  - Protocolo de stop: cuándo detener todo y escalar
  - Señales de estado: cómo reportar progreso al LO

- [ ] C011 Revisión del orquestador con un caso de uso real (walkthrough mental del ciclo completo)
- [ ] C012 Ajuste post-revisión y versión final del orquestador

### Fase C2 — Agentes (11 archivos)

Cada agente se redacta siguiendo la estructura del requerimientos: contexto, objetivo, principios, pasos de ejecución, plantillas de output, restricciones, relacionado con.

- [ ] C020 Redactar `spec-writer.md` — basado en sección 5 del requerimientos
  - Pasos de ejecución (12 pasos detallados)
  - Plantilla completa de `spec.md` con campos reales
  - Regla de los 7 supuestos máximos
  - Tabla de gaps del PRD que siempre hay que cubrir

- [ ] C021 Redactar `architect.md`
  - Pasos de ejecución (12 pasos)
  - Plantilla completa de `plan.md` incluyendo sección de contratos por tipo (REST, eventos, DB)
  - Protocolo de stop por dependencia no aprobada
  - Constitution check explícito

- [ ] C022 Redactar `task-planner.md`
  - Pasos de ejecución (9 pasos)
  - Reglas de granularidad con ejemplos de subdivisión
  - Plantilla completa de `tasks.md` con tabla de cobertura
  - Algoritmo de construcción del grafo de dependencias

- [ ] C023 Redactar `implementer.md`
  - Pasos de ejecución diferenciados: TEST-TNNN vs TNNN
  - Checklist "antes de escribir código" (6 verificaciones)
  - Tabla de señales de stop con acción correspondiente
  - Protocolo de TDD explícito (red → green, no saltear)

- [ ] C024 Redactar `verifier.md`
  - 5 verificaciones con criterios exactos
  - Plantilla de reporte de conformidad con tabla de cobertura
  - Protocolo read-only: qué significa exactamente
  - Distinción clara con el Quality Inspector

- [ ] C025 Redactar `archiver.md`
  - Prerequisito del PO (no del LO)
  - 8 pasos de ejecución
  - Plantilla de actualización de `system-spec.md`
  - Protocolo de registro en SpectraKnowledge

- [ ] C026 Redactar `docs-writer.md`
  - Dos modos (contrato vs completo) con pasos diferenciados
  - Plantilla ADR completa
  - Plantilla `evidence/docs-status.md`
  - Regla "no documentar lo obvio" con ejemplos de qué sí y qué no

- [ ] C027 Redactar `commit-crafter.md`
  - Dos modos (por tarea vs por feature)
  - Convención de mensajes con todos los tipos y ejemplos reales
  - Algoritmo de verificación de reversibilidad
  - Protocolo de propuesta + aprobación para reestructuración de historial

- [ ] C028 Redactar `quality-inspector.md`
  - Dos modos (liviano vs sweep)
  - 6 dimensiones con señales observables específicas (no abstractas)
  - Reglas de clasificación BLOQUEANTE / ADVERTENCIA / OPORTUNIDAD con criterios exactos
  - Plantilla de `evidence/quality-report.md`

- [ ] C029 Redactar `security-auditor.md`
  - 7 dimensiones de análisis con patrones de detección específicos
  - Tabla de mapa de flujos de datos
  - Criterios exactos de severidad (CVSS, explotabilidad en contexto)
  - Plantilla de `evidence/security-report.md`

- [ ] C030 Redactar `deploy.md` (stub v1 — mensaje de placeholder + estructura v2)

- [ ] C031 Revisión cruzada de los 11 agentes: verificar consistencia entre ellos (sin overlaps, sin gaps en el flujo)

### Fase C3 — Comandos Spectra (base + adaptaciones por IDE)

Cada comando se redacta primero en versión base agnóstica, luego se adapta a cada IDE. Las adaptaciones son principalmente de formato y convenciones de invocación — el contenido lógico es idéntico.

**Comandos del ciclo principal (MVP)**:

- [ ] C040 Redactar `spectra.init` (base)
  - Flujo greenfield: 5 pasos con aprobaciones
  - Flujo brownfield: 6 pasos, detección de tensiones, protocolo de resolución
  - Instrucción al agente de cómo invocar el CLI `spectra init` desde el IDE
  - Qué hacer si el CLI no está instalado

- [ ] C041 Redactar `spectra.spec` (base)
  - Cómo invocar Spec Writer Agent con el contexto correcto
  - Protocolo de presentación al LO
  - Qué pedir al LO para la aprobación (qué secciones revisar, qué buscar)

- [ ] C042 Redactar `spectra.dsr` (base)
  - Los 4 puntos de verificación del DSR con instrucciones exactas
  - Cómo presentar brechas encontradas al LO
  - Protocolo de re-lanzamiento del Spec Writer con feedback

- [ ] C043 Redactar `spectra.plan` (base)
  - Cómo invocar Architect Agent
  - Invocación automática de Docs Writer en modo contrato al terminar
  - Invocación de `update-agent-context` equivalente (actualizar contexto del IDE)

- [ ] C044 Redactar `spectra.tasks` (base)
  - Cómo invocar Task Planner Agent
  - Verificación de cobertura de CU/CB antes de presentar al LO

- [ ] C045 Redactar `spectra.implement` (base)
  - Flujo completo por tarea: Implementer → Verifier → Quality Inspector → LO → Commit Crafter
  - Cómo determinar la siguiente tarea pendiente
  - Protocolo de presentación del reporte unificado al LO

- [ ] C046 Redactar `spectra.docs` (base)
  - Cómo invocar Docs Writer en modo completo
  - Verificación de que todas las tareas están en [x] antes de lanzar

- [ ] C047 Redactar `spectra.commit` (base)
  - Cómo invocar Commit Crafter en modo por feature
  - Protocolo de propuesta al LO antes de ejecutar

- [ ] C048 Redactar `spectra.quality` (base)
  - Cómo invocar Quality Inspector en modo sweep
  - Protocolo de manejo de BLOQUEANTEs: vuelta al Implementer
  - Protocolo de registro de OPORTUNIDADes en SpectraKnowledge

- [ ] C049 Redactar `spectra.security` (base)
  - Cómo invocar Security Auditor
  - Protocolo de manejo de CRÍTICOs (sin override posible)
  - Protocolo de manejo de ALTOs (decisión documentada)

- [ ] C050 Redactar `spectra.evidence` (base)
  - Lista de verificación de los 7 archivos de evidencia
  - Cómo generar `evidence/evidence-summary.md`

- [ ] C051 Redactar `spectra.dod` (base)
  - Checklist completa de 12 ítems con verificación automática
  - Protocolo de invocación del Archiver Agent post-aprobación del PO

- [ ] C052 Redactar `spectra.fastlane` (base)
  - Los 5 pasos y 2 aprobaciones
  - Evaluación de los 5 criterios de elegibilidad
  - Protocolo de redirección al ciclo completo
  - Límites: máximo 3 abiertos, regla de los 8 en 2 semanas

**Adaptaciones por IDE** (4 IDEs × 13 comandos MVP = 52 archivos):

- [ ] C060 Adaptar los 13 comandos para Claude Code (`~/.claude/commands/spectra.*.md`)
  - Formato de invocación: `/spectra.init`, `/spectra.spec`, etc.
  - Variables: `$ARGUMENTS` para inputs opcionales
  - Instrucciones de contexto de conversación de Claude Code

- [ ] C061 Adaptar los 13 comandos para Cursor (`.cursor/commands/spectra.*.md`)
  - Formato de invocación según las convenciones de Cursor
  - Variables de Cursor si las hay

- [ ] C062 Adaptar los 13 comandos para VSCode + GitHub Copilot
  - Integración con `.github/copilot-instructions.md`
  - Comandos de Copilot chat (`@workspace /spectra-init`, etc.)

- [ ] C063 Adaptar los 13 comandos para OpenCode (`.opencode/commands/`)
  - Formato según convenciones de OpenCode

**Comandos de soporte (v1.1)**:

- [ ] C070 Redactar `spectra.dar` (base + 4 IDEs) — verificación de consistencia entre artefactos
- [ ] C071 Redactar `spectra.status` (base + 4 IDEs) — estado del feature activo
- [ ] C072 Redactar `spectra.continue` (base + 4 IDEs) — retomar feature interrumpido
- [ ] C073 Redactar `spectra.learn` (base + 4 IDEs) — registro manual en SpectraKnowledge

---

## Frente D — Validación End-to-End

Este frente no puede arrancar hasta que A, B y C estén completos para al menos Claude Code.

### Fase D0 — Setup del Entorno de Validación

- [ ] D001 Crear repositorio vacío de prueba `spectra-test-greenfield`
- [ ] D002 Crear repositorio de prueba `spectra-test-brownfield` con código existente de un microservicio simple
- [ ] D003 Preparar PRD de prueba para el feature de validación (algo simple y representativo)
- [ ] D004 Verificar que el MCP server está corriendo y accesible desde el IDE de prueba

### Fase D1 — Validación Ciclo Completo (Claude Code)

- [ ] D010 Ejecutar `spectra init --agent claude` en `spectra-test-greenfield` → verificar estructura creada
- [ ] D011 Ejecutar `/spectra.init` en el agente → verificar `constitution.md` generada con valores correctos
- [ ] D012 Depositar PRD de prueba en `spectra/changes/active/test-feature/prd.md`
- [ ] D013 Ejecutar `/spectra.spec` → verificar que `spec.md` tiene todos los campos, supuestos marcados, sin tecnología
- [ ] D014 Ejecutar `/spectra.dsr` → verificar que detecta al menos una brecha intencional plantada en el PRD
- [ ] D015 Ejecutar `/spectra.plan` → verificar `plan.md` con contratos completos, constitution check, sin dependencias no aprobadas
- [ ] D016 Verificar que Docs Writer generó `evidence/contracts-docs/` automáticamente al terminar el plan
- [ ] D017 Ejecutar `/spectra.tasks` → verificar `tasks.md` con fases, TEST antes de implementación, tareas de 30-90 min
- [ ] D018 Ejecutar `/spectra.implement` (primera tarea) → verificar código + reporte Verifier + reporte Quality Inspector liviano
- [ ] D019 Ejecutar `/spectra.implement` (segunda tarea) → verificar Commit Crafter generó commit automáticamente
- [ ] D020 Completar todas las tareas del feature de prueba
- [ ] D021 Ejecutar `/spectra.docs` → verificar README actualizado, ADR generado, docs-status.md
- [ ] D022 Ejecutar `/spectra.quality` → verificar que el reporte clasifica hallazgos correctamente
- [ ] D023 Ejecutar `/spectra.security` → verificar que detecta vulnerabilidad intencional plantada en el código
- [ ] D024 Ejecutar `/spectra.evidence` → verificar consolidación de toda la evidencia
- [ ] D025 Ejecutar `/spectra.dod` → verificar checklist completa, invocación del Archiver
- [ ] D026 Verificar que `system-spec.md` se actualizó y el feature está en `archive/`

### Fase D2 — Validación Brownfield

- [ ] D030 Ejecutar `spectra init --agent claude` en `spectra-test-brownfield`
- [ ] D031 Verificar detección de tensiones: el Architect Agent identifica divergencias entre el código existente y el gobierno
- [ ] D032 Verificar protocolo de resolución de tensiones: cada tensión requiere decisión explícita del LO
- [ ] D033 Verificar que `system-spec.md` refleja el estado real del sistema existente
- [ ] D034 Ejecutar ciclo completo de un feature sobre el brownfield

### Fase D3 — Validación Fast Lane

- [ ] D040 Ejecutar `/spectra.fastlane "corregir mensaje de error en validación de email"` → debe completarse como Fast Lane
- [ ] D041 Ejecutar `/spectra.fastlane "agregar campo nuevo al contrato de la API"` → debe rechazarse y redirigir al ciclo completo
- [ ] D042 Verificar límite de 3 Fast Lanes simultáneos

### Fase D4 — Validación Multi-IDE

- [ ] D050 Repetir D010–D025 en Cursor
- [ ] D051 Repetir D010–D025 en VSCode + GitHub Copilot
- [ ] D052 Repetir D010–D025 en OpenCode
- [ ] D053 Documentar diferencias de comportamiento entre IDEs y ajustar adaptaciones

### Fase D5 — Correcciones Post-Validación

- [ ] D060 Registrar todos los problemas encontrados durante D1–D4
- [ ] D061 Priorizar correcciones: CRÍTICAS (bloquean el flujo) vs MEJORAS (experiencia)
- [ ] D062 Implementar correcciones críticas
- [ ] D063 Re-validar los flujos corregidos
- [ ] D064 Actualizar `spectra-requerimientos.md` con lo aprendido en la validación

---

## Fase v1.1 — SpectraKnowledge + Comandos de Soporte

No es prerequisito del MVP. Se puede arrancar cuando el MVP esté validado.

- [ ] V101 Activar MCP Tools de SpectraKnowledge en el server (feature flag → on)
- [ ] V102 Integrar `save_knowledge()` en el Archiver Agent (paso 7 de su flujo)
- [ ] V103 Integrar `search_knowledge()` en el orquestador (consulta antes de lanzar agentes)
- [ ] V104 Integrar `save_knowledge()` en Quality Inspector (guardar OPORTUNIDADes no abordadas)
- [ ] V105 Integrar `save_knowledge()` en Security Auditor (guardar MEDIOs y ALTOs mitigados)
- [ ] V106 Desplegar comandos de soporte: `spectra.dar`, `spectra.status`, `spectra.continue`, `spectra.learn` (tareas C070–C073)
- [ ] V107 Validación E2E de v1.1: verificar que SpectraKnowledge recibe registros y los sirve en consultas posteriores

---

## Fase v2 — Deploy Agent

- [ ] V201 Implementar `deploy.md` completo (reemplazar stub)
- [ ] V202 Implementar lógica greenfield: generación de config de pipeline desde cero
- [ ] V203 Implementar lógica brownfield: conexión al pipeline existente
- [ ] V204 Implementar protocolo de aprobación de config antes de ejecutar
- [ ] V205 Validación E2E del Deploy Agent en ambos modos

---

## Matriz de Dependencias

```
A001 → A007, A008
A010 → A018 → A019 → A020 → A021 → A042
A030 → A031 → (A032–A036 en paralelo) → A036

B001 → B002 → B003 → B004
B010 → B013
B020 → B023
B030 → B032
B040 → B042
B050 → (requiere B010, B020, B030, B040) → B051 → B052 → B060 → B065

C001 → C007, C008, C009  [gobierno base antes que skills]
C003–C006 [arquetipos — paralelos entre sí]
C010 → C011 → C012  [orquestador: redactar → revisar → ajustar]
C020–C030 [agentes — paralelos entre sí, pero C024 (verifier) mejor después de C023 (implementer)]
C031 [revisión cruzada — requiere C020–C030 completos]
C040–C052 [comandos MVP base — paralelos entre sí]
C060–C063 [requieren C040–C052]
C070–C073 [v1.1 — independientes del MVP]

D001–D004 [requieren A001, A021, B060, C012, C031, C060]
D010–D026 [requieren D001–D004 — secuenciales entre sí]
D030–D034 [pueden correr en paralelo con D010–D026]
D040–D042 [requieren D010 completo]
D050–D052 [requieren D010–D026 completos y C061–C063]
D060–D064 [requieren D010–D053 completos]

V101–V107 [requieren D064 + C070–C073]
V201–V205 [independientes, pueden arrancar en paralelo con v1.1]
```

---

## Resumen por Versión

### MVP — Lo mínimo que entrega valor real

| Frente | Tareas | Componentes entregados |
|---|---|---|
| A (Infra) | A001–A023 (excluyendo A032–A036) | Gobierno repo + MCP server sin SpectraKnowledge |
| B (CLI) | B001–B065 | `spectra init` para 4 IDEs |
| C (Framework) | C001–C063 | 11 agentes + 13 comandos × 4 IDEs |
| D (Validación) | D001–D064 | Sistema validado en 4 IDEs |

**Total MVP**: ~110 tareas.

### v1.1 — SpectraKnowledge + comandos de soporte

| Tareas | Componentes entregados |
|---|---|
| A032–A036, V101–V107, C070–C073 | SpectraKnowledge activo + 4 comandos adicionales |

**Total v1.1**: ~20 tareas adicionales.

### v2 — Deploy Agent

| Tareas | Componentes entregados |
|---|---|
| V201–V205 | Deploy Agent greenfield y brownfield |

**Total v2**: ~5 tareas adicionales.

---

## Lo que NO está en este plan (por decisión explícita)

| Qué | Por qué no está |
|---|---|
| Análisis de seguridad dinámico (pentest) | El Security Auditor hace análisis estático. El pentest es responsabilidad del pipeline. |
| Generación automática de código de tests | El Implementer escribe tests. No hay un agente separado de "test generation". |
| Integración con Jira / Linear | Kuby maneja el PRD. Spectra no conoce Jira. |
| Dashboard o UI web de Spectra | Spectra vive en el IDE. No hay interfaz propia. |
| Rollback automático de deployments | Es responsabilidad del pipeline CI/CD, fuera de Spectra. |
| Análisis de cobertura propio | El Quality Inspector lee el reporte de cobertura generado por el pipeline — no lo genera. |

---

*Plan de Implementación BotSquad Spectra v1.0 · Marzo 2026*  
*Basado en: `spectra-requerimientos.md`*
