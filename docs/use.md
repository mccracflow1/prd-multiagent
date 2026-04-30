# Guía de uso: Spectra (CLI + agentes en el IDE)

Este documento describe **cómo gestionar un proyecto** con **Spectra**: el ejecutable de terminal `spectra` y el trabajo con **agentes** en el editor (Cursor y otros). Complementa el [`README.md`](README.md) y el [`specs/001-spectra-sdd-framework/quickstart.md`](specs/001-spectra-sdd-framework/quickstart.md).

Para **reconstruir o entender el flujo Specify / comandos `speckit`** (`.specify/`, constitución, orden de lectura de archivos), ver la especificación en la raíz: [`spec.md`](spec.md).

---

## 1. Dos ideas que no se deben mezclar

| Concepto | Ubicación |
|----------|-----------|
| **Paquete Python `spectra`** | `src/spectra/` — es el código del **framework** (CLI Typer). |
| **Carpeta `spectra/` en la raíz del repo de trabajo** | Artefactos **del proyecto que estás construyendo** (constitución, cambios, PRD/spec, etc.). Se crea con `spectra init`. |
| **`.spectra/`** | Orquestador en Markdown (`orchestrator.md`), portable entre IDEs. |

Todo comando en este doc asume que estás en la **raíz del repo consumidor** (donde corre tu Git y donde vive `spectra/` tras `init`), salvo que indiques `--repo-root`.

---

## 2. Instalación y ayuda

```bash
uv sync
uv run spectra --help
uv run spectra version
```

Opción global:

- `--repo-root <ruta>` — si no estás en el directorio del repo, fijá la raíz donde está `spectra/` y `.spectra/`.

---

## 3. Primera vez: inicializar el proyecto (`init`)

1. Repo **Git** (recomendado; varios flujos asumen repo versionado).
2. Ejecutá:

```bash
uv run spectra init --agent cursor
```

`--agent` puede ser: `claude` | `cursor` | `vscode` | `opencode`.

**Qué crea:**

- **`spectra/`** — `constitution.md` (con matriz de aprobaciones en frontmatter), `changes/active/`, `layer1/`, `archive/`, etc.
- **`.spectra/orchestrator.md`** — rol del orquestador (coordina, no implementa).
- **Comandos de agente** en la carpeta del IDE, con nombre **`spectra-<rol>.md`**:

| IDE | Carpeta |
|-----|---------|
| Cursor | `.cursor/commands/` |
| Claude | `.claude/commands/` |
| VS Code | `.vscode/spectra-agents/` |
| OpenCode | `.opencode/commands/` |

**Roles instalados (plantillas):** `spec-writer`, `architect`, `task-planner`, `implementer`, `verifier`, `archiver`, `deploy` → archivos `spectra-spec-writer.md`, `spectra-architect.md`, etc.

3. **Editá `spectra/constitution.md`** y ajustá la **matriz de aprobaciones** (qué roles deben aprobar en cada fase: `spec`, `plan`, `tasks`, …). El CLI **bloquea** `plan`/`tasks` si faltan aprobaciones registradas.

---

## 4. Flujo SDD recomendado (capa 2 — cambio de producto)

Un **cambio** vive en `spectra/changes/active/<id>/`. Sustituí `<id>` por un identificador corto (ej. `quadratica`, `001-auth`).

### 4.1 Orden lógico (resumen)

```text
PRD → spec → fidelity → [aprobar spec] → plan → [aprobar plan] → tasks → dar → implement → verify → evidence → dod
```

### 4.2 Paso a paso en terminal

Los ejemplos usan `CHANGE=mi-cambio`; reemplazá por tu id.

| Paso | Comando | Qué hace |
|------|---------|----------|
| 1 | (Manual) Crear `spectra/changes/active/<CHANGE>/prd.md` | Objetivo y alcance del cambio. |
| 2 | (Manual o agente) `spec.md` en la misma carpeta | Requisitos y criterios de aceptación. |
| 3 | `uv run spectra fidelity --change <CHANGE>` | Compara PRD vs spec; escribe `fidelity-report.md`. Exit **2** si hay brechas. |
| 4 | `uv run spectra approve --change <CHANGE> --phase spec --role <rol> --actor <actor>` | Registra aprobación para **cada rol** requerido en fase `spec` (según matriz). |
| 5 | `uv run spectra plan --change <CHANGE>` | Comprueba spec + fidelidad + aprobaciones; materializa `plan.md` y `contracts/` si no existen. |
| 6 | `uv run spectra approve --change <CHANGE> --phase plan --role <rol> --actor <actor>` | Un **approve** por rol requerido en fase `plan` (ej. `lead_orchestrator` y `architect`). |
| 7 | (Manual o agente) Completar `tasks.md` en la carpeta del cambio | Desglose atómico (objetivo 30–90 min por tarea). |
| 8 | `uv run spectra tasks --change <CHANGE>` | Valida prerequisitos; confirma que `tasks.md` existe. |
| 9 | `uv run spectra dar --change <CHANGE>` | Gate **DAR** (Definition of Agent Ready); genera `dar-report.md`. |
| 10 | `uv run spectra implement --change <CHANGE>` | No ejecuta tu código: valida prerequisitos y **delega** al IDE (mensaje con `spectra-implementer.md`). |
| 11 | `uv run spectra verify --change <CHANGE>` | Escribe `evidence/verifier-report.md` (MVP: base; podés enriquecer). |
| 12 | (Opcional) `uv run spectra evidence --change <CHANGE>` | Comprobaciones de plantillas de evidencia si las definiste. |
| 13 | `uv run spectra dod --change <CHANGE>` | Checklist de **Definition of Done** (MVP: recordatorio en consola). |

