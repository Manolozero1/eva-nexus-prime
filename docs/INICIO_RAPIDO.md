# Guía de Inicio Rápido — EVA-NEXUS PRIME

## En 5 minutos

### Paso 1 — Obtén una API key gratuita

Groq es la más fácil y rápida:
1. Ve a https://console.groq.com
2. Crea cuenta gratuita
3. Ve a "API Keys" → "Create API Key"
4. Copia tu key

---

### Paso 2 — Clona y configura

```bash
git clone https://github.com/TU_USUARIO/eva-nexus-prime.git
cd eva-nexus-prime
cp .env.example .env
```

Abre `.env` y añade tu key:
```env
EVA_OWNER_NAME=Tu Nombre
GROQ_API_KEY=gsk_xxxxxxxxxxxxx
```

---

### Paso 3 — Instala dependencias

```bash
pip install -r requirements.txt
```

---

### Paso 4 — Ejecuta

```bash
python main.py
```

Abre tu navegador en: **http://127.0.0.1:8787/pc**

---

## Configuraciones recomendadas

### Mínima (solo Groq)
```env
EVA_OWNER_NAME=Tu Nombre
GROQ_API_KEY=tu_key
```

### Completa (máxima disponibilidad)
```env
EVA_OWNER_NAME=Tu Nombre
GROQ_API_KEY=tu_key_groq
GEMINI_API_KEY=tu_key_gemini
OPENROUTER_API_KEY=tu_key_openrouter
```

### Con Ollama (offline)
```bash
# Instala Ollama desde ollama.ai
ollama pull qwen3:1.7b
```
```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen3:1.7b
```

---

## Preguntas frecuentes

**¿Necesito pagar algo?**  
No. Groq, Gemini y OpenRouter tienen niveles gratuitos suficientes para uso personal.

**¿Funciona sin internet?**  
Sí, con Ollama instalado localmente como fallback final.

**¿Mis datos son privados?**  
Sí. Todo se guarda en SQLite local en tu PC. EVA-NEXUS nunca envía tu historial a servicios externos.

**¿Puedo usar otro modelo?**  
Sí. Cualquier proveedor con API compatible con OpenAI funciona. Ver `.env.example` para opciones.

---

*© 2026 Manuel Alejandro Ortega Blanco — CC BY-NC 4.0*
