workspace "botsquad-studio" "Plataforma de agentes IA con cinco grafos LangGraph para la especificacion completa de features: diagnostico y comprension de idea (Grafo 0), elicitacion funcional (Grafo 1), definicion tecnica (Grafo 2), generacion de HU (Grafo 3) y generacion de PRD (Grafo 4). Memoria de agentes gobernada via MCP. Interrupts HITL via SSE; reanudacion de grafos via LangGraph ainvoke con Command(resume=...) y thread_id." {

  model {

    // ── Personas ──────────────────────────────────────────────────────────────

    po  = person "Product Owner"  "Ingresa idea de feature. Confirma diagnostico y aprueba comprension (Grafo 0). Itera elicitacion funcional (Grafo 1) y revision de historias de usuario (Grafo 3) como human-in-the-loop."
    lt  = person "Lider Tecnico"  "Itera definicion tecnica (Grafo 2) y revision de PRDs (Grafo 4) como human-in-the-loop. Aprueba GI final via DSR checklist. Aprueba PRDs y cierra feature."
    bpa = person "Equipo BPA"     "Desarrolla, despliega y opera la plataforma."

    // ── Sistema externo ───────────────────────────────────────────────────────

    llm = softwareSystem "Proveedor LLM" "Modelos de lenguaje consumidos por los cinco grafos LangGraph y sus subagentes." {
      tags "External"
    }

    // ── Sistema principal ─────────────────────────────────────────────────────

    botsquad = softwareSystem "botsquad-studio" "Cinco grafos LangGraph: Grafo 0 (diagnostico y comprension), Grafo 1 (elicitacion), Grafo 2 (definicion tecnica), Grafo 3 (generacion HU), Grafo 4 (generacion PRD). Memoria de agentes centralizada en MCP Server con gobierno. Interrupts HITL via SSE. Portal web con API REST hacia PostgreSQL para CRUD y transiciones de estado." {

      // ── Contenedores ─────────────────────────────────────────────────────

      ui = container "Portal web" "Vistas por rol: PO gestiona diagnostico, elicitacion y HU; LT gestiona definicion tecnica y PRDs. CRUD de dominio y transiciones de estado via API. Recibe interrupts HITL via SSE del MCP." "Angular" {
        tags "UI"

        ui_router    = component "AppModule + RouterModule"      "Enrutamiento por rol (PO / LT), lazy-loading de modulos de feature, guards de autenticacion." "Angular Module"
        ui_mod_proy  = component "Modulo Proyectos"              "CRUD de Proyecto y Feature. Tablero de estado de flujo. Boton de transicion de estado." "Angular Feature Module"
        ui_mod_diag  = component "Modulo Diagnostico"            "Pantalla S2: muestra diagnostico (Fase 0) y comprension (Fase 1) generados por Grafo 0. PO confirma o corrige cada uno via HITL." "Angular Feature Module"
        ui_mod_elic  = component "Modulo Elicitacion"            "Pantalla S3: sesion HITL con PO. Muestra tandas de preguntas del Sub Critico y recoge respuestas en tiempo real via SSE." "Angular Feature Module"
        ui_mod_def   = component "Modulo Definicion Tecnica"     "Pantalla S5: sesion HITL con LT. Muestra preguntas tecnicas y revision de GI final. S6: DSR checklist." "Angular Feature Module"
        ui_mod_hu    = component "Modulo Generacion HU"          "Pantalla S8: sesion HITL con PO. Aprobacion de plan y revision iterativa de HU con criterios Gherkin." "Angular Feature Module"
        ui_mod_prd   = component "Modulo Generacion PRD"         "Pantalla S10: sesion HITL con LT. Revision de PRD Markdown con rutas aprobar, revision puntual y reconstruir." "Angular Feature Module"
        ui_api_svc   = component "ApiService"                    "Cliente HTTP centralizado. Encapsula llamadas REST al API backend. Expone observables reactivos." "Angular Service"
        ui_hitl_svc  = component "HitlService"                   "Suscribe SSE del MCP Server. Enruta cada interrupt_activo al modulo activo segun tipo (DIAGNOSTICO_REVISION, COMPRENSION_REVISION, TANDA_PREGUNTAS). Llama POST /hitl/responder al API cuando el actor responde." "Angular Service"
        ui_auth_svc  = component "AuthService + JWT Interceptor" "Autenticacion, sesion de usuario, adjunta JWT en cada peticion HTTP." "Angular Service"
      }

      api = container "API backend" "Dominio: proyectos, features, GI, estados de flujo, HU, PRD. Detecta transiciones de estado y dispara el grafo correspondiente via BackgroundTasks. Recibe respuestas HITL del portal y reanuda grafos via LangGraph ainvoke. Canal de aplicacion hacia PostgreSQL." "FastAPI + SQLAlchemy" {
        tags "Backend"

        api_router_feat = component "Router Features"        "PATCH /features/{fid}/estado para todas las transiciones de EstadoFlujoFeature. GET/POST de proyectos y features. Valida transicion de estado previa y delega a FeatureService." "FastAPI Router"
        api_router_hu   = component "Router HU"              "GET /features/{fid}/historias y PATCH /historias/{hid} con { estado, comentarioPO }. PO usa este router para marcar HU como APROBADA o EN_ITERACION durante Grafo 3." "FastAPI Router"
        api_router_prd  = component "Router PRD"             "GET /features/{fid}/historias?estado=APROBADA para seleccion de batch. POST /features/{fid}/prds/generar con huIds. PATCH /prds/{prid}/estado para aprobar PRD y transicionar HUs a CON_PRD." "FastAPI Router"
        api_router_hitl = component "Router HITL"            "GET /features/{fid}/hitl/activo — portal lee el interrupt pendiente para mostrarlo al actor. POST /features/{fid}/hitl/responder — actor envia respuesta; API marca el InterruptHITL como RESPONDIDO en MCP y reanuda grafo via LangGraph ainvoke con Command(resume=...) y thread_id." "FastAPI Router"
        api_router_int  = component "Router Internal"       "POST /internal/features/{fid}/estado con X-Service-Token header — solo para grafos. Usado por Grafo 0 para PATCH ELICITANDO y Grafo 2 para PATCH GI_FINAL_PENDIENTE sin actor humano." "FastAPI Router (service token only)"
        api_svc_feat    = component "FeatureService"         "Orquesta todas las transiciones de EstadoFlujoFeature. En ELICITANDO: INSERT SesionElicitacion. En ELICITACION_COMPLETADA: cierra sesion y auto-avanza a GI_BORRADOR si giArtefactoId presente. En LISTA_PARA_DESARROLLO: valida que todas las HU tienen estado CON_PRD antes de permitir la transicion." "FastAPI Service"
        api_dispatcher  = component "BackgroundTaskRunner"   "Lanza grafos LangGraph como tareas asincronas via FastAPI BackgroundTasks. DIAGNOSTICANDO → lanza Grafo 0. ELICITANDO → lanza Grafo 1. DEFINIENDO_REQ_TECNICOS → lanza Grafo 2. GENERANDO_HU → lanza Grafo 3. Grafo 4 se invoca desde POST /prds/generar. HITL respondido → reanuda grafo pausado via LangGraph ainvoke(Command(resume=...), config={thread_id})." "FastAPI BackgroundTasks + LangGraph"
        api_repo        = component "SQLAlchemyRepository"   "Ejecuta todas las operaciones SQL del canal aplicacion: INSERT/UPDATE Feature, SesionElicitacion. SELECT de artefactos escritos por MCP (ComponenteTecnico, Tecnologia, ADR, HistoriaUsuario, PlanDesarrollo, PRD) para servirlos al portal. NUNCA escribe artefactos de agente." "SQLAlchemy Repository"
        api_auth        = component "AuthDependency"          "Dependencia FastAPI: valida JWT, extrae rol (PO / LT / BPA). Restringe transiciones segun rol: ELICITANDO y HU_APROBADAS solo PO; DEFINIENDO_REQ_TECNICOS, REQ_TECNICOS_APROBADOS y LISTA_PARA_DESARROLLO solo LT. Router Internal valida X-Service-Token en lugar de JWT." "FastAPI Dependency"
      }

      // ── Grafo 0 — Diagnostico y Comprension ─────────────────────────────

      grafo0 = container "Grafo 0 — Diagnostico y Comprension" "Estado: DIAGNOSTICANDO. Actor unico: Orquestador sin workers paralelos. Lee ADRs GLOBAL + PROYECTO al arrancar (solo lectura). HITL con PO en dos interrupts via SSE: confirmacion de diagnostico y aprobacion de comprension. Produce SE_DIAG y SE_COMP en MCP. Al completar, senaliza PATCH ELICITANDO via HTTP POST /internal/ con service token." "LangGraph + LLM + PostgreSQL checkpointer" {
        tags "LangGraph"

        g0_orq = component "Orquestador Grafo 0" "Actor unico del grafo. Lee idea (titulo + descripcion) via MCP Tool Contexto. Fase 0: analiza vacios, supuestos y contradicciones; escribe SE_DIAG. Interrupt PO (SSE). Fase 1: elabora comprension completa (que se construye, objetivo, valor, alcance, dependencias); escribe SE_COMP. Interrupt PO (SSE). Al aprobar: senaliza PATCH ELICITANDO via HTTP POST directo a /internal/ con service token." "LangGraph node"
      }

      // ── Grafo 1 — Elicitacion ───────────────────────────────────────────

      grafo1 = container "Grafo 1 — Elicitacion" "Estado: ELICITANDO. Arranca tras Grafo 0 completo. Lee ADRs GLOBAL + PROYECTO + FEATURE al arrancar (solo lectura); workers filtran por capa y aplican decisiones cubiertas sin preguntar. Lee DIAGNOSTICO + COMPRENSION de MCP. 7 workers en paralelo mas Sub Critico. HITL con PO por rondas via SSE. Produce GI borrador en MCP." "LangGraph + LLM" {
        tags "LangGraph"

        g1_orq  = component "Orquestador"   "Lee DIAGNOSTICO + COMPRENSION de MCP al arrancar. Coordina flujo por rondas, sintesis y gestion de interrupts del PO via SSE." "LangGraph node"
        g1_fun  = component "Sub Funcional" "Reglas de negocio, casos de uso, criterios de aceptacion, ambiguedades funcionales." "LLM worker"
        g1_ux   = component "Sub UX"        "Flujos de pantallas, estados error/carga/vacio, interacciones, accesibilidad." "LLM worker"
        g1_dat  = component "Sub Datos"     "Entidades nuevas/modificadas, ownership del dato, ciclo de vida." "LLM worker"
        g1_imp  = component "Sub Impacto"   "Features y modulos afectados, superficie de regresion funcional." "LLM worker"
        g1_leg  = component "Sub Legal"     "Privacidad, consentimiento, retencion, auditoria, regulaciones." "LLM worker"
        g1_po   = component "Sub PO"        "Coherencia con vision de producto, prioridad, propuesta MVP, alcance." "LLM worker"
        g1_ctx  = component "Sub Contexto"  "Dependencias externas, integraciones, flujos extremo a extremo, casos borde." "LLM worker"
        g1_crit = component "Sub Critico"   "Evalua completitud por ronda sobre contexto acumulado total. Lista items cerrados y abiertos. Escala items sin progreso en N rondas. Bloquea cierre mientras haya items abiertos." "LLM validator"
      }

      // ── Grafo 2 — Definicion Tecnica ────────────────────────────────────

      grafo2 = container "Grafo 2 — Definicion Tecnica" "Estado: DEFINIENDO_REQ_TECNICOS. Lee ADRs (todos los alcances, todas las capas) al arrancar; Sub Arquitecto escribe ADRs FORMAL (minimo 2 alternativas + tradeoffs); demas workers escriben DECISION_IMPLEMENTACION. Desde GI borrador via MCP. 8 workers en paralelo mas Sub Critico. HITL con LT (rondas + revision GI final). Sub Arquitecto genera NFRs con valores numericos. Transicion GI_FINAL_PENDIENTE disparada por el grafo via HTTP POST /internal/ con service token (no por humano). Produce GI final, ComponenteTecnico, NFR y ADR en MCP." "LangGraph + LLM + PostgreSQL checkpointer" {
        tags "LangGraph"

        g2_orq  = component "Orquestador"       "Coordina analisis tecnico, sintesis, consolida GI Final con NFRs numericos, componentes y ADRs. Gestiona interrupts del LT. Senaliza GI_FINAL_PENDIENTE via HTTP POST directo a /internal/ con service token." "LangGraph node"
        g2_arq  = component "Sub Arquitecto"    "Componentes del sistema, patrones de diseno, tecnologias, ADRs con tradeoffs explicitos (minimo 2 alternativas). NFRs con valores numericos: p95 latencia, uptime %, TPS, umbrales de seguridad." "LLM worker"
        g2_fun  = component "Sub Funcional"     "Verifica que el diseno no contradiga reglas de negocio. Valida cobertura de todos los ACs." "LLM worker"
        g2_dat  = component "Sub Datos"         "Cambios de esquema, migraciones, compatibilidad, indices y patrones de consulta." "LLM worker"
        g2_int  = component "Sub Integraciones" "Contratos de API y eventos, esquemas de mensajes, retrocompatibilidad." "LLM worker"
        g2_per  = component "Sub Performance"   "Estimaciones de carga, estrategia de cache, queries lentos, cuellos de botella." "LLM worker"
        g2_dev  = component "Sub DevOps"        "Impacto en deploy, cambios de infra, variables de entorno, escalabilidad, rollback." "LLM worker"
        g2_rie  = component "Sub Riesgos"       "Implicaciones de seguridad, modos de fallo, testabilidad, observabilidad, SLOs." "LLM worker"
        g2_deu  = component "Sub Deuda"         "Recortes de diseno, refactoring pendiente, urgencia de la deuda introducida." "LLM worker"
        g2_crit = component "Sub Critico"       "Completitud del GI: cada componente justificado, cada ADR con tradeoffs, NFRs con valores numericos, sin interfaces indefinidas ni TBD sin owner." "LLM validator"
      }

      // ── Grafo 3 — Generacion HU ─────────────────────────────────────────

      grafo3 = container "Grafo 3 — Generacion HU" "Estado: GENERANDO_HU. Lee ADRs (todos los alcances) al arrancar; workers filtran por capa y aplican decisiones cubiertas; cualquier worker puede escribir DECISION_IMPLEMENTACION. Desde GI final via MCP. Sub Planificador secuencial luego 7 workers en paralelo mas Sub Critico. HITL con PO en dos interrupts via SSE. Sub QA genera criterios Gherkin (minimo 3 por HU: exitoso, error, regla de negocio). Produce PlanDesarrollo y HistoriaUsuario[] con CriterioGherkin[] en MCP." "LangGraph + LLM" {
        tags "LangGraph"

        g3_orq  = component "Orquestador"      "Coordina plan, generacion e iteracion de HU. Gestiona 2 interrupts del PO via SSE." "LangGraph node"
        g3_plan = component "Sub Planificador" "Paso secuencial antes de workers. Descompone GI en objetivos y componentes de desarrollo. Plan presentado a PO para aprobacion antes de generar HU." "LLM sequential"
        g3_bk   = component "Sub Dev Backend"  "HU para endpoints, logica de negocio, capa de datos e integraciones." "LLM worker"
        g3_fe   = component "Sub Dev Frontend" "HU para componentes UI, navegacion, gestion de estado e interacciones." "LLM worker"
        g3_qa   = component "Sub QA"           "HU para escenarios de prueba y casos borde. Genera criterios Gherkin: minimo 3 por HU (EXITOSO + ERROR + REGLA_NEGOCIO), cada uno con dado/cuando/entonces." "LLM worker"
        g3_ux   = component "Sub UX"           "HU para usabilidad, accesibilidad, estados de error, carga y vacio." "LLM worker"
        g3_sec  = component "Sub Seguridad"    "HU para autenticacion, autorizacion, validaciones de seguridad y cifrado." "LLM worker"
        g3_dop  = component "Sub DevOps"       "HU para pipelines CI/CD, configuracion de infra, monitoreo y alertas." "LLM worker"
        g3_dat  = component "Sub Datos"        "HU para migraciones de BD, validacion y seeds de datos, inicializacion de esquemas." "LLM worker"
        g3_crit = component "Sub Critico"      "Cobertura total de la GI en el set de HU. Sin duplicados, formato correcto, ACs verificables. Verifica que cada HU tenga minimo 3 criterios Gherkin (EXITOSO + ERROR + REGLA_NEGOCIO)." "LLM validator"
      }

      // ── Grafo 4 — Generacion PRD ─────────────────────────────────────────

      grafo4 = container "Grafo 4 — Generacion PRD" "Estado: HU_APROBADAS. Lee ADRs (todos los alcances, todas las capas) al arrancar; workers aplican decisiones cubiertas; cualquier worker puede escribir DECISION_IMPLEMENTACION; Sub Consistencia detecta contradicciones PRD vs ADR. Invocable N veces por feature. LT selecciona batch de HUs. 7 workers mas Sub Consistencia en paralelo, luego Sub Critico y Sub Redactor secuencial. HITL con LT via SSE (3 rutas: aprobar, revision puntual, reconstruir). Produce PRD Markdown en MCP." "LangGraph + LLM" {
        tags "LangGraph"

        g4_orq  = component "Orquestador"       "Coordina secciones, conflictos e iteracion. Gestiona interrupt con 3 rutas: aprobar, revision puntual o reconstruir." "LangGraph node"
        g4_arq  = component "Sub Arquitecto"    "Consistencia arquitectural, puntos de integracion, patrones de diseno aplicables." "LLM worker"
        g4_bk   = component "Sub Backend"       "Spec de API, schemas, logica de negocio, manejo de errores y casos borde." "LLM worker"
        g4_fe   = component "Sub Frontend"      "Spec de componentes, flujos de pantalla, gestion de estado desde UI." "LLM worker"
        g4_qa   = component "Sub QA"            "Criterios de aceptacion por HU (Gherkin), escenarios de prueba, Definition of Done verificable." "LLM worker"
        g4_ux   = component "Sub UX"            "Flujos de usuario paso a paso, descripciones de wireframe, todos los estados UI." "LLM worker"
        g4_dat  = component "Sub Datos"         "Cambios de esquema, migraciones, validaciones e integridad referencial." "LLM worker"
        g4_sec  = component "Sub Seguridad"     "Reglas de authn y authz por recurso, validaciones de entrada, datos sensibles." "LLM worker"
        g4_cons = component "Sub Consistencia"  "Paralelo con workers. Lee TODOS los PRDs y HUs del feature. Detecta duplicaciones, contradicciones y solapamientos. Produce mapa de conflictos con referencias." "LLM parallel validator"
        g4_crit = component "Sub Critico"       "Implementabilidad: cero TBD, cero ambiguedades, cero interfaces sin definir. Verifica que todos los conflictos esten resueltos o excluidos." "LLM validator"
        g4_redr = component "Sub Redactor"      "Paso final secuencial. Revisa y reescribe el PRD completo: coherencia, lenguaje preciso, Markdown bien estructurado, terminologia uniforme." "LLM sequential"
      }

      // ── Infraestructura ──────────────────────────────────────────────────

      mcp = container "Servidor MCP" "Unica capa de memoria de agentes. Lecturas y escrituras gobernadas hacia PostgreSQL: ACL, auditoria, versionado. Expone 7 tools tipadas por artefacto. Todos los grafos leen ADRs al arrancar; Grafos 2/3/4 escriben ADRs. Emite SSE al portal cuando un grafo escribe un InterruptHITL pendiente." "MCP Server" {
        tags "MCP"

        mcp_tool_adr     = component "Tool ADR"                 "Todos los grafos: GET ADRs por alcance (GLOBAL + PROYECTO + FEATURE) y capa al iniciar cada ronda. Grafo 2: POST ADR FORMAL (Sub Arquitecto, minimo 2 alternativas + tradeoffs) y DECISION_IMPLEMENTACION. Grafos 3 y 4: POST DECISION_IMPLEMENTACION. Grafos 0 y 1: solo lectura. LT puede PATCH alcance para promover FEATURE → PROYECTO → GLOBAL." "MCP Tool"
        mcp_tool_gi      = component "Tool GI"                 "Grafo 1 escribe GI_BORRADOR al cierre de elicitacion. Grafo 2 lee GI_BORRADOR y escribe GI_FINAL (payload incluye nfrs[]). Grafos 3 y 4 solo leen GI_FINAL." "MCP Tool"
        mcp_tool_sesion  = component "Tool Sesion"             "Grafo 0 escribe SE_DIAG (Fase 0) y SE_COMP (Fase 1) — unico propietario de estos tipos. Grafo 1 escribe TandaPreguntas y RespuestaHumano por ronda. GET contexto acumulado al inicio de cada ronda para todos los workers." "MCP Tool"
        mcp_tool_int     = component "Tool InterruptHITL"      "Todos los grafos. POST InterruptHITL { tipo, estado: ESPERANDO_RESPUESTA, payload }. GET interrupt pendiente (usado por Router HITL del API). PUT marcar RESPONDIDO + payload respuesta. MCP emite SSE interrupt_activo al portal tras cada POST con estado ESPERANDO_RESPUESTA." "MCP Tool"
        mcp_tool_plan_hu = component "Tool Plan y HU"          "Grafo 3: Sub Planificador POST PlanDesarrollo; workers POST HistoriaUsuario[] con criteriosAceptacion: CriterioGherkin[]; Sub Critico GET todas las HU para validar cobertura. Grafo 4: Sub Consistencia GET todas las HU; Grafo 4 PUT estado=CON_PRD en HUs cubiertas por el PRD aprobado." "MCP Tool"
        mcp_tool_prd     = component "Tool PRD"                "Solo Grafo 4. Sub Consistencia GET PRDs existentes para mapa de conflictos. Sub Redactor POST nuevo PRD (EN_REVISION_LT). Revision puntual: PUT secciones revisadas. Tras aprobacion LT: PUT estado=APROBADO." "MCP Tool"
        mcp_tool_ctx     = component "Tool Contexto"           "Todos los grafos. UPSERT ArtefactoMemoriaAgente CONTEXTO_SESION por ronda. Workers GET contexto acumulado total al inicio de cada ronda. Grafo 2: workers GET ArtefactoMemoriaAgente tipo ADR y COMPONENTE_TECNICO para no contradecir decisiones del Sub Arquitecto." "MCP Tool"
        mcp_sse          = component "SSE endpoint"            "Emite evento interrupt_activo al portal cuando Tool InterruptHITL recibe un POST con estado ESPERANDO_RESPUESTA. El portal identifica al actor (PO o LT) por el tipo de interrupt y muestra la pantalla correspondiente. API Backend relay este SSE al portal via /features/{fid}/hitl/stream." "SSE"
        mcp_gobierno     = component "Gobierno"                "Toda escritura: verifica ACL (grafo emisor con permiso para ese tipoArtefacto en esa fase), INSERT en tabla auditoria, asigna version=N+1, rechaza si estadoFlujo del feature no es compatible. Lecturas sensibles (GI_FINAL, PRD): verifica ACL e INSERT en auditoria." "Governance Layer"
        mcp_repo         = component "MCPRepository"           "Unico punto de acceso a PostgreSQL en el canal agente. Expone operaciones tipadas por entidad: ArtefactoMemoriaAgente, SesionElicitacion, TandaPreguntas, RespuestaHumano, InterruptHITL, PlanDesarrollo, HistoriaUsuario, CriterioGherkin, PRD. Solo accesible via Gobierno." "Repository"
      }

      pg = container "PostgreSQL" "Almacenamiento compartido. Canal aplicacion: API para dominio y estados. Canal agente: MCP para memoria de agentes. Los agentes nunca acceden directamente." "PostgreSQL 16" {
        tags "Database"
      }
    }

    // ── Relaciones — Nivel Context ─────────────────────────────────────────────

    po  -> botsquad "Idea de feature, diagnostico HITL, elicitacion HITL, revision HU, transiciones de estado"
    lt  -> botsquad "Definicion tecnica HITL, revision PRD, aprobacion GI final (DSR), cierre de feature"
    bpa -> botsquad "Desarrollo y operacion"
    botsquad -> llm "Llamadas a modelo LLM para orquestadores y subagentes"

    // ── Relaciones — Nivel Container ──────────────────────────────────────────

    po -> ui "HTTPS"
    lt -> ui "HTTPS"

    // Canal aplicacion
    ui  -> api "JSON / HTTPS — consultas, edicion, transiciones de estado"
    api -> pg  "CRUD dominio + transiciones de estado" "ORM / SQL"

    // HITL: Portal recibe SSE relay del API; responde via API
    mcp  -> api    "Emite SSE interrupt_activo" "SSE"
    api  -> ui     "SSE relay /features/{fid}/hitl/stream" "SSE"
    ui   -> api    "POST /hitl/responder — actor envia respuesta" "HTTPS"
    api  -> mcp    "Marca InterruptHITL RESPONDIDO; reanuda grafo via LangGraph ainvoke" "MCP Tool + LangGraph"

    // API dispara grafos via BackgroundTasks al detectar cambios de estado
    api -> grafo0 "Lanza al detectar DIAGNOSTICANDO" "BackgroundTask"
    api -> grafo1 "Lanza al detectar ELICITANDO" "BackgroundTask"
    api -> grafo2 "Lanza al detectar DEFINIENDO_REQ_TECNICOS" "BackgroundTask"
    api -> grafo3 "Lanza al detectar GENERANDO_HU" "BackgroundTask"

    // Grafos senalizan transiciones internas via HTTP POST /internal/ (sin actor humano)
    grafo0 -> api "HTTP POST /internal/ ELICITANDO con service token" "HTTPS + X-Service-Token"
    grafo2 -> api "HTTP POST /internal/ GI_FINAL_PENDIENTE con service token" "HTTPS + X-Service-Token"

    // Canal agente: Grafos -> MCP -> PostgreSQL  (NUNCA directo agente a PG)
    // LangGraph checkpointer almacena estado de pausa/reanudacion en PostgreSQL
    grafo0 -> mcp "Escribe SE_DIAG, SE_COMP, InterruptHITL (diagnostico y comprension)" "MCP tools"
    grafo0 -> mcp_tool_adr "Lee ADRs GLOBAL + PROYECTO al arrancar (solo lectura)" "MCP tools"
    grafo0 -> pg  "Checkpointer almacena estado de pausa tras interrupt" "LangGraph PostgreSQL checkpointer"
    grafo1 -> mcp "Lee SE_DIAG+SE_COMP; escribe TandaPreguntas, GI borrador" "MCP tools"
    grafo1 -> mcp_tool_adr "Lee ADRs GLOBAL + PROYECTO + FEATURE al arrancar (solo lectura)" "MCP tools"
    grafo1 -> pg  "Checkpointer almacena estado de pausa tras interrupt" "LangGraph PostgreSQL checkpointer"
    grafo2 -> mcp "Lee GI borrador; escribe GI final con NFRs, ComponenteTecnico, ADR" "MCP tools"
    grafo2 -> mcp_tool_adr "Lee ADRs al arrancar; escribe ADR FORMAL (Sub Arquitecto) y DECISION_IMPLEMENTACION" "MCP tools"
    grafo2 -> pg  "Checkpointer almacena estado de pausa tras interrupt" "LangGraph PostgreSQL checkpointer"
    grafo3 -> mcp "Lee GI final; escribe PlanDesarrollo, HistoriaUsuario[] con CriterioGherkin[]" "MCP tools"
    grafo3 -> mcp_tool_adr "Lee ADRs al arrancar; workers escriben DECISION_IMPLEMENTACION" "MCP tools"
    grafo3 -> pg  "Checkpointer almacena estado de pausa tras interrupt" "LangGraph PostgreSQL checkpointer"
    grafo4 -> mcp "Lee HUs, GI final, PRDs existentes; escribe PRD Markdown aprobado" "MCP tools"
    grafo4 -> mcp_tool_adr "Lee ADRs al arrancar; workers escriben DECISION_IMPLEMENTACION; Sub Consistencia detecta contradicciones PRD vs ADR" "MCP tools"
    grafo4 -> pg  "Checkpointer almacena estado de pausa tras interrupt" "LangGraph PostgreSQL checkpointer"
    mcp    -> pg  "Persistencia gobernada — ACL, auditoria, versionado" "SQL"

    // Grafos -> LLM
    grafo0 -> llm "Llamadas a modelo" "HTTPS"
    grafo1 -> llm "Llamadas a modelo" "HTTPS"
    grafo2 -> llm "Llamadas a modelo" "HTTPS"
    grafo3 -> llm "Llamadas a modelo" "HTTPS"
    grafo4 -> llm "Llamadas a modelo" "HTTPS"

    // ── Relaciones — Nivel Component — Portal web ─────────────────────────────

    ui_mod_proy  -> ui_api_svc   "HTTP calls"
    ui_mod_diag  -> ui_api_svc   "HTTP calls"
    ui_mod_diag  -> ui_hitl_svc  "recibe SSE interrupt — muestra diagnostico o comprension"
    ui_mod_elic  -> ui_api_svc   "HTTP calls"
    ui_mod_elic  -> ui_hitl_svc  "recibe SSE interrupt — muestra tanda de preguntas"
    ui_mod_def   -> ui_api_svc   "HTTP calls"
    ui_mod_def   -> ui_hitl_svc  "recibe SSE interrupt — muestra preguntas tecnicas o GI final"
    ui_mod_hu    -> ui_api_svc   "HTTP calls"
    ui_mod_hu    -> ui_hitl_svc  "recibe SSE interrupt — muestra plan o HU JSON"
    ui_mod_prd   -> ui_api_svc   "HTTP calls"
    ui_mod_prd   -> ui_hitl_svc  "recibe SSE interrupt — muestra PRD Markdown"
    ui_auth_svc  -> ui_api_svc   "adjunta JWT"
    ui_api_svc   -> api          "JSON / HTTPS"
    ui_hitl_svc  -> api          "Suscribe SSE via /features/{fid}/hitl/stream; POST /hitl/responder" "HTTPS + SSE"

    // ── Relaciones — Nivel Component — API backend ────────────────────────────

    api_router_feat -> api_auth      "Depends()"
    api_router_hu   -> api_auth      "Depends()"
    api_router_prd  -> api_auth      "Depends()"
    api_router_hitl -> api_auth      "Depends()"
    api_router_int  -> api_auth      "Valida X-Service-Token"
    api_router_feat -> api_svc_feat  "delega logica"
    api_router_hu   -> api_svc_feat  "delega logica"
    api_router_prd  -> api_svc_feat  "delega logica"
    api_router_hitl -> mcp_tool_int  "GET interrupt pendiente; PUT marcar respondido"
    api_router_hitl -> api_dispatcher "notifica HITL respondido — reanuda grafo via LangGraph ainvoke"
    api_router_int  -> api_svc_feat  "delega transicion de estado interna"
    api_svc_feat    -> api_repo      "acceso a datos"
    api_svc_feat    -> api_dispatcher "notifica cambio de estado — lanza grafo via BackgroundTask"
    api_dispatcher  -> grafo0        "lanza Grafo 0 (DIAGNOSTICANDO)" "BackgroundTask + LangGraph"
    api_dispatcher  -> grafo1        "lanza Grafo 1 (ELICITANDO)" "BackgroundTask + LangGraph"
    api_dispatcher  -> grafo2        "lanza Grafo 2 (DEFINIENDO_REQ_TECNICOS)" "BackgroundTask + LangGraph"
    api_dispatcher  -> grafo3        "lanza Grafo 3 (GENERANDO_HU)" "BackgroundTask + LangGraph"
    api_dispatcher  -> grafo0        "reanuda grafo pausado tras HITL respondido via ainvoke Command(resume=...)" "LangGraph"
    api_dispatcher  -> grafo1        "reanuda grafo pausado tras HITL respondido via ainvoke Command(resume=...)" "LangGraph"
    api_dispatcher  -> grafo2        "reanuda grafo pausado tras HITL respondido via ainvoke Command(resume=...)" "LangGraph"
    api_dispatcher  -> grafo3        "reanuda grafo pausado tras HITL respondido via ainvoke Command(resume=...)" "LangGraph"
    api_dispatcher  -> grafo4        "reanuda grafo pausado tras HITL respondido via ainvoke Command(resume=...)" "LangGraph"
    api_repo        -> pg            "ORM / SQL"

    // ── Relaciones — Nivel Component — Servidor MCP ───────────────────────────

    mcp_tool_adr     -> mcp_gobierno  "escribe"
    mcp_tool_gi      -> mcp_gobierno  "escribe"
    mcp_tool_sesion  -> mcp_gobierno  "escribe"
    mcp_tool_int     -> mcp_gobierno  "escribe"
    mcp_tool_plan_hu -> mcp_gobierno  "escribe"
    mcp_tool_prd     -> mcp_gobierno  "escribe"
    mcp_tool_ctx     -> mcp_gobierno  "escribe"
    mcp_tool_int     -> mcp_sse       "emite SSE cuando estado = ESPERANDO_RESPUESTA"
    mcp_gobierno     -> mcp_repo      "persistencia gobernada"
    mcp_repo         -> pg            "SQL"

    // Relaciones Grafo → Tools MCP especificos
    grafo0 -> mcp_tool_ctx     "escribe contexto base"
    grafo0 -> mcp_tool_adr     "lee ADRs GLOBAL + PROYECTO (solo lectura)"
    grafo0 -> mcp_tool_sesion  "escribe SE_DIAG y SE_COMP"
    grafo0 -> mcp_tool_int     "escribe InterruptHITL DIAGNOSTICO_REVISION y COMPRENSION_REVISION"
    grafo1 -> mcp_tool_ctx     "lee DIAGNOSTICO + COMPRENSION; escribe contexto acumulado"
    grafo1 -> mcp_tool_adr     "lee ADRs GLOBAL + PROYECTO + FEATURE (solo lectura)"
    grafo1 -> mcp_tool_gi      "escribe GI borrador"
    grafo1 -> mcp_tool_sesion  "escribe TandaPreguntas y RespuestaHumano"
    grafo1 -> mcp_tool_int     "escribe InterruptHITL TANDA_PREGUNTAS"
    grafo2 -> mcp_tool_gi      "lee GI borrador; escribe GI final con NFRs"
    grafo2 -> mcp_tool_adr     "lee ADRs al arrancar; Sub Arquitecto escribe FORMAL; workers escriben DECISION_IMPLEMENTACION"
    grafo2 -> mcp_tool_ctx     "lee / escribe contexto de sesion"
    grafo2 -> mcp_tool_int     "escribe InterruptHITL para preguntas tecnicas y revision GI"
    grafo3 -> mcp_tool_gi      "lee GI final"
    grafo3 -> mcp_tool_adr     "lee ADRs al arrancar; workers escriben DECISION_IMPLEMENTACION"
    grafo3 -> mcp_tool_plan_hu "escribe PlanDesarrollo y HistoriaUsuario[] con CriterioGherkin[]"
    grafo3 -> mcp_tool_ctx     "lee / escribe contexto de sesion"
    grafo3 -> mcp_tool_int     "escribe InterruptHITL para plan y HU JSON"
    grafo4 -> mcp_tool_gi      "lee GI final"
    grafo4 -> mcp_tool_adr     "lee ADRs al arrancar; workers escriben DECISION_IMPLEMENTACION; Sub Consistencia detecta contradicciones PRD vs ADR"
    grafo4 -> mcp_tool_plan_hu "lee HUs del batch; actualiza estado a CON_PRD"
    grafo4 -> mcp_tool_prd     "lee PRDs existentes; escribe PRD aprobado"
    grafo4 -> mcp_tool_ctx     "lee / escribe contexto de sesion"
    grafo4 -> mcp_tool_int     "escribe InterruptHITL para revision PRD"

    // ── Relaciones — Nivel Component — Grafo 0 ────────────────────────────────

    g0_orq -> mcp_tool_ctx    "lee idea; escribe contexto base"
    g0_orq -> mcp_tool_adr    "lee ADRs GLOBAL + PROYECTO al arrancar (solo lectura)"
    g0_orq -> mcp_tool_sesion "escribe SE_DIAG (Fase 0) y SE_COMP (Fase 1)"
    g0_orq -> mcp_tool_int    "escribe InterruptHITL DIAGNOSTICO_REVISION y COMPRENSION_REVISION"
    g0_orq -> api_router_int  "HTTP POST /internal/ ELICITANDO con service token" "HTTPS + X-Service-Token"
    g0_orq -> llm             "genera diagnostico y comprension"

    // ── Relaciones — Nivel Component — Grafo 1 ────────────────────────────────

    g1_orq  -> mcp_tool_ctx  "lee DIAGNOSTICO + COMPRENSION; escribe contexto acumulado"
    g1_orq  -> mcp_tool_adr  "lee ADRs GLOBAL + PROYECTO + FEATURE al arrancar (solo lectura)"
    g1_orq  -> g1_fun  "delega (paralelo)"
    g1_orq  -> g1_ux   "delega (paralelo)"
    g1_orq  -> g1_dat  "delega (paralelo)"
    g1_orq  -> g1_imp  "delega (paralelo)"
    g1_orq  -> g1_leg  "delega (paralelo)"
    g1_orq  -> g1_po   "delega (paralelo)"
    g1_orq  -> g1_ctx  "delega (paralelo)"
    g1_fun  -> g1_crit "resultado de ronda"
    g1_ux   -> g1_crit "resultado de ronda"
    g1_dat  -> g1_crit "resultado de ronda"
    g1_imp  -> g1_crit "resultado de ronda"
    g1_leg  -> g1_crit "resultado de ronda"
    g1_po   -> g1_crit "resultado de ronda"
    g1_ctx  -> g1_crit "resultado de ronda"
    g1_crit -> g1_orq  "items abiertos — genera preguntas para PO"

    // ── Relaciones — Nivel Component — Grafo 2 ────────────────────────────────

    g2_orq  -> g2_arq  "delega (paralelo)"
    g2_orq  -> g2_fun  "delega (paralelo)"
    g2_orq  -> g2_dat  "delega (paralelo)"
    g2_orq  -> g2_int  "delega (paralelo)"
    g2_orq  -> g2_per  "delega (paralelo)"
    g2_orq  -> g2_dev  "delega (paralelo)"
    g2_orq  -> g2_rie  "delega (paralelo)"
    g2_orq  -> g2_deu  "delega (paralelo)"
    g2_arq  -> g2_crit "resultado de ronda"
    g2_fun  -> g2_crit "resultado de ronda"
    g2_dat  -> g2_crit "resultado de ronda"
    g2_int  -> g2_crit "resultado de ronda"
    g2_per  -> g2_crit "resultado de ronda"
    g2_dev  -> g2_crit "resultado de ronda"
    g2_rie  -> g2_crit "resultado de ronda"
    g2_deu  -> g2_crit "resultado de ronda"
    g2_crit -> g2_orq  "items abiertos — genera preguntas para LT"
    g2_orq  -> mcp_tool_adr   "lee ADRs (todos los alcances) al arrancar"
    g2_arq  -> mcp_tool_adr   "escribe ADR FORMAL (minimo 2 alternativas + tradeoffs explicitos)"
    g2_orq  -> api_router_int "HTTP POST /internal/ GI_FINAL_PENDIENTE con service token" "HTTPS + X-Service-Token"

    // ── Relaciones — Nivel Component — Grafo 3 ────────────────────────────────

    g3_orq  -> g3_plan "paso secuencial 1 — planificacion"
    g3_plan -> g3_orq  "plan listo — interrupt 1 PO"
    g3_orq  -> g3_bk   "delega post-aprobacion plan (paralelo)"
    g3_orq  -> g3_fe   "delega post-aprobacion plan (paralelo)"
    g3_orq  -> g3_qa   "delega post-aprobacion plan (paralelo)"
    g3_orq  -> g3_ux   "delega post-aprobacion plan (paralelo)"
    g3_orq  -> g3_sec  "delega post-aprobacion plan (paralelo)"
    g3_orq  -> g3_dop  "delega post-aprobacion plan (paralelo)"
    g3_orq  -> g3_dat  "delega post-aprobacion plan (paralelo)"
    g3_bk   -> g3_crit "HUs generadas"
    g3_fe   -> g3_crit "HUs generadas"
    g3_qa   -> g3_crit "HUs generadas con CriterioGherkin[]"
    g3_ux   -> g3_crit "HUs generadas"
    g3_sec  -> g3_crit "HUs generadas"
    g3_dop  -> g3_crit "HUs generadas"
    g3_dat  -> g3_crit "HUs generadas"
    g3_crit -> g3_orq  "brechas de cobertura o iteracion marcada por PO"
    g3_orq  -> mcp_tool_adr   "lee ADRs (todos los alcances) al arrancar; workers escriben DECISION_IMPLEMENTACION"

    // ── Relaciones — Nivel Component — Grafo 4 ────────────────────────────────

    g4_orq  -> g4_arq  "delega (paralelo)"
    g4_orq  -> g4_bk   "delega (paralelo)"
    g4_orq  -> g4_fe   "delega (paralelo)"
    g4_orq  -> g4_qa   "delega (paralelo)"
    g4_orq  -> g4_ux   "delega (paralelo)"
    g4_orq  -> g4_dat  "delega (paralelo)"
    g4_orq  -> g4_sec  "delega (paralelo)"
    g4_orq  -> g4_cons "paralelo con workers"
    g4_arq  -> g4_crit "seccion del PRD"
    g4_bk   -> g4_crit "seccion del PRD"
    g4_fe   -> g4_crit "seccion del PRD"
    g4_qa   -> g4_crit "seccion del PRD"
    g4_ux   -> g4_crit "seccion del PRD"
    g4_dat  -> g4_crit "seccion del PRD"
    g4_sec  -> g4_crit "seccion del PRD"
    g4_cons -> g4_crit "mapa de conflictos"
    g4_crit -> g4_redr "PRD implementable y sin conflictos"
    g4_crit -> g4_orq  "secciones ambiguas o conflictos sin resolver"
    g4_redr -> g4_orq  "PRD pulido — interrupt para LT"
    g4_orq  -> mcp_tool_adr   "lee ADRs (todos los alcances) al arrancar; workers escriben DECISION_IMPLEMENTACION"
    g4_cons -> mcp_tool_adr   "lee ADRs para detectar contradicciones PRD vs ADR"

  }

  views {

    systemContext botsquad "Contexto" "botsquad-studio — Nivel 1: Contexto del sistema" {
      include *
      autoLayout lr
    }

    container botsquad "Contenedores" "botsquad-studio — Nivel 2: Contenedores" {
      include *
      autoLayout lr
    }

    component grafo0 "ComponentesGrafo0" "Grafo 0 — Diagnostico y Comprension (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component grafo1 "ComponentesGrafo1" "Grafo 1 — Elicitacion funcional (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component grafo2 "ComponentesGrafo2" "Grafo 2 — Definicion Tecnica (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component grafo3 "ComponentesGrafo3" "Grafo 3 — Generacion HU (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component grafo4 "ComponentesGrafo4" "Grafo 4 — Generacion PRD (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component ui "ComponentesPortal" "Portal web Angular (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component api "ComponentesAPI" "API backend FastAPI (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    component mcp "ComponentesMCP" "Servidor MCP (Nivel 3: Componentes)" {
      include *
      autoLayout tb
    }

    styles {

      element "Person" {
        shape Person
        background #1168bd
        color #ffffff
        fontSize 14
      }

      element "Software System" {
        background #1168bd
        color #ffffff
      }

      element "External" {
        background #999999
        color #ffffff
      }

      element "UI" {
        background #0077b6
        color #ffffff
      }

      element "Backend" {
        background #023e8a
        color #ffffff
      }

      element "LangGraph" {
        background #2d6a4f
        color #ffffff
      }

      element "MCP" {
        background #6b46c1
        color #ffffff
      }

      element "Database" {
        shape Cylinder
        background #438dd5
        color #ffffff
      }

      element "Component" {
        background #85bbf0
        color #000000
      }

      element "LangGraph node" {
        background #2d6a4f
        color #ffffff
      }

      element "LLM worker" {
        background #d4edda
        color #155724
      }

      element "LLM validator" {
        background #f8d7da
        color #721c24
      }

      element "LLM sequential" {
        background #d1ecf1
        color #0c5460
      }

      element "LLM parallel validator" {
        background #fff3cd
        color #856404
      }

      element "Angular Module" {
        background #0077b6
        color #ffffff
      }

      element "Angular Feature Module" {
        background #48cae4
        color #000000
      }

      element "Angular Service" {
        background #90e0ef
        color #000000
      }

      element "FastAPI Router" {
        background #023e8a
        color #ffffff
      }

      element "FastAPI Service" {
        background #0353a4
        color #ffffff
      }

      element "Background Task / Celery" {
        background #48cae4
        color #000000
      }

      element "Celery Worker" {
        background #0096c7
        color #ffffff
      }

      element "SQLAlchemy Repository" {
        background #03045e
        color #ffffff
      }

      element "FastAPI Dependency" {
        background #0077b6
        color #ffffff
      }

      element "MCP Tool" {
        background #6b46c1
        color #ffffff
      }

      element "SSE" {
        background #7c3aed
        color #ffffff
      }

      element "Governance Layer" {
        background #4a1d96
        color #ffffff
      }

      element "Repository" {
        background #2d1b69
        color #ffffff
      }

      relationship "MCP tools" {
        dashed true
        color #6b46c1
      }

      relationship "Celery / Cola" {
        dashed true
        color #0096c7
      }

      relationship "SSE" {
        dashed true
        color #7c3aed
      }

      relationship "ORM / SQL" {
        color #438dd5
      }

    }
  }
}
