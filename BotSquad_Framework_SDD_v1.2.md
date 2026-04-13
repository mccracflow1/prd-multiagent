# BotSquad — Framework SDD v1.2
*Framework de Desarrollo con Agentes IA*

**De la idea al código en producción — con agentes IA, sin perder el control**

---

*Framework de Desarrollo con Agentes IA*


  BotSquad
  ## Spec-Driven Development — v1.2

  > "La IA puede escribir código en minutos. El problema no es la velocidad — es saber qué pedirle, cómo pedírselo, y cómo garantizar que lo que produce es lo que realmente se necesita."



  1.2 — Abril 2026
    Madurez SDDLevel 2 — Spec-Anchored
    HerramientasKuby · Spectra · Gobierno
    TipoDocumento de producto



---

# Capítulo 01 — El problema que BotSquad resuelve


Hay un patrón que se repite en los equipos de desarrollo que empiezan a usar inteligencia artificial. Los primeros días son emocionantes: código que aparece en segundos, funcionalidades que antes tomaban días y ahora toman horas, prototipos que impresionan en cualquier demostración. Parece magia.


Tres meses después, la magia se convirtió en un problema. El sistema funciona, pero nadie sabe del todo cómo. Hay decisiones de arquitectura implícitas en el código que nadie recuerda haber tomado. Los bugs en producción sorprenden porque nadie definió qué debía pasar en los casos de borde. Y lo más preocupante: los desarrolladores necesitan al agente de IA para entender el código que el agente de IA generó.


> *"El problema no es que la IA escriba código malo. El problema es que el equipo no le dijo con suficiente precisión qué escribir, y el agente llenó los vacíos con suposiciones razonables que nadie pidió."*


## 1.1 Vibe coding: cuando la velocidad se convierte en deuda


En 2025, el término **vibe coding** se popularizó para describir una práctica que ya existía pero que la IA aceleró: construir software tomando decisiones de diseño y arquitectura de forma intuitiva, sin documentación, sin contratos formales entre componentes y sin una fuente de verdad que el equipo pueda consultar después.


El vibe coding no es el resultado de equipos descuidados. Es el resultado natural de usar una herramienta increíblemente poderosa sin un método que la respalde. La IA genera código tan rápido que la planificación parece innecesaria — hasta que el sistema crece y las consecuencias de no haberla hecho se vuelven evidentes.


*Vibe coding vs BotSquad — qué pasa en cada camino*

```mermaid
flowchart LR
    subgraph VC["❌ VIBE CODING"]
        direction TB
        VC1([Idea]) --> VC2[Prompt al agente]
        VC2 --> VC3[Código generado]
        VC3 --> VC4{¿Funciona?}
        VC4 -->|Sí| VC5[Deploy]
        VC4 -->|No| VC2
        VC5 --> VC6[Bug en producción]
        VC6 --> VC7[Nadie sabe por qué]
        VC7 --> VC2
    end
    subgraph BS["✅ BOTSQUAD"]
        direction TB
        BS1([Idea]) --> BS2[Spec bien definida]
        BS2 --> BS3[Agentes con contexto claro]
        BS3 --> BS4[Código verificado]
        BS4 --> BS5{Hitos de calidad}
        BS5 -->|Aprobado| BS6[Deploy controlado]
        BS5 -->|No cumple| BS3
        BS6 --> BS7[Trazabilidad completa]
    end
```


Las consecuencias del vibe coding son predecibles y costosas:


  - Deuda técnica invisible: el código funciona hoy pero acumula complejidad silenciosa que hace cada nuevo cambio más difícil y más caro.

  - Bugs de casos de borde: el agente implementó el caso feliz perfectamente, pero nadie pensó en qué pasa cuando el usuario tiene mora, el servicio externo no responde, o el formato de entrada es inesperado.

  - Dependencia del agente para entender el propio código: si el equipo necesita consultar al agente IA para descifrar lo que el agente IA generó hace tres meses, el conocimiento técnico ya no vive en el equipo — vive en los tokens de una conversación que nadie guardó.

  - Imposibilidad de auditoría: si alguien pregunta por qué se tomó una decisión de arquitectura, la respuesta honesta es "porque el agente lo hizo así".


## 1.2 Spec-Driven Development: la solución que la industria encontró


La industria de desarrollo de software no tardó en reconocer el problema. A lo largo de 2025, surgió un consenso alrededor de un principio simple pero poderoso: **los agentes de IA son tan buenos como las instrucciones que reciben**. Si las instrucciones están bien estructuradas, el resultado es predecible y de calidad. Si están fragmentadas y llenas de supuestos, el resultado también lo está.


Este principio se materializó en lo que se conoce como **Spec-Driven Development (SDD)**: una metodología donde todo desarrollo parte de una especificación estructurada, versionada y gobernada, que actúa como la fuente única de verdad para el equipo humano y para los agentes de IA.


Una Spec no es un documento de Word que se archiva al cerrar el proyecto. Es un conjunto vivo de artefactos que incluye:


*Los componentes de una Spec completa*

```mermaid
flowchart LR
    SPEC(["📋 SPEC\nFuente única de verdad"])
    SPEC --> F["Funcional\n─────────\nHU · PRD\nCriterios de aceptación"]
    SPEC --> A["Arquitectura\n─────────\nADRs · NFRs\nContratos de interfaz"]
    SPEC --> C["Construcción\n─────────\nconstitution.md\nplan.md · tasks.md"]
    SPEC --> Q["Calidad\n─────────\nPruebas Gherkin\nSAST · Observabilidad"]
    SPEC --> D["Documentación\n─────────\nREADME · Changelog\nDiagramas as-code"]
```


Con una Spec bien construida, el equipo puede hacer algo que el vibe coding no permite: **hablarle al agente con precisión**. El agente no adivina — ejecuta. No improvisa — implementa lo que está especificado. Y si hay un bug, el equipo puede rastrear su origen hasta el artefacto que lo causó.


## 1.3 BotSquad: SDD con agentes especializados


SDD resuelve el problema de la especificación. Pero hay un problema anterior que los frameworks de la industria no abordan: **¿cómo aprende el negocio a pedir bien?**


La mayoría de los frameworks asumen que la especificación ya existe cuando llegan al equipo técnico. Asumen que alguien en el equipo sabe cómo traducir una necesidad de negocio a un documento técnico de calidad. En la práctica, esa persona no siempre existe, y ese documento no siempre llega completo.


**BotSquad** es la respuesta a ese problema. Es un framework que cubre el ciclo completo: desde el momento en que alguien tiene una idea de negocio hasta el momento en que el código está en producción. Incluye las herramientas, los procesos, los agentes especializados y los hitos de control para que cada paso produzca un resultado verificable antes de pasar al siguiente.


> 💡 BotSquad no es una herramienta. Es un sistema de trabajo donde personas con roles claros y agentes de IA especializados colaboran en secuencia, cada uno haciendo lo que mejor sabe hacer, con un humano que aprueba antes de avanzar en cada paso.


El resultado no es solo velocidad — es velocidad con calidad, trazabilidad y la capacidad de entender, mantener y evolucionar el software sin depender del agente que lo generó.


> **El principio más importante de BotSquad**
>
> Si el negocio no aprende a pedir bien, la IA recibe ambigüedad y genera ambigüedad. La calidad del software no empieza cuando el agente escribe la primera línea de código — empieza en cómo se define la necesidad. Un agente de IA es exactamente tan bueno como la especificación que recibe.


---

# Capítulo 02 — Cómo funciona BotSquad: la visión completa


Antes de entrar en los detalles de cada componente, es importante ver el panorama completo. BotSquad convierte una idea de negocio en código funcionando en producción a través de un proceso estructurado en tres capas, con puertas de control formales entre cada una. Ninguna capa comienza hasta que la anterior entregó sus resultados y estos fueron aprobados.


Este capítulo es el mapa del territorio. Todo lo que viene después son los detalles de cada estación en ese mapa.


*El journey completo: de la idea al código en producción*

