---
description: Generar la documentación completa del proyecto en docs/ con estructura jerárquica y diagramas Mermaid.
---

## User Input

```text
$ARGUMENTS
```

You **MUST** consider the user input before proceeding (if not empty).

## Objetivo

Generar la documentación técnica completa del proyecto en la carpeta `docs/`, con una estructura jerárquica estándar de documentación de producto de desarrollo, todo en **español**, usando **Mermaid.js** para diagramas.

## Rol del Agente

**ACTUAR COMO:** Arquitecto de Software Senior y Technical Writer experto.

**INSTRUCCIONES DE GENERACIÓN:**

1. **Analiza el código fuente:** Lee todos los archivos relevantes del proyecto (código, tests, configuración, README, specs si existen) para entender la lógica de negocio, modelos de datos e infraestructura.
2. **Lenguaje:** Genera todo el contenido en **Español**.
3. **Formato:** Usa Markdown (`.md`) para texto y bloques de código `mermaid` para los diagramas (archivos `.mermaid` en `diagramas-uml/`).

## Outline

### 1. Crear la estructura de carpetas

Crea en la raíz del proyecto la siguiente estructura (y los archivos indicados):

```text
docs/
├── 00-general/
│   ├── README.md                # Visión general del proyecto
│   ├── roadmap.md               # Futuro del proyecto y hitos
│   └── changelog.md             # Historial de versiones
│
├── 01-requisitos/
│   ├── historias-usuario.md     # User Stories y criterios de aceptación
│   ├── funcionales.md           # Requerimientos funcionales
│   └── no-funcionales.md        # Requerimientos (SLA, seguridad, rendimiento)
│
├── 02-arquitectura/
│   ├── decisiones-tecnicas.md   # ADR (Architecture Decision Records)
│   ├── modelo-datos.md          # Esquema de BD y diccionario de datos (o equivalente)
│   ├── seguridad.md             # Autenticación y autorización (si aplica)
│   └── diagramas-uml/
│       ├── 01-casos-uso.mermaid
│       ├── 02-clases.mermaid
│       ├── 03-objetos.mermaid
│       ├── 04-componentes.mermaid
│       ├── 05-despliegue.mermaid
│       ├── 06-secuencia.mermaid
│       ├── 07-actividades.mermaid
│       ├── 08-estados.mermaid
│       └── 09-temporal.mermaid
│
├── 03-desarrollo/
│   ├── setup.md                 # Guía de instalación y configuración local
│   ├── estandares.md            # Guía de estilo, linter y commits
│   └── api-reference.md         # Documentación de endpoints/funciones/herramientas
│
├── 04-qa-testing/
│   ├── plan-pruebas.md          # Estrategia de testing
│   └── casos-prueba.md          # Casos de prueba manuales o automatizados
│
└── 05-manuales/
    ├── usuario-final.md         # Guía para el usuario final
    └── operaciones.md           # Guía para DevOps/SRE (despliegues, logs)
```

Si el proyecto no tiene base de datos ni seguridad explícita, adapta `modelo-datos.md` y `seguridad.md` al contexto (por ejemplo: modelos conceptuales, datos en memoria, o "no aplica" con breve justificación).

### 2. Detalle de los diagramas UML (Mermaid)

Genera el código Mermaid en `docs/02-arquitectura/diagramas-uml/` basándote en el código analizado:

| Archivo | Contenido | Sintaxis Mermaid |
|--------|-----------|-------------------|
| **01-casos-uso.mermaid** | Actores (Usuario, Admin, Sistema) y óvalos de funcionalidad (ej. "Calcular expresión", "Añadir herramienta"). | `usecaseDiagram` o `graph LR` con óvalos. |
| **02-clases.mermaid** | Clases principales, interfaces y relaciones (herencia, composición). Atributos (+público, -privado) y métodos. | `classDiagram`. |
| **03-objetos.mermaid** | Escenario con instancias concretas (ej. `servidor:MCP`, `calc:Calculator`). | `classDiagram` con instancias o `graph` con nodos. |
| **04-componentes.mermaid** | Módulos (Cliente MCP, Servidor FastMCP, Herramientas, etc.) y sus dependencias. | `C4Context` o `graph TB` con `subgraph`. |
| **05-despliegue.mermaid** | Infraestructura (proceso local, STDIO, contenedores si aplican). | `graph TB` con nodos tipo `node "Proceso"`. |
| **06-secuencia.mermaid** | Flujo MÁS IMPORTANTE (ej. invocación de herramienta calculator). Paso a paso. | `sequenceDiagram` con `actor`, `participant`, `->>`, `activate/deactivate`. |
| **07-actividades.mermaid** | Diagrama de flujo de un algoritmo relevante (ej. evaluación de expresión, registro de herramientas). | `flowchart TD` con rombos `{}` y rectángulos `[]`. |
| **08-estados.mermaid** | Entidad con ciclo de vida si existe (ej. sesión MCP, estado de herramienta); transiciones. | `stateDiagram-v2` con `[*]` para inicio/fin. |
| **09-temporal.mermaid** | Estado de componentes en el tiempo (cronograma de eventos en una petición). | `timingDiagram` con secciones y escala de tiempo. |

