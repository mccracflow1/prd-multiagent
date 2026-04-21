# Checklist Global de Verificación por MVP

Este documento enumera los criterios de aceptación técnicos y funcionales para dar por terminado cada MVP del proyecto Botsquad Studio.

## MVP-00: Foundation Infrastructure
- [ ] `docker-compose up --build` levanta correctamente PostgreSQL, FastAPI, Frontend Angular y MCP Server sin errores.
- [ ] La base de datos PostgreSQL es accesible desde DBeaver/PgAdmin.
- [ ] La API de FastAPI responde 200 OK en sus endpoints de healthcheck.
- [ ] El frontend Angular carga el layout general y las pantallas S0/S1.
- [ ] Se puede crear una nueva Feature desde el frontend (S1), y esta se guarda en base de datos con estado `BORRADOR`.

## MVP-01: Grafo 0 — Diagnóstico
- [ ] El cambio de estado de `BORRADOR` a `DIAGNOSTICANDO` (S2) arranca el Grafo 0 como proceso en background.
- [ ] El MCP Server lee la idea inicial de la Feature y ADRs globales/de proyecto.
- [ ] El frontend recibe actualizaciones vía SSE o websockets.
- [ ] El PO visualiza el diagnóstico y puede confirmar o enviar correcciones (HITL).
- [ ] Al finalizar, se crea un `ArtefactoMemoriaAgente { DIAGNOSTICO }` y `ArtefactoMemoriaAgente { COMPRENSION }`.
- [ ] El estado avanza a `ELICITANDO`.

## MVP-02: Grafo 1 — Elicitación
- [ ] La transición a `ELICITANDO` (S3) activa los 7 subagentes en paralelo (Funcional, UX, Datos, Impacto, Legal, PO, Contexto, Crítico).
- [ ] Los subagentes realizan preguntas basándose en su dominio particular (y filtran ADRs por capa).
- [ ] El PO responde a las preguntas a través de un panel de chat en tiempo real.
- [ ] El Sub Crítico no permite cerrar la sesión si existen dudas (open items).
- [ ] El PO cierra formalmente la sesión (S4), generando un `GI_BORRADOR`.
- [ ] El estado avanza a `GI_BORRADOR`.

## MVP-03: Grafo 2 — Definición Técnica
- [ ] El estado `DEFINIENDO_REQ_TECNICOS` (S5) es activado por el Líder Técnico (LT).
- [ ] 8 subagentes trabajan en paralelo sobre el `GI_BORRADOR` para convertirlo en `GI_FINAL`.
- [ ] Se registran en la base de datos Componentes Técnicos, NFRs (numéricos) y ADRs (Formales o Decisiones de Implementación).
- [ ] El flujo se detiene en `GI_FINAL_PENDIENTE` (S6) a la espera del checklist DSR (6 items).
- [ ] El LT completa el DSR, todos los checkboxes están en verde.
- [ ] El estado avanza a `REQ_TECNICOS_APROBADOS` (S7).

## MVP-04: Grafo 3 — Generación HU
- [ ] El PO inicia la generación desde la pantalla S7 a `GENERANDO_HU` (S8).
- [ ] El Sub Planificador (secuencial) genera y presenta un `PlanDesarrollo` preliminar.
- [ ] El PO aprueba el `PlanDesarrollo` (HITL 1).
- [ ] Los 7 subagentes en paralelo generan HUs para dicho plan.
- [ ] Todas las HUs tienen al menos 3 Criterios Gherkin (EXITOSO, ERROR, REGLA_NEGOCIO) exigidos por el Sub QA.
- [ ] El PO revisa y aprueba el lote completo (HITL 2), avanzando a `HU_APROBADAS` (S9).

## MVP-05: Grafo 4 — Generación PRD
- [ ] El LT invoca la generación de PRDs desde `HU_APROBADAS` (S9).
- [ ] Los 7 subagentes y 3 validadores secuenciales/paralelos escriben PRDs en Markdown.
- [ ] El PRD es visible en el visor de Markdown del frontend (S10).
- [ ] El LT puede aprobar, hacer *Revisión puntual* (corren workers específicos) o *Reconstruir* (corren todos los workers).
- [ ] Las HUs relacionadas cambian su estado a `CON_PRD`.
- [ ] Cuando todas las HUs de la Feature están `CON_PRD`, el estado final pasa a `LISTA_PARA_DESARROLLO` (S11).

## MVP-06: Visor Artefactos
- [ ] Desde la vista de dashboard S0 o detalle S11, se puede acceder a la pantalla `VISOR_ARTEFACTOS` (S12).
- [ ] La pantalla muestra correctamente pestañas para GI, ADRs, NFRs, Componentes, Plan de Desarrollo, HUs y PRDs.
- [ ] Los datos se renderizan sin errores desde la base de datos (Markdown, tablas).
- [ ] Se confirma visualmente que los datos consultados por el frontend coinciden con el estado final de la Feature en PostgreSQL.