```mermaid
flowchart LR
    IDEA(["💡 Idea\nde negocio"])
    IDEA --> KHU

    subgraph C0["CAPA 0 — Pre-Spec Layer"]
        KHU["Kuby HU Agent\nPO + Kuby"] --> HU[("HUs\naprobadas")]
        HU --> KPRD["Kuby PRD Agent\nLO + Kuby"]
        KPRD --> PRD[("PRD técnico\nen repositorio")]
    end

    PRD --> DSR{{"⛩ DSR"}}

    subgraph C1["CAPA 1 — Definición"]
        DSR --> C1A["ADRs · NFRs\nArquitecto + LO"]
        C1A --> C1B[("Prompt\nConstitución")]
    end

    C1B --> DAR_INIT

    subgraph C2["CAPA 2 — Construcción con Spectra"]
        DAR_INIT["constitution.md\n/spectra.init"] --> SPEC["spec.md\n/spectra.spec"]
        SPEC --> DSR2["/spectra.dsr\nFidelidad PRD→spec"]
        DSR2 --> PLAN["plan.md\n/spectra.plan"]
        PLAN --> DAR{{"⛩ DAR"}}
        DAR --> TASKS["tasks.md\n/spectra.tasks"]
        TASKS --> IMPL["Código + tests\n/spectra.implement"]
        IMPL --> EVI["Evidencias\n/spectra.evidence"]
    end

    EVI --> DOD{{"⛩ DoD"}}
    DOD --> PROD(["🚀 Producción"])
```


## 2.1 Las tres capas y por qué son secuenciales


BotSquad organiza el desarrollo en tres capas. La razón de que sean secuenciales no es burocrática — es técnica: cada capa produce los insumos que la siguiente necesita para funcionar bien. Saltar una capa no ahorra tiempo; multiplica el retrabajo.



**Pre-Spec Layer:** Del concepto al repositorio. Una idea de negocio entra en lenguaje natural. Salen artefactos estructurados, aprobados y versionados que el equipo técnico puede usar sin adivinar nada.


**Definición:** Arquitectura, restricciones no funcionales y criterios de calidad definidos antes de que el editor se abra. Lo que no se decide aquí, el agente lo decide solo — y eso es exactamente lo que queremos evitar.


**Construcción:** En el editor con Spectra. Los agentes especializados generan artefactos e implementan el código tarea por tarea, bajo supervisión continua del Lead Orchestrator, que aprueba cada resultado antes de continuar.


> **Regla fundamental — sin excepción**
>
> Las tres capas son estrictamente secuenciales. La Capa 2 no comienza hasta que la Capa 1 está completa y el DSR está aprobado. La Capa 1 no comienza hasta que la Capa 0 depositó sus artefactos en el repositorio. Saltarse este orden no es una excepción operativa — es una señal de que algo en el proceso anterior no está bien y hay que resolverlo antes de avanzar.


## 2.2 Los tres hitos de control: las puertas que nadie puede saltarse


En el flujo de BotSquad hay tres momentos formales de verificación. No son revisiones de cortesía ni reuniones de seguimiento — son puertas que verifican ítem por ítem si los artefactos produjeron lo que debían producir. Si un ítem falla, la puerta no se abre hasta que se resuelva.


| Hito | ¿Qué verifica? | ¿Quién lo pasa? | ¿Qué abre? |
|---|---|---|---|
| DSRDefinition of Spec Ready | Que todos los artefactos de Capa 0 y 1 están completos, aprobados y en el repositorio. Que no hay ambigüedades que el agente tendría que resolver solo. | Lead Orchestrator verifica · PO aprueba PRD · Arquitecto aprueba Constitución | La Capa 2 — el editor puede abrirse |
| DARDefinition of Agent Ready | Que constitution.md está activa, que spec.md es fiel al PRD, y que el análisis de consistencia entre todos los artefactos de Capa 2 no reporta errores críticos. | Lead Orchestrator verifica · Arquitecto co-aprueba | La implementación — los agentes pueden escribir código |
| DoDDefinition of Done | Que el código cumple todos los criterios de calidad, las pruebas pasan, Sonar fue ejecutado, y la documentación está actualizada. | Lead Orchestrator verifica · PO aprueba en staging | Producción — el código puede desplegarse |


## 2.3 Lo que BotSquad cubre y lo que está fuera de su alcance


BotSquad está diseñado para el trabajo cotidiano de un equipo de desarrollo: **construir funcionalidades nuevas y evolucionar sistemas que ya existen**. Eso incluye nuevas funcionalidades en un microservicio, reglas de negocio nuevas, flujos nuevos en el frontend, corrección de bugs, y cambios sobre sistemas brownfield.


> **Fuera del alcance de este framework**
>
> Migraciones sistémicas completas, refactorizaciones de arquitectura de gran escala y modernización de sistemas legados de principio a fin. Esos escenarios tienen dinámicas diferentes — forzarlos dentro de BotSquad generaría más fricción que valor. BotSquad aplica sobre el delta de cada cambio, no sobre el sistema completo.


Una distinción importante para los equipos que trabajan con sistemas existentes: BotSquad trata el sistema heredado como contexto, no como problema. Los agentes leen el repositorio antes de proponer nada. El proceso se aplica sobre el cambio, no sobre todo el sistema.


---

# Capítulo 03 — Los roles: quién hace qué y por qué


BotSquad no elimina roles ni los hace redundantes. Los enfoca. Cada persona en el equipo tiene una responsabilidad clara que se alinea con lo que esa persona mejor sabe hacer. Y hay un cambio cultural importante que este framework trae: **el valor de un ingeniero senior ya no se mide por las líneas de código que escribe, sino por la calidad de las decisiones que toma y la precisión con la que dirige a los agentes.**


## 3.1 Los ocho roles del modelo



**Product Owner (PO)** *(Capas: )*


    Capas 0 y 1
    Define qué necesita el negocio y por qué. Trabaja con Kuby para articular esas necesidades con la precisión suficiente para que el equipo técnico las pueda implementar sin adivinar. Aprueba el PRD técnico cuando el LO lo consolida. Valida el resultado final en staging antes del DoD.


    Antes: escribía tickets. Ahora: define necesidades con criterios de aceptación verificables.


**Líder Técnico (LT)** *(Capas: )*


    Capa 0
    Valida que las HUs del PO son técnicamente viables y están alineadas con la arquitectura existente antes de que lleguen al LO. Es la primera línea de control técnico — si una HU tiene un problema fundamental, el LT lo detecta aquí, no en Capa 2 cuando ya se invirtieron horas de trabajo.


    Antes: revisaba código al final. Ahora: valida el alcance técnico antes de que empiece el trabajo.


**Lead Orchestrator** *(Capas: )*


    Capas 1 y 2 — Figura central del modelo
    Es el director de orquesta. Recibe las HUs aprobadas y usa Kuby PRD Agent para producir el PRD técnico con el contexto del sistema. En Capa 2, opera Spectra: define la constitución del proyecto, aprueba cada artefacto que los agentes generan, verifica que el código cumple la especificación, y garantiza todos los hitos de calidad. Es quien tiene el criterio final en cada paso.


    Antes: escribía código. Ahora: dirige agentes, toma decisiones de arquitectura y garantiza la calidad de lo que se construye.


**Arquitecto de Solución** *(Capas: )*


    Capas 1 y 2
    Define y aprueba las decisiones de arquitectura que el agente no puede tomar solo: el stack tecnológico, los patrones que deben seguirse, las restricciones de seguridad, las decisiones de integración. Aprueba la constitución del proyecto, los ADRs y los contratos de interfaz. Tiene poder de veto sobre cualquier decisión arquitectónica.


    Antes: validaba la arquitectura cuando el código ya estaba escrito. Ahora: define las reglas antes de que el agente empiece a construir.


**Arquitecto Empresarial** *(Capas: )*


    Capa 1
    Asegura que las decisiones de arquitectura del proyecto estén alineadas con el roadmap tecnológico de la organización. Consultado en ADRs de alto impacto estratégico — los que afectan más allá del proyecto individual.


    Antes: enterado al final. Ahora: consultado antes de que se tomen decisiones que comprometan la dirección tecnológica.


**QA** *(Capas: )*


    Capas 1 y 2
    Define la estrategia de pruebas desde la Capa 1 — antes de que empiece la construcción. Valida y aprueba los criterios de aceptación en formato Gherkin. Ejecuta las pruebas de aceptación finales en staging antes del DoD. La calidad no es un proceso separado que ocurre al final — está integrada en cada paso.


    Antes: probaba cuando el código ya estaba. Ahora: define qué se considera "correcto" antes de que se escriba una línea.


**Scrum Master** *(Capas: )*


    Transversal
    Facilita las ceremonias ágiles e integra el flujo BotSquad con el modelo de agilidad organizacional. Detecta y remueve bloqueos entre capas. Revisa en cada retrospectiva si el Fast Lane se está usando correctamente o si hay patrones que debían haberse tratado como Specs completas.




