# Mapa de Dependencias entre MVPs

Este documento describe las dependencias y la secuencia de implementación de los 7 MVPs para el proyecto Botsquad Studio.

```mermaid
graph TD
    MVP00["MVP-00: Foundation Infrastructure<br/>⏱ 80-105h | 🔴 MEDIO"] --> MVP01["MVP-01: Grafo 0<br/>Diagnóstico<br/>⏱ 40-55h"]
    MVP01 --> MVP02["MVP-02: Grafo 1<br/>Elicitación<br/>⏱ 50-65h | 🔴 ALTO"]
    MVP02 --> MVP03["MVP-03: Grafo 2<br/>Definición Técnica<br/>⏱ 60-75h | 🔴 ALTO"]
    MVP03 --> MVP04["MVP-04: Grafo 3<br/>Generación HU<br/>⏱ 55-70h"]
    MVP04 --> MVP05["MVP-05: Grafo 4<br/>Generación PRD<br/>⏱ 65-80h | 🔴 ALTO"]
    MVP05 --> MVP06["MVP-06: Visor<br/>Artefactos<br/>⏱ 30-40h | 🟢 BAJO"]
```

| Origen | Bloquea a | Detalle de la Dependencia |
|--------|-----------|---------------------------|
| MVP-00 | MVP-01 | La infraestructura base (Backend, DB, Frontend, MCP, LangGraph base) debe existir para que cualquier grafo pueda correr. |
| MVP-01 | MVP-02 | El Diagnóstico y Comprensión del Grafo 0 son los artefactos de entrada obligatorios para que el Grafo 1 (Elicitación) sepa qué preguntar. |
| MVP-02 | MVP-03 | El `GI_BORRADOR` generado al cerrar la elicitación es la base para la Definición Técnica del Grafo 2. |
| MVP-03 | MVP-04 | Los Componentes Técnicos, NFRs y ADRs del `GI_FINAL` son requisitos previos para que el Planificador divida el trabajo en HUs. |
| MVP-04 | MVP-05 | Las HUs con criterios Gherkin aprobados son la entrada para generar los PRDs Markdown del Grafo 4. |
| MVP-05 | MVP-06 | Los artefactos completos y en estado final son necesarios para poblar el Visor de Artefactos de forma completa. |