Si alguna vista no aplica al proyecto (p. ej. sin máquina de estados), genera un diagrama mínimo que describa el concepto más cercano o un comentario en el archivo explicando "N/A" y por qué.

### 3. Contenido de cada sección

- **00-general/README.md:** Visión del proyecto, propósito, público objetivo, enlaces a resto de docs.
- **00-general/roadmap.md:** Hitos futuros y prioridades (inferidos del código o "Por definir").
- **00-general/changelog.md:** Historial de versiones (a partir de `pyproject.toml`/package.json o "Por mantener").
- **01-requisitos/:** Requisitos e historias derivados del comportamiento actual del código y del README.
- **02-arquitectura/:** ADRs, modelo de datos (o equivalente), seguridad si aplica, y los 9 diagramas en `diagramas-uml/`.
- **03-desarrollo/setup.md:** Instalación (uv, venv), dependencias, cómo ejecutar (incl. `uv run python main.py`).
- **03-desarrollo/estandares.md:** Estilo de código, linter (pyright), formateo, convención de commits si existe.
- **03-desarrollo/api-reference.md:** Herramientas MCP (calculator, etc.), parámetros, ejemplos de uso.
- **04-qa-testing/:** Estrategia de pruebas (unitarias, integración) y casos de prueba alineados con `tests/`.
- **05-manuales/:** Guía de uso para quien consume el servidor MCP; operaciones (logs, variables de entorno, despliegue).

### 4. Ejecución

1. Crear primero la estructura de carpetas y los archivos vacíos o con un título si es necesario.
2. Rellenar archivo por archivo: primero 00-general, luego 01-requisitos, 02-arquitectura (incluidos todos los `.mermaid`), 03-desarrollo, 04-qa-testing, 05-manuales.
3. En cada `.mermaid`, incluir solo el código del diagrama (sin envolver en ` ```mermaid `); el archivo es ya código Mermaid.
4. Al final, reportar: estructura creada, archivos generados y dónde está el índice principal (`docs/00-general/README.md` o un `docs/README.md` que enlace a todo).

### 5. Índice raíz de docs (opcional pero recomendado)

Crear `docs/README.md` en la raíz de `docs/` con enlaces a:

- Visión general → `00-general/README.md`
- Roadmap → `00-general/roadmap.md`
- Changelog → `00-general/changelog.md`
- Requisitos → `01-requisitos/`
- Arquitectura y diagramas → `02-arquitectura/`
- Desarrollo (setup, estándares, API) → `03-desarrollo/`
- QA y pruebas → `04-qa-testing/`
- Manuales → `05-manuales/`

## Ejemplos de referencia Mermaid

**Secuencia (06-secuencia.mermaid):**

```mermaid
sequenceDiagram
    autonumber
    actor User as Usuario
    participant Client as Cliente MCP
    participant Server as Servidor FastMCP
    participant Tool as Herramienta Calculator

    User->>Client: Invoca herramienta calculator
    Client->>Server: Tool call (expresión)
    activate Server
    Server->>Tool: Evalúa expresión
    Tool-->>Server: Resultado
    Server-->>Client: Respuesta
    deactivate Server
    Client-->>User: Muestra resultado
```

**Estados (08-estados.mermaid):**

```mermaid
stateDiagram-v2
    [*] --> Inactivo
    Inactivo --> Conectado: Cliente conecta (STDIO)
    Conectado --> Procesando: Tool call
    Procesando --> Conectado: Respuesta enviada
    Conectado --> [*]: Cliente desconecta
```

**Temporal (09-temporal.mermaid):**

```mermaid
timingDiagram
    title Flujo de una invocación Calculator
    axisFormat %S
    section Cliente
        Envía expresión   : 0, 1
        Espera resultado  : 1, 3
    section Servidor
        Recibe y parsea   : 1, 2
        Evalúa y responde : 2, 3
```

## Notas

- Si existe `specs/` o `.specify/` con spec.md, plan.md o tasks.md, úsalos para enriquecer requisitos y arquitectura.
- Mantén coherencia con el README principal del proyecto y con `pyproject.toml` (nombre, versión, descripción).
- No inventes funcionalidades que no existan en el código; documenta lo que el proyecto hace hoy y deja explícito lo que está "por definir" o "futuro".