**Agentes IA** *(Capas: )*


    Capa 2 únicamente
    Ejecutan tareas específicas bajo instrucciones precisas y dentro de los límites que la constitución del proyecto define. **Nunca operan sobre artefactos que no han sido aprobados por un humano.** Cada agente tiene una responsabilidad concreta y no actúa fuera de ella. Los agentes son tan buenos como las instrucciones que reciben — y en BotSquad, esas instrucciones son precisas por diseño.


    Antes: ejecutaban lo que se les pedía sin contexto. Ahora: operan con contexto completo del sistema, estándares claros y aprobación humana en cada paso.



## 3.2 La transformación cultural


El cambio más significativo que BotSquad introduce no es tecnológico — es cultural. Y el cambio más difícil de aceptar es este: **invertir tiempo en especificar bien antes de construir no es burocracia. Es la inversión que evita el retrabajo más costoso.**


**❌ La mentalidad que hay que superar**
- "Empecemos a escribir código y vamos definiendo"
- "El agente ya sabe lo que hay que hacer"
- "Esto es pequeño, no necesita especificación"
- "La documentación es para después"
- "Primero hacemos que funcione, luego lo limpiamos"

**✅ La mentalidad BotSquad**
- "Un día de Spec evita tres días de refactorización"
- "El agente ejecuta lo que le especificamos — nada más"
- "Si es pequeño, el Fast Lane existe para eso"
- "La documentación es parte del entregable"
- "Si no podemos especificarlo, no deberíamos construirlo todavía"


> **El argumento más poderoso para el cambio cultural**
>
> Mide el retrabajo en el primer piloto. Cuántas horas se invirtieron después del deploy en corregir cosas que podrían haberse definido antes. Ese número, compartido con el equipo en la primera retrospectiva, vale más que cualquier presentación sobre metodología.


---

# Capítulo 04 — Capa 0 — De la idea a las Historias de Usuario


Todo comienza con una idea. Puede ser una frase en un correo electrónico: "necesitamos que los usuarios puedan activar su eSIM desde la app". Puede ser unas notas de una reunión con el cliente. Puede ser una solicitud formal en Azure DevOps que tiene más intención que contenido. En todos los casos, esa idea tiene algo en común: **le faltan detalles que el equipo técnico necesita para construir la solución correcta.**


La Capa 0 existe para resolver eso. Su objetivo es que ninguna idea llegue al equipo técnico como una conversación informal. Lo que sale de esta capa son **Historias de Usuario bien formadas**: documentos precisos que describen qué necesita el negocio, por qué lo necesita, quién lo usará y cómo se verifica que está bien hecho.


## 4.1 Por qué la Capa 0 es la más importante del proceso


Hay un principio en ingeniería de software que BotSquad toma muy en serio: **el costo de corregir un error se multiplica por diez en cada fase que pasa sin detectarlo.** Un error en la especificación que se detecta durante la Capa 0 cuesta una conversación. El mismo error detectado durante la implementación cuesta días de retrabajo. Detectado en producción, puede costar semanas.


*El costo del error según en qué momento se detecta*

```mermaid
flowchart LR
    E0["Error detectado\nen Capa 0\n💬 Una conversación"] --> E1["Error detectado\nen Capa 1\n⏱️ Horas de corrección"]
    E1 --> E2["Error detectado\nen Capa 2\n📅 Días de retrabajo"]
    E2 --> E3["Error detectado\nen producción\n🚨 Semanas + impacto negocio"]
```


La Capa 0 es la inversión que más dinero ahorra en todo el proceso. No porque sea fácil — requiere conversaciones detalladas y disciplina metodológica — sino porque cada hora invertida aquí previene múltiples días de trabajo en las capas siguientes.


## 4.2 El flujo manual: cómo se hace hoy sin Kuby


Mientras Kuby está en construcción, la Capa 0 se ejecuta manualmente con el apoyo de cualquier herramienta de IA disponible. El proceso es el mismo — lo que cambia es quién lo ejecuta.


*Capa 0 — Flujo manual (interim)*

```mermaid
sequenceDiagram
    actor PO as Product Owner
    actor LT as Líder Técnico
    actor LO as Lead Orchestrator
    participant R as Repositorio

    PO->>PO: Redacta la idea en lenguaje natural
    Note over PO: Puede ser un correo, notas o ticket
    PO->>LT: Presenta la idea
    LT->>PO: Da lineamientos técnicos iniciales
    PO->>PO: Usa herramienta IA para estructurar HUs
    PO->>LT: Presenta HUs propuestas
    LT->>PO: Valida alcance técnico
    Note over PO,LT: ⏸ Aprobación conjunta PO + LT
    PO->>R: Deposita HUs en repositorio
    R->>LO: HUs disponibles para PRD Agent
```


## 4.3 Kuby HU Agent: el flujo automatizado paso a paso


Kuby HU Agent es el asistente conversacional que acompaña al Product Owner en el proceso de elicitación. No llena formularios — hace preguntas inteligentes basadas en estándares de la industria hasta que las HUs resultantes son precisas, completas y verificables.


El agente aplica tres marcos de referencia de forma integrada: **IREB CPRE v2.2.0** para las técnicas de elicitación profesional, **INVEST** (Bill Wake, 2003) como criterio de calidad para cada HU, y los **Story Splitting Patterns** de Humanizing Work cuando una feature es demasiado grande para implementarse en un sprint.


*Capa 0 — Flujo automatizado con Kuby HU Agent*

```mermaid
sequenceDiagram
    actor PO as Product Owner
    participant K as Kuby HU Agent
    actor LT as Líder Técnico
    participant R as Repositorio / Azure DevOps

    PO->>K: Feature en cualquier formato
    Note over K: FASE 0: Lee y diagnostica el documento
    K->>PO: Diagnóstico + vacíos detectados
    PO->>K: Confirma o corrige el diagnóstico
    Note over K: FASE 1: Comprensión y validación de la feature
    K->>PO: Presenta comprensión completa de la feature
    Note over PO,K: ⏸ PO aprueba que la feature está bien entendida
    Note over K: FASES 2-7: Elicitación estructurada
    K->>PO: Preguntas sobre contexto, usuarios, flujos, reglas
    PO->>K: Respuestas iterativas
    Note over K: FASE 8: Evaluación INVEST + descomposición si aplica
    K->>PO: Propone descomposición en HUs (si es necesario)
    Note over PO,K: ⏸ PO aprueba la descomposición
    Note over K: FASE 9: Criterios de aceptación
    K->>PO: Construye criterios Gherkin junto con el PO
    Note over K: FASE 10: Validación y resolución de conflictos
    K->>PO: Resumen completo para validación final
    PO->>K: Confirmación
    Note over PO,K: ⏸ PO aprueba las HUs generadas
    PO->>LT: Presenta HUs para validación técnica
    LT->>K: Aprobación conjunta
    Note over PO,LT: ⏸ Aprobación conjunta PO + LT
    K->>R: Deposita HUs en repositorio con estructura del feature
    K->>LT: Notifica: HUs listas para Kuby PRD Agent
```


### Las fases del agente explicadas


**Paso 0: Diagnóstico del documento de entrada**

El agente lee el documento que el PO comparte — sea lo que sea — y produce un diagnóstico: qué información está presente aunque sea parcial, qué información crítica falta, qué supuestos implícitos detecta y qué posibles contradicciones ve. El PO confirma que el diagnóstico es correcto antes de que empiecen las preguntas de elicitación.


**Paso 1: Comprensión y validación de la feature completa**

Antes de generar una sola HU, el agente presenta su comprensión de la feature completa al PO. Describe qué entendió que se quiere construir, cuál es el objetivo de negocio, y cuál es el valor que entrega. El PO debe aprobar esta comprensión antes de que el proceso de generación de HUs comience. Este paso garantiza que todo lo que viene después está construido sobre el entendimiento correcto de la necesidad.


**Paso 2: Detección: ¿sistema nuevo o cambio sobre algo existente?**

El agente determina si se trata de una funcionalidad nueva (greenfield) o de un cambio sobre un sistema existente (brownfield). Esta distinción es fundamental porque las preguntas de elicitación son diferentes en cada caso.


**Paso 3: Elicitación — Contexto y motivación**

El agente aplica la técnica de cuestionamiento del estándar IREB: ¿qué problema resuelve esta feature? ¿por qué es importante resolverlo ahora? ¿qué pasa hoy cuando ese problema ocurre? ¿hay intentos previos de resolverlo que no funcionaron? No avanza hasta tener el contexto de negocio claro.


**Paso 4: Elicitación — Usuarios y stakeholders**

