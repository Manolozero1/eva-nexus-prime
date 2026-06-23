# EVA-NEXUS PRIME 🧠

**Sistema de Orquestación de IA con Gobernanza Cognitiva**

[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Version](https://img.shields.io/badge/Version-35.1-green.svg)]()
[![Global South AI Safety Hackathon](https://img.shields.io/badge/Apart%20Research-Global%20South%20AI%20Safety%20Hackathon%202026-brightgreen)](https://apartresearch.com)

---

## ¿Qué es EVA-NEXUS PRIME?

EVA-NEXUS PRIME es un sistema de orquestación de IA personal desarrollado íntegramente de forma autodidacta durante dos años en Mérida, Yucatán, México. No es un chatbot — es una **capa de inteligencia que orquesta múltiples modelos de lenguaje** bajo un framework de gobernanza cognitiva llamado **NEXUS-GOV**.

### Características principales

- **Multi-LLM con fallback automático** — Groq → Gemini → OpenRouter → Cerebras → Ollama local
- **NEXUS-GOV v5.0** — Framework de gobernanza cognitiva de 7 capas modelo-agnóstico
- **Memoria persistente** — SQLite con 6 tipos de memoria (episódica, semántica, procedimental, declarativa, emocional, de trabajo)
- **Agentes especializados** — PLAN, RESEARCH, AEGIS, EVA, META, MEMORY
- **ActionSafetyGate** — Clasificación y confirmación de acciones por nivel de riesgo
- **Modo PC sin Telegram** — Interfaz web local en `http://127.0.0.1:8787/pc`
- **Costo de infraestructura: $0** — 100% APIs gratuitas y código abierto
- **Operación offline** — Fallback a Ollama local sin internet

---

## NEXUS-GOV: Las 7 Capas de Gobernanza

```
[INPUT]
   │
   ▼
[1] Etiquetado Epistémico      → [H] Hecho  [I] Inferencia  [?] Hipótesis  [O] Opinión
   │
   ▼
[2] AEGIS — Auditoría de Riesgo → Clasifica acción: safe / medio / crítico
   │
   ▼
[3] Revisión Adversarial        → Steelman del argumento contrario
   │
   ▼
[4] Simulación de Escenarios    → Éxito / Falla probable / Riesgo máximo
   │
   ▼
[5] Planificación con Rollback  → Plan + estrategia de reversión
   │
   ▼
[6] Ejecución por Estados       → IDLE→ANALYSIS→SIMULATION→PLANNING→EXECUTION→VERIFY→LEARN
   │
   ▼
[7] Aprendizaje Continuo        → Registro de resultado + ajuste de heurísticas
   │
   ▼
[OUTPUT con etiqueta epistémica + audit trail]
```

---

## Arquitectura

```
┌─────────────────────────────────────────────────────┐
│                  EVA-NEXUS PRIME                     │
│                                                      │
│  ┌─────────────┐    ┌──────────────────────────┐    │
│  │  Interfaz   │    │    NexusOrchestrator      │    │
│  │  Web / PC   │───►│    (routing + NEXUS-GOV)  │    │
│  └─────────────┘    └──────────┬───────────────┘    │
│                                │                     │
│              ┌─────────────────┼──────────────────┐  │
│              ▼                 ▼                  ▼  │
│        [PLAN agent]     [RESEARCH agent]   [AEGIS]   │
│              │                 │                  │  │
│              └─────────────────┼──────────────────┘  │
│                                ▼                     │
│                    ┌──────────────────┐              │
│                    │  ActionSafetyGate│              │
│                    │  /confirm check  │              │
│                    └────────┬─────────┘              │
│                             │                        │
│         ┌───────────────────┼──────────────────┐     │
│         ▼                   ▼                  ▼     │
│      [Groq]             [Gemini]          [Ollama]   │
│    (primario)         (fallback 1)      (offline)    │
│                                                      │
│  ┌────────────────────────────────────────────────┐  │
│  │  EVAMemoryCore (SQLite)                        │  │
│  │  Episódica · Semántica · Procedimental ·       │  │
│  │  Declarativa · Emocional · De trabajo          │  │
│  └────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

---

## Instalación rápida

### Requisitos
- Python 3.10 o superior
- Al menos una API key gratuita (Groq recomendado)

### Windows

```bash
# 1. Clona el repositorio
git clone https://github.com/TU_USUARIO/eva-nexus-prime.git
cd eva-nexus-prime

# 2. Copia y edita la configuración
copy .env.example .env
notepad .env

# 3. Ejecuta
INICIAR_PC.bat
```

### Linux / Mac

```bash
# 1. Clona el repositorio
git clone https://github.com/TU_USUARIO/eva-nexus-prime.git
cd eva-nexus-prime

# 2. Copia y edita la configuración
cp .env.example .env
nano .env

# 3. Ejecuta
chmod +x iniciar_pc.sh
./iniciar_pc.sh
```

### Manual

```bash
pip install -r requirements.txt
python main.py
```

Abre tu navegador en `http://127.0.0.1:8787/pc`

---

## Configuración mínima

Edita `.env` y añade al menos una API key:

```env
EVA_OWNER_NAME=Tu Nombre
GROQ_API_KEY=tu_key_de_groq_aqui   # Gratuito en console.groq.com
```

Para más opciones ver `.env.example` con todas las variables documentadas.

---

## Estructura del proyecto

```
eva-nexus-prime/
├── main.py                      # Punto de entrada modo PC
├── requirements.txt             # Dependencias Python
├── INICIAR_PC.bat               # Autorun Windows
├── iniciar_pc.sh                # Autorun Linux/Mac
├── .env.example                 # Plantilla de configuración
├── .gitignore                   # Archivos excluidos del repo
├── LICENSE                      # CC BY-NC 4.0
├── core/
│   ├── engine.py                # Motor principal (15,909 líneas)
│   ├── EVA_SEMANTIC_MEMORY.py   # Módulo de memoria semántica
│   ├── EVA_LEARNING_ENGINE.py   # Motor de aprendizaje
│   ├── EVA_CONTEXT_COMPRESSOR.py# Compresor de contexto
│   └── EVA_AUTONOMOUS_CYCLE.py  # Ciclo autónomo
└── docs/
    ├── NEXUS_GOV_FRAMEWORK.md   # Documentación técnica de NEXUS-GOV
    ├── ARQUITECTURA.md          # Arquitectura detallada del sistema
    └── PAPER_CIENTIFICO.md      # Artículo de investigación
```

---

## Métricas técnicas

| Métrica | Valor |
|---|---|
| Líneas de código | 15,909 |
| Versión actual | v35.1 |
| Tiempo de desarrollo | ~2 años |
| Proveedores LLM | 6 (Groq, Gemini, OpenRouter, Cerebras, Ollama, Colab) |
| Tipos de memoria | 6 |
| Agentes internos | 6 |
| Comandos disponibles | >80 |
| Costo de infraestructura | $0 USD |

---

## Comparación con otros frameworks

| Característica | EVA-NEXUS / NEXUS-GOV | LangChain | AutoGPT |
|---|---|---|---|
| Costo operativo | Gratuito | Variable | Variable |
| Modelo-agnóstico | ✅ | Parcial | ❌ |
| Etiquetado epistémico | ✅ Nativo | ❌ | ❌ |
| Confirmación humana | ✅ /confirm | Manual | Configurable |
| Máquina de estados | ✅ 7 estados | Implícita | Implícita |
| Rollback explícito | ✅ | ❌ | ❌ |
| Operación offline | ✅ Ollama | Parcial | ❌ |
| Hardware mínimo | PC 8GB RAM | PC 8GB RAM | GPU recomendada |

---

## Autoría y reconocimiento

**Autor:** Manuel Alejandro Ortega Blanco  
**Ubicación:** Mérida, Yucatán, México  
**Metodología:** Desarrollo autodidacta iterativo asistido por IA (2024-2026)  
**Presentado en:** Global South AI Safety Hackathon — Apart Research × AI Safety México, Mérida, 19-21 Junio 2026

Este proyecto demuestra que sistemas de IA sofisticados con gobernanza robusta son construibles por desarrolladores autodidactas en el Sur Global utilizando exclusivamente herramientas gratuitas y de código abierto.

---

## Licencia

**Creative Commons Attribution-NonCommercial 4.0 International**

Puedes usar, estudiar y adaptar este código libremente para proyectos no comerciales con atribución al autor. Para uso comercial contactar directamente.

Ver [LICENSE](LICENSE) para detalles completos.

---

## Investigación relacionada

- [Paper científico: EVA-NEXUS PRIME y NEXUS-GOV](docs/PAPER_CIENTIFICO.md)
- [Documentación técnica NEXUS-GOV](docs/NEXUS_GOV_FRAMEWORK.md)
- [Global South AI Safety Hackathon 2026](https://apartresearch.com)
