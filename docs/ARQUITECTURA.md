# Arquitectura Técnica — EVA-NEXUS PRIME

**Autor:** Manuel Alejandro Ortega Blanco  
**Versión del sistema:** v35.1  
**Fecha:** Junio 2026

---

## Componentes Principales

### EvaEngine — Motor Central

El núcleo del sistema que inicializa y conecta todos los módulos:

```
EvaEngine
├── NexusOrchestrator     # Routing con NEXUS-GOV
├── ActionSafetyGate      # Clasificación de riesgo AEGIS
├── EVAMemoryCore         # Memoria persistente SQLite
├── ManuelModel           # Modelado dinámico del usuario
├── KnowledgeGraphEngine  # Grafo de relaciones
├── AgentManager          # Gestión de subagentes
├── AutonomyGovernor      # Control de acciones autónomas
├── EVAMesh               # Orquestación proactiva
├── EVAConfidence         # Sistema de recompensa/penalización
├── ContinuityEngine      # Resumen y digest de sesiones
└── RegressionSentinel    # Monitoreo de salud del sistema
```

---

## Sistema Multi-LLM

### Jerarquía de Fallback

```python
# Orden de preferencia (configurable via .env)
1. Groq API          → llama-3.3-70b-versatile (velocidad)
2. Gemini API        → gemini-3.5-flash (capacidad)
3. OpenRouter        → qwen/qwen3-14b:free (alternativa)
4. Cerebras          → inferencia ultrarrápida
5. RemoteWorker      → worker externo opcional
6. Ollama Local      → qwen3:1.7b (offline, fallback final)
```

### OpenAICompatibleBrain

Clase genérica que acepta cualquier endpoint compatible con OpenAI. Agregar un nuevo proveedor requiere solo:

```python
self.nuevo_provider = OpenAICompatibleBrain(
    "Nombre Provider",
    os.getenv("PROVIDER_API_KEY", ""),
    "https://api.provider.com/v1/chat/completions",
    ["modelo-principal", "modelo-fallback"],
    enabled=bool(os.getenv("PROVIDER_API_KEY")),
)
```

---

## Sistema de Memoria — EVAMemoryCore

### 6 Tipos de Memoria

| Tipo | Descripción | Uso |
|---|---|---|
| `episodic_memory` | Eventos y experiencias específicas | Historial de conversaciones |
| `semantic_memory` | Conocimiento factual | Información sobre el mundo |
| `procedural_memory` | Cómo hacer cosas | Lecciones aprendidas por feedback |
| `declarative_memory` | Hechos explícitos | Datos y definiciones |
| `identity_memory` | Quién es el usuario | Preferencias, proyectos, contexto |
| `working_memory` | Contexto de sesión actual | Buffer de conversación activa |

### Algoritmo de Recuperación Híbrido

```python
# hybrid_relevance_score combina:
# 1. Coincidencia exacta de tokens (+5 por token)
# 2. Coincidencia parcial / subcadena (+3)
# 3. Fuzzy matching con umbral 0.84 (+2)
# 4. Similitud de frase (difflib, umbral 0.42)
# 5. Similitud vectorial coseno (si embeddings activos)
# 6. Bonus por importancia del recuerdo
# 7. Bonus por confianza del recuerdo
```

---

## Sistema de Agentes

### 6 Agentes Especializados

```
[Usuario Input]
      │
      ▼
[NexusOrchestrator] ──► decide qué agentes activar
      │
   ┌──┼────────────────────────────┐
   ▼  ▼                           ▼
[PLAN]  [RESEARCH]  [AEGIS]  [MEMORY]
   │         │         │         │
   └─────────┼─────────┘         │
             ▼                   │
          [EVA] ◄─────────────────┘
          (síntesis)
             │
          [META]
          (reflexión/revisión)
             │
             ▼
        [Respuesta Final]
```

---

## ActionSafetyGate — El Guardián

Cada acción pasa por clasificación antes de ejecutarse:

```python
# Clasificación por palabras clave y contexto
SAFE_ACTIONS    = {"safe_text", "memory_write", "file_read"}
MEDIUM_ACTIONS  = {"file_write", "web_search", "calendar"}
HIGH_ACTIONS    = {"code_execution", "file_delete", "pc_control"}
CRITICAL_ACTIONS = {"credential_access", "system_modify"}

# Si requires_confirmation == True:
# EVA no ejecuta — espera /confirm del usuario
```

---

## EVAConfidence — Estado Emocional

Sistema de recompensa/penalización que calibra el comportamiento:

```python
reward(+0.02)   # Respuesta exitosa confirmada por usuario
punish(-0.06)   # Error o feedback negativo

# Estados:
# score >= 0.85 → "confiada" (respuestas más directas)
# score <= 0.35 → "cautelosa" (más verificación antes de actuar)
# score inicial → 0.700
```

---

## Flujo de una Solicitud

```
1. Usuario envía mensaje
2. EVAMemoryCore → recupera contexto relevante
3. ManuelModel → obtiene perfil del usuario
4. NexusOrchestrator → analiza y elige ruta
5. ActionSafetyGate → clasifica nivel de riesgo
6. Si requiere confirmación → /confirm checkpoint
7. Agentes activados procesan la tarea
8. EVA sintetiza respuesta final
9. Etiquetado epistémico [H/I/?/O]
10. Respuesta entregada al usuario
11. EVAConfidence actualizado
12. LearningEngine registra resultado
```

---

## Interfaz Web PC

El servidor HTTP local expone dos endpoints:

```
http://127.0.0.1:8787/pc      → Interfaz de chat completa
http://127.0.0.1:8787/health  → Estado JSON del sistema
```

No requiere Telegram. Funciona como aplicación web standalone en cualquier navegador.

---

## Observación Empírica: Anclaje de Identidad

Durante el desarrollo se documentó un fenómeno reproducible: invocar el nombre "Eva" actúa como ancla de comportamiento a través de diferentes modelos LLM y sesiones distintas. El PRIME_PROFILE con la identidad definida en el prompt de sistema produce coherencia comportamental significativamente mayor que prompts genéricos, independientemente del modelo subyacente usado.

Esta observación sugiere que los nombres de identidad en prompts de sistema tienen propiedades de anclaje cognitivo aprovechables sistemáticamente para mantener coherencia across sesiones y modelos.

---

*© 2026 Manuel Alejandro Ortega Blanco — CC BY-NC 4.0*