¿Quién usa esto directamente en su trabajo del día a día? ¿Hay grupos de usuarios con necesidades distintas — por ejemplo, un agente de call center y un cliente desde la app? ¿Quién tiene que aprobar que esto funciona bien? El agente trata a los usuarios directos como un grupo especial con necesidades operativas propias que pueden ser diferentes a las de quien tomó la decisión de construirlo.


**Paso 5: Elicitación — Requerimientos funcionales**

Aplica la técnica de escenarios de IREB: ¿cómo es el flujo paso a paso cuando todo sale bien? ¿qué puede salir mal y cómo debe responder el sistema? ¿qué reglas de negocio deben respetarse? ¿hay casos especiales que deben manejarse diferente? En brownfield: ¿qué pasos cambian, cuáles se eliminan, cuáles se agregan?


**Paso 6: Elicitación — Requerimientos no funcionales en lenguaje de negocio**

Sin tecnicismos. El agente pregunta en términos que el PO puede responder: ¿cuánto tiempo puede tolerar el usuario esperando? ¿qué tan grave es si esto deja de funcionar por una hora? ¿qué información sensible maneja? ¿quién puede ver qué? El Kuby PRD Agent convertirá estas respuestas en métricas técnicas con umbrales numéricos en la siguiente fase.


**Paso 7: Evaluación INVEST y descomposición si es necesario**

El agente evalúa si la feature puede implementarse en un sprint (criterio Small de INVEST). Si es demasiado grande, aplica el patrón de splitting más adecuado: por pasos del flujo, por reglas de negocio, por actor, por variaciones de datos, simple→complejo, por operaciones CRUD, o como último recurso un Spike de investigación.


**Paso 8: Criterios de aceptación en Gherkin**

Para cada HU, el agente construye los criterios de aceptación junto con el PO usando el formato Dado/Cuando/Entonces. Mínimo necesario: un escenario del flujo exitoso, un escenario de error relevante, y un escenario de regla de negocio si aplica. En brownfield: obligatorio un escenario de regresión que verifica que el comportamiento existente no cambia.


**Paso 9: Validación final y resolución de conflictos**

El agente resume todo lo elicitado. El PO confirma. Si el agente detectó contradicciones entre requerimientos durante la elicitación, las señala explícitamente aquí y facilita la resolución antes de documentar. Un PRD con contradicciones internas produce código con comportamiento indefinido.


**⏸ Aprobación conjunta PO + Líder Técnico**

El LT valida que las HUs generadas son técnicamente viables y están alineadas con la arquitectura existente. Sin esta aprobación, las HUs no avanzan al Kuby PRD Agent.


## 4.4 El artefacto: qué es una Historia de Usuario bien formada


  HU — Historia de UsuarioCapa 0
  Expresión estrictamente funcional de una necesidad de negocio. Describe qué se necesita y por qué — nunca cómo implementarlo. Una HU que menciona endpoints, bases de datos o tecnologías específicas no es una HU: es un PRD a medias que confunde las responsabilidades del negocio y el equipo técnico.


      Para entrar (DoR) — Definition of Ready


        - Idea de negocio con contexto y objetivo claros

        - Stakeholder identificado y disponible para preguntas

        - Expresada en lenguaje de negocio, sin detalles de implementación

        - KPI o métrica de éxito preliminar identificada





      Para salir (DoD) — Definition of Done


        - Formato estándar: Como [rol], quiero [acción], para [beneficio]

        - Contexto y motivación documentados

        - Alcance in/out acordado con el LT

        - Reglas de negocio identificadas en lenguaje de negocio

        - Mínimo 3 criterios de aceptación Gherkin

        - Brownfield: criterio de regresión incluido

        - KPI o métrica de éxito definida

        - Cumple los 6 criterios INVEST

        - Aprobada conjuntamente por PO y LT

        - Versionada en el repositorio






    **Redacta:** PO con Kuby HU Agent
    **Aprueba:** PO + Líder Técnico



> **Los estándares detrás del proceso**
>
> IREB CPRE v2.2.0 define tres criterios para cada requerimiento: Certeza (hay evidencia de que es correcto), Completitud (cubre lo necesario sin vacíos) y Acuerdo (las personas relevantes están alineadas). Ningún requerimiento se documenta si no cumple los tres.INVEST (Bill Wake, 2003) define que cada HU debe ser Independiente, Negociable, Valiosa, Estimable, Pequeña y Testeable. Si una HU no cumple cualquiera de estos criterios, se ajusta o se divide antes de avanzar.Story Splitting Patterns (Humanizing Work / PMI) provee los patrones probados de descomposición: por pasos del flujo, por reglas de negocio, por actor, por variaciones de datos, simple→complejo, CRUD. Cada patrón existe porque hay un tipo específico de complejidad que resuelve.


---

# Capítulo 05 — Capa 1 — Del PRD técnico al DSR


Con las HUs aprobadas en el repositorio, el Lead Orchestrator asume el control. Las HUs describen qué necesita el negocio — en lenguaje de negocio. Ahora hay que convertir eso en algo que un agente de software pueda implementar sin adivinar: un **Product Requirements Document técnico** que especifica exactamente qué debe hacer el sistema, cómo debe comportarse cuando algo falla, con qué otros sistemas debe integrarse, y qué estándares de calidad debe cumplir.


Este es el momento donde el conocimiento técnico del LO sobre el sistema existente entra al proceso. El PO no sabe de endpoints ni de modelos de datos — y no tiene por qué saberlo. El LO aporta ese contexto para completar el cuadro.


## 5.1 Kuby PRD Agent: el flujo paso a paso


*Capa 1 — Flujo con Kuby PRD Agent*

```mermaid
sequenceDiagram
    actor LO as Lead Orchestrator
    participant K as Kuby PRD Agent
    actor ARQ as Arquitecto
    actor PO as PO
    participant R as Repositorio del proyecto

    LO->>K: HUs aprobadas + contexto técnico del sistema
    Note over K: FASE 0: Lee HUs y diagnostica
    K->>LO: Propuesta de agrupación HUs → PRDs con justificación
    Note over LO,K: ⏸ LO aprueba la estrategia de agrupación
    Note over K: FASE 1: Recopila contexto técnico del sistema
    K->>LO: Solicita documentación del sistema existente
    LO->>K: Contratos API · modelo de datos · restricciones · ADRs previos
    Note over K: FASES 2-4: Enriquecimiento técnico
    K->>LO: Traduce requerimientos a lenguaje técnico
    LO->>K: Valida cada traducción
    Note over K: PRD generado
    K->>LO: PRD completo para revisión
    LO->>ARQ: PRD para revisión arquitectónica
    ARQ->>LO: ADRs · NFRs · validación técnica
    Note over LO,K: ⏸ LO aprueba el PRD
    K->>R: Carga PRD en botsquad/changes/active/feature/prd.md
    K->>LO: "Listo. Ejecuta /spectra.spec para iniciar Capa 2"
```


### Las fases del agente


**Paso 0: Diagnóstico y propuesta de agrupación**

El agente lee todas las HUs aprobadas y propone cuántos PRDs generar con justificación técnica concreta. La regla: si el 70% o más de los requerimientos son compartidos entre HUs y usan los mismos contratos de interfaz → un PRD agrupado. Si los dominios funcionales son distintos o los contratos son independientes → PRDs separados. El LO aprueba la estrategia de agrupación antes de que el agente genere un solo PRD.


**Paso 1: Recopilación del contexto técnico del sistema existente**

El agente pregunta al LO por documentación disponible: contratos OpenAPI, descripción de microservicios, modelo de datos relevante, ADRs previos, restricciones de arquitectura corporativas. Si no hay documentación formal, trabaja con la descripción verbal del LO. Los vacíos se documentan como pendientes explícitos con responsable y plazo — no bloquean el inicio, pero deben resolverse antes del DAR.


**Paso 2: Traducción técnica de los requerimientos funcionales**

Para cada requerimiento funcional de las HUs, el agente propone cómo se expresa en lenguaje técnico: qué servicio consulta, qué endpoint toca, qué validación ejecuta, qué evento emite. El LO valida cada traducción antes de que el agente continúe.


**Paso 3: Definición de interfaces y contratos**

Para cada integración: qué endpoint expone o consume, payload de entrada, respuestas en caso exitoso y casos de error, timeouts y circuit breakers si aplican. Este nivel de detalle es lo que permite a Spectra generar contratos OpenAPI sin suposiciones.


**Paso 4: NFRs con valores técnicos medibles**