**Capa 1 (v2.0):** cuando aplique, antes o en paralelo según tu proceso:

```bash
uv run spectra dsr
```

Valida artefactos bajo `spectra/layer1/` (DSR — *Definition of Spec Ready*).

---

## 5. Aprobaciones (`approve` / `reject`)

- **Registro versionado:** `spectra/changes/active/<CHANGE>/approvals/approvals.jsonl`.
- **Roles** deben coincidir con los que declaraste en `spectra/constitution.md` (frontmatter `approval_matrix`).
- **Rechazo** con motivo:

```bash
uv run spectra reject --change <CHANGE> --phase <fase> --role <rol> --reason "..." 
```

(Ajustá flags según `uv run spectra reject --help`.)

---

## 6. Variables de entorno

| Variable | Uso |
|----------|-----|
| `SPECTRA_SKIP_DAR=1` | Solo **desarrollo**: permite `implement` sin `dar-report.md` en estado PASS. **No** uses en producción sin política explícita. |

---

## 7. Códigos de salida (útil en CI)

| Código | Significado típico |
|--------|---------------------|
| 0 | OK |
| 2 | Uso / validación / **fidelity** con brechas |
| 3 | **Bloqueado** por aprobaciones (o DAR, según comando) |

---

## 8. Cómo encaja el **agente** en el IDE (Cursor, etc.)

1. Tras `init`, abrís los **slash commands** (`/spectra-...`) en Cursor según los archivos en `.cursor/commands/`.
2. Cada archivo `spectra-<rol>.md` describe el **rol** (Spec Writer, Arquitecto, Task Planner, Implementer, Verifier, …).
3. **Patrón de trabajo:**
   - **Terminal** aplica **gates** y **persistencia** (fidelity, approve, plan, tasks, dar, implement, verify, dod).
   - **Agente** redacta o edita artefactos (`prd.md`, `spec.md`, `plan.md`, `tasks.md`, código, informes) según el rol.
4. **Orquestador:** leé `.spectra/orchestrator.md` para ver qué rol invocar después de cada hito Spectra.

### Mapeo rápido rol ↔ responsabilidad

| Comando IDE (plantilla) | Enfoque |
|-------------------------|---------|
| `spectra-spec-writer` | PRD → `spec.md` |
| `spectra-architect` | `plan.md`, `contracts/` |
| `spectra-task-planner` | `tasks.md` atómico |
| `spectra-implementer` | Código según spec/plan/tasks |
| `spectra-verifier` | Conformidad con spec; encargado de enriquecer `verifier-report.md` si hace falta |

El comando **`spectra implement`** no compila ni ejecuta tu proyecto: **te recuerda** que el implementador es el agente/IDE.

---

## 9. Otros subcomandos (referencia breve)

| Comando | Rol |
|---------|-----|
| `spec`, `plan`, `tasks` | Avanzan el ciclo con validaciones (y materializan plantillas donde aplique). |
| `fidelity` | `fidelity-report.md` |
| `dar` | `dar-report.md` (gate antes de implementar). |
| `fastlane` | Cambios acelerados con cola y reglas de saturación (ver spec del framework). |
| `status`, `continue`, `learn`, `deploy` | Stubs / v1.1 — mensaje en consola; evolución futura. |

Listado alineado al código: `src/spectra/cli/commands/__init__.py`.

---

## 10. Documentación y specs del framework

- **Requisitos del producto Spectra** (FR/SC): `specs/001-spectra-sdd-framework/spec.md`
- **Glosario Speckit ↔ Spectra y SC-003:** `specs/001-spectra-sdd-framework/quickstart.md`
- **Contrato CLI:** `specs/001-spectra-sdd-framework/contracts/cli-commands.md` (si existe)

---

## 11. Checklist mínimo antes de dar un cambio por cerrado

- [ ] `spec.md` y `plan.md` coherentes; `fidelity` sin brechas bloqueantes.
- [ ] Aprobaciones registradas para las fases que exige la constitución.
- [ ] `dar` en PASS (o política explícita con `SPECTRA_SKIP_DAR=1` solo en dev).
- [ ] Código y tests acordados; `verify`/`evidence` según tu DoD.
- [ ] `dod` revisado (humano); archivo bajo `archive/` o proceso de cierre si tu equipo lo define.

---

*Última actualización alineada al CLI en `src/spectra/` y a la convención `spectra-<rol>.md` en la carpeta del IDE.*
