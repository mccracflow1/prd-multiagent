# Plantilla — Historia de Usuario

> Formato de presentación al PO en portal S8. Cada HU generada por el Grafo 3 sigue esta estructura.
> Los criterios Gherkin son responsabilidad exclusiva del Sub QA — mínimo 3 por HU antes de llegar al PO.

---

## HU-{ID} — {Título breve de la historia}

| Campo | Valor |
|---|---|
| **ID** | HU-{ID} |
| **Componente** | {Nombre del componente del plan al que pertenece} |
| **Dominio** | `BACKEND` \| `FRONTEND` \| `DATOS` \| `SEGURIDAD` \| `DEVOPS` \| `UX` |
| **Worker responsable** | Sub Dev Backend \| Sub Dev Frontend \| Sub QA \| Sub UX \| Sub Seguridad \| Sub DevOps \| Sub Datos |
| **Estado** | `PENDIENTE_REVISION` \| `APROBADA` \| `EN_ITERACION` |
| **Dependencias** | HU-{ID}, HU-{ID} _(vacío si no tiene dependencias)_ |

---

### Enunciado

> **Como** {actor o rol que ejecuta la acción}
> **quiero** {capacidad o acción concreta que se implementa}
> **para** {valor de negocio o beneficio que justifica la historia}

---

### Criterios de aceptación

#### Escenario 1 — Flujo exitoso

```gherkin
Dado   {precondición: estado inicial del sistema o del actor}
Cuando {acción que ejecuta el actor}
Entonces {resultado observable y verificable que debe ocurrir}
```

#### Escenario 2 — Error

```gherkin
Dado   {precondición que provoca el escenario de fallo}
Cuando {acción que ejecuta el actor}
Entonces {comportamiento esperado del sistema ante el fallo: mensaje, código, estado}
```

#### Escenario 3 — Regla de negocio

```gherkin
Dado   {precondición que activa la regla de dominio}
Cuando {acción que ejecuta el actor}
Entonces {validación o restricción de negocio que el sistema debe aplicar}
```

> _(Agregar escenarios adicionales si existen casos borde relevantes)_

---

### Comentario del PO _(solo en revisión)_

> {Comentario del PO cuando la historia está en estado `EN_ITERACION`. Vacío si está `APROBADA`.}

---