Las expectativas de negocio de las HUs se convierten en métricas concretas: p95 < Xms, uptime ≥ X%, TPS esperados, estándares de seguridad (OAuth 2.0, JWT, encriptación en tránsito y reposo), estándares de observabilidad del equipo. Sin "rápido" ni "adecuado" — solo números verificables.


**⏸ Aprobación del LO — un PRD a la vez**

El agente presenta el PRD completo al LO. El LO lo revisa y aprueba. El Arquitecto de Solución lo revisa en paralelo para validar que las decisiones técnicas son coherentes con la arquitectura de la organización. El siguiente PRD no se genera hasta que el anterior esté aprobado.


## 5.2 Los artefactos de Capa 1


  PRD — Product Requirements DocumentCapa 1
  El contrato técnico del proyecto. Donde la HU expresa la necesidad en lenguaje de negocio, el PRD la traduce a requerimientos funcionales verificables, NFRs medibles, contratos de interfaz y restricciones técnicas. Debe ser interpretable por Spectra sin consultar a nadie.


      Para entrar (DoR)


        - HUs aprobadas por PO y LT en el repositorio

        - LO disponible con contexto técnico del sistema

        - Lineamientos técnicos del LT recibidos





      Para salir (DoD)


        - Trazabilidad explícita a cada HU de origen

        - FR numerados: "El sistema DEBE…" (obligatorio) o "DEBERÍA…" (deseable)

        - NFRs con umbrales numéricos: ms, %, TPS

        - Contratos de interfaz: endpoints, payloads, errores

        - Criterios de aceptación técnicos en Gherkin

        - Brownfield: criterio de regresión técnico incluido

        - Restricciones de arquitectura documentadas

        - Pendientes con responsable y plazo si los hay

        - Aprobado por el LO · Revisado por el Arquitecto

        - Cargado en el repositorio del proyecto






    **Redacta:** Lead Orchestrator + Kuby PRD Agent
    **Aprueba:** Lead Orchestrator
    **Revisa:** Arquitecto de Solución



  Prompt de ConstituciónCapa 1 — Crítico
  Plantilla base de principios técnicos que Spectra refinará en Capa 2 para producir la constitution.md del proyecto. Es la puerta de enlace entre la especificación funcional y la implementación técnica: define el stack, los patrones, los estándares de seguridad y los NFRs transversales que todos los agentes deben respetar.


      Para entrar (DoR)


        - Tipo de proyecto identificado (microservicio, worker, SPA, etc.)

        - Plantilla base seleccionada del gobierno central

        - Arquitecto de Solución disponible

        - NFRs transversales conocidos





      Para salir (DoD)


        - Stack tecnológico con versiones exactas

        - Patrones obligatorios y prohibidos declarados

        - Estándares de seguridad mínimos incluidos

        - NFRs transversales incorporados

        - Cada regla es falsable y verificable

        - Aprobado por el Arquitecto de Solución






    **Redacta:** Lead Orchestrator + Arquitecto
    **Aprueba:** Arquitecto de Solución



  ADR — Architecture Decision RecordCapa 1
  Registro formal e inmutable de decisiones de arquitectura de alto nivel. Su propósito no es solo documentar qué se decidió — es documentar por qué se decidió eso y qué alternativas se consideraron. Si la decisión cambia en el futuro, se crea un nuevo ADR que referencia al anterior. No se edita el existente.


      Para entrar (DoR)


        - PRD con contexto técnico suficiente

        - Restricciones de arquitectura organizacional conocidas

        - Al menos dos alternativas identificadas





      Para salir (DoD)


        - Contexto y problema documentados

        - Mínimo dos alternativas con pros/contras

        - Decisión con justificación técnica y de negocio

        - Consecuencias y riesgos documentados

        - Aprobado por Arquitecto + Lead Orchestrator






    **Redacta:** Arquitecto de Solución
    **Aprueba:** Arquitecto + Lead Orchestrator



  NFRs — Requisitos No FuncionalesCapa 1
  Los requisitos que determinan si el sistema es seguro, confiable, rápido y observable. Sin ellos, el agente implementará la funcionalidad correctamente pero el sistema puede fallar en producción por razones que nunca se especificaron: demasiado lento bajo carga, sin los logs necesarios para depurar un problema, con vulnerabilidades de seguridad que nadie definió cómo evitar.


      Para entrar (DoR)


        - PRD aprobado con contexto funcional completo

        - NFRs transversales del gobierno central identificados





      Para salir (DoD)


        - SLAs medibles: p95, p99, disponibilidad %

        - Todos los umbrales con valores numéricos concretos

        - Requisitos de seguridad y compliance declarados

        - Sin duplicar los NFRs del gobierno central

        - Aprobados por Arquitecto y PO






    **Redacta:** Arquitecto + PO
    **Aprueba:** Arquitecto de Solución



## 5.3 El hito DSR — la puerta antes del editor



    DSR — Definition of Spec Ready
    El editor no se abre hasta que este hito está aprobado. No hay excepciones operativas.





      ✓ Checklist de verificación


        - HU aprobada por PO y LT · versionada en repositorio

        - PRD técnico aprobado por LO · cargado en repo del proyecto

        - Prompt de Constitución aprobado por el Arquitecto

        - ADRs de alto nivel documentados y aprobados

        - NFRs con umbrales numéricos documentados

        - Mínimo 3 criterios de aceptación por HU

        - Arquetipo y plantilla base confirmados

        - Todos los artefactos versionados en el repositorio





      ✗ Si no se cumple


        - El LO no puede abrir el editor bajo ninguna circunstancia

        - El artefacto fallido se devuelve a su responsable con el criterio específico no cumplido

        - El DSR no se re-verifica hasta que todos los ítems estén en verde

        - No existe excepción operativa ni autorización temporal





  **Verifica:** Lead Orchestrator · **Aprobación:** PO (PRD) + Arquitecto (Constitución)


> **El estándar detrás del PRD: ISO/IEC/IEEE 29148:2018**
>
> El Kuby PRD Agent estructura cada PRD según el estándar internacional de ingeniería de requerimientos de software. Este estándar define ocho propiedades que debe cumplir cualquier requerimiento de calidad: Correcto · No ambiguo · Completo · Consistente · Verificable · Modificable · Trazable · Priorizado. Si un requerimiento no cumple alguna de estas propiedades, el agente lo identifica y el LO lo corrige antes de aprobar el PRD.


---

# Capítulo 06 — Capa 2 — BotSquad Spectra: del PRD al código


Con el DSR aprobado y el PRD cargado en el repositorio del proyecto, el Lead Orchestrator abre el editor. Aquí empieza la Capa 2 — y aquí entra **BotSquad Spectra**.


Spectra es el framework de desarrollo con agentes IA que vive en el IDE. No es un bot al que le haces preguntas ni un autocomplete avanzado. Es un sistema de trabajo estructurado con un orquestador que coordina agentes especializados, cada uno con una responsabilidad concreta, que trabajan en secuencia bajo la supervisión continua del Lead Orchestrator.


## 6.1 Qué es Spectra y qué no es


**✅ Lo que Spectra es**
- Un framework de trabajo con agentes especializados en el IDE
- Un sistema que convierte el PRD en código verificado, tarea por tarea
- Una implementación técnica de la metodología BotSquad SDD
- Agnóstico al IDE: Claude Code, Cursor, VSCode, OpenCode
- Un guardián de la calidad que verifica cada artefacto antes de avanzar

**❌ Lo que Spectra no es**
- Un generador de código automático sin supervisión humana
- Un reemplazo del Lead Orchestrator — el LO aprueba todo
- Un reemplazo del pipeline de CI/CD (Sonar sigue siendo el guardián de calidad)
- Una herramienta que toma decisiones de arquitectura sola
- Un sistema que funciona sin los artefactos de Capa 0 y 1


> **Estado actual — GitHub SpecKit como implementación interim**
>
> BotSquad Spectra está en construcción activa. Mientras esté disponible, el equipo usa GitHub SpecKit como implementación de referencia. SpecKit soporta Claude Code, Cursor, VSCode con GitHub Copilot y OpenCode. Los manuales operativos disponibles cubren la instalación y uso paso a paso con cada IDE. El modelo de artefactos y los hitos son idénticos — cuando Spectra esté listo, el framework no cambia, solo mejora la herramienta que lo ejecuta.


## 6.2 El gobierno central: por qué los estándares viven en un solo lugar


Uno de los problemas más costosos en los frameworks de desarrollo con IA es la dispersión de estándares. Cada proyecto tiene su propia versión de las reglas técnicas, y cuando cambia una política de seguridad o se actualiza el stack aprobado, alguien tiene que actualizar decenas de proyectos manualmente — o peor, no actualiza ninguno.


BotSquad resuelve esto con un **gobierno central**: un repositorio corporativo que contiene los estándares técnicos compartidos por todos los proyectos. Spectra lo consulta al inicio de cada sesión vía MCP — nunca copia los archivos localmente. Cuando el gobierno se actualiza, todos los proyectos reciben los cambios en la próxima sesión sin reinstalar nada.


*Arquitectura: gobierno central → proyecto → agentes*

```mermaid
flowchart LR
    subgraph GOB["🏛️ GOBIERNO CENTRAL"]
        G1["constitution-base.md\nPrincipios no negociables"]
        G2["approved-versions.json\nStack con versiones"]
        G3["archetypes/\nPlantillas por tipo de proyecto"]
        G4["skills/\nConocimiento corporativo"]
        G5["SpectraKnowledge.db\nMemoria institucional v1.1"]
    end

    subgraph PROJ["📁 PROYECTO"]
        P1[".spectra/orchestrator.md\nCoordin a, nunca ejecuta"]
        P2[".spectra/agents/\nSub-agentes activos"]
        P3["spectra/constitution.md\nHereda gobierno + extensión local"]
        P4["spectra/system-spec.md\nEstado actual del sistema"]
        P5["spectra/changes/active/feature/\nprd.md · spec.md · plan.md · tasks.md"]
    end

    GOB -->|"MCP — consultado,\nnunca copiado"| P1
    P1 --> P2
    GOB -.->|"hereda y extiende"| P3
```


Los mínimos que el gobierno debe tener para que Spectra funcione en el primer proyecto:


| Archivo | Contenido mínimo para arrancar | Estado |
|---|---|---|
| constitution-base.md | Principios no negociables: pruebas unitarias obligatorias, contratos antes de implementar, sin secrets en código, código mantenible sin IA | Definido |
| approved-versions.json | Empieza vacío — cada proyecto declara sus versiones en su constitution.md local hasta que el gobierno las consolide | Vacío inicial |
| archetypes/ | Empieza vacío — si el proyecto tiene sus propios arquetipos, Spectra los respeta | Vacío inicial |
| skills/ | Empieza vacío — Context7 cubre librerías externas mientras el gobierno construye skills propios | Vacío inicial |
| SpectraKnowledge.db | Memoria institucional SQLite — disponible en v1.1 | v1.1 |


## 6.3 Los sub-agentes — uno por uno


Spectra tiene agentes especializados para cada parte del ciclo de construcción. Cada agente tiene exactamente una responsabilidad. Ninguno hace más de lo que le corresponde. Y el orquestador — que nunca ejecuta trabajo directamente — coordina la secuencia, carga el contexto necesario para cada agente, recibe sus resultados y espera la aprobación del LO antes de continuar.


### Agentes del MVP v1 — disponibles desde el inicio


**Spec Writer Agent** (MVP v1)



    Leeprd.md · constitution.md · system-spec.md


    Generaspec.md — el PRD convertido en especificación técnica detallada, con casos de borde y escenarios de error que el PRD no detalla pero la implementación necesita manejar


    ApruebaLead Orchestrator





**Architect Agent** (MVP v1)



    Leespec.md · constitution.md · approved-versions.json · skills en jerarquía: proyecto → gobierno → Context7


    Generaplan.md — arquitectura técnica detallada con componentes, modelo de datos, estructura de archivos, estrategia de pruebas + contratos de interfaz (OpenAPI, AsyncAPI, etc.)


    ApruebaLead Orchestrator + Arquitecto de Solución





**Task Planner Agent** (MVP v1)



    Leeplan.md · constitution.md


    Generatasks.md — lista de tareas atómicas, independientes y completables en 30 a 90 minutos, cada una con criterio de verificación explícito. Si una tarea no cabe en ese rango, se subdivide sin excepciones.


    ApruebaLead Orchestrator





**Implementer Agent** (MVP v1)



    Leetarea activa de tasks.md · constitution.md · plan.md · skills relevantes del proyecto y del gobierno


    GeneraCódigo de una sola tarea a la vez. Simple · no más líneas de las necesarias · mantenible por un humano sin necesitar el agente · evolucionable sin reescrituras completas


    ApruebaLead Orchestrator — tarea por tarea, antes de pasar a la siguiente





**Verifier Agent** (MVP v1)



    LeeCódigo generado por el Implementer · spec.md · constitution.md


    GeneraReporte de conformidad — verifica que el código generado corresponde a lo que la spec pidió y cumple las reglas de la constitución. Señala desviaciones antes de que el LO revise.


    Cuándo correAutomáticamente después de cada tarea del Implementer, antes de presentar el resultado al LO





**Archiver Agent** (MVP v1)



    LeeEl feature activo completo — todos sus artefactos


    GeneraMueve el change de `active/` a `archive/` y actualiza system-spec.md con el nuevo estado del sistema después del feature cerrado


    Cuándo correAl cierre del DoD, después de la aprobación del PO en staging





### Agentes del v2 — diseñados, disponibles en la siguiente versión


**Deploy Agent** (v2)



    Leeevidence/ · tasks.md completadas · DoD aprobado


    Genera**Greenfield:** genera la configuración del pipeline para el proyecto. **Brownfield:** conecta al pipeline existente del proyecto. LO aprueba antes de ejecutar.


    En v1 (stub)"DoD aprobado. Ejecuta tu pipeline manualmente. Deploy Agent disponible en v2."





**Security Agent** (v2)



    PropósitoAnálisis de seguridad diferencial sobre lo que el pipeline existente (Sonar) no cubre


    Por qué es v2En v1 el pipeline con Sonar ya es el guardián de calidad de seguridad. Crear un Security Agent propio que duplique esa función solo consumiría tokens sin agregar valor real.


    En v1/spectra.evidence verifica que Sonar fue ejecutado. No lo reemplaza.





## 6.4 Los comandos del ciclo completo


Spectra opera a través de comandos que el LO invoca en su IDE. Cada comando activa el agente correspondiente, que lee el contexto necesario, genera su artefacto, y espera la aprobación antes de que el siguiente comando pueda ejecutarse.


*Flujo de comandos Spectra — de principio a fin*

```mermaid
flowchart LR
    PRD(["prd.md\ndesde Kuby"])
    PRD --> INIT["/spectra.init\nconstitution.md"]
    INIT --> SPEC["/spectra.spec\nspec.md"]
    SPEC --> DSR["/spectra.dsr\nFidelidad PRD→spec"]
    DSR --> PLAN["/spectra.plan\nplan.md + contratos"]
    PLAN --> DAR{"/spectra.dar\nConsistencia"}
    DAR --> TASKS["/spectra.tasks\ntasks.md"]
    TASKS --> IMPL["/spectra.implement\nCódigo tarea x tarea"]
    IMPL --> EVI["/spectra.evidence\nCobertura + Sonar"]
    EVI --> DOD["/spectra.dod\nPO aprueba en staging"]
    DOD --> DEPLOY["/spectra.deploy\nv1: stub · v2: activo"]

    style DAR fill:#FEF3C7,stroke:#D97706
```


#### `/spectra.init` — Inicio del proyecto

El primer comando de cualquier proyecto. Detecta automáticamente si es greenfield o brownfield y toma caminos diferentes.

Greenfield: consulta el gobierno central, el LO elige el arquetipo, genera constitution.md y system-spec.md vacío.

Brownfield: el Architect Agent lee el repositorio existente (versiones reales de dependencias, patrones implícitos en el código, contratos vigentes), cruza lo encontrado contra el gobierno central, y documenta explícitamente las tensiones detectadas. El LO y el Arquitecto resuelven cada tensión antes de que el agente genere la constitution.md. El objetivo es garantizar que BotSquad no rompe lo que ya funciona.

> ⏸ **⏸ LO aprueba constitution.md antes de ejecutar cualquier otro comando**


#### `/spectra.spec` — Especificación técnica

El Spec Writer Agent convierte el PRD en una especificación técnica detallada. Agrega los casos de borde y escenarios de error que el PRD esbozó pero no desarrolló completamente. Sin esta especificación, el Implementer Agent no tiene los detalles que necesita para manejar correctamente los casos excepcionales.

> ⏸ **⏸ LO aprueba spec.md**


#### `/spectra.dsr` — Verificación de fidelidad PRD → spec

Verifica que la traducción del PRD a spec fue fiel. No valida el PRD — Kuby ya lo garantizó. Verifica que lo que el Spec Writer Agent interpretó corresponde exactamente a lo que el PRD dice.

Revisa: ¿cada criterio de aceptación del PRD tiene correspondencia en la spec? ¿La spec introdujo supuestos que el PRD no menciona? ¿Los NFRs del PRD están reflejados con valores concretos? Si hay brechas, el Spec Writer las corrige antes de avanzar.

> ⏸ **⏸ LO aprueba — único punto de entrada al plan**


#### `/spectra.plan` — Plan técnico y contratos de interfaz

El Architect Agent diseña la solución técnica: componentes, modelo de datos, estructura de archivos, estrategia de pruebas y contratos de interfaz. Resuelve los skills en jerarquía de prioridad: skills del proyecto primero, luego los del gobierno corporativo, luego Context7 para librerías externas.

Los contratos de interfaz se definen aquí, antes de implementar. Esto permite que los equipos que consumen el servicio trabajen con mocks desde el inicio, sin esperar a que la implementación esté lista.

> ⏸ **⏸ LO + Arquitecto de Solución aprueban plan.md**


#### `/spectra.dar` — Análisis de consistencia — puerta antes de implementar

Verifica que todos los artefactos son coherentes entre sí: spec con plan, plan con constitution.md, plan con el estado actual del sistema en brownfield. Si hay inconsistencias, el proceso se detiene y se corrige en el artefacto fuente — nunca directamente en el código.

En brownfield: verifica especialmente que ningún artefacto contradice las restricciones del sistema heredado que se documentaron en el init.

> ⏸ **⏸ Pasa limpio o bloquea con artefacto y razón específica**


#### `/spectra.tasks` — Planificación de tareas

El Task Planner Agent divide el plan en tareas concretas. Cada tarea debe ser atómica (hace una sola cosa), independiente (no depende de otra tarea ejecutándose en paralelo) y completable en 30 a 90 minutos. Si no cabe en ese rango, se subdivide. Esta regla no tiene excepciones porque su propósito es mantener las sesiones del agente focalizadas y los resultados verificables.

> ⏸ **⏸ LO aprueba tasks.md**


#### `/spectra.implement` — Implementación — una tarea a la vez

El Implementer Agent lee la constitución y los skills relevantes antes de escribir una sola línea. Implementa únicamente la tarea activa. Inmediatamente después, el Verifier Agent corre automáticamente y verifica que el código corresponde a la spec y cumple la constitución. Si detecta una desviación, la señala antes de que el LO lo revise.

Principios del código generado: Simple · No más líneas de las necesarias · Cualquier senior del equipo puede entenderlo y modificarlo sin el agente · Puede crecer cuando el negocio lo requiera sin reescrituras completas.

> ⏸ **⏸ LO aprueba cada tarea individualmente antes de pasar a la siguiente**


#### `/spectra.evidence` — Evidencia de calidad

Verifica — no ejecuta análisis propios en v1:

✓ Pruebas unitarias escritas y en verde · ✓ Cobertura sobre el umbral definido en constitution.md · ✓ Confirma que el análisis de Sonar fue ejecutado en el pipeline (no lo reemplaza — Sonar es el guardián de calidad de código)

> ⏸ **⏸ LO confirma antes de /spectra.dod**


#### `/spectra.dod` — Cierre del feature

Checklist final — todos los ítems deben estar en verde: tareas completadas · pruebas en verde · cobertura sobre umbral · Sonar ejecutado · contratos validados contra implementación real · documentación actualizada (README, changelog, diagramas) · ADRs actualizados si hubo nuevas decisiones de arquitectura.

Al aprobarse, el Archiver Agent cierra el feature: mueve todos los artefactos de active/ a archive/ y actualiza system-spec.md con el nuevo estado del sistema.

> ⏸ **⏸ PO valida en staging que los criterios de aceptación del PRD original se cumplen**


#### `/spectra.deploy` — Despliegue

v1 (stub): "DoD aprobado. Ejecuta tu pipeline manualmente. Deploy Agent disponible en v2."

v2 (activo): Greenfield: genera la configuración del pipeline para el proyecto. Brownfield: conecta con el pipeline existente. El LO aprueba la configuración antes de ejecutar. Registra el resultado en SpectraKnowledge.

Los agentes no ejecutan ninguna tarea de implementación antes de este hito. Sin excepción.

La entrega no va a producción hasta que el PO aprueba este hito en staging. Sin excepción.


---

# Capítulo 07 — Fast Lane — Cuando el ciclo completo es demasiado

En la operación cotidiana de cualquier equipo de desarrollo aparecen cambios que no justifican el ciclo SDD completo: un fix de bug puntual, un ajuste de validación, una corrección de texto en una respuesta de API. Obligar al equipo a usar el proceso completo para cada uno de esos cambios generaría tanto desgaste que tarde o temprano alguien empezaría a saltarse el proceso completo para todo — usando los cambios pequeños como excusa.

El Fast Lane existe para evitar ese escenario. Su lógica es simple: si vamos a tener un canal informal para cambios pequeños de todas formas, más vale formalizarlo, ponerle límites y trazabilidad. La diferencia entre Fast Lane y "sin metodología" es exactamente eso: la autorización explícita del Lead Orchestrator y el registro del cambio en el repositorio.


## 7.1 Quién autoriza y por qué no puede ser el propio desarrollador

El Fast Lane lo autoriza el Lead Orchestrator — no quien propone el cambio. Este principio no es negociable. Si el desarrollador decide solo que "esto es un cambio pequeño", el Fast Lane se convierte en la puerta de escape del proceso completo. En ausencia del Lead Orchestrator, el cambio espera o entra al flujo completo. No existe autorización delegada para el Fast Lane.


## 7.2 Los 5 criterios de elegibilidad — todos obligatorios

Un cambio califica para Fast Lane solo si cumple los cinco criterios siguientes. Todos. Sin excepción. Si hay incertidumbre sobre cualquiera de ellos, el cambio va al ciclo completo — la ambigüedad no justifica Fast Lane.


---

# Capítulo 08 — Gobernanza y RACI

```mermaid
flowchart LR
    A(["💡 Idea"]) --> HU
    subgraph C0["CAPA 0"]
        HU["HU\nPO + Kuby"] --> C0DOD{"DoD HU"}
        C0DOD --> PRD["PRD\nLO + Kuby"]
        PRD --> C1DOD{"DoD PRD"}
    end
    C1DOD --> DSR{{"⛩ DSR"}}
    subgraph C2["CAPA 2 — Spectra"]
        DSR --> CON["constitution.md"]
        CON --> SPEC["spec.md"]
        SPEC --> DSR2["/spectra.dsr"]
        DSR2 --> PLAN["plan.md"]
        PLAN --> DAR{{"⛩ DAR"}}
        DAR --> TASKS["tasks.md"]
        TASKS --> IMPL["Código × tarea"]
        IMPL --> EVI["Evidencias"]
    end
    EVI --> DOD{{"⛩ DoD"}}
    DOD --> PROD(["🚀 Producción"])
```

## 8.1 RACI por artefacto

| Artefacto | Responsable (R) | Aprobador (A) | Consultado (C) | Informado (I) |
|---|---|---|---|---|
| HU | PO + Kuby HU Agent | PO + Líder Técnico | Lead Orchestrator | Scrum Master |
| PRD técnico | LO + Kuby PRD Agent | Lead Orchestrator | QA, Arquitecto | PO, Scrum Master |
| Prompt Constitución | LO + Arquitecto | Arquitecto Solución | Arq. Empresarial | Scrum Master |
| ADRs | Arquitecto Solución | Arq. + Lead Orch. | Arq. Empresarial | QA, SM |
| NFRs | Arquitecto + PO | Arquitecto Solución | QA, Lead Orch. | Scrum Master |
| constitution.md | Spectra + Lead Orch. | Arquitecto Solución | Arq. Empresarial | Scrum Master |
| spec.md | Spec Writer + LO | Lead Orchestrator | PO, QA | Scrum Master |
| plan.md + contratos | Architect Agent + LO | Arquitecto + LO | QA | Scrum Master |
| tasks.md | Task Planner + LO | Lead Orchestrator | — | Scrum Master |
| Código + pruebas | Implementer + Verifier | Lead Orchestrator | QA | Scrum Master |
| Evidencias calidad | /spectra.evidence | Lead Orchestrator | Arquitecto, QA | Scrum Master |
| change.md (Fast Lane) | Lead Orchestrator | Lead Orchestrator | — | Scrum Master |


---

# Capítulo 09 — Adopción: cómo empieza un equipo con BotSquad

Adoptar BotSquad no requiere una transformación organizacional de 12 meses ni reemplazar todas las herramientas del equipo de un día para otro. Requiere un piloto bien elegido, métricas claras desde el día uno, y la disciplina de medir el retrabajo evitado.


## 9.1 El piloto recomendado

El primer proyecto con BotSquad no debería ser el más crítico ni el más complejo. Debería ser uno que cumpla estas características:


## 9.2 Desafíos predecibles y cómo manejarlos

### La Spec se percibe como burocracia

El antídoto es el piloto. Mide el retrabajo evitado — cuántas horas se invirtieron después del deploy en corregir cosas que podrían haberse definido antes. Ese número, compartido en la primera retrospectiva, vale más que cualquier argumento teórico sobre metodología.


### El Fast Lane se convierte en la ruta por defecto

El límite de 3 concurrentes y la revisión retrospectiva del backlog son los mecanismos de control. Si el equipo usa Fast Lane más que el ciclo completo en un área del sistema, hay un problema de planificación — no de metodología.


### Sistemas brownfield sin documentación

El Kuby PRD Agent y el /spectra.init brownfield trabajan con lo que el LO puede describir verbalmente. Los vacíos se documentan como pendientes con responsable y plazo — no bloquean el inicio de Spectra, pero deben resolverse antes del DAR. Un PRD honesto con pendientes explícitos es más útil que uno que oculta los vacíos.


## 9.3 La implementación interim: GitHub SpecKit

Mientras Kuby y Spectra están en construcción, el equipo puede comenzar hoy con GitHub SpecKit. SpecKit soporta Claude Code, Cursor, VSCode con GitHub Copilot y OpenCode. Los manuales operativos disponibles cubren la instalación y el uso paso a paso.


---

# Capítulo 10 — BotSquad en el contexto de la industria

BotSquad no surgió en el vacío. La industria SDD tiene referentes activos: GitHub SpecKit, OpenSpec, Amazon Kiro, BMAD Method y Tessl. Posicionarse frente a ellos no es un ejercicio de competencia — es honestidad metodológica sobre qué tenemos, dónde estamos al mismo nivel, y dónde tenemos brechas que el roadmap aborda.


## 10.2 Evaluación comparativa

BotSquad opera deliberadamente en Level 2 — Spec-Anchored. El L3 es una aspiración de largo plazo válida, pero no el objetivo inmediato. La madurez operativa, el control humano en cada paso y la mantenibilidad del código sin IA son más valiosos hoy que la automatización total.


---

# Capítulo 11 — Plan de evolución

BotSquad es un producto vivo. Lo que existe hoy es la mejor versión disponible con la información y la experiencia actuales. El roadmap no es una lista de promesas — es un plan de trabajo con criterios de priorización explícitos.


## 11.2 Roadmap

**[Hoy] BotSquad Framework v1.2 + GitHub SpecKit**

Metodología completa operativa. Manuales para Claude Code, Cursor y VSCode disponibles. Equipos pueden empezar el ciclo completo hoy.


**[Corto plazo] Kuby v1 + BotSquad Spectra MVP**

HU Agent y PRD Agent operativos. Spectra con los 7 sub-agentes del MVP, gobierno vía MCP, 4 IDEs. Reemplaza GitHub SpecKit como implementación de referencia.


**[Corto plazo] Spectra v1.1 — SpectraKnowledge activa**

Memoria institucional SQLite funcionando. DAR como comando formal. /spectra.status, /spectra.continue y /spectra.learn disponibles.


**[Mediano plazo] MVP Métricas de adopción**

Dashboard con KPIs de adopción: velocidad de ciclo, tasa de retrabajo, cobertura de specs, Fast Lane ratio, DSR a primera. Modelo de ROI basado en datos reales del equipo.


**[Mediano plazo] MVP Modelo de madurez + Spectra v2**

Diagnóstico de nivel L0→L3 con criterios de avance. Deploy Agent activo. Security Agent diferencial. Gobierno con skills propios y arquetipos consolidados.


**[Largo plazo] Spectra v3 — Spec-as-Source (L3)**

El equipo edita solo specs. El código es output generado. Requiere madurez Level 2 consolidada con al menos 6 meses de historia real en producción y SpectraKnowledge activa.

BotSquad Framework SDD v1.2 · Abril 2026 · Documento de producto

---

# Capítulo 12 — Glosario y referencias

## 12.1 Glosario

| Término | Definición |
|---|---|
| **HU** | Historia de Usuario. Expresión estrictamente funcional de una necesidad de negocio. Nunca contiene decisiones técnicas. |
| **PRD** | Product Requirements Document. Traduce técnicamente una o varias HUs con FR verificables, NFRs medibles y contratos de interfaz. |
| **Spec** | Conjunto completo de artefactos versionados que constituye la fuente única de verdad para el equipo y los agentes IA. |
| **constitution.md** | Contrato técnico persistente del proyecto. Define qué está permitido, qué está prohibido y qué estándares son no negociables. |
| **ADR** | Architecture Decision Record. Registro formal e inmutable de una decisión de arquitectura. Nunca se edita — si cambia, se crea uno nuevo. |
| **NFR** | Non-Functional Requirement. Requisitos de seguridad, rendimiento, disponibilidad, escalabilidad u observabilidad con umbrales numéricos. |
| **DSR** | Definition of Spec Ready. Hito que certifica que todos los artefactos de Capa 0/1 están completos. El editor no se abre sin este hito. |
| **DAR** | Definition of Agent Ready. Hito que certifica que constitution.md está aprobada y el análisis de consistencia pasó limpio. |
| **DoD** | Definition of Done. Hito final que confirma que la entrega cumple todos los criterios. El PO lo aprueba en staging. |
| **Lead Orchestrator** | Desarrollador senior que coordina el ciclo completo, opera Spectra y garantiza todos los quality gates. |
| **Kuby** | Herramienta conversacional de BotSquad: HU Agent (con el PO) y PRD Agent (con el LO). En construcción. |
| **BotSquad Spectra** | Framework de desarrollo con agentes IA en el IDE. Comandos /spectra.*. Agnóstico al IDE. En construcción — interim con GitHub SpecKit. |
| **SpectraKnowledge** | Memoria institucional SQLite de BotSquad. Principio engram. Centralizada en el gobierno. Disponible en v1.1. |
| **Gobierno central** | Repositorio con estándares técnicos compartidos por todos los proyectos. Consultado vía MCP — nunca copiado localmente. |
| **INVEST** | Criterios de calidad para HUs: Independent, Negotiable, Valuable, Estimable, Small, Testable. (Bill Wake, 2003) |
| **Fast Lane** | Modo ligero para cambios de bajo riesgo que no modifican contratos ni arquitectura. Requiere autorización explícita del LO. |
| **Vibe coding** | Antipatrón: código generado ad hoc sin especificación, estándares ni trazabilidad. El problema que BotSquad resuelve. |
| **Human in the Loop** | Principio operativo central: ningún artefacto avanza sin revisión y aprobación humana explícita. |
| **Spec-Anchored (L2)** | Nivel de madurez SDD donde la spec vive en el repositorio y evoluciona con el sistema. Nivel actual de BotSquad. |
| **Greenfield** | Proyecto nuevo sin sistema existente que condicione las decisiones de diseño. |
| **Brownfield** | Proyecto sobre un sistema existente. Los cambios son deltas — el sistema heredado es contexto, no problema. |

## 12.2 Referencias

- GitHub Spec Kit — implementación de referencia (MIT License): [github.com/github/spec-kit](https://github.com/github/spec-kit)
- IREB CPRE Requirements Elicitation Handbook v2.2.0 — Agosto 2025
- ISO/IEC/IEEE 29148:2018 — Systems and software engineering, Requirements engineering
- INVEST criteria — Bill Wake, Extreme Programming Explored, 2003
- Story Splitting Patterns — Humanizing Work / PMI Disciplined Agile
- Spec-Driven Development: From Code to Contract in the Age of AI Coding Assistants — arXiv 2602.00180, enero 2026
- Thoughtworks: Spec-Driven Development, diciembre 2025
- OpenAPI Specification: [swagger.io/specification](https://swagger.io/specification)
- OpenSpec — Fission AI: [github.com/fissionai/openspec](https://github.com/fissionai/openspec)
- BMAD Method: [github.com/bmadcode/bmad-method](https://github.com/bmadcode/bmad-method)


---

*BotSquad Framework SDD v1.2 · Abril 2026 · Documento de producto*
