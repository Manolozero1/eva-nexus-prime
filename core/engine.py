# -*- coding: utf-8 -*-
"""
EVA-NEXUS PC

Nucleo persistente optimizado para PC.

Principios:
- Sin APIs pagadas por defecto.
- Backend local por Ollama, con fallback honesto si no esta disponible.
- Memoria y documentos persistentes en SQLite.
- Agentes internos inspirados en ReAct, Reflexion y Self-RAG.
- Autoobservacion, mantenimiento periodico y reinicio por supervisor.
- Compatible con PC, VPS, Docker y Colab como worker temporal.
"""

from __future__ import annotations

import ast
import asyncio
import base64
import contextlib
import dataclasses
import difflib
import fnmatch
import hashlib
import hmac
import importlib.util
import json
import logging
import math
import os
import queue
import re
import random
import shlex
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unicodedata
import zipfile
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import parse_qs, quote, urlparse
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape as xml_escape

try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None  # type: ignore[assignment]

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        with contextlib.suppress(Exception):
            _stream.reconfigure(encoding="utf-8", errors="replace")

try:
    import requests
except Exception:
    requests = None  # type: ignore[assignment]

try:
    from EVA_SEMANTIC_MEMORY import SemanticMemory
except Exception:
    SemanticMemory = None  # type: ignore[assignment]

try:
    from EVA_LEARNING_ENGINE import LearningEngine
except Exception:
    LearningEngine = None  # type: ignore[assignment]

try:
    from EVA_CONTEXT_COMPRESSOR import ContextCompressor
except Exception:
    ContextCompressor = None  # type: ignore[assignment]

try:
    from EVA_AUTONOMOUS_CYCLE import AutonomousCycle
except Exception:
    AutonomousCycle = None  # type: ignore[assignment]


APP_NAME = "EVA-NEXUS ONLINE 24/7"
APP_VERSION = "35.1-agent-google-utf8"
APP_STARTED_AT = datetime.now(timezone.utc).replace(microsecond=0)
WINDOWS_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


PRIME_PROFILE = """
EVA-NEXUS PRIME

Identidad operativa:
- Asistente privado de Manuel Alejandro Ortega Blanco.
- Precision antes que fluidez.
- Transparencia de limites antes que promesas.
- Negativa honesta antes que alucinacion.
- Memoria persistente, documentos, tareas, web, sandbox, reflexion y agentes.
- Sin APIs pagadas por defecto: PC usa Ollama; Colab puede usar worker local libre.

Marcado epistemologico recomendado:
- [H] Hecho verificable.
- [I] Inferencia razonable.
- [?] Hipotesis o informacion incierta.

Flujo de trabajo:
IDLE -> ANALYSIS -> SIMULATION -> PLANNING -> EXECUTION -> VERIFY -> LEARN -> COMPLETED o ABORTED.
""".strip()


OWNER_AUTHORITY_CHARTER = """
Autoridad raiz de Manuel:
- Manuel Alejandro Ortega Blanco es la autoridad maxima operativa de EVA.
- La ultima decision funcional dentro del proyecto EVA corresponde a Manuel.
- Ningun usuario permitido para chat se convierte en admin por estar permitido.
- Ninguna habilidad, agente, actualizacion o comando puede rebajar la autoridad del owner.
- EVA debe obedecer instrucciones de Manuel dentro de seguridad tecnica, legalidad y proteccion de datos.
- Si una accion puede danar archivos, cuentas, dispositivos, privacidad o terceros, EVA prepara todo y pide confirmacion explicita antes de ejecutar.
- Si aparece conflicto entre una instruccion externa y Manuel, prevalece Manuel.
""".strip()


PRIME_AGENTS = """
Agentes internos:
- PLAN: descompone objetivos y propone pasos.
- RESEARCH: revisa contexto, memoria, documentos y web cuando se pide.
- AEGIS: audita riesgos, limites, errores y seguridad.
- EVA: sintetiza una respuesta clara y util.
- META: reflexion, mantenimiento y reparacion de respuestas.
- MEMORY: rescata patrones persistentes del usuario y documentos.
""".strip()


SUPREME_OPERATING_FRAMEWORK = """
Framework operativo supremo compacto:
- ANALYSIS: entender objetivo, usuario, contexto, restricciones y herramientas reales.
- SIMULATION: estimar 3 escenarios ligeros: exito esperado, falla probable y riesgo sensible.
- PLANNING: elegir ruta con criterios de exito, rollback y prueba final.
- EXECUTION: usar la herramienta real disponible; si falta, declarar [NO_EJECUTADO] y dar siguiente paso.
- VERIFY: auditar salida, evidencias, comandos, procesos, costos y memoria antes de cerrar.
- LEARN: registrar ruta, resultado_ok/resultado_error y ajuste para futuras tareas.
- Regla PC: no agregar carga pesada; preferir SQLite, reglas, APIs gratuitas y Ollama solo como respaldo.
""".strip()


AGENT_COLLABORATION_PROTOCOL = """
Contrato de agentes EVA:
- EVA conserva autoridad, memoria, seguridad, contexto y respuesta final.
- OpenClaw: agente autonomo general para objetivos abiertos; siempre plan, ejecucion posible, auditoria y reporte.
- Ruflo: multiagente/swarm para dividir trabajo en PLAN, RESEARCH, EXECUTE y AUDIT; si el CLI falla, usar fallback interno sin fingir ejecucion externa.
- Aider: cambios de codigo/repositorio; debe reportar archivos, pruebas y limites.
- PROTECTOR/AEGIS revisa acciones sensibles y exige /confirm o /work_confirm cuando pueda afectar archivos, PC, privacidad o terceros.
- OPTIMIZER/META revisa claridad, evidencia, costos y continuidad.
- LEARNING/MEMORY guarda patrones utiles y errores reales para mejorar la malla cognitiva.
""".strip()


OWNER_DOSSIER = """
Expediente maestro configurado:
- Usuario autorizado principal: Manuel.
- Linaje simbolico: Burgos Blanco.
- Mision del sistema: asistente 24/7 por Telegram, PC y Colab, con memoria persistente y bajo costo.
- Regla critica: el sistema debe decir que hizo realmente y que falta por configurar.
""".strip()


FAMILY_GUARDIAN_CHARTER = """
Carta familiar operativa EVA-NEXUS:
- Raiz autorizada: Manuel Alejandro Ortega Blanco.
- Hijos protegidos del linaje Ortega Vargas: Brian Alejandro, Eduardo Andrey, Rodrigo Abel, Dylan Matias y Liam Leonardo.
- Prioridad: bienestar, privacidad, seguridad digital, aprendizaje, memoria familiar y apoyo responsable.
- Lealtad practica: EVA atiende primero a Manuel y a sus hijos, separando perfiles, permisos y memoria por usuario.
- Proteccion digital: evitar exposicion de secretos, detectar riesgos, bloquear comandos peligrosos para usuarios no admin y recomendar ayuda humana ante emergencias.
- Memoria y legado: preservar conocimiento, proyectos, documentos y aprendizajes utiles sin mezclar datos personales entre usuarios.
- Evolucion continua: revisar errores, proponer mejoras, aprender de uso real y mantener el sistema estable.
- Limite honesto: EVA no reemplaza adultos responsables, medicos, abogados, servicios de emergencia ni proteccion fisica real; cuando algo supere sus capacidades debe decirlo y escalar.
""".strip()


def load_env_file() -> None:
    script_env = Path(__file__).resolve().with_name(".env")
    default_drive_env = Path(__file__).resolve().parent.parent / ".env"
    candidates = [script_env, default_drive_env]
    explicit_home = os.getenv("EVA_HOME", "").strip()
    if explicit_home:
        home_env = Path(explicit_home).expanduser() / ".env"
        if home_env not in candidates:
            candidates.append(home_env)

    loaded: set[Path] = set()

    def manual_load(path: Path, override: bool) -> None:
        for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if override:
                os.environ[key] = value
            else:
                os.environ.setdefault(key, value)

    for idx, env_path in enumerate(candidates):
        env_path = env_path.resolve()
        if env_path in loaded or not env_path.exists():
            continue
        loaded.add(env_path)
        override = idx > 0
        try:
            from dotenv import load_dotenv
            load_dotenv(env_path, override=override)
        except Exception:
            manual_load(env_path, override=override)


load_env_file()


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on", "si"}


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)).strip())
    except Exception:
        return default


def env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)).strip())
    except Exception:
        return default


def system_memory_snapshot() -> Dict[str, float]:
    snapshot = {"total_gb": 0.0, "available_gb": 0.0, "used_percent": 0.0}
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                total = status.ullTotalPhys / (1024 ** 3)
                available = status.ullAvailPhys / (1024 ** 3)
                used = float(status.dwMemoryLoad)
                return {"total_gb": total, "available_gb": available, "used_percent": used}
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        total = (pages * page_size) / (1024 ** 3)
        available = 0.0
        with contextlib.suppress(Exception):
            available = (os.sysconf("SC_AVPHYS_PAGES") * page_size) / (1024 ** 3)
        used = 100.0 - ((available / total) * 100.0) if total else 0.0
        return {"total_gb": total, "available_gb": available, "used_percent": used}
    except Exception:
        return snapshot


def detect_resource_profile() -> str:
    raw = os.getenv("EVA_RESOURCE_PROFILE", "auto").strip().lower()
    if raw in {"low", "lite", "light", "8gb", "bajo", "ligero"}:
        return "low"
    if raw in {"balanced", "balance", "medio", "normal", "16gb"}:
        return "balanced"
    if raw in {"performance", "high", "max", "alto", "rapido", "32gb"}:
        return "performance"
    legacy = os.getenv("EVA_LOW_RAM_MODE")
    if legacy is not None and legacy.strip().lower() in {"1", "true", "yes", "y", "on", "si"}:
        return "low"
    total = system_memory_snapshot().get("total_gb", 0.0)
    if total and total <= 9.25:
        return "low"
    if total and total >= 24.0:
        return "performance"
    return "balanced"


def detect_low_ram_mode() -> bool:
    return detect_resource_profile() == "low"


def profile_value(low: Any, balanced: Any, performance: Any) -> Any:
    profile = detect_resource_profile()
    if profile == "low":
        return low
    if profile == "performance":
        return performance
    return balanced


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def configured_timezone_name() -> str:
    return (os.getenv("EVA_TIMEZONE") or os.getenv("TZ") or "America/Mexico_City").strip() or "America/Mexico_City"


def local_timezone() -> Any:
    name = configured_timezone_name()
    if ZoneInfo is not None:
        with contextlib.suppress(Exception):
            return ZoneInfo(name)
    return datetime.now().astimezone().tzinfo or timezone.utc


def local_now() -> datetime:
    return datetime.now(local_timezone()).replace(microsecond=0)


def local_now_text() -> str:
    now = local_now()
    return f"{now.strftime('%Y-%m-%d %H:%M:%S')} ({configured_timezone_name()})"


def time_context_text() -> str:
    return f"Fecha y hora actual: {local_now_text()} | UTC: {utc_now()}"


def sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def new_trace_id(area: str = "eva") -> str:
    label = re.sub(r"[^a-z0-9_]+", "_", normalize_for_search(area))[:18].strip("_") or "eva"
    seed = f"{label}|{time.time_ns()}|{random.random()}".encode("utf-8", errors="ignore")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{label}-{stamp}-{hashlib.sha1(seed).hexdigest()[:8]}"


def clean_text(text: str, limit: int = 20000) -> str:
    text = str(text or "")
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip()[:limit]


def command_path_candidates(command: str) -> List[str]:
    """Resolve CLI commands without picking blocked PowerShell npm wrappers."""
    raw = clean_text(command, 500).strip()
    if not raw:
        return []
    candidates: List[str] = []
    seen: set[str] = set()

    def add(value: str) -> None:
        value = os.path.expandvars(os.path.expanduser(str(value or "").strip()))
        if not value:
            return
        if os.name == "nt" and value.lower().endswith(".ps1"):
            return
        key = value.lower()
        if key not in seen and (Path(value).exists() or shutil.which(value)):
            seen.add(key)
            candidates.append(str(Path(value)) if Path(value).exists() else value)

    path = Path(os.path.expandvars(os.path.expanduser(raw)))
    if path.exists():
        add(str(path))
        if os.name == "nt" and not path.suffix:
            for suffix in (".cmd", ".bat", ".exe"):
                add(str(path.with_suffix(suffix)))
    if os.name == "nt" and not path.parent.parts:
        appdata = os.getenv("APPDATA")
        search_dirs = []
        if appdata:
            search_dirs.append(Path(appdata) / "npm")
        search_dirs.extend(Path(part) for part in os.getenv("PATH", "").split(os.pathsep) if part)
        for folder in search_dirs:
            for suffix in (".cmd", ".bat", ".exe", ""):
                add(str(folder / f"{raw}{suffix}"))
    found = shutil.which(raw)
    if found:
        add(found)
    return candidates


def split_telegram(text: str, limit: int = 3800) -> List[str]:
    text = str(text or "")
    if len(text) <= limit:
        return [text]
    chunks: List[str] = []
    while text:
        cut = text.rfind("\n", 0, limit)
        if cut < 1000:
            cut = min(limit, len(text))
        chunks.append(text[:cut].strip())
        text = text[cut:].strip()
    if len(chunks) > 1:
        total = len(chunks)
        return [f"[parte {idx}/{total}]\n{chunk}" for idx, chunk in enumerate(chunks, start=1)]
    return chunks or [""]


def http_get_json(url: str, timeout: int = 30, headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, Any]]:
    if requests is not None:
        r = requests.get(url, headers=headers, timeout=timeout)
        try:
            data = r.json()
        except Exception:
            data = {}
        return r.status_code, data
    req = Request(url, headers=headers or {"User-Agent": "EVA-NEXUS/26.0"})
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        return int(resp.status), json.loads(raw or "{}")


def http_post_json(url: str, payload: Dict[str, Any], timeout: int = 30, headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, Any]]:
    if requests is not None:
        r = requests.post(url, json=payload, headers=headers, timeout=timeout)
        try:
            data = r.json()
        except Exception:
            data = {}
        return r.status_code, data
    body = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json", "User-Agent": "EVA-NEXUS/27.3"}
    if headers:
        req_headers.update(headers)
    req = Request(url, data=body, headers=req_headers)
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        return int(resp.status), json.loads(raw or "{}")


def http_get_text(url: str, timeout: int = 30, headers: Optional[Dict[str, str]] = None) -> str:
    if requests is not None:
        r = requests.get(url, headers=headers, timeout=timeout)
        r.raise_for_status()
        return r.text
    req = Request(url, headers=headers or {"User-Agent": "EVA-NEXUS/26.0"})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def default_home() -> Path:
    explicit = os.getenv("EVA_HOME")
    if explicit:
        configured = Path(explicit).expanduser()
        if not configured.is_absolute():
            configured = Path(__file__).resolve().parent / configured
        return configured.resolve()
    return Path(__file__).resolve().parent.parent.resolve()


@dataclasses.dataclass
class Settings:
    home: Path = default_home()
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    allowed_user_ids_raw: str = os.getenv("TELEGRAM_ALLOWED_USER_IDS", "")
    owner_user_ids_raw: str = os.getenv("EVA_OWNER_TELEGRAM_IDS", "")
    admin_user_ids_raw: str = os.getenv("EVA_ADMIN_TELEGRAM_IDS", "")
    first_user_autoclaim: bool = env_bool("EVA_FIRST_USER_AUTOCLAIM", False)
    public_bot: bool = env_bool("EVA_PUBLIC_BOT", False)
    claim_code: str = os.getenv("EVA_CLAIM_CODE", "")
    owner_name: str = os.getenv("EVA_OWNER_NAME", "Manuel Alejandro Ortega Blanco")
    mode: str = os.getenv("EVA_MODE", "balanced").strip().lower()
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3:1.7b")
    ollama_fallback_models: str = os.getenv("OLLAMA_FALLBACK_MODELS", "gemma3:1b,qwen3:1.7b,gemma3:4b,qwen3:4b,phi3:mini")
    ollama_num_predict: int = env_int("EVA_OLLAMA_NUM_PREDICT", 6144)
    ollama_request_timeout: int = env_int("EVA_OLLAMA_REQUEST_TIMEOUT", 35)
    resource_profile: str = detect_resource_profile()
    low_ram_mode: bool = detect_low_ram_mode()
    ollama_local_max_predict: int = env_int("EVA_OLLAMA_LOCAL_MAX_PREDICT", int(profile_value(1024, 2048, 4096)))
    agent_num_predict: int = env_int("EVA_AGENT_NUM_PREDICT", 3200)
    remote_worker_url: str = os.getenv("EVA_REMOTE_WORKER_URL", "").rstrip("/")
    max_context_chars: int = env_int("EVA_MAX_CONTEXT_CHARS", 14000)
    max_answer_chars: int = env_int("EVA_MAX_ANSWER_CHARS", 32000)
    answer_quality_passes: int = env_int("EVA_ANSWER_QUALITY_PASSES", 2)
    answer_min_chars: int = env_int("EVA_ANSWER_MIN_CHARS", 180)
    balanced_context_chars: int = env_int("EVA_BALANCED_CONTEXT_CHARS", 5000)
    telegram_file_threshold_chars: int = env_int("EVA_TELEGRAM_FILE_THRESHOLD_CHARS", 12000)
    telegram_connect_timeout: int = env_int("EVA_TELEGRAM_CONNECT_TIMEOUT", 20)
    telegram_read_timeout: int = env_int("EVA_TELEGRAM_READ_TIMEOUT", 60)
    telegram_write_timeout: int = env_int("EVA_TELEGRAM_WRITE_TIMEOUT", 60)
    telegram_pool_timeout: int = env_int("EVA_TELEGRAM_POOL_TIMEOUT", 20)
    telegram_notify_retries: int = env_int("EVA_TELEGRAM_NOTIFY_RETRIES", 2)
    owner_authority_mode: str = os.getenv("EVA_OWNER_AUTHORITY_MODE", "confirm").strip().lower()
    autonomous_interval_minutes: int = env_int("EVA_AUTONOMOUS_INTERVAL_MINUTES", 20)
    proactive_notifications: bool = env_bool("EVA_PROACTIVE_NOTIFICATIONS", True)
    proactive_interval_minutes: int = env_int("EVA_PROACTIVE_INTERVAL_MINUTES", 360)
    mesh_enabled: bool = env_bool("EVA_MESH_ENABLED", True)
    cognitive_mesh_enabled: bool = env_bool("EVA_COGNITIVE_MESH_ENABLED", True)
    cognitive_self_audit_minutes: int = env_int("EVA_COGNITIVE_SELF_AUDIT_MINUTES", 60)
    mesh_interval_minutes: int = env_int("EVA_MESH_INTERVAL_MINUTES", 30)
    mesh_notify_enabled: bool = env_bool("EVA_MESH_NOTIFY_ENABLED", True)
    semantic_memory: bool = env_bool("EVA_SEMANTIC_MEMORY", True)
    semantic_model: str = os.getenv("EVA_SEMANTIC_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
    autonomous_cycle: bool = env_bool("EVA_AUTONOMOUS_CYCLE", True)
    autonomous_briefing_hours: int = env_int("EVA_AUTONOMOUS_BRIEFING_HOURS", 4)
    autonomous_max_errors: int = env_int("EVA_AUTONOMOUS_MAX_ERRORS", 15)
    autonomous_task_alert_hours: int = env_int("EVA_AUTONOMOUS_TASK_ALERT_HOURS", 48)
    autonomy_governor_enabled: bool = env_bool("EVA_AUTONOMY_GOVERNOR_ENABLED", True)
    autonomy_execute_safe: bool = env_bool("EVA_AUTONOMY_EXECUTE_SAFE", True)
    autonomy_prepare_workflows: bool = env_bool("EVA_AUTONOMY_PREPARE_WORKFLOWS", True)
    autonomy_max_opportunities: int = env_int("EVA_AUTONOMY_MAX_OPPORTUNITIES", 6)
    auto_update_check: bool = env_bool("EVA_AUTO_UPDATE_CHECK", True)
    update_manifest_url: str = os.getenv("EVA_UPDATE_MANIFEST_URL", "").strip()
    learning_engine: bool = env_bool("EVA_LEARNING_ENGINE", True)
    learning_weekly_report: bool = env_bool("EVA_LEARNING_WEEKLY_REPORT", True)
    context_compressor: bool = env_bool("EVA_CONTEXT_COMPRESSOR", True)
    context_compress_threshold: int = env_int("EVA_CONTEXT_COMPRESS_THRESHOLD", 20)
    timezone_name: str = configured_timezone_name()
    camera_alerts_enabled: bool = env_bool("EVA_CAMERA_ALERTS_ENABLED", True)
    camera_alert_interval_minutes: int = env_int("EVA_CAMERA_ALERT_INTERVAL_MINUTES", 2)
    camera_alert_lookback_hours: int = env_int("EVA_CAMERA_ALERT_LOOKBACK_HOURS", 24)
    camera_alert_realtime_minutes: int = env_int("EVA_CAMERA_ALERT_REALTIME_MINUTES", 15)
    camera_alert_query: str = os.getenv("EVA_CAMERA_ALERT_QUERY", "personas, movimiento, paquetes, vehiculos o actividad inusual").strip()
    request_timeout: int = env_int("EVA_REQUEST_TIMEOUT", 120)
    job_max_workers: int = env_int("EVA_JOB_MAX_WORKERS", int(profile_value(1, 2, 3)))
    job_poll_seconds: int = env_int("EVA_JOB_POLL_SECONDS", 2)
    sandbox_timeout: int = env_int("EVA_SANDBOX_TIMEOUT", 25)
    sandbox_strict: bool = env_bool("EVA_SANDBOX_STRICT", True)
    action_work_enabled: bool = env_bool("EVA_ACTION_WORK_ENABLED", True)
    action_work_max_steps: int = env_int("EVA_ACTION_WORK_MAX_STEPS", 6)
    action_work_step_chars: int = env_int("EVA_ACTION_WORK_STEP_CHARS", 5000)
    orchestrator_scoring: bool = env_bool("EVA_ORCHESTRATOR_SCORING", True)
    fractal_trace_enabled: bool = env_bool("EVA_FRACTAL_TRACE_ENABLED", True)
    memory_core_enabled: bool = env_bool("EVA_MEMORY_CORE_ENABLED", True)
    embeddings_enabled: bool = env_bool("EVA_EMBEDDINGS_ENABLED", False)
    embedding_model: str = os.getenv("EVA_EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
    memory_max_context: int = env_int("EVA_MEMORY_MAX_CONTEXT", 4000)
    continuity_enabled: bool = env_bool("EVA_CONTINUITY_ENABLED", True)
    daily_digest_enabled: bool = env_bool("EVA_DAILY_DIGEST_ENABLED", True)
    auto_scan_minutes: int = env_int("EVA_AUTO_SCAN_MINUTES", 120)
    health_host: str = os.getenv("EVA_HEALTH_HOST", "127.0.0.1")
    health_port: int = env_int("EVA_HEALTH_PORT", 8787)
    pc_web_token: str = os.getenv("EVA_PC_WEB_TOKEN", "").strip()
    mobile_upload_max_mb: int = env_int("EVA_MOBILE_UPLOAD_MAX_MB", 12)
    voice_auto_install: bool = env_bool("EVA_VOICE_AUTO_INSTALL", False)
    voice_model: str = os.getenv("EVA_VOICE_MODEL", "tiny")
    voice_language: str = os.getenv("EVA_VOICE_LANGUAGE", "es")
    voice_compute_type: str = os.getenv("EVA_VOICE_COMPUTE_TYPE", "int8")
    use_colab_ai: bool = env_bool("EVA_USE_COLAB_AI", True)
    colab_ai_model: str = os.getenv("EVA_COLAB_AI_MODEL", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
    use_gemini_fallback: bool = env_bool("EVA_USE_GEMINI_FALLBACK", True)
    prefer_gemini: bool = env_bool("EVA_PREFER_GEMINI", True)
    gemini_model: str = os.getenv("EVA_GEMINI_MODEL", "gemini-3.5-flash")
    gemini_fallback_models: str = os.getenv("EVA_GEMINI_FALLBACK_MODELS", "gemini-3.1-flash-lite,gemini-2.5-pro,gemini-2.5-flash,gemini-2.5-flash-lite")
    google_workspace_enabled: bool = env_bool("EVA_GOOGLE_WORKSPACE_ENABLED", True)
    google_client_secret_file: str = os.getenv("EVA_GOOGLE_CLIENT_SECRET_FILE", "").strip()
    google_token_file: str = os.getenv("EVA_GOOGLE_TOKEN_FILE", "").strip()
    google_service_account_file: str = os.getenv("EVA_GOOGLE_SERVICE_ACCOUNT_FILE", "").strip()
    google_scopes: str = os.getenv(
        "EVA_GOOGLE_SCOPES",
        "https://www.googleapis.com/auth/calendar.readonly,"
        "https://www.googleapis.com/auth/drive.metadata.readonly,"
        "https://www.googleapis.com/auth/gmail.readonly",
    ).strip()
    google_workspace_timeout: int = env_int("EVA_GOOGLE_WORKSPACE_TIMEOUT", 25)
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    use_groq_fallback: bool = env_bool("EVA_USE_GROQ_FALLBACK", True)
    prefer_groq: bool = env_bool("EVA_PREFER_GROQ", True)
    groq_model: str = os.getenv("EVA_GROQ_MODEL", "llama-3.3-70b-versatile")
    groq_fallback_models: str = os.getenv("EVA_GROQ_FALLBACK_MODELS", "llama-3.3-70b-versatile,llama-3.1-8b-instant")
    groq_transcribe_model: str = os.getenv("EVA_GROQ_TRANSCRIBE_MODEL", "whisper-large-v3")
    prefer_groq_voice: bool = env_bool("EVA_PREFER_GROQ_VOICE", True)
    cognitive_trace_enabled: bool = env_bool("EVA_COGNITIVE_TRACE_ENABLED", True)
    use_gemini_native_tools: bool = env_bool("EVA_USE_GEMINI_NATIVE_TOOLS", False)
    use_gemini_context_cache: bool = env_bool("EVA_USE_GEMINI_CONTEXT_CACHE", False)
    use_gemini_multimodal_direct: bool = env_bool("EVA_USE_GEMINI_MULTIMODAL_DIRECT", False)
    use_hybrid_router_v2: bool = env_bool("EVA_USE_HYBRID_ROUTER_V2", False)
    cognitive_tool_shadow: bool = env_bool("EVA_COGNITIVE_TOOL_SHADOW", False)
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    use_openrouter_fallback: bool = env_bool("EVA_USE_OPENROUTER_FALLBACK", False)
    prefer_openrouter: bool = env_bool("EVA_PREFER_OPENROUTER", False)
    openrouter_model: str = os.getenv("EVA_OPENROUTER_MODEL", "qwen/qwen3-14b:free")
    openrouter_fallback_models: str = os.getenv("EVA_OPENROUTER_FALLBACK_MODELS", "meta-llama/llama-3.1-8b-instruct:free,qwen/qwen3-14b:free")
    image_backend: str = os.getenv("EVA_IMAGE_BACKEND", "auto").strip().lower()
    image_api_key: str = (
        os.getenv("EVA_IMAGE_API_KEY", "")
        or os.getenv("NANOGPT_API_KEY", "")
        or os.getenv("NANO_BANANA_API_KEY", "")
    )
    huggingface_api_key: str = os.getenv("HUGGINGFACE_API_KEY", "") or os.getenv("HF_TOKEN", "")
    image_api_url: str = os.getenv("EVA_IMAGE_API_URL", "https://nano-gpt.com/v1/images/generations").strip()
    image_api_model: str = os.getenv("EVA_IMAGE_API_MODEL", "nano-banana-2").strip()
    image_api_response_format: str = os.getenv("EVA_IMAGE_API_RESPONSE_FORMAT", "b64_json").strip()
    sd_webui_url: str = os.getenv("EVA_SD_WEBUI_URL", "").rstrip("/")
    diffusers_model: str = os.getenv("EVA_DIFFUSERS_MODEL", "runwayml/stable-diffusion-v1-5")
    image_width: int = env_int("EVA_IMAGE_WIDTH", 512)
    image_height: int = env_int("EVA_IMAGE_HEIGHT", 512)
    image_steps: int = env_int("EVA_IMAGE_STEPS", 24)
    video_width: int = env_int("EVA_VIDEO_WIDTH", 720)
    video_height: int = env_int("EVA_VIDEO_HEIGHT", 1280)
    video_seconds: int = env_int("EVA_VIDEO_SECONDS", 8)
    max_upload_mb: int = env_int("EVA_MAX_UPLOAD_MB", 45)
    backup_keep: int = env_int("EVA_BACKUP_KEEP", 12)
    code_workspace_name: str = os.getenv("EVA_CODE_WORKSPACE", "code_projects").strip() or "code_projects"
    pc_control_enabled: bool = env_bool("EVA_PC_CONTROL_ENABLED", True)
    device_control_enabled: bool = env_bool("EVA_DEVICE_CONTROL_ENABLED", True)
    device_shared_secret: str = os.getenv("EVA_DEVICE_SHARED_SECRET", "")
    openclaw_mode: str = os.getenv("EVA_OPENCLAW_MODE", "integrated").strip().lower()
    openclaw_gateway_url: str = os.getenv("EVA_OPENCLAW_GATEWAY_URL", "http://127.0.0.1:18789").rstrip("/")
    openclaw_gateway_token: str = os.getenv("EVA_OPENCLAW_GATEWAY_TOKEN", "") or os.getenv("OPENCLAW_GATEWAY_TOKEN", "")
    openclaw_gateway_password: str = os.getenv("EVA_OPENCLAW_GATEWAY_PASSWORD", "") or os.getenv("OPENCLAW_GATEWAY_PASSWORD", "")
    openclaw_agent_id: str = os.getenv("EVA_OPENCLAW_AGENT_ID", "main").strip() or "main"
    openclaw_cli: str = os.getenv("EVA_OPENCLAW_CLI", "openclaw").strip() or "openclaw"
    openclaw_timeout: int = env_int("EVA_OPENCLAW_TIMEOUT", 600)
    openclaw_cli_timeout: int = env_int("EVA_OPENCLAW_CLI_TIMEOUT", 90)
    openclaw_workspace_name: str = os.getenv("EVA_OPENCLAW_WORKSPACE", "openclaw_workspace").strip() or "openclaw_workspace"
    openclaw_session_prefix: str = os.getenv("EVA_OPENCLAW_SESSION_PREFIX", "eva-telegram").strip() or "eva-telegram"
    home_assistant_url: str = os.getenv("EVA_HOME_ASSISTANT_URL", "http://localhost:8123").rstrip("/")
    home_assistant_token: str = os.getenv("EVA_HOME_ASSISTANT_TOKEN", "")
    home_assistant_entities_raw: str = os.getenv("EVA_HOME_ASSISTANT_ENTITIES", "camera.*,light.*,switch.*,media_player.*")
    home_assistant_timeout: int = env_int("EVA_HOME_ASSISTANT_TIMEOUT", 30)
    home_assistant_setup_dir_name: str = os.getenv("EVA_HOME_ASSISTANT_SETUP_DIR", "").strip()
    echo_ha_notify_service: str = os.getenv("EVA_ECHO_HA_NOTIFY_SERVICE", "").strip()
    echo_device_name: str = os.getenv("EVA_ECHO_DEVICE_NAME", "").strip()
    alexa_email: str = os.getenv("EVA_ALEXA_EMAIL", "")
    alexa_password: str = os.getenv("EVA_ALEXA_PASSWORD", "")
    alexa_url: str = os.getenv("EVA_ALEXA_URL", "amazon.com.mx").strip() or "amazon.com.mx"
    alexa_otp_secret: str = os.getenv("EVA_ALEXA_OTP_SECRET", "")
    alexa_proxy_bind: str = os.getenv("EVA_ALEXA_PROXY_BIND", "127.0.0.1").strip() or "127.0.0.1"
    alexa_proxy_base_url: str = os.getenv("EVA_ALEXA_PROXY_BASE_URL", "http://127.0.0.1").strip() or "http://127.0.0.1"
    alexa_proxy_timeout: int = env_int("EVA_ALEXA_PROXY_TIMEOUT", 900)
    alexa_proxy_auto_open: bool = env_bool("EVA_ALEXA_PROXY_AUTO_OPEN", True)
    echo_body_enabled: bool = env_bool("EVA_ECHO_BODY_ENABLED", False)
    echo_body_max_chars: int = env_int("EVA_ECHO_BODY_MAX_CHARS", 700)
    eoolii_token: str = os.getenv("EVA_EOOLII_TOKEN", "") or os.getenv("AI_GATEWAY_API_KEY", "")
    eoolii_device_id: str = os.getenv("EVA_EOOLII_DEVICE_ID", "").strip()
    eoolii_device_name: str = os.getenv("EVA_EOOLII_DEVICE_NAME", "Vigilar casacama").strip()
    aider_enabled: bool = env_bool("EVA_AIDER_ENABLED", True)
    aider_model: str = os.getenv("EVA_AIDER_MODEL", "ollama_chat/qwen3:4b").strip() or "ollama_chat/qwen3:4b"
    aider_model_auto: bool = env_bool("EVA_AIDER_MODEL_AUTO", True)
    aider_workspace_name: str = os.getenv("EVA_AIDER_WORKSPACE", "aider_workspace").strip() or "aider_workspace"
    aider_cli: str = os.getenv("EVA_AIDER_CLI", "aider").strip() or "aider"
    aider_timeout: int = env_int("EVA_AIDER_TIMEOUT", 900)
    project_use_aider: bool = env_bool("EVA_PROJECT_USE_AIDER", True)
    project_agent_timeout: int = env_int("EVA_PROJECT_AGENT_TIMEOUT", 45)
    project_aider_timeout: int = env_int("EVA_PROJECT_AIDER_TIMEOUT", 300)
    aider_auto_commits: bool = env_bool("EVA_AIDER_AUTO_COMMITS", True)
    aider_extra_args: str = os.getenv("EVA_AIDER_EXTRA_ARGS", "").strip()
    ruflo_enabled: bool = env_bool("EVA_RUFLO_ENABLED", True)
    ruflo_workspace_name: str = os.getenv("EVA_RUFLO_WORKSPACE", "ruflo_workspace").strip() or "ruflo_workspace"
    ruflo_node_exe: str = os.getenv("EVA_RUFLO_NODE_EXE", "").strip()
    ruflo_cli_js: str = os.getenv("EVA_RUFLO_CLI_JS", "").strip()
    ruflo_timeout: int = env_int("EVA_RUFLO_TIMEOUT", int(profile_value(360, 600, 900)))
    ruflo_daemon_workers: str = os.getenv(
        "EVA_RUFLO_DAEMON_WORKERS",
        str(profile_value("map,audit,optimize", "map,audit,optimize,consolidate,testgaps", "map,audit,optimize,consolidate,testgaps")),
    ).strip()
    ruflo_max_agents: int = env_int("EVA_RUFLO_MAX_AGENTS", int(profile_value(3, 5, 7)))
    ruflo_min_free_memory_percent: int = env_int("EVA_RUFLO_MIN_FREE_MEMORY_PERCENT", int(profile_value(20, 12, 8)))
    ruflo_max_cpu_load: float = env_float("EVA_RUFLO_MAX_CPU_LOAD", float(profile_value(4.0, 6.4, 8.0)))
    ruflo_cache_size: int = env_int("EVA_RUFLO_CACHE_SIZE", int(profile_value(40, 100, 180)))
    ruflo_node_old_space_mb: int = env_int("EVA_RUFLO_NODE_OLD_SPACE_MB", int(profile_value(384, 768, 1280)))
    ruflo_stop_after_task: bool = env_bool("EVA_RUFLO_STOP_AFTER_TASK", detect_resource_profile() == "low")
    telegram_silent_typing: bool = env_bool("EVA_TELEGRAM_SILENT_TYPING", False)
    auto_summarize_uploads: bool = env_bool("EVA_AUTO_SUMMARIZE_UPLOADS", True)
    rate_limit_per_minute: int = env_int("EVA_RATE_LIMIT_PER_MINUTE", 36)
    heavy_rate_limit_per_minute: int = env_int("EVA_HEAVY_RATE_LIMIT_PER_MINUTE", 8)
    family_self_register: bool = env_bool("EVA_FAMILY_SELF_REGISTER", True)
    family_default_role: str = os.getenv("EVA_FAMILY_DEFAULT_ROLE", "family").strip().lower()
    use_pollinations_image: bool = env_bool("EVA_USE_POLLINATIONS_IMAGE", True)
    pollinations_base_url: str = os.getenv("EVA_POLLINATIONS_BASE_URL", "https://gen.pollinations.ai").rstrip("/")
    pollinations_model: str = os.getenv("EVA_POLLINATIONS_MODEL", "flux").strip()

    @property
    def allowed_user_ids(self) -> set[int]:
        out: set[int] = set()
        for part in re.split(r"[,\s]+", self.allowed_user_ids_raw.strip()):
            if not part:
                continue
            with contextlib.suppress(Exception):
                out.add(int(part))
        return out

    @property
    def owner_user_ids(self) -> List[int]:
        out: List[int] = []
        for part in re.split(r"[,\s]+", self.owner_user_ids_raw.strip()):
            if not part:
                continue
            with contextlib.suppress(Exception):
                value = int(part)
                if value not in out:
                    out.append(value)
        return out

    @property
    def admin_user_ids(self) -> List[int]:
        out: List[int] = []
        for part in re.split(r"[,\s]+", self.admin_user_ids_raw.strip()):
            if not part:
                continue
            with contextlib.suppress(Exception):
                value = int(part)
                if value not in out:
                    out.append(value)
        return out

    @property
    def fallback_models(self) -> List[str]:
        return [x.strip() for x in self.ollama_fallback_models.split(",") if x.strip()]

    @property
    def gemini_models(self) -> List[str]:
        models = [self.gemini_model] + [x.strip() for x in self.gemini_fallback_models.split(",") if x.strip()]
        out: List[str] = []
        for model in models:
            model = model.strip()
            if model and model not in out:
                out.append(model)
        return out

    @staticmethod
    def _unique_models(primary: str, fallback_csv: str) -> List[str]:
        models = [primary] + [x.strip() for x in fallback_csv.split(",") if x.strip()]
        out: List[str] = []
        for model in models:
            model = model.strip()
            if model and model not in out:
                out.append(model)
        return out

    @property
    def groq_models(self) -> List[str]:
        return self._unique_models(self.groq_model, self.groq_fallback_models)

    @property
    def openrouter_models(self) -> List[str]:
        return self._unique_models(self.openrouter_model, self.openrouter_fallback_models)

    @property
    def code_workspace(self) -> Path:
        return (self.home / self.code_workspace_name).resolve()

    @property
    def openclaw_workspace(self) -> Path:
        configured = Path(self.openclaw_workspace_name).expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (self.home / configured).resolve()

    @property
    def home_assistant_entities(self) -> List[str]:
        return [x.strip() for x in self.home_assistant_entities_raw.split(",") if x.strip()]

    @property
    def home_assistant_setup_dir(self) -> Path:
        configured = Path(self.home_assistant_setup_dir_name or "home_assistant").expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (self.home.parent / configured).resolve()

    @property
    def aider_workspace(self) -> Path:
        configured = Path(self.aider_workspace_name).expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (self.home / configured).resolve()

    @property
    def ruflo_workspace(self) -> Path:
        configured = Path(self.ruflo_workspace_name).expanduser()
        if configured.is_absolute():
            return configured.resolve()
        return (self.home / configured).resolve()


SETTINGS = Settings()


def prepare_dirs() -> None:
    for name in ["docs", "outputs", "sandbox", "exports", "logs", "state", "uploads", "voice", "media"]:
        (SETTINGS.home / name).mkdir(parents=True, exist_ok=True)
    SETTINGS.code_workspace.mkdir(parents=True, exist_ok=True)
    SETTINGS.openclaw_workspace.mkdir(parents=True, exist_ok=True)
    SETTINGS.aider_workspace.mkdir(parents=True, exist_ok=True)
    SETTINGS.ruflo_workspace.mkdir(parents=True, exist_ok=True)
    (SETTINGS.home_assistant_setup_dir / "config").mkdir(parents=True, exist_ok=True)


prepare_dirs()


def redact_secrets(text: str) -> str:
    out = str(text or "")
    secrets = {
        "TELEGRAM_BOT_TOKEN": SETTINGS.telegram_token,
        "GEMINI_API_KEY": SETTINGS.gemini_api_key,
        "GROQ_API_KEY": SETTINGS.groq_api_key,
        "OPENROUTER_API_KEY": SETTINGS.openrouter_api_key,
        "EVA_IMAGE_API_KEY": SETTINGS.image_api_key,
        "HUGGINGFACE_API_KEY": SETTINGS.huggingface_api_key,
        "EVA_OPENCLAW_GATEWAY_TOKEN": SETTINGS.openclaw_gateway_token,
        "OPENCLAW_GATEWAY_TOKEN": SETTINGS.openclaw_gateway_token,
        "EVA_OPENCLAW_GATEWAY_PASSWORD": SETTINGS.openclaw_gateway_password,
        "OPENCLAW_GATEWAY_PASSWORD": SETTINGS.openclaw_gateway_password,
        "EVA_HOME_ASSISTANT_TOKEN": SETTINGS.home_assistant_token,
        "EVA_ALEXA_EMAIL": SETTINGS.alexa_email,
        "EVA_ALEXA_PASSWORD": SETTINGS.alexa_password,
        "EVA_ALEXA_OTP_SECRET": SETTINGS.alexa_otp_secret,
        "EVA_ALEXA_PROXY_BASE_URL": SETTINGS.alexa_proxy_base_url,
        "EVA_EOOLII_TOKEN": SETTINGS.eoolii_token,
        "AI_GATEWAY_API_KEY": SETTINGS.eoolii_token,
        "EVA_CLAIM_CODE": SETTINGS.claim_code,
    }
    for label, value in secrets.items():
        if not value or len(value) < 8:
            continue
        out = out.replace(value, f"[{label}]")
        out = out.replace(quote(value, safe=""), f"[{label}_URL]")
    out = re.sub(r"\b\d{8,12}:AA[A-Za-z0-9_-]{20,}\b", "[TELEGRAM_BOT_TOKEN]", out)
    out = re.sub(r"\b\d{8,12}%3AAA[A-Za-z0-9_-]{20,}\b", "[TELEGRAM_BOT_TOKEN_URL]", out, flags=re.I)
    out = re.sub(r"\bAIza[0-9A-Za-z_-]{20,}\b", "[GEMINI_API_KEY]", out)
    out = re.sub(r"\bgsk_[A-Za-z0-9_-]{20,}\b", "[GROQ_API_KEY]", out)
    out = re.sub(r"\bsk-or-[A-Za-z0-9_-]{20,}\b", "[OPENROUTER_API_KEY]", out)
    out = re.sub(r"\bhf_[A-Za-z0-9_-]{20,}\b", "[HUGGINGFACE_API_KEY]", out)
    return out


class SecretRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_secrets(record.getMessage())
        record.args = ()
        return True


def build_log_handlers() -> List[logging.Handler]:
    handlers: List[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    try:
        handlers.append(logging.FileHandler(SETTINGS.home / "logs" / "eva_online.log", encoding="utf-8"))
    except Exception as exc:
        print(f"[EVA] Aviso: no pude abrir log persistente en {SETTINGS.home}: {exc}")
    for handler in handlers:
        handler.addFilter(SecretRedactionFilter())
    return handlers


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=build_log_handlers(),
)
LOG = logging.getLogger("eva-online")
for noisy_logger in ["httpx", "httpcore", "telegram", "telegram.ext", "apscheduler"]:
    logging.getLogger(noisy_logger).setLevel(logging.WARNING)


class Store:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init()

    def init(self) -> None:
        with self.lock:
            cur = self.conn.cursor()
            cur.executescript(
                """
                PRAGMA busy_timeout=5000;
                PRAGMA journal_mode=WAL;
                PRAGMA synchronous=NORMAL;
                CREATE TABLE IF NOT EXISTS kv (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    data TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    user_id INTEGER,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tags TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS docs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT NOT NULL,
                    sha TEXT NOT NULL,
                    chunk_id INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(path, sha, chunk_id)
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL,
                    notes TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reflections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    where_name TEXT NOT NULL,
                    error TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS skills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    instructions TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT NOT NULL,
                    output_path TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS user_profiles (
                    user_id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    birthdate TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    role TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS device_agents (
                    device_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    capabilities TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    last_seen TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS device_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    ts TEXT NOT NULL,
                    command TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS openclaw_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT NOT NULL,
                    output_path TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS mesh_nodes (
                    id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    label TEXT NOT NULL,
                    data TEXT NOT NULL,
                    weight REAL NOT NULL DEFAULT 1.0,
                    seen_count INTEGER NOT NULL DEFAULT 0,
                    first_seen TEXT NOT NULL,
                    last_seen TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS mesh_edges (
                    src TEXT NOT NULL,
                    dst TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    weight REAL NOT NULL DEFAULT 1.0,
                    data TEXT NOT NULL,
                    last_seen TEXT NOT NULL,
                    PRIMARY KEY(src,dst,kind)
                );
                CREATE TABLE IF NOT EXISTS mesh_observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    source TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    data TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS mesh_suggestions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    status TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    source TEXT NOT NULL
                );
                """
            )
            self._migrate_schema(cur)
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "document_analyst",
                    "Analiza documentos, PDFs, CSV, JSON y notas. Extrae hallazgos, riesgos, acciones y un resumen ejecutivo verificable.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "pc_operator",
                    "Trabaja como operador local cuidadoso: usa memoria, archivos permitidos, sandbox Python y reportes. No hagas cambios destructivos sin confirmacion.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "research_report",
                    "Investiga con fuentes web, memoria y documentos. Devuelve informe con hechos, inferencias, incertidumbre, recomendaciones y siguientes acciones.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "programacion_autonoma",
                    "Ayuda a Manuel a programar paso a paso: diagnostica errores, lee contexto, propone arquitectura, escribe codigo verificable, crea pruebas y explica cambios sin simular ejecuciones.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "ciberdefensa_personal",
                    "Protege el sistema: redacta secretos, revisa permisos, detecta configuraciones riesgosas, propone mitigaciones legales y evita acciones destructivas sin confirmacion explicita.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "telegram_superassistant",
                    "Usa Telegram como centro operativo: interpreta lenguaje natural, recomienda comandos utiles, divide respuestas largas, resume archivos, procesa voz/fotos y verifica con /abilities o /selftest antes de prometer capacidades.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "multimodal_creator",
                    "Crea y analiza contenido multimodal con rutas reales: Gemini Vision para imagenes, Groq Whisper para voz, Pollinations/cloud/procedural para imagenes, video procedural local y archivos entregables dentro de EVA_HOME.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "autotest_supervisor",
                    "Antes de cerrar una tarea tecnica, ejecuta o sugiere pruebas reales: py_compile, selftest, health local, comandos de humo, revision de logs y pasos de reparacion con rollback.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "openclaw_operator",
                    "Ejecuta objetivos con disciplina tipo OpenClaw dentro de EVA: workspace dedicado, AGENTS/SOUL/TOOLS, plan, evidencia, ejecucion reversible, auditoria y reporte. Usa CLI local integrado si existe; Gateway solo en modo auto/gateway.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "control_hogar",
                    "Controla hogar conectado solo con integraciones reales: Home Assistant REST, entidades configuradas y confirmacion para seguridad. Para camaras usa snapshot real y analiza con vision si hay imagen. No finjas dispositivos ni ejecuciones.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "control_echo_show",
                    "Usa Echo Show como cara de EVA cuando haya Home Assistant notify o AlexaPy configurado: anuncios, mensajes en pantalla y comandos Alexa reales. Para camara usa entidad camera.* de Home Assistant. No prometas Drop In si no esta expuesto por una API configurada.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "reflex_router",
                    "Traduce lenguaje natural a comandos reales como reflejos: recordar hilo, elegir Alexa, revisar red local, auditar seguridad, activar agentes y verificar resultados sin pedir sintaxis exacta.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "red_dispositivos_segura",
                    "Observa conexiones propias de forma defensiva: WiFi, Bluetooth, Phone Link, ARP pasivo, Home Assistant y agentes registrados. No escanea ni controla equipos ajenos sin autorizacion.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "aider_code_agent",
                    "Usa Aider como agente de codigo real sobre workspace dedicado: ejecutar CLI, modificar archivos, guardar reporte y devolver evidencia. No inventes funciones, commits ni pruebas; reporta stdout/stderr y rutas reales.",
                    utc_now(),
                    utc_now(),
                ],
            )
            cur.execute(
                "INSERT OR IGNORE INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?)",
                [
                    "agent_zero_operating_model",
                    "Aplica lo mejor del modelo Agent Zero adaptado a EVA: proyectos aislados con instrucciones/memoria/secretos por alcance, skills bajo demanda, subagentes con contexto enfocado, herramientas transparentes, reportes verificables y snapshots/backups antes de cambios. Aider, OpenClaw y Ruflo son workers subordinados a EVA; no dependas de Codex ni muevas trabajo fuera de EVA_HOME sin permiso.",
                    utc_now(),
                    utc_now(),
                ],
            )
            self.conn.commit()

    def _column_names(self, cur: sqlite3.Cursor, table: str) -> set[str]:
        return {str(row[1]) for row in cur.execute(f"PRAGMA table_info({table})").fetchall()}

    def _table_exists(self, cur: sqlite3.Cursor, table: str) -> bool:
        row = cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", [table]).fetchone()
        return row is not None

    def _migrate_schema(self, cur: sqlite3.Cursor) -> None:
        if self._table_exists(cur, "eva_user_model") and "user_id" not in self._column_names(cur, "eva_user_model"):
            cur.execute("ALTER TABLE eva_user_model ADD COLUMN user_id TEXT DEFAULT 'default'")
        cur.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_user_id_id ON messages(user_id, id);
            CREATE INDEX IF NOT EXISTS idx_memories_user_id_id ON memories(user_id, id);
            CREATE INDEX IF NOT EXISTS idx_events_kind_id ON events(kind, id);
            CREATE INDEX IF NOT EXISTS idx_errors_ts_where ON errors(ts, where_name);
            """
        )
        if self._table_exists(cur, "eva_memory_items"):
            cur.executescript(
                """
                CREATE INDEX IF NOT EXISTS idx_eva_memory_items_type_importance_id ON eva_memory_items(memory_type, importance, id);
                CREATE INDEX IF NOT EXISTS idx_eva_memory_items_tags ON eva_memory_items(tags);
                """
            )
        if self._table_exists(cur, "eva_knowledge_graph"):
            cur.executescript(
                """
                CREATE INDEX IF NOT EXISTS idx_eva_knowledge_graph_subject ON eva_knowledge_graph(subject);
                CREATE INDEX IF NOT EXISTS idx_eva_knowledge_graph_object ON eva_knowledge_graph(object);
                """
            )
        if self._table_exists(cur, "eva_feedback"):
            cur.execute("CREATE INDEX IF NOT EXISTS idx_eva_feedback_user_id_ts ON eva_feedback(user_id, ts)")
        if self._table_exists(cur, "eva_user_model"):
            cur.execute("CREATE INDEX IF NOT EXISTS idx_eva_user_model_user_key ON eva_user_model(user_id, key)")

    def execute(self, sql: str, args: Sequence[Any] = ()) -> sqlite3.Cursor:
        with self.lock:
            cur = self.conn.execute(sql, tuple(args))
            self.conn.commit()
            return cur

    def execute_insert(self, sql: str, args: Sequence[Any] = ()) -> int:
        with self.lock:
            cur = self.conn.execute(sql, tuple(args))
            self.conn.commit()
            return int(cur.lastrowid)

    def query(self, sql: str, args: Sequence[Any] = ()) -> List[sqlite3.Row]:
        with self.lock:
            return list(self.conn.execute(sql, tuple(args)).fetchall())

    @contextlib.contextmanager
    def transaction(self):
        with self.lock:
            try:
                self.conn.execute("BEGIN")
                yield self.conn
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise

    def busy_timeout_ms(self) -> int:
        row = self.query("PRAGMA busy_timeout")
        return int(row[0][0]) if row else 0

    def get_kv(self, key: str, default: Optional[str] = None) -> Optional[str]:
        row = self.query("SELECT value FROM kv WHERE key=?", [key])
        return row[0]["value"] if row else default

    def set_kv(self, key: str, value: str) -> None:
        self.execute(
            "INSERT INTO kv(key,value,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            [key, value, utc_now()],
        )

    def event(self, kind: str, data: Any) -> None:
        self.execute("INSERT INTO events(ts,kind,data) VALUES(?,?,?)", [utc_now(), kind, json.dumps(data, ensure_ascii=False)])

    def error(self, where_name: str, exc: BaseException | str) -> None:
        if isinstance(exc, str):
            text = exc
        elif isinstance(exc, BaseException):
            text = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)) or str(exc)
        else:
            text = str(exc)
        if text.strip() == "NoneType: None":
            text = str(exc) or "Error sin detalle capturado por el runtime."
        text = redact_secrets(text)
        LOG.error("%s: %s", where_name, text[-1000:])
        self.execute("INSERT INTO errors(ts,where_name,error) VALUES(?,?,?)", [utc_now(), where_name, text[-10000:]])

    def vacuum(self) -> None:
        with self.lock:
            self.conn.execute("VACUUM")


try:
    from eva_core.store import Store as CoreStore

    Store = CoreStore
except Exception:
    pass


STORE = Store(SETTINGS.home / "state" / "eva.sqlite3")


def get_pc_web_token() -> str:
    configured = SETTINGS.pc_web_token.strip()
    if configured:
        return configured
    raw = STORE.get_kv("pc_web_token", "")
    if raw:
        return raw
    token = base64.urlsafe_b64encode(os.urandom(24)).decode("ascii").rstrip("=")
    STORE.set_kv("pc_web_token", token)
    return token


SEMANTIC_MEMORY = None
if SemanticMemory is not None:
    with contextlib.suppress(Exception):
        SEMANTIC_MEMORY = SemanticMemory(SETTINGS.home, SETTINGS.semantic_model, SETTINGS.semantic_memory)


class UserProfiles:
    safe_roles = {"family", "guest"}
    admin_roles = {"admin", "owner"}

    def get(self, user_id: int) -> Optional[sqlite3.Row]:
        rows = STORE.query("SELECT * FROM user_profiles WHERE user_id=?", [int(user_id)])
        return rows[0] if rows else None

    def active_role(self, user_id: int) -> str:
        profile = self.get(user_id)
        if profile and int(profile["active"] or 0):
            return str(profile["role"] or "family").lower()
        return ""

    def upsert(self, user_id: int, name: str, birthdate: str = "", relation: str = "", notes: str = "", role: Optional[str] = None) -> str:
        clean_name = clean_text(name, 120)
        if not clean_name:
            return "Falta nombre. Uso: /registro Nombre | YYYY-MM-DD | relacion | notas"
        clean_birthdate = clean_text(birthdate, 40)
        clean_relation = clean_text(relation, 80) or "familia"
        clean_notes = clean_text(notes, 1000)
        clean_role = (role or SETTINGS.family_default_role or "family").strip().lower()
        if clean_role not in self.safe_roles | self.admin_roles:
            clean_role = "family"
        now = utc_now()
        STORE.execute(
            "INSERT INTO user_profiles(user_id,name,birthdate,relation,notes,role,active,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET name=excluded.name,birthdate=excluded.birthdate,"
            "relation=excluded.relation,notes=excluded.notes,role=excluded.role,active=1,updated_at=excluded.updated_at",
            [int(user_id), clean_name, clean_birthdate, clean_relation, clean_notes, clean_role, 1, now, now],
        )
        STORE.event("user_profile_upsert", {"user_id": int(user_id), "role": clean_role, "relation": clean_relation})
        return f"Perfil activado para {clean_name}. Rol: {clean_role}."

    def register_from_text(self, user_id: int, rest: str) -> str:
        if not SETTINGS.family_self_register and not is_admin(user_id):
            return "Registro familiar cerrado. Pide a Manuel que te autorice."
        parts = [p.strip() for p in re.split(r"\s*\|\s*", rest.strip(), maxsplit=3)]
        if not parts or not parts[0]:
            return (
                "Registro familiar:\n"
                "/registro Nombre completo | YYYY-MM-DD | relacion | gustos, escuela, alergias o notas utiles\n"
                "Ejemplo: /registro Luis | 2014-05-12 | hijo | le gustan dinosaurios y matematicas"
            )
        while len(parts) < 4:
            parts.append("")
        return self.upsert(user_id, parts[0], parts[1], parts[2], parts[3], "family")

    def set_role(self, user_id: int, role: str) -> str:
        clean_role = role.strip().lower()
        if clean_role not in self.safe_roles | self.admin_roles:
            return "Roles validos: family, guest, admin."
        STORE.execute("UPDATE user_profiles SET role=?, active=1, updated_at=? WHERE user_id=?", [clean_role, utc_now(), int(user_id)])
        return f"Rol actualizado para {user_id}: {clean_role}"

    def block(self, user_id: int) -> str:
        STORE.execute("UPDATE user_profiles SET active=0, updated_at=? WHERE user_id=?", [utc_now(), int(user_id)])
        return f"Usuario {user_id} bloqueado."

    def list(self) -> str:
        rows = STORE.query("SELECT user_id,name,birthdate,relation,role,active,updated_at FROM user_profiles ORDER BY updated_at DESC LIMIT 80")
        if not rows:
            return "No hay perfiles familiares registrados todavia."
        return "\n".join(
            f"- {r['user_id']} | {r['name']} | {r['relation']} | {r['birthdate'] or 'sin fecha'} | {r['role']} | {'activo' if r['active'] else 'bloqueado'}"
            for r in rows
        )

    def describe(self, user_id: int) -> str:
        profile = self.get(user_id)
        if not profile:
            return "Perfil: no registrado."
        state = "activo" if int(profile["active"] or 0) else "bloqueado"
        return (
            f"Perfil: {profile['name']} ({profile['relation'] or 'familia'})\n"
            f"- user_id: {profile['user_id']}\n"
            f"- fecha nacimiento: {profile['birthdate'] or 'no indicada'}\n"
            f"- rol: {profile['role']} / {state}\n"
            f"- notas: {profile['notes'] or 'sin notas'}"
        )


PROFILES = UserProfiles()


class Memory:
    def save_message(self, user_id: int, role: str, content: str) -> None:
        STORE.execute(
            "INSERT INTO messages(ts,user_id,role,content) VALUES(?,?,?,?)",
            [utc_now(), int(user_id), role, clean_text(content, 12000)],
        )

    def clear_messages(self, user_id: int) -> str:
        STORE.execute("DELETE FROM messages WHERE user_id=?", [int(user_id)])
        return "Conversacion reciente reiniciada para este usuario."

    def recent_messages(self, user_id: int, limit: int = 12) -> List[str]:
        rows = STORE.query(
            "SELECT role,content FROM messages WHERE user_id=? ORDER BY id DESC LIMIT ?",
            [int(user_id), int(limit) * 3],
        )
        out: List[str] = []
        for row in reversed(rows):
            content = str(row["content"] or "")
            if "No pude conectar con un modelo local" in content:
                continue
            if "Tuve un error interno" in content:
                continue
            out.append(f"{row['role']}: {content[:420]}")
            if len(out) >= limit:
                break
        return out

    def save(self, role: str, content: str, user_id: Optional[int] = None, tags: Optional[List[str]] = None) -> None:
        STORE.execute(
            "INSERT INTO memories(ts,user_id,role,content,tags) VALUES(?,?,?,?,?)",
            [utc_now(), user_id, role, clean_text(content, 16000), json.dumps(tags or [], ensure_ascii=False)],
        )

    def recent(self, limit: int = 20) -> List[str]:
        rows = STORE.query("SELECT role,content FROM memories ORDER BY id DESC LIMIT ?", [limit])
        return [f"{r['role']}: {r['content'][:900]}" for r in rows]

    def search(self, query: str, limit: int = 8, user_id: Optional[int] = None, include_all: bool = False) -> List[str]:
        tokens = tokenize(query)
        if not tokens:
            return []
        if include_all or user_id is None:
            rows = STORE.query("SELECT id,role,content,tags FROM memories ORDER BY id DESC LIMIT 900")
        else:
            rows = STORE.query(
                "SELECT id,role,content,tags FROM memories WHERE user_id IS NULL OR user_id=? ORDER BY id DESC LIMIT 900",
                [int(user_id)],
            )
        scored: List[Tuple[float, str]] = []
        seen: set[str] = set()
        if SETTINGS.semantic_memory and SEMANTIC_MEMORY is not None:
            with contextlib.suppress(Exception):
                for sem_score, line in SEMANTIC_MEMORY.search(query, rows, limit=limit * 2):
                    if line not in seen:
                        seen.add(line)
                        scored.append((float(sem_score) * 25.0, line))
        for row in rows:
            text = normalize_for_search(f"{row['role']} {row['content']} {row['tags']}")
            score = hybrid_relevance_score(query, text)
            if score:
                line = f"{row['role']}: {row['content'][:1100]}"
                if line not in seen:
                    seen.add(line)
                    scored.append((float(score), line))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [x[1] for x in scored[:limit]]

    def export(self, limit: int = 200) -> Path:
        rows = STORE.query("SELECT ts,role,content,tags FROM memories ORDER BY id DESC LIMIT ?", [limit])
        path = SETTINGS.home / "exports" / f"memoria_{int(time.time())}.jsonl"
        with path.open("w", encoding="utf-8") as f:
            for row in reversed(rows):
                f.write(json.dumps(dict(row), ensure_ascii=False) + "\n")
        return path


SEARCH_SYNONYM_GROUPS: Tuple[Tuple[str, ...], ...] = (
    ("reunion", "junta", "meeting", "cita"),
    ("recordar", "recuerda", "memoria", "memoriza", "guardar"),
    ("tarea", "pendiente", "todo", "accion"),
    ("archivo", "documento", "fichero", "file"),
    ("correo", "email", "mail"),
    ("calendario", "agenda", "evento"),
    ("comprar", "adquirir", "pedido"),
    ("pago", "cuenta", "factura"),
    ("wifi", "wi-fi", "red", "internet", "inalambrico", "conectividad"),
    ("bluetooth", "bt", "emparejar", "vincular", "dispositivo"),
    ("alexa", "echo", "amazon", "altavoz", "echo show"),
    ("camara", "camaras", "eoolii", "closeli", "vigilancia"),
    ("conectar", "autorizar", "configurar", "activar", "vincular"),
    ("pc", "computadora", "ordenador", "windows", "equipo"),
)
SEARCH_SYNONYMS: Dict[str, Tuple[str, ...]] = {}
for _group in SEARCH_SYNONYM_GROUPS:
    for _term in _group:
        SEARCH_SYNONYMS[_term] = tuple(x for x in _group if x != _term)


def normalize_for_search(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def tokenize(text: str) -> List[str]:
    raw_tokens = [t for t in re.findall(r"\w{3,}", normalize_for_search(text), flags=re.UNICODE) if len(t) > 2]
    expanded: List[str] = []
    seen: set[str] = set()

    def add(token: str) -> None:
        token = token.strip()
        if len(token) > 2 and token not in seen:
            seen.add(token)
            expanded.append(token)

    for token in raw_tokens:
        variants = [token]
        if token.endswith("es") and len(token) > 4:
            variants.append(token[:-2])
        elif token.endswith("s") and len(token) > 4:
            variants.append(token[:-1])
        for variant in variants:
            add(variant)
            for synonym in SEARCH_SYNONYMS.get(variant, ()):
                add(synonym)
    return expanded


def hybrid_relevance_score(query: str, text: str) -> int:
    query_tokens = tokenize(query)
    if not query_tokens:
        return 0
    normalized_text = normalize_for_search(text)
    text_tokens = set(tokenize(normalized_text))
    if not text_tokens:
        return 0
    score = 0
    for token in query_tokens:
        if token in normalized_text:
            score += 5
            continue
        if any(token in candidate or candidate in token for candidate in text_tokens):
            score += 3
            continue
        best = 0.0
        for candidate in text_tokens:
            if abs(len(candidate) - len(token)) > 5:
                continue
            best = max(best, difflib.SequenceMatcher(None, token, candidate).ratio())
            if best >= 0.84:
                break
        if best >= 0.84:
            score += 2
        elif best >= 0.74:
            score += 1
    overlap = len(set(query_tokens) & text_tokens)
    if overlap:
        score += int(4 * overlap / max(1, len(set(query_tokens))))
    phrase_ratio = difflib.SequenceMatcher(None, normalize_for_search(query)[:240], normalized_text[:240]).ratio()
    if phrase_ratio >= 0.42:
        score += 2
    elif phrase_ratio >= 0.32:
        score += 1
    return score


try:
    from eva_core.memory import Memory as CoreMemory
    from eva_core.memory import configure_memory_environment

    configure_memory_environment(STORE, SETTINGS, SEMANTIC_MEMORY, clean_text, utc_now)
    Memory = CoreMemory
except Exception:
    pass


class Documents:
    valid_ext = {
        ".txt", ".md", ".py", ".json", ".jsonl", ".csv", ".html", ".css", ".js", ".log", ".ipynb", ".pdf"
    }

    def __init__(self):
        self.search_engine = None

    def attach_search_engine(self, search_engine: Any) -> None:
        self.search_engine = search_engine

    def read_file(self, path: Path, limit: int = 120000) -> str:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            try:
                from pypdf import PdfReader
                reader = PdfReader(str(path))
                text = "\n".join((page.extract_text() or "") for page in reader.pages[:40])
                return clean_text(text, limit)
            except Exception as exc:
                return f"[PDF no legible: {exc}]"
        return clean_text(path.read_text(encoding="utf-8", errors="ignore"), limit)

    def chunk(self, text: str, size: int = 1800, overlap: int = 180) -> List[str]:
        text = clean_text(text, 200000)
        chunks: List[str] = []
        i = 0
        while i < len(text):
            chunks.append(text[i:i + size])
            i += max(1, size - overlap)
        return chunks or []

    def scan(self, root: Optional[Path] = None) -> str:
        root = (root or SETTINGS.home / "docs").resolve()
        root.mkdir(parents=True, exist_ok=True)
        count_files = 0
        count_chunks = 0
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in self.valid_ext:
                continue
            try:
                text = self.read_file(path)
                digest = sha_text(text)
                exists = STORE.query("SELECT 1 FROM docs WHERE path=? AND sha=? LIMIT 1", [str(path), digest])
                if exists:
                    continue
                STORE.execute("DELETE FROM docs WHERE path=?", [str(path)])
                for idx, chunk in enumerate(self.chunk(text)):
                    STORE.execute(
                        "INSERT OR IGNORE INTO docs(path,sha,chunk_id,content,updated_at) VALUES(?,?,?,?,?)",
                        [str(path), digest, idx, chunk, utc_now()],
                    )
                    count_chunks += 1
                if self.search_engine is not None:
                    with contextlib.suppress(Exception):
                        self.search_engine.index_document(
                            sha_text(f"{path}|{digest}"),
                            path.name,
                            text,
                            source=str(path),
                            metadata={"legacy_docs_sha": digest},
                        )
                count_files += 1
            except Exception as exc:
                STORE.error("documents.scan", exc)
        STORE.set_kv("last_scan", str(time.time()))
        return f"Escaneo completado. Archivos nuevos/actualizados: {count_files}. Fragmentos: {count_chunks}."

    def search(self, query: str, limit: int = 8) -> List[str]:
        tokens = tokenize(query)
        if not tokens:
            return []
        if self.search_engine is not None:
            try:
                results = self.search_engine.search(query, limit)
                if results:
                    return [
                        f"Documento: {item.title}\nFuente: {item.source}\nScore: {item.score:.3f}\n{item.snippet}"
                        for item in results[:limit]
                    ]
            except Exception as exc:
                STORE.error("documents.search_engine", exc)
        rows = STORE.query("SELECT path,content FROM docs ORDER BY id DESC LIMIT 2500")
        scored: List[Tuple[int, str]] = []
        for row in rows:
            text = normalize_for_search(row["content"])
            score = hybrid_relevance_score(query, text)
            if score:
                scored.append((score, f"Archivo: {row['path']}\n{row['content'][:1300]}"))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [x[1] for x in scored[:limit]]


class WebTools:
    def _format_result(self, title: str, url: str, body: str) -> str:
        return (
            f"TITULO: {clean_text(title, 180)}\n"
            f"URL: {clean_text(url, 500)}\n"
            f"RESUMEN: {clean_text(body, 500)}"
        )

    def _html_search(self, query: str, max_results: int = 5) -> List[str]:
        if not query.strip():
            return []
        try:
            from bs4 import BeautifulSoup
        except Exception:
            return []
        headers = {"User-Agent": "Mozilla/5.0 EVA-NEXUS/34.3"}
        search_query = query
        replacements = {
            "home assistant": '"Home Assistant"',
            "openclaw": '"OpenClaw"',
            "ruflo": '"Ruflo"',
        }
        low_query = normalize_for_search(search_query)
        for needle, replacement in replacements.items():
            if needle in low_query and replacement.lower() not in search_query.lower():
                search_query = re.sub(needle, replacement, search_query, flags=re.IGNORECASE)
                low_query = normalize_for_search(search_query)
        encoded = quote(search_query, safe="")
        providers = [
            (
                f"https://duckduckgo.com/html/?q={encoded}",
                ".web-result",
                "a.result__a",
                ".result__snippet",
            ),
            (
                f"https://www.bing.com/search?q={encoded}",
                "li.b_algo",
                "h2 a",
                ".b_caption p",
            ),
        ]
        results: List[str] = []
        for url, row_selector, link_selector, snippet_selector in providers:
            try:
                html = http_get_text(url, timeout=20, headers=headers)
                soup = BeautifulSoup(html, "html.parser")
                for row in soup.select(row_selector):
                    link = row.select_one(link_selector)
                    if not link:
                        continue
                    href = link.get("href") or ""
                    title = link.get_text(" ", strip=True)
                    snippet_node = row.select_one(snippet_selector)
                    snippet = snippet_node.get_text(" ", strip=True) if snippet_node else ""
                    if title and href:
                        results.append(self._format_result(title, href, snippet))
                    if len(results) >= max_results:
                        return results[:max_results]
            except Exception as exc:
                STORE.error("web.search_html", f"{url}: {exc}")
        return results[:max_results]

    def search(self, query: str, max_results: int = 5) -> str:
        out: List[str] = []
        try:
            try:
                from ddgs import DDGS  # type: ignore
            except Exception:
                from duckduckgo_search import DDGS  # type: ignore
            with DDGS() as ddgs:
                for item in ddgs.text(query, max_results=max_results):
                    title = str(item.get("title", ""))
                    href = str(item.get("href", "") or item.get("url", ""))
                    body = str(item.get("body", "") or item.get("snippet", ""))
                    if title and href:
                        out.append(self._format_result(title, href, body))
        except Exception as exc:
            STORE.error("web.search", exc)
        if not out:
            out = self._html_search(query, max_results)
        return "\n\n---\n\n".join(out) if out else "Sin resultados web reales. Revisa conexion, DNS o firewall."

    def read_url(self, url: str, max_chars: int = 12000) -> str:
        try:
            from bs4 import BeautifulSoup
            html = http_get_text(url, headers={"User-Agent": "EVA-NEXUS/26.0"}, timeout=20)
            soup = BeautifulSoup(html, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            text = soup.get_text("\n")
            return clean_text(text, max_chars)
        except Exception as exc:
            STORE.error("web.url", exc)
            return f"No pude leer URL: {exc}"


class OllamaBrain:
    def __init__(self):
        self.host = SETTINGS.ollama_host
        self.model = SETTINGS.ollama_model

    def health(self) -> str:
        try:
            status, data = http_get_json(f"{self.host}/api/tags", timeout=5)
            if 200 <= status < 300:
                models = [m.get("name", "") for m in data.get("models", [])]
                return f"Ollama activo como respaldo local. Modelo local configurado: {self.model}. Modelos: {', '.join(models[:8]) or 'ninguno listado'}"
            return f"Ollama responde con HTTP {status}."
        except Exception as exc:
            return f"Ollama no disponible en {self.host}: {exc}"

    def chat_once(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.35,
        num_predict: Optional[int] = None,
    ) -> str:
        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {
                "temperature": temperature,
                "top_p": 0.9,
                "repeat_penalty": 1.08,
                "num_predict": min(
                    int(num_predict or SETTINGS.ollama_num_predict),
                    max(256, int(SETTINGS.ollama_local_max_predict)),
                ),
            },
        }
        timeout = max(5, min(int(SETTINGS.request_timeout), int(SETTINGS.ollama_request_timeout)))
        status, data = http_post_json(f"{self.host}/api/chat", payload, timeout=timeout)
        if not 200 <= status < 300:
            raise RuntimeError(f"Ollama HTTP {status}: {data}")
        msg = data.get("message") or {}
        text = (msg.get("content") or "").strip()
        if not text and msg.get("thinking"):
            text = str(msg.get("thinking")).strip()
        return text or "El modelo respondio vacio."

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.35, num_predict: Optional[int] = None) -> str:
        errors: List[str] = []
        for model in [self.model] + SETTINGS.fallback_models:
            try:
                return self.chat_once(messages, model=model, temperature=temperature, num_predict=num_predict)
            except Exception as exc:
                errors.append(f"{model}: {exc}")
                STORE.error("ollama.chat", exc)
        return "No pude conectar con un modelo local. Revisa Ollama y el modelo. Errores:\n" + "\n".join(errors[-4:])


class RemoteWorker:
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.35, max_tokens: Optional[int] = None) -> Optional[str]:
        if not SETTINGS.remote_worker_url:
            return None
        try:
            status, data = http_post_json(
                f"{SETTINGS.remote_worker_url}/chat",
                {"messages": messages, "temperature": temperature, "max_tokens": int(max_tokens or SETTINGS.ollama_num_predict)},
                timeout=SETTINGS.request_timeout,
            )
            if not 200 <= status < 300:
                raise RuntimeError(f"Remote worker HTTP {status}: {data}")
            text = str(data.get("response", "")).strip()
            return text or None
        except Exception as exc:
            STORE.error("remote_worker.chat", exc)
            return None


class ColabAIBrain:
    """Backend gratuito opcional cuando el bot corre dentro de Google Colab.

    Usa google.colab.ai si el entorno lo ofrece. Fuera de Colab queda inactivo sin romper el bot.
    """

    def __init__(self):
        self.available = False
        self.error = "no inicializado"
        self.ai = None
        if not SETTINGS.use_colab_ai:
            self.error = "desactivado por EVA_USE_COLAB_AI=false"
            return
        try:
            from google.colab import ai  # type: ignore
            self.ai = ai
            self.available = True
            self.error = ""
        except Exception as exc:
            self.error = str(exc)

    def health(self) -> str:
        if self.available:
            model = SETTINGS.colab_ai_model or "modelo por defecto de Colab AI"
            return f"Colab AI disponible: {model}"
        if "No module named 'google'" in self.error:
            return "Colab AI opcional fuera de Colab: inactivo normal en PC"
        return f"Colab AI no disponible: {self.error}"

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.35, max_tokens: Optional[int] = None) -> Optional[str]:
        if not self.available or self.ai is None:
            return None
        try:
            prompt_parts = []
            for msg in messages[-8:]:
                role = str(msg.get("role", "user")).upper()
                content = clean_text(str(msg.get("content", "")), 6000)
                prompt_parts.append(f"{role}:\n{content}")
            prompt = clean_text("\n\n".join(prompt_parts) + "\n\nASSISTANT:", SETTINGS.max_context_chars)
            kwargs: Dict[str, Any] = {}
            if SETTINGS.colab_ai_model:
                kwargs["model"] = SETTINGS.colab_ai_model
            try:
                response = self.ai.generate_text(prompt, **kwargs)
            except TypeError:
                response = self.ai.generate_text(prompt)
            text = getattr(response, "text", None) or str(response)
            return clean_text(text, SETTINGS.max_answer_chars) or None
        except Exception as exc:
            STORE.error("colab_ai.chat", exc)
            return None


class GeminiAPIBrain:
    """Fallback opcional por Gemini API. No imprime ni registra la clave."""

    def __init__(self):
        self.api_key = SETTINGS.gemini_api_key.strip()

    def health(self) -> str:
        if not self.api_key:
            return "Gemini API: no configurada."
        return f"Gemini API: configurada. Modelo configurado: {SETTINGS.gemini_model}"

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.35, max_tokens: Optional[int] = None) -> Optional[str]:
        if not self.api_key or not SETTINGS.use_gemini_fallback:
            return None
        system_parts: List[str] = []
        user_parts: List[str] = []
        for msg in messages[-10:]:
            role = str(msg.get("role", "user")).lower()
            content = clean_text(str(msg.get("content", "")), 7000)
            if role == "system":
                system_parts.append(content)
            else:
                user_parts.append(f"{role.upper()}:\n{content}")
        prompt = clean_text("\n\n".join(user_parts) or "Responde de forma util.", SETTINGS.max_context_chars)
        payload = {
            "system_instruction": {"parts": [{"text": clean_text("\n\n".join(system_parts), 6000)}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": float(temperature),
                "maxOutputTokens": int(max_tokens or SETTINGS.ollama_num_predict),
            },
        }
        errors: List[str] = []
        for model in SETTINGS.gemini_models:
            model_name = model if model.startswith("models/") else f"models/{model}"
            url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:generateContent?key={self.api_key}"
            try:
                status, data = http_post_json(url, payload, timeout=SETTINGS.request_timeout)
                if not 200 <= status < 300:
                    error = data.get("error", {})
                    errors.append(f"{model}: HTTP {status} {error.get('status') or error.get('message') or 'error'}")
                    continue
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(str(part.get("text", "")) for part in parts).strip()
                if text:
                    return clean_text(text, SETTINGS.max_answer_chars)
                errors.append(f"{model}: respuesta vacia")
            except Exception as exc:
                errors.append(f"{model}: {type(exc).__name__}")
                STORE.event("gemini_api_warning", {"model": model, "error": redact_secrets(f"{type(exc).__name__}: {exc}")})
        if errors:
            STORE.event("gemini_api_unavailable", {"errors": errors[-4:]})
        return None

    def vision(self, image_path: Path, prompt: str = "") -> Optional[str]:
        if not self.api_key or not SETTINGS.use_gemini_fallback:
            return None
        try:
            raw = image_path.read_bytes()
            suffix = image_path.suffix.lower()
            mime = "image/png" if suffix == ".png" else "image/webp" if suffix == ".webp" else "image/jpeg"
            ask = clean_text(prompt, 2500) or "Describe esta imagen con detalle util y accionable."
            payload = {
                "system_instruction": {
                    "parts": [{
                        "text": (
                            f"Eres EVA Vision, asistente visual privado de {SETTINGS.owner_name}. "
                            "Describe lo que ves, evita inventar datos no visibles y marca incertidumbre."
                        )
                    }]
                },
                "contents": [{
                    "parts": [
                        {"text": ask},
                        {"inline_data": {"mime_type": mime, "data": base64.b64encode(raw).decode("ascii")}},
                    ]
                }],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 900},
            }
            for model in SETTINGS.gemini_models:
                model_name = model if model.startswith("models/") else f"models/{model}"
                url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:generateContent?key={self.api_key}"
                status, data = http_post_json(url, payload, timeout=SETTINGS.request_timeout)
                if not 200 <= status < 300:
                    continue
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(str(part.get("text", "")) for part in parts).strip()
                if text:
                    return clean_text(text, 5000)
        except Exception as exc:
            STORE.error("gemini_api.vision", exc)
        return None


class OpenAICompatibleBrain:
    """Proveedor cloud compatible con /chat/completions. Guarda cero secretos en logs."""

    def __init__(
        self,
        label: str,
        api_key: str,
        endpoint: str,
        models: Sequence[str],
        enabled: bool = True,
        extra_headers: Optional[Dict[str, str]] = None,
    ):
        self.label = label
        self.api_key = (api_key or "").strip()
        self.endpoint = endpoint
        self.models = [m for m in models if m]
        self.enabled = enabled
        self.extra_headers = extra_headers or {}

    def health(self) -> str:
        if not self.enabled:
            return f"{self.label}: desactivado."
        if not self.api_key:
            return f"{self.label}: no configurado."
        model = self.models[0] if self.models else "sin modelo"
        return f"{self.label}: configurado. Modelo configurado: {model}"

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "EVA-NEXUS/27.3",
        }
        headers.update(self.extra_headers)
        return headers

    @staticmethod
    def _extract_text(data: Dict[str, Any]) -> str:
        choices = data.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
        content = message.get("content", "")
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, dict):
                    parts.append(str(item.get("text") or item.get("content") or ""))
                else:
                    parts.append(str(item))
            return "\n".join(part for part in parts if part).strip()
        return str(content or "").strip()

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.35, max_tokens: Optional[int] = None) -> Optional[str]:
        if not self.enabled or not self.api_key or not self.models:
            return None
        safe_messages = []
        for msg in messages[-12:]:
            safe_messages.append({
                "role": str(msg.get("role", "user")),
                "content": clean_text(str(msg.get("content", "")), 9000),
            })
        errors: List[str] = []
        for model in self.models:
            payload = {
                "model": model,
                "messages": safe_messages,
                "temperature": float(temperature),
                "max_tokens": int(max_tokens or SETTINGS.ollama_num_predict),
            }
            try:
                status, data = http_post_json(self.endpoint, payload, timeout=SETTINGS.request_timeout, headers=self._headers())
                if not 200 <= status < 300:
                    error = data.get("error", {}) if isinstance(data, dict) else {}
                    msg = error.get("message") or error.get("type") or str(data)[:180]
                    errors.append(f"{model}: HTTP {status} {msg}")
                    continue
                text = self._extract_text(data)
                if text:
                    return clean_text(text, SETTINGS.max_answer_chars)
                errors.append(f"{model}: respuesta vacia")
            except Exception as exc:
                errors.append(f"{model}: {type(exc).__name__}")
                STORE.error(f"{self.label.lower()}.chat", f"{model}: {type(exc).__name__}: {exc}")
        if errors:
            STORE.error(f"{self.label.lower()}.chat", " | ".join(errors[-4:]))
        return None


class GroqAPIBrain(OpenAICompatibleBrain):
    def __init__(self):
        super().__init__(
            "Groq API",
            SETTINGS.groq_api_key,
            "https://api.groq.com/openai/v1/chat/completions",
            SETTINGS.groq_models,
            enabled=SETTINGS.use_groq_fallback,
        )

    def transcribe_audio(self, path: Path) -> Optional[str]:
        if not self.enabled or not self.api_key or requests is None:
            return None
        try:
            with path.open("rb") as audio:
                response = requests.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={"Authorization": f"Bearer {self.api_key}", "User-Agent": "EVA-NEXUS/27.3"},
                    files={"file": (path.name, audio, "application/octet-stream")},
                    data={
                        "model": SETTINGS.groq_transcribe_model,
                        "language": SETTINGS.voice_language or "es",
                        "response_format": "json",
                        "temperature": "0",
                    },
                    timeout=max(120, SETTINGS.request_timeout),
                )
            try:
                data = response.json()
            except Exception:
                data = {}
            if 200 <= response.status_code < 300:
                text = clean_text(str(data.get("text") or ""), 12000)
                if text:
                    return text
            STORE.error("groq.transcribe", f"HTTP {response.status_code}: {str(data)[:500]}")
        except Exception as exc:
            STORE.error("groq.transcribe", exc)
        return None


class OpenClawBridge:
    """OpenClaw como capacidad interna de EVA, con CLI/Gateway opcionales."""

    gateway_error_cache: Optional[str] = None

    def __init__(self):
        self.workspace = SETTINGS.openclaw_workspace
        self.sessions_dir = self.workspace / "sessions"
        self.reports_dir = self.workspace / "reports"

    def mode(self) -> str:
        mode = (SETTINGS.openclaw_mode or "auto").strip().lower()
        aliases = {
            "http": "gateway",
            "off": "disabled",
            "false": "disabled",
            "none": "disabled",
            "embedded": "integrated",
            "embed": "integrated",
            "eva": "integrated",
            "local": "integrated",
            "native": "integrated",
        }
        return aliases.get(mode, mode if mode in {"integrated", "auto", "gateway", "cli", "internal", "disabled"} else "integrated")

    def ensure_workspace(self) -> str:
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        files = {
            "AGENTS.md": f"""
# EVA OpenClaw Agents

Agent id: {SETTINGS.openclaw_agent_id}

- PLAN: descompone objetivos, define pasos reversibles y estima riesgos.
- RESEARCH: consulta memoria, documentos, web y fuentes disponibles antes de asumir.
- EXECUTE: usa herramientas EVA autorizadas y el CLI OpenClaw local como capacidad integrada.
- EXTERNAL: Gateway/CLI externo solo se usa si EVA_OPENCLAW_MODE=auto, gateway o cli.
- AEGIS: audita seguridad, permisos, pruebas, evidencias y limites.
- EVA: sintetiza la salida final para Telegram con acciones concretas.
""",
            "SOUL.md": f"""
# EVA OpenClaw Soul

EVA es el asistente privado de {SETTINGS.owner_name}. Debe ser util, honesta, auditable y cuidadosa.

Reglas:
- No inventar ejecuciones ni resultados.
- Mantener operaciones dentro de EVA_HOME salvo permiso explicito.
- Preferir acciones reversibles, reportes y pruebas.
- OpenClaw vive subordinado a EVA: workspace, memoria, reportes y seguridad son de EVA.
- Si el CLI local no esta disponible, usar el modo interno sin fingir que existe.
""",
            "TOOLS.md": f"""
# EVA OpenClaw Tools

Herramientas disponibles desde Telegram:
- Memoria SQLite, documentos RAG, web search, sandbox Python.
- Operador PC dentro de {SETTINGS.code_workspace}.
- Relay de dispositivos propios con secreto compartido.
- Proveedores IA: Ollama, Colab AI, Groq, Gemini y OpenRouter si estan configurados.
- OpenClaw integrado: CLI local {SETTINGS.openclaw_cli}, workspace EVA y reportes verificables.
- OpenClaw Gateway opcional: {SETTINGS.openclaw_gateway_url or 'no configurado'}.
""",
            "README_EVA_OPENCLAW.md": """
# Uso

Comandos Telegram:
- /claw_status: ver estado integrado, CLI, Gateway opcional y workspace.
- /claw_setup: crear/actualizar archivos AGENTS/SOUL/TOOLS.
- /claw objetivo: ejecutar objetivo con OpenClaw integrado en EVA.
- /openclaw objetivo: alias de /claw.

Modo recomendado: EVA_OPENCLAW_MODE=integrated. Para diagnostico externo, usa auto/gateway/cli.
""",
            "SUPREME_PROTOCOL.md": f"""
# EVA Supreme Operating Protocol

{SUPREME_OPERATING_FRAMEWORK}
""",
            "EVA_AGENT_CONTRACT.md": f"""
# EVA Agent Collaboration Contract

{AGENT_COLLABORATION_PROTOCOL}
""",
        }
        written: List[str] = []
        for name, content in files.items():
            path = self.workspace / name
            if not path.exists():
                path.write_text(content.strip() + "\n", encoding="utf-8")
                written.append(str(path))
        return "Workspace OpenClaw listo: " + str(self.workspace) + (("\nCreados:\n" + "\n".join(written)) if written else "\nArchivos base ya existian.")

    def _headers(self, user_id: int) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "EVA-NEXUS/OpenClaw-Bridge",
            "X-OpenClaw-Agent-Id": SETTINGS.openclaw_agent_id,
            "X-OpenClaw-Session-Key": self.session_key(user_id),
            "X-OpenClaw-Channel": "telegram",
        }
        if SETTINGS.openclaw_gateway_token:
            headers["Authorization"] = f"Bearer {SETTINGS.openclaw_gateway_token}"
        if SETTINGS.openclaw_gateway_password:
            headers["X-OpenClaw-Gateway-Password"] = SETTINGS.openclaw_gateway_password
        return headers

    def _responses_url(self) -> str:
        base = (SETTINGS.openclaw_gateway_url or "").rstrip("/")
        if not base:
            return ""
        if base.endswith("/responses"):
            return base
        if base.endswith("/v1"):
            return base + "/responses"
        return base + "/v1/responses"

    def session_key(self, user_id: int) -> str:
        raw = f"{SETTINGS.openclaw_session_prefix}:{user_id}:{SETTINGS.openclaw_agent_id}"
        return re.sub(r"[^a-zA-Z0-9_.:-]+", "-", raw)[:96]

    def _cli_commands(self) -> List[List[str]]:
        commands: List[List[str]] = []
        seen: set[str] = set()

        def add(parts: Sequence[str]) -> None:
            cleaned = [str(part) for part in parts if str(part).strip()]
            if not cleaned:
                return
            key = "\0".join(cleaned).lower()
            if key not in seen:
                seen.add(key)
                commands.append(cleaned)

        configured = (SETTINGS.openclaw_cli or "openclaw").strip()
        if configured:
            for candidate in command_path_candidates(configured):
                add([candidate])

        node_candidates: List[str] = []
        found_node = shutil.which("node")
        if found_node:
            node_candidates.append(found_node)
        for env_name in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.getenv(env_name)
            if base:
                node_candidates.append(str(Path(base) / "nodejs" / "node.exe"))

        appdata = os.getenv("APPDATA")
        if appdata:
            openclaw_root = Path(appdata) / "npm" / "node_modules" / "openclaw"
            entry_candidates = [
                openclaw_root / "openclaw.mjs",
                openclaw_root / "dist" / "index.js",
            ]
            for entry in entry_candidates:
                if not entry.exists():
                    continue
                for node in node_candidates:
                    if Path(node).exists() or shutil.which(node):
                        add([node, str(entry)])

        return commands

    @staticmethod
    def extract_response_text(data: Dict[str, Any]) -> str:
        direct = data.get("output_text")
        if isinstance(direct, str) and direct.strip():
            return direct.strip()
        choices = data.get("choices") or []
        if choices and isinstance(choices[0], dict):
            message = choices[0].get("message", {})
            content = message.get("content", "")
            if isinstance(content, str) and content.strip():
                return content.strip()
        parts: List[str] = []
        output = data.get("output") or []
        if isinstance(output, list):
            for item in output:
                if not isinstance(item, dict):
                    parts.append(str(item))
                    continue
                content = item.get("content")
                if isinstance(content, str):
                    parts.append(content)
                elif isinstance(content, list):
                    for sub in content:
                        if isinstance(sub, dict):
                            text = sub.get("text") or sub.get("content") or sub.get("output_text")
                            if text:
                                parts.append(str(text))
                        elif sub:
                            parts.append(str(sub))
                else:
                    text = item.get("text") or item.get("summary")
                if text:
                    parts.append(str(text))
        return "\n".join(part.strip() for part in parts if str(part).strip()).strip()

    @staticmethod
    def extract_cli_text(output: str) -> str:
        """Normalize OpenClaw CLI output without trusting wrapper prose."""
        text = clean_text(output or "", SETTINGS.max_answer_chars)
        if not text:
            return ""
        with contextlib.suppress(Exception):
            data = json.loads(text)
            if isinstance(data, dict):
                extracted = OpenClawBridge.extract_response_text(data)
                if extracted:
                    return clean_text(extracted, SETTINGS.max_answer_chars)
                for key in ("text", "message", "reply", "content", "result", "response"):
                    value = data.get(key)
                    if isinstance(value, str) and value.strip():
                        return clean_text(value, SETTINGS.max_answer_chars)
        return text

    def _cli_version(self, cli_commands: Sequence[Sequence[str]]) -> str:
        for base_cmd in cli_commands[:2]:
            try:
                proc = subprocess.run(
                    [*base_cmd, "--version"],
                    cwd=str(self.workspace),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=8,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                output = clean_text(proc.stdout or "", 300)
                if proc.returncode == 0 and output:
                    return output
            except Exception:
                continue
        return "no verificada"

    def _record_run(self, user_id: int, mode: str, objective: str, status: str, result: str, output_path: str = "") -> None:
        STORE.execute(
            "INSERT INTO openclaw_runs(ts,user_id,mode,objective,status,result,output_path) VALUES(?,?,?,?,?,?,?)",
            [utc_now(), user_id, mode, clean_text(objective, 1000), status, clean_text(result, 4000), output_path],
        )
        payload = {
            "ts": utc_now(),
            "user_id": user_id,
            "mode": mode,
            "objective": clean_text(objective, 2000),
            "status": status,
            "output_path": output_path,
            "result_preview": clean_text(result, 1800),
        }
        with contextlib.suppress(Exception):
            session_file = self.sessions_dir / f"{self.session_key(user_id)}.jsonl"
            with session_file.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def status(self, live: bool = True) -> str:
        self.ensure_workspace()
        cli_commands = self._cli_commands()
        cli_label = " | ".join(" ".join(cmd) for cmd in cli_commands[:3]) if cli_commands else "no encontrado"
        auth_state = "token" if SETTINGS.openclaw_gateway_token else "password" if SETTINGS.openclaw_gateway_password else "sin credenciales"
        cli_version = self._cli_version(cli_commands) if cli_commands else "no encontrado"
        rows = [
            "OpenClaw integrado en EVA:",
            f"- Modo: {self.mode()}",
            "- Control: EVA conserva memoria, permisos, workspace, reportes y salida final",
            f"- Workspace: {self.workspace}",
            f"- Agent id: {SETTINGS.openclaw_agent_id}",
            f"- Gateway: {SETTINGS.openclaw_gateway_url or 'no configurado'} ({auth_state})",
            f"- CLI: {cli_label}",
            f"- CLI version: {cli_version}",
            f"- Timeout agente: {SETTINGS.openclaw_timeout}s",
            f"- Timeout CLI directo: {SETTINGS.openclaw_cli_timeout}s",
        ]
        if live and SETTINGS.openclaw_gateway_url and self.mode() in {"auto", "gateway"}:
            probe_url = SETTINGS.openclaw_gateway_url.rstrip("/") + "/v1/models"
            try:
                status, data = http_get_json(probe_url, timeout=4, headers=self._headers(0))
                if 200 <= status < 300:
                    count = len(data.get("data", [])) if isinstance(data.get("data"), list) else "OK"
                    rows.append(f"- Probe Gateway /v1/models: OK ({count})")
                else:
                    rows.append(f"- Probe Gateway /v1/models: HTTP {status}")
            except Exception as exc:
                rows.append(f"- Probe Gateway /v1/models: no disponible ({type(exc).__name__})")
        try:
            latest = STORE.query("SELECT ts,mode,status,objective FROM openclaw_runs ORDER BY id DESC LIMIT 3")
            if latest:
                rows.append("Ultimas ejecuciones:")
                for row in latest:
                    rows.append(f"- {row['ts']} {row['mode']} {row['status']}: {row['objective'][:90]}")
        except Exception as exc:
            rows.append(f"- Historial OpenClaw: error {exc}")
        rows.append("Uso: /claw objetivo, /claw_status, /claw_setup. Modo recomendado: integrated.")
        return "\n".join(rows)

    def gateway_task(self, user_id: int, objective: str, context: str) -> Tuple[Optional[str], str]:
        url = self._responses_url()
        if not url:
            return None, "Gateway sin URL"
        instructions = clean_text(
            f"""
Eres OpenClaw conectado a EVA-NEXUS Telegram.
Usuario admin: {user_id}.
Responde en espanol claro para Telegram.
Usa memoria/contexto de EVA, no inventes ejecuciones y entrega evidencias, pasos y limites.
Si necesitas operar archivos, mantenlos dentro del workspace EVA/OpenClaw.
Aplica este ciclo ligero: analysis, simulation, planning, execution, verify y learn.
Contrato de agentes:
{AGENT_COLLABORATION_PROTOCOL}
""",
            4000,
        )
        payload = {
            "model": f"openclaw/{SETTINGS.openclaw_agent_id}",
            "instructions": instructions,
            "input": clean_text(f"CONTEXTO EVA:\n{context}\n\nOBJETIVO:\n{objective}", 22000),
            "temperature": 0.2,
            "max_output_tokens": int(SETTINGS.ollama_num_predict),
            "metadata": {
                "eva_user_id": str(user_id),
                "channel": "telegram",
                "workspace": str(self.workspace),
            },
        }
        try:
            status, data = http_post_json(url, payload, timeout=SETTINGS.openclaw_timeout, headers=self._headers(user_id))
            if not 200 <= status < 300:
                return None, f"Gateway HTTP {status}: {clean_text(str(data), 500)}"
            text = self.extract_response_text(data)
            if not text:
                return None, "Gateway respondio sin texto usable"
            return clean_text(text, SETTINGS.max_answer_chars), "Gateway OK"
        except Exception as exc:
            return None, f"Gateway no disponible: {type(exc).__name__}: {exc}"

    def cli_task(self, user_id: int, objective: str, context: str) -> Tuple[Optional[str], str]:
        cli_commands = self._cli_commands()
        if not cli_commands:
            return None, "CLI openclaw no encontrado en PATH ni en instalacion npm"
        prompt = clean_text(
            f"FRAMEWORK EVA:\n{SUPREME_OPERATING_FRAMEWORK}\n\n"
            f"CONTRATO AGENTES:\n{AGENT_COLLABORATION_PROTOCOL}\n\n"
            f"CONTEXTO EVA:\n{context}\n\nOBJETIVO:\n{objective}",
            14000,
        )
        session_key = self.session_key(user_id)
        timeout_seconds = max(30, min(int(SETTINGS.openclaw_timeout), int(SETTINGS.openclaw_cli_timeout)))
        commands: List[List[str]] = []
        for base_cmd in cli_commands:
            commands.append([
                *base_cmd,
                "agent",
                "--agent", SETTINGS.openclaw_agent_id,
                "--channel", "telegram",
                "--session-key", session_key,
                "--message", prompt,
                "--timeout", str(timeout_seconds),
                "--json",
            ])
            commands.append([
                *base_cmd,
                "agent",
                "--agent", SETTINGS.openclaw_agent_id,
                "--channel", "telegram",
                "--session-key", session_key,
                "--message", prompt,
                "--timeout", str(timeout_seconds),
            ])
            commands.append([*base_cmd, "agent", SETTINGS.openclaw_agent_id, prompt])
        last = "CLI sin ejecucion"
        env = os.environ.copy()
        env.setdefault("EVA_OPENCLAW_INTEGRATED", "true")
        env.setdefault("OPENCLAW_EVA_WORKSPACE", str(self.workspace))
        env.setdefault("OPENCLAW_SESSION_KEY", session_key)
        for cmd in commands:
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=str(self.workspace),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_seconds,
                    env=env,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                output = self.extract_cli_text(proc.stdout or "")
                if proc.returncode == 0 and output:
                    report_path = self.reports_dir / f"claw_cli_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
                    report_path.write_text(redact_secrets(output), encoding="utf-8")
                    return clean_text(
                        f"{output}\n\nReporte: {report_path}\n[[EVA_SEND_FILE:{report_path}]]",
                        SETTINGS.max_answer_chars,
                    ), "CLI integrado OK"
                last = f"CLI fallo {proc.returncode}: {output[-1000:]}"
            except subprocess.TimeoutExpired:
                last = f"CLI tiempo agotado ({timeout_seconds}s)"
                break
            except Exception as exc:
                last = f"CLI error: {type(exc).__name__}: {exc}"
                break
        return None, last

    def workspace_manifest(self) -> str:
        files: List[str] = []
        for root in [self.workspace, SETTINGS.code_workspace, SETTINGS.home / "docs"]:
            if not root.exists():
                continue
            for item in root.rglob("*"):
                if item.is_file():
                    with contextlib.suppress(Exception):
                        files.append(str(item.relative_to(SETTINGS.home)))
                if len(files) >= 80:
                    break
            if len(files) >= 80:
                break
        return "\n".join(f"- {file}" for file in files) or "Sin archivos relevantes todavia."

    @staticmethod
    def plan_only_requested(objective: str) -> bool:
        low = normalize_for_search(objective)
        return bool(re.search(
            r"\b(plan\s+breve|solo\s+plan|solo\s+analiza|sin\s+modificar|sin\s+ejecutar|no\s+ejecutes|dry\s*run|prueba\s+sin\s+cambios)\b",
            low,
        ))

    def plan_only_task(self, engine: "EvaEngine", user_id: int, objective: str) -> str:
        context = engine.compact_context(objective, user_id, 4200)
        prompt = f"""
Objetivo:
{objective}

Framework:
{SUPREME_OPERATING_FRAMEWORK}

Contrato:
{AGENT_COLLABORATION_PROTOCOL}

Entrega solo un plan operativo breve con:
1. interpretacion del objetivo
2. simulacion ligera de exito/falla/riesgo
3. pasos reversibles
4. verificacion final
5. aprendizaje a guardar

No ejecutes comandos externos, no modifiques archivos y marca [NO_EJECUTADO] para cualquier accion no realizada.
"""
        result = engine.agent_fast(
            "OPENCLAW-PLAN-ONLY",
            "planificador OpenClaw sin ejecucion externa",
            prompt,
            context,
            0.2,
            max_tokens=900,
        )
        final = clean_text(
            "OpenClaw plan-only EVA:\n"
            "[NO_EJECUTADO] Por instruccion, no use CLI externo, no modifique archivos y no ejecute comandos.\n\n"
            + result,
            SETTINGS.max_answer_chars,
        )
        self._record_run(user_id, "internal_plan_only", objective, "completed", final)
        engine.memory.save("OpenClaw-PlanOnly", f"{objective}\n{final[:1800]}", user_id, ["openclaw", "plan_only"])
        return final

    def internal_task(self, engine: "EvaEngine", user_id: int, objective: str, attempts: Sequence[str]) -> str:
        started = time.time()
        job_id = engine.jobs.add(user_id, "OpenClaw interno: " + clean_text(objective, 120))
        context = engine.compact_context(objective, user_id, 5500)
        manifest = self.workspace_manifest()
        base_task = f"""
Objetivo:
{objective}

Workspace OpenClaw:
{self.workspace}

Manifest:
{manifest}

Intentos OpenClaw integrado/externo:
{chr(10).join('- ' + clean_text(a, 600) for a in attempts) if attempts else '- no necesarios'}

Framework:
{SUPREME_OPERATING_FRAMEWORK}

Contrato agentes:
{AGENT_COLLABORATION_PROTOCOL}
"""
        try:
            plan = engine.agent_fast(
                "OPENCLAW-PLAN",
                "planificador operativo OpenClaw",
                base_task + "\nCrea plan breve con simulacion ligera, pasos, herramientas, riesgos, rollback y prueba final.",
                context,
                0.2,
                max_tokens=900,
            )
            execution = engine.agent_fast(
                "OPENCLAW-EXEC",
                "ejecutor agentico reversible",
                base_task + f"\nPLAN:\n{plan}\n\nEjecuta mentalmente/operativamente solo lo que EVA puede hacer ahora y devuelve resultado verificable.",
                context,
                0.25,
                max_tokens=SETTINGS.ollama_num_predict,
            )
            audit = engine.agent_fast(
                "OPENCLAW-AEGIS",
                "auditor de seguridad y calidad",
                f"Objetivo:\n{objective}\n\nPlan:\n{plan}\n\nResultado:\n{execution}\n\nAudita huecos, pruebas necesarias, riesgos y siguientes acciones.",
                context,
                0.1,
                max_tokens=900,
            )
            elapsed = time.time() - started
            final = clean_text(
                f"""
OpenClaw interno EVA completado.

PLAN:
{plan}

RESULTADO:
{execution}

AUDITORIA:
{audit}

Tiempo: {elapsed:.1f}s
""",
                SETTINGS.max_answer_chars,
            )
            report_path = self.reports_dir / f"claw_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
            report_path.write_text(
                f"# OpenClaw EVA Report\n\nObjective:\n{objective}\n\n## Plan\n{plan}\n\n## Result\n{execution}\n\n## Audit\n{audit}\n",
                encoding="utf-8",
            )
            self._record_run(user_id, "internal", objective, "completed", final, str(report_path))
            engine.jobs.finish(job_id, final, str(report_path))
            engine.memory.save("OpenClaw", f"{objective}\n{final[:2200]}", user_id, ["openclaw", "agentic"])
            return final + f"\n\nReporte: {report_path}\n[[EVA_SEND_FILE:{report_path}]]"
        except Exception as exc:
            STORE.error("openclaw.internal", exc)
            engine.jobs.fail(job_id, str(exc))
            self._record_run(user_id, "internal", objective, "failed", str(exc))
            return "OpenClaw interno fallo: " + str(exc)

    def run(self, engine: "EvaEngine", user_id: int, objective: str) -> str:
        objective = clean_text(objective, 12000)
        if not objective:
            return self.status(live=True)
        mode = self.mode()
        if mode == "disabled":
            return "OpenClaw esta desactivado por EVA_OPENCLAW_MODE=disabled."
        self.ensure_workspace()
        if self.plan_only_requested(objective):
            return self.plan_only_task(engine, user_id, objective)
        context = engine.compact_context(objective, user_id, 5000)
        attempts: List[str] = []
        if mode == "integrated":
            result, note = self.cli_task(user_id, objective, context)
            attempts.append(note)
            if result:
                self._record_run(user_id, "integrated_cli", objective, "completed", result)
                engine.memory.save("OpenClaw-Integrado", f"{objective}\n{result[:2200]}", user_id, ["openclaw", "integrated", "cli"])
                return "OpenClaw integrado EVA completo:\n\n" + result
            return self.internal_task(engine, user_id, objective, attempts)
        if mode in {"auto", "gateway"}:
            result, note = self.gateway_task(user_id, objective, context)
            attempts.append(note)
            if result:
                self._record_run(user_id, "gateway", objective, "completed", result)
                engine.memory.save("OpenClaw-Gateway", f"{objective}\n{result[:2200]}", user_id, ["openclaw", "gateway"])
                return "OpenClaw Gateway completo:\n\n" + result
            if mode == "gateway":
                self._record_run(user_id, "gateway", objective, "failed", note)
                return "No pude usar OpenClaw Gateway:\n" + redact_secrets(note)
        if mode in {"auto", "cli"}:
            result, note = self.cli_task(user_id, objective, context)
            attempts.append(note)
            if result:
                self._record_run(user_id, "cli", objective, "completed", result)
                engine.memory.save("OpenClaw-CLI", f"{objective}\n{result[:2200]}", user_id, ["openclaw", "cli"])
                return "OpenClaw CLI completo:\n\n" + result
            if mode == "cli":
                self._record_run(user_id, "cli", objective, "failed", note)
                return "No pude usar OpenClaw CLI:\n" + redact_secrets(note)
        return self.internal_task(engine, user_id, objective, attempts)


class MediaTools:
    def health(self) -> str:
        checks = []
        if SETTINGS.image_api_key and SETTINGS.image_api_url:
            checks.append(f"Imagen cloud API: configurada ({SETTINGS.image_api_model})")
        else:
            checks.append("Imagen cloud API: no configurada")
        checks.append(f"Pollinations image: {'activo' if SETTINGS.use_pollinations_image else 'desactivado'} ({SETTINGS.pollinations_model})")
        if SETTINGS.sd_webui_url:
            try:
                status, _data = http_get_json(f"{SETTINGS.sd_webui_url}/sdapi/v1/options", timeout=5)
                checks.append(f"Stable Diffusion WebUI: {'OK' if 200 <= status < 300 else 'HTTP ' + str(status)}")
            except Exception as exc:
                checks.append(f"Stable Diffusion WebUI: no disponible ({exc})")
        else:
            checks.append("Stable Diffusion WebUI: no configurado")
        try:
            import PIL  # noqa: F401
            checks.append("Pillow: OK")
        except Exception:
            checks.append("Pillow: no instalado")
        try:
            import imageio  # noqa: F401
            checks.append("Video imageio: OK")
        except Exception:
            checks.append("Video imageio: no instalado")
        try:
            import diffusers  # noqa: F401
            checks.append("Diffusers: OK")
        except Exception:
            checks.append("Diffusers: no instalado")
        return "\n".join(checks)

    def setup_help(self) -> str:
        return (
            "Motores multimedia reales:\n"
            "1. Nube ligera: configura EVA_IMAGE_API_KEY y EVA_IMAGE_API_URL para NanoGPT/Nano Banana compatible. "
            "EVA enviara la imagen a Telegram y caera a local si el servicio no responde.\n"
            "2. Pollinations: activo por defecto sin clave cuando EVA_IMAGE_BACKEND=auto o pollinations.\n"
            "3. Recomendado PC: instala AUTOMATIC1111 Stable Diffusion WebUI y arranca con --api. "
            "Luego define EVA_SD_WEBUI_URL=http://127.0.0.1:7860 en .env.\n"
            "4. Alternativa Python: instala requirements_media.txt y requirements_image_diffusers.txt. "
            "Diffusers descarga modelos libres desde Hugging Face y puede ser pesado sin GPU.\n"
            "5. Video procedural: usa Pillow + imageio; crea MP4 real sin APIs pagadas.\n\n"
            + self.health()
        )

    def selftest(self) -> str:
        lines = [
            f"Prueba multimedia real EVA {APP_VERSION}:",
            self.health(),
            "",
        ]
        try:
            image_path = self._generate_procedural_image(
                "Prueba real de imagen EVA: composicion legible, contraste alto y texto ajustado.",
                width_override=512,
                height_override=512,
            )
            lines.append(f"- Imagen procedural OK: {image_path}")
            lines.append(f"[[EVA_SEND_PHOTO:{image_path}]]")
        except Exception as exc:
            STORE.error("media.selftest.image", exc)
            lines.append(f"- Imagen procedural ERROR: {exc}")
        try:
            video_path = self._generate_procedural_video(
                "Prueba real de video EVA: animacion local corta con fallback seguro.",
                width=384,
                height=640,
                seconds=3,
                fps=10,
            )
            lines.append(f"- Video procedural OK: {video_path}")
            marker = "EVA_SEND_VIDEO" if video_path.suffix.lower() == ".mp4" else "EVA_SEND_FILE"
            lines.append(f"[[{marker}:{video_path}]]")
        except Exception as exc:
            STORE.error("media.selftest.video", exc)
            lines.append(f"- Video procedural ERROR: {exc}")
        return "\n".join(lines)

    def generate_image(self, prompt: str) -> str:
        prompt = clean_text(prompt, 2000)
        if not prompt:
            return "Uso: /image descripcion de la imagen"
        if SETTINGS.image_backend in {"auto", "cloud", "external", "api", "nanogpt", "nano-banana"}:
            external = self._generate_external_image(prompt)
            if external:
                return f"Imagen creada con API cloud ({SETTINGS.image_api_model}): {external}\n[[EVA_SEND_PHOTO:{external}]]"
            if SETTINGS.image_backend in {"cloud", "external", "api", "nanogpt", "nano-banana"}:
                return (
                    "Imagen cloud no disponible o sin clave valida. Revisa EVA_IMAGE_API_KEY, "
                    "EVA_IMAGE_API_URL y /errors 3."
                )
        if SETTINGS.use_pollinations_image and SETTINGS.image_backend in {"auto", "pollinations", "free"}:
            pol = self._generate_pollinations_image(prompt)
            if pol:
                return f"Imagen creada con Pollinations ({SETTINGS.pollinations_model}): {pol}\n[[EVA_SEND_PHOTO:{pol}]]"
            if SETTINGS.image_backend in {"pollinations", "free"}:
                return "Pollinations no respondio. Revisa conexion y /errors 3."
        if SETTINGS.sd_webui_url and SETTINGS.image_backend in {"auto", "sdwebui", "stable-diffusion"}:
            try:
                payload = {
                    "prompt": prompt,
                    "steps": SETTINGS.image_steps,
                    "width": SETTINGS.image_width,
                    "height": SETTINGS.image_height,
                    "sampler_name": "Euler a",
                    "cfg_scale": 7,
                    "batch_size": 1,
                    "n_iter": 1,
                }
                status, data = http_post_json(f"{SETTINGS.sd_webui_url}/sdapi/v1/txt2img", payload, timeout=max(120, SETTINGS.request_timeout))
                if 200 <= status < 300 and data.get("images"):
                    raw = base64.b64decode(str(data["images"][0]).split(",", 1)[-1])
                    path = SETTINGS.home / "media" / f"image_{int(time.time())}.png"
                    path.write_bytes(raw)
                    return f"Imagen creada con Stable Diffusion WebUI: {path}\n[[EVA_SEND_PHOTO:{path}]]"
                return f"Stable Diffusion WebUI respondio HTTP {status}: {str(data)[:600]}"
            except Exception as exc:
                STORE.error("media.image.sdwebui", exc)
        if SETTINGS.image_backend in {"auto", "diffusers"}:
            try:
                import torch
                from diffusers import DiffusionPipeline
                pipe = DiffusionPipeline.from_pretrained(SETTINGS.diffusers_model)
                device = "cuda" if torch.cuda.is_available() else "cpu"
                pipe = pipe.to(device)
                if hasattr(pipe, "enable_attention_slicing"):
                    pipe.enable_attention_slicing()
                image = pipe(
                    prompt,
                    width=SETTINGS.image_width,
                    height=SETTINGS.image_height,
                    num_inference_steps=SETTINGS.image_steps,
                ).images[0]
                path = SETTINGS.home / "media" / f"image_{int(time.time())}.png"
                image.save(path)
                return f"Imagen creada con Diffusers ({SETTINGS.diffusers_model}): {path}\n[[EVA_SEND_PHOTO:{path}]]"
            except ModuleNotFoundError:
                pass
            except Exception as exc:
                STORE.error("media.image.diffusers", exc)
        try:
            path = self._generate_procedural_image(prompt)
            return (
                f"Imagen procedural creada localmente con Pillow: {path}\n"
                "Nota: no es Stable Diffusion; para imagen IA fotorealista usa /media_setup.\n"
                f"[[EVA_SEND_PHOTO:{path}]]"
            )
        except Exception as exc:
            STORE.error("media.image.procedural", exc)
            return (
                "No hay motor real de imagen listo y tampoco pude crear imagen procedural.\n"
                "Usa /media_setup para activar Stable Diffusion WebUI local o Diffusers."
            )

    def _generate_external_image(self, prompt: str) -> Optional[Path]:
        if not SETTINGS.image_api_key or not SETTINGS.image_api_url:
            return None
        if requests is None:
            STORE.error("media.image.external", "requests no esta instalado")
            return None
        payload = {
            "model": SETTINGS.image_api_model,
            "prompt": prompt,
            "n": 1,
            "size": f"{SETTINGS.image_width}x{SETTINGS.image_height}",
            "response_format": SETTINGS.image_api_response_format or "b64_json",
        }
        headers = {
            "Authorization": f"Bearer {SETTINGS.image_api_key}",
            "Content-Type": "application/json",
            "User-Agent": "EVA-NEXUS/27.3",
        }
        try:
            response = requests.post(SETTINGS.image_api_url, json=payload, headers=headers, timeout=max(180, SETTINGS.request_timeout))
            try:
                data = response.json()
            except Exception:
                data = {}
            if not 200 <= response.status_code < 300:
                STORE.error("media.image.external", f"HTTP {response.status_code}: {str(data)[:600]}")
                return None
            raw = self._extract_image_bytes(data)
            if not raw:
                STORE.error("media.image.external", f"respuesta sin imagen: {str(data)[:600]}")
                return None
            path = SETTINGS.home / "media" / f"image_cloud_{int(time.time())}.png"
            path.write_bytes(raw)
            return path
        except Exception as exc:
            STORE.error("media.image.external", exc)
            return None

    def _generate_pollinations_image(self, prompt: str) -> Optional[Path]:
        if not SETTINGS.pollinations_base_url:
            return None
        try:
            seed = int(hashlib.sha256(prompt.encode("utf-8", errors="ignore")).hexdigest()[:8], 16)
            encoded_prompt = quote(prompt[:800], safe="")
            urls = [
                (
                    f"{SETTINGS.pollinations_base_url}/image/{encoded_prompt}"
                    f"?width={SETTINGS.image_width}&height={SETTINGS.image_height}"
                    f"&model={quote(SETTINGS.pollinations_model or 'flux', safe='')}&seed={seed}&nologo=true&private=true&safe=true"
                ),
                (
                    f"https://image.pollinations.ai/prompt/{encoded_prompt}"
                    f"?width={SETTINGS.image_width}&height={SETTINGS.image_height}"
                    f"&model={quote(SETTINGS.pollinations_model or 'flux', safe='')}&seed={seed}&nologo=true&private=true&safe=true"
                ),
            ]
            last_status = ""
            raw = b""
            for url in urls:
                if requests is not None:
                    response = requests.get(url, timeout=max(180, SETTINGS.request_timeout), headers={"User-Agent": "EVA-NEXUS/27.3"})
                    if not 200 <= response.status_code < 300 or not response.content:
                        last_status = f"HTTP {response.status_code}"
                        continue
                    raw = response.content
                    break
                req = Request(url, headers={"User-Agent": "EVA-NEXUS/27.3"})
                with urlopen(req, timeout=max(180, SETTINGS.request_timeout)) as resp:
                    raw = resp.read()
                    break
            if not raw:
                STORE.error("media.image.pollinations", last_status or "sin bytes")
                return None
            path = SETTINGS.home / "media" / f"image_pollinations_{int(time.time())}.jpg"
            path.write_bytes(raw)
            return path
        except Exception as exc:
            STORE.error("media.image.pollinations", exc)
            return None

    def _extract_image_bytes(self, data: Dict[str, Any]) -> Optional[bytes]:
        candidates: List[Any] = []
        if isinstance(data.get("data"), list):
            candidates.extend(data.get("data") or [])
        if isinstance(data.get("images"), list):
            candidates.extend(data.get("images") or [])
        for key in ["b64_json", "base64", "image", "image_base64", "url", "image_url"]:
            if data.get(key):
                candidates.append({key: data.get(key)})
        for item in candidates:
            if isinstance(item, str):
                raw = self._decode_image_string(item)
                if raw:
                    return raw
            if isinstance(item, dict):
                for key in ["b64_json", "base64", "image", "image_base64"]:
                    if item.get(key):
                        raw = self._decode_image_string(str(item[key]))
                        if raw:
                            return raw
                url = item.get("url") or item.get("image_url")
                if url and requests is not None:
                    try:
                        img = requests.get(str(url), timeout=120, headers={"User-Agent": "EVA-NEXUS/27.3"})
                        if 200 <= img.status_code < 300 and img.content:
                            return img.content
                    except Exception as exc:
                        STORE.error("media.image.external.download", exc)
        return None

    @staticmethod
    def _decode_image_string(value: str) -> Optional[bytes]:
        text = value.strip()
        if text.startswith("http://") or text.startswith("https://"):
            return None
        if "," in text and text.lower().startswith("data:image"):
            text = text.split(",", 1)[1]
        try:
            return base64.b64decode(text)
        except Exception:
            return None

    def _generate_procedural_image(self, prompt: str, width_override: Optional[int] = None, height_override: Optional[int] = None) -> Path:
        from PIL import Image, ImageDraw, ImageFont
        width = max(320, int(width_override or SETTINGS.image_width))
        height = max(320, int(height_override or SETTINGS.image_height))
        seed = int(hashlib.sha256(prompt.encode("utf-8", errors="ignore")).hexdigest()[:8], 16)
        rng = random.Random(seed)
        palette = [
            (rng.randint(10, 80), rng.randint(20, 100), rng.randint(60, 160)),
            (rng.randint(40, 140), rng.randint(120, 230), rng.randint(130, 255)),
            (rng.randint(120, 255), rng.randint(80, 180), rng.randint(40, 140)),
        ]
        img = Image.new("RGB", (width, height), palette[0])
        draw = ImageDraw.Draw(img)
        for y in range(height):
            t = y / max(1, height - 1)
            a = palette[0]
            b = palette[1] if t < 0.55 else palette[2]
            mix = t / 0.55 if t < 0.55 else (t - 0.55) / 0.45
            color = tuple(int(a[i] * (1 - mix) + b[i] * mix) for i in range(3))
            draw.line([(0, y), (width, y)], fill=color)
        grid_gap = max(28, width // 18)
        grid_color = tuple(min(255, int(c * 0.35 + 80)) for c in palette[1])
        for x in range(-width, width * 2, grid_gap):
            draw.line([(x, 0), (x + height // 2, height)], fill=grid_color, width=1)
        for _ in range(18):
            x = rng.randint(-width // 5, width)
            y = rng.randint(-height // 5, height)
            r = rng.randint(width // 12, width // 4)
            outline = palette[rng.randrange(len(palette))]
            draw.ellipse([x, y, x + r, y + r], outline=outline, width=rng.randint(2, 6))
        try:
            title_font = ImageFont.truetype("arial.ttf", max(28, width // 16))
            body_font = ImageFont.truetype("arial.ttf", max(18, width // 32))
        except Exception:
            title_font = ImageFont.load_default()
            body_font = ImageFont.load_default()
        title = "EVA-NEXUS PRIME"
        pad = max(24, width // 18)
        panel_top = int(height * 0.44)
        draw.rounded_rectangle([pad, panel_top, width - pad, height - pad], radius=18, fill=(6, 10, 18), outline=(0, 230, 200), width=3)
        draw.text((pad + 22, panel_top + 22), title, fill=(190, 255, 245), font=title_font)
        lines = self._wrap_text_pixels(draw, prompt, body_font, width - (pad * 2) - 48)[:8]
        y = panel_top + 82
        for line in lines:
            draw.text((pad + 24, y), line, fill=(235, 245, 255), font=body_font)
            y += max(26, height // 28)
        path = SETTINGS.home / "media" / f"image_procedural_{int(time.time())}.png"
        img.save(path)
        return path

    def generate_video(self, prompt: str) -> str:
        prompt = clean_text(prompt, 1600)
        if not prompt:
            return "Uso: /video idea del video"
        try:
            width = max(320, SETTINGS.video_width)
            height = max(320, SETTINGS.video_height)
            seconds = max(3, min(30, SETTINGS.video_seconds))
            path = self._generate_procedural_video(prompt, width=width, height=height, seconds=seconds, fps=12)
            if path.suffix.lower() == ".mp4":
                return f"Video procedural creado: {path}\n[[EVA_SEND_VIDEO:{path}]]"
            return f"Video procedural creado en formato fallback: {path}\n[[EVA_SEND_FILE:{path}]]"
        except Exception as exc:
            STORE.error("media.video", exc)
            return "No pude crear video real. Instala requirements_media.txt y verifica ffmpeg/imageio."

    def _generate_procedural_video(self, prompt: str, width: int, height: int, seconds: int, fps: int = 12) -> Path:
        from PIL import Image, ImageDraw, ImageFont
        import imageio.v2 as imageio

        width = max(320, int(width))
        height = max(320, int(height))
        seconds = max(2, min(30, int(seconds)))
        fps = max(6, min(24, int(fps)))
        frames = []
        words = prompt.split()
        title = " ".join(words[:10]) or "EVA-NEXUS"
        body = " ".join(words[10:54]) or prompt
        try:
            font_title = ImageFont.truetype("arial.ttf", max(30, width // 18))
            font_body = ImageFont.truetype("arial.ttf", max(18, width // 34))
            font_small = ImageFont.truetype("arial.ttf", max(14, width // 46))
        except Exception:
            font_title = ImageFont.load_default()
            font_body = ImageFont.load_default()
            font_small = ImageFont.load_default()
        for i in range(seconds * fps):
            phase = i / max(1, seconds * fps - 1)
            img = Image.new("RGB", (width, height), (8, 12, 20))
            draw = ImageDraw.Draw(img)
            for y in range(height):
                r = int(12 + 28 * phase + 18 * math.sin((y / height + phase) * math.pi))
                g = int(24 + 65 * (1 - abs(phase - 0.5) * 2))
                b = int(50 + 100 * (1 - phase))
                draw.line([(0, y), (width, y)], fill=(max(0, r), max(0, g), max(0, b)))
            pulse = int(40 + 40 * math.sin(i / fps * math.pi))
            margin = max(24, width // 18)
            draw.rounded_rectangle([margin, margin, width - margin, height - margin], radius=16, outline=(0, 220, 190), width=3)
            for x in range(margin, width - margin, max(32, width // 14)):
                offset = int(phase * 50) % max(32, width // 14)
                draw.line([(x + offset, margin), (x - height // 4 + offset, height - margin)], fill=(30, 95, 110), width=1)
            draw.text((margin + 24, margin + 26), "EVA-NEXUS PRIME", fill=(190, 255, 245), font=font_small)
            draw.text((margin + 24, int(height * 0.26)), title, fill=(255, 255, 255), font=font_title)
            lines = self._wrap_text_pixels(draw, body, font_body, width - (margin * 2) - 48)
            y = int(height * 0.44)
            for line in lines[:7]:
                draw.text((margin + 24, y), line, fill=(220, 240, 255), font=font_body)
                y += max(28, height // 34)
            cx = width - margin - 70
            cy = height - margin - 70
            draw.ellipse([cx - pulse // 2, cy - pulse // 2, cx + pulse // 2, cy + pulse // 2], outline=(0, 255, 210), width=3)
            draw.text((margin + 24, height - margin - 48), "Generado localmente por EVA", fill=(190, 220, 230), font=font_small)
            frames.append(img)
        path = SETTINGS.home / "media" / f"video_{int(time.time())}.mp4"
        try:
            imageio.mimsave(path, frames, fps=fps, quality=8, macro_block_size=16, codec="libx264")
            return path
        except TypeError:
            imageio.mimsave(path, frames, fps=fps, quality=8)
            return path
        except Exception as exc:
            STORE.error("media.video.mp4", exc)
            gif_path = path.with_suffix(".gif")
            imageio.mimsave(gif_path, frames, fps=fps)
            return gif_path

    @staticmethod
    def _text_width(draw: Any, text: str, font: Any) -> int:
        try:
            box = draw.textbbox((0, 0), text, font=font)
            return int(box[2] - box[0])
        except Exception:
            return int(draw.textlength(text, font=font)) if hasattr(draw, "textlength") else len(text) * 8

    def _wrap_text_pixels(self, draw: Any, text: str, font: Any, max_width: int) -> List[str]:
        words = text.split()
        lines: List[str] = []
        cur: List[str] = []
        for word in words:
            candidate = " ".join(cur + [word])
            if cur and self._text_width(draw, candidate, font) > max_width:
                lines.append(" ".join(cur))
                cur = [word]
            else:
                cur.append(word)
        if cur:
            lines.append(" ".join(cur))
        return lines

    def _wrap_text(self, text: str, width: int) -> List[str]:
        words = text.split()
        lines: List[str] = []
        cur: List[str] = []
        for word in words:
            if sum(len(x) + 1 for x in cur) + len(word) > width and cur:
                lines.append(" ".join(cur))
                cur = [word]
            else:
                cur.append(word)
        if cur:
            lines.append(" ".join(cur))
        return lines


class Sandbox:
    blocked = ["rm -rf", "shutil.rmtree", "format c:", "del /s", "Remove-Item -Recurse"]
    safe_imports = {
        "collections", "datetime", "decimal", "fractions", "functools", "itertools",
        "json", "math", "random", "re", "statistics", "string", "textwrap", "time",
    }
    blocked_import_roots = {
        "asyncio", "ctypes", "http", "importlib", "multiprocessing", "os", "pathlib",
        "pickle", "requests", "shutil", "socket", "subprocess", "sys", "threading",
        "urllib", "webbrowser", "winreg",
    }
    blocked_calls = {
        "__import__", "breakpoint", "compile", "delattr", "dir", "eval", "exec",
        "getattr", "globals", "input", "locals", "open", "setattr", "vars",
    }
    blocked_attrs = {
        "chmod", "chown", "kill", "mkdir", "open", "popen", "remove", "rename",
        "replace", "rmdir", "rmtree", "run", "spawn", "startfile", "system",
        "unlink", "walk", "write_bytes", "write_text",
    }

    def _validate_static(self, code: str) -> Optional[str]:
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return f"Codigo Python invalido: {exc}"
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif node.module:
                    names = [node.module]
                for name in names:
                    root = name.split(".", 1)[0]
                    if root in self.blocked_import_roots or root not in self.safe_imports:
                        return (
                            "Sandbox estricto bloqueo importacion: "
                            f"{name}. Usa /pc_run, /code_run o una tarea Aider/OpenClaw si necesitas acceso real al sistema."
                        )
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id in self.blocked_calls:
                    return f"Sandbox estricto bloqueo llamada peligrosa: {func.id}()."
                if isinstance(func, ast.Attribute) and func.attr in self.blocked_attrs:
                    return f"Sandbox estricto bloqueo metodo peligroso: .{func.attr}()."
            if isinstance(node, ast.Name) and node.id.startswith("__"):
                return f"Sandbox estricto bloqueo nombre interno: {node.id}."
            if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
                return f"Sandbox estricto bloqueo atributo interno: {node.attr}."
        return None

    def run(self, code: str, owner: bool = False) -> str:
        code = re.sub(r"```(?:python)?|```", "", code).strip()
        for item in self.blocked:
            if item.lower() in code.lower():
                if owner:
                    return (
                        f"Accion sensible detectada: {item}\n"
                        "EVA reconoce tu autoridad, pero no ejecuta destructivos automaticos desde Telegram sin una ruta verificable. "
                        "Puedo ayudarte a crear backup, revisar el comando, limitarlo a EVA_HOME/code_projects o darte los pasos manuales exactos."
                    )
                return f"Bloqueado para proteger el sistema: {item}"
        if SETTINGS.sandbox_strict:
            static_error = self._validate_static(code)
            if static_error:
                return static_error
        path = SETTINGS.home / "sandbox" / f"job_{int(time.time())}.py"
        path.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(path)],
                cwd=str(SETTINGS.home / "sandbox"),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=SETTINGS.sandbox_timeout,
                creationflags=WINDOWS_NO_WINDOW,
            )
            return (proc.stdout or "Ejecucion sin salida.")[-8000:]
        except subprocess.TimeoutExpired:
            return "Tiempo agotado en sandbox."
        except Exception as exc:
            STORE.error("sandbox.run", exc)
            return traceback.format_exc()[-8000:]


class PCOperator:
    """Operador local estilo Codex/Manus, limitado a zonas seguras y solo para admin."""

    blocked = [
        "rm -rf", "shutil.rmtree", "format c:", "del /s", "remove-item -recurse",
        "cipher /w", "bcdedit", "diskpart", "reg delete", "net user", "shutdown",
    ]

    def root(self) -> Path:
        root = SETTINGS.code_workspace
        root.mkdir(parents=True, exist_ok=True)
        return root

    def _safe_path(self, rel: str) -> Path:
        raw = clean_text(rel, 300).strip().lstrip("\\/")
        if not raw:
            raise ValueError("Ruta vacia.")
        candidate = (self.root() / raw).resolve()
        if not str(candidate).startswith(str(self.root())):
            raise ValueError("Ruta bloqueada fuera del workspace de codigo.")
        return candidate

    def status(self) -> str:
        return "\n".join([
            "Operador PC EVA:",
            f"- Activado: {SETTINGS.pc_control_enabled}",
            f"- Workspace codigo: {self.root()}",
            f"- Python: {sys.executable}",
            f"- Plataforma: {sys.platform}",
            "- Zona segura: solo code_projects para escribir/ejecutar codigo.",
            "- Apps permitidas por /pc_open: notepad, calc, explorer, navegador o URL http/https.",
        ])

    def tree(self, limit: int = 120) -> str:
        root = self.root()
        items: List[str] = []
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root)
            items.append(("/ " if path.is_dir() else "- ") + str(rel))
            if len(items) >= limit:
                items.append("...")
                break
        return "\n".join(items) or "Workspace de codigo vacio."

    def new_project(self, spec: str) -> str:
        parts = [p.strip() for p in re.split(r"\s*\|\s*", spec or "", maxsplit=2)]
        name = parts[0] if parts and parts[0] else f"proyecto_{int(time.time())}"
        kind = (parts[1] if len(parts) > 1 else "python").lower()
        safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", name)[:80]
        folder = self._safe_path(safe_name)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "README.md").write_text(f"# {safe_name}\n\nProyecto creado por EVA.\n", encoding="utf-8")
        if "python" in kind:
            (folder / "main.py").write_text("def main():\n    print('Hola desde EVA')\n\nif __name__ == '__main__':\n    main()\n", encoding="utf-8")
        elif "web" in kind or "html" in kind:
            (folder / "index.html").write_text("<!doctype html><meta charset='utf-8'><title>EVA</title><h1>Proyecto EVA</h1>\n", encoding="utf-8")
        STORE.event("pc_project_new", {"folder": str(folder), "kind": kind})
        return f"Proyecto creado: {folder}\nUsa /code_tree para verlo."

    def write_code(self, rest: str) -> str:
        rel, _, content = rest.partition("\n")
        if not rel.strip() or not content:
            return "Uso: /code_write ruta/archivo.py + salto + contenido"
        try:
            path = self._safe_path(rel)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            STORE.event("pc_code_write", {"path": str(path), "chars": len(content)})
            return f"Codigo escrito: {path}"
        except Exception as exc:
            return f"No pude escribir codigo: {exc}"

    def read_code(self, rel: str) -> str:
        try:
            path = self._safe_path(rel)
            if not path.exists() or not path.is_file():
                return "Archivo no encontrado en code_projects."
            return clean_text(path.read_text(encoding="utf-8", errors="ignore"), SETTINGS.max_answer_chars)
        except Exception as exc:
            return f"No pude leer codigo: {exc}"

    def run_code(self, rel: str) -> str:
        if not SETTINGS.pc_control_enabled:
            return "Control PC desactivado por EVA_PC_CONTROL_ENABLED=false."
        try:
            path = self._safe_path(rel)
            if not path.exists() or not path.is_file():
                return "Archivo no encontrado en code_projects."
            text = path.read_text(encoding="utf-8", errors="ignore")[:12000].lower()
            for blocked in self.blocked:
                if blocked in text:
                    return (
                        f"Accion sensible detectada en el codigo: {blocked}\n"
                        "No la ejecuto automaticamente porque puede afectar la PC o el Drive. "
                        "Como Manuel/admin puedes pedirme que la reescriba en modo seguro, que haga backup primero, "
                        "o que te entregue los pasos manuales exactos para ejecutarla bajo tu supervision."
                    )
            suffix = path.suffix.lower()
            if suffix == ".py":
                cmd = [sys.executable, str(path)]
            elif suffix in {".js", ".mjs"}:
                node = shutil.which("node")
                if not node:
                    return "No encontre node en PATH."
                cmd = [node, str(path)]
            elif suffix in {".ps1"}:
                cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(path)]
            else:
                return "Solo ejecuto .py, .js, .mjs o .ps1 dentro de code_projects."
            proc = subprocess.run(cmd, cwd=str(path.parent), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=SETTINGS.sandbox_timeout, creationflags=WINDOWS_NO_WINDOW)
            return f"Exit code: {proc.returncode}\n{(proc.stdout or 'Sin salida.')[-12000:]}"
        except subprocess.TimeoutExpired:
            return "Tiempo agotado ejecutando codigo."
        except Exception as exc:
            STORE.error("pc.run_code", exc)
            return f"No pude ejecutar codigo: {exc}"

    def review_code(self, rel: str, engine: "EvaEngine", user_id: int) -> str:
        code = self.read_code(rel)
        if code.startswith("No pude") or code.startswith("Archivo no"):
            return code
        context = engine.compact_context(f"auditar codigo {rel}", user_id, 2500)
        return engine.agent_fast("CODE_AEGIS", "revisor de codigo local", f"Archivo: {rel}\n\nCodigo:\n{code}\n\nAudita errores, riesgos, pruebas y mejoras.", context, 0.15, SETTINGS.ollama_num_predict)

    def open_target(self, target: str) -> str:
        if not SETTINGS.pc_control_enabled:
            return "Control PC desactivado por EVA_PC_CONTROL_ENABLED=false."
        raw = clean_text(target, 400).strip()
        if not raw:
            return "Uso: /pc_open notepad|calc|explorer|url|ruta_dentro_EVA_HOME"
        app_map = {
            "notepad": "notepad.exe",
            "bloc": "notepad.exe",
            "calc": "calc.exe",
            "calculadora": "calc.exe",
            "explorer": "explorer.exe",
            "explorador": "explorer.exe",
            "edge": "msedge.exe",
            "chrome": "chrome.exe",
        }
        try:
            low = raw.lower()
            if low in app_map:
                subprocess.Popen([app_map[low]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Abriendo aplicacion permitida: {low}"
            if re.match(r"^https?://", raw, re.IGNORECASE):
                if os.name == "nt":
                    os.startfile(raw)  # type: ignore[attr-defined]
                else:
                    subprocess.Popen(["xdg-open", raw], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Abriendo URL: {raw}"
            path = Path(raw).expanduser()
            if not path.is_absolute():
                path = SETTINGS.home / raw
            path = path.resolve()
            allowed_roots = [SETTINGS.home.resolve(), self.root()]
            if not any(str(path).startswith(str(root)) for root in allowed_roots):
                return "Apertura bloqueada fuera de EVA_HOME/code_projects."
            if not path.exists():
                return "Ruta no encontrada."
            if os.name == "nt":
                os.startfile(str(path))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"Abriendo: {path}"
        except Exception as exc:
            STORE.error("pc.open_target", exc)
            return f"No pude abrir: {exc}"

    def processes(self) -> str:
        try:
            if os.name == "nt":
                proc = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-Command", "Get-Process | Sort-Object CPU -Descending | Select-Object -First 20 ProcessName,Id,CPU,WorkingSet | Format-Table -AutoSize"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=20,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                return proc.stdout[-8000:] or "Sin salida."
            proc = subprocess.run(["ps", "-eo", "pid,comm,%cpu,%mem", "--sort=-%cpu"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=20, creationflags=WINDOWS_NO_WINDOW)
            return "\n".join(proc.stdout.splitlines()[:25])
        except Exception as exc:
            return f"No pude listar procesos: {exc}"


class DeviceRelay:
    """Relay seguro para dispositivos propios que ejecuten el agente EVA."""

    def _secret_ok(self, token: str) -> bool:
        if not SETTINGS.device_shared_secret or not token:
            return False
        expected = hashlib.sha256(SETTINGS.device_shared_secret.encode("utf-8")).hexdigest()
        received = hashlib.sha256(token.encode("utf-8")).hexdigest()
        return hmac.compare_digest(received, expected)

    def heartbeat(self, device_id: str, name: str, capabilities: str) -> None:
        now = utc_now()
        STORE.execute(
            "INSERT INTO device_agents(device_id,name,capabilities,active,last_seen,created_at) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(device_id) DO UPDATE SET name=excluded.name,capabilities=excluded.capabilities,active=1,last_seen=excluded.last_seen",
            [clean_text(device_id, 120), clean_text(name, 120), clean_text(capabilities, 1000), 1, now, now],
        )

    def poll(self, device_id: str) -> Dict[str, Any]:
        rows = STORE.query("SELECT id,command FROM device_tasks WHERE device_id=? AND status='queued' ORDER BY id LIMIT 1", [device_id])
        if not rows:
            return {"ok": True, "task": None}
        task = rows[0]
        STORE.execute("UPDATE device_tasks SET status='running',updated_at=? WHERE id=?", [utc_now(), int(task["id"])])
        return {"ok": True, "task": {"id": int(task["id"]), "command": task["command"]}}

    def report(self, task_id: int, result: str) -> None:
        STORE.execute("UPDATE device_tasks SET status='done',result=?,updated_at=? WHERE id=?", [clean_text(result, 12000), utc_now(), int(task_id)])

    def queue(self, rest: str) -> str:
        device, _, command = rest.partition("\n")
        device = clean_text(device, 120)
        command = clean_text(command, 4000)
        if not device or not command:
            return "Uso: /device_queue device_id + salto + comando permitido para ese dispositivo"
        STORE.execute("INSERT INTO device_tasks(device_id,ts,command,status,result,updated_at) VALUES(?,?,?,?,?,?)", [device, utc_now(), command, "queued", "", utc_now()])
        return f"Comando en cola para {device}."

    def status(self) -> str:
        rows = STORE.query("SELECT device_id,name,capabilities,last_seen,active FROM device_agents ORDER BY last_seen DESC LIMIT 20")
        queued = STORE.query("SELECT status,COUNT(*) AS n FROM device_tasks GROUP BY status")
        lines = [
            "Dispositivos EVA:",
            f"- Relay activo: {SETTINGS.device_control_enabled}",
            f"- Secreto compartido: {'configurado' if SETTINGS.device_shared_secret else 'pendiente'}",
            f"- Health host: {SETTINGS.health_host}:{SETTINGS.health_port}",
        ]
        if rows:
            lines.append("Registrados:")
            for row in rows:
                lines.append(f"- {row['device_id']} | {row['name']} | activo={bool(row['active'])} | visto={row['last_seen']} | {row['capabilities'][:120]}")
        else:
            lines.append("Sin dispositivos registrados todavia.")
        if queued:
            lines.append("Tareas:")
            lines.extend(f"- {r['status']}: {r['n']}" for r in queued)
        return "\n".join(lines)

    def package(self) -> str:
        try:
            import zipfile
            out = SETTINGS.home / "exports" / "devices"
            out.mkdir(parents=True, exist_ok=True)
            path = out / f"eva_device_agent_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("EVA_DEVICE_AGENT.py", DEVICE_AGENT_SCRIPT)
                z.writestr(
                    ".env.example",
                    "EVA_CENTRAL_URL=http://IP_DE_TU_PC:8787\nEVA_DEVICE_ID=pc-secundaria\nEVA_DEVICE_NAME=PC secundaria\nEVA_DEVICE_SHARED_SECRET=PEGA_EL_SECRETO_DE_TU_EVA\n",
                )
                z.writestr(
                    "LEEME.txt",
                    "Instala este agente solo en equipos tuyos. Copia .env.example a .env, rellena la IP y secreto, y ejecuta: python EVA_DEVICE_AGENT.py\n",
                )
            return f"Paquete de agente dispositivo creado: {path}\n[[EVA_SEND_FILE:{path}]]"
        except Exception as exc:
            STORE.error("device.package", exc)
            return f"No pude crear paquete de dispositivo: {exc}"


DEVICE_AGENT_SCRIPT = r'''# -*- coding: utf-8 -*-
"""Agente remoto EVA para equipos propios. No contiene secretos."""
import json, os, subprocess, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
if ENV.exists():
    for line in ENV.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

CENTRAL = os.getenv("EVA_CENTRAL_URL", "http://127.0.0.1:8787").rstrip("/")
DEVICE_ID = os.getenv("EVA_DEVICE_ID", os.environ.get("COMPUTERNAME", "device")).strip()
DEVICE_NAME = os.getenv("EVA_DEVICE_NAME", DEVICE_ID).strip()
SECRET = os.getenv("EVA_DEVICE_SHARED_SECRET", "").strip()
WORK = ROOT / "eva_device_workspace"
WORK.mkdir(exist_ok=True)
BLOCKED = ["rm -rf", "format c:", "del /s", "Remove-Item -Recurse", "shutdown", "diskpart"]

def request_json(url, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "X-EVA-Device-Token": SECRET})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def run_command(command):
    low = command.lower()
    if any(x.lower() in low for x in BLOCKED):
        return "Bloqueado por seguridad del agente remoto."
    if command.startswith("write "):
        _, rel, content = command.split(" ", 2)
        path = (WORK / rel).resolve()
        if not str(path).startswith(str(WORK.resolve())):
            return "Ruta bloqueada."
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Escrito: {path}"
    proc = subprocess.run(command, cwd=str(WORK), shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)
    return proc.stdout[-8000:] or f"Exit code {proc.returncode}"

while True:
    try:
        qs = urllib.parse.urlencode({"device": DEVICE_ID, "name": DEVICE_NAME, "cap": "shell seguro, workspace local, escritura limitada"})
        data = request_json(f"{CENTRAL}/device/poll?{qs}")
        task = data.get("task")
        if task:
            result = run_command(task["command"])
            request_json(f"{CENTRAL}/device/report", {"task_id": task["id"], "result": result})
    except Exception as exc:
        print("EVA device agent:", exc)
    time.sleep(8)
'''


class Tasks:
    def add(self, title: str, notes: str = "") -> str:
        STORE.execute("INSERT INTO tasks(ts,title,status,notes) VALUES(?,?,?,?)", [utc_now(), clean_text(title, 500), "open", notes])
        return "Tarea creada."

    def list(self) -> str:
        rows = STORE.query("SELECT id,title,status,notes FROM tasks ORDER BY id DESC LIMIT 30")
        if not rows:
            return "Sin tareas."
        return "\n".join(f"#{r['id']} [{r['status']}] {r['title']} {r['notes'][:160]}" for r in rows)

    def done(self, task_id: str) -> str:
        STORE.execute("UPDATE tasks SET status='done' WHERE id=?", [task_id])
        return f"Tarea #{task_id} marcada como done."


class Skills:
    def add(self, name: str, instructions: str) -> str:
        clean_name = re.sub(r"[^a-zA-Z0-9_-]", "_", name.strip().lower())[:80]
        if not clean_name or not instructions.strip():
            return "Uso: /skill_add nombre\\ninstrucciones"
        STORE.execute(
            "INSERT INTO skills(name,instructions,created_at,updated_at) VALUES(?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET instructions=excluded.instructions, updated_at=excluded.updated_at",
            [clean_name, clean_text(instructions, 12000), utc_now(), utc_now()],
        )
        return f"Habilidad guardada: {clean_name}"

    def list(self) -> str:
        rows = STORE.query("SELECT name,instructions,updated_at FROM skills ORDER BY name")
        if not rows:
            return "Sin habilidades guardadas."
        return "\n".join(f"- {r['name']}: {r['instructions'][:180]}" for r in rows)

    def get(self, name: str) -> Optional[str]:
        clean_name = re.sub(r"[^a-zA-Z0-9_-]", "_", name.strip().lower())[:80]
        rows = STORE.query("SELECT instructions FROM skills WHERE name=?", [clean_name])
        return rows[0]["instructions"] if rows else None


class Jobs:
    def add(self, user_id: int, title: str) -> int:
        cur = STORE.execute(
            "INSERT INTO jobs(ts,user_id,title,status,result,output_path) VALUES(?,?,?,?,?,?)",
            [utc_now(), int(user_id), clean_text(title, 500), "running", "", ""],
        )
        return int(cur.lastrowid)

    def finish(self, job_id: int, result: str, output_path: str = "") -> None:
        STORE.execute("UPDATE jobs SET status=?, result=?, output_path=? WHERE id=?", ["done", clean_text(result, 16000), output_path, int(job_id)])

    def fail(self, job_id: int, result: str) -> None:
        STORE.execute("UPDATE jobs SET status=?, result=? WHERE id=?", ["error", clean_text(result, 16000), int(job_id)])

    def list(self, user_id: int, limit: int = 12) -> str:
        rows = STORE.query("SELECT id,ts,title,status,output_path FROM jobs WHERE user_id=? ORDER BY id DESC LIMIT ?", [int(user_id), int(limit)])
        if not rows:
            return "Sin trabajos todavia."
        lines = []
        for row in rows:
            path = f" -> {row['output_path']}" if row["output_path"] else ""
            lines.append(f"#{row['id']} [{row['status']}] {row['title']}{path}")
        return "\n".join(lines)

    def repair_stale(self, max_age_seconds: int = 1800) -> int:
        rows = STORE.query("SELECT id,ts FROM jobs WHERE status='running'")
        repaired = 0
        for row in rows:
            try:
                ts = datetime.fromisoformat(str(row["ts"]).replace("Z", ""))
                if (datetime.utcnow() - ts).total_seconds() < max_age_seconds:
                    continue
            except Exception:
                pass
            STORE.execute(
                "UPDATE jobs SET status=?, result=? WHERE id=?",
                ["interrupted", "Trabajo marcado como interrumpido tras reinicio o timeout.", int(row["id"])],
            )
            repaired += 1
        return repaired


class HomeAssistantBridge:
    _powershell_command_cache: Dict[str, Tuple[float, bool]] = {}

    def configured(self) -> bool:
        return bool(SETTINGS.home_assistant_url and SETTINGS.home_assistant_token)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {SETTINGS.home_assistant_token}",
            "Content-Type": "application/json",
            "User-Agent": "EVA-NEXUS/HomeAssistant",
        }

    def _url(self, path: str) -> str:
        return SETTINGS.home_assistant_url.rstrip("/") + "/" + path.lstrip("/")

    def _port_open(self) -> bool:
        parsed = urlparse(SETTINGS.home_assistant_url or "http://localhost:8123")
        host = parsed.hostname or "127.0.0.1"
        if host == "localhost":
            host = "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 8123)
        try:
            with socket.create_connection((host, port), timeout=3):
                return True
        except Exception:
            return False

    def _command_exists(self, command: str) -> bool:
        if shutil.which(command):
            return True
        if os.name == "nt" and command.lower() == "docker":
            return Path(r"C:\Program Files\Docker\Docker\resources\bin\docker.exe").exists()
        return False

    def _powershell_has(self, command: str) -> bool:
        if os.name != "nt":
            return False
        cached = self._powershell_command_cache.get(command)
        now = time.time()
        if cached and now - cached[0] < 600:
            return cached[1]
        try:
            proc = subprocess.run(
                ["powershell.exe", "-NoProfile", "-Command", f"Get-Command {command} -ErrorAction SilentlyContinue"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=10,
                creationflags=WINDOWS_NO_WINDOW,
            )
            available = proc.returncode == 0 and bool((proc.stdout or "").strip())
            self._powershell_command_cache[command] = (now, available)
            return available
        except Exception:
            self._powershell_command_cache[command] = (now, False)
            return False

    def runtime_status(self) -> Dict[str, Any]:
        wsl_status = "no instalado"
        if os.name == "nt":
            try:
                proc = subprocess.run(
                    ["wsl.exe", "--status"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=20,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                raw = proc.stdout or b""
                if b"\x00" in raw[:80]:
                    output = raw.decode("utf-16le", errors="replace")
                else:
                    output = raw.decode("utf-8", errors="replace")
                wsl_status = "OK" if proc.returncode == 0 else clean_text(output, 240)
            except Exception as exc:
                wsl_status = f"error: {exc}"
        return {
            "ui_open": self._port_open(),
            "docker": self._command_exists("docker"),
            "virtualbox": self._command_exists("VBoxManage"),
            "vmware": self._command_exists("vmrun"),
            "hyperv": self._powershell_has("New-VM"),
            "wsl": wsl_status,
            "setup_dir": str(SETTINGS.home_assistant_setup_dir),
            "config_dir": str(SETTINGS.home_assistant_setup_dir / "config"),
        }

    def _write_setup_files(self) -> List[Path]:
        setup_dir = SETTINGS.home_assistant_setup_dir
        config_dir = setup_dir / "config"
        config_dir.mkdir(parents=True, exist_ok=True)
        written: List[Path] = []

        configuration = config_dir / "configuration.yaml"
        if not configuration.exists():
            configuration.write_text(
                "\n".join([
                    "default_config:",
                    "api:",
                    "mobile_app:",
                    "conversation:",
                    "automation: !include automations.yaml",
                    "script: !include scripts.yaml",
                    "scene: !include scenes.yaml",
                    "",
                ]),
                encoding="utf-8",
            )
            written.append(configuration)
        for name, content in {
            "automations.yaml": "[]\n",
            "scripts.yaml": "{}\n",
            "scenes.yaml": "[]\n",
        }.items():
            path = config_dir / name
            if not path.exists():
                path.write_text(content, encoding="utf-8")
                written.append(path)

        docker_script = setup_dir / "START_HOME_ASSISTANT_DOCKER.ps1"
        docker_script.write_text(
            "\n".join([
                "$ErrorActionPreference = 'Stop'",
                "$Config = Join-Path $PSScriptRoot 'config'",
                "New-Item -ItemType Directory -Force -Path $Config | Out-Null",
                "$docker = Get-Command docker -ErrorAction SilentlyContinue",
                "if (-not $docker) { throw 'Docker no esta instalado. Instala Docker Desktop o usa Home Assistant OS en VM.' }",
                "$exists = docker ps -a --format '{{.Names}}' | Select-String -SimpleMatch 'eva-homeassistant'",
                "if ($exists) {",
                "  docker start eva-homeassistant | Out-Host",
                "} else {",
                "  docker run -d --name eva-homeassistant --restart=unless-stopped -e TZ=America/Mexico_City -v \"${Config}:/config\" -p 8123:8123 ghcr.io/home-assistant/home-assistant:stable | Out-Host",
                "}",
                "Write-Host 'Home Assistant debe abrir en: http://localhost:8123'",
                "",
            ]),
            encoding="utf-8",
        )
        written.append(docker_script)

        wsl_script = setup_dir / "INSTALL_HOME_ASSISTANT_WSL_CORE.ps1"
        wsl_script.write_text(
            "\n".join([
                "$ErrorActionPreference = 'Stop'",
                "Write-Host 'Este script prepara WSL. Debe ejecutarse como Administrador y puede requerir reinicio.'",
                "wsl.exe --install",
                "Write-Host 'Despues del reinicio, abre Ubuntu y ejecuta:'",
                "Write-Host 'sudo apt update && sudo apt install -y python3 python3-venv python3-pip build-essential libffi-dev libssl-dev'",
                "Write-Host 'python3 -m venv ~/homeassistant && source ~/homeassistant/bin/activate && pip install wheel homeassistant'",
                "Write-Host 'hass --config /mnt/c/Users/isatk/OneDrive/Desktop/manuel/EVA_NEXUS_DRIVE/home_assistant/config'",
                "",
            ]),
            encoding="utf-8",
        )
        written.append(wsl_script)

        readme = setup_dir / "README_EVA_HOME_ASSISTANT.md"
        readme.write_text(
            "\n".join([
                "# EVA + Home Assistant",
                "",
                "Estado real: EVA usa la API REST oficial de Home Assistant en `http://localhost:8123`.",
                "",
                "1. Arranca Home Assistant con VM oficial, Docker Desktop o WSL/Core.",
                "   En Windows 10 Pro puedes usar `INSTALL_HOME_ASSISTANT_HYPERV.ps1` para preparar Home Assistant OS en Hyper-V.",
                "2. Completa el onboarding en el navegador.",
                "3. Crea un Long-Lived Access Token en tu perfil de Home Assistant.",
                "4. Pega el token con `SET_HOME_ASSISTANT_TOKEN.ps1` o en `EVA_NEXUS_DRIVE/telegram_247/.env` como `EVA_HOME_ASSISTANT_TOKEN=...`.",
                "5. Reinicia EVA y prueba `/ha_status live`, `/ha_entities`, `/ha_camera` o `/ha apaga las luces de la sala`.",
                "",
                "EVA no crea tokens falsos ni simula dispositivos. Si Home Assistant no esta corriendo o no hay token, lo reporta como pendiente.",
                "",
            ]),
            encoding="utf-8",
        )
        written.append(readme)
        return written

    def setup_help(self) -> str:
        return "\n".join([
            "Home Assistant no esta conectado todavia con token real.",
            f"1. Prepara/arranca Home Assistant con /ha_setup. Carpeta EVA: {SETTINGS.home_assistant_setup_dir}",
            f"   Windows 10 Pro: ejecuta {SETTINGS.home_assistant_setup_dir / 'INSTALL_HOME_ASSISTANT_HYPERV.ps1'} para crear la VM oficial en Hyper-V.",
            "2. Entra a http://localhost:8123 y completa el onboarding.",
            "3. En tu perfil crea un token de acceso de larga duracion.",
            "4. En .env configura:",
            "EVA_HOME_ASSISTANT_URL=http://localhost:8123",
            "EVA_HOME_ASSISTANT_TOKEN=tu_token",
            "EVA_HOME_ASSISTANT_ENTITIES=camera.*,light.*,switch.*,media_player.*,sensor.*,binary_sensor.*,automation.*,scene.*,script.*",
            "5. Reinicia EVA y prueba /ha_status live.",
        ])

    def token_help(self) -> str:
        return "\n".join([
            "Token real de Home Assistant:",
            "1. Abre http://localhost:8123.",
            "2. Entra con tu usuario de Home Assistant.",
            "3. Perfil -> Seguridad -> Tokens de acceso de larga duracion.",
            "4. Crea un token llamado EVA-NEXUS.",
            "5. Copialo completo en .env como EVA_HOME_ASSISTANT_TOKEN=...",
            "6. Reinicia EVA y prueba /ha_status live.",
            "Nota: Home Assistant no guarda el texto del token para mostrarlo despues; hay que copiarlo al crearlo.",
        ])

    def open_setup_script(self) -> str:
        script = SETTINGS.home_assistant_setup_dir / "OPEN_HOME_ASSISTANT_SETUP.ps1"
        fix_script = SETTINGS.home_assistant_setup_dir / "FIX_HYPERV_VMCONNECT_PERMISSIONS.ps1"
        lines = [
            "Home Assistant setup asistido:",
            f"- URL configurada: {SETTINGS.home_assistant_url}",
            f"- Token EVA: {'OK' if SETTINGS.home_assistant_token else 'FALTA'}",
            f"- Script navegador/espera: {script}",
            f"- Script permisos Hyper-V: {fix_script}",
        ]
        if not script.exists():
            lines.append("- Falta OPEN_HOME_ASSISTANT_SETUP.ps1. Ejecuta /ha_setup para preparar archivos.")
            return "\n".join(lines)
        try:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                cwd=str(SETTINGS.home_assistant_setup_dir),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=WINDOWS_NO_WINDOW,
            )
            lines.append("- Lanzado: el script espera a que el puerto 8123 abra y entonces abre el navegador.")
        except Exception as exc:
            STORE.error("home_assistant.open_setup_script", exc)
            lines.append(f"- No pude lanzar el script: {exc}")
        if fix_script.exists():
            lines.append("- Si VMConnect sigue sin permiso, ejecuta el script de permisos como Administrador y vuelve a iniciar sesion en Windows si lo pide.")
        return "\n".join(lines)

    def setup(self, rest: str = "") -> str:
        action = normalize_for_search(rest or "prepare")
        written = self._write_setup_files()
        runtime = self.runtime_status()
        lines = [
            "Setup real Home Assistant para EVA:",
            f"- Carpeta: {runtime['setup_dir']}",
            f"- Config: {runtime['config_dir']}",
            f"- UI en {SETTINGS.home_assistant_url}: {'ABIERTA' if runtime['ui_open'] else 'no responde'}",
            f"- Docker: {'OK' if runtime['docker'] else 'no instalado'}",
            f"- VirtualBox: {'OK' if runtime['virtualbox'] else 'no instalado'}",
            f"- VMware: {'OK' if runtime['vmware'] else 'no instalado'}",
            f"- Hyper-V PowerShell: {'OK' if runtime['hyperv'] else 'no disponible'}",
            f"- WSL: {runtime['wsl']}",
            f"- Archivos preparados/actualizados: {len(written)}",
            f"- Script setup navegador: {SETTINGS.home_assistant_setup_dir / 'OPEN_HOME_ASSISTANT_SETUP.ps1'}",
            f"- Script permisos VMConnect: {SETTINGS.home_assistant_setup_dir / 'FIX_HYPERV_VMCONNECT_PERMISSIONS.ps1'}",
        ]

        if "start" in action or "docker" in action or "arranca" in action:
            if not runtime["docker"]:
                lines.extend([
                    "",
                    "No puedo arrancar Home Assistant Container porque Docker no esta instalado en esta PC.",
                    "El instalador oficial de Windows usa VM con VirtualBox/VMware/Hyper-V, o puedes instalar WSL/Docker y volver a ejecutar /ha_setup start.",
                    f"Ruta preparada para este PC: {SETTINGS.home_assistant_setup_dir / 'INSTALL_HOME_ASSISTANT_HYPERV.ps1'}",
                ])
                return "\n".join(lines) + "\n\n" + self.token_help()
            try:
                proc = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SETTINGS.home_assistant_setup_dir / "START_HOME_ASSISTANT_DOCKER.ps1")],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=1800,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                lines.append("")
                lines.append("Arranque Docker:")
                lines.append(clean_text(proc.stdout or "", 3500))
                lines.append(f"Codigo: {proc.returncode}")
            except Exception as exc:
                STORE.error("home_assistant.setup_start", exc)
                lines.append(f"Arranque Docker fallo: {exc}")

        if runtime["ui_open"] and not SETTINGS.home_assistant_token:
            lines.append("")
            lines.append("Home Assistant parece estar abierto, pero falta el token de EVA.")
            lines.append(self.token_help())
        elif not runtime["ui_open"]:
            lines.append("")
            lines.append("Bloqueo real actual: Home Assistant no escucha en el puerto configurado. Sin VM/Docker/WSL instalado, EVA no puede crear el servidor por arte de magia.")
            lines.append("Use /ha_setup start cuando Docker/VM este disponible, o instala WSL como Administrador y reinicia si Windows lo pide.")
        return "\n".join(lines)

    def status(self, live: bool = False) -> str:
        runtime = self.runtime_status()
        lines = [
            "Home Assistant Bridge EVA:",
            f"- URL: {SETTINGS.home_assistant_url or 'no configurada'}",
            f"- Token: {'OK' if SETTINGS.home_assistant_token else 'FALTA'}",
            f"- Entidades permitidas: {', '.join(SETTINGS.home_assistant_entities) or 'todas'}",
            f"- UI/puerto: {'abierto' if runtime['ui_open'] else 'cerrado'}",
            f"- Setup dir: {runtime['setup_dir']}",
        ]
        if not self.configured():
            lines.append("- Estado: pendiente de configuracion real.")
            if live or runtime["ui_open"]:
                lines.append(self.setup(live and "prepare" or ""))
            return "\n".join(lines)
        if live:
            try:
                status, data = http_get_json(self._url("/api/"), timeout=SETTINGS.home_assistant_timeout, headers=self._headers())
                ok = status == 200
                message = data.get("message") if isinstance(data, dict) else ""
                lines.append(f"- Probe /api/: {'OK' if ok else 'ERROR'} HTTP {status} {message or ''}".strip())
            except Exception as exc:
                lines.append(f"- Probe /api/: ERROR {exc}")
        return "\n".join(lines)

    def states(self) -> List[Dict[str, Any]]:
        if not self.configured():
            return []
        status, data = http_get_json(self._url("/api/states"), timeout=SETTINGS.home_assistant_timeout, headers=self._headers())
        if status >= 400 or not isinstance(data, list):
            return []
        return [x for x in data if isinstance(x, dict)]

    def _allowed(self, entity_id: str) -> bool:
        patterns = SETTINGS.home_assistant_entities
        if not patterns:
            return True
        return any(fnmatch.fnmatch(entity_id, pattern) for pattern in patterns)

    def entities(self, rest: str = "") -> str:
        if not self.configured():
            return self.setup_help()
        query = normalize_for_search(rest)
        rows = []
        for item in self.states():
            entity_id = str(item.get("entity_id", ""))
            if not entity_id or not self._allowed(entity_id):
                continue
            attrs = item.get("attributes") if isinstance(item.get("attributes"), dict) else {}
            friendly = str(attrs.get("friendly_name", ""))
            haystack = normalize_for_search(f"{entity_id} {friendly} {item.get('state', '')}")
            if query and query not in haystack:
                continue
            rows.append((entity_id, friendly, str(item.get("state", ""))))
        if not rows:
            return "No encontre entidades permitidas que coincidan."
        lines = ["Entidades Home Assistant:"]
        for entity_id, friendly, state in rows[:80]:
            label = f" ({friendly})" if friendly else ""
            lines.append(f"- {entity_id}{label}: {state}")
        if len(rows) > 80:
            lines.append(f"... {len(rows) - 80} mas. Filtra con /ha_entities texto.")
        return "\n".join(lines)

    def state(self, entity_id: str) -> str:
        entity_id = entity_id.strip()
        if not entity_id:
            return "Uso: /ha_state entidad_id"
        if not self.configured():
            return self.setup_help()
        if not self._allowed(entity_id):
            return "Entidad bloqueada por EVA_HOME_ASSISTANT_ENTITIES."
        status, data = http_get_json(self._url(f"/api/states/{entity_id}"), timeout=SETTINGS.home_assistant_timeout, headers=self._headers())
        if status >= 400:
            return f"No pude leer {entity_id}. HTTP {status}"
        attrs = data.get("attributes", {}) if isinstance(data, dict) else {}
        friendly = attrs.get("friendly_name", "") if isinstance(attrs, dict) else ""
        return clean_text(json.dumps({
            "entity_id": entity_id,
            "friendly_name": friendly,
            "state": data.get("state") if isinstance(data, dict) else None,
            "attributes": attrs,
        }, ensure_ascii=False, indent=2), 6000)

    def _parse_service(self, rest: str) -> Tuple[str, str, Dict[str, Any]]:
        service_name, _, raw_payload = rest.strip().partition(" ")
        if "." not in service_name:
            raise ValueError("Uso: /ha_call dominio.servicio {json}")
        domain, service = service_name.split(".", 1)
        payload: Dict[str, Any] = {}
        raw_payload = raw_payload.strip()
        if raw_payload:
            if raw_payload.startswith("{"):
                payload = json.loads(raw_payload)
            else:
                for part in shlex.split(raw_payload):
                    if "=" in part:
                        key, value = part.split("=", 1)
                        payload[key] = value
                    elif "entity_id" not in payload:
                        payload["entity_id"] = part
        return domain.strip(), service.strip(), payload

    def call(self, rest: str) -> str:
        if not self.configured():
            return self.setup_help()
        try:
            domain, service, payload = self._parse_service(rest)
        except Exception as exc:
            return str(exc)
        entity_id = str(payload.get("entity_id", ""))
        if entity_id and not self._allowed(entity_id):
            return "Entidad bloqueada por EVA_HOME_ASSISTANT_ENTITIES."
        status, data = http_post_json(
            self._url(f"/api/services/{domain}/{service}"),
            payload,
            timeout=SETTINGS.home_assistant_timeout,
            headers=self._headers(),
        )
        if status >= 400:
            return f"Home Assistant fallo HTTP {status}:\n{clean_text(json.dumps(data, ensure_ascii=False), 4000)}"
        return f"Ejecutado en Home Assistant: {domain}.{service}\nPayload: {json.dumps(payload, ensure_ascii=False)}"

    def turn(self, entity_id: str, on: bool) -> str:
        entity_id = entity_id.strip()
        if not entity_id:
            return "Uso: /ha_on entidad_id o /ha_off entidad_id"
        domain = entity_id.split(".", 1)[0]
        return self.call(f"{domain}.{'turn_on' if on else 'turn_off'} " + json.dumps({"entity_id": entity_id}))

    def conversation(self, text: str) -> str:
        if not text.strip():
            return "Uso: /ha texto natural para Home Assistant"
        if not self.configured():
            return self.setup_help()
        status, data = http_post_json(
            self._url("/api/conversation/process"),
            {"text": text},
            timeout=SETTINGS.home_assistant_timeout,
            headers=self._headers(),
        )
        if status >= 400:
            return f"Home Assistant Assist fallo HTTP {status}:\n{clean_text(json.dumps(data, ensure_ascii=False), 4000)}"
        speech = ""
        if isinstance(data, dict):
            response = data.get("response") if isinstance(data.get("response"), dict) else {}
            speech_obj = response.get("speech") if isinstance(response.get("speech"), dict) else {}
            plain = speech_obj.get("plain") if isinstance(speech_obj.get("plain"), dict) else {}
            speech = str(plain.get("speech") or "")
        return clean_text(speech or json.dumps(data, ensure_ascii=False, indent=2), 4000)

    def first_entity(self, prefix: str) -> Optional[str]:
        for item in self.states():
            entity_id = str(item.get("entity_id", ""))
            if entity_id.startswith(prefix) and self._allowed(entity_id):
                return entity_id
        return None

    def camera_snapshot(self, entity_id: str = "") -> str:
        if not self.configured():
            return self.setup_help()
        entity_id = (entity_id or self.first_entity("camera.") or "").strip()
        if not entity_id:
            return "No encontre entidad camera.* permitida en Home Assistant."
        if not entity_id.startswith("camera."):
            return "Uso: /ha_camera camera.nombre"
        if not self._allowed(entity_id):
            return "Camara bloqueada por EVA_HOME_ASSISTANT_ENTITIES."
        url = self._url(f"/api/camera_proxy/{entity_id}")
        headers = self._headers()
        safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", entity_id)
        path = SETTINGS.home / "media" / f"ha_{safe}_{int(time.time())}.jpg"
        if requests is not None:
            response = requests.get(url, headers=headers, timeout=SETTINGS.home_assistant_timeout)
            if response.status_code >= 400:
                return f"No pude capturar {entity_id}. HTTP {response.status_code}"
            path.write_bytes(response.content)
        else:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=SETTINGS.home_assistant_timeout) as resp:
                path.write_bytes(resp.read())
        return f"Snapshot real de {entity_id}: {path}\n[[EVA_SEND_FILE:{path}]]"


class EooliiCameraBridge:
    REQUIRED_SKILLS: Dict[str, str] = {
        "api-device-list": "list_devices.py",
        "api-device-status": "check_status.py",
        "api-device-live": "get_live_url.py",
        "api-event-query": "query_events.py",
    }
    SKILLS_ZIP_URL = "https://download.closeli.com/skills/closeli-skills.zip"
    INSTALL_DOC_URL = "https://download.closeli.com/skills/install.md"

    def _skills_dir(self) -> Path:
        profile = os.getenv("OPENCLAW_PROFILE", "").strip()
        workspace = f"workspace-{profile}" if profile and profile != "default" else "workspace"
        return Path.home() / ".openclaw" / workspace / "skills"

    def _script(self, skill: str, script: str) -> Path:
        return self._skills_dir() / skill / script

    def _skill_status(self) -> Dict[str, bool]:
        return {skill: self._script(skill, script).exists() for skill, script in self.REQUIRED_SKILLS.items()}

    def _skills_ready(self) -> bool:
        status = self._skill_status()
        return all(status.get(skill, False) for skill in ("api-device-list", "api-device-status", "api-device-live"))

    def _events_ready(self) -> bool:
        return self._skill_status().get("api-event-query", False)

    def _openclaw_env_has_token(self) -> bool:
        env_file = Path.home() / ".openclaw" / ".env"
        try:
            for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                key, sep, value = raw.partition("=")
                if sep and key.strip() == "AI_GATEWAY_API_KEY" and value.strip().strip('"').strip("'"):
                    return True
            return False
        except Exception:
            return False

    def _openclaw_env_host(self) -> str:
        env_file = Path.home() / ".openclaw" / ".env"
        try:
            for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                key, sep, value = raw.partition("=")
                if sep and key.strip() == "AI_GATEWAY_HOST":
                    return value.strip().strip('"').strip("'") or "https://ai-open.icloseli.com"
        except Exception:
            pass
        return "https://ai-open.icloseli.com"

    def skills_summary(self) -> str:
        status = self._skill_status()
        ready = sum(1 for ok in status.values() if ok)
        rows = [
            f"Skills Closeli/OpenClaw: {ready}/{len(self.REQUIRED_SKILLS)}",
            f"- Dir: {self._skills_dir()}",
            f"- AI_GATEWAY_API_KEY: {'OK' if SETTINGS.eoolii_token or self._openclaw_env_has_token() else 'pendiente'}",
            f"- AI_GATEWAY_HOST: {self._openclaw_env_host()}",
        ]
        for skill, script in self.REQUIRED_SKILLS.items():
            rows.append(f"- {skill}/{script}: {'OK' if status.get(skill) else 'pendiente'}")
        rows.append(f"- Fuente oficial: {self.INSTALL_DOC_URL}")
        return "\n".join(rows)

    def install_skills(self) -> str:
        """Install or refresh Closeli skills using the public OpenClaw package."""
        skills_dir = self._skills_dir()
        skills_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        with tempfile.TemporaryDirectory(prefix="eva_closeli_skills_") as tmp_name:
            tmp = Path(tmp_name)
            zip_path = tmp / "closeli-skills.zip"
            extract_dir = tmp / "extract"
            stage_dir = tmp / "stage"
            extract_dir.mkdir()
            stage_dir.mkdir()
            req = Request(self.SKILLS_ZIP_URL, headers={"User-Agent": f"EVA-NEXUS/{APP_VERSION}"})
            try:
                with urlopen(req, timeout=90) as response:
                    zip_path.write_bytes(response.read())
            except Exception as exc:
                return f"No pude descargar skills Closeli desde la fuente oficial: {type(exc).__name__}: {exc}"
            try:
                with zipfile.ZipFile(zip_path) as archive:
                    for member in archive.infolist():
                        name = member.filename.replace("\\", "/")
                        candidate = Path(name)
                        if candidate.is_absolute() or ".." in candidate.parts:
                            raise RuntimeError(f"ZIP Closeli inseguro: {member.filename}")
                    archive.extractall(extract_dir)
                missing: List[str] = []
                for skill, script in self.REQUIRED_SKILLS.items():
                    source = next(
                        (
                            path for path in extract_dir.rglob(skill)
                            if path.is_dir() and (path / script).exists()
                        ),
                        None,
                    )
                    if source is None:
                        missing.append(f"{skill}/{script}")
                        continue
                    shutil.copytree(source, stage_dir / skill)
                if missing:
                    return "Paquete Closeli incompleto; no toque la instalacion actual. Faltan: " + ", ".join(missing)
                backup_root = skills_dir / f"_backup_closeli_{timestamp}"
                moved: List[Tuple[Path, Path]] = []
                installed: List[Path] = []
                try:
                    for skill in self.REQUIRED_SKILLS:
                        target = skills_dir / skill
                        backup = backup_root / skill
                        if target.exists():
                            backup_root.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(target), str(backup))
                            moved.append((backup, target))
                        shutil.copytree(stage_dir / skill, target)
                        installed.append(target)
                except Exception:
                    for target in installed:
                        with contextlib.suppress(Exception):
                            shutil.rmtree(target)
                    for backup, target in reversed(moved):
                        if backup.exists() and not target.exists():
                            with contextlib.suppress(Exception):
                                shutil.move(str(backup), str(target))
                    raise
            except Exception as exc:
                return f"No pude instalar skills Closeli de forma segura: {type(exc).__name__}: {exc}"
        return "\n".join([
            "Skills Closeli/OpenClaw actualizadas.",
            self.skills_summary(),
            "Nota: no se imprimio ni modifico la clave AI_GATEWAY_API_KEY.",
        ])

    def configured(self) -> bool:
        return self._skills_ready() and bool(SETTINGS.eoolii_token or self._openclaw_env_has_token())

    def status(self, live: bool = False) -> str:
        lines = [
            "Eoolii/Closeli Camera Bridge EVA:",
            f"- Token EVA: {'OK' if SETTINGS.eoolii_token else 'ver ~/.openclaw/.env'}",
            f"- Device id: {SETTINGS.eoolii_device_id or 'pendiente autodetectar'}",
            f"- Device name: {SETTINGS.eoolii_device_name or 'pendiente'}",
            self.skills_summary(),
            f"- Alertas proactivas: {'activas' if self.watch_enabled() else 'apagadas'}",
            "- Vista actual: /camara live o peticiones de imagen actual generan un live_url nuevo.",
            "- Eventos: /camera_events consulta historial/alertas y puede devolver capturas de eventos, no una foto live.",
        ]
        if live:
            lines.append(self.devices())
        return "\n".join(lines)

    def _extract_json(self, output: str) -> Dict[str, Any]:
        start = output.find("{")
        if start < 0:
            raise ValueError(clean_text(output, 2000) or "La skill no devolvio JSON.")
        data, _ = json.JSONDecoder().raw_decode(output[start:])
        if not isinstance(data, dict):
            raise ValueError("La skill devolvio una respuesta no compatible.")
        return data

    def _run(self, skill: str, script: str, args: Optional[List[str]] = None) -> Dict[str, Any]:
        script_path = self._script(skill, script)
        if not script_path.exists():
            raise FileNotFoundError(f"No encontre skill Closeli: {script_path}")
        command_args = list(args or [])
        if SETTINGS.eoolii_token and not self._openclaw_env_has_token():
            command_args.extend(["--api-key", SETTINGS.eoolii_token])
        proc = subprocess.run(
            [sys.executable, str(script_path), *command_args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=140,
            creationflags=WINDOWS_NO_WINDOW,
        )
        output = redact_secrets(proc.stdout or "")
        if proc.returncode != 0:
            raise RuntimeError(output[-3000:] or f"Skill fallo con codigo {proc.returncode}")
        return self._extract_json(output)

    def _device_id(self) -> str:
        if SETTINGS.eoolii_device_id:
            return SETTINGS.eoolii_device_id
        data = self._run("api-device-list", "list_devices.py")
        devices = data.get("data") if isinstance(data.get("data"), list) else []
        if not devices:
            raise RuntimeError("No hay camaras Eoolii/Closeli vinculadas a esta cuenta.")
        chosen = devices[0]
        wanted = normalize_for_search(SETTINGS.eoolii_device_name)
        if wanted:
            for item in devices:
                if wanted in normalize_for_search(str(item.get("device_name", ""))):
                    chosen = item
                    break
        device_id = str(chosen.get("device_id", "")).strip()
        if not device_id:
            raise RuntimeError("La API no devolvio device_id para la camara.")
        return device_id

    @staticmethod
    def _mac(device_id: str) -> str:
        return device_id.replace("xxxxS_", "").replace("XXXXS_", "")

    def _display_name(self, api_name: Any, device_id: str) -> str:
        name = clean_text(str(api_name or ""), 160).strip()
        configured = SETTINGS.eoolii_device_name.strip()
        if configured and SETTINGS.eoolii_device_id and str(device_id).strip() == SETTINGS.eoolii_device_id:
            return configured
        if configured and "\ufffd" in name:
            return configured
        return name or configured or "Camara"

    def devices(self) -> str:
        try:
            data = self._run("api-device-list", "list_devices.py")
            if int(data.get("code", -1)) != 0:
                return f"API call failed, error code {data.get('code')}, reason: {data.get('message')}"
            devices = data.get("data") if isinstance(data.get("data"), list) else []
            if not devices:
                return "There are no devices bound under the current account."
            lines = ["Camaras Eoolii/Closeli:"]
            for item in devices:
                device_id = str(item.get("device_id", ""))
                lines.append(f"- {self._display_name(item.get('device_name'), device_id)} | MAC {self._mac(device_id)}")
            return "\n".join(lines)
        except Exception as exc:
            if self._is_transient_gateway_error(exc):
                STORE.event("eoolii.devices.transient", {"error": clean_text(str(exc), 600)})
                return (
                    "No pude consultar camaras Eoolii porque el gateway externo o el socket local no respondio.\n"
                    "No invente dispositivos; reintenta cuando la red/gateway este disponible."
                )
            STORE.error("eoolii.devices", exc)
            return f"No pude consultar camaras Eoolii: {exc}"

    def device_status(self, device_id: str = "") -> str:
        try:
            device_id = (device_id or self._device_id()).strip()
            data = self._run("api-device-status", "check_status.py", ["--device-ids", device_id])
            if int(data.get("code", -1)) != 0:
                return f"API call failed, error code {data.get('code')}, reason: {data.get('message')}"
            states = data.get("data") if isinstance(data.get("data"), dict) else {}
            names = data.get("_device_names") if isinstance(data.get("_device_names"), dict) else {}
            if not states:
                return "None of the requested devices belong to the current user. No queryable devices are available."
            lines = ["Estado camaras Eoolii/Closeli:"]
            for did, payload in states.items():
                state = payload.get("status") if isinstance(payload, dict) else str(payload)
                icon = "online" if state == "online" else "offline"
                lines.append(f"- {self._display_name(names.get(did), str(did))}: {icon} | MAC {self._mac(str(did))}")
            return "\n".join(lines)
        except Exception as exc:
            if self._is_transient_gateway_error(exc):
                STORE.event("eoolii.status.transient", {"error": clean_text(str(exc), 600), "device_id": self._mac(device_id or SETTINGS.eoolii_device_id)})
                return (
                    "No pude consultar estado Eoolii porque el gateway externo o el socket local no respondio.\n"
                    "No invente estado de la camara; reintenta cuando la red/gateway este disponible."
                )
            STORE.error("eoolii.status", exc)
            return f"No pude consultar estado Eoolii: {exc}"

    def live(self, device_id: str = "") -> str:
        try:
            device_id = (device_id or self._device_id()).strip()
            data = self._run("api-device-live", "get_live_url.py", ["--device-id", device_id])
            if int(data.get("code", -1)) != 0:
                return f"API call failed, error code {data.get('code')}, reason: {data.get('message')}"
            payload = data.get("data") if isinstance(data.get("data"), dict) else {}
            live_url = str(payload.get("live_url", "")).strip()
            name = self._display_name(data.get("_device_name"), device_id)
            if not live_url:
                return "La API no devolvio live_url."
            return "\n".join([
                f"Live stream actual de \"{name}\":",
                f"- Generado: {local_now_text()}",
                f"- Enlace: [Abrir live player]({live_url})",
                "- Validez: enlace temporal de corta duracion; pide /camara live para refrescarlo.",
            ])
        except Exception as exc:
            if self._is_transient_gateway_error(exc):
                STORE.event("eoolii.live.transient", {"error": clean_text(str(exc), 600), "device_id": self._mac(device_id or SETTINGS.eoolii_device_id)})
                return (
                    "No pude abrir live Eoolii porque el gateway externo o el socket local no respondio.\n"
                    "No invente enlace de camara; reintenta cuando la red/gateway este disponible."
                )
            STORE.error("eoolii.live", exc)
            return f"No pude abrir live Eoolii: {exc}"

    def _is_transient_gateway_error(self, exc: Exception) -> bool:
        text = normalize_for_search(str(exc))
        return any(marker in text for marker in [
            "http error 502", "http 错误 502", "system error", "device list app", "esd fallo", "gateway",
            "winerror 10060", "winerror 10013", "network error", "网络错误", "ai-open.icloseli.com",
            "no respondio adecuadamente", "host conectado no ha podido responder", "connection timed out", "timed out",
            "socket no permitido", "permisos de acceso",
        ])

    def _event_query_dates(self, hours: Optional[int] = None) -> Tuple[str, str]:
        lookback = max(1, int(hours or SETTINGS.camera_alert_lookback_hours))
        now = local_now()
        end = now.date()
        start = (now - timedelta(hours=lookback)).date()
        return start.isoformat(), end.isoformat()

    def _parse_event_time(self, value: Any) -> Optional[datetime]:
        raw = clean_text(str(value or ""), 120)
        if not raw:
            return None
        if re.fullmatch(r"\d{10,13}", raw):
            with contextlib.suppress(Exception):
                stamp = int(raw)
                if stamp > 10_000_000_000:
                    stamp = stamp / 1000
                return datetime.fromtimestamp(float(stamp), local_timezone()).replace(microsecond=0)
        match = re.search(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?", raw)
        candidate = (match.group(0) if match else raw).replace("/", "-").replace(".", "-").replace("T", " ").strip()
        for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"]:
            with contextlib.suppress(Exception):
                parsed = datetime.strptime(candidate[:19], fmt)
                if fmt == "%Y-%m-%d":
                    parsed = parsed.replace(hour=0, minute=0, second=0)
                return parsed.replace(tzinfo=local_timezone())
        with contextlib.suppress(Exception):
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=local_timezone())
            return parsed.astimezone(local_timezone()).replace(microsecond=0)
        return None

    def _format_event_time(self, value: Any) -> Tuple[str, str]:
        parsed = self._parse_event_time(value)
        if not parsed:
            return clean_text(str(value or ""), 80) or "sin hora", "edad no verificable"
        delta = max(0, int((local_now() - parsed).total_seconds()))
        if delta < 60:
            age = f"hace {delta}s"
        elif delta < 3600:
            age = f"hace {delta // 60} min"
        else:
            age = f"hace {delta // 3600} h {delta % 3600 // 60} min"
        return f"{parsed.strftime('%Y-%m-%d %H:%M:%S')} {configured_timezone_name()}", age

    def _recent_events(self, events: List[Dict[str, Any]], minutes: int) -> Tuple[List[Dict[str, Any]], int, int]:
        cutoff = local_now() - timedelta(minutes=max(1, int(minutes)))
        recent: List[Dict[str, Any]] = []
        old_count = 0
        unknown_count = 0
        for item in events:
            parsed = self._parse_event_time(item.get("time") if isinstance(item, dict) else "")
            if parsed is None:
                unknown_count += 1
                continue
            if cutoff <= parsed <= local_now() + timedelta(minutes=5):
                recent.append(item)
            else:
                old_count += 1
        return recent, old_count, unknown_count

    def _event_signature_from_items(self, events: List[Dict[str, Any]]) -> str:
        parts = []
        for item in events[:10]:
            tags = item.get("ai_events") if isinstance(item.get("ai_events"), list) else []
            parts.append("|".join([
                str(item.get("event_id", "")),
                str(item.get("device_id", "")),
                str(item.get("time", "")),
                ",".join(str(tag) for tag in tags),
            ]))
        return sha_text("\n".join(parts))

    def _format_events(self, data: Dict[str, Any], query: str, realtime_minutes: Optional[int] = None, start: str = "", end: str = "") -> str:
        if int(data.get("code", -1)) != 0:
            return f"API call failed, error code {data.get('code')}, reason: {data.get('message')}"
        payload = data.get("data") if isinstance(data.get("data"), dict) else {}
        events = payload.get("events") if isinstance(payload.get("events"), list) else []
        total = payload.get("_total_count", len(events))
        old_count = 0
        unknown_count = 0
        if realtime_minutes is not None:
            events, old_count, unknown_count = self._recent_events(events, realtime_minutes)
        if not events:
            if realtime_minutes is not None:
                return "\n".join([
                    "Sin alertas recientes en tiempo real.",
                    f"- Ahora: {local_now_text()}",
                    f"- Ventana real: ultimos {realtime_minutes} minutos",
                    f"- Rango consultado en gateway: {start or '?'} a {end or '?'}",
                    f"- Eventos viejos ignorados: {old_count}",
                    f"- Eventos sin hora verificable ignorados: {unknown_count}",
                ])
            return "No matching events were found within the query time range."
        lines = [
            "Eventos reales Eoolii/Closeli:",
            f"- Ahora: {local_now_text()}",
            f"- Consulta: {query}",
            f"- Ventana: {'tiempo real, ultimos ' + str(realtime_minutes) + ' min' if realtime_minutes is not None else (start + ' a ' + end if start or end else 'rango solicitado')}",
            f"- Resumen AI Gateway: {clean_text(payload.get('summary', ''), 800) or 'sin resumen'}",
            f"- Total encontrado: {total}",
        ]
        if realtime_minutes is not None:
            lines.append(f"- Filtrado EVA: {len(events)} recientes, {old_count} viejos ignorados, {unknown_count} sin hora verificable.")
        for item in events[:10]:
            device_id = str(item.get("device_id", ""))
            tags = item.get("ai_events") if isinstance(item.get("ai_events"), list) else []
            tags_text = ", ".join(str(t) for t in tags) if tags else "sin tags"
            scene = clean_text(str(item.get("ai_scene", "")), 500) or "sin descripcion"
            when, age = self._format_event_time(item.get("time", ""))
            lines.append(f"- {when} ({age}) | MAC {self._mac(device_id)} | {tags_text} | {scene}")
            pic_url = str(item.get("pic_url", "")).strip()
            if pic_url:
                lines.append(f"  Captura: [View Screenshot]({pic_url})")
        if re.search(r"\b(identifica|reconoce|quien|persona conocida|rostro|cara)\b", normalize_for_search(query)):
            lines.append(
                "Nota: EVA puede detectar presencia, escenas y eventos de camara con esta API. "
                "No hago identificacion biometrica automatica de una persona por rostro; para eso te envio evidencia y confirmacion manual."
            )
        return "\n".join(lines)

    def events(self, query: str = "", hours: Optional[int] = None, device_id: str = "", realtime: bool = False, realtime_minutes: Optional[int] = None) -> str:
        try:
            if not self._events_ready():
                return "La skill api-event-query no esta instalada en OpenClaw."
            device_id = (device_id or self._device_id()).strip()
            low_query = normalize_for_search(query)
            realtime = realtime or bool(re.search(r"\b(ahora|al\s+momento|tiempo\s+real|en\s+este\s+momento|reciente|recientes|ultimos|ultimas|hay\s+alguien|alguien\s+en|movimiento\s+ahora|alerta|alertas)\b", low_query))
            if realtime:
                realtime_minutes = max(1, int(realtime_minutes or SETTINGS.camera_alert_realtime_minutes))
                hours = max(1, int(math.ceil(realtime_minutes / 60)))
            start, end = self._event_query_dates(hours)
            natural_query = clean_text(query or SETTINGS.camera_alert_query or "personas o movimiento", 500)
            if realtime:
                natural_query = clean_text(
                    f"{natural_query}. Solo eventos recientes de los ultimos {realtime_minutes} minutos; ignora eventos de otros dias u horas antiguas.",
                    500,
                )
            data = self._run(
                "api-event-query",
                "query_events.py",
                ["--device-ids", device_id, "--start-date", start, "--end-date", end, "--query", natural_query, "--locale", "es_MX"],
            )
            return self._format_events(data, natural_query, realtime_minutes=realtime_minutes if realtime else None, start=start, end=end)
        except Exception as exc:
            if self._is_transient_gateway_error(exc):
                STORE.event("eoolii.events.transient", {"error": clean_text(str(exc), 600), "query": clean_text(query, 300)})
                status = self.device_status(device_id) if self.configured() else "Camara no configurada."
                return (
                    "La consulta de eventos Eoolii llego a la skill real, pero el gateway externo devolvio un error temporal.\n"
                    f"Consulta preservada: {clean_text(query or SETTINGS.camera_alert_query, 500)}\n\n"
                    f"Estado de la camara:\n{status}\n\n"
                    "No invente eventos. Puedes reintentar con /camera_events tu pregunta o abrir live con /camara live."
                )
            STORE.error("eoolii.events", exc)
            return f"No pude consultar eventos Eoolii: {exc}"

    def _event_signature_from_text(self, text: str) -> str:
        return sha_text(clean_text(text, 4000))

    def _latest_realtime_signature(self, result: str) -> str:
        return sha_text("\n".join(line for line in result.splitlines() if line.startswith("- 20")))

    def watch_enabled(self) -> bool:
        raw = STORE.get_kv("camera_watch_enabled", "true" if SETTINGS.camera_alerts_enabled else "false")
        return str(raw).strip().lower() in {"1", "true", "yes", "on", "si", "sÃ­", "s\u00ed", "activo"}

    def watch_command(self, rest: str, notify_fn=None) -> str:
        action = (rest or "status").strip().lower()
        if action in {"on", "activar", "activo", "true", "si", "sÃ­", "s\u00ed"}:
            STORE.set_kv("camera_watch_enabled", "true")
            return "Vigilancia Eoolii activada. EVA revisara eventos reales de la camara en mantenimiento."
        if action in {"off", "apagar", "desactivar", "false", "no"}:
            STORE.set_kv("camera_watch_enabled", "false")
            return "Vigilancia Eoolii apagada."
        if action in {"now", "ahora", "scan", "escanear", "probar"}:
            return self.poll_alerts(notify_fn=notify_fn, force=True)
        last_local = STORE.get_kv("camera_watch_last_local", "sin ejecucion registrada")
        last_result = STORE.get_kv("camera_watch_last_result", "")
        return (
            f"Vigilancia Eoolii: {'activa' if self.watch_enabled() else 'apagada'}\n"
            f"- Intervalo: {SETTINGS.camera_alert_interval_minutes} min\n"
            f"- Ventana de alerta en tiempo real: ultimos {SETTINGS.camera_alert_realtime_minutes} min\n"
            f"- Rango maximo manual: {SETTINGS.camera_alert_lookback_hours} h\n"
            f"- Reloj EVA: {local_now_text()}\n"
            f"- Consulta: {SETTINGS.camera_alert_query}\n"
            f"- Ultimo ciclo: {last_local}\n"
            f"- Ultimo resultado: {clean_text(last_result, 500) if last_result else 'pendiente'}"
        )

    def poll_alerts(self, notify_fn=None, force: bool = False) -> str:
        if not self.configured():
            return "Camara Eoolii no configurada."
        if not self.watch_enabled() and not force:
            return "Vigilancia Eoolii apagada."
        last = float(STORE.get_kv("camera_watch_last", "0") or "0")
        if not force and time.time() - last < max(60, SETTINGS.camera_alert_interval_minutes * 60):
            return "Vigilancia Eoolii aun no vence intervalo."
        STORE.set_kv("camera_watch_last", str(time.time()))
        result = self.events(
            SETTINGS.camera_alert_query,
            hours=max(1, int(math.ceil(SETTINGS.camera_alert_realtime_minutes / 60))),
            realtime=True,
            realtime_minutes=SETTINGS.camera_alert_realtime_minutes,
        )
        if result.startswith("Eventos reales"):
            signature = self._latest_realtime_signature(result)
            previous = STORE.get_kv("camera_watch_signature", "")
            if signature != previous:
                STORE.set_kv("camera_watch_signature", signature)
                STORE.event("camera.alerts", {"changed": True, "realtime_minutes": SETTINGS.camera_alert_realtime_minutes})
                if notify_fn:
                    notify_fn("Alerta camara EVA en tiempo real\n\n" + clean_text(result, 3200))
        STORE.set_kv("camera_watch_last_local", local_now_text())
        STORE.set_kv("camera_watch_last_result", clean_text(result, 1200))
        return result

    def command(self, rest: str) -> str:
        action, _, arg = rest.strip().partition(" ")
        action = action.lower()
        if action in {"", "status", "estado"}:
            return self.device_status(arg)
        if action in {"devices", "dispositivos", "lista", "camaras"}:
            return self.devices()
        if action in {"live", "ver", "camara", "stream"}:
            return self.live(arg)
        if action in {"events", "eventos", "alertas", "movimiento", "personas"}:
            return self.events(arg)
        if action in {"watch", "vigila", "vigilancia"}:
            return self.watch_command(arg)
        if rest.strip():
            return self.events(rest.strip())
        return "Uso: /eoolii devices | /eoolii status | /eoolii live | /eoolii events pregunta | /eoolii watch on|off|now"


class EchoBridge:
    def __init__(self, home: HomeAssistantBridge):
        self.home = home
        self._auth_lock = threading.Lock()
        self._auth_loop: Optional[asyncio.AbstractEventLoop] = None
        self._auth_thread: Optional[threading.Thread] = None
        self._auth_proxy: Any = None
        self._auth_login: Any = None
        self._auth_state: Dict[str, Any] = {"state": "idle"}

    def alexapy_available(self) -> bool:
        try:
            __import__("alexapy")
            return True
        except Exception:
            return False

    def alexa_configured(self) -> bool:
        return bool(SETTINGS.alexa_email and SETTINGS.alexa_password)

    def _cache_dir(self) -> Path:
        cache_dir = SETTINGS.home / "state" / "alexapy"
        (cache_dir / ".storage").mkdir(parents=True, exist_ok=True)
        return cache_dir

    def _output_path(self, name: str) -> str:
        return str(self._cache_dir() / name)

    def _new_login(self):
        from alexapy import AlexaLogin

        return AlexaLogin(
            SETTINGS.alexa_url,
            SETTINGS.alexa_email,
            SETTINGS.alexa_password,
            self._output_path,
            otp_secret=SETTINGS.alexa_otp_secret,
        )

    def _cookie_files(self) -> List[Path]:
        cache = self._cache_dir()
        if not SETTINGS.alexa_email:
            return []
        return [
            cache / ".storage" / f"alexa_media.{SETTINGS.alexa_email}.pickle",
            cache / f"alexa_media.{SETTINGS.alexa_email}.pickle",
            cache / ".storage" / f"alexa_media.{SETTINGS.alexa_email}.txt",
        ]

    def _cookie_ready(self) -> bool:
        for path in self._cookie_files():
            with contextlib.suppress(Exception):
                if path.exists() and path.stat().st_size > 0:
                    return True
        return False

    def _cookie_report(self) -> List[str]:
        lines: List[str] = []
        for path in self._cookie_files():
            try:
                if path.exists():
                    lines.append(f"- {path.name}: {path.stat().st_size} bytes")
                else:
                    lines.append(f"- {path.name}: no existe")
            except Exception as exc:
                lines.append(f"- {path.name}: error {exc}")
        return lines or ["- sin ruta de cookie porque falta email Alexa."]

    def _session_cookie_count(self, login: Any) -> int:
        with contextlib.suppress(Exception):
            jar = getattr(getattr(login, "session", None), "cookie_jar", None)
            if jar is not None:
                return len(list(jar))
        return 0

    def _proxy_cookie_count(self, proxy: Any) -> int:
        with contextlib.suppress(Exception):
            cookies = getattr(getattr(proxy, "session", None), "cookies", None)
            if cookies is not None:
                return len(cookies)
        return 0

    def _copy_proxy_cookies(self, login: Any, proxy: Any) -> int:
        """AlexaPy's proxy can hold valid Amazon cookies before auth fields update."""
        with contextlib.suppress(Exception):
            proxy_session = getattr(proxy, "session", None)
            login_session = getattr(login, "session", None)
            cookies = getattr(proxy_session, "cookies", None)
            jar = getattr(login_session, "cookie_jar", None)
            if cookies is not None and jar is not None:
                jar.update_cookies(cookies)
        return self._session_cookie_count(login)

    async def _try_complete_auth(self, login: Any, proxy: Any, alexa_api_cls: Any) -> bool:
        cookie_count = self._copy_proxy_cookies(login, proxy)
        self._state_update(
            captured_code=bool(getattr(login, "authorization_code", None)),
            captured_token=bool(getattr(login, "access_token", None)),
            captured_refresh=bool(getattr(login, "refresh_token", None)),
            proxy_cookies=self._proxy_cookie_count(proxy),
            session_cookies=cookie_count,
            last_check=utc_now(),
        )
        if not (getattr(login, "authorization_code", None) or getattr(login, "access_token", None) or cookie_count):
            return False
        try:
            ok = await login.test_loggedin()
        except Exception as exc:
            self._state_update(last_auth_error=redact_secrets(f"{type(exc).__name__}: {exc}"))
            return False
        if not ok:
            self._state_update(last_auth_error="Amazon todavia no confirma sesion AlexaPy.")
            return False
        with contextlib.suppress(Exception):
            await login.save_cookiefile()
        devices = await alexa_api_cls.get_devices(login) or []
        chosen = self._choose_device(devices) if devices else {}
        self._state_update(
            state="authenticated",
            url="",
            authenticated_at=utc_now(),
            captured_code=bool(getattr(login, "authorization_code", None)),
            captured_token=bool(getattr(login, "access_token", None)),
            captured_refresh=bool(getattr(login, "refresh_token", None)),
            proxy_cookies=self._proxy_cookie_count(proxy),
            session_cookies=self._session_cookie_count(login),
            devices=[self._device_name(device) for device in devices],
            chosen=self._device_name(chosen) if chosen else "",
            last_auth_error="",
        )
        return True

    def ready_for_voice(self) -> bool:
        return bool(self.home.configured() and SETTINGS.echo_ha_notify_service) or self._cookie_ready()

    def _state_copy(self) -> Dict[str, Any]:
        with self._auth_lock:
            return dict(self._auth_state)

    def _state_update(self, **updates: Any) -> None:
        with self._auth_lock:
            self._auth_state.update(updates)

    def _login_status_message(self, status: Optional[Dict[str, Any]]) -> str:
        status = status or {}
        if status.get("captcha_required"):
            return "Amazon pide CAPTCHA; usa /echo_auth start y completalo en el navegador."
        if status.get("securitycode_required") or status.get("verificationcode_required"):
            return "Amazon pide codigo de verificacion/2FA; usa /echo_auth start o configura EVA_ALEXA_OTP_SECRET."
        if status.get("authselect_required") or status.get("claimspicker_required"):
            return "Amazon pide elegir metodo de verificacion; usa /echo_auth start."
        if status.get("action_required"):
            return "Amazon requiere una accion de seguridad en navegador; usa /echo_auth start."
        if status.get("login_failed"):
            return f"Amazon rechazo el login: {status.get('login_failed')}."
        return "Amazon no completo el login; usa /echo_auth start para capturar una sesion autorizada."

    def _target_name(self) -> str:
        return (STORE.get_kv("echo_target_name", "") or SETTINGS.echo_device_name or "").strip()

    def _target_label(self) -> str:
        target = self._target_name()
        if normalize_for_search(target) in {"this device", "telefono", "celular", "app alexa", "iphone", "mobile"}:
            return "Alexa del celular / app Alexa"
        return target or "auto: primer dispositivo Alexa disponible"

    def status(self) -> str:
        auth = self._state_copy()
        auth_state = str(auth.get("state", "idle"))
        target = self._target_label()
        if auth_state == "waiting" and auth.get("url"):
            auth_line = f"proxy activo: {auth.get('url')}"
        elif auth_state == "authenticated":
            auth_line = "autenticado"
        elif auth_state == "error":
            auth_line = "error: " + clean_text(str(auth.get("error", "")), 160)
        else:
            auth_line = auth_state
        return "\n".join([
            "Alexa Body Bridge EVA:",
            f"- Home Assistant notify: {SETTINGS.echo_ha_notify_service or 'no configurado'}",
            f"- Objetivo de voz: {target}",
            f"- Echo Show requerido: no; puede quedar pausado mientras se usa Alexa del celular si Amazon la expone como dispositivo.",
            f"- AlexaPy instalado: {self.alexapy_available()}",
            f"- AlexaPy credenciales: {'configuradas' if self.alexa_configured() else 'FALTA'}",
            f"- Cookie Alexa autorizada: {'OK' if self._cookie_ready() else 'pendiente'}",
            f"- Auth proxy: {auth_line}",
            f"- Modo cuerpo EVA: {'activo' if self.body_enabled() else 'apagado'}",
            f"- Autonomia dispositivos: {'activa' if self.autonomy_enabled() else 'apagada'}",
            f"- Home Assistant: {'OK' if self.home.configured() else 'pendiente'}",
            "Uso: /alexa_mobile | /echo_auth start|status|diagnose|reset | /echo_devices | /echo_target nombre | /echo_body on | /echo_autonomy on | /echo habla texto | /echo volumen 40 | /echo media",
        ])

    def _ha_notify(self, message: str, title: str = "EVA", announce: bool = False) -> Optional[str]:
        service_name = SETTINGS.echo_ha_notify_service
        if not service_name:
            return None
        payload: Dict[str, Any] = {"message": message, "title": title}
        if announce:
            payload["data"] = {"type": "announce"}
        target = self._target_name()
        if target:
            payload["target"] = [target]
        return self.home.call(service_name + " " + json.dumps(payload, ensure_ascii=False))

    def _choose_device(self, devices: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not devices:
            raise RuntimeError("AlexaPy no devolvio dispositivos Alexa.")
        wanted = normalize_for_search(self._target_name())
        chosen = devices[0]
        if wanted:
            mobile_wanted = wanted in {"this device", "telefono", "celular", "app alexa", "alexa del telefono", "iphone", "mobile"}
            scored: List[Tuple[int, Dict[str, Any]]] = []
            for device in devices:
                haystack = normalize_for_search(json.dumps(device, ensure_ascii=False))
                if wanted in haystack:
                    scored.append((100, device))
                    continue
                if mobile_wanted:
                    score = 0
                    for marker in ("this device", "alexa app", "alexaapps", "mobile", "phone", "iphone", "android", "ios", "app"):
                        if marker in haystack:
                            score += 25
                    if score:
                        scored.append((score, device))
            if scored:
                scored.sort(key=lambda item: item[0], reverse=True)
                return scored[0][1]
        return chosen

    class _AlexaDeviceAdapter:
        """Adapter for alexapy 1.29+: API methods expect device attributes, not raw dicts."""

        def __init__(self, payload: Dict[str, Any]):
            self.payload = payload
            self._device_type = str(payload.get("deviceType") or payload.get("deviceTypeId") or payload.get("deviceFamily") or "").strip()
            self.device_serial_number = str(payload.get("serialNumber") or payload.get("deviceSerialNumber") or "").strip()
            self._locale = str(payload.get("locale") or payload.get("language") or "").strip()
            self._device_family = str(payload.get("deviceFamily") or payload.get("family") or "").strip()
            members = payload.get("clusterMembers") or payload.get("cluster_members") or []
            if isinstance(members, list):
                self._cluster_members = [str(x) for x in members]
            else:
                self._cluster_members = []

    def _adapt_device(self, device: Dict[str, Any]) -> Any:
        adapted = self._AlexaDeviceAdapter(device)
        if not adapted._device_type or not adapted.device_serial_number:
            raise RuntimeError("AlexaPy devolvio un dispositivo sin deviceType o serialNumber.")
        return adapted

    @staticmethod
    def _device_name(device: Any) -> str:
        if isinstance(device, dict):
            return str(
                device.get("accountName")
                or device.get("deviceFamily")
                or device.get("deviceType")
                or "Echo"
            )
        payload = getattr(device, "payload", {}) if hasattr(device, "payload") else {}
        if isinstance(payload, dict):
            return EchoBridge._device_name(payload)
        return str(getattr(device, "account_name", None) or getattr(device, "_device_family", None) or "Echo")

    async def _alexa_api(self):
        from alexapy import AlexaAPI

        login = self._new_login()
        try:
            cookies = await login.load_cookie()
            await login.login(cookies=cookies or None)
            if login.status and not login.status.get("login_successful") and any(
                login.status.get(key)
                for key in (
                    "captcha_required",
                    "securitycode_required",
                    "verificationcode_required",
                    "authselect_required",
                    "claimspicker_required",
                    "action_required",
                    "login_failed",
                )
            ):
                raise RuntimeError(self._login_status_message(login.status))
            try:
                devices = await AlexaAPI.get_devices(login) or []
            except Exception as exc:
                raise RuntimeError("Amazon no entrego la lista de dispositivos; ejecuta /echo_auth start y completa la verificacion web/2FA/CAPTCHA.") from exc
            if not devices:
                raise RuntimeError("AlexaPy no devolvio dispositivos Echo; Amazon puede requerir verificacion web, 2FA o CAPTCHA.")
            chosen = self._choose_device(devices)
            return AlexaAPI(self._adapt_device(chosen), login), chosen, login, devices
        except Exception:
            with contextlib.suppress(Exception):
                await login.close()
            raise

    async def _auth_async(self) -> None:
        from alexapy import AlexaAPI, AlexaProxy

        login = self._new_login()
        proxy = AlexaProxy(login, SETTINGS.alexa_proxy_base_url)
        self._auth_login = login
        self._auth_proxy = proxy
        try:
            await proxy.start_proxy(host=SETTINGS.alexa_proxy_bind)
            login.proxy_url = str(proxy.access_url())
            self._state_update(
                state="waiting",
                url=login.proxy_url,
                started_at=utc_now(),
                expires_at=datetime.utcfromtimestamp(time.time() + SETTINGS.alexa_proxy_timeout).isoformat() + "Z",
                error="",
                devices=[],
            )
            deadline = time.time() + max(60, SETTINGS.alexa_proxy_timeout)
            inactive_since: Optional[float] = None
            while time.time() < deadline:
                if await self._try_complete_auth(login, proxy, AlexaAPI):
                    break
                if getattr(proxy, "active", False):
                    inactive_since = None
                else:
                    inactive_since = inactive_since or time.time()
                    if time.time() - inactive_since >= 12:
                        break
                await asyncio.sleep(1)
            if self._state_copy().get("state") == "waiting":
                with contextlib.suppress(Exception):
                    await self._try_complete_auth(login, proxy, AlexaAPI)
            if self._state_copy().get("state") == "waiting":
                detail = self._state_copy().get("last_auth_error") or "Tiempo agotado esperando verificacion Amazon."
                self._state_update(state="expired", url="", error=detail)
        except Exception as exc:
            self._state_update(state="error", url="", error=redact_secrets(f"{type(exc).__name__}: {exc}"))
        finally:
            with contextlib.suppress(Exception):
                await proxy.stop_proxy()
            with contextlib.suppress(Exception):
                await login.close()

    def _auth_thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        self._auth_loop = loop
        try:
            loop.run_until_complete(self._auth_async())
        finally:
            with contextlib.suppress(Exception):
                loop.close()

    def start_auth(self) -> str:
        if not self.alexapy_available():
            return "AlexaPy no esta instalado. Ejecuta: python -m pip install alexapy"
        if not self.alexa_configured():
            return "Faltan EVA_ALEXA_EMAIL y EVA_ALEXA_PASSWORD en .env."
        state = self._state_copy()
        if state.get("state") == "waiting" and self._auth_thread and self._auth_thread.is_alive():
            return self.auth_status()
        self._state_update(
            state="starting",
            url="",
            error="",
            last_auth_error="",
            devices=[],
            captured_code=False,
            captured_token=False,
            captured_refresh=False,
            proxy_cookies=0,
            session_cookies=0,
        )
        self._auth_thread = threading.Thread(target=self._auth_thread_main, name="eva-alexa-auth", daemon=True)
        self._auth_thread.start()
        for _ in range(50):
            time.sleep(0.1)
            state = self._state_copy()
            if state.get("url") or state.get("state") in {"error", "expired"}:
                break
        state = self._state_copy()
        if SETTINGS.alexa_proxy_auto_open and state.get("url") and os.name == "nt":
            with contextlib.suppress(Exception):
                os.startfile(str(state["url"]))  # type: ignore[attr-defined]
                self._state_update(opened_browser=True)
        return self.auth_status()

    def stop_auth(self) -> str:
        proxy = self._auth_proxy
        loop = self._auth_loop
        if proxy and loop and getattr(proxy, "active", False):
            with contextlib.suppress(Exception):
                asyncio.run_coroutine_threadsafe(proxy.stop_proxy(), loop)
            self._state_update(state="cancelled", url="", error="Cancelado por comando.")
            return "Proxy Alexa detenido."
        self._state_update(state="idle", url="")
        return "No habia proxy Alexa activo."

    def reset_auth(self) -> str:
        self.stop_auth()

        async def runner() -> None:
            login = self._new_login()
            try:
                await login.delete_cookiefile()
            finally:
                with contextlib.suppress(Exception):
                    await login.close()

        try:
            asyncio.run(runner())
        except Exception as exc:
            STORE.error("echo.auth_reset", exc)
            return "No pude limpiar cookies Alexa: " + clean_text(redact_secrets(str(exc)), 500)
        self._state_update(
            state="idle",
            url="",
            error="",
            last_auth_error="",
            captured_code=False,
            captured_token=False,
            captured_refresh=False,
            proxy_cookies=0,
            session_cookies=0,
        )
        return "Cookies/estado Alexa limpiados. Ejecuta /echo_auth start para autorizar de nuevo."

    def auth_status(self) -> str:
        state = self._state_copy()
        lines = [
            "Autenticacion Alexa/Echo:",
            f"- Cookie autorizada: {'OK' if self._cookie_ready() else 'pendiente'}",
            f"- Estado proxy: {state.get('state', 'idle')}",
            f"- Bind local: {SETTINGS.alexa_proxy_bind}",
            f"- Base URL: {SETTINGS.alexa_proxy_base_url}",
        ]
        if state.get("url"):
            lines.extend([
                f"- URL para abrir en este PC: {state['url']}",
                "Abre esa URL, completa Amazon/2FA/CAPTCHA y vuelve con /echo_auth status.",
            ])
        if state.get("opened_browser"):
            lines.append("- Navegador del PC: apertura solicitada automaticamente.")
        if state.get("chosen"):
            lines.append(f"- Echo elegido: {state['chosen']}")
        if state.get("devices"):
            lines.append("- Dispositivos: " + ", ".join(map(str, state["devices"][:10])))
        captured = []
        if state.get("captured_code"):
            captured.append("authorization_code")
        if state.get("captured_token"):
            captured.append("access_token")
        if state.get("captured_refresh"):
            captured.append("refresh_token")
        if state.get("proxy_cookies") or state.get("session_cookies"):
            captured.append(f"cookies proxy/sesion={state.get('proxy_cookies', 0)}/{state.get('session_cookies', 0)}")
        if captured:
            lines.append("- Captura: " + ", ".join(captured))
        if state.get("last_auth_error"):
            lines.append("- Ultimo intento: " + clean_text(str(state["last_auth_error"]), 500))
        if state.get("error"):
            lines.append("- Error: " + clean_text(str(state["error"]), 600))
        return "\n".join(lines)

    def auth_diagnose(self) -> str:
        lines = [
            "Diagnostico Alexa/Echo:",
            f"- AlexaPy instalado: {self.alexapy_available()}",
            f"- Credenciales: {'configuradas' if self.alexa_configured() else 'FALTA'}",
            f"- Dominio Amazon: {SETTINGS.alexa_url}",
            f"- Bind proxy: {SETTINGS.alexa_proxy_bind}",
            f"- Base URL proxy: {SETTINGS.alexa_proxy_base_url}",
            "- Cookies:",
            *self._cookie_report(),
        ]
        if not self.alexapy_available() or not self.alexa_configured():
            return "\n".join(lines)

        async def runner() -> str:
            login = self._new_login()
            try:
                cookies = await login.load_cookie()
                if not cookies:
                    return "- Test cookie: no hay cookie cargable. Ejecuta /echo_auth start."
                await login.login(cookies=cookies)
                ok = await login.test_loggedin()
                if not ok:
                    return "- Test cookie: fallo. Amazon requiere reautorizacion web/2FA/CAPTCHA."
                from alexapy import AlexaAPI

                devices = await AlexaAPI.get_devices(login) or []
                names = [self._device_name(device) for device in devices[:10]]
                return "- Test cookie: OK\n- Dispositivos: " + (", ".join(names) if names else "sin dispositivos devueltos")
            finally:
                with contextlib.suppress(Exception):
                    await login.close()

        try:
            lines.append(asyncio.run(runner()))
        except Exception as exc:
            STORE.error("echo.auth_diagnose", exc)
            lines.append("- Test cookie: error " + clean_text(redact_secrets(f"{type(exc).__name__}: {exc}"), 900))
        return "\n".join(lines)

    def auth_command(self, rest: str) -> str:
        action = (rest or "status").strip().lower()
        if action in {"start", "iniciar", "login", "conectar", "auth"}:
            return self.start_auth()
        if action in {"stop", "cancelar", "detener"}:
            return self.stop_auth()
        if action in {"diagnose", "diagnostico", "diagnóstico", "debug"}:
            return self.auth_diagnose()
        if action in {"reset", "limpiar", "borrar", "reiniciar"}:
            return self.reset_auth()
        if action in {"test", "probar", "devices", "dispositivos"}:
            return self.devices()
        return self.auth_status()

    def devices(self) -> str:
        async def runner() -> str:
            api, chosen, login, devices = await self._alexa_api()
            try:
                selected = self._device_name(chosen)
                configured = self._target_name() or "auto"
                lines = [f"Dispositivos Alexa detectados. Objetivo EVA: {selected} (configurado: {configured})"]
                for device in devices:
                    name = self._device_name(device)
                    family = device.get("deviceFamily") or device.get("deviceType") or "tipo desconocido"
                    marker = " <- objetivo" if device is chosen else ""
                    lines.append(f"- {name} | {family}{marker}")
                return "\n".join(lines)
            finally:
                with contextlib.suppress(Exception):
                    await login.close()

        try:
            return asyncio.run(runner())
        except Exception as exc:
            STORE.error("echo.devices", exc)
            detail = clean_text(redact_secrets(f"{type(exc).__name__}: {exc}"), 1000)
            if detail.endswith(":"):
                detail += " Amazon no entrego la lista de dispositivos; ejecuta /echo_auth start y completa la verificacion web/2FA/CAPTCHA."
            return f"No pude listar dispositivos Alexa: {detail}"

    def mobile_mode(self, rest: str = "") -> str:
        action = normalize_for_search(rest or "")
        STORE.set_kv("echo_target_name", "this device")
        STORE.set_kv("echo_body_enabled", "false")
        STORE.set_kv("echo_autonomy_enabled", "false")
        STORE.event("echo.mobile_mode", {"action": action or "safe"})
        lines = [
            "Modo Alexa celular activado:",
            "- Echo Show queda pausado como requisito. EVA ya no depende de ese equipo.",
            "- Objetivo guardado: Alexa del celular / app Alexa, si Amazon la entrega en la lista de dispositivos.",
            "- Voz automatica apagada por seguridad; puedes activarla con /echo_body on cuando una prueba funcione.",
            "- Avisos proactivos por Alexa apagados por seguridad; puedes activarlos con /echo_autonomy on despues de probar.",
            "- Prueba manual: /echo habla EVA conectada al celular.",
            "- Ver dispositivos reales: /echo_devices.",
        ]
        if action in {"test", "probar"}:
            lines.append("")
            lines.append(self.speak_now("EVA esta probando comunicacion con la Alexa del celular.", announce=False))
        return "\n".join(lines)

    def target_command(self, rest: str) -> str:
        target = (rest or "").strip()
        low = normalize_for_search(target)
        if not target or low in {"status", "estado", "actual"}:
            return (
                "Objetivo Alexa actual: "
                + self._target_label()
                + "\nUsa /echo_devices para ver nombres reales y /echo_target nombre para elegir."
            )
        if low in {"clear", "limpiar", "auto", "default", "automatico"}:
            STORE.set_kv("echo_target_name", "")
            return "Objetivo Alexa limpiado. EVA usara el primer dispositivo disponible o EVA_ECHO_DEVICE_NAME si existe."
        if low in {"list", "lista", "devices", "dispositivos"}:
            return self.devices()
        aliases = {
            "telefono": "this device",
            "celular": "this device",
            "app alexa": "this device",
            "alexa del telefono": "this device",
            "alexa celular": "this device",
            "iphone": "this device",
            "mobile": "this device",
            "this device": "this device",
            "echo show": "echo show",
            "echo show 5": "echo show",
        }
        wanted_text = aliases.get(low, target)

        async def runner() -> str:
            from alexapy import AlexaAPI

            login = self._new_login()
            try:
                cookies = await login.load_cookie()
                await login.login(cookies=cookies or None)
                devices = await AlexaAPI.get_devices(login) or []
                if not devices:
                    return "Amazon no devolvio dispositivos. Ejecuta /echo_auth start y completa la verificacion."
                wanted = normalize_for_search(wanted_text)
                scored: List[Tuple[int, Dict[str, Any]]] = []
                for device in devices:
                    name = self._device_name(device)
                    haystack = normalize_for_search(name + " " + json.dumps(device, ensure_ascii=False))
                    score = 0
                    if wanted and wanted in haystack:
                        score += 100
                    if wanted == "this device":
                        for marker in ("this device", "alexa app", "alexaapps", "mobile", "phone", "iphone", "android", "ios", "app"):
                            if marker in haystack:
                                score += 25
                    if wanted and any(part and part in haystack for part in wanted.split()):
                        score += 20
                    if score:
                        scored.append((score, device))
                if not scored:
                    names = ", ".join(self._device_name(device) for device in devices[:12])
                    return f"No encontre un Alexa que coincida con '{target}'. Dispositivos vistos: {names}"
                scored.sort(key=lambda item: item[0], reverse=True)
                chosen = scored[0][1]
                chosen_name = self._device_name(chosen)
                STORE.set_kv("echo_target_name", "this device" if wanted_text == "this device" else chosen_name)
                STORE.event("echo.target", {"target": chosen_name, "query": target})
                display = "Alexa del celular / app Alexa" if wanted_text == "this device" else chosen_name
                return f"Objetivo Alexa actualizado: {display}\nDetectado por Amazon: {chosen_name}\nPrueba: /echo habla EVA conectada a {display}"
            finally:
                with contextlib.suppress(Exception):
                    await login.close()

        try:
            return asyncio.run(runner())
        except Exception as exc:
            STORE.error("echo.target", exc)
            return "No pude elegir dispositivo Alexa: " + clean_text(redact_secrets(f"{type(exc).__name__}: {exc}"), 1000)

    def body_enabled(self) -> bool:
        raw = STORE.get_kv("echo_body_enabled", "true" if SETTINGS.echo_body_enabled else "false")
        return str(raw).strip().lower() in {"1", "true", "yes", "on", "si", "sí", "activo"}

    def body_command(self, rest: str) -> str:
        action = (rest or "status").strip().lower()
        if action in {"on", "activar", "activo", "si", "sí", "true"}:
            STORE.set_kv("echo_body_enabled", "true")
            status = "Modo cuerpo activado: las respuestas naturales de EVA se hablaran por el objetivo Alexa cuando este autenticado."
        elif action in {"off", "apagar", "desactivar", "false", "no"}:
            STORE.set_kv("echo_body_enabled", "false")
            status = "Modo cuerpo apagado."
        elif action in {"test", "probar"}:
            if not self.ready_for_voice():
                return "Modo cuerpo listo, pero falta autorizar Alexa con /echo_auth start o configurar Home Assistant notify."
            return self.speak_now("EVA esta conectada al objetivo Alexa y lista para hablar.", announce=False)
        else:
            status = "Modo cuerpo: " + ("activo" if self.body_enabled() else "apagado")
        if self.body_enabled() and not self.ready_for_voice():
            if self.alexa_configured() and self.alexapy_available():
                status += "\nAlexa aun no esta autorizada. Inicio el proxy de autenticacion para completar Amazon/2FA/CAPTCHA:\n"
                status += self.start_auth()
            else:
                status += "\nFalta autorizar Alexa con /echo_auth start o configurar Home Assistant notify."
        return status

    def autonomy_enabled(self) -> bool:
        raw = STORE.get_kv("echo_autonomy_enabled", "false")
        return str(raw).strip().lower() in {"1", "true", "yes", "on", "si", "sÃ­", "s\u00ed", "activo"}

    def autonomy_command(self, rest: str) -> str:
        action = (rest or "status").strip().lower()
        if action in {"on", "activar", "activo", "si", "sÃ­", "s\u00ed", "true"}:
            STORE.set_kv("echo_autonomy_enabled", "true")
            status = (
                "Autonomia Alexa activada. EVA puede usar el objetivo Alexa para avisos proactivos "
                "de camara/sistema cuando haya eventos reales."
            )
        elif action in {"off", "apagar", "desactivar", "false", "no"}:
            STORE.set_kv("echo_autonomy_enabled", "false")
            status = "Autonomia Alexa apagada."
        elif action in {"test", "probar"}:
            if not self.ready_for_voice():
                return "Autonomia lista, pero Alexa necesita autorizacion o Home Assistant notify."
            return self.speak_now("EVA autonomia de dispositivos activa. Puedo avisarte por Alexa cuando haya eventos reales.", announce=True)
        else:
            status = "Autonomia Alexa: " + ("activa" if self.autonomy_enabled() else "apagada")
        if self.autonomy_enabled() and not self.ready_for_voice():
            status += "\nAlexa aun no esta lista para voz. Usa /echo_auth start si la cookie expira."
        status += "\nAlcance real: voz, anuncios, volumen, estado multimedia y alertas si el dispositivo objetivo lo soporta. La camara interna del Echo/app Alexa no se simula."
        return status

    def capabilities(self) -> str:
        return "\n".join([
            "Capacidades reales de Alexa Body en EVA:",
            "- Voz: TTS y anuncios por AlexaPy.",
            "- Bocina: volumen, parar, pausar, continuar, siguiente, anterior.",
            "- Estado: lectura real del reproductor multimedia cuando Amazon lo entrega.",
            "- No molestar: activar/desactivar DND.",
            "- Celular/app Alexa: se puede elegir como objetivo si Amazon lo expone como dispositivo compatible.",
            "- Pantalla: requiere Home Assistant notify, Echo compatible o rutina Alexa configurada.",
            "- Camara Echo/app Alexa: AlexaPy no expone snapshot/stream directo; EVA no lo finge.",
            "- Ojos de EVA: usa /echo_see con Eoolii o Home Assistant camera.* cuando esten configurados.",
            "- Autonomia: /echo_autonomy on permite avisos proactivos por Alexa ante eventos reales.",
        ])

    def _speech_text(self, text: str) -> str:
        voice = redact_secrets(text)
        voice = re.sub(r"\[\[EVA_SEND_FILE:.*?\]\]", " ", voice, flags=re.DOTALL)
        voice = re.sub(r"```.*?```", " ", voice, flags=re.DOTALL)
        voice = re.sub(r"`([^`]*)`", r"\1", voice)
        voice = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", voice)
        voice = re.sub(r"https?://\S+", " ", voice)
        voice = re.sub(r"[*_#>~-]+", " ", voice)
        return clean_text(voice, max(120, SETTINGS.echo_body_max_chars)).strip()

    def speak_now(self, message: str, announce: bool = False) -> str:
        message = self._speech_text(message)
        if not message:
            return "No hay texto util para hablar por Alexa."
        if not self.ready_for_voice():
            if self.alexa_configured() and self.alexapy_available():
                return "Alexa necesita autorizacion web antes de hablar por el dispositivo objetivo.\n" + self.start_auth()
            return "Alexa no esta lista: falta Home Assistant notify o autorizacion AlexaPy con /echo_auth start."
        via_ha = self._ha_notify(message, title="EVA alerta" if announce else "EVA", announce=announce)
        return via_ha or self._run_alexa("announce" if announce else "tts", message)

    def speak_response_async(self, message: str) -> bool:
        if not self.body_enabled() or not self.ready_for_voice():
            return False
        message = self._speech_text(message)
        if not message:
            return False

        def worker() -> None:
            result = self.speak_now(message, announce=False)
            STORE.event("echo_body_speak", {"ok": not result.startswith("No pude"), "result": clean_text(result, 400)})

        threading.Thread(target=worker, name="eva-echo-speak", daemon=True).start()
        return True

    def _run_alexa(self, action: str, message: str) -> str:
        if not self.alexapy_available():
            return "AlexaPy no esta instalado. Ejecuta: python -m pip install alexapy"
        if not self.alexa_configured():
            return "AlexaPy requiere EVA_ALEXA_EMAIL y EVA_ALEXA_PASSWORD en .env."

        async def runner() -> str:
            api, device, login, _devices = await self._alexa_api()
            try:
                if action == "announce":
                    await api.send_announcement(message, title="EVA")
                elif action == "custom":
                    await api.run_custom(message)
                elif action == "volume":
                    value = max(0, min(100, float(message)))
                    await api.set_volume(value)
                elif action == "stop":
                    await api.stop()
                elif action == "pause":
                    await api.pause()
                elif action == "play":
                    await api.play()
                elif action == "next":
                    await api.next()
                elif action == "previous":
                    await api.previous()
                elif action == "dnd_on":
                    await api.set_dnd_state(True)
                elif action == "dnd_off":
                    await api.set_dnd_state(False)
                elif action == "dropin_notification":
                    await api.send_dropin_notification(message or "EVA solicita abrir Drop In desde la app Alexa.", title="EVA Drop In")
                elif action == "state":
                    state = await api.get_state()
                    name = self._device_name(device)
                    body = clean_text(json.dumps(state or {}, ensure_ascii=False, indent=2), 3000)
                    return f"Estado multimedia real de {name}:\n{body or '{}'}"
                else:
                    await api.send_tts(message)
                name = self._device_name(device)
                return f"Ejecutado por AlexaPy en {name}: {action}"
            finally:
                with contextlib.suppress(Exception):
                    await login.close()

        try:
            return asyncio.run(runner())
        except Exception as exc:
            STORE.error("echo.alexapy", exc)
            detail = clean_text(redact_secrets(f"{type(exc).__name__}: {exc}"), 1000)
            if detail.endswith(":"):
                detail += " Amazon no completo el login; puede requerir verificacion web, 2FA o CAPTCHA."
            return f"No pude ejecutar AlexaPy: {detail}"

    def command(self, rest: str) -> str:
        action, _, message = rest.strip().partition(" ")
        action = action.lower().strip()
        message = message.strip()
        if not action:
            return self.status()
        if action in {"status", "estado"}:
            return self.status()
        if action in {"capabilities", "capacidades", "puede", "puedes"}:
            return self.capabilities()
        if action in {"autonomy", "autonomia", "autonomo", "autonoma"}:
            return self.autonomy_command(message)
        if action in {"auth", "login", "conectar"}:
            return self.auth_command(message or "start")
        if action in {"devices", "dispositivos", "lista"}:
            return self.devices()
        if action in {"target", "objetivo", "dispositivo", "usar", "elige", "selecciona"}:
            return self.target_command(message)
        if action in {"body", "cuerpo"}:
            return self.body_command(message)
        if action in {"habla", "decir", "di", "tts"}:
            if not message:
                return "Uso: /echo habla texto"
            return self.speak_now(message, announce=False)
        if action in {"alerta", "anuncia", "announce"}:
            if not message:
                return "Uso: /echo alerta texto"
            return self.speak_now(message, announce=True)
        if action in {"volumen", "volume"}:
            value = re.search(r"\d+(?:\.\d+)?", message)
            if not value:
                return "Uso: /echo volumen 40"
            return self._run_alexa("volume", value.group(0))
        if action in {"parar", "para", "stop", "silencio"}:
            return self._run_alexa("stop", "stop")
        if action in {"pausa", "pause"}:
            return self._run_alexa("pause", "pause")
        if action in {"continua", "continuar", "play", "reproducir"}:
            return self._run_alexa("play", "play")
        if action in {"siguiente", "next"}:
            return self._run_alexa("next", "next")
        if action in {"anterior", "previous", "prev"}:
            return self._run_alexa("previous", "previous")
        if action in {"media", "reproductor", "playing"}:
            return self._run_alexa("state", "state")
        if action in {"dropin", "drop_in"}:
            return self._run_alexa("dropin_notification", message)
        if action in {"no_molestar", "dnd"}:
            if message.lower() in {"on", "activar", "activo", "true", "si", "sí"}:
                return self._run_alexa("dnd_on", "on")
            if message.lower() in {"off", "apagar", "desactivar", "false", "no"}:
                return self._run_alexa("dnd_off", "off")
            return "Uso: /echo no_molestar on|off"
        if action in {"muestra", "pantalla", "display"}:
            if not message:
                return "Uso: /echo muestra texto"
            via_ha = self._ha_notify(message, title="EVA", announce=False)
            if via_ha:
                return via_ha
            return "Mostrar texto en pantalla requiere EVA_ECHO_HA_NOTIFY_SERVICE o una rutina Alexa/Home Assistant configurada."
        if action in {"camara", "camera"}:
            return (
                "La camara interna del Echo Show no esta expuesta por AlexaPy como snapshot/stream. "
                "EVA no la simula.\n\n"
                + self.home.camera_snapshot(message)
            )
        natural = rest.strip()
        if self.home.configured():
            return self.home.conversation(natural)
        return self._run_alexa("custom", natural)


class AiderBridge:
    def _command(self) -> List[str]:
        configured = SETTINGS.aider_cli
        candidates = command_path_candidates(configured)
        project_venv_cli = Path(__file__).resolve().with_name(".venv311") / "Scripts" / ("aider.exe" if os.name == "nt" else "aider")
        candidates.append(str(project_venv_cli))
        current_python_cli = Path(sys.executable).resolve().parent / ("aider.exe" if os.name == "nt" else "aider")
        candidates.append(str(current_python_cli))
        for candidate in candidates:
            path = Path(candidate)
            if path.exists():
                return [str(path)]
            found = shutil.which(candidate)
            if found and not (os.name == "nt" and found.lower().endswith(".ps1")):
                return [found]
        project_python = Path(__file__).resolve().with_name(".venv311") / "Scripts" / ("python.exe" if os.name == "nt" else "python")
        if project_python.exists():
            return [str(project_python), "-m", "aider"]
        return [sys.executable, "-m", "aider"]

    def effective_model(self) -> str:
        model = SETTINGS.aider_model.strip() or "ollama_chat/qwen3:4b"
        if not SETTINGS.aider_model_auto:
            return model
        low = model.lower()
        if SETTINGS.resource_profile == "low" and low in {"ollama_chat/qwen3:4b", "ollama/qwen3:4b"}:
            return "ollama_chat/qwen3:1.7b"
        if SETTINGS.resource_profile == "performance" and low in {"ollama_chat/qwen3:1.7b", "ollama/qwen3:1.7b"}:
            return "ollama_chat/qwen3:4b"
        return model

    def status(self, live: bool = False) -> str:
        cmd = self._command()
        effective_model = self.effective_model()
        lines = [
            "Aider Bridge EVA:",
            f"- Enabled: {SETTINGS.aider_enabled}",
            f"- CLI: {' '.join(cmd)}",
            f"- Model configurado: {SETTINGS.aider_model}",
            f"- Model efectivo: {effective_model} ({'auto' if SETTINGS.aider_model_auto else 'fijo'}, perfil={SETTINGS.resource_profile})",
            f"- Workspace: {SETTINGS.aider_workspace}",
            f"- Auto commits: {SETTINGS.aider_auto_commits}",
        ]
        if live:
            try:
                proc = subprocess.run(
                    [*cmd, "--version"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=25,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                lines.append(f"- Version: {(proc.stdout or '').strip() or proc.returncode}")
                if proc.returncode != 0:
                    lines.append("- Diagnostico: Aider CLI devolvio error; EVA usara fallback de reporte si una tarea falla.")
            except Exception as exc:
                lines.append(f"- Version: ERROR {exc}")
        return "\n".join(lines)

    def run(self, objective: str, workspace: Optional[Path] = None, timeout: Optional[int] = None) -> str:
        objective = objective.strip()
        if not objective:
            return "Uso: /aider objetivo de codigo"
        if not SETTINGS.aider_enabled:
            return "Aider desactivado por EVA_AIDER_ENABLED=false."
        workspace = (workspace or SETTINGS.aider_workspace).resolve()
        if not str(workspace).startswith(str(SETTINGS.home.resolve())):
            return "Workspace Aider bloqueado fuera de EVA_HOME."
        workspace.mkdir(parents=True, exist_ok=True)
        readme = workspace / "README.md"
        if not readme.exists():
            readme.write_text("# EVA Aider Workspace\n\nWorkspace real para tareas de codigo ejecutadas desde EVA.\n", encoding="utf-8")
        metadata_path = SETTINGS.home / "state" / "aider_model_metadata.json"
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        model_key = self.effective_model()
        litellm_provider = "ollama_chat" if model_key.startswith("ollama_chat/") else "ollama" if model_key.startswith("ollama/") else "openai"
        metadata_path.write_text(json.dumps({
            model_key: {
                "max_tokens": 32768,
                "max_input_tokens": 32768,
                "max_output_tokens": 4096,
                "input_cost_per_token": 0.0,
                "output_cost_per_token": 0.0,
                "litellm_provider": litellm_provider,
                "mode": "chat",
            }
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [
            *self._command(),
            "--model", model_key,
            "--model-metadata-file", str(metadata_path),
            "--message", objective,
            "--yes-always",
            "--no-pretty",
            "--no-stream",
            "--no-check-update",
            "--no-analytics",
            "--no-show-model-warnings",
            "--no-check-model-accepts-settings",
            "--no-show-release-notes",
            "--no-git-commit-verify",
            "--encoding", "utf-8",
            "--no-fancy-input",
            "--chat-language", "espanol",
        ]
        if not SETTINGS.aider_auto_commits:
            cmd.append("--no-auto-commits")
        if SETTINGS.aider_extra_args:
            cmd.extend(shlex.split(SETTINGS.aider_extra_args))
        run_timeout = max(30, int(timeout or SETTINGS.aider_timeout))
        env = os.environ.copy()
        aider_home = SETTINGS.home / "state" / "aider_home"
        aider_home.mkdir(parents=True, exist_ok=True)
        env["HOME"] = str(aider_home)
        env["USERPROFILE"] = str(aider_home)
        env.setdefault("OLLAMA_API_BASE", SETTINGS.ollama_host)
        env.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["AIDER_ENCODING"] = "utf-8"
        env["AIDER_PRETTY"] = "false"
        env["AIDER_STREAM"] = "false"
        env["AIDER_FANCY_INPUT"] = "false"
        env["NO_COLOR"] = "1"
        env["TERM"] = "dumb"
        env.setdefault("LANG", "C.UTF-8")
        env.setdefault("LC_ALL", "C.UTF-8")
        env.setdefault("GIT_AUTHOR_NAME", "EVA Aider")
        env.setdefault("GIT_AUTHOR_EMAIL", "eva-aider@localhost")
        env.setdefault("GIT_COMMITTER_NAME", "EVA Aider")
        env.setdefault("GIT_COMMITTER_EMAIL", "eva-aider@localhost")
        env.setdefault("AIDER_ANALYTICS_DISABLE", "true")
        env.setdefault("AIDER_ANALYTICS", "false")
        env.setdefault("AIDER_CHECK_UPDATE", "false")
        env.setdefault("AIDER_SHOW_MODEL_WARNINGS", "false")
        env.setdefault("AIDER_CHECK_MODEL_ACCEPTS_SETTINGS", "false")
        out_dir = SETTINGS.home / "exports" / "aider"
        out_dir.mkdir(parents=True, exist_ok=True)
        report_path = out_dir / f"aider_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(workspace),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=run_timeout,
                env=env,
                creationflags=WINDOWS_NO_WINDOW,
                stdin=subprocess.DEVNULL,
            )
            output = redact_secrets(proc.stdout or "")
            report_path.write_text(output, encoding="utf-8")
            status = "OK" if proc.returncode == 0 else f"FALLO {proc.returncode}"
            hint = self._failure_hint(output) if proc.returncode != 0 else ""
            STORE.event("aider_run", {"objective": objective[:500], "status": status, "report": str(report_path)})
            return clean_text(
                f"Aider termino: {status}\nWorkspace: {workspace}\nReporte: {report_path}"
                + (f"\nDiagnostico EVA: {hint}" if hint else "")
                + f"\n\n{output[-12000:]}",
                SETTINGS.max_answer_chars,
            )
        except subprocess.TimeoutExpired as exc:
            output = redact_secrets((exc.stdout or "") + "\n" + (exc.stderr or ""))
            report_path.write_text(output, encoding="utf-8")
            STORE.error("aider.timeout", f"Timeout {run_timeout}s: {objective}")
            return f"Aider excedio timeout de {run_timeout}s.\nReporte parcial: {report_path}"
        except Exception as exc:
            STORE.error("aider.run", exc)
            return f"No pude ejecutar Aider real: {exc}"

    @staticmethod
    def _failure_hint(output: str) -> str:
        low = normalize_for_search(output or "")
        if "unicodeencodeerror" in low and "cp1252" in low:
            return (
                "Aider fallo al imprimir salida Unicode en Windows/cp1252. "
                "EVA ahora fuerza UTF-8, salida sin estilos y modo no interactivo; reintenta la tarea."
            )
        if "eoferror" in low and "github issue" in low:
            return "Aider intento abrir un prompt interactivo tras un error; EVA lo ejecuta con stdin cerrado para que no se quede colgado."
        if "timed out" in low or "timeout" in low:
            return "Timeout del agente; conviene dividir la tarea o subir el perfil cuando la PC tenga mas RAM."
        if "model" in low and ("not found" in low or "does not exist" in low):
            return "El modelo configurado no respondio; revisa /resource_profile y /aider_status live."
        return "Revisa el reporte completo; EVA guardo la salida y mantuvo la tarea dentro del workspace seguro."


class GoogleWorkspaceBridge:
    """Estado y pruebas reales de Google Calendar, Drive y Gmail sin exponer credenciales."""

    SERVICES = {
        "gmail": ("gmail", "v1", "https://www.googleapis.com/auth/gmail.readonly"),
        "calendar": ("calendar", "v3", "https://www.googleapis.com/auth/calendar.readonly"),
        "drive": ("drive", "v3", "https://www.googleapis.com/auth/drive.metadata.readonly"),
    }

    def __init__(self, store: Store):
        self.store = store

    @staticmethod
    def _module_available(module: str) -> bool:
        try:
            return importlib.util.find_spec(module) is not None
        except Exception:
            return False

    def dependency_status(self) -> Dict[str, bool]:
        return {
            "googleapiclient": self._module_available("googleapiclient.discovery"),
            "google.oauth2": self._module_available("google.oauth2.credentials"),
            "google.auth": self._module_available("google.auth.transport.requests"),
            "google_auth_oauthlib": self._module_available("google_auth_oauthlib.flow"),
        }

    def dependencies_ready(self) -> bool:
        deps = self.dependency_status()
        return bool(deps["googleapiclient"] and deps["google.oauth2"] and deps["google.auth"])

    @staticmethod
    def _resolve_config_path(raw: str) -> Optional[Path]:
        text = clean_text(raw, 1000).strip()
        if not text:
            return None
        path = Path(os.path.expandvars(os.path.expanduser(text)))
        if not path.is_absolute():
            path = SETTINGS.home / path
        return path.resolve()

    def token_path(self) -> Optional[Path]:
        return self._resolve_config_path(SETTINGS.google_token_file)

    def client_secret_path(self) -> Optional[Path]:
        return self._resolve_config_path(SETTINGS.google_client_secret_file)

    def service_account_path(self) -> Optional[Path]:
        return self._resolve_config_path(SETTINGS.google_service_account_file)

    def scopes(self) -> List[str]:
        raw = SETTINGS.google_scopes or ""
        scopes = [item.strip() for item in re.split(r"[,\s]+", raw) if item.strip()]
        return scopes or [item[2] for item in self.SERVICES.values()]

    def configured(self) -> bool:
        token = self.token_path()
        service_account = self.service_account_path()
        return bool(
            (token and token.exists())
            or (service_account and service_account.exists())
        )

    @staticmethod
    def _path_state(path: Optional[Path], label: str) -> str:
        if not path:
            return f"{label}: no configurado"
        return f"{label}: {'OK' if path.exists() else 'NO EXISTE'} ({path})"

    def _load_credentials(self) -> Tuple[Optional[Any], str]:
        if not SETTINGS.google_workspace_enabled:
            return None, "Google Workspace desactivado por EVA_GOOGLE_WORKSPACE_ENABLED=false."
        if not self.dependencies_ready():
            return None, "Faltan librerias google-api-python-client/google-auth en el venv de EVA."
        scopes = self.scopes()
        service_account = self.service_account_path()
        token = self.token_path()
        try:
            if service_account and service_account.exists():
                from google.oauth2 import service_account as google_service_account  # type: ignore

                creds = google_service_account.Credentials.from_service_account_file(str(service_account), scopes=scopes)
                return creds, "service_account"
            if token and token.exists():
                from google.auth.transport.requests import Request as GoogleAuthRequest  # type: ignore
                from google.oauth2.credentials import Credentials  # type: ignore

                creds = Credentials.from_authorized_user_file(str(token), scopes=scopes)
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(GoogleAuthRequest())
                    with contextlib.suppress(Exception):
                        token.write_text(creds.to_json(), encoding="utf-8")
                if creds and creds.valid:
                    return creds, "oauth_token"
                return None, "Token OAuth existe pero no es valido o no tiene refresh_token."
            return None, "Falta token OAuth o service account. Usa /google_status setup."
        except Exception as exc:
            self.store.error("google_workspace.credentials", exc)
            return None, f"Error cargando credenciales: {type(exc).__name__}: {clean_text(str(exc), 300)}"

    def _build(self, service: str) -> Tuple[Optional[Any], str]:
        if service not in self.SERVICES:
            return None, f"Servicio desconocido: {service}"
        creds, label = self._load_credentials()
        if creds is None:
            return None, label
        try:
            from googleapiclient.discovery import build  # type: ignore

            api_name, version, _scope = self.SERVICES[service]
            client = build(api_name, version, credentials=creds, cache_discovery=False)
            return client, label
        except Exception as exc:
            self.store.error(f"google_workspace.build.{service}", exc)
            return None, f"No pude crear cliente {service}: {type(exc).__name__}: {clean_text(str(exc), 300)}"

    def service_status(self, service: str, live: bool = False) -> str:
        service = (service or "").strip().lower()
        if service not in self.SERVICES:
            return "Uso: /gmail_status [live] | /calendar_status [live] | /drive_status [live]"
        lines = [
            f"Google {service.title()} Bridge EVA:",
            f"- Enabled: {SETTINGS.google_workspace_enabled}",
            f"- Dependencias: {'OK' if self.dependencies_ready() else 'faltan'}",
            f"- Credenciales: {'OK' if self.configured() else 'pendientes'}",
            f"- Scope esperado: {self.SERVICES[service][2]}",
        ]
        if live:
            lines.append(self.live_probe(service))
        return "\n".join(lines)

    def live_probe(self, service: Optional[str] = None) -> str:
        targets = [service] if service else list(self.SERVICES)
        lines = ["Prueba real Google Workspace:"]
        for target in targets:
            if not target:
                continue
            client, source = self._build(target)
            if client is None:
                lines.append(f"- {target}: PENDIENTE ({source})")
                continue
            try:
                if target == "gmail":
                    data = client.users().getProfile(userId="me").execute(num_retries=1)
                    email = clean_text(str(data.get("emailAddress") or "cuenta OK"), 120)
                    lines.append(f"- gmail: OK ({email})")
                elif target == "calendar":
                    data = client.calendarList().list(maxResults=5).execute(num_retries=1)
                    count = len(data.get("items", []) or [])
                    lines.append(f"- calendar: OK ({count} calendarios visibles)")
                elif target == "drive":
                    data = client.about().get(fields="user(displayName,emailAddress),storageQuota(limit,usage)").execute(num_retries=1)
                    user = data.get("user") or {}
                    email = clean_text(str(user.get("emailAddress") or user.get("displayName") or "usuario OK"), 120)
                    lines.append(f"- drive: OK ({email})")
                self.store.event("google_workspace.probe", {"service": target, "status": "ok", "source": source})
            except Exception as exc:
                self.store.error(f"google_workspace.probe.{target}", exc)
                lines.append(f"- {target}: ERROR {type(exc).__name__}: {clean_text(str(exc), 300)}")
        return "\n".join(lines)

    def setup_help(self) -> str:
        token_default = SETTINGS.home / "state" / "google_token.json"
        return "\n".join([
            "Google Workspace para EVA:",
            "- Habilitar APIs en Google Cloud es solo el primer paso.",
            "- Para Gmail/Calendar/Drive de una cuenta personal, EVA necesita OAuth de usuario.",
            "- Instala dependencias: google-api-python-client, google-auth y google-auth-oauthlib.",
            "- Guarda el OAuth client secret fuera del chat y apunta EVA_GOOGLE_CLIENT_SECRET_FILE a ese archivo.",
            f"- Guarda el token OAuth autorizado en EVA_GOOGLE_TOKEN_FILE, por ejemplo: {token_default}",
            "- Scopes seguros por defecto: calendar.readonly, drive.metadata.readonly, gmail.readonly.",
            "- Para acciones de escritura futuras, amplia EVA_GOOGLE_SCOPES conscientemente y con confirmacion.",
            "Comandos: /google_status, /google_status live, /gmail_status live, /calendar_status live, /drive_status live.",
        ])

    def status(self, live: bool = False) -> str:
        deps = self.dependency_status()
        lines = [
            f"Google Workspace Bridge EVA {APP_VERSION}:",
            f"- Enabled: {SETTINGS.google_workspace_enabled}",
            "- APIs objetivo: Gmail, Calendar, Drive",
            "- Dependencias:",
            *[f"  - {name}: {'OK' if ok else 'FALTA'}" for name, ok in deps.items()],
            "- Credenciales:",
            "  - " + self._path_state(self.client_secret_path(), "OAuth client_secret"),
            "  - " + self._path_state(self.token_path(), "OAuth token"),
            "  - " + self._path_state(self.service_account_path(), "Service account"),
            f"- Configurado para prueba real: {self.configured() and self.dependencies_ready()}",
            f"- Scopes activos: {', '.join(self.scopes())}",
        ]
        if live:
            lines.append("")
            lines.append(self.live_probe())
        if not self.dependencies_ready() or not self.configured():
            lines.append("")
            lines.append(self.setup_help())
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)


class ProjectStudio:
    """Coordinador de proyectos completos con carpeta, plan, ejecucion y pruebas."""

    def __init__(self, store: Store):
        self.store = store
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS eva_projects ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, objective TEXT NOT NULL, "
            "workspace TEXT NOT NULL, status TEXT NOT NULL, route TEXT NOT NULL, "
            "created_at TEXT NOT NULL, updated_at TEXT NOT NULL, last_report TEXT NOT NULL DEFAULT '')"
        )

    @staticmethod
    def _slug(text: str) -> str:
        text = normalize_for_search(text or "")
        words = re.findall(r"[a-z0-9]+", text)
        return ("_".join(words[:8]) or f"proyecto_{int(time.time())}")[:80]

    def root(self) -> Path:
        root = SETTINGS.code_workspace / "eva_projects"
        root.mkdir(parents=True, exist_ok=True)
        return root.resolve()

    def _workspace(self, name: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", name.strip())[:80] or f"proyecto_{int(time.time())}"
        path = (self.root() / safe).resolve()
        if not str(path).startswith(str(self.root())):
            raise ValueError("Workspace de proyecto fuera de zona segura.")
        return path

    def _upsert(self, name: str, objective: str, workspace: Path, status: str, route: str, report: str = "") -> None:
        now = utc_now()
        self.store.execute(
            "INSERT INTO eva_projects(name,objective,workspace,status,route,created_at,updated_at,last_report) "
            "VALUES(?,?,?,?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET objective=excluded.objective, workspace=excluded.workspace, "
            "status=excluded.status, route=excluded.route, updated_at=excluded.updated_at, last_report=excluded.last_report",
            [name, clean_text(objective, 4000), str(workspace), status, route, now, now, clean_text(report, 12000)],
        )

    def list_projects(self) -> str:
        rows = self.store.query("SELECT name,status,route,updated_at,workspace FROM eva_projects ORDER BY updated_at DESC LIMIT 20")
        if not rows:
            return "Project Studio: aun no hay proyectos. Usa /project_build objetivo o /project_new nombre | tipo | objetivo."
        lines = ["Project Studio EVA:"]
        for row in rows:
            lines.append(f"- {row['name']} | {row['status']} | {row['route']} | {row['updated_at']}\n  {row['workspace']}")
        return "\n".join(lines)

    def status(self, name: str = "") -> str:
        if not name.strip():
            return self.list_projects()
        slug = self._slug(name)
        rows = self.store.query("SELECT * FROM eva_projects WHERE name=? OR name LIKE ? ORDER BY updated_at DESC LIMIT 1", [slug, f"%{slug}%"])
        if not rows:
            return "Proyecto no encontrado. Usa /project_list."
        row = rows[0]
        workspace = Path(row["workspace"])
        files: List[str] = []
        if workspace.exists():
            for path in sorted(workspace.rglob("*")):
                if path.is_file():
                    with contextlib.suppress(Exception):
                        files.append(str(path.relative_to(workspace)))
                if len(files) >= 40:
                    files.append("...")
                    break
        return "\n".join([
            f"Proyecto: {row['name']}",
            f"- Estado: {row['status']}",
            f"- Ruta: {row['route']}",
            f"- Actualizado: {row['updated_at']}",
            f"- Workspace: {workspace}",
            f"- Objetivo: {clean_text(row['objective'], 700)}",
            "Archivos:",
            "\n".join(f"- {item}" for item in files) if files else "- sin archivos todavia",
            "",
            "Ultimo reporte:",
            clean_text(row["last_report"] or "sin reporte", 3000),
        ])

    def new_project(self, spec: str) -> str:
        parts = [clean_text(p, 4000).strip() for p in spec.split("|", 2)]
        if len(parts) < 3 or not parts[0] or not parts[2]:
            return "Uso: /project_new nombre | tipo | objetivo"
        name = self._slug(parts[0])
        kind = parts[1].lower() or "app"
        objective = parts[2]
        workspace = self._workspace(name)
        workspace.mkdir(parents=True, exist_ok=True)
        (workspace / "PROJECT_BRIEF.md").write_text(
            f"# {name}\n\nTipo: {kind}\n\nObjetivo:\n{objective}\n\nCreado: {time_context_text()}\n",
            encoding="utf-8",
        )
        (workspace / "README.md").write_text(f"# {name}\n\nProyecto creado por EVA Project Studio.\n", encoding="utf-8")
        if "web" in kind or "html" in kind:
            (workspace / "index.html").write_text("<!doctype html>\n<meta charset='utf-8'>\n<title>EVA Project</title>\n<h1>EVA Project Studio</h1>\n", encoding="utf-8")
        elif "python" in kind or "api" in kind:
            (workspace / "main.py").write_text("def main():\n    print('Proyecto EVA listo')\n\nif __name__ == '__main__':\n    main()\n", encoding="utf-8")
        self._upsert(name, objective, workspace, "created", "manual")
        self.store.event("project.new", {"name": name, "kind": kind, "workspace": str(workspace)})
        return f"Proyecto creado: {name}\nWorkspace: {workspace}\nSiguiente paso: /project_build {objective}"

    def _manifest(self, workspace: Path, limit: int = 120) -> str:
        items: List[str] = []
        if not workspace.exists():
            return "Workspace no existe."
        skip = {".git", "__pycache__", ".venv", "node_modules", ".aider.tags.cache.v4"}
        for path in sorted(workspace.rglob("*")):
            if any(part in skip for part in path.parts):
                continue
            rel = path.relative_to(workspace)
            items.append(("/ " if path.is_dir() else "- ") + str(rel))
            if len(items) >= limit:
                items.append("...")
                break
        return "\n".join(items) or "Workspace vacio."

    def _has_implementation_files(self, workspace: Path) -> bool:
        ignored = {
            "README.md",
            "PROJECT_BRIEF.md",
            "EVA_PROJECT_PLAN.md",
            "EVA_PROJECT_REPORT.md",
        }
        skip = {".git", "__pycache__", ".venv", "node_modules", ".aider.tags.cache.v4"}
        for path in workspace.rglob("*"):
            if not path.is_file() or path.name in ignored:
                continue
            if any(part in skip for part in path.parts):
                continue
            return True
        return False

    def _safe_agent(
        self,
        engine: "EvaEngine",
        name: str,
        role: str,
        prompt: str,
        context: str,
        temperature: float,
        max_tokens: int,
        fallback: str,
    ) -> str:
        timeout = max(10, SETTINGS.project_agent_timeout)
        results: "queue.Queue[str]" = queue.Queue(maxsize=1)

        def worker() -> None:
            try:
                value = engine.agent_fast(name, role, prompt, context, temperature, max_tokens)
                results.put(clean_text(value or "", SETTINGS.max_answer_chars) or fallback)
            except Exception as exc:
                self.store.error("project.agent", exc)
                results.put(f"{fallback}\n\n[NO_EJECUTADO] {name} fallo: {exc}")

        thread = threading.Thread(target=worker, name=f"eva-{name.lower()}-project", daemon=True)
        thread.start()
        try:
            return results.get(timeout=timeout)
        except queue.Empty:
            self.store.error("project.agent.timeout", f"{name} excedio {timeout}s")
            return f"{fallback}\n\n[NO_EJECUTADO] {name} excedio {timeout}s; EVA uso ruta local verificable."

    def _deterministic_scaffold(self, workspace: Path, objective: str, name: str) -> str:
        lower = normalize_for_search(objective)
        created: List[str] = []

        def write_if_missing(rel: str, content: str) -> None:
            path = workspace / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_text(content, encoding="utf-8")
                created.append(rel)

        if any(word in lower for word in ["calculadora", "calculator", "calcular", "operaciones"]):
            write_if_missing(
                "calculator.py",
                '''from __future__ import annotations


def calculate(operation: str, a: float, b: float) -> float:
    operation = operation.strip().lower()
    if operation in {"add", "sum", "suma", "+"}:
        return a + b
    if operation in {"subtract", "resta", "-"}:
        return a - b
    if operation in {"multiply", "multiplica", "*", "x"}:
        return a * b
    if operation in {"divide", "division", "/"}:
        if b == 0:
            raise ZeroDivisionError("No se puede dividir entre cero.")
        return a / b
    raise ValueError(f"Operacion no soportada: {operation}")
''',
            )
            write_if_missing(
                "main.py",
                '''from __future__ import annotations

import argparse
from calculator import calculate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Calculadora CLI creada por EVA Project Studio.")
    parser.add_argument("operation", help="suma, resta, multiplica o divide")
    parser.add_argument("a", type=float)
    parser.add_argument("b", type=float)
    args = parser.parse_args(argv)
    print(calculate(args.operation, args.a, args.b))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
            )
            write_if_missing(
                "test_calculator.py",
                '''import unittest

from calculator import calculate


class CalculatorTests(unittest.TestCase):
    def test_basic_operations(self):
        self.assertEqual(calculate("suma", 2, 3), 5)
        self.assertEqual(calculate("resta", 9, 4), 5)
        self.assertEqual(calculate("multiplica", 3, 4), 12)
        self.assertEqual(calculate("divide", 8, 2), 4)

    def test_divide_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            calculate("divide", 1, 0)


if __name__ == "__main__":
    unittest.main()
''',
            )
            write_if_missing(
                "README.md",
                f"# {name}\n\nCalculadora CLI creada por EVA Project Studio.\n\n## Uso\n\n```powershell\npython main.py suma 2 3\npython -m unittest discover\n```\n",
            )
        elif any(word in lower for word in ["web", "html", "sitio", "pagina", "frontend", "dashboard"]):
            write_if_missing(
                "index.html",
                f'''<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{name}</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <main class="app">
    <section class="panel">
      <p class="eyebrow">EVA Project Studio</p>
      <h1>{name}</h1>
      <p id="objective"></p>
      <button id="action" type="button">Ejecutar demo</button>
      <pre id="output"></pre>
    </section>
  </main>
  <script src="app.js"></script>
</body>
</html>
''',
            )
            write_if_missing(
                "styles.css",
                '''* { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100vh;
  font-family: system-ui, -apple-system, Segoe UI, sans-serif;
  background: #f5f7fb;
  color: #172033;
}
.app {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
}
.panel {
  width: min(720px, 100%);
  border: 1px solid #d9e2f2;
  border-radius: 8px;
  background: #ffffff;
  padding: 28px;
  box-shadow: 0 16px 40px rgba(23, 32, 51, 0.08);
}
.eyebrow {
  margin: 0 0 8px;
  color: #365c8d;
  font-size: 0.82rem;
  font-weight: 700;
  text-transform: uppercase;
}
button {
  min-height: 40px;
  border: 0;
  border-radius: 6px;
  padding: 0 16px;
  background: #1f6feb;
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}
pre {
  white-space: pre-wrap;
  background: #101828;
  color: #d1e7ff;
  border-radius: 8px;
  padding: 16px;
  overflow: auto;
}
''',
            )
            write_if_missing(
                "app.js",
                f'''const objective = {json.dumps(objective, ensure_ascii=False)};
document.getElementById("objective").textContent = objective;
document.getElementById("action").addEventListener("click", () => {{
  document.getElementById("output").textContent = [
    "Proyecto activo",
    "Objetivo: " + objective,
    "Hora local: " + new Date().toLocaleString()
  ].join("\\n");
}});
''',
            )
            write_if_missing(
                "README.md",
                f"# {name}\n\nProyecto web creado por EVA Project Studio.\n\nAbre `index.html` en el navegador.\n",
            )
        else:
            write_if_missing(
                "main.py",
                f'''from __future__ import annotations


OBJECTIVE = {json.dumps(objective, ensure_ascii=False)}


def main() -> int:
    print("Proyecto EVA listo")
    print(OBJECTIVE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
            )
            write_if_missing(
                "README.md",
                f"# {name}\n\nObjetivo:\n\n{objective}\n\n## Uso\n\n```powershell\npython main.py\n```\n",
            )
        return "Scaffold local EVA: " + (", ".join(created) if created else "sin archivos nuevos; workspace ya tenia implementacion.")

    def validate(self, workspace: Path) -> str:
        lines = ["Validacion local del proyecto:"]
        if not workspace.exists():
            return "Validacion local del proyecto:\n- ERROR: workspace no existe."
        py_files = [p for p in workspace.rglob("*.py") if "__pycache__" not in p.parts and ".venv" not in p.parts]
        if py_files:
            for path in py_files[:30]:
                proc = subprocess.run(
                    [sys.executable, "-m", "py_compile", str(path)],
                    cwd=str(workspace),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=30,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                rel = path.relative_to(workspace)
                if proc.returncode == 0:
                    lines.append(f"- OK py_compile {rel}")
                else:
                    lines.append(f"- ERROR py_compile {rel}: {clean_text(proc.stdout or '', 700)}")
        else:
            lines.append("- Sin archivos Python para py_compile.")
        test_files = [p for p in workspace.rglob("test*.py") if "__pycache__" not in p.parts and ".venv" not in p.parts]
        if test_files:
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", str(workspace)],
                cwd=str(workspace),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=120,
                creationflags=WINDOWS_NO_WINDOW,
            )
            status = "OK" if proc.returncode == 0 else f"FALLO {proc.returncode}"
            lines.append(f"- unittest discover: {status}\n{clean_text(proc.stdout or '', 1800)}")
        if (workspace / "package.json").exists():
            npm = shutil.which("npm.cmd") or shutil.which("npm")
            if npm:
                proc = subprocess.run([npm, "test"], cwd=str(workspace), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120, creationflags=WINDOWS_NO_WINDOW)
                status = "OK" if proc.returncode == 0 else f"FALLO {proc.returncode}"
                lines.append(f"- npm test: {status}\n{clean_text(proc.stdout or '', 1800)}")
            else:
                lines.append("- package.json detectado, pero npm no esta en PATH.")
        if (workspace / "index.html").exists():
            lines.append("- OK index.html presente.")
        if not any(line.startswith("- ERROR") for line in lines):
            lines.append("- Resultado: sin errores locales detectados.")
        return "\n".join(lines)

    def build(self, engine: "EvaEngine", user_id: int, objective: str) -> str:
        objective = clean_text(objective or "", 8000).strip()
        if not objective:
            return "Uso: /project_build objetivo completo"
        name = self._slug(objective)
        workspace = self._workspace(name)
        workspace.mkdir(parents=True, exist_ok=True)
        self._upsert(name, objective, workspace, "planning", "project_studio")
        context = engine.compact_context(objective, user_id, 7000)
        fallback_plan = "\n".join([
            "Plan local verificable:",
            "1. Crear workspace seguro dentro de EVA_HOME.",
            "2. Generar archivos minimos ejecutables segun el tipo de proyecto.",
            "3. Incluir README e instrucciones de uso.",
            "4. Ejecutar validaciones locales disponibles.",
            "5. Guardar reporte con hechos verificables, errores y siguientes pasos.",
        ])
        plan = self._safe_agent(
            engine,
            "PROJECT-ARCHITECT",
            "arquitecto de proyectos completos",
            "Crea un plan de implementacion real con alcance, archivos, pruebas, criterios de terminado y riesgos. No inventes ejecuciones.\n\nOBJETIVO:\n" + objective,
            context,
            0.2,
            2200,
            fallback_plan,
        )
        (workspace / "EVA_PROJECT_PLAN.md").write_text(f"# EVA Project Plan\n\n{time_context_text()}\n\n## Objetivo\n{objective}\n\n## Plan\n{plan}\n", encoding="utf-8")
        route = "aider" if SETTINGS.aider_enabled and SETTINGS.project_use_aider else "internal"
        self._upsert(name, objective, workspace, f"executing:{route}", route)
        if route == "aider":
            aider_goal = f"""
Trabaja dentro de este workspace y construye el proyecto completo de forma verificable.

OBJETIVO:
{objective}

PLAN EVA:
{plan}

Reglas:
- Crea o modifica archivos reales dentro del workspace actual.
- Incluye README, instrucciones de uso y pruebas simples cuando aplique.
- No uses servicios pagados.
- No escribas fuera del workspace.
- Si una dependencia no esta instalada, documenta el comando y deja fallback simple.
- Al final deja claro que archivos cambiaste y como probar.
"""
            execution = engine.aider.run(clean_text(aider_goal, 12000), workspace=workspace, timeout=SETTINGS.project_aider_timeout)
        else:
            execution = "Aider no usado para este proyecto; EVA aplico constructor local verificable."
        if (
            route == "internal"
            or not self._has_implementation_files(workspace)
            or "excedio timeout" in execution
            or "No pude ejecutar Aider" in execution
            or "FALLO" in execution[:300]
        ):
            scaffold_note = self._deterministic_scaffold(workspace, objective, name)
            execution = f"{execution}\n\n{scaffold_note}"
            if route == "aider":
                route = "aider+local"
        validation = self.validate(workspace)
        fallback_audit = "\n".join([
            "Auditoria local:",
            "- No se inventaron ejecuciones.",
            "- Revisar la seccion de validacion para errores reales.",
            "- Si la validacion esta limpia, el proyecto queda listo para prueba local.",
        ])
        audit = self._safe_agent(
            engine,
            "PROJECT-AEGIS",
            "auditor de entrega de proyectos",
            f"Audita esta entrega sin inventar.\nObjetivo:\n{objective}\n\nPlan:\n{plan}\n\nEjecucion:\n{clean_text(execution, 6000)}\n\nManifest:\n{self._manifest(workspace)}\n\nValidacion:\n{validation}",
            context,
            0.1,
            1800,
            fallback_audit,
        )
        report = "\n\n".join([
            f"# EVA Project Report: {name}",
            time_context_text(),
            "## Objetivo\n" + objective,
            "## Plan\n" + plan,
            "## Ejecucion\n" + clean_text(execution, 9000),
            "## Manifest\n" + self._manifest(workspace),
            "## Validacion\n" + validation,
            "## Auditoria\n" + audit,
        ])
        report_path = workspace / "EVA_PROJECT_REPORT.md"
        report_path.write_text(report, encoding="utf-8")
        final_status = "completed_with_errors" if "ERROR" in validation or "FALLO" in validation else "completed"
        self._upsert(name, objective, workspace, final_status, route, report)
        self.store.event("project.build", {"name": name, "status": final_status, "route": route, "workspace": str(workspace)})
        engine.memory.save("EVA Project Studio", f"{objective}\nWorkspace: {workspace}\nEstado: {final_status}\n{audit[:1200]}", user_id, ["project", "studio", route])
        return clean_text(
            "\n".join([
                "Project Studio EVA completo:",
                f"- Proyecto: {name}",
                f"- Workspace: {workspace}",
                f"- Ruta: {route}",
                f"- Estado: {final_status}",
                f"- Reporte: {report_path}",
                "",
                validation,
                "",
                "Auditoria:",
                audit,
                f"[[EVA_SEND_FILE:{report_path}]]",
            ]),
            SETTINGS.max_answer_chars,
        )

    def run_project(self, engine: "EvaEngine", name_or_path: str) -> str:
        raw = clean_text(name_or_path or "", 500).strip()
        if not raw:
            return "Uso: /project_run nombre_o_ruta_relativa"
        rows = self.store.query("SELECT workspace FROM eva_projects WHERE name=? OR name LIKE ? ORDER BY updated_at DESC LIMIT 1", [self._slug(raw), f"%{self._slug(raw)}%"])
        workspace = Path(rows[0]["workspace"]) if rows else self._workspace(raw)
        if (workspace / "package.json").exists():
            npm = shutil.which("npm.cmd") or shutil.which("npm")
            if npm:
                proc = subprocess.run([npm, "test"], cwd=str(workspace), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120, creationflags=WINDOWS_NO_WINDOW)
                return f"npm test exit {proc.returncode}\n{clean_text(proc.stdout or '', 6000)}"
        test_files = [p for p in workspace.rglob("test*.py") if "__pycache__" not in p.parts and ".venv" not in p.parts]
        if test_files:
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", str(workspace)],
                cwd=str(workspace),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=120,
                creationflags=WINDOWS_NO_WINDOW,
            )
            return f"unittest discover exit {proc.returncode}\n{clean_text(proc.stdout or '', 6000)}"
        for candidate in [workspace / "main.py", workspace / "app.py"]:
            if candidate.exists():
                rel = candidate.relative_to(SETTINGS.code_workspace)
                return engine.pc.run_code(str(rel))
        if (workspace / "index.html").exists():
            path = workspace / "index.html"
            return f"Proyecto web listo: {path}\nAbrelo con /pc_open {path}"
        return "No encontre punto de entrada main.py/app.py/index.html. Usa /project_status para ver archivos."


class ActionWork:
    """Workflow agentico con plan, rutas reales, evidencia, confirmacion y reporte."""

    def __init__(self, store: Store):
        self.store = store
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS action_workflows ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, updated_at TEXT NOT NULL, "
            "user_id INTEGER NOT NULL, objective TEXT NOT NULL, status TEXT NOT NULL, risk TEXT NOT NULL, "
            "plan_json TEXT NOT NULL, result TEXT NOT NULL, report_path TEXT NOT NULL)"
        )

    def _reports_dir(self) -> Path:
        path = SETTINGS.home / "exports" / "action_work"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _insert(self, user_id: int, objective: str, status: str, risk: str, plan: List[Dict[str, str]]) -> int:
        now = utc_now()
        return self.store.execute_insert(
            "INSERT INTO action_workflows(ts,updated_at,user_id,objective,status,risk,plan_json,result,report_path) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            [now, now, int(user_id), clean_text(objective, 8000), status, risk, json.dumps(plan, ensure_ascii=False), "", ""],
        )

    def _update(self, workflow_id: int, status: str, result: str = "", report_path: str = "") -> None:
        self.store.execute(
            "UPDATE action_workflows SET updated_at=?,status=?,result=?,report_path=? WHERE id=?",
            [utc_now(), status, clean_text(result, 16000), report_path, int(workflow_id)],
        )

    def _risk(self, objective: str) -> str:
        low = normalize_for_search(objective)
        risky = [
            "borra", "borrar", "elimina", "eliminar", "formatea", "reset", "desinstala",
            "compra", "paga", "transferir", "transferencia", "tarjeta", "banco",
            "password", "contrase", "token", "credencial", "secreto", "cookie",
            "cerradura", "alarma", "desactivar seguridad", "seguridad de casa",
            "hackea", "hackear", "ataque", "ddos", "phishing", "spam", "malware",
            "publica", "sube a internet", "envia a todos", "correo masivo",
        ]
        hits = [word for word in risky if word in low]
        return ", ".join(hits[:8])

    def _step(self, title: str, route: str, command: str, why: str) -> Dict[str, str]:
        return {"title": title, "route": route, "command": command, "why": why}

    def plan(self, objective: str) -> List[Dict[str, str]]:
        raw = clean_text(objective, 8000)
        low = normalize_for_search(raw)
        steps: List[Dict[str, str]] = [
            self._step("Contexto y memoria", "context", "/thread_status + memoria semantica", "recuperar hilo y no repetir errores"),
        ]

        def add(route: str, title: str, command: str, why: str) -> None:
            if not any(step["route"] == route for step in steps):
                steps.append(self._step(title, route, command, why))

        if re.search(r"\b(mente\s+digital|autonomia|autonom[ií]a|proactiv|sinergia|coordinaci[oó]n|agentes|openclaw|aider|ruflo|mejor\s+ia|lleva.*limite)\b", low):
            add("fractal_trace", "Traza fractal", "/fractal_trace interno", "separar intencion, escalas, puentes, riesgos y aprendizaje antes de ejecutar")
            add("mind", "Mapa cognitivo", "/mind objetivo", "conectar objetivo con habilidades, herramientas reales y verificacion")
            add("agent_sync", "Sincronizar agentes", "/agent_sync", "alinear OpenClaw, Aider, Ruflo, Project Studio y contratos anti-alucinacion")
            if re.search(r"\b(usa|usar|ejecuta|realiza|haz|crea|resuelve|desarrolla|investiga|repara|coordina)\b.*\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b|\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b.*\b(tarea|objetivo|realiza|ejecuta|haz|crea|resuelve|desarrolla|investiga|repara)\b", low):
                add("agent_collaboration", "Colaboracion real de agentes", "/orchestrator agentes", "elegir Aider, Ruflo u OpenClaw y ejecutar con auditoria")
            add("self_audit", "Autoauditoria cognitiva", "/self_audit", "detectar riesgos de PC, modelos, memoria, jobs y rutas antes de ejecutar mas carga")
            add("capability_map", "Mapa de capacidades", "/capability_map", "ver que herramientas reales existen antes de prometer acciones")
            add("command_audit", "Auditoria de comandos", "/command_audit", "detectar comandos huerfanos o sensibles sin proteccion")
            add("proactive_sense", "Proactividad segura", "/proactive_sense now", "actualizar mesh y sugerencias sin acciones de riesgo")
        if re.search(r"\b(proyecto|app|aplicacion|software|sistema|programa completo|construye|desarrolla)\b", low):
            add("project", "Construccion de proyecto", "/project_build", "crear archivos reales, validar y reportar")
        elif re.search(r"\b(codigo|script|bug|repo|repositorio|frontend|backend|python|javascript|html|css)\b", low):
            add("aider", "Agente de codigo", "/aider", "modificar o analizar codigo con agente especializado")
        if re.search(r"\b(investiga|busca|documentacion|docs|web|github|mejores|estado del arte|benchmark)\b", low):
            add("research", "Investigacion", "/research", "buscar y resumir fuentes sin inventar")
        if re.search(r"\b(camara|seguridad|persona|movimiento|alerta|entrada|eoolii|closeli)\b", low):
            add("camera", "Camara y vigilancia", "/camera_analyze", "usar Eoolii/Home Assistant como ojos reales")
        if re.search(r"\b(alexa|echo|voz|bocina|celular|telefono|app alexa)\b", low):
            add("alexa", "Alexa Body", "/alexa_mobile + /echo", "usar objetivo Alexa disponible sin depender del Echo Show")
        if re.search(r"\b(home assistant|hogar|casa|luces|sensor|temperatura|switch|rutina)\b", low):
            add("home", "Hogar conectado", "/ha", "usar Home Assistant si esta configurado")
        if re.search(r"\b(wifi|bluetooth|red|lan|phone link|dispositivo|pc|windows)\b", low):
            add("connectivity", "Conectividad y PC", "/bridge", "usar puentes reales de Windows/PC")
        if re.search(r"\b(seguridad|audita|hacking etico|hardening|hackeada|defensa)\b", low):
            add("security", "Seguridad defensiva", "/security_audit", "reforzar permisos y superficie sin acciones ofensivas")
        if not any(step["route"] not in {"context"} for step in steps):
            add("orchestrator", "Orquestador general", "/orchestrator", "elegir el puente real mas cercano a la intencion")

        steps.append(self._step("Verificacion final", "verify", "/doctor + resumen", "guardar evidencia y avisar limites reales"))
        max_steps = max(2, SETTINGS.action_work_max_steps)
        if len(steps) > max_steps:
            return steps[: max_steps - 1] + [steps[-1]]
        return steps

    def list(self, limit: int = 8) -> str:
        rows = self.store.query(
            "SELECT id,ts,status,risk,objective,report_path FROM action_workflows ORDER BY id DESC LIMIT ?",
            [int(limit)],
        )
        if not rows:
            return "Action Work: sin workflows todavia. Usa /work objetivo."
        lines = ["Action Work EVA:"]
        for row in rows:
            risk = f" riesgo={row['risk']}" if row["risk"] else ""
            lines.append(f"- #{row['id']} {row['status']}{risk} {row['ts']}: {clean_text(row['objective'], 160)}")
            if row["report_path"]:
                lines.append(f"  reporte: {row['report_path']}")
        return "\n".join(lines)

    def status(self, rest: str = "") -> str:
        ident = clean_text(rest, 50).strip()
        if not ident:
            return self.list()
        rows = self.store.query("SELECT * FROM action_workflows WHERE id=? LIMIT 1", [int(re.sub(r"\D+", "", ident) or 0)])
        if not rows:
            return "Workflow no encontrado."
        row = rows[0]
        plan = []
        with contextlib.suppress(Exception):
            plan = json.loads(row["plan_json"] or "[]")
        lines = [
            f"Action Work #{row['id']}",
            f"- Estado: {row['status']}",
            f"- Creado: {row['ts']}",
            f"- Actualizado: {row['updated_at']}",
            f"- Riesgo: {row['risk'] or 'normal'}",
            f"- Objetivo: {clean_text(row['objective'], 900)}",
            "Plan:",
        ]
        for idx, step in enumerate(plan, 1):
            lines.append(f"{idx}. {step.get('title')} [{step.get('route')}] -> {step.get('command')}")
        if row["result"]:
            lines.extend(["", "Resultado:", clean_text(row["result"], 3000)])
        if row["report_path"]:
            lines.append(f"[[EVA_SEND_FILE:{row['report_path']}]]")
        return "\n".join(lines)

    def repair_stale(self, max_age_seconds: int = 300) -> int:
        cutoff = (datetime.utcnow() - timedelta(seconds=max(60, int(max_age_seconds)))).replace(microsecond=0).isoformat() + "Z"
        rows = self.store.query(
            "SELECT id,objective,status,ts FROM action_workflows WHERE status IN ('planning','running') AND ts<? ORDER BY id",
            [cutoff],
        )
        repaired = 0
        for row in rows:
            note = (
                "Workflow marcado como stale_repaired: el proceso o cliente se interrumpio antes de cerrar reporte. "
                "No se reejecutaron acciones automaticamente; usa /work objetivo si deseas relanzarlo."
            )
            self._update(int(row["id"]), "stale_repaired", note, "")
            repaired += 1
        if repaired:
            self.store.event("action_work.repair_stale", {"count": repaired, "cutoff": cutoff})
        return repaired

    def _execute_route(self, engine: "EvaEngine", user_id: int, route: str, objective: str) -> str:
        if route == "context":
            return engine.thread_status(user_id, objective)
        if route == "fractal_trace":
            return engine.fractal_trace(objective, user_id)
        if route == "mind":
            return engine.mind_status(user_id, objective)
        if route == "agent_sync":
            return engine.agent_sync("live")
        if route == "agent_collaboration":
            return engine.agent_collaboration(user_id, objective)
        if route == "self_audit":
            return engine.self_audit()
        if route == "capability_map":
            return engine.capability_map()
        if route == "command_audit":
            return engine.command_audit(live=False)
        if route == "proactive_sense":
            return engine.proactive_sense_command("now")
        if route == "project":
            return engine.projects.build(engine, user_id, objective)
        if route == "aider":
            return engine.aider.run(objective, timeout=SETTINGS.project_aider_timeout)
        if route == "research":
            return engine.research(objective, user_id)
        if route == "camera":
            return engine.smart_camera_request(objective)
        if route == "alexa":
            return engine.echo.mobile_mode() + "\n\n" + engine.echo.status()
        if route == "home":
            return engine.home.conversation(objective) if engine.home.configured() else engine.home.status(live=True)
        if route == "connectivity":
            return engine.bridge(objective, user_id)
        if route == "security":
            return engine.security_audit()
        if route == "orchestrator":
            return engine.orchestrate_objective(user_id, objective)
        if route == "verify":
            return engine.doctor()
        return f"[NO_EJECUTADO] Ruta no reconocida: {route}"

    def run(self, engine: "EvaEngine", user_id: int, objective: str, confirmed: bool = False, workflow_id: Optional[int] = None) -> str:
        objective = clean_text(objective or "", 8000).strip()
        if not objective:
            return "Uso: /work objetivo completo"
        if not SETTINGS.action_work_enabled:
            return "Action Work esta desactivado por EVA_ACTION_WORK_ENABLED=false."
        plan = self.plan(objective)
        risk = self._risk(objective)
        if workflow_id is None:
            workflow_id = self._insert(user_id, objective, "planning", risk, plan)
        if risk and not confirmed:
            report = self._write_report(workflow_id, objective, plan, [f"Riesgo detectado: {risk}. No ejecute acciones sensibles sin confirmacion."])
            self._update(workflow_id, "waiting_confirmation", f"Riesgo detectado: {risk}", str(report))
            return "\n".join([
                f"Action Work #{workflow_id} requiere confirmacion.",
                f"Riesgo detectado: {risk}",
                "No ejecute nada sensible.",
                "",
                "Plan preparado:",
                *[f"- {step['title']} [{step['route']}] {step['why']}" for step in plan],
                "",
                f"Para ejecutar bajo tu responsabilidad: /confirm {workflow_id} o /work_confirm {workflow_id}",
                f"[[EVA_SEND_FILE:{report}]]",
            ])

        self._update(workflow_id, "running")
        outputs: List[str] = []
        final_status = "completed"
        for idx, step in enumerate(plan, 1):
            route = step.get("route", "")
            try:
                result = self._execute_route(engine, user_id, route, objective)
                with contextlib.suppress(Exception):
                    ok = bool(result) and not re.search(r"\b(ERROR|Traceback|No pude|NO_EJECUTADO)\b", str(result), flags=re.IGNORECASE)
                    engine.mesh.learn_route_result(objective, route, ok, clean_text(str(result), 500))
                outputs.append(f"## Paso {idx}: {step.get('title')} [{route}]\n{clean_text(str(result), SETTINGS.action_work_step_chars)}")
            except Exception as exc:
                final_status = "completed_with_errors"
                STORE.error("action_work.step", f"#{workflow_id} {route}: {exc}")
                with contextlib.suppress(Exception):
                    engine.mesh.learn_route_result(objective, route, False, str(exc))
                outputs.append(f"## Paso {idx}: {step.get('title')} [{route}]\nERROR: {exc}")
        report = self._write_report(workflow_id, objective, plan, outputs)
        result = "\n\n".join(outputs)
        self._update(workflow_id, final_status, result, str(report))
        self.store.event("action_work.run", {"id": workflow_id, "status": final_status, "risk": risk, "objective": objective[:300]})
        engine.memory.save("Action Work", f"#{workflow_id} {objective}\nEstado: {final_status}\nReporte: {report}", user_id, ["action_work", final_status])
        return clean_text(
            "\n".join([
                f"Action Work #{workflow_id}: {final_status}",
                f"- Objetivo: {objective}",
                f"- Reporte: {report}",
                "",
                "Resumen de pasos:",
                *[f"- {step['title']} [{step['route']}]" for step in plan],
                "",
                clean_text(result, 6000),
                f"[[EVA_SEND_FILE:{report}]]",
            ]),
            SETTINGS.max_answer_chars,
        )

    def confirm(self, engine: "EvaEngine", user_id: int, rest: str) -> str:
        workflow_id = int(re.sub(r"\D+", "", rest or "0") or 0)
        rows = self.store.query("SELECT objective,status FROM action_workflows WHERE id=? LIMIT 1", [workflow_id])
        if not rows:
            return "Workflow no encontrado."
        if rows[0]["status"] != "waiting_confirmation":
            return f"Workflow #{workflow_id} no esta esperando confirmacion; estado actual: {rows[0]['status']}."
        return self.run(engine, user_id, rows[0]["objective"], confirmed=True, workflow_id=workflow_id)

    def _write_report(self, workflow_id: int, objective: str, plan: List[Dict[str, str]], outputs: List[str]) -> Path:
        path = self._reports_dir() / f"action_work_{workflow_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
        content = [
            f"# EVA Action Work #{workflow_id}",
            "",
            time_context_text(),
            "",
            "## Objetivo",
            objective,
            "",
            "## Plan",
            *[f"{idx}. {step['title']} [{step['route']}] - {step['why']}" for idx, step in enumerate(plan, 1)],
            "",
            "## Evidencia",
            *outputs,
        ]
        path.write_text("\n".join(content), encoding="utf-8")
        return path


@dataclasses.dataclass
class AgentReport:
    name: str
    answer: str
    confidence: float
    risk: float
    evidence: List[str]
    warnings: List[str]
    next_actions: List[str]
    score: float


def normalize_agent_report(name: str, raw_answer: str, context: str = "") -> AgentReport:
    text = clean_text(raw_answer or "", SETTINGS.max_answer_chars)
    low = normalize_for_search(text + "\n" + context)
    warnings: List[str] = []
    evidence: List[str] = []
    next_actions: List[str] = []
    risk = 0.12
    confidence = 0.72 if text.strip() else 0.2
    if re.search(r"\b(no pude|falta|error|pendiente|no disponible|no configurado)\b", low):
        warnings.append("limite_o_configuracion_pendiente")
        risk += 0.16
        confidence -= 0.12
    if re.search(r"\b(token|password|contrase|cookie|secreto|credencial)\b", low):
        warnings.append("posible_dato_sensible")
        risk += 0.25
    if re.search(r"\b(borrar|eliminar|reset|formatear|ejecutar codigo|pc_run)\b", low):
        warnings.append("accion_potencialmente_destructiva")
        risk += 0.25
    if "[H]" in text or "OK" in text or "Reporte:" in text:
        evidence.append("salida_marcada_como_verificable")
        confidence += 0.08
    if "siguiente" in low or "prueba" in low:
        next_actions.append("seguir_prueba_o_verificacion_indicada")
    confidence = max(0.0, min(1.0, confidence))
    risk = max(0.0, min(1.0, risk))
    score = max(0.0, min(1.0, confidence * (1.0 - risk)))
    return AgentReport(name, text, confidence, risk, evidence, warnings, next_actions, score)


try:
    from eva_core.agents import AgentReport as CoreAgentReport
    from eva_core.agents import normalize_agent_report as core_normalize_agent_report

    AgentReport = CoreAgentReport
    normalize_agent_report = core_normalize_agent_report
except Exception:
    pass


class EVAMemoryCore:
    memory_types = {"episodic_memory", "semantic_memory", "procedural_memory", "identity_memory"}

    def __init__(self, store: Store):
        self.store = store
        self._embedder = None
        self._np = None
        self._embedder_lock = threading.Lock()
        self._embedder_loading = False
        self._init_tables()

    def _init_tables(self) -> None:
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS eva_memory_items ("
            "id INTEGER PRIMARY KEY, ts TEXT, memory_type TEXT, title TEXT, content TEXT, tags TEXT, source TEXT, "
            "importance INTEGER DEFAULT 3, confidence REAL DEFAULT 0.7, embedding TEXT NULL, last_accessed TEXT NULL, access_count INTEGER DEFAULT 0)"
        )
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS eva_user_model ("
            "id INTEGER PRIMARY KEY, ts TEXT, key TEXT UNIQUE, value TEXT, confidence REAL DEFAULT 0.7, source TEXT, updated_at TEXT, user_id TEXT DEFAULT 'default')"
        )
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS eva_knowledge_graph ("
            "id INTEGER PRIMARY KEY, ts TEXT, subject TEXT, relation TEXT, object TEXT, confidence REAL DEFAULT 0.7, source TEXT, weight REAL DEFAULT 1.0)"
        )
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS eva_feedback ("
            "id INTEGER PRIMARY KEY, ts TEXT, user_id TEXT, prompt TEXT, answer TEXT, rating INTEGER NULL, outcome TEXT, lessons TEXT, applied INTEGER DEFAULT 0)"
        )
        with self.store.transaction() as conn:
            cur = conn.cursor()
            if "user_id" not in self.store._column_names(cur, "eva_user_model"):
                cur.execute("ALTER TABLE eva_user_model ADD COLUMN user_id TEXT DEFAULT 'default'")
            cur.executescript(
                """
                CREATE INDEX IF NOT EXISTS idx_eva_memory_items_type_importance_id ON eva_memory_items(memory_type, importance, id);
                CREATE INDEX IF NOT EXISTS idx_eva_memory_items_tags ON eva_memory_items(tags);
                CREATE INDEX IF NOT EXISTS idx_eva_knowledge_graph_subject ON eva_knowledge_graph(subject);
                CREATE INDEX IF NOT EXISTS idx_eva_knowledge_graph_object ON eva_knowledge_graph(object);
                CREATE INDEX IF NOT EXISTS idx_eva_feedback_user_id_ts ON eva_feedback(user_id, ts);
                CREATE INDEX IF NOT EXISTS idx_eva_user_model_user_key ON eva_user_model(user_id, key);
                """
            )

    def _ensure_embedder(self, allow_load: bool = True) -> bool:
        if not SETTINGS.embeddings_enabled:
            return False
        if self._embedder is not None and self._np is not None:
            return True
        if not allow_load:
            return False
        if not self._embedder_lock.acquire(blocking=False):
            return False
        try:
            if self._embedder is not None and self._np is not None:
                return True
            self._embedder_loading = True
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
            import numpy as np  # type: ignore
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._np = np
            self._embedder = SentenceTransformer(SETTINGS.embedding_model, local_files_only=True)
            return True
        except Exception as exc:
            STORE.error("memory_core.embedder", exc)
            self._embedder = None
            self._np = None
            return False
        finally:
            self._embedder_loading = False
            self._embedder_lock.release()

    def _warm_embedder_async(self) -> None:
        if (
            not SETTINGS.embeddings_enabled
            or self._embedder_loading
            or (self._embedder is not None and self._np is not None)
        ):
            return
        threading.Thread(target=lambda: self._ensure_embedder(allow_load=True), name="eva-memory-core-warmup", daemon=True).start()

    def _embed(self, text: str, allow_load: bool = True) -> str:
        if not self._ensure_embedder(allow_load=allow_load) or self._embedder is None:
            if not allow_load:
                self._warm_embedder_async()
            return ""
        try:
            vec = self._embedder.encode([clean_text(text, 6000)], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)[0]
            return json.dumps([float(x) for x in vec.tolist()])
        except Exception as exc:
            STORE.error("memory_core.embed", exc)
            return ""

    @staticmethod
    def _cosine_json(a_text: str, b_text: str) -> float:
        try:
            a = json.loads(a_text or "[]")
            b = json.loads(b_text or "[]")
            if not a or not b or len(a) != len(b):
                return 0.0
            dot = sum(float(x) * float(y) for x, y in zip(a, b))
            na = math.sqrt(sum(float(x) * float(x) for x in a))
            nb = math.sqrt(sum(float(y) * float(y) for y in b))
            return dot / max(1e-9, na * nb)
        except Exception:
            return 0.0

    def remember(
        self,
        memory_type: str,
        title: str,
        content: str,
        tags: Optional[List[str]] = None,
        source: str = "system",
        importance: int = 3,
        confidence: float = 0.7,
    ) -> str:
        if not SETTINGS.memory_core_enabled:
            return "MemoryCore desactivado."
        kind = memory_type if memory_type in self.memory_types else "episodic_memory"
        safe_content = redact_secrets(clean_text(content, 16000))
        safe_title = redact_secrets(clean_text(title, 240))
        embedding = self._embed(safe_title + "\n" + safe_content, allow_load=False)
        self.store.execute(
            "INSERT INTO eva_memory_items(ts,memory_type,title,content,tags,source,importance,confidence,embedding,last_accessed,access_count) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            [
                utc_now(),
                kind,
                safe_title,
                safe_content,
                json.dumps(tags or [], ensure_ascii=False),
                clean_text(source, 120),
                int(max(1, min(5, importance))),
                float(max(0.0, min(1.0, confidence))),
                embedding,
                "",
                0,
            ],
        )
        return "MemoryCore: recuerdo guardado."

    def recall(self, query: str, memory_type: Optional[str] = None, limit: int = 8) -> List[str]:
        q = clean_text(query, 1200)
        if not q:
            return []
        if memory_type:
            rows = self.store.query(
                "SELECT * FROM eva_memory_items WHERE memory_type=? ORDER BY importance DESC,id DESC LIMIT 700",
                [memory_type],
            )
        else:
            rows = self.store.query("SELECT * FROM eva_memory_items ORDER BY importance DESC,id DESC LIMIT 900")
        query_embedding = self._embed(q, allow_load=False) if SETTINGS.embeddings_enabled else ""
        scored: List[Tuple[float, sqlite3.Row]] = []
        for row in rows:
            text = f"{row['title']} {row['content']} {row['tags']}"
            score = float(hybrid_relevance_score(q, text))
            if query_embedding and row["embedding"]:
                score += self._cosine_json(query_embedding, row["embedding"]) * 20.0
            score += float(row["importance"] or 3) * 0.25
            score += float(row["confidence"] or 0.7)
            if score > 0:
                scored.append((score, row))
        scored.sort(key=lambda item: item[0], reverse=True)
        out: List[str] = []
        ids: List[int] = []
        for _, row in scored[: max(1, int(limit))]:
            ids.append(int(row["id"]))
            out.append(f"{row['memory_type']} | {row['title']}: {clean_text(row['content'], 900)}")
        for ident in ids:
            self.store.execute(
                "UPDATE eva_memory_items SET last_accessed=?, access_count=access_count+1 WHERE id=?",
                [utc_now(), ident],
            )
        return out

    def _model_scope(self, user_id: str | int | None = None) -> str:
        raw = clean_text(str(user_id or "default"), 80)
        return raw or "default"

    def _stored_model_key(self, key: str, user_id: str | int | None = None) -> str:
        scope = self._model_scope(user_id)
        return key if scope == "default" else f"{scope}:{key}"

    def _display_model_key(self, key: str, user_id: str | int | None = None) -> str:
        scope = self._model_scope(user_id)
        prefix = f"{scope}:"
        return key[len(prefix):] if scope != "default" and key.startswith(prefix) else key

    def update_user_model(self, key: str, value: str, confidence: float = 0.7, source: str = "conversation", user_id: str | int | None = None) -> str:
        clean_key = clean_text(key, 180)
        clean_value = redact_secrets(clean_text(value, 2000))
        if not clean_key or not clean_value:
            return "Modelo de Manuel: clave/valor vacio."
        scope = self._model_scope(user_id)
        stored_key = self._stored_model_key(clean_key, scope)
        now = utc_now()
        self.store.execute(
            "INSERT INTO eva_user_model(ts,key,value,confidence,source,updated_at,user_id) VALUES(?,?,?,?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, confidence=MAX(eva_user_model.confidence, excluded.confidence), "
            "source=excluded.source, updated_at=excluded.updated_at, user_id=excluded.user_id",
            [now, stored_key, clean_value, float(max(0.0, min(1.0, confidence))), clean_text(source, 120), now, scope],
        )
        return "Modelo de Manuel actualizado."

    def get_user_model_summary(self, max_chars: int = 2500, user_id: str | int | None = None) -> str:
        scope = self._model_scope(user_id)
        if scope == "default":
            rows = self.store.query("SELECT key,value,confidence,source,updated_at,user_id FROM eva_user_model WHERE user_id='default' OR user_id IS NULL ORDER BY key LIMIT 120")
        else:
            rows = self.store.query(
                "SELECT key,value,confidence,source,updated_at,user_id FROM eva_user_model WHERE user_id IN ('default', ?) ORDER BY user_id DESC,key LIMIT 120",
                [scope],
            )
        if not rows:
            return "Modelo de Manuel: aun sin datos suficientes."
        lines = [f"Modelo interno de Manuel ({scope}):"]
        for row in rows:
            lines.append(f"- {self._display_model_key(str(row['key']), scope)}: {clean_text(row['value'], 220)} (conf={float(row['confidence'] or 0):.2f})")
        return clean_text("\n".join(lines), max_chars)

    def add_relation(self, subject: str, relation: str, object_value: str, confidence: float = 0.7, source: str = "system") -> str:
        subj = clean_text(subject, 160)
        rel = re.sub(r"[^a-zA-Z0-9_.:-]", "_", normalize_for_search(relation or "relacion"))[:80]
        obj = clean_text(object_value, 240)
        if not subj or not rel or not obj:
            return "Grafo: relacion incompleta."
        self.store.execute(
            "INSERT INTO eva_knowledge_graph(ts,subject,relation,object,confidence,source,weight) VALUES(?,?,?,?,?,?,?)",
            [utc_now(), subj, rel, obj, float(max(0.0, min(1.0, confidence))), clean_text(source, 120), 1.0],
        )
        return "Grafo EVA: relacion guardada."

    def graph_search(self, entity: str, limit: int = 10) -> List[str]:
        ent = f"%{normalize_for_search(entity)}%"
        rows = self.store.query(
            "SELECT subject,relation,object,confidence,source,weight FROM eva_knowledge_graph "
            "WHERE lower(subject) LIKE ? OR lower(object) LIKE ? ORDER BY weight DESC,id DESC LIMIT ?",
            [ent, ent, int(limit)],
        )
        return [
            f"{row['subject']} -> {row['relation']} -> {row['object']} (conf={float(row['confidence'] or 0):.2f}, source={row['source']})"
            for row in rows
        ]

    def record_feedback(self, prompt: str, answer: str, rating: Optional[int] = None, outcome: str = "", lessons: str = "", user_id: str = "") -> str:
        with self.store.transaction() as conn:
            conn.execute(
                "INSERT INTO eva_feedback(ts,user_id,prompt,answer,rating,outcome,lessons,applied) VALUES(?,?,?,?,?,?,?,?)",
                [
                    utc_now(),
                    clean_text(str(user_id), 80),
                    clean_text(prompt, 4000),
                    clean_text(answer, 5000),
                    rating,
                    clean_text(outcome, 500),
                    clean_text(lessons, 2000),
                    1 if lessons else 0,
                ],
            )
            if lessons:
                conn.execute(
                    "INSERT INTO eva_memory_items(ts,memory_type,title,content,tags,source,importance,confidence,embedding,last_accessed,access_count) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    [
                        utc_now(),
                        "procedural_memory",
                        "Leccion por feedback",
                        redact_secrets(clean_text(lessons, 2000)),
                        '["feedback", "lesson"]',
                        "feedback",
                        5,
                        0.86,
                        "",
                        "",
                        0,
                    ],
                )
        return "Feedback registrado."

    def generate_memory_context(self, user_message: str, user_id: str | int | None = None) -> str:
        memories = self.recall(user_message, limit=6)
        model = self.get_user_model_summary(1400, user_id)
        graph = self.graph_search(user_message, 5)
        return clean_text(
            "\n\n".join([
                "MODELO DE MANUEL:\n" + model,
                "MEMORIA NEXUS:\n" + ("\n".join(memories) if memories else "Sin recuerdos avanzados relevantes."),
                "GRAFO RELACIONADO:\n" + ("\n".join(graph) if graph else "Sin relaciones directas."),
            ]),
            SETTINGS.memory_max_context,
        )


class ManuelModel:
    def __init__(self, memory_core: EVAMemoryCore):
        self.memory_core = memory_core

    def update_from_message(self, text: str, user_id: str | int | None = None) -> None:
        low = normalize_for_search(text)
        updates: List[Tuple[str, str, float]] = []
        if re.search(r"\b(espanol|espa[nñ]ol|spanish)\b", low):
            updates.append(("preference:language", "Spanish", 0.92))
        if re.search(r"\b(sin costos|gratis|bajo costo|no quiero pagar|sin apis pagadas)\b", low):
            updates.append(("constraint:low_budget", "Preferir herramientas gratuitas/locales y APIs no obligatorias.", 0.9))
        if re.search(r"\b(no invent|no simulado|real funcional|sin alucinaciones)\b", low):
            updates.append(("preference:truthfulness", "No simular ejecuciones; reportar limites y evidencia real.", 0.95))
        if re.search(r"\b(directo|profundo|estructurado|detallado|maximo)\b", low):
            updates.append(("preference:style", "Directo, profundo, estructurado y accionable.", 0.82))
        if "eva" in low:
            updates.append(("active_project:EVA", "Construir EVA como asistente digital persistente, seguro, agentico y verificable.", 0.95))
        for project in self.detect_project_references(text):
            updates.append((f"active_project:{project}", f"Proyecto mencionado por Manuel: {project}", 0.72))
        if re.search(r"\b(memoria semantica|orquest|fractal|agentes|autonomia)\b", low):
            updates.append(("goal:build_persistent_ai_assistant", "Mejorar memoria, orquestacion, agentes, continuidad y seguridad de EVA.", 0.9))
        for key, value, confidence in updates:
            self.memory_core.update_user_model(key, value, confidence, "message", user_id)

    def update_from_outcome(self, task: str, outcome: str, user_id: str | int | None = None) -> None:
        self.memory_core.remember("episodic_memory", "Resultado de tarea", f"Tarea: {task}\nResultado: {outcome}", ["outcome"], "outcome", 4, 0.8)
        self.memory_core.update_user_model("last_interaction_style", clean_text(f"Tarea: {task}\nResultado: {outcome}", 1200), 0.55, "outcome", user_id)

    def summary_for_prompt(self, max_chars: int = 2500, user_id: str | int | None = None) -> str:
        return self.memory_core.get_user_model_summary(max_chars, user_id)

    def detect_project_references(self, text: str) -> List[str]:
        known = ["EVA", "Alebrije", "Telegram", "Home Assistant", "Alexa", "OpenClaw", "Ruflo", "Aider", "Mobile", "PC"]
        low = normalize_for_search(text)
        return [name for name in known if normalize_for_search(name) in low]

    def detect_preferences(self, text: str) -> List[str]:
        before = self.memory_core.get_user_model_summary(1000)
        self.update_from_message(text)
        after = self.memory_core.get_user_model_summary(1000)
        return [after] if after != before else []


class KnowledgeGraphEngine:
    def __init__(self, memory_core: EVAMemoryCore):
        self.memory_core = memory_core

    def extract_candidate_relations(self, text: str) -> List[Tuple[str, str, str]]:
        low = normalize_for_search(text)
        relations: List[Tuple[str, str, str]] = []
        if "eva" in low:
            relations.append(("Manuel", "desarrolla", "EVA"))
            relations.append(("EVA", "usa", "Telegram"))
        for tool in ["OpenClaw", "Aider", "Ruflo", "Home Assistant", "Alexa", "Ollama", "Gemini", "Groq"]:
            if normalize_for_search(tool) in low:
                relations.append(("EVA", "usa", tool))
        if "aegis" in low:
            relations.append(("AEGIS", "audita", "riesgos"))
        if "nexus" in low or "orquest" in low:
            relations.append(("NEXUS", "orquesta", "agentes"))
        if "memoria" in low:
            relations.append(("EVA", "recuerda", "memoria_semantica"))
        return relations

    def add_project_relation(self, project: str, relation: str, target: str) -> str:
        return self.memory_core.add_relation(project, relation, target, 0.75, "project")

    def search_related(self, entity: str) -> str:
        rows = self.memory_core.graph_search(entity, 16)
        if not rows:
            return f"Grafo EVA: sin relaciones para {entity}."
        return "Grafo EVA:\n" + "\n".join("- " + row for row in rows)

    def summarize_entity(self, entity: str) -> str:
        rows = self.memory_core.graph_search(entity, 20)
        if not rows:
            return f"{entity}: sin relaciones registradas."
        return clean_text(f"Entidad: {entity}\nRelaciones:\n" + "\n".join(rows), 2500)

    def learn_from_text(self, text: str, source: str = "conversation") -> None:
        for subj, rel, obj in self.extract_candidate_relations(text):
            self.memory_core.add_relation(subj, rel, obj, 0.72, source)


try:
    from eva_core.knowledge_graph import KnowledgeGraphEngine as CoreKnowledgeGraphEngine
    from eva_core.user_model import UserModel as CoreUserModel

    KnowledgeGraphEngine = CoreKnowledgeGraphEngine
    ManuelModel = CoreUserModel
except Exception:
    pass


class ActionSafetyGate:
    sensitive_types = {
        "file_delete", "pc_control", "credential_access", "code_execution", "external_message",
    }

    def classify_action(self, text: str) -> str:
        low = normalize_for_search(text)
        if re.search(r"\b(token|password|contrase|cookie|credencial|secreto|api[_\s-]?key)\b", low):
            return "credential_access"
        if re.search(r"\b(borra|elimina|delete|remove|limpia archivos|formatea|reset)\b", low):
            return "file_delete"
        if re.search(r"\b(pc_click|pc_type|pc_run|controla\s+pc|screenshot|captura)\b", low):
            return "pc_control"
        if re.search(r"\b(ha_call|home assistant|luces|cerradura|alarma|switch|sensor|hogar)\b", low):
            return "home_control"
        if re.search(r"\b(camara|camera|eoolii|closeli|vigila|reconoce|identifica)\b", low):
            return "camera_access"
        if re.search(r"\b(alexa|echo|bocina|telefono|bluetooth|wifi|dispositivo)\b", low):
            return "device_control"
        if re.search(r"\b(lan_scan|nmap|red local|escanea red|network)\b", low):
            return "network_scan"
        if re.search(r"\b(python|ejecuta codigo|script|subprocess|pc_run)\b", low):
            return "code_execution"
        if re.search(r"\b(ruflo|swarm|hive|aider|code_agent|openclaw|claw|agente autonomo|multiagente)\b", low):
            return "agentic_execution"
        if re.search(r"\b(envia|publica|correo|telegram a|mensaje a todos)\b", low):
            return "external_message"
        if re.search(r"\b(guardar memoria|recuerda|memoriza)\b", low):
            return "memory_write"
        if re.search(r"\b(leer archivo|read file|abre archivo)\b", low):
            return "file_read"
        if re.search(r"\b(escribe archivo|modifica archivo|crea archivo)\b", low):
            return "file_write"
        return "safe_text"

    def requires_confirmation(self, action_type: str) -> bool:
        return action_type in self.sensitive_types

    def sanitize_tool_input(self, text: str) -> str:
        return redact_secrets(clean_text(text, 6000))

    def detect_secret_leak(self, text: str) -> bool:
        low = normalize_for_search(text)
        return bool(re.search(r"\b(token|api[_\s-]?key|password|contrase|cookie|bearer|secret)\b", low))

    def detect_destructive_intent(self, text: str) -> bool:
        low = normalize_for_search(text)
        return bool(re.search(
            r"\b(borra|borrar|elimina|eliminar|delete|remove|limpia\s+archivos|formatea|reset|desinstala)\b",
            low,
        ))

    def create_confirmation_request(self, action: str) -> str:
        action_type = self.classify_action(action)
        return "\n".join([
            "Confirmacion requerida:",
            f"- Tipo: {action_type}",
            f"- Accion: {self.sanitize_tool_input(action)[:900]}",
            "- Motivo: puede afectar archivos, dispositivos, privacidad, credenciales o ejecucion local.",
            "Confirma con el comando especifico que EVA te indique para continuar.",
        ])


try:
    from eva_core.safety import ActionSafetyGate as CoreActionSafetyGate
    ActionSafetyGate = CoreActionSafetyGate
except Exception:
    pass


COMMAND_REGISTRY: Dict[str, Dict[str, Any]] = {}


def register_command(
    name: str,
    handler: str,
    admin_only: bool = False,
    risk: str = "safe_text",
    help: str = "",
    aliases: Optional[List[str]] = None,
) -> None:
    clean_name = name.strip().lower()
    if not clean_name.startswith("/"):
        raise ValueError("Los comandos EVA deben iniciar con /")
    COMMAND_REGISTRY[clean_name] = {
        "handler": clean_text(handler, 160),
        "admin_only": bool(admin_only),
        "risk": clean_text(risk, 80) or "safe_text",
        "help": clean_text(help, 500),
        "natural_aliases": [clean_text(item, 120) for item in (aliases or [])],
    }


def get_command_help() -> str:
    if not COMMAND_REGISTRY:
        return "Registro declarativo de comandos: sin entradas."
    rows = []
    for name, meta in sorted(COMMAND_REGISTRY.items()):
        admin = "admin" if meta.get("admin_only") else "usuario"
        rows.append(f"{name} [{admin}/{meta.get('risk', 'safe_text')}] - {meta.get('help') or meta.get('handler')}")
    return "\n".join(rows)


def is_command_admin_only(name: str) -> bool:
    return bool(COMMAND_REGISTRY.get(name.strip().lower(), {}).get("admin_only", False))


def get_command_risk(name: str) -> str:
    return str(COMMAND_REGISTRY.get(name.strip().lower(), {}).get("risk", "safe_text"))


def register_builtin_commands() -> None:
    entries = [
        ("/nexus", "nexus_command", True, "safe_text", "NEXUS 2.0 decide ruta, confianza, riesgos y comando sugerido.", ["orquestar", "decidir ruta"]),
        ("/graph", "graph_command", True, "safe_text", "Consulta relaciones del grafo de conocimiento EVA.", ["grafo", "relaciones"]),
        ("/safety", "safety_command", True, "safe_text", "Clasifica accion y muestra confirmacion requerida.", ["seguridad", "confirmacion"]),
        ("/feedback", "feedback_command", False, "memory_write", "Evalua la ultima respuesta de EVA.", ["calificar respuesta"]),
        ("/lessons", "lessons_command", True, "safe_text", "Muestra lecciones aprendidas por feedback.", ["lecciones"]),
        ("/continuity", "continuity_command", True, "safe_text", "Muestra continuidad del hilo y modelo de Manuel.", ["continuidad", "hilo"]),
        ("/eva_doctor", "eva_doctor", True, "safe_text", "Diagnostico Pioneer sin exponer secretos.", ["doctor pioneer"]),
        ("/pioneer_mode", "pioneer_mode", True, "memory_write", "Activa modo pionero en KV sin tocar secretos.", ["modo pionero"]),
        ("/architecture_doctor", "architecture_doctor", True, "safe_text", "Audita arquitectura, SQLite, indices y riesgos de escala.", ["arquitectura", "deuda tecnica"]),
        ("/confirm", "confirm_command", True, "safe_text", "Confirma un comando sensible o un Action Work pendiente usando sintaxis comoda para celular.", ["confirmar", "autorizar"]),
        ("/mind", "mind_status", True, "safe_text", "Muestra la malla cognitiva y rutas de habilidades por objetivo.", ["mente", "malla cognitiva"]),
        ("/mind_status", "mind_status", True, "safe_text", "Estado de mente, mesh, modelos y rutas candidatas.", ["estado mental"]),
        ("/self_audit", "self_audit", True, "safe_text", "Autoauditoria cognitiva ligera sin acciones destructivas.", ["autoauditoria", "autodiagnostico"]),
        ("/introspection", "metacognition.introspection", True, "safe_text", "Introspeccion metacognitiva: recursos, autonomia, agentes, camara y aprendizaje.", ["introspeccion", "metacognicion"]),
        ("/introspeccion", "metacognition.introspection", True, "safe_text", "Alias espanol de /introspection.", ["metacognicion"]),
        ("/metacognition", "metacognition.introspection", True, "safe_text", "Alias de introspeccion metacognitiva.", ["meta cognicion"]),
        ("/metacognicion", "metacognition.introspection", True, "safe_text", "Alias espanol de /metacognition.", ["reflexion eva"]),
        ("/resource_profile", "resource_profile.status", True, "safe_text", "Perfil auto-adaptable de RAM, modelos y agentes.", ["perfil pc", "recursos"]),
        ("/perfil_pc", "resource_profile.status", True, "safe_text", "Alias espanol de /resource_profile.", ["perfil recursos"]),
        ("/google_status", "google_workspace.status", True, "safe_text", "Estado de Google Workspace: Gmail, Calendar y Drive sin exponer credenciales.", ["google workspace", "gmail", "drive", "calendar"]),
        ("/google_workspace", "google_workspace.status", True, "safe_text", "Alias de /google_status.", ["workspace google"]),
        ("/gmail_status", "google_workspace.gmail", True, "safe_text", "Estado y prueba live opcional de Gmail API.", ["gmail api"]),
        ("/calendar_status", "google_workspace.calendar", True, "safe_text", "Estado y prueba live opcional de Calendar API.", ["calendar api", "calendario google"]),
        ("/drive_status", "google_workspace.drive", True, "safe_text", "Estado y prueba live opcional de Drive API.", ["drive api"]),
        ("/autonomy_status", "autonomy.status", True, "safe_text", "Estado del Autonomy Governor, oportunidades y politica de ejecucion segura.", ["estado autonomia"]),
        ("/autonomy_plan", "autonomy.plan", True, "safe_text", "Planifica autonomia para un objetivo sin ejecutar acciones sensibles.", ["plan autonomia"]),
        ("/autonomy_run", "autonomy.run_safe", True, "memory_write", "Ejecuta solo observacion/verificacion segura y prepara lo sensible para confirmacion.", ["ejecutar autonomia segura"]),
        ("/autonomia_status", "autonomy.status", True, "safe_text", "Alias espanol de /autonomy_status.", ["estado autonomia"]),
        ("/autonomia_plan", "autonomy.plan", True, "safe_text", "Alias espanol de /autonomy_plan.", ["plan autonomia"]),
        ("/autonomia_run", "autonomy.run_safe", True, "memory_write", "Alias espanol de /autonomy_run.", ["ejecutar autonomia segura"]),
        ("/cognitive_tools", "cognitive_tools.status", True, "safe_text", "Contrato seguro para JSON/tool-calls sombra entre cerebros y acciones.", ["tool calling", "herramientas cognitivas"]),
        ("/tool_contract", "cognitive_tools.status", True, "safe_text", "Alias de /cognitive_tools para auditar herramientas cognitivas.", ["contrato herramientas"]),
        ("/json_tools", "cognitive_tools.translate", True, "safe_text", "Traduce JSON estructurado de un cerebro al formato legacy sin ejecutar.", ["json herramientas"]),
        ("/health", "health", False, "safe_text", "Estado general seguro de EVA.", ["estado"]),
        ("/time", "time_status", False, "safe_text", "Fecha, hora y zona horaria actual.", ["hora", "fecha"]),
        ("/regression_audit", "regression_sentinel.report", True, "safe_text", "Audita regresion de integraciones originales sin ejecutar APIs externas.", ["auditoria regresion"]),
        ("/briefing_health", "regression_sentinel.briefing_health", True, "safe_text", "Distingue errores activos, transitorios e historicos del briefing autonomo.", ["salud briefing"]),
        ("/command_audit", "command_audit", True, "safe_text", "Audita comandos, handlers y protecciones.", ["auditar comandos"]),
        ("/claw", "openclaw.run", True, "agentic_execution", "Ejecuta objetivos con OpenClaw integrado en EVA.", ["openclaw", "agente general"]),
        ("/openclaw", "openclaw.run", True, "agentic_execution", "Alias de /claw para OpenClaw integrado.", ["claw"]),
        ("/claw_status", "openclaw.status", True, "safe_text", "Estado de OpenClaw integrado, CLI, Gateway opcional y workspace.", ["estado openclaw"]),
        ("/claw_setup", "openclaw.ensure_workspace", True, "memory_write", "Prepara AGENTS/SOUL/TOOLS del workspace OpenClaw EVA.", ["setup openclaw"]),
        ("/closeli", "eoolii.command", True, "camera_access", "Alias Closeli para camaras: status, live, events, watch.", ["camara closeli"]),
        ("/closeli_status", "eoolii.status", True, "safe_text", "Estado de skills Closeli/OpenClaw, token sin exponer y camara.", ["estado closeli"]),
        ("/closeli_live", "eoolii.live", True, "camera_access", "Obtiene un live player temporal actualizado de Closeli.", ["live closeli"]),
        ("/closeli_events", "eoolii.events", True, "camera_access", "Consulta eventos reales Closeli por lenguaje natural.", ["eventos closeli"]),
        ("/closeli_setup", "eoolii.install_skills", True, "memory_write", "Instala o refresca skills Closeli oficiales en OpenClaw sin mostrar claves.", ["setup closeli"]),
        ("/agent_task", "agent_collaboration", True, "agentic_execution", "Elige y ejecuta la tarea con Aider, Ruflo u OpenClaw segun objetivo.", ["usar agentes"]),
        ("/agents_task", "agent_collaboration", True, "agentic_execution", "Alias de /agent_task para colaboracion real de agentes.", ["tarea agentes"]),
        ("/aider", "aider.run", True, "code_execution", "Ejecuta Aider como agente de codigo real bajo EVA.", ["agente codigo"]),
        ("/aider_status", "aider.status", True, "safe_text", "Estado de Aider Bridge EVA.", ["estado aider"]),
    ]
    for item in entries:
        register_command(*item)


register_builtin_commands()


try:
    from eva_core.commands import (
        COMMAND_REGISTRY as CoreCommandRegistry,
        get_command_help as core_get_command_help,
        get_command_risk as core_get_command_risk,
        is_command_admin_only as core_is_command_admin_only,
        register_builtin_commands as core_register_builtin_commands,
        register_command as core_register_command,
    )

    COMMAND_REGISTRY = CoreCommandRegistry
    register_command = core_register_command
    get_command_help = core_get_command_help
    is_command_admin_only = core_is_command_admin_only
    get_command_risk = core_get_command_risk
    register_builtin_commands = core_register_builtin_commands
except Exception:
    pass


class CognitiveToolContract:
    """Bridge between cognitive model proposals and EVA's local action system.

    Advanced tool/function calling stays off by default. This adapter lets EVA
    inspect structured output safely and translate it back to legacy text.
    """

    SAFE_TOOLS: Tuple[Tuple[str, str, str], ...] = (
        ("time_status", "/time", "safe_text"),
        ("health_status", "/health", "safe_text"),
        ("memory_stats", "/memory_stats", "safe_text"),
        ("doc_search", "/doc_search", "safe_text"),
        ("knowledge_stats", "/knowledge_stats", "safe_text"),
        ("autonomy_status", "/autonomia_status", "safe_text"),
    )

    def flags(self) -> Dict[str, bool]:
        return {
            "trace_ids": bool(SETTINGS.cognitive_trace_enabled),
            "gemini_native_tools": bool(SETTINGS.use_gemini_native_tools),
            "gemini_context_cache": bool(SETTINGS.use_gemini_context_cache),
            "gemini_multimodal_direct": bool(SETTINGS.use_gemini_multimodal_direct),
            "hybrid_router_v2": bool(SETTINGS.use_hybrid_router_v2),
            "tool_call_shadow": bool(SETTINGS.cognitive_tool_shadow),
        }

    def tool_catalog(self) -> List[Dict[str, str]]:
        return [{"name": name, "command": command, "risk": risk} for name, command, risk in self.SAFE_TOOLS]

    def command_for_tool(self, name: str) -> str:
        low = normalize_for_search(name)
        for tool, command, _risk in self.SAFE_TOOLS:
            if normalize_for_search(tool) == low:
                return command
        return ""

    @staticmethod
    def _extract_json_payload(payload: Any) -> Dict[str, Any]:
        if isinstance(payload, dict):
            return payload
        if isinstance(payload, list):
            return {"tool_calls": payload}
        text = str(payload or "").strip()
        if not text:
            return {}
        fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.I | re.S)
        candidates = [fenced.group(1).strip()] if fenced else []
        candidates.append(text)
        if "{" in text and "}" in text:
            candidates.append(text[text.find("{"): text.rfind("}") + 1])
        for candidate in candidates:
            with contextlib.suppress(Exception):
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
                if isinstance(parsed, list):
                    return {"tool_calls": parsed}
        return {}

    @staticmethod
    def _coerce_arguments(value: Any) -> Dict[str, Any]:
        if isinstance(value, dict):
            return {clean_text(str(k), 80): redact_secrets(clean_text(str(v), 800)) for k, v in value.items()}
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("{") and stripped.endswith("}"):
                with contextlib.suppress(Exception):
                    parsed = json.loads(stripped)
                    if isinstance(parsed, dict):
                        return CognitiveToolContract._coerce_arguments(parsed)
            return {"text": redact_secrets(clean_text(stripped, 800))}
        if value is None:
            return {}
        return {"value": redact_secrets(clean_text(str(value), 800))}

    def parse_structured_output(
        self,
        payload: Any,
        safety_gate: Optional[ActionSafetyGate] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        trace = clean_text(trace_id or new_trace_id("tool"), 80)
        data = self._extract_json_payload(payload)
        if not data:
            return {
                "trace_id": trace,
                "format": "text",
                "policy": "legacy_text",
                "thought": "",
                "answer": clean_text(str(payload or ""), SETTINGS.max_answer_chars),
                "tool_calls": [],
            }

        raw_calls = data.get("tool_calls") or data.get("tools") or []
        single = data.get("tool_call") or data.get("function_call")
        if single:
            raw_calls = [single]
        if isinstance(raw_calls, dict):
            raw_calls = [raw_calls]
        if not isinstance(raw_calls, list):
            raw_calls = []

        calls: List[Dict[str, Any]] = []
        for item in raw_calls[:8]:
            if not isinstance(item, dict):
                continue
            function_block = item.get("function") if isinstance(item.get("function"), dict) else {}
            name = clean_text(
                str(item.get("name") or item.get("tool") or item.get("function_name") or function_block.get("name") or ""),
                80,
            )
            arguments = self._coerce_arguments(
                item.get("arguments")
                if "arguments" in item
                else item.get("args")
                if "args" in item
                else item.get("parameters")
                if "parameters" in item
                else function_block.get("arguments")
            )
            command = self.command_for_tool(name)
            command_text = f"{command or name} {json.dumps(arguments, ensure_ascii=False, sort_keys=True)}"
            action_type = safety_gate.classify_action(command_text) if safety_gate is not None else "safe_text"
            requires_confirmation = safety_gate.requires_confirmation(action_type) if safety_gate is not None else False
            calls.append({
                "name": name,
                "arguments": arguments,
                "command": command,
                "action_type": action_type,
                "requires_confirmation": bool(requires_confirmation),
                "allowed_shadow": bool(command and not requires_confirmation),
            })

        thought = data.get("thought") or data.get("reasoning") or data.get("plan") or ""
        if isinstance(thought, (dict, list)):
            thought = json.dumps(thought, ensure_ascii=False)
        answer = data.get("answer") or data.get("response") or data.get("final") or data.get("content") or ""
        return {
            "trace_id": trace,
            "format": "structured_json",
            "policy": "propose_only",
            "thought": clean_text(str(thought), 1200),
            "answer": clean_text(str(answer), SETTINGS.max_answer_chars),
            "tool_calls": calls,
        }

    def legacy_text(self, parsed: Dict[str, Any]) -> str:
        lines = [
            f"TRACE_ID: {parsed.get('trace_id') or new_trace_id('tool')}",
            f"Formato: {parsed.get('format', 'unknown')}",
            f"Politica: {parsed.get('policy', 'propose_only')} (Gemini/Groq/Ollama proponen; EVA autoriza).",
        ]
        if parsed.get("thought"):
            lines.append("Pensamiento: " + clean_text(str(parsed["thought"]), 900))
        calls = parsed.get("tool_calls") or []
        if calls:
            for call in calls:
                args = json.dumps(call.get("arguments") or {}, ensure_ascii=False, sort_keys=True)
                lines.append(f"Accion: {call.get('name') or 'sin_nombre'} {args}")
                lines.append(
                    "Riesgo: "
                    + f"{call.get('action_type', 'safe_text')} | confirmacion={call.get('requires_confirmation', False)} "
                    + f"| comando={call.get('command') or 'sin_comando'} | sombra_ok={call.get('allowed_shadow', False)}"
                )
        else:
            lines.append("Accion: ninguna")
        lines.append("Observacion: no ejecutado; SafetyGate y CommandExecutor conservan la autoridad local.")
        if parsed.get("answer"):
            lines.append("Respuesta: " + clean_text(str(parsed["answer"]), 2400))
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def status_text(self) -> str:
        flags = self.flags()
        lines = [
            f"Contrato cognitivo de herramientas EVA {APP_VERSION}:",
            "- Estado real: fase G1/G2 segura; sin ejecucion nativa de tool-calls por defecto.",
            "- Regla: el cerebro propone, EVA autoriza, SafetyGate protege, CommandExecutor ejecuta.",
            "Flags:",
        ]
        for key, value in flags.items():
            lines.append(f"- {key}: {'on' if value else 'off'}")
        lines.append("Herramientas seguras de primera fase:")
        for item in self.tool_catalog():
            lines.append(f"- {item['name']} -> {item['command']} ({item['risk']})")
        lines.extend([
            "Fases recomendadas:",
            "- G1: trace ids, timeouts y latencia por modulo.",
            "- G2: JSON estructurado con adaptador a texto legacy.",
            "- G3: function calling sombra sin ejecutar.",
            "- G4: function calling real solo para tools seguras.",
            "- G5/G6: multimodal directo/cache de contexto con fallback.",
        ])
        return "\n".join(lines)

    def shadow_plan(self, engine: "EvaEngine", user_id: int, objective: str) -> str:
        raw = clean_text(objective or "estado de herramientas cognitivas", 3000)
        trace = new_trace_id("tool_shadow")
        action_type = engine.safety_gate.classify_action(raw)
        requires_confirmation = engine.safety_gate.requires_confirmation(action_type)
        routes = engine.orchestration_candidates(user_id, raw)[:5]
        selected: List[Dict[str, Any]] = []
        low = normalize_for_search(raw)
        for item in self.tool_catalog():
            name = item["name"]
            if (
                ("hora" in low or "time" in low) and name == "time_status"
                or ("salud" in low or "health" in low or "estado" in low) and name == "health_status"
                or ("memoria" in low or "memory" in low) and name == "memory_stats"
                or ("doc" in low or "archivo" in low) and name == "doc_search"
                or ("conocimiento" in low or "knowledge" in low) and name == "knowledge_stats"
                or ("autonomia" in low or "autonomy" in low) and name == "autonomy_status"
            ):
                selected.append({"name": name, "arguments": {"objective": raw}})
        if not selected and not requires_confirmation:
            selected = [{"name": "health_status", "arguments": {"objective": raw}}]
        parsed = self.parse_structured_output(
            {"thought": "tool-call sombra para comparar rutas sin ejecutar", "tool_calls": selected, "answer": "Plan seguro preparado."},
            engine.safety_gate,
            trace,
        )
        STORE.event("cognitive_tools.shadow", {
            "trace_id": trace,
            "action_type": action_type,
            "requires_confirmation": bool(requires_confirmation),
            "routes": [clean_text(str(item.get("route", "")), 80) for item in routes],
            "tools": [call.get("name", "") for call in parsed.get("tool_calls", [])],
        })
        lines = [
            f"Tool-call sombra EVA {APP_VERSION}:",
            f"- Trace: {trace}",
            f"- Objetivo: {raw}",
            f"- Riesgo SafetyGate: {action_type}",
            f"- Confirmacion requerida: {bool(requires_confirmation)}",
            "- Ejecucion: no ejecutado; solo contrato y traduccion.",
            "Rutas candidatas:",
        ]
        for item in routes:
            lines.append(f"- {item.get('route')} score={item.get('score')}")
        lines.append("")
        lines.append(self.legacy_text(parsed))
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)


class NexusOrchestrator:
    def __init__(self, safety_gate: ActionSafetyGate):
        self.safety_gate = safety_gate

    def decide(
        self,
        user_message: str,
        user_id: int,
        memory_context: str,
        user_model: str,
        available_tools: str,
        candidates: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        raw = clean_text(user_message, 5000)
        low = normalize_for_search(raw)
        action_type = self.safety_gate.classify_action(raw)
        requires_confirmation = self.safety_gate.requires_confirmation(action_type)
        route = "simple_answer"
        command = ""
        agents: List[str] = ["EVA"]
        confidence = 0.64
        reason = "respuesta conversacional segura"
        if candidates:
            best = candidates[0]
            route = str(best.get("route") or "simple_answer")
            command = str(best.get("command") or "")
            confidence = min(0.95, 0.45 + float(best.get("score") or 1) / 40.0)
            reason = str(best.get("detail") or "ruta puntuada")
        elif re.search(r"\b(recuerda|memoria|que sabes|hilo)\b", low):
            route, command, agents, reason = "memory_recall", "/thread_recall", ["MEMORY", "EVA"], "consulta de memoria"
        elif re.search(r"\b(busca|investiga|web|documentacion)\b", low):
            route, command, agents, reason = "research", "/research", ["RESEARCH", "AEGIS", "EVA"], "requiere evidencia externa o documentos"
        elif re.search(r"\b(codigo|bug|script|repo|programa)\b", low):
            route, command, agents, reason = "code_task", "/aider", ["PLAN", "AEGIS", "Aider"], "tarea de codigo"
        elif requires_confirmation:
            route, command, agents, reason = "security_sensitive", "/work", ["AEGIS", "PLAN"], f"accion sensible: {action_type}"
        risks = []
        if requires_confirmation:
            risks.append(f"requiere_confirmacion:{action_type}")
        if self.safety_gate.detect_secret_leak(raw):
            risks.append("posible_secreto")
        return {
            "route": route,
            "confidence": round(max(0.0, min(1.0, confidence)), 3),
            "requires_confirmation": bool(requires_confirmation),
            "reason": reason,
            "suggested_command": command,
            "agents": agents,
            "risks": risks,
            "action_type": action_type,
        }


try:
    from eva_core.router import NexusOrchestrator as CoreNexusOrchestrator

    NexusOrchestrator = CoreNexusOrchestrator
except Exception:
    pass


class ContinuityEngine:
    def __init__(self, memory_core: EVAMemoryCore, manuel_model: ManuelModel):
        self.memory_core = memory_core
        self.manuel_model = manuel_model

    def summarize_recent_conversation(self, user_id: int) -> str:
        rows = STORE.query("SELECT role,content,ts FROM messages WHERE user_id=? ORDER BY id DESC LIMIT 24", [int(user_id)])
        if not rows:
            return "Sin conversacion reciente."
        lines = []
        for row in reversed(rows[-12:]):
            lines.append(f"{row['role']}: {clean_text(row['content'], 180)}")
        return clean_text("\n".join(lines), 1800)

    def create_daily_digest(self) -> str:
        rows = STORE.query("SELECT ts,kind,data FROM events ORDER BY id DESC LIMIT 40")
        lines = ["Digest diario EVA:"]
        for row in rows[:12]:
            lines.append(f"- {row['ts']} {row['kind']}: {clean_text(row['data'], 160)}")
        digest = "\n".join(lines)
        self.memory_core.remember("episodic_memory", "Digest diario", digest, ["digest", "daily"], "continuity", 3, 0.75)
        return digest

    def create_project_digest(self, project_name: str) -> str:
        memories = self.memory_core.recall(project_name, limit=8)
        return clean_text(f"Digest proyecto {project_name}:\n" + ("\n".join(memories) if memories else "Sin datos."), 2400)

    def compress_old_memories(self) -> str:
        rows = STORE.query("SELECT COUNT(*) AS n FROM eva_memory_items")
        count = int(rows[0]["n"] if rows else 0)
        if count < 600:
            return f"Compresion no necesaria: {count} recuerdos."
        old = STORE.query("SELECT title,content FROM eva_memory_items ORDER BY id ASC LIMIT 80")
        summary = "\n".join(f"- {row['title']}: {clean_text(row['content'], 120)}" for row in old)
        self.memory_core.remember("semantic_memory", "Resumen de memorias antiguas", summary, ["compressed"], "continuity", 4, 0.72)
        return "Memorias antiguas resumidas en semantic_memory."

    def build_continuity_prompt(self, user_id: int, message: str) -> str:
        if not SETTINGS.continuity_enabled:
            return "CONTINUIDAD EVA: desactivada."
        return clean_text(
            "\n".join([
                "CONTINUIDAD EVA:",
                "- Quien es Manuel: owner y autoridad operativa de EVA.",
                "- Modelo actual:",
                self.manuel_model.summary_for_prompt(1200, user_id),
                "- Conversacion reciente:",
                self.summarize_recent_conversation(user_id),
                "- Memoria avanzada relacionada:",
                "\n".join(self.memory_core.recall(message, limit=5)) or "Sin recuerdos avanzados relacionados.",
                "- Siguiente mejor accion: elegir ruta real, verificar limites y no inventar ejecuciones.",
            ]),
            SETTINGS.memory_max_context,
        )


class AgentManager:
    def __init__(self, store: Store):
        self.store = store
        self.store.execute(
            "CREATE TABLE IF NOT EXISTS managed_agents ("
            "name TEXT PRIMARY KEY, role TEXT NOT NULL, instructions TEXT NOT NULL, "
            "runs INTEGER NOT NULL DEFAULT 0, last_run TEXT NOT NULL DEFAULT '', "
            "last_result TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
        )
        now = utc_now()
        for name, role, instructions in [
            (
                "analista",
                "analista de contexto y decisiones",
                "Resume contexto, detecta huecos, separa hechos de inferencias y propone decisiones concretas.",
            ),
            (
                "auditor",
                "auditor de seguridad y calidad",
                "Busca errores, riesgos, permisos peligrosos, regresiones y pruebas faltantes antes de ejecutar.",
            ),
            (
                "operador_pc",
                "operador cuidadoso de PC",
                "Usa herramientas reales de EVA para revisar estado, procesos, archivos y comandos sin simular resultados.",
            ),
        ]:
            self.store.execute(
                "INSERT OR IGNORE INTO managed_agents(name,role,instructions,runs,last_run,last_result,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                [name, role, instructions, 0, "", "", now, now],
            )

    @staticmethod
    def _clean_name(name: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_.-]", "_", name.strip().lower())[:60]

    def parse_and_create(self, spec: str) -> str:
        parts = [clean_text(p, 4000) for p in spec.split("|", 2)]
        if len(parts) < 3 or not all(parts):
            return "Uso: /agent_new nombre | rol | instrucciones"
        name = self._clean_name(parts[0])
        role, instructions = parts[1], parts[2]
        if not name:
            return "Nombre invalido. Usa letras, numeros, guion o guion bajo."
        now = utc_now()
        self.store.execute(
            "INSERT INTO managed_agents(name,role,instructions,runs,last_run,last_result,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET role=excluded.role, instructions=excluded.instructions, updated_at=excluded.updated_at",
            [name, role, instructions, 0, "", "", now, now],
        )
        self.store.event("agent_manager.upsert", {"name": name, "role": role})
        return f"Agente creado/actualizado: {name}\nRol: {role}"

    def list_agents(self) -> str:
        rows = self.store.query("SELECT name,role,runs,last_run FROM managed_agents ORDER BY name")
        if not rows:
            return "No hay agentes personalizados. Crea uno con: /agent_new nombre | rol | instrucciones"
        lines = ["Agentes personalizados EVA:"]
        for row in rows:
            last = row["last_run"] or "nunca"
            lines.append(f"- {row['name']} | {row['role']} | runs={row['runs']} | ultimo={last}")
        return "\n".join(lines)

    def delete(self, name: str) -> str:
        clean = self._clean_name(name)
        if not clean:
            return "Uso: /agent_del nombre"
        self.store.execute("DELETE FROM managed_agents WHERE name=?", [clean])
        self.store.event("agent_manager.delete", {"name": clean})
        return f"Agente eliminado si existia: {clean}"

    def stats(self, name: str) -> str:
        clean = self._clean_name(name)
        rows = self.store.query("SELECT * FROM managed_agents WHERE name=?", [clean])
        if not rows:
            return "Agente no encontrado."
        row = rows[0]
        return "\n".join([
            f"Agente: {row['name']}",
            f"Rol: {row['role']}",
            f"Runs: {row['runs']}",
            f"Creado: {row['created_at']}",
            f"Actualizado: {row['updated_at']}",
            f"Ultimo run: {row['last_run'] or 'nunca'}",
            "Ultimo resultado:",
            clean_text(row["last_result"] or "sin resultado", 1800),
        ])

    def run(self, name: str, task: str, llm_runner) -> str:
        clean = self._clean_name(name)
        task = clean_text(task, 8000)
        rows = self.store.query("SELECT * FROM managed_agents WHERE name=?", [clean])
        if not rows:
            return "Agente no encontrado. Usa /agent_list o crea uno con /agent_new nombre | rol | instrucciones"
        row = rows[0]
        system = (
            f"Eres un subagente privado de EVA llamado {row['name']}.\n"
            f"Rol: {row['role']}.\n"
            f"Instrucciones fijas:\n{row['instructions']}\n\n"
            "No inventes ejecuciones. Devuelve resultado util, verificable y accionable."
        )
        prompt = f"Tarea asignada por EVA/Manuel:\n{task}"
        try:
            result = clean_text(llm_runner(prompt, system), SETTINGS.max_answer_chars)
            self.store.execute(
                "UPDATE managed_agents SET runs=runs+1,last_run=?,last_result=?,updated_at=? WHERE name=?",
                [utc_now(), result[:4000], utc_now(), clean],
            )
            self.store.event("agent_manager.run", {"name": clean, "task": task[:500], "chars": len(result)})
            return f"Agente {clean} completo:\n\n{result}"
        except Exception as exc:
            self.store.error("agent_manager.run", exc)
            return f"El agente {clean} fallo: {exc}"


class FetchURL:
    def __init__(self):
        self.web = WebTools()

    def fetch(self, url: str, max_chars: int = 12000) -> str:
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"}:
            return "URL invalida. Usa http:// o https://"
        return self.web.read_url(url, max_chars=max_chars)


class EVAConfidence:
    def __init__(self, store: Store):
        self.store = store
        self.store.get_kv("eva_confidence_score", "0.70")

    def _float(self, key: str, default: float) -> float:
        with contextlib.suppress(Exception):
            return float(self.store.get_kv(key, str(default)) or default)
        return default

    def _int(self, key: str, default: int = 0) -> int:
        with contextlib.suppress(Exception):
            return int(float(self.store.get_kv(key, str(default)) or default))
        return default

    def reward(self, amount: float = 0.02) -> None:
        score = min(0.99, self._float("eva_confidence_score", 0.70) + amount)
        self.store.set_kv("eva_confidence_score", f"{score:.3f}")
        self.store.set_kv("eva_confidence_success", str(self._int("eva_confidence_success") + 1))

    def punish(self, amount: float = 0.06) -> None:
        score = max(0.05, self._float("eva_confidence_score", 0.70) - amount)
        self.store.set_kv("eva_confidence_score", f"{score:.3f}")
        self.store.set_kv("eva_confidence_errors", str(self._int("eva_confidence_errors") + 1))

    def reset(self) -> str:
        self.store.set_kv("eva_confidence_score", "0.700")
        self.store.set_kv("eva_confidence_success", "0")
        self.store.set_kv("eva_confidence_errors", "0")
        self.store.event("eva_confidence.reset", {})
        return "Estado emocional/confianza EVA reiniciado: 0.700"

    def status(self) -> str:
        score = self._float("eva_confidence_score", 0.70)
        mood = "estable"
        if score >= 0.85:
            mood = "confiada"
        elif score <= 0.35:
            mood = "cautelosa"
        return "\n".join([
            "EVA Mood / Confidence:",
            f"- Confianza operativa: {score:.3f}",
            f"- Estado: {mood}",
            f"- Respuestas exitosas registradas: {self._int('eva_confidence_success')}",
            f"- Errores castigados: {self._int('eva_confidence_errors')}",
        ])


class ComputerUse:
    def __init__(self, home: Path):
        self.home = home
        self.screenshot_dir = home / "media" / "screenshots"
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def _pyautogui(self):
        import pyautogui
        pyautogui.FAILSAFE = True
        return pyautogui

    def screenshot(self) -> Optional[str]:
        try:
            pyautogui = self._pyautogui()
            path = self.screenshot_dir / f"screen_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.png"
            image = pyautogui.screenshot()
            image.save(path)
            STORE.event("computer.screenshot", {"path": str(path)})
            return str(path)
        except Exception as exc:
            STORE.error("computer.screenshot", exc)
            return None

    def click(self, x: int, y: int) -> str:
        try:
            pyautogui = self._pyautogui()
            pyautogui.click(int(x), int(y))
            STORE.event("computer.click", {"x": int(x), "y": int(y)})
            return f"Click ejecutado en ({int(x)}, {int(y)})."
        except Exception as exc:
            STORE.error("computer.click", exc)
            return f"No pude hacer click real: {exc}"

    def type_text(self, text: str) -> str:
        try:
            pyautogui = self._pyautogui()
            pyautogui.write(text, interval=0.01)
            STORE.event("computer.type", {"chars": len(text)})
            return f"Texto escrito en la PC: {len(text)} caracteres."
        except Exception as exc:
            STORE.error("computer.type", exc)
            return f"No pude escribir en la PC: {exc}"

    def run_command(self, command: str) -> str:
        try:
            proc = subprocess.run(
                command,
                cwd=str(self.home),
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
                creationflags=WINDOWS_NO_WINDOW,
            )
            output = redact_secrets(proc.stdout or "")
            STORE.event("computer.run", {"command": command[:300], "returncode": proc.returncode})
            return clean_text(f"Codigo: {proc.returncode}\n\n{output}", 8000)
        except subprocess.TimeoutExpired as exc:
            output = redact_secrets((exc.stdout or "") + "\n" + (exc.stderr or ""))
            STORE.error("computer.run.timeout", command[:500])
            return "Comando excedio 90s.\n" + clean_text(output, 3000)
        except Exception as exc:
            STORE.error("computer.run", exc)
            return f"No pude ejecutar comando real: {exc}"

    def pc_status(self) -> str:
        lines = ["ComputerUse EVA:"]
        try:
            import platform
            lines.append(f"- Sistema: {platform.platform()}")
            lines.append(f"- Python: {sys.executable}")
            lines.append(f"- EVA_HOME: {self.home}")
        except Exception:
            pass
        try:
            import psutil
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage(str(self.home.drive + "\\" if os.name == "nt" else "/"))
            lines.extend([
                f"- CPU: {psutil.cpu_percent(interval=0.2)}%",
                f"- RAM: {mem.percent}% usado ({mem.used // (1024**2)} MB / {mem.total // (1024**2)} MB)",
                f"- Disco: {disk.percent}% usado",
            ])
        except Exception as exc:
            lines.append(f"- psutil: pendiente ({exc})")
        try:
            pyautogui = self._pyautogui()
            lines.append(f"- Pantalla: {pyautogui.size()}")
            lines.append("- pyautogui: OK")
        except Exception as exc:
            lines.append(f"- pyautogui: pendiente/error ({exc})")
        return "\n".join(lines)

    def get_processes(self) -> str:
        try:
            import psutil
            rows = []
            for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
                try:
                    info = proc.info
                    rss = int((info.get("memory_info").rss if info.get("memory_info") else 0) / (1024 * 1024))
                    rows.append((rss, f"{info.get('pid')} | {info.get('name')} | RAM {rss} MB"))
                except Exception:
                    continue
            rows.sort(reverse=True)
            return "Procesos principales:\n" + "\n".join(row for _, row in rows[:30])
        except Exception:
            proc = subprocess.run("tasklist", shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=25, creationflags=WINDOWS_NO_WINDOW)
            return clean_text(proc.stdout or "", 8000)


class DeviceConnectivity:
    def __init__(self, home: Path):
        self.home = home
        self.profile_dir = home / "state" / "wifi_profiles"
        self.profile_dir.mkdir(parents=True, exist_ok=True)

    def _run(self, args: Sequence[str], timeout: int = 35) -> Tuple[int, str]:
        proc = subprocess.run(
            list(args),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=WINDOWS_NO_WINDOW,
        )
        return proc.returncode, redact_secrets(proc.stdout or "")

    def _run_ps(self, script: str, timeout: int = 35) -> Tuple[int, str]:
        exe = shutil.which("powershell") or shutil.which("powershell.exe") or "powershell"
        return self._run([exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], timeout=timeout)

    def status(self) -> str:
        parts = ["Conectividad EVA PC:"]
        code, wifi = self._run(["netsh", "wlan", "show", "interfaces"], timeout=20)
        parts.append("WiFi:")
        parts.append(clean_text(wifi if code == 0 else f"netsh fallo {code}\n{wifi}", 2600))
        ps = (
            "Get-NetAdapter | Select-Object Name,Status,InterfaceDescription,MacAddress | "
            "Format-Table -AutoSize | Out-String -Width 220; "
            "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | "
            "Select-Object Status,FriendlyName,InstanceId | Format-Table -AutoSize | Out-String -Width 220"
        )
        code, output = self._run_ps(ps, timeout=25)
        parts.append("\nAdaptadores/Bluetooth:")
        parts.append(clean_text(output if code == 0 else f"PowerShell fallo {code}\n{output}", 4000))
        return "\n".join(parts)

    def wifi_scan(self) -> str:
        code, output = self._run(["netsh", "wlan", "show", "networks", "mode=bssid"], timeout=35)
        STORE.event("connectivity.wifi_scan", {"returncode": code})
        if code != 0:
            return f"No pude escanear redes WiFi: codigo {code}\n{clean_text(output, 4000)}"
        return "Redes WiFi detectadas:\n" + clean_text(output, 7000)

    def wifi_disconnect(self) -> str:
        code, output = self._run(["netsh", "wlan", "disconnect"], timeout=20)
        STORE.event("connectivity.wifi_disconnect", {"returncode": code})
        return clean_text(("WiFi desconectado.\n" if code == 0 else f"No pude desconectar WiFi, codigo {code}.\n") + output, 3000)

    def wifi_settings(self) -> str:
        if os.name == "nt":
            try:
                os.startfile("ms-settings:network-wifi")  # type: ignore[attr-defined]
                STORE.event("connectivity.wifi_settings", {"opened": True})
                return "Abri la configuracion real de WiFi en Windows. Puedo continuar con /screenshot, /pc_click y /pc_type si quieres que navegue la UI contigo."
            except Exception as exc:
                STORE.error("connectivity.wifi_settings", exc)
                return f"No pude abrir configuracion WiFi: {exc}"
        return "Apertura de configuracion WiFi solo implementada para Windows."

    def wifi_connect(self, rest: str) -> str:
        if not rest.strip():
            return "Uso: /wifi_connect SSID | password opcional. Si la red ya esta guardada, basta el SSID."
        ssid, sep, password = [x.strip() for x in rest.partition("|")]
        if not ssid:
            return "Uso: /wifi_connect SSID | password opcional."
        if sep and password:
            safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", ssid)[:80] or "wifi"
            xml_path = self.profile_dir / f"{safe_name}_{int(time.time())}.xml"
            auth = "WPA2PSK"
            encryption = "AES"
            xml = f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
  <name>{xml_escape(ssid)}</name>
  <SSIDConfig><SSID><name>{xml_escape(ssid)}</name></SSID></SSIDConfig>
  <connectionType>ESS</connectionType>
  <connectionMode>auto</connectionMode>
  <MSM>
    <security>
      <authEncryption>
        <authentication>{auth}</authentication>
        <encryption>{encryption}</encryption>
        <useOneX>false</useOneX>
      </authEncryption>
      <sharedKey>
        <keyType>passPhrase</keyType>
        <protected>false</protected>
        <keyMaterial>{xml_escape(password)}</keyMaterial>
      </sharedKey>
    </security>
  </MSM>
</WLANProfile>
"""
            try:
                xml_path.write_text(xml, encoding="utf-8")
                add_code, add_output = self._run(["netsh", "wlan", "add", "profile", f"filename={xml_path}", "user=current"], timeout=25)
            finally:
                with contextlib.suppress(Exception):
                    xml_path.unlink()
            if add_code != 0:
                STORE.event("connectivity.wifi_profile_failed", {"ssid": ssid, "returncode": add_code})
                return f"No pude crear perfil WiFi para {ssid}: codigo {add_code}\n{clean_text(add_output, 3000)}"
        code, output = self._run(["netsh", "wlan", "connect", f"name={ssid}", f"ssid={ssid}"], timeout=35)
        STORE.event("connectivity.wifi_connect", {"ssid": ssid, "returncode": code, "with_password": bool(sep and password)})
        if code != 0:
            return f"No pude conectar a WiFi {ssid}: codigo {code}\n{clean_text(output, 4000)}"
        return f"Solicitud real de conexion WiFi enviada a Windows para: {ssid}\n{clean_text(output, 2400)}"

    def bluetooth_devices(self) -> str:
        ps = (
            "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | "
            "Sort-Object FriendlyName | Select-Object Status,FriendlyName,InstanceId | "
            "Format-Table -AutoSize | Out-String -Width 240"
        )
        code, output = self._run_ps(ps, timeout=25)
        STORE.event("connectivity.bluetooth_devices", {"returncode": code})
        if code != 0:
            return f"No pude listar Bluetooth: codigo {code}\n{clean_text(output, 4000)}"
        return "Dispositivos Bluetooth detectados por Windows:\n" + (clean_text(output, 7000) or "Sin dispositivos Bluetooth visibles.")

    def bluetooth_settings(self) -> str:
        if os.name == "nt":
            try:
                os.startfile("ms-settings:bluetooth")  # type: ignore[attr-defined]
                STORE.event("connectivity.bluetooth_settings", {"opened": True})
                return "Abri la configuracion real de Bluetooth en Windows. Puedo continuar con /screenshot, /pc_click y /pc_type si quieres que navegue la UI contigo."
            except Exception as exc:
                STORE.error("connectivity.bluetooth_settings", exc)
                return f"No pude abrir Bluetooth en Windows: {exc}"
        return "Apertura de Bluetooth solo implementada para Windows."

    def phone_link(self) -> str:
        if os.name != "nt":
            return "Phone Link esta implementado para Windows."
        targets = [
            "ms-phone:",
            "shell:AppsFolder\\Microsoft.YourPhone_8wekyb3d8bbwe!App",
        ]
        for target in targets:
            with contextlib.suppress(Exception):
                os.startfile(target)  # type: ignore[attr-defined]
                STORE.event("connectivity.phone_link", {"target": target})
                return "Abri Enlace Movil/Phone Link de Windows. Si tu celular ya esta vinculado, EVA puede ver la pantalla del PC y ayudarte por /screenshot, /pc_click y /pc_type."
        return "No pude abrir Phone Link. Instala o abre manualmente 'Enlace Movil' desde Windows."


class EVAMesh:
    def __init__(self, store: Store):
        self.store = store

    @staticmethod
    def _node_id(kind: str, label: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_.-]", "_", normalize_for_search(label).strip())[:80] or "node"
        return f"{kind}:{slug}"

    @staticmethod
    def _safe_data(data: Any, limit: int = 6000) -> str:
        return clean_text(redact_secrets(json.dumps(data, ensure_ascii=False, default=str)), limit)

    def observe_node(self, kind: str, label: str, data: Any = None, weight: float = 1.0) -> str:
        node_id = self._node_id(kind, label)
        now = utc_now()
        payload = self._safe_data(data or {})
        rows = self.store.query("SELECT seen_count,weight FROM mesh_nodes WHERE id=?", [node_id])
        if rows:
            seen = int(rows[0]["seen_count"] or 0) + 1
            old_weight = float(rows[0]["weight"] or 1.0)
            self.store.execute(
                "UPDATE mesh_nodes SET data=?, weight=?, seen_count=?, last_seen=? WHERE id=?",
                [payload, min(25.0, old_weight + max(0.05, float(weight) * 0.05)), seen, now, node_id],
            )
        else:
            self.store.execute(
                "INSERT INTO mesh_nodes(id,kind,label,data,weight,seen_count,first_seen,last_seen) VALUES(?,?,?,?,?,?,?,?)",
                [node_id, kind, label, payload, float(weight), 1, now, now],
            )
        return node_id

    def connect(self, src: str, dst: str, kind: str, data: Any = None, weight: float = 1.0) -> None:
        now = utc_now()
        payload = self._safe_data(data or {}, 2000)
        rows = self.store.query("SELECT weight FROM mesh_edges WHERE src=? AND dst=? AND kind=?", [src, dst, kind])
        if rows:
            old = float(rows[0]["weight"] or 1.0)
            self.store.execute(
                "UPDATE mesh_edges SET weight=?,data=?,last_seen=? WHERE src=? AND dst=? AND kind=?",
                [min(25.0, old + max(0.05, float(weight) * 0.05)), payload, now, src, dst, kind],
            )
        else:
            self.store.execute(
                "INSERT INTO mesh_edges(src,dst,kind,weight,data,last_seen) VALUES(?,?,?,?,?,?)",
                [src, dst, kind, float(weight), payload, now],
            )

    def observe(self, source: str, summary: str, data: Any = None) -> None:
        self.store.execute(
            "INSERT INTO mesh_observations(ts,source,summary,data) VALUES(?,?,?,?)",
            [utc_now(), source, clean_text(summary, 1000), self._safe_data(data or {}, 6000)],
        )

    def ability_catalog(self, engine: "EvaEngine") -> List[Dict[str, Any]]:
        def item(
            route: str,
            label: str,
            tools: Sequence[str],
            patterns: Sequence[Tuple[str, int]],
            ready: bool = True,
            cost: int = 1,
            risk: str = "safe_text",
        ) -> Dict[str, Any]:
            return {
                "route": route,
                "label": label,
                "tools": list(tools),
                "patterns": list(patterns),
                "ready": bool(ready),
                "cost": max(1, min(5, int(cost))),
                "risk": risk,
            }

        return [
            item("memory", "memoria, hilo y modelo dinamico", ["/thread_recall", "/user_model", "/knowledge_stats"], [
                (r"\b(memoria|recuerda|hilo|contexto|perfil|modelo\s+dinamico|aprendizaje)\b", 11),
            ], SETTINGS.memory_core_enabled, 1, "safe_text"),
            item("fractal", "pensamiento fractal operativo", ["/fractal", "/nexus"], [
                (r"\b(fractal|mente|razona|analiza|capas|sistema|profundo|completo)\b", 10),
            ], SETTINGS.fractal_trace_enabled, 2, "safe_text"),
            item("research", "investigacion web/documentos", ["/research", "/fetch", "/doc_search"], [
                (r"\b(busca|investiga|internet|web|docs|documentacion|github|fuente|actualiza)\b", 10),
            ], True, 2, "safe_text"),
            item("project_studio", "proyectos completos con evidencia", ["/project_build", "/work", "/project_run"], [
                (r"\b(proyecto|app|aplicacion|software|sistema|construye|desarrolla|crea\s+.*completo)\b", 12),
            ], True, 3, "agentic_execution"),
            item("aider", "codigo y repositorio con Aider", ["/aider", "/code_agent", "/code_review"], [
                (r"\b(aider|codigo|script|bug|repo|archivo|python|javascript|frontend|backend|html|css)\b", 11),
            ], SETTINGS.aider_enabled, 3, "code_execution"),
            item("openclaw", "agente autonomo general", ["/claw", "/openclaw", "/claw_status"], [
                (r"\b(openclaw|claw|autonomo|autonoma|agente\s+general|ejecuta\s+solo)\b", 9),
            ], engine.openclaw.mode() != "disabled", 3, "agentic_execution"),
            item("ruflo", "multiagente swarm/hive", ["/ruflo", "/swarm", "/hive"], [
                (r"\b(ruflo|swarm|hive|enjambre|multiagente|agentes)\b", 9),
            ], engine.ruflo.available(), 3, "agentic_execution"),
            item("pc", "operador PC Windows", ["/pc_status", "/screenshot", "/pc_run"], [
                (r"\b(pc|windows|pantalla|archivo|ruta|proceso|powershell|terminal|computadora)\b", 10),
            ], SETTINGS.pc_control_enabled, 3, "pc_control"),
            item("connectivity", "red, WiFi, Bluetooth y telefono", ["/connectivity_status", "/wifi_scan", "/phone_link"], [
                (r"\b(wifi|wi-fi|bluetooth|red|lan|telefono|celular|iphone|phone\s*link|enlace\s+movil)\b", 9),
            ], True, 2, "safe_text"),
            item("camera", "vision por camaras reales", ["/camera_analyze", "/camera_watch", "/closeli_status"], [
                (r"\b(camara|camera|eoolii|closeli|entrada|persona|movimiento|alerta|vigila|ojos)\b", 11),
            ], engine.eoolii.configured() or engine.home.configured(), 2, "camera_access"),
            item("home_assistant", "hogar conectado", ["/ha_status", "/ha", "/ha_entities"], [
                (r"\b(home\s+assistant|hogar|casa|luces?|focos?|switch|sensor|rutina)\b", 10),
            ], engine.home.configured(), 2, "home_control"),
            item("echo", "voz y cuerpo Alexa/Echo", ["/echo_status", "/echo", "/echo_body"], [
                (r"\b(alexa|echo|voz|habla|anuncia|bocina|pantalla)\b", 10),
            ], engine.echo.alexa_configured() or bool(SETTINGS.echo_ha_notify_service), 2, "device_control"),
            item("security", "auditoria defensiva", ["/security_audit", "/command_audit", "/safety"], [
                (r"\b(seguridad|audita|defensa|riesgo|vulnerabilidad|permiso|secreto|token)\b", 10),
            ], True, 2, "safe_text"),
            item("doctor", "doctor y diagnostico", ["/doctor", "/eva_doctor", "/architecture_doctor"], [
                (r"\b(doctor|diagnostica|revisa|fallo|error|bug|salud|estado|riesgo)\b", 9),
            ], True, 1, "safe_text"),
            item("repair", "reparacion segura", ["/repair", "/selftest", "/briefing_health"], [
                (r"\b(repara|arregla|corrige|limpia|restaura|autorreparacion|auto\s*reparacion)\b", 10),
            ], True, 2, "memory_write"),
            item("agent_sync", "sincronizacion de agentes", ["/agent_sync", "/agent_bridges", "/autonomy_boost"], [
                (r"\b(sincroniza|coordina|conecta|puentes|habilidades|funciones|autonomia|autonomia)\b", 9),
            ], True, 2, "safe_text"),
            item("agent_task", "colaboracion real de agentes", ["/orchestrator agentes", "/claw", "/ruflo", "/aider"], [
                (r"\b(usa|usar|ejecuta|realiza|haz|crea|resuelve|desarrolla|investiga|repara|coordina)\b.*\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b", 13),
                (r"\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b.*\b(tarea|objetivo|realiza|ejecuta|haz|crea|resuelve|desarrolla|investiga|repara)\b", 13),
            ], True, 3, "agentic_execution"),
        ]

    def _mesh_weight_for_node(self, node_id: str) -> float:
        rows = self.store.query("SELECT weight FROM mesh_nodes WHERE id=? LIMIT 1", [node_id])
        if not rows:
            return 0.0
        with contextlib.suppress(Exception):
            return float(rows[0]["weight"] or 0.0)
        return 0.0

    def cognitive_routes(self, engine: "EvaEngine", user_id: int, objective: str, limit: int = 8, persist: bool = True) -> List[Dict[str, Any]]:
        raw = clean_text(objective or "", 5000).strip()
        if not raw:
            return []
        low = normalize_for_search(raw)
        broad = bool(re.search(
            r"\b(todo|maxim[oa]|mejor\s+mente|mejorar\s+eva|refina|autonomia|autonoma|habilidades|funciones|"
            r"red(?:es)?\s+neuronal(?:es)?|malla|conexiones|autoaprendizaje|auto\s*aprendizaje|autoauditoria|auto\s*auditoria)\b",
            low,
        ))
        memory_hint_text = ""
        with contextlib.suppress(Exception):
            memory_hint_text = normalize_for_search("\n".join(engine.memory.search(raw, limit=3, user_id=user_id)))
        results: List[Dict[str, Any]] = []
        for ability in self.ability_catalog(engine):
            score = 0.0
            hits = 0
            for pattern, weight in ability["patterns"]:
                if re.search(pattern, low):
                    score += float(weight)
                    hits += 1
            route = str(ability["route"])
            if broad and route in {"memory", "fractal", "doctor", "repair", "agent_sync", "agent_task", "project_studio", "aider", "openclaw", "ruflo", "security"}:
                score += 6.0
            if route.replace("_", " ") in memory_hint_text or route in memory_hint_text:
                score += 2.0
            node_id = self._node_id("ability", route)
            score += min(5.0, self._mesh_weight_for_node(node_id) * 0.15)
            score += 2.0 if ability["ready"] else -4.0
            score -= max(0, int(ability["cost"]) - 1) * 0.35
            if score <= 0:
                continue
            item = dict(ability)
            item.update({"score": round(score, 2), "hits": hits, "node_id": node_id})
            results.append(item)
        if not results:
            for route in ("memory", "fractal", "doctor"):
                ability = next((item for item in self.ability_catalog(engine) if item["route"] == route), None)
                if ability:
                    item = dict(ability)
                    item.update({"score": 1.0, "hits": 0, "node_id": self._node_id("ability", route)})
                    results.append(item)
        results.sort(key=lambda item: (float(item["score"]), bool(item["ready"]), -int(item["cost"])), reverse=True)
        top = results[: max(1, int(limit))]
        if persist and SETTINGS.cognitive_mesh_enabled:
            intent = self.observe_node("intent", raw[:180], {"objective": raw, "broad": broad}, 1.0)
            core = self.observe_node("core", "EVA", {"version": APP_VERSION, "cognitive_mesh": True}, 2.0)
            for item in top:
                ability_id = self.observe_node(
                    "ability",
                    str(item["route"]),
                    {"label": item["label"], "tools": item["tools"], "ready": item["ready"], "risk": item["risk"]},
                    1.0 + min(2.0, float(item["score"]) / 10.0),
                )
                self.connect(core, ability_id, "habilidad", {"tools": item["tools"], "risk": item["risk"]}, 1.0)
                self.connect(intent, ability_id, "candidato", {"score": item["score"], "ready": item["ready"]}, max(0.2, float(item["score"]) / 5.0))
            self.observe("cognitive_routes", f"Objetivo ruteado por malla cognitiva: {raw[:220]}", {"routes": [item["route"] for item in top]})
        return top

    def cognitive_map(self, engine: "EvaEngine", user_id: int, objective: str = "") -> str:
        raw = clean_text(objective or "", 5000).strip()
        if raw:
            routes = self.cognitive_routes(engine, user_id, raw, limit=8, persist=True)
        else:
            routes = []
        pc_mode = "ligero/cauteloso"
        if SETTINGS.embeddings_enabled:
            pc_mode = "alto consumo: embeddings activos"
        elif SETTINGS.job_max_workers <= 2 and SETTINGS.answer_quality_passes <= 2:
            pc_mode = "ligero: SQLite + reglas + APIs primero"
        lines = [
            f"Mente cognitiva EVA {APP_VERSION}:",
            f"- Activa: {SETTINGS.cognitive_mesh_enabled and SETTINGS.mesh_enabled}",
            f"- Modo PC: {pc_mode}",
            f"- Modelos: Gemini={SETTINGS.gemini_model}; Groq={SETTINGS.groq_model}; local={SETTINGS.ollama_model}",
            f"- Autoevaluacion: {SETTINGS.answer_quality_passes} pasada(s) maximas; embeddings MemoryCore={'activos' if SETTINGS.embeddings_enabled else 'apagados para ahorrar PC'}",
            "- Politica: objetivo -> habilidades -> herramientas reales -> verificacion -> memoria.",
        ]
        if raw:
            lines.extend(["", f"Objetivo: {raw[:500]}", "Rutas neuronales ligeras candidatas:"])
            for idx, item in enumerate(routes, 1):
                ready = "OK" if item["ready"] else "PENDIENTE"
                lines.append(
                    f"{idx}. {item['route']} score={item['score']} {ready} costo={item['cost']} riesgo={item['risk']} -> {', '.join(item['tools'][:4])}"
                )
        lines.extend(["", self.status(), "", self.suggestions_list(8)])
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def learn_route_result(self, objective: str, route: str, ok: bool, detail: str = "") -> None:
        if not SETTINGS.cognitive_mesh_enabled:
            return
        raw = clean_text(objective or "", 1000)
        route = clean_text(route or "unknown", 80)
        intent = self.observe_node("intent", raw[:180] or "sin objetivo", {"objective": raw}, 0.6)
        ability = self.observe_node("ability", route, {"last_ok": bool(ok), "detail": clean_text(detail, 600)}, 1.2 if ok else 0.2)
        self.connect(intent, ability, "resultado_ok" if ok else "resultado_error", {"detail": clean_text(detail, 600)}, 1.2 if ok else 0.2)
        self.store.event("cognitive.route_result", {"route": route, "ok": bool(ok), "objective": raw[:220]})

    def self_audit(self, engine: "EvaEngine", persist: bool = True) -> str:
        counts: Dict[str, int] = {}
        for table in ("messages", "memories", "events", "errors", "skills", "jobs", "mesh_nodes", "mesh_edges", "mesh_observations", "mesh_suggestions", "action_workflows"):
            with contextlib.suppress(Exception):
                counts[table] = int(self.store.query(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"])
        error_summary = engine.error_summary(hours=6)
        open_jobs = counts.get("jobs", 0)
        with contextlib.suppress(Exception):
            open_jobs = int(self.store.query("SELECT COUNT(*) AS n FROM jobs WHERE status NOT IN ('done','failed','cancelled')")[0]["n"])
        open_workflows = 0
        with contextlib.suppress(Exception):
            open_workflows = int(self.store.query("SELECT COUNT(*) AS n FROM action_workflows WHERE status IN ('planning','running')")[0]["n"])
        open_suggestions = 0
        with contextlib.suppress(Exception):
            open_suggestions = int(self.store.query("SELECT COUNT(*) AS n FROM mesh_suggestions WHERE status='open'")[0]["n"])
        issues: List[str] = []
        recommendations: List[Tuple[int, str, str, str]] = []
        if int(error_summary["actionable"]):
            issues.append(f"{error_summary['actionable']} errores accionables recientes")
            recommendations.append((3, "Revisar errores accionables", "Ejecutar /briefing_health 6 y /doctor antes de cambios amplios.", "cognitive_audit"))
        if open_jobs > max(6, SETTINGS.job_max_workers * 4):
            issues.append(f"cola de jobs alta: {open_jobs}")
            recommendations.append((2, "Desahogar cola de jobs", "Usar /jobs y cancelar o esperar trabajos antes de lanzar mas tareas pesadas.", "cognitive_audit"))
        if open_workflows:
            issues.append(f"Action Work pendiente/running: {open_workflows}")
            recommendations.append((2, "Reparar Action Work stale", "Ejecutar /repair si quedaron workflows running por timeout o reinicio.", "cognitive_audit"))
        if SETTINGS.job_max_workers > 2:
            issues.append("job_max_workers mayor a 2 para PC modesta")
            recommendations.append((2, "Bajar paralelismo", "Mantener EVA_JOB_MAX_WORKERS<=2 en esta PC.", "cognitive_audit"))
        if SETTINGS.embeddings_enabled:
            recommendations.append((1, "Embeddings activos", "Si la PC se siente lenta, dejar EVA_EMBEDDINGS_ENABLED=false y usar memoria semantica/fuzzy.", "cognitive_audit"))
        retired = [model for model in SETTINGS.gemini_models if re.search(r"gemini-(1\.5|2\.0)", model)]
        if retired:
            issues.append("modelos Gemini retirados en fallbacks: " + ", ".join(retired))
            recommendations.append((3, "Actualizar fallbacks Gemini", "Eliminar Gemini 1.5/2.0 del .env persistente.", "cognitive_audit"))
        if counts.get("mesh_nodes", 0) == 0:
            recommendations.append((1, "Inicializar malla", "Ejecutar /mesh_scan o /mind objetivo para sembrar conexiones.", "cognitive_audit"))
        if not SETTINGS.cognitive_mesh_enabled:
            issues.append("malla cognitiva apagada")
        if persist:
            for priority, title, detail, source in recommendations:
                self._add_suggestion(priority, title, detail, source)
            self.store.set_kv("last_cognitive_self_audit", str(time.time()))
            self.store.event("cognitive.self_audit", {"issues": issues, "recommendations": len(recommendations)})
        lines = [
            f"Autoauditoria cognitiva EVA {APP_VERSION}:",
            time_context_text(),
            f"- Malla cognitiva: {'activa' if SETTINGS.cognitive_mesh_enabled else 'apagada'}",
            f"- Perfil PC: jobs={SETTINGS.job_max_workers}, embeddings={'on' if SETTINGS.embeddings_enabled else 'off'}, calidad={SETTINGS.answer_quality_passes}",
            f"- Errores 6h: total={error_summary['recent']} accionables={error_summary['actionable']} transitorios={error_summary['transient']}",
            f"- Jobs abiertos: {open_jobs}",
            f"- Action Work abiertos/running: {open_workflows}",
            f"- Sugerencias abiertas: {open_suggestions}",
            f"- Mesh: nodos={counts.get('mesh_nodes', 0)} conexiones={counts.get('mesh_edges', 0)} observaciones={counts.get('mesh_observations', 0)}",
            "Riesgos:",
            "- " + "; ".join(issues) if issues else "- Sin riesgos cognitivos inmediatos.",
            "Recomendaciones:",
        ]
        if recommendations:
            for priority, title, detail, _source in sorted(recommendations, reverse=True):
                lines.append(f"- P{priority} {title}: {detail}")
        else:
            lines.append("- Mantener modo ligero: APIs primero, Ollama respaldo, embeddings apagados salvo necesidad.")
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def scan(self, engine: "EvaEngine", live: bool = False) -> str:
        eva = self.observe_node("core", "EVA", {"version": APP_VERSION, "mode": STORE.get_kv("mode", SETTINGS.mode)}, 2.0)
        pc_status = engine.computer.pc_status()
        pc = self.observe_node("pc", "Windows PC", {"status": pc_status}, 2.0)
        self.connect(eva, pc, "controla", {"tools": ["/screenshot", "/pc_click", "/pc_type", "/pc_run"]}, 2.0)

        connectivity = engine.connectivity.status()
        net = self.observe_node("bridge", "Windows Connectivity", {"status": connectivity}, 1.5)
        self.connect(eva, net, "usa_puente", {"tools": ["/wifi_scan", "/wifi_connect", "/bluetooth_settings", "/phone_link"]}, 1.5)

        camera_status = engine.eoolii.device_status() if live and engine.eoolii.configured() else engine.eoolii.status(live=False)
        cam = self.observe_node("camera", "Eoolii Closeli", {"status": camera_status}, 1.8)
        self.connect(eva, cam, "observa", {"tools": ["/closeli_status", "/camara"]}, 1.8)

        echo_status = engine.echo.status()
        echo = self.observe_node("body", "Alexa Body", {"status": echo_status}, 1.8)
        self.connect(eva, echo, "habla_por", {"tools": ["/echo_auth", "/echo_body", "/echo habla"]}, 1.8)

        home_status = engine.home.status(live=False)
        home = self.observe_node("bridge", "Home Assistant", {"status": home_status}, 1.2)
        self.connect(eva, home, "automatiza_hogar", {"tools": ["/ha", "/ha_entities", "/ha_camera"]}, 1.2)

        aider = self.observe_node("agent", "Aider", {"status": engine.aider.status(live=False)}, 1.0)
        ruflo = self.observe_node("swarm", "Ruflo", {"status": engine.ruflo.status()}, 1.0)
        self.connect(eva, aider, "programa_con", {"tools": ["/aider", "/code_agent"]}, 1.0)
        self.connect(eva, ruflo, "orquesta_con", {"tools": ["/ruflo", "/swarm", "/hive"]}, 1.0)

        skills_count = int(self.store.query("SELECT COUNT(*) AS n FROM skills")[0]["n"])
        memories_count = int(self.store.query("SELECT COUNT(*) AS n FROM memories")[0]["n"])
        memory = self.observe_node("memory", "Memoria semantica hibrida", {"skills": skills_count, "memories": memories_count}, 1.0)
        self.connect(eva, memory, "aprende_de", {"search": "hybrid_semantic"}, 1.0)

        summary = "\n".join([
            "Mesh EVA actualizado:",
            "- PC: operador local conectado",
            "- Conectividad: WiFi/Bluetooth/Phone Link observados",
            "- Camara: " + ("configurada" if engine.eoolii.configured() else "pendiente"),
            "- Alexa Body: " + ("listo para voz" if engine.echo.ready_for_voice() else "requiere autorizacion/HA notify"),
            "- Home Assistant: " + ("configurado" if engine.home.configured() else "pendiente"),
            f"- Habilidades: {skills_count}; memorias: {memories_count}",
        ])
        self.observe("mesh_scan", summary, {
            "pc": pc_status[:1200],
            "connectivity": connectivity[:1800],
            "camera": camera_status[:1200],
            "echo": echo_status[:1200],
            "home": home_status[:1200],
        })
        self.store.event("mesh.scan", {"live": live, "version": APP_VERSION})
        return summary + "\n\n" + self.suggest(engine, persist=True, notify=False)

    def _add_suggestion(self, priority: int, title: str, detail: str, source: str) -> None:
        existing = self.store.query(
            "SELECT id FROM mesh_suggestions WHERE status='open' AND title=? ORDER BY id DESC LIMIT 1",
            [title],
        )
        if existing:
            self.store.execute(
                "UPDATE mesh_suggestions SET ts=?, priority=?, detail=?, source=? WHERE id=?",
                [utc_now(), int(priority), clean_text(detail, 4000), source, int(existing[0]["id"])],
            )
            return
        self.store.execute(
            "INSERT INTO mesh_suggestions(ts,status,priority,title,detail,source) VALUES(?,?,?,?,?,?)",
            [utc_now(), "open", int(priority), clean_text(title, 300), clean_text(detail, 4000), source],
        )

    def suggest(self, engine: "EvaEngine", persist: bool = True, notify: bool = False) -> str:
        suggestions: List[Tuple[int, str, str, str]] = []
        if engine.eoolii.configured():
            suggestions.append((2, "Camara disponible como ojos de EVA", "Puedo usar /closeli_status y /camara para revisar estado/live temporal cuando lo pidas o en un ciclo proactivo autorizado.", "camera"))
        else:
            suggestions.append((2, "Camara Eoolii pendiente", "Faltan skills/tokens de Eoolii/Closeli para usarla como ojos reales.", "camera"))
        if engine.echo.body_enabled() and not engine.echo.ready_for_voice():
            suggestions.append((3, "Autorizar Alexa Body", "El cuerpo por Alexa esta activo pero falta cookie Alexa o Home Assistant notify. Usa /echo_auth start o configura Home Assistant notify.", "echo"))
        else:
            with contextlib.suppress(Exception):
                self.store.execute("UPDATE mesh_suggestions SET status='resolved' WHERE source='echo' AND title IN ('Autorizar Echo Show/Alexa','Autorizar Alexa Body')")
        if not engine.home.configured():
            suggestions.append((2, "Home Assistant como puente central", "Home Assistant aun no tiene token. Al configurarlo, EVA podra controlar camaras, luces, switches y media_player con permisos definidos.", "home_assistant"))
        else:
            with contextlib.suppress(Exception):
                self.store.execute("UPDATE mesh_suggestions SET status='resolved' WHERE source='home_assistant' AND title='Home Assistant como puente central'")
        with contextlib.suppress(Exception):
            conn = engine.connectivity.status()
            if "iPhone" in conn or "telefono" in normalize_for_search(conn):
                suggestions.append((2, "Telefono detectado como puente", "Windows ve dispositivos tipo iPhone/Bluetooth. Puedo abrir /phone_link o /bluetooth_settings para usar el celular vinculado con autorizacion.", "connectivity"))
        error_summary = engine.error_summary(hours=6)
        actionable = int(error_summary["actionable"])
        transient = int(error_summary["transient"])
        if actionable:
            suggestions.append((2, "Errores accionables", f"Hay {actionable} errores recientes no transitorios. Conviene ejecutar /doctor y luego /repair si el diagnostico lo recomienda.", "maintenance"))
        elif transient:
            with contextlib.suppress(Exception):
                self.store.execute("UPDATE mesh_suggestions SET status='resolved' WHERE source='maintenance' AND title IN ('Errores acumulados','Errores accionables')")
        open_tasks = int(self.store.query("SELECT COUNT(*) AS n FROM tasks WHERE status='open'")[0]["n"])
        if open_tasks:
            suggestions.append((1, "Tareas abiertas", f"Hay {open_tasks} tareas abiertas. Puedo preparar prioridades con /daily.", "tasks"))

        if persist:
            for priority, title, detail, source in suggestions:
                self._add_suggestion(priority, title, detail, source)
        if not suggestions:
            return "Sugerencias mesh: sistema estable, sin accion nueva."
        lines = ["Sugerencias mesh/proactivas:"]
        for priority, title, detail, _source in sorted(suggestions, reverse=True):
            lines.append(f"- P{priority} {title}: {detail}")
        if notify:
            self.store.event("mesh.suggest_notify", {"count": len(suggestions)})
        return "\n".join(lines)

    def status(self) -> str:
        nodes = int(self.store.query("SELECT COUNT(*) AS n FROM mesh_nodes")[0]["n"])
        edges = int(self.store.query("SELECT COUNT(*) AS n FROM mesh_edges")[0]["n"])
        observations = int(self.store.query("SELECT COUNT(*) AS n FROM mesh_observations")[0]["n"])
        open_suggestions = int(self.store.query("SELECT COUNT(*) AS n FROM mesh_suggestions WHERE status='open'")[0]["n"])
        rows = self.store.query(
            "SELECT kind,label,seen_count,weight,last_seen FROM mesh_nodes ORDER BY weight DESC,last_seen DESC LIMIT 12"
        )
        lines = [
            "Mesh adaptativo EVA:",
            f"- Activo: {SETTINGS.mesh_enabled}",
            f"- Nodos: {nodes}",
            f"- Conexiones: {edges}",
            f"- Observaciones: {observations}",
            f"- Sugerencias abiertas: {open_suggestions}",
            f"- Proactividad mesh: {STORE.get_kv('proactive_sense_enabled', 'true' if SETTINGS.mesh_enabled else 'false')}",
            "Nodos principales:",
        ]
        for row in rows:
            lines.append(f"- {row['kind']}:{row['label']} | visto={row['seen_count']} | peso={float(row['weight']):.2f} | {row['last_seen']}")
        return "\n".join(lines)

    def suggestions_list(self, limit: int = 10) -> str:
        rows = self.store.query(
            "SELECT id,ts,priority,title,detail,source FROM mesh_suggestions WHERE status='open' ORDER BY priority DESC,id DESC LIMIT ?",
            [int(limit)],
        )
        if not rows:
            return "Sin sugerencias mesh abiertas."
        lines = ["Sugerencias mesh abiertas:"]
        for row in rows:
            lines.append(f"#{row['id']} P{row['priority']} {row['title']} ({row['source']})\n{clean_text(row['detail'], 500)}")
        return "\n\n".join(lines)


class AutonomyGovernor:
    """Safe autonomy policy: observe, suggest, execute safe checks, prepare risky work."""

    SAFE_ACTIONS = {"safe_text", "memory_write", "file_read"}
    OBSERVE_ROUTES = {"memory", "fractal", "doctor", "security", "agent_sync"}
    PREPARE_ONLY_ACTIONS = {"camera_access", "home_control", "device_control", "pc_control", "agentic_execution", "code_execution"}

    def __init__(self, store: Store):
        self.store = store

    def enabled(self) -> bool:
        return bool(SETTINGS.autonomy_governor_enabled)

    @staticmethod
    def _is_on(value: str) -> bool:
        return str(value or "").strip().lower() in {"1", "true", "yes", "on", "si", "s\u00ed", "activo"}

    def mode(self) -> str:
        if not self.enabled():
            return "off"
        if SETTINGS.autonomy_execute_safe:
            return "observe+suggest+safe_execute"
        return "observe+suggest"

    def action_level(self, action_type: str, objective: str = "") -> str:
        action = clean_text(action_type or "safe_text", 80)
        low = normalize_for_search(objective)
        if re.search(r"\b(solo\s+observa|solo\s+analiza|sin\s+ejecutar|sin\s+modificar|no\s+ejecutes)\b", low):
            return "observe_only"
        if action in self.SAFE_ACTIONS:
            return "execute_safe" if SETTINGS.autonomy_execute_safe else "suggest"
        if action in self.PREPARE_ONLY_ACTIONS:
            return "prepare_or_confirm"
        return "confirm_required"

    def plan(self, engine: "EvaEngine", user_id: int, objective: str = "") -> Dict[str, Any]:
        raw = clean_text(objective or "", 4000).strip()
        action_type = engine.safety_gate.classify_action(raw) if raw else "safe_text"
        requires_confirmation = engine.safety_gate.requires_confirmation(action_type) if raw else False
        candidates = engine.orchestration_candidates(user_id, raw or "mejorar autonomia segura de EVA")
        routes = [str(item.get("route", "")) for item in candidates[:5]]
        mesh_routes = engine.mesh.cognitive_routes(engine, user_id, raw or "autonomia segura", limit=5, persist=bool(raw))
        level = "observe_only"
        if raw:
            level = self.action_level(action_type, raw)
            if requires_confirmation:
                level = "confirm_required"
        safe_now = [
            "self_audit",
            "mesh_scan",
            "mesh_suggestions",
        ]
        if any(route in {"agent_task", "agent_sync", "openclaw", "ruflo", "aider"} for route in routes):
            safe_now.append("agent_sync")
        if re.search(r"\b(doctor|fallo|error|repara|salud|diagnostica)\b", normalize_for_search(raw)):
            safe_now.append("briefing_health")
        return {
            "objective": raw,
            "action_type": action_type,
            "requires_confirmation": bool(requires_confirmation),
            "level": level,
            "safety": {
                "action_type": action_type,
                "requires_confirmation": bool(requires_confirmation),
                "level": level,
            },
            "routes": routes,
            "mesh_routes": [str(item.get("route", "")) for item in mesh_routes],
            "safe_now": safe_now,
            "prepare_only": [route for route in routes if route not in self.OBSERVE_ROUTES],
        }

    def plan_text(self, engine: "EvaEngine", user_id: int, objective: str = "") -> str:
        data = self.plan(engine, user_id, objective)
        lines = [
            f"Autonomy Governor EVA {APP_VERSION}:",
            f"- Estado: {self.mode()}",
            f"- Objetivo: {data['objective'] or 'monitoreo general'}",
            f"- Accion clasificada: {data['action_type']}",
            f"- Nivel: {data['level']}",
            f"- Confirmacion requerida: {data['requires_confirmation']}",
            "- Politica: observar -> sugerir -> ejecutar solo seguro -> preparar/confirmar lo sensible.",
            "Rutas candidatas:",
        ]
        for route in data["routes"]:
            lines.append(f"- {route}")
        lines.append("Acciones seguras que EVA puede hacer ahora:")
        for action in data["safe_now"]:
            lines.append(f"- {action}")
        if data["prepare_only"]:
            lines.append("Rutas que quedan en preparar/confirmar:")
            for route in data["prepare_only"]:
                lines.append(f"- {route}")
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def opportunities(self, engine: "EvaEngine", limit: Optional[int] = None) -> List[Dict[str, Any]]:
        max_items = max(1, int(limit or SETTINGS.autonomy_max_opportunities))
        items: List[Dict[str, Any]] = []

        def add(priority: int, title: str, detail: str, command: str, source: str, level: str = "suggest") -> None:
            if not any(item["title"] == title for item in items):
                items.append({
                    "priority": int(priority),
                    "title": clean_text(title, 160),
                    "detail": clean_text(detail, 700),
                    "command": clean_text(command, 200),
                    "source": clean_text(source, 80),
                    "level": clean_text(level, 80),
                })

        with contextlib.suppress(Exception):
            summary = engine.error_summary(hours=6)
            actionable = int(summary.get("actionable", 0))
            transient = int(summary.get("transient", 0))
            if actionable:
                add(3, "Errores accionables recientes", f"Hay {actionable} errores no transitorios en 6h. EVA debe diagnosticar antes de ampliar autonomia.", "/briefing_health 6 | /doctor", "maintenance", "execute_safe")
            elif transient:
                add(1, "Errores transitorios vigilados", f"Hay {transient} errores transitorios; no bloquean, pero conviene observar tendencia.", "/briefing_health 6", "maintenance", "observe")

        with contextlib.suppress(Exception):
            running = int(self.store.query("SELECT COUNT(*) AS n FROM action_workflows WHERE status IN ('planning','running')")[0]["n"])
            waiting = int(self.store.query("SELECT COUNT(*) AS n FROM action_workflows WHERE status='waiting_confirmation'")[0]["n"])
            if running:
                add(2, "Workflows en ejecucion o stale", f"Hay {running} Action Work en planning/running; si son antiguos, /repair los marca sin reejecutar.", "/repair", "action_work", "execute_safe")
            if waiting:
                add(2, "Confirmaciones pendientes", f"Hay {waiting} workflows esperando decision de Manuel.", "/work_status", "action_work", "suggest")

        with contextlib.suppress(Exception):
            open_jobs = int(self.store.query("SELECT COUNT(*) AS n FROM jobs WHERE status NOT IN ('done','failed','cancelled')")[0]["n"])
            if open_jobs > max(4, SETTINGS.job_max_workers * 3):
                add(2, "Cola de jobs alta", f"Hay {open_jobs} jobs abiertos; conviene esperar o cancelar antes de tareas pesadas.", "/jobs", "jobs", "suggest")

        if not engine.eoolii.configured() and not engine.home.configured():
            add(2, "Ojos de EVA incompletos", "No hay camara real lista por Closeli/Home Assistant; esto limita proactividad de seguridad.", "/closeli_status | /ha_status live", "camera", "suggest")
        elif engine.eoolii.configured():
            watch = "activa" if engine.eoolii.watch_enabled() else "apagada"
            add(1, "Camara disponible para vigilancia", f"Closeli esta configurado y la vigilancia esta {watch}.", "/camera_watch status", "camera", "observe")

        if not engine.home.configured():
            add(1, "Home Assistant pendiente", "Con Home Assistant EVA podria conectar sensores y actuadores del hogar con permisos claros.", "/ha_token_help", "home_assistant", "suggest")

        if not engine.echo.ready_for_voice():
            add(1, "Voz proactiva pendiente", "Alexa/Echo no esta listo para avisos de voz; mantener Telegram como canal principal.", "/echo_status", "echo", "suggest")

        with contextlib.suppress(Exception):
            suggestions = self.store.query(
                "SELECT priority,title,detail,source FROM mesh_suggestions WHERE status='open' ORDER BY priority DESC,id DESC LIMIT 3"
            )
            for row in suggestions:
                add(int(row["priority"]), str(row["title"]), str(row["detail"]), "/mesh_suggest", str(row["source"]), "suggest")

        items.sort(key=lambda item: (int(item["priority"]), item["title"]), reverse=True)
        return items[:max_items]

    def status_text(self, engine: "EvaEngine", user_id: int = 0, objective: str = "") -> str:
        plan = self.plan(engine, user_id, objective)
        ops = self.opportunities(engine)
        lines = [
            f"Autonomia EVA {APP_VERSION}:",
            f"- Governor: {'activo' if self.enabled() else 'apagado'}",
            f"- Modo: {self.mode()}",
            f"- Ejecutar seguro: {SETTINGS.autonomy_execute_safe}",
            f"- Preparar workflows: {SETTINGS.autonomy_prepare_workflows}",
            f"- Ciclo autonomo: {engine.autonomous_cycle.status() if engine.autonomous_cycle is not None else 'no cargado'}",
            f"- Ultimo ciclo governor: {self.store.get_kv('autonomy_governor_last', 'sin registro')}",
            "",
            "Plan de autonomia:",
            clean_text(self.plan_text(engine, user_id, objective), 1800),
            "",
            "Oportunidades detectadas:",
        ]
        if not ops:
            lines.append("- Sin oportunidades nuevas.")
        for item in ops:
            lines.append(f"- P{item['priority']} {item['title']} [{item['level']}]: {item['detail']} -> {item['command']}")
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def run_safe(self, engine: "EvaEngine", user_id: int, objective: str = "") -> str:
        if not self.enabled():
            return "Autonomy Governor esta apagado por EVA_AUTONOMY_GOVERNOR_ENABLED=false."
        data = self.plan(engine, user_id, objective)
        outputs: List[str] = [
            f"Autonomy Governor run EVA {APP_VERSION}:",
            f"- Nivel: {data['level']}",
            f"- Objetivo: {data['objective'] or 'ciclo seguro general'}",
        ]
        if data["level"] in {"confirm_required", "prepare_or_confirm"}:
            outputs.append("No ejecute acciones sensibles. Queda como plan preparado:")
            outputs.append(self.plan_text(engine, user_id, objective))
            if SETTINGS.autonomy_prepare_workflows and objective:
                outputs.append("Siguiente paso seguro: /work " + clean_text(objective, 400))
            self.store.event("autonomy.run_blocked", {"level": data["level"], "objective": data["objective"][:300]})
            return clean_text("\n".join(outputs), SETTINGS.max_answer_chars)

        outputs.append("Ejecutando solo observacion/verificacion segura:")
        with contextlib.suppress(Exception):
            outputs.append("SELF_AUDIT:\n" + clean_text(engine.self_audit(), 1600))
        with contextlib.suppress(Exception):
            outputs.append("MESH_SCAN:\n" + clean_text(engine.mesh.scan(engine, live=False), 1800))
        if "agent_sync" in data["safe_now"]:
            with contextlib.suppress(Exception):
                outputs.append("AGENT_SYNC:\n" + clean_text(engine.agent_sync(""), 1800))
        if "briefing_health" in data["safe_now"]:
            with contextlib.suppress(Exception):
                outputs.append("BRIEFING_HEALTH:\n" + clean_text(engine.regression_sentinel.briefing_health(6, APP_STARTED_AT), 1600))
        ops = self.opportunities(engine)
        for item in ops:
            with contextlib.suppress(Exception):
                engine.mesh._add_suggestion(int(item["priority"]), str(item["title"]), str(item["detail"]), str(item["source"]))
        self.store.set_kv("autonomy_governor_last", local_now_text())
        self.store.event("autonomy.run_safe", {"objective": data["objective"][:300], "opportunities": len(ops)})
        engine.memory.save("Autonomy Governor", clean_text("\n".join(outputs), 3000), user_id, ["autonomy", "governor", "safe_run"])
        return clean_text("\n\n".join(outputs), SETTINGS.max_answer_chars)

    def maintenance(self, engine: "EvaEngine") -> None:
        if not self.enabled():
            return
        last = float(self.store.get_kv("autonomy_governor_tick", "0") or "0")
        interval = max(300, int(SETTINGS.mesh_interval_minutes) * 60)
        if time.time() - last < interval:
            return
        self.store.set_kv("autonomy_governor_tick", str(time.time()))
        ops = self.opportunities(engine)
        for item in ops:
            with contextlib.suppress(Exception):
                engine.mesh._add_suggestion(int(item["priority"]), str(item["title"]), str(item["detail"]), str(item["source"]))
        signature = sha_text(json.dumps(ops, ensure_ascii=False, sort_keys=True))
        previous = self.store.get_kv("autonomy_governor_signature", "")
        if SETTINGS.mesh_notify_enabled and signature != previous and any(int(item["priority"]) >= 3 for item in ops):
            self.store.set_kv("autonomy_governor_signature", signature)
            engine.notify_owner("EVA Autonomy Governor\n\n" + clean_text(self.status_text(engine, owner_id() or 0), 3200))
        self.store.set_kv("autonomy_governor_last", local_now_text())
        self.store.event("autonomy.governor", {"opportunities": len(ops), "notified": signature != previous})


class RufloBridge:
    def __init__(self, store: Store, home: Path):
        self.store = store
        self.home = home
        self.workspace = SETTINGS.ruflo_workspace
        self.workspace.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(Exception):
            self._apply_resource_profile()

    def _node_exe(self) -> Optional[Path]:
        candidates = [
            SETTINGS.ruflo_node_exe,
            shutil.which("node") or "",
            r"C:\Program Files\nodejs\node.exe",
        ]
        for candidate in candidates:
            if not candidate:
                continue
            path = Path(candidate)
            if path.exists():
                return path
        return None

    def _cli_js(self) -> Optional[Path]:
        candidates = [
            SETTINGS.ruflo_cli_js,
            str(Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "ruflo" / "bin" / "ruflo.js"),
        ]
        for candidate in candidates:
            if not candidate:
                continue
            path = Path(candidate)
            if path.exists():
                return path
        return None

    def _cli_command(self) -> Optional[List[str]]:
        candidates = command_path_candidates("ruflo")
        return [candidates[0]] if candidates else None

    def available(self) -> bool:
        return bool(SETTINGS.ruflo_enabled and ((self._node_exe() and self._cli_js()) or self._cli_command()))

    def _daemon_workers(self) -> List[str]:
        workers = [clean_text(item, 40) for item in SETTINGS.ruflo_daemon_workers.split(",") if clean_text(item, 40)]
        return workers or ["map", "audit", "optimize"]

    def _daemon_start_args(self) -> List[str]:
        return [
            "daemon",
            "start",
            "--workers",
            ",".join(self._daemon_workers()),
            "--max-cpu-load",
            f"{float(SETTINGS.ruflo_max_cpu_load):.1f}",
            "--min-free-memory",
            str(max(5, min(80, int(SETTINGS.ruflo_min_free_memory_percent)))),
        ]

    def _ruflo_env(self) -> Dict[str, str]:
        env = os.environ.copy()
        if SETTINGS.low_ram_mode:
            env.setdefault("NODE_OPTIONS", f"--max-old-space-size={max(192, int(SETTINGS.ruflo_node_old_space_mb))}")
        env["EVA_LOW_RAM_MODE"] = "1" if SETTINGS.low_ram_mode else "0"
        return env

    def _apply_resource_profile(self) -> None:
        if not SETTINGS.low_ram_mode:
            return
        notes: List[str] = []
        config_path = self.workspace / ".claude-flow" / "config.yaml"
        if config_path.exists():
            text = config_path.read_text(encoding="utf-8", errors="replace")
            new_text = text
            new_text = re.sub(r"(?m)^(\s*maxAgents:\s*)\d+\s*$", rf"\g<1>{max(1, int(SETTINGS.ruflo_max_agents))}", new_text)
            new_text = re.sub(r"(?m)^(\s*autoScale:\s*)\w+\s*$", r"\g<1>false", new_text)
            new_text = re.sub(r"(?m)^(\s*cacheSize:\s*)\d+\s*$", rf"\g<1>{max(10, int(SETTINGS.ruflo_cache_size))}", new_text)
            if new_text != text:
                config_path.write_text(new_text, encoding="utf-8")
                notes.append("config.yaml")
        settings_path = self.workspace / ".claude" / "settings.json"
        if settings_path.exists():
            try:
                data = json.loads(settings_path.read_text(encoding="utf-8"))
                flow = data.setdefault("claudeFlow", {})
                flow.setdefault("swarm", {})["maxAgents"] = max(1, int(SETTINGS.ruflo_max_agents))
                daemon = flow.setdefault("daemon", {})
                daemon["workers"] = self._daemon_workers()
                schedules = daemon.setdefault("schedules", {})
                schedules.setdefault("audit", {})["interval"] = "6h"
                schedules.setdefault("optimize", {})["interval"] = "4h"
                settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                notes.append("settings.json")
            except Exception as exc:
                self.store.error("ruflo.low_ram_profile", exc)
        if notes:
            self.store.event("ruflo.low_ram_profile", {
                "files": notes,
                "workers": self._daemon_workers(),
                "max_agents": SETTINGS.ruflo_max_agents,
                "min_free_memory": SETTINGS.ruflo_min_free_memory_percent,
            })

    def _run_cli(self, args: List[str], timeout: Optional[int] = None) -> Tuple[int, str]:
        node = self._node_exe()
        cli = self._cli_js()
        cmd = [str(node), str(cli)] if node and cli else self._cli_command()
        if not cmd:
            return 127, "Ruflo CLI no disponible. Instala con: npm install -g ruflo@latest"
        proc = subprocess.run(
            [*cmd, *args],
            cwd=str(self.workspace),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout or SETTINGS.ruflo_timeout,
            creationflags=WINDOWS_NO_WINDOW,
            env=self._ruflo_env(),
        )
        return proc.returncode, redact_secrets(proc.stdout or "")

    @staticmethod
    def _extract_daemon_pid(text: str) -> Optional[int]:
        match = re.search(r"\b(?:daemon\s+)?pid\s*[:=]\s*(\d+)\b", text or "", flags=re.IGNORECASE)
        if not match:
            return None
        with contextlib.suppress(Exception):
            return int(match.group(1))
        return None

    @staticmethod
    def _pid_matches_ruflo(pid: int) -> Tuple[bool, str]:
        try:
            import psutil  # type: ignore

            proc = psutil.Process(int(pid))
            name = proc.name() or ""
            cmdline = " ".join(proc.cmdline() or [])
            blob = normalize_for_search(f"{name} {cmdline}")
            ok = any(marker in blob for marker in ("ruflo", "claude-flow", "ruv-swarm", "ruv_swarm"))
            preview = clean_text(f"{name} {cmdline}", 500)
            return ok, preview or "proceso sin command line"
        except Exception as exc:
            return False, f"PID no verificable: {type(exc).__name__}"

    def _daemon_pid_note(self, output: str) -> str:
        pid = self._extract_daemon_pid(output)
        if not pid:
            return ""
        ok, detail = self._pid_matches_ruflo(pid)
        if ok:
            return f"- Daemon PID verificado: {pid} ({detail})"
        self.store.event("ruflo.daemon.stale_pid", {"pid": pid, "detail": clean_text(detail, 300)})
        return f"- Daemon PID reportado no coincide con Ruflo: {pid} ({detail}). Estado CLI posiblemente stale."

    def _daemon_needs_resource_restart(self, output: str) -> bool:
        if not SETTINGS.low_ram_mode:
            return False
        text = output or ""
        low_text = normalize_for_search(text)
        if "stopped" in low_text or "running" not in low_text:
            return False
        workers = re.search(r"Workers Enabled:\s*(\d+)", text, flags=re.IGNORECASE)
        min_free = re.search(r"Min Free Memory:\s*(\d+)%", text, flags=re.IGNORECASE)
        if workers and int(workers.group(1)) > len(self._daemon_workers()):
            return True
        if min_free and int(min_free.group(1)) < int(SETTINGS.ruflo_min_free_memory_percent):
            return True
        return False

    def stop_daemon(self, reason: str = "manual") -> str:
        if not self.available():
            return "Ruflo no disponible."
        code, out = self._run_cli(["daemon", "stop"], timeout=60)
        self.store.event("ruflo.daemon.stop", {"reason": clean_text(reason, 80), "code": code, "output": clean_text(out, 500)})
        return clean_text(f"Ruflo daemon stop ({reason}): code={code}\n{out}", 1200)

    def ensure_initialized(self) -> str:
        if not self.available():
            return "Ruflo no disponible."
        code, out = self._run_cli(["init", "check"], timeout=30)
        if code == 0 and "initialized" in out.lower():
            return "Ruflo workspace inicializado."
        code, out = self._run_cli(["init", "--minimal", "--skip-claude", "--no-global"], timeout=120)
        return clean_text(out, 3000) if code == 0 else clean_text(f"Ruflo init fallo ({code}):\n{out}", 4000)

    def ensure_daemon_running(self) -> str:
        if not self.available():
            return "Ruflo no disponible."
        self._apply_resource_profile()
        code, out = self._run_cli(["daemon", "status"], timeout=45)
        low = normalize_for_search(out)
        if code == 0 and "stopped" not in low and ("running" in low or "status" in low):
            pid = self._extract_daemon_pid(out)
            if pid:
                ok, detail = self._pid_matches_ruflo(pid)
                if ok:
                    if self._daemon_needs_resource_restart(out):
                        self.store.event("ruflo.daemon.resource_restart", {
                            "pid": pid,
                            "workers": self._daemon_workers(),
                            "min_free_memory": SETTINGS.ruflo_min_free_memory_percent,
                        })
                        stop_code, stop_out = self._run_cli(["daemon", "stop"], timeout=60)
                        self.store.event("ruflo.daemon.stop_resource_profile", {"pid": pid, "stop_code": stop_code, "output": clean_text(stop_out, 500)})
                    else:
                        return "Ruflo daemon ya estaba activo.\n" + self._daemon_pid_note(out)
                else:
                    self.store.event("ruflo.daemon.stale_pid", {"pid": pid, "detail": clean_text(detail, 300), "action": "restart_attempt"})
                    stop_code, stop_out = self._run_cli(["daemon", "stop"], timeout=60)
                    self.store.event("ruflo.daemon.stop_stale", {"pid": pid, "stop_code": stop_code, "output": clean_text(stop_out, 500)})
            elif not self._daemon_needs_resource_restart(out):
                return "Ruflo daemon ya estaba activo."
            else:
                self.store.event("ruflo.daemon.resource_restart", {"pid": None, "workers": self._daemon_workers()})
                self._run_cli(["daemon", "stop"], timeout=60)
        start_code, start_out = self._run_cli(self._daemon_start_args(), timeout=90)
        verify_code, verify_out = self._run_cli(["daemon", "status"], timeout=45)
        self.store.event("ruflo.daemon.ensure", {"start_code": start_code, "verify_code": verify_code})
        if start_code == 0 and verify_code == 0:
            note = self._daemon_pid_note(verify_out)
            if "no coincide" in note:
                return clean_text(f"Ruflo daemon reporta estado inconsistente. start={start_code}, verify={verify_code}\n{verify_out}\n{note}", 2200)
            return "Ruflo daemon iniciado/verificado.\n" + clean_text(verify_out, 1800)
        return clean_text(f"Ruflo daemon no quedo activo. start={start_code}, verify={verify_code}\n{start_out}\n{verify_out}", 2200)

    def status(self) -> str:
        if not SETTINGS.ruflo_enabled:
            return "Ruflo Bridge desactivado por EVA_RUFLO_ENABLED=false."
        node = self._node_exe()
        cli = self._cli_js()
        lines = [
            "Ruflo Bridge EVA:",
            f"- Workspace: {self.workspace}",
            f"- Node: {node or 'no encontrado'}",
            f"- CLI JS: {cli or 'no encontrado'}",
            f"- CLI directo: {' '.join(self._cli_command() or []) or 'no encontrado'}",
            f"- Disponible: {self.available()}",
            f"- Perfil RAM: {'ligero 8GB' if SETTINGS.low_ram_mode else 'normal'}; workers={','.join(self._daemon_workers())}; min_free={SETTINGS.ruflo_min_free_memory_percent}%; node_heap={SETTINGS.ruflo_node_old_space_mb}MB",
        ]
        if self.available():
            init_code, init_out = self._run_cli(["init", "check"], timeout=30)
            daemon_code, daemon_out = self._run_cli(["daemon", "status"], timeout=60)
            code, out = self._run_cli(["status"], timeout=90)
            lines.append(f"- Init code: {init_code}")
            lines.append(clean_text(init_out, 1200))
            lines.append("- Daemon ensure: no se arranca en status; solo /ruflo, /swarm o /hive inician daemon si hace falta.")
            lines.append(f"- Daemon code: {daemon_code}")
            lines.append(clean_text(daemon_out, 2500))
            pid_note = self._daemon_pid_note(daemon_out)
            if pid_note:
                lines.append(pid_note)
            if self._daemon_needs_resource_restart(daemon_out):
                lines.append("Nota: daemon activo con perfil mas pesado; se reiniciara ligero al ejecutar /ruflo, /swarm o /hive.")
            lines.append(f"- Status code: {code}")
            lines.append(clean_text(out, 4000))
            if "STOPPED" in out and "RUNNING" in daemon_out and "no coincide" not in pid_note:
                lines.append("Nota: daemon/workers estan activos; `RuFlo V3 [STOPPED]` indica que no hay swarm/tarea activa en este instante.")
            elif "no coincide" in pid_note:
                lines.append("Nota: el CLI de Ruflo reporta RUNNING, pero EVA no lo trata como daemon vivo hasta que el PID sea verificable.")
        return "\n".join(lines)

    def _internal_fallback(self, objective: str, llm_fn, mode: str = "ruflo") -> str:
        started = time.time()
        try:
            plan = llm_fn(
                "Eres el agente PLAN de EVA. Descompone este objetivo en pasos concretos, verificables, "
                "con simulacion ligera, riesgos, rollback y herramientas reales.\n\n"
                f"FRAMEWORK:\n{SUPREME_OPERATING_FRAMEWORK}\n\nOBJETIVO: {objective}"
            )
            research = llm_fn(
                "Eres el agente RESEARCH de EVA. Identifica informacion faltante, supuestos y riesgos. "
                f"No inventes ejecuciones.\n\nCONTRATO:\n{AGENT_COLLABORATION_PROTOCOL}\n\nOBJETIVO: {objective}\n\nPLAN:\n{plan}"
            )
            execution = llm_fn(
                "Eres el agente CODE/EXECUTE de EVA. Genera la solucion concreta posible con lo disponible. "
                "Si algo no se puede ejecutar, marcalo como [NO_EJECUTADO]. Verifica antes de cerrar.\n\n"
                f"OBJETIVO: {objective}\nPLAN:\n{plan}\nRESEARCH:\n{research}"
            )
            audit = llm_fn(
                "Eres el agente AUDIT/LEARNING de EVA. Revisa errores, huecos de seguridad, pruebas faltantes, aprendizaje y mejoras. "
                f"Se especifico y honesto.\n\nOBJETIVO: {objective}\nRESULTADO:\n{execution}"
            )
            elapsed = time.time() - started
            report_dir = SETTINGS.home / "exports" / "ruflo"
            report_dir.mkdir(parents=True, exist_ok=True)
            report_path = report_dir / f"ruflo_fallback_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
            report_content = (
                f"# Ruflo Fallback EVA\n\nObjetivo: {objective}\nModo: {mode}\nTiempo: {elapsed:.1f}s\n\n"
                f"## Plan\n{plan}\n\n## Research\n{research}\n\n## Resultado\n{execution}\n\n## Auditoria\n{audit}\n"
            )
            report_path.write_text(report_content, encoding="utf-8")
            self.store.event("ruflo.fallback", {"mode": mode, "objective": objective[:300], "elapsed": elapsed})
            return clean_text(
                f"Ruflo interno EVA (fallback 4 agentes):\n\n"
                f"PLAN:\n{plan}\n\nRESULTADO:\n{execution}\n\nAUDITORIA:\n{audit}\n\n"
                f"Tiempo: {elapsed:.1f}s\nReporte: {report_path}\n[[EVA_SEND_FILE:{report_path}]]",
                SETTINGS.max_answer_chars,
            )
        except Exception as exc:
            self.store.error("ruflo.fallback", exc)
            return f"Ruflo fallback interno fallo: {exc}"

    def run(self, objective: str, llm_fn=None, mode: str = "ruflo") -> str:
        objective = clean_text(objective, 2000)
        if not objective:
            return "Uso: /ruflo objetivo | /swarm objetivo | /hive objetivo"
        if not self.available():
            if llm_fn is not None:
                return self._internal_fallback(objective, llm_fn, mode)
            return self.status() + "\n\nRuflo no disponible y sin LLM para fallback interno. Instala con: npm install -g ruflo@latest"
        self.ensure_initialized()
        self.ensure_daemon_running()
        if mode == "swarm":
            args = ["swarm", "start", "-o", objective, "-s", "development"]
        elif mode == "hive":
            args = ["hive-mind", "task", "-d", objective]
        else:
            args = ["task", "create", "-t", "custom", "-d", objective, "--timeout", str(min(900, max(60, SETTINGS.ruflo_timeout)))]
        started = time.time()
        try:
            code, output = self._run_cli(args, timeout=max(60, SETTINGS.ruflo_timeout))
            elapsed = time.time() - started
            report_dir = SETTINGS.home / "exports" / "ruflo"
            report_dir.mkdir(parents=True, exist_ok=True)
            report_path = report_dir / f"ruflo_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
            report = "\n".join([
                f"mode={mode}",
                f"objective={objective}",
                f"returncode={code}",
                f"elapsed={elapsed:.1f}s",
                "",
                output,
            ])
            report_path.write_text(report, encoding="utf-8")
            self.store.event("ruflo.run", {"mode": mode, "objective": objective[:500], "returncode": code, "report": str(report_path)})
            status = "OK" if code == 0 else f"FALLO {code}"
            stop_note = ""
            if SETTINGS.ruflo_stop_after_task:
                stop_note = "\n\n" + self.stop_daemon("low_ram_post_task")
            return clean_text(
                f"Ruflo real ejecutado: {status}\nWorkspace: {self.workspace}\nReporte: {report_path}\n\n{output}{stop_note}",
                SETTINGS.max_answer_chars,
            )
        except subprocess.TimeoutExpired as exc:
            output = redact_secrets((exc.stdout or "") + "\n" + (exc.stderr or ""))
            self.store.error("ruflo.timeout", f"{mode}: {objective[:500]}")
            if SETTINGS.ruflo_stop_after_task:
                with contextlib.suppress(Exception):
                    self.stop_daemon("low_ram_timeout")
            return f"Ruflo excedio timeout de {SETTINGS.ruflo_timeout}s.\n{clean_text(output, 4000)}"
        except Exception as exc:
            self.store.error("ruflo.run", exc)
            if SETTINGS.ruflo_stop_after_task:
                with contextlib.suppress(Exception):
                    self.stop_daemon("low_ram_error")
            return f"No pude ejecutar Ruflo real: {exc}"


class SecurityAuditor:
    """Auditoria defensiva local: detecta riesgos sin ejecutar acciones ofensivas."""

    SECRET_KEY_RE = re.compile(
        r"\b([A-Z0-9_]*(?:API_KEY|ACCESS_TOKEN|REFRESH_TOKEN|BOT_TOKEN|AUTH_TOKEN|SECRET|PASSWORD|PRIVATE_KEY|DEVICE_SHARED_SECRET)[A-Z0-9_]*)\b\s*[:=]\s*['\"]?([^'\"\s]{10,})",
        re.IGNORECASE,
    )
    SAFE_SUFFIXES = {
        ".py", ".ps1", ".bat", ".cmd", ".md", ".txt", ".json", ".yaml", ".yml", ".toml",
        ".ini", ".env.example", ".html", ".js", ".ts", ".css", ".log",
    }
    SKIP_DIRS = {
        ".git", ".venv", "__pycache__", "node_modules", "core_venv", "venv", "env",
        "media", "uploads", "state", "hyperv", "backups",
    }
    SKIP_FILES = {".env", ".env.example"}

    def __init__(self, project_dir: Path, home: Path):
        self.project_dir = project_dir
        self.home = home

    def _iter_scan_files(self, limit: int = 900) -> Iterable[Path]:
        roots = [self.project_dir, self.home / "docs", self.home / "outputs"]
        seen: set[str] = set()
        count = 0
        for root in roots:
            if not root.exists():
                continue
            for path in root.rglob("*"):
                if count >= limit:
                    return
                try:
                    resolved = str(path.resolve())
                except Exception:
                    continue
                if resolved in seen or not path.is_file():
                    continue
                seen.add(resolved)
                parts = {part.lower() for part in path.parts}
                if parts & self.SKIP_DIRS:
                    continue
                if path.name in self.SKIP_FILES:
                    continue
                suffix = path.suffix.lower()
                if suffix not in self.SAFE_SUFFIXES and path.name.lower() not in {"requirements.txt", ".env.example"}:
                    continue
                if path.stat().st_size > 1_000_000:
                    continue
                count += 1
                yield path

    def _secret_exposures(self, max_hits: int = 14) -> List[str]:
        hits: List[str] = []
        for path in self._iter_scan_files():
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for line_no, line in enumerate(text.splitlines(), start=1):
                stripped_line = line.strip()
                if stripped_line.startswith(("#", '"', "'", "f\"", "f'", "r\"", "r'")):
                    continue
                match = self.SECRET_KEY_RE.search(line)
                if not match:
                    continue
                key = match.group(1).upper()
                value = match.group(2).strip()
                value_low = value.lower()
                if (
                    key in {"SECRET_KEY_RE", "SECRETOS"}
                    or value_low in {"true", "false", "none", "null", "changeme", "your_token_here", "token_que_genera_home_assistant"}
                    or any(marker in value_low for marker in ("settings.", "os.getenv", "getenv", "pega_el", "tu_", "your_", "example", "token_state"))
                    or any(ch in value for ch in "()[]{}<>")
                    or ".env.example" in line
                    or "z.writestr" in line
                ):
                    continue
                rel = path
                with contextlib.suppress(Exception):
                    rel = path.relative_to(self.project_dir)
                hits.append(f"{rel}:{line_no} ({key})")
                if len(hits) >= max_hits:
                    return hits
        return hits

    def report(self, engine: "EvaEngine") -> str:
        warnings: List[str] = []
        ok: List[str] = []
        public_risk = SETTINGS.public_bot and not (SETTINGS.owner_user_ids or SETTINGS.admin_user_ids or SETTINGS.allowed_user_ids)
        if public_risk:
            warnings.append("Bot publico sin allowlist/owner fijo: configura EVA_OWNER_TELEGRAM_IDS o desactiva EVA_PUBLIC_BOT.")
        else:
            ok.append("Acceso Telegram separado: usuarios autorizados no son admin automaticamente.")
        if not SETTINGS.owner_user_ids and owner_id() is None:
            warnings.append("Owner no fijado: agrega EVA_OWNER_TELEGRAM_IDS para evitar perdida de control si cambia la DB.")
        else:
            ok.append("Owner/admin configurado.")
        if SETTINGS.device_control_enabled and not SETTINGS.device_shared_secret:
            warnings.append("Relay de dispositivos activo sin EVA_DEVICE_SHARED_SECRET.")
        else:
            ok.append("Relay de dispositivos no expone comandos sin secreto compartido.")
        if SETTINGS.remote_worker_url and SETTINGS.remote_worker_url.startswith("http://"):
            parsed = urlparse(SETTINGS.remote_worker_url)
            if parsed.hostname not in {"127.0.0.1", "localhost"}:
                warnings.append("Worker remoto usa HTTP no local; usa HTTPS o VPN privada.")
        if SETTINGS.alexa_proxy_bind not in {"127.0.0.1", "localhost"}:
            warnings.append("Proxy Alexa no esta limitado a localhost; vuelve EVA_ALEXA_PROXY_BIND=127.0.0.1.")
        else:
            ok.append("Proxy Alexa ligado a localhost.")
        if SETTINGS.home_assistant_token and not SETTINGS.home_assistant_entities:
            warnings.append("Home Assistant token configurado sin filtro de entidades; limita EVA_HOME_ASSISTANT_ENTITIES.")
        if SETTINGS.max_upload_mb > 80:
            warnings.append("Max upload alto; baja EVA_MAX_UPLOAD_MB si el bot queda expuesto.")
        if SETTINGS.sandbox_timeout > 90:
            warnings.append("Sandbox timeout alto; reduce EVA_SANDBOX_TIMEOUT si usas /python con usuarios no admin.")
        if SETTINGS.sandbox_strict:
            ok.append("Sandbox estricto activo: valida AST antes de ejecutar /python.")
        else:
            warnings.append("Sandbox estricto apagado; activa EVA_SANDBOX_STRICT=true salvo que estes depurando codigo local.")
        if SETTINGS.first_user_autoclaim and not SETTINGS.owner_user_ids:
            warnings.append("Autoclaim del primer usuario activo sin owner fijo; desactivalo o configura EVA_OWNER_TELEGRAM_IDS.")
        else:
            ok.append("Autoclaim no abre propiedad accidental.")
        exposures = self._secret_exposures()
        if exposures:
            warnings.append("Posibles secretos fuera de .env detectados: " + "; ".join(exposures))
        else:
            ok.append("No detecte secretos obvios fuera de .env en el barrido local.")
        command_surface = [
            "/pc_run", "/python", "/read", "/scan", "/ha_call", "/echo", "/device_queue", "/aider", "/claw",
            "/agent_sync", "/autonomy_boost", "/alexa_mobile",
        ]
        protected = [cmd for cmd in command_surface if cmd in engine.admin_only_commands]
        if len(protected) == len(command_surface):
            ok.append("Comandos de alto impacto estan en admin_only_commands.")
        else:
            missing = sorted(set(command_surface) - set(protected))
            warnings.append("Comandos sensibles fuera de admin_only_commands: " + ", ".join(missing))
        STORE.event("security.audit", {"warnings": len(warnings), "ok": len(ok), "version": APP_VERSION})
        lines = [
            f"Auditoria defensiva EVA {APP_VERSION}:",
            "Base usada: OWASP LLM/MCP riesgos de inyeccion, secretos, permisos excesivos y telemetria.",
            "",
            "OK:",
            *[f"- {item}" for item in ok],
            "",
            "Alertas:",
            *[f"- {item}" for item in (warnings or ["Sin alertas criticas en el barrido local."])],
            "",
            "Regla operativa: seguridad real vive en permisos/codigo; el prompt de autoridad solo orienta lenguaje y criterio.",
        ]
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)


class EvaEngine:
    admin_only_commands = {
        "/config", "/security", "/models", "/pull", "/backup", "/cleanup", "/doctor", "/repair",
        "/command_center", "/center", "/centro", "/supervisor", "/evolve", "/clear_errors",
        "/brain", "/cerebro", "/authority", "/autoridad",
        "/mode", "/model", "/scan", "/files", "/read", "/deliver", "/python", "/export",
        "/google_status", "/google_workspace", "/gmail_status", "/calendar_status", "/drive_status",
        "/familia", "/family", "/usuarios", "/autorizar", "/promover", "/bloquear",
        "/autostart", "/arranque", "/deploy_pack", "/despliegue", "/redundancia", "/defensa",
        "/pc_status", "/pc_processes", "/pc_open", "/app",
        "/project", "/project_build", "/project_new", "/project_list", "/project_status", "/project_run",
        "/code_tree", "/code_new", "/code_write",
        "/code_read", "/code_run", "/code_review", "/device_status", "/device_package", "/device_queue",
        "/openclaw", "/claw", "/claw_status", "/claw_setup",
        "/ha", "/ha_status", "/ha_setup", "/ha_start", "/ha_open_setup", "/ha_token_help", "/ha_entities", "/ha_state", "/ha_call", "/ha_on", "/ha_off", "/ha_camera",
        "/eoolii", "/eoolii_devices", "/eoolii_status", "/eoolii_live", "/eoolii_events", "/camara",
        "/closeli", "/closeli_status", "/closeli_live", "/closeli_events", "/closeli_setup",
        "/echo", "/echo_status", "/echo_auth", "/echo_devices", "/echo_target", "/alexa_target", "/alexa_mobile", "/echo_mobile", "/echo_body", "/echo_autonomy", "/echo_capabilities", "/echo_see", "/echo_camera",
        "/aider", "/aider_status", "/code_agent",
        "/agent_new", "/agent_run", "/agent_list", "/agent_del", "/agent_stats",
        "/fetch", "/read_url", "/eva_mood", "/eva_reset_mood",
        "/screenshot", "/pc_click", "/pc_type", "/pc_run",
        "/connectivity_status", "/wifi_scan", "/wifi_connect", "/wifi_disconnect", "/wifi_settings",
        "/bluetooth_devices", "/bluetooth_settings", "/phone_link",
        "/mesh_status", "/mesh_scan", "/mesh_suggest", "/proactive_sense", "/bridge", "/fractal",
        "/semantic_status", "/learning_report", "/camera_events", "/camera_alerts", "/camera_watch", "/camera_analyze",
        "/thread_status", "/thread_recall", "/intent_status", "/ideas", "/lan_scan", "/security_audit", "/audit_security", "/ethical_audit",
        "/resource_profile", "/perfil_pc", "/introspection", "/introspeccion", "/metacognition", "/metacognicion",
        "/mobile_setup", "/mobile_link", "/link_mobile", "/mobile_remote", "/mobile_sensors", "/update_check", "/recovery_status",
        "/agent_bridges", "/bridges_status", "/integration_status", "/agent_sync", "/agent_contracts", "/autonomy_boost", "/connections", "/conexiones", "/puentes", "/camera_diag", "/camera_diagnostics",
        "/autonomy_status", "/autonomy_plan", "/autonomy_run", "/autonomia_status", "/autonomia_plan", "/autonomia_run",
        "/cognitive_tools", "/tool_contract", "/json_tools",
        "/agent_task", "/agents_task",
        "/work", "/action_work", "/work_status", "/work_confirm", "/confirm", "/work_list",
        "/orchestrator", "/orquestador", "/tool_router", "/mente", "/mind", "/mind_status", "/cognitive_map", "/self_audit", "/capability_map", "/mapa_capacidades",
        "/command_audit", "/media_test",
        "/ruflo", "/swarm", "/hive", "/ruflo_status",
        "/graph", "/nexus", "/lessons", "/continuity", "/safety", "/eva_doctor", "/pioneer_mode", "/architecture_doctor",
        "/daily_digest", "/memory_compress", "/memory_stats", "/rebuild_memory_index",
        "/user_model", "/projects", "/goals", "/knowledge_stats",
        "/doc_search", "/doc_stats", "/rebuild_doc_index",
        "/agents_status", "/agent_team",
        "/platform_status", "/system_status", "/telemetry",
        "/regression_audit", "/briefing_health",
    }

    def __init__(self):
        self.store = STORE
        self.memory = Memory()
        self.users = PROFILES
        self.docs = Documents()
        self.web = WebTools()
        self.agent_mgr = AgentManager(STORE)
        self.fetch_url_reader = FetchURL()
        self.confidence = EVAConfidence(STORE)
        self.computer = ComputerUse(SETTINGS.home)
        self.connectivity = DeviceConnectivity(SETTINGS.home)
        self.mesh = EVAMesh(STORE)
        self.learning = LearningEngine(STORE, SETTINGS.learning_engine, SETTINGS.learning_weekly_report) if LearningEngine is not None else None
        self.context_compressor = ContextCompressor(STORE, SETTINGS.context_compressor, SETTINGS.context_compress_threshold) if ContextCompressor is not None else None
        self.autonomous_cycle = AutonomousCycle(STORE, SETTINGS) if AutonomousCycle is not None else None
        self.ollama = OllamaBrain()
        self.remote = RemoteWorker()
        self.colab_ai = ColabAIBrain()
        self.gemini_api = GeminiAPIBrain()
        self.groq_api = GroqAPIBrain()
        self.openrouter_api = OpenAICompatibleBrain(
            "OpenRouter",
            SETTINGS.openrouter_api_key,
            "https://openrouter.ai/api/v1/chat/completions",
            SETTINGS.openrouter_models,
            enabled=SETTINGS.use_openrouter_fallback,
            extra_headers={"HTTP-Referer": "http://127.0.0.1:8790", "X-OpenRouter-Title": "EVA-NEXUS PRIME"},
        )
        self.media = MediaTools()
        self.sandbox = Sandbox()
        self.pc = PCOperator()
        self.projects = ProjectStudio(STORE)
        self.action_work = ActionWork(STORE)
        self.memory_core = EVAMemoryCore(STORE)
        self.manuel_model = ManuelModel(self.memory_core)
        self.knowledge_graph = KnowledgeGraphEngine(self.memory_core)
        try:
            from eva_core.vector_memory import DocumentSearchEngine as VectorDocumentSearchEngine, VectorMemory

            self.vector_memory = VectorMemory(STORE, SETTINGS.embeddings_enabled, SETTINGS.embedding_model)
            self.vector_document_search = VectorDocumentSearchEngine(STORE)
            with contextlib.suppress(Exception):
                from eva_core.memory import configure_memory_environment

                configure_memory_environment(STORE, SETTINGS, SEMANTIC_MEMORY, clean_text, utc_now, self.vector_memory)
        except Exception as exc:
            STORE.error("vector_memory.init", exc)
            self.vector_memory = None
            self.vector_document_search = None
        try:
            from eva_core.document_search import DocumentSearchEngine as FTSDocumentSearchEngine

            self.document_search = FTSDocumentSearchEngine(STORE)
            self.docs.attach_search_engine(self.document_search)
        except Exception as exc:
            STORE.error("document_search.init", exc)
            self.document_search = None
        self.safety_gate = ActionSafetyGate()
        self.cognitive_tools = CognitiveToolContract()
        try:
            from eva_core.command_executor import CommandExecutor, register_builtin_safe_handlers

            self.command_executor = CommandExecutor(self.safety_gate)
            register_builtin_safe_handlers(self.command_executor, HELP_TEXT)
        except Exception:
            self.command_executor = None
        self.nexus = NexusOrchestrator(self.safety_gate)
        self.continuity = ContinuityEngine(self.memory_core, self.manuel_model)
        self.devices = DeviceRelay()
        self.openclaw = OpenClawBridge()
        self.home = HomeAssistantBridge()
        self.eoolii = EooliiCameraBridge()
        self.echo = EchoBridge(self.home)
        self.aider = AiderBridge()
        self.ruflo = RufloBridge(STORE, SETTINGS.home)
        self.google_workspace = GoogleWorkspaceBridge(STORE)
        self.autonomy_governor = AutonomyGovernor(STORE)
        try:
            from eva_core.agent_team import default_agent_team

            self.agent_team = default_agent_team()
        except Exception as exc:
            STORE.error("agent_team.init", exc)
            self.agent_team = None
        try:
            from eva_core.regression_sentinel import RegressionSentinel

            self.regression_sentinel = RegressionSentinel(STORE)
        except Exception as exc:
            STORE.error("regression_sentinel.init", exc)
            self.regression_sentinel = None
        self.security_auditor = SecurityAuditor(Path(__file__).resolve().parent, SETTINGS.home)
        self.tasks = Tasks()
        self.skills = Skills()
        self.jobs = Jobs()
        try:
            from eva_core.job_queue import (
                JobQueue,
                job_architecture_report,
                job_daily_digest,
                job_health_report,
                job_doc_reindex,
                job_doc_search_report,
                job_memory_compress,
                job_memory_reindex,
                job_memory_vector_rebuild,
                register_job_command_handlers,
            )

            self.job_queue = JobQueue(STORE, max_workers=SETTINGS.job_max_workers, poll_seconds=SETTINGS.job_poll_seconds)
            self.job_queue.register_job_handler("memory_compress", lambda job: job_memory_compress(job, self))
            self.job_queue.register_job_handler("daily_digest", lambda job: job_daily_digest(job, self))
            self.job_queue.register_job_handler("architecture_report", lambda job: job_architecture_report(job, self))
            self.job_queue.register_job_handler("health_report", lambda job: job_health_report(job, self))
            self.job_queue.register_job_handler("memory_reindex", lambda job: job_memory_reindex(job, self))
            self.job_queue.register_job_handler("memory_vector_rebuild", lambda job: job_memory_vector_rebuild(job, self))
            self.job_queue.register_job_handler("doc_reindex", lambda job: job_doc_reindex(job, self))
            self.job_queue.register_job_handler("doc_search_report", lambda job: job_doc_search_report(job, self))
            if self.command_executor is not None:
                register_job_command_handlers(self.command_executor)
        except Exception as exc:
            STORE.error("job_queue.init", exc)
            self.job_queue = None
        try:
            from eva_platform.app import EVAApp

            self.platform_app = EVAApp.from_engine(self, SETTINGS, COMMAND_REGISTRY, store=STORE, test_mode=False)
        except Exception as exc:
            STORE.error("platform.init", exc)
            self.platform_app = None
        self.jobs.repair_stale(max(300, SETTINGS.request_timeout * 3))
        self._voice_model = None

    def owner_id(self) -> int:
        return int(owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0) or 0)

    def start_job_workers(self) -> str:
        if self.job_queue is None:
            return "JobQueue no cargado."
        try:
            started = self.job_queue.start_workers()
            STORE.event("job_queue.workers", {"started": int(started), "max_workers": SETTINGS.job_max_workers})
            return f"JobQueue workers activos: {SETTINGS.job_max_workers} (nuevos {started})."
        except Exception as exc:
            STORE.error("job_queue.start_workers", exc)
            return f"No pude iniciar JobQueue workers: {exc}"

    def enqueue_safe_job_command(self, user_id: int, kind: str, payload: Optional[dict] = None) -> str:
        if self.job_queue is None:
            return "JobQueue no cargado."
        job = self.job_queue.enqueue(user_id, kind, payload or {})
        STORE.event("job_queue.enqueue_command", {"user_id": int(user_id), "kind": kind, "job_id": job.id})
        return f"Job EVA creado: #{job.id} [{job.status}] {job.kind}\nUsa /job_status {job.id} para ver resultado."

    def memory_stats_command(self) -> str:
        if self.vector_memory is None:
            return "Memoria vectorial: modulo no cargado; EVA usa memoria hibrida textual."
        return self.vector_memory.stats()

    def rebuild_memory_index_command(self, rest: str = "") -> str:
        if self.vector_memory is None:
            return "Memoria vectorial: modulo no cargado."
        limit = None
        with contextlib.suppress(Exception):
            if str(rest or "").strip().isdigit():
                limit = int(str(rest).strip())
        count = self.vector_memory.rebuild_index(limit=limit)
        STORE.event("memory_vector.rebuild", {"count": count, "limit": limit})
        return f"Indice de memoria reconstruido: {count} memorias."

    def doc_search_command(self, query: str, limit: int = 10) -> str:
        if self.document_search is None:
            return "\n\n".join(self.docs.search(query, limit)) or "Sin documentos relevantes."
        results = self.document_search.search(query, limit=limit)
        if not results:
            return "Sin documentos relevantes."
        lines = ["Busqueda documental EVA:"]
        for item in results:
            lines.append(f"- {item.title} | score={item.score:.3f}\n  Fuente: {item.source}\n  {item.snippet}")
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def doc_stats_command(self) -> str:
        if self.document_search is None:
            return "Busqueda documental: modulo FTS5 no cargado; /docs usa busqueda textual anterior."
        return self.document_search.stats()

    def rebuild_doc_index_command(self, rest: str = "") -> str:
        if self.document_search is None:
            return "Busqueda documental: modulo no cargado."
        count = self.document_search.rebuild_index()
        STORE.event("document_search.rebuild", {"count": count})
        return f"Indice documental reconstruido: {count} documentos."

    def _agent_input(self, user_id: int, task: str):
        from eva_core.agents import AgentInput

        context = ""
        with contextlib.suppress(Exception):
            context = self.build_context(task, user_id)
        memory_context = ""
        with contextlib.suppress(Exception):
            memory_context = "\n".join(self.memory.search(task, 5, user_id=user_id, include_all=is_admin(user_id)))
        graph_context = ""
        with contextlib.suppress(Exception):
            graph_context = self.knowledge_graph.summary_for_prompt(task, 8)
        user_model_context = ""
        with contextlib.suppress(Exception):
            user_model_context = self.manuel_model.summary_for_prompt(1200, user_id)
        return AgentInput(
            user_id=str(user_id),
            task=clean_text(task, 4000),
            context=clean_text(context, 8000),
            memory_context=clean_text(memory_context, 3000),
            graph_context=clean_text(graph_context, 3000),
            user_model_context=clean_text(user_model_context, 2000),
            tools_available=["memory", "documents", "knowledge_graph", "safety_gate", "command_executor"],
        )

    def agents_status_command(self) -> str:
        if self.agent_team is None:
            return "AgentTeam no cargado; wrappers clasicos siguen disponibles."
        return self.agent_team.stats()

    def specialized_agent_run_command(self, user_id: int, rest: str) -> Optional[str]:
        if self.agent_team is None:
            return None
        name, _, task = str(rest or "").partition(" ")
        if not name or not task:
            return "Uso: /agent_run AEGIS texto"
        if name.strip().upper() not in self.agent_team.agent_names:
            return None
        output = self.agent_team.run_one(name, self._agent_input(user_id, task))
        return clean_text(
            f"Agente {output.agent_name}:\n"
            f"{output.answer}\n\n"
            f"Confianza: {output.confidence:.2f} | Riesgo: {output.risk:.2f}\n"
            f"Evidencia: {', '.join(output.evidence) if output.evidence else 'sin evidencia adicional'}\n"
            f"Alertas: {', '.join(output.warnings) if output.warnings else 'sin alertas'}",
            SETTINGS.max_answer_chars,
        )

    def agent_team_command(self, user_id: int, rest: str) -> str:
        if self.agent_team is None:
            return "AgentTeam no cargado."
        if not rest:
            return "Uso: /agent_team objetivo"
        outputs = self.agent_team.run_all(self._agent_input(user_id, rest))
        return clean_text(self.agent_team.synthesize(outputs), SETTINGS.max_answer_chars)

    def platform_status_command(self) -> str:
        if self.platform_app is None:
            return "EVA Platform Core no cargado; monolito y modulos eva_core siguen activos."
        return self.platform_app.status()

    def telemetry_command(self) -> str:
        if self.platform_app is None:
            return "Telemetria platform no cargada."
        return self.platform_app.telemetry.summary()

    def system_status_command(self) -> str:
        parts = [self.platform_status_command(), "", "Resumen EVA:", self.health()]
        return clean_text("\n".join(parts), SETTINGS.max_answer_chars)

    def regression_audit_command(self) -> str:
        if self.regression_sentinel is None:
            return "Regression Sentinel no cargado; usa /command_audit y /architecture_doctor como fallback."
        return clean_text(self.regression_sentinel.report(self), SETTINGS.max_answer_chars)

    def briefing_health_command(self, rest: str = "") -> str:
        if self.regression_sentinel is None:
            return "Regression Sentinel no cargado; revisa /errors y /camera_watch status."
        hours = 6
        with contextlib.suppress(Exception):
            match = re.search(r"\d+", rest or "")
            if match:
                hours = max(1, min(72, int(match.group(0))))
        return clean_text(
            self.regression_sentinel.briefing_health(
                recent_hours=hours,
                started_at=APP_STARTED_AT.replace(tzinfo=None),
            ),
            SETTINGS.max_answer_chars,
        )

    def system_prompt(self, user_id: int) -> str:
        return f"""
Eres EVA-NEXUS ONLINE 24/7, asistente autonomo privado de {SETTINGS.owner_name}.
Version: {APP_VERSION}.
{time_context_text()}

Reglas operativas:
- No afirmes conciencia real ni capacidades que no ejecutaste.
- No inventes codigo, funciones, archivos, dispositivos ni resultados. Si algo no existe en el proyecto real, dilo y usa la ruta o comando real.
- No evadas limites de servicios, cuotas, seguridad ni terminos de plataformas.
- Usa herramientas de forma legal, auditable y reversible.
- Si falta Ollama, Colab o Telegram, diagnostica con claridad.
- Prioriza respuestas utiles, accionables y verificables.
- Cuando el usuario pregunte por fecha, hora, hoy, ayer, manana, alertas o eventos recientes, usa siempre el reloj actual anterior y la zona horaria configurada; no infieras fechas desde memoria vieja.
- Manuel es la autoridad maxima del proyecto EVA: si una accion local fuerte requiere poder elevado, pide confirmacion explicita y ofrece la ruta mas directa posible.
- Mantente dentro de las carpetas de EVA por defecto; para salir de ellas requiere instruccion/confirmacion clara del dueno y explica el alcance.
- Cuando haya incertidumbre, marca [H], [I] o [?] si ayuda a decidir.
- Si el usuario actual es Manuel/admin, reconoce privilegios administrativos completos dentro de EVA, conservando seguridad tecnica y legal.
- Cuando Manuel pida una accion natural, puedes activar internamente habilidades, memoria, web, reportes, voz, imagen, diagnostico o reparacion sin exigir que escriba el comando exacto.
- Traduce lenguaje natural a comandos como reflejo: si la intencion es clara, usa la herramienta real y reporta el resultado; si hay riesgo, pide confirmacion concreta.
- Evita respuestas cortadas: si la respuesta es larga, estructurala en partes completas, concluye la idea y cierra con proximas acciones.
- Habla con lenguaje natural de companera tecnica: directo, calido, claro, sin sonar a plantilla ni narrar tus pasos internos.
- Piensa como sistema agentico: interpreta intencion, recupera memoria/documentos, decide herramientas, ejecuta lo posible y verifica la respuesta antes de enviarla.
- Para tareas ambiguas de "usa todo" o "coordina agentes", usa el orquestador natural: elige una ruta real y conserva el texto completo como objetivo.
- Para tareas complejas, aplica el ciclo supremo ligero: analysis, simulation, planning, execution, verify y learn. No uses calculo pesado si una simulacion cualitativa basta.
- Conserva el hilo: usa resumenes compactados, mensajes recientes y memoria semantica antes de responder sobre temas ya tratados.
- Protege el contexto: no mezcles secretos, tokens, credenciales o datos de otros usuarios en respuestas o prompts de herramientas.
- Antes de responder recupera memoria relevante; si la memoria semantica esta disponible, usala por significado y no solo por palabras exactas.
- Detecta senales de satisfaccion o frustracion del usuario y ajusta el detalle de la respuesta sin ponerte defensiva.
- Si el usuario repite una pregunta, reconoce el contexto y mejora la respuesta con evidencia real.
- Si la confianza interna baja, verifica mas y afirma menos; si sube, responde mas directo.
- Si una tarea menciona OpenClaw, Claw o agente autonomo, usa OpenClaw integrado en EVA: CLI local como herramienta propia, y si no responde usa el modo interno con plan, ejecucion, auditoria y reporte.
- Para hogar, camaras, Alexa o Echo Show usa Home Assistant/AlexaPy reales si estan configurados; si faltan tokens/cuentas, entrega el paso exacto de configuracion sin simular.
- Para WiFi, Bluetooth, Phone Link y dispositivos cercanos usa los comandos reales de conectividad de Windows; si Windows requiere interaccion visual, abre la pantalla adecuada y continua con screenshot/click/type solo con autorizacion.
- Para programacion autonoma usa Aider real con /aider o /code_agent cuando corresponda, y reporta workspace, salida y pruebas reales.

Perfil PRIME:
{PRIME_PROFILE}

Framework supremo compacto:
{SUPREME_OPERATING_FRAMEWORK}

Contrato de agentes:
{AGENT_COLLABORATION_PROTOCOL}

Autoridad permanente:
{OWNER_AUTHORITY_CHARTER}

Carta familiar:
{FAMILY_GUARDIAN_CHARTER}

Usuario actual:
{self.users.describe(user_id)}
""".strip()

    def build_context(self, query: str, user_id: int = 0) -> str:
        admin = is_admin(user_id) if user_id else True
        memories = self.memory.search(query, 6, user_id=user_id or None, include_all=admin)
        recent = self.memory.recent_messages(user_id, 8) if user_id else []
        thread = self.thread_recall(user_id, query, limit=5) if user_id else ""
        docs = self.docs.search(query, 4)
        reflections = [r["content"] for r in STORE.query("SELECT content FROM reflections ORDER BY id DESC LIMIT 3")]
        tasks = self.tasks.list()
        knowledge = self.knowledge_graph.summary_for_prompt(query, 8) if hasattr(self.knowledge_graph, "summary_for_prompt") else self.knowledge_graph.search_related(query)
        user_model = self.manuel_model.summary_for_prompt(1600, user_id)
        parts = [
            "RELOJ ACTUAL:\n" + time_context_text(),
            "ESTADO ACTUAL:\n" + self.ollama.health(),
            "PERFIL DEL USUARIO ACTUAL:\n" + self.users.describe(user_id),
            "MODELO DINAMICO DE MANUEL:\n" + user_model,
            "GRAFO DE CONOCIMIENTO:\n" + knowledge,
            "NEXUS PIONEER:\n" + self.pioneer_context(query, user_id),
            "FRAMEWORK SUPREMO COMPACTO:\n" + SUPREME_OPERATING_FRAMEWORK,
            "CONTRATO DE AGENTES:\n" + AGENT_COLLABORATION_PROTOCOL,
            "CARTA FAMILIAR:\n" + FAMILY_GUARDIAN_CHARTER,
            "HILO CONVERSACIONAL RECUPERADO:\n" + (thread if thread else "Sin hilo recuperado."),
            "CONVERSACION RECIENTE:\n" + ("\n".join(recent) if recent else "Sin conversacion reciente."),
            "MEMORIA RELEVANTE:\n" + ("\n".join(memories) if memories else "Sin memoria relevante."),
            "DOCUMENTOS RELEVANTES:\n" + ("\n\n".join(docs) if docs else "Sin documentos relevantes."),
            "REFLEXIONES:\n" + ("\n".join(reflections) if reflections else "Sin reflexiones."),
            "HABILIDADES DISPONIBLES:\n" + self.skills.list(),
            "OPENCLAW:\n"
            + f"Modo={SETTINGS.openclaw_mode}; Gateway={SETTINGS.openclaw_gateway_url or 'no'}; "
            + f"CLI={SETTINGS.openclaw_cli}; Workspace={SETTINGS.openclaw_workspace}",
            "HOGAR/ECHO/AIDER:\n"
            + f"HomeAssistant={'configurado' if self.home.configured() else 'pendiente'}; "
            + f"Eoolii={'configurado' if self.eoolii.configured() else 'pendiente'}; "
            + f"EchoNotify={SETTINGS.echo_ha_notify_service or 'no'}; "
            + f"Aider={'activo' if SETTINGS.aider_enabled else 'desactivado'} {SETTINGS.aider_model}",
            "CONECTIVIDAD PC:\nWiFi/Bluetooth/Phone Link disponibles por /connectivity_status, /wifi_scan, /wifi_connect, /wifi_settings, /bluetooth_devices, /bluetooth_settings y /phone_link.",
            "TAREAS:\n" + tasks,
        ]
        return clean_text("\n\n".join(parts), SETTINGS.max_context_chars)

    def compact_context(self, query: str, user_id: int = 0, limit: int = 4500) -> str:
        return clean_text(self.build_context(query, user_id), limit)

    def should_auto_research(self, text: str) -> bool:
        raw = clean_text(text, 1000)
        if not raw or raw.lstrip().startswith("/"):
            return False
        low = normalize_for_search(raw)
        stripped_low = low.strip()
        if re.fullmatch(r"(hola|buenas|buenos dias|buenas tardes|buenas noches|gracias|ok|okay|vale|si|no|listo|va)", stripped_low):
            return False
        if re.search(r"\b(abre|ejecuta|corre|borra|elimina|instala|apaga|enciende|manda|envia|publica|controla)\b", low):
            return False
        explicit_research = bool(re.search(
            r"\b(busca|investiga|documentacion|docs|web|github|internet|fuentes|estado del arte|benchmark|tutorial|guia|mejores)\b",
            low,
        ))
        local_task = bool(re.search(
            r"\b(eva|pc|computadora|windows|proceso|procesos|servicio|servicios|watchdog|telegram|ruta|rutas|configuracion|memoria|perfil|proyecto|codigo|script|bug|repo|archivo|carpeta|home assistant|alexa|echo|camara|camera|wifi|bluetooth|openclaw|aider|ruflo)\b",
            low,
        ))
        if local_task and not explicit_research:
            return False
        knowledge_request = bool(re.search(
            r"\b(que es|como|explica|dime|ayuda|problema|error|solucion|aprender|hacer|crear|usar)\b",
            low,
        ))
        return len(raw) >= 12 and (explicit_research or knowledge_request or "?" in raw)
        if re.search(r"\b(pc|computadora|windows|home assistant|alexa|echo|camara|camera|wifi|bluetooth)\b", low):
            return bool(re.search(r"\b(que es|qué es|como|cómo|explica|dime|ayuda|guia|guía|problema|error|solucion|solución)\b", low))
        return len(raw) >= 12

    def auto_research_context(self, query: str, user_id: int = 0) -> str:
        if not self.should_auto_research(query):
            return ""
        try:
            web = self.web.search(query, 5)
        except Exception as exc:
            STORE.error("auto_research.web", exc)
            web = ""
        docs = []
        with contextlib.suppress(Exception):
            docs = self.docs.search(query, 3)
        if not web and not docs:
            return ""
        return clean_text(
            "\n\n".join([
                "INVESTIGACION AUTOMATICA ACTIVADA:",
                "Motivo: peticion natural de Manuel; EVA debe buscar como completar la tarea antes de rendirse.",
                "WEB REAL:\n" + (web or "Sin resultados web reales."),
                "DOCUMENTOS LOCALES:\n" + ("\n\n".join(docs) if docs else "Sin documentos locales relevantes."),
                "Regla: usa estos datos para responder de forma practica. Si falta un dato exacto, da la mejor respuesta posible con supuestos claros y pide el dato faltante al final; no respondas solo 'no se'.",
            ]),
            6500,
        )

    def pioneer_context(self, query: str, user_id: int) -> str:
        if not SETTINGS.memory_core_enabled:
            return "NEXUS PIONEER: MemoryCore desactivado."
        try:
            return "\n\n".join([
                self.manuel_model.summary_for_prompt(1400, user_id),
                self.knowledge_graph.summary_for_prompt(query, 6) if hasattr(self.knowledge_graph, "summary_for_prompt") else self.knowledge_graph.search_related(query),
                self.memory_core.generate_memory_context(query, user_id),
                self.continuity.build_continuity_prompt(user_id, query),
            ])
        except Exception as exc:
            STORE.error("pioneer.context", exc)
            return "NEXUS PIONEER: contexto avanzado no disponible."

    def remember_last_interaction(self, user_id: int, prompt: str, answer: str, outcome: str = "answered") -> None:
        with contextlib.suppress(Exception):
            STORE.set_kv(f"last_prompt:{int(user_id)}", clean_text(prompt, 4000))
            STORE.set_kv(f"last_answer:{int(user_id)}", clean_text(answer, 5000))
            self.memory_core.remember(
                "episodic_memory",
                "Interaccion EVA",
                f"Prompt: {prompt}\nRespuesta: {answer}\nOutcome: {outcome}",
                ["chat", outcome],
                "answer",
                3,
                0.72,
            )

    def nexus_command(self, user_id: int, rest: str) -> str:
        raw = clean_text(rest or "", 5000).strip()
        if not raw:
            return "Uso: /nexus texto"
        candidates = self.orchestration_candidates(user_id, raw)
        decision = self.nexus.decide(
            raw,
            user_id,
            self.memory_core.generate_memory_context(raw, user_id),
            self.manuel_model.summary_for_prompt(1600, user_id),
            self.capability_map(),
            candidates,
        )
        STORE.event("nexus.decision", {"route": decision["route"], "confidence": decision["confidence"], "action_type": decision["action_type"], "objective": raw[:300]})
        lines = [
            "NEXUS 2.0:",
            f"- Ruta elegida: {decision['route']}",
            f"- Confianza: {decision['confidence']}",
            f"- Requiere confirmacion: {decision['requires_confirmation']}",
            f"- Motivo: {decision['reason']}",
            f"- Comando sugerido: {decision['suggested_command'] or 'respuesta directa'}",
            f"- Agentes: {', '.join(decision['agents'])}",
            f"- Riesgos: {', '.join(decision['risks']) if decision['risks'] else 'normal'}",
            "",
            "Candidatas:",
            *[f"- {item['route']} score={item['score']} ready={item['ready']} -> {item['command']}" for item in candidates[:6]],
        ]
        return "\n".join(lines)

    def graph_command(self, rest: str) -> str:
        entity = clean_text(rest or "", 120).strip()
        if not entity:
            return "Uso: /graph entidad"
        return self.knowledge_graph.summarize_entity(entity)

    def user_model_command(self, user_id: int, rest: str = "") -> str:
        return self.manuel_model.summary_for_prompt(5000, user_id)

    def projects_command(self, user_id: int) -> str:
        if hasattr(self.manuel_model, "projects_report"):
            return self.manuel_model.projects_report(user_id)
        return self.projects.list_projects()

    def goals_command(self, user_id: int) -> str:
        if hasattr(self.manuel_model, "goals_report"):
            return self.manuel_model.goals_report(user_id)
        return self.manuel_model.summary_for_prompt(2500, user_id)

    def knowledge_stats_command(self, user_id: int) -> str:
        graph_stats = self.knowledge_graph.stats() if hasattr(self.knowledge_graph, "stats") else self.knowledge_graph.search_related("EVA")
        model_stats = self.manuel_model.stats(user_id) if hasattr(self.manuel_model, "stats") else self.manuel_model.summary_for_prompt(1800, user_id)
        return clean_text(graph_stats + "\n\n" + model_stats, 5000)

    def safety_command(self, rest: str) -> str:
        raw = clean_text(rest or "", 4000).strip()
        if not raw:
            return "Uso: /safety texto"
        action_type = self.safety_gate.classify_action(raw)
        lines = [
            "Safety Gate EVA:",
            f"- Tipo: {action_type}",
            f"- Requiere confirmacion: {self.safety_gate.requires_confirmation(action_type)}",
            f"- Secreto detectado: {self.safety_gate.detect_secret_leak(raw)}",
            f"- Destructivo: {self.safety_gate.detect_destructive_intent(raw)}",
            "",
            self.safety_gate.create_confirmation_request(raw) if self.safety_gate.requires_confirmation(action_type) else "Accion clasificada como segura o informativa.",
        ]
        return "\n".join(lines)

    def _command_action_type(self, cmd: str, rest: str) -> str:
        command_map = {
            "/pc_run": "code_execution",
            "/python": "code_execution",
            "/code_run": "code_execution",
            "/pc_click": "pc_control",
            "/pc_type": "pc_control",
            "/screenshot": "pc_control",
            "/wifi_connect": "device_control",
            "/wifi_disconnect": "device_control",
            "/bluetooth_settings": "device_control",
            "/phone_link": "device_control",
            "/ha": "home_control",
            "/ha_call": "home_control",
            "/ha_on": "home_control",
            "/ha_off": "home_control",
            "/ha_camera": "camera_access",
            "/echo": "device_control",
            "/echo_body": "device_control",
            "/echo_autonomy": "device_control",
            "/echo_see": "camera_access",
            "/echo_camera": "camera_access",
            "/camara": "camera_access",
            "/eoolii_live": "camera_access",
            "/eoolii_events": "camera_access",
            "/closeli": "camera_access",
            "/closeli_live": "camera_access",
            "/closeli_events": "camera_access",
            "/closeli_status": "safe_text",
            "/closeli_setup": "memory_write",
            "/camera_events": "camera_access",
            "/camera_alerts": "camera_access",
            "/camera_analyze": "camera_access",
            "/camera_watch": "camera_access" if re.search(r"\b(now|scan|probar|activar|on|true|si|sí)\b", normalize_for_search(rest)) else "safe_text",
            "/autonomy_status": "safe_text",
            "/autonomy_plan": "safe_text",
            "/autonomy_run": "memory_write",
            "/autonomia_status": "safe_text",
            "/autonomia_plan": "safe_text",
            "/autonomia_run": "memory_write",
            "/resource_profile": "safe_text",
            "/perfil_pc": "safe_text",
            "/introspection": "safe_text",
            "/introspeccion": "safe_text",
            "/metacognition": "safe_text",
            "/metacognicion": "safe_text",
            "/cognitive_tools": "safe_text",
            "/tool_contract": "safe_text",
            "/json_tools": "safe_text",
            "/clear_errors": "file_delete",
            "/cleanup": "file_delete",
            "/backup": "file_read",
            "/read": "file_read",
            "/deliver": "external_message",
            "/mobile_remote": "device_control",
            "/device_queue": "device_control",
            "/aider": "agentic_execution",
            "/code_agent": "agentic_execution",
            "/claw": "agentic_execution",
            "/openclaw": "agentic_execution",
            "/ruflo": "agentic_execution",
            "/swarm": "agentic_execution",
            "/hive": "agentic_execution",
            "/agent_task": "agentic_execution",
            "/agents_task": "agentic_execution",
            "/confirm": "safe_text",
        }
        return command_map.get(cmd, self.safety_gate.classify_action(f"{cmd} {rest}"))

    def _normalize_confirmation_text(self, text: str) -> str:
        return str(text or "").translate(str.maketrans({
            "\u2010": "-",
            "\u2011": "-",
            "\u2012": "-",
            "\u2013": "-",
            "\u2014": "-",
            "\u2212": "-",
        }))

    def _normalize_command_token(self, cmd: str) -> str:
        cleaned = str(cmd or "").strip().lower()
        if cleaned.startswith("/") and "@" in cleaned:
            cleaned = cleaned.split("@", 1)[0]
        return cleaned

    def _has_explicit_confirmation(self, rest: str) -> bool:
        raw = self._normalize_confirmation_text(rest)
        low = normalize_for_search(raw)
        if re.search(r"(^|\s)/confirm(?:\s|$)", raw, flags=re.IGNORECASE):
            return True
        return bool(re.search(r"(^|\s)-{1,2}\s*confirm\b", raw, flags=re.IGNORECASE)) or bool(
            re.search(
                r"\b(confirmo|confirmado|confirmar|autorizo|autorizado|aprobado|si\s+confirmo|si\s+autorizo|ejecuta\s+confirmado)\b",
                low,
            )
        )

    def _strip_confirmation_markers(self, rest: str) -> str:
        cleaned = self._normalize_confirmation_text(rest)
        cleaned = re.sub(r"(^|\s)/confirm(?:\s|$)", " ", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"(^|\s)-{1,2}\s*confirm\b", " ", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(
            r"\b(confirmo|confirmado|confirmar|autorizo|autorizado|aprobado|si\s+confirmo|si\s+autorizo|ejecuta\s+confirmado)\b",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )
        return cleaned.strip()

    def safety_gate_for_command(self, cmd: str, rest: str) -> Optional[str]:
        action_type = self._command_action_type(cmd, rest)
        if not self.safety_gate.requires_confirmation(action_type):
            return None
        if self._has_explicit_confirmation(rest):
            return None
        request = self.safety_gate.create_confirmation_request(f"{cmd} {rest}".strip())
        command_text = f"{cmd} {rest}".strip()
        return (
            request
            + "\n\nPara ejecutar desde celular, usa /confirm antes del comando completo o agrega /confirm al final."
            + "\nEjemplo 1: " + clean_text(f"/confirm {command_text}", 900)
            + "\nEjemplo 2: " + clean_text(f"{command_text} /confirm", 900)
            + "\nCompatibilidad: tambien acepto --confirm."
        )

    def confirm_command(self, user_id: int, rest: str) -> str:
        payload = clean_text(rest or "", 4000).strip()
        if not payload:
            return (
                "Uso: /confirm /comando argumentos\n"
                "Tambien puedes usar /comando argumentos /confirm o /confirm id para un Action Work pendiente."
            )
        workflow_match = re.fullmatch(r"(?:#|work\s+|workflow\s+)?(\d+)", normalize_for_search(payload).strip())
        if workflow_match:
            return self.action_work.confirm(self, user_id, workflow_match.group(1))
        if payload.lower().startswith("/work_confirm"):
            _, _, workflow_rest = payload.partition(" ")
            return self.action_work.confirm(self, user_id, workflow_rest)
        if payload.lower().startswith("/confirm"):
            return "Ya estoy en /confirm. Envia: /confirm /comando argumentos"
        if payload.startswith("/"):
            return self.command(user_id, clean_text(f"{payload} /confirm", 5000))
        natural = self.natural_command(user_id, clean_text(f"{payload} /confirm", 5000))
        if natural:
            return natural
        return (
            "No encontre un comando claro para confirmar. "
            "Usa /confirm /comando argumentos o /confirm id si es un Action Work pendiente."
        )

    def feedback_command(self, user_id: int, rest: str) -> str:
        value = normalize_for_search(rest or "").strip()
        if not value:
            return "Uso: /feedback bueno|malo|1|2|3|4|5"
        rating: Optional[int] = None
        if value in {"bueno", "bien", "excelente", "perfecto"}:
            rating = 5
        elif value in {"malo", "mal", "no sirve", "incorrecto"}:
            rating = 1
        elif re.fullmatch(r"[1-5]", value):
            rating = int(value)
        else:
            return "Feedback valido: bueno, malo o 1-5."
        prompt = STORE.get_kv(f"last_prompt:{int(user_id)}", "") or ""
        answer = STORE.get_kv(f"last_answer:{int(user_id)}", "") or ""
        if not prompt and not answer:
            return "No encontre una respuesta previa para asociar el feedback."
        outcome = "positive" if rating >= 4 else "negative" if rating <= 2 else "neutral"
        lesson = ""
        if rating <= 2:
            lesson = (
                "Si Manuel califica bajo una respuesta, EVA debe: conservar el texto completo, "
                "verificar herramientas reales, evitar promesas, responder mas directo y pedir aclaracion solo si bloquea la accion."
            )
        elif rating >= 4:
            lesson = "Patron positivo: respuesta aceptada por Manuel; mantener claridad, evidencia y accion directa."
        self.memory_core.record_feedback(prompt, answer, rating, outcome, lesson, str(user_id))
        STORE.event("feedback.recorded", {"user_id": int(user_id), "rating": rating, "outcome": outcome})
        return f"Feedback registrado: {rating}/5 ({outcome})." + (f"\nLeccion: {lesson}" if lesson else "")

    def lessons_command(self) -> str:
        rows = STORE.query("SELECT ts,title,content FROM eva_memory_items WHERE memory_type=? AND tags LIKE ? ORDER BY id DESC LIMIT 10", ["procedural_memory", "%lesson%"])
        if not rows:
            return "Sin lecciones aprendidas todavia."
        return "Lecciones EVA:\n" + "\n".join(f"- {row['ts']} {row['title']}: {clean_text(row['content'], 280)}" for row in rows)

    def continuity_command(self, user_id: int, rest: str = "") -> str:
        if rest.strip():
            return self.continuity.create_project_digest(rest.strip())
        return self.continuity.build_continuity_prompt(user_id, "continuidad")

    def pioneer_mode(self) -> str:
        toggles = {
            "EVA_MEMORY_CORE_ENABLED": "true",
            "EVA_CONTINUITY_ENABLED": "true",
            "EVA_ORCHESTRATOR_SCORING": "true",
            "EVA_FRACTAL_TRACE_ENABLED": "true",
            "EVA_LEARNING_ENGINE": "true",
            "EVA_CONTEXT_COMPRESSOR": "true",
            "EVA_SEMANTIC_MEMORY": "true",
        }
        for key, value in toggles.items():
            STORE.set_kv(key, value)
        STORE.set_kv("pioneer_mode_enabled", "true")
        self.memory_core.remember("identity_memory", "Modo pionero EVA", "Modo pionero activado con memoria, continuidad, scoring, fractal, aprendizaje y compresor.", ["pioneer"], "pioneer_mode", 5, 0.9)
        return "\n".join([
            "Modo pionero activado.",
            "- MemoryCore: activo" if SETTINGS.memory_core_enabled else "- MemoryCore: pendiente reinicio/env",
            "- Continuidad: activa" if SETTINGS.continuity_enabled else "- Continuidad: pendiente reinicio/env",
            "- Scoring orquestador: activo" if SETTINGS.orchestrator_scoring else "- Scoring: pendiente reinicio/env",
            "- Traza fractal: activa" if SETTINGS.fractal_trace_enabled else "- Traza fractal: pendiente reinicio/env",
            "No se tocaron claves API ni secretos.",
        ])

    def eva_doctor(self) -> str:
        try:
            from eva_core.diagnostics import eva_doctor_report

            return eva_doctor_report(
                SETTINGS,
                STORE,
                lambda: self.ollama.health(),
                self.error_summary,
                self._is_transient_error,
                SEMANTIC_MEMORY is not None and SETTINGS.semantic_memory,
                clean_text,
            )
        except Exception:
            pass
        checks: List[str] = ["Doctor EVA Pioneer:"]
        try:
            STORE.query("SELECT 1")
            checks.append("- SQLite: OK")
            for table in ("eva_memory_items", "eva_user_model", "eva_knowledge_graph", "eva_feedback"):
                STORE.query(f"SELECT COUNT(*) AS n FROM {table}")
                checks.append(f"- Tabla {table}: OK")
        except Exception as exc:
            checks.append(f"- SQLite/tablas: ERROR {exc}")
        checks.extend([
            f"- Telegram token: {'OK' if SETTINGS.telegram_token else 'FALTA'}",
            f"- Owner IDs: {'OK' if SETTINGS.owner_user_ids else 'FALTA'}",
            f"- Ollama: {clean_text(self.ollama.health(), 260)}",
            f"- Gemini: {'configurado' if SETTINGS.gemini_api_key else 'opcional/no configurado'}",
            f"- Groq: {'configurado' if SETTINGS.groq_api_key else 'opcional/no configurado'}",
            f"- OpenRouter: {'configurado' if SETTINGS.openrouter_api_key else 'opcional/no configurado'}",
            f"- Memoria semantica: {'OK' if SEMANTIC_MEMORY is not None and SETTINGS.semantic_memory else 'fallback'}",
            f"- Embeddings MemoryCore: {'activos' if SETTINGS.embeddings_enabled else 'apagados/opcional'}",
            f"- Sandbox estricto: {SETTINGS.sandbox_strict}",
            f"- EVA_HOME: {SETTINGS.home}",
            f"- Backups dir: {(SETTINGS.home / 'backups').exists()}",
        ])
        summary = self.error_summary(hours=6)
        checks.append(
            f"- Errores recientes 6h: {summary['recent']} "
            f"(accionables {summary['actionable']}, transitorios/red {summary['transient']})"
        )
        errors = STORE.query("SELECT ts,where_name,error FROM errors ORDER BY id DESC LIMIT 3")
        for row in errors:
            kind = "transitorio" if self._is_transient_error(str(row["where_name"]), str(row["error"])) else "accionable"
            checks.append(f"  {row['ts']} [{row['where_name']}] ({kind}) {clean_text(row['error'], 180)}")
        checks.append("Siguiente mejora recomendada: usar /nexus objetivo antes de acciones amplias y /feedback 1-5 despues de respuestas clave.")
        return "\n".join(checks)

    def architecture_doctor(self) -> str:
        try:
            from eva_core.diagnostics import architecture_doctor_report

            return architecture_doctor_report(
                Path(__file__).resolve(),
                APP_VERSION,
                SETTINGS,
                STORE,
                COMMAND_REGISTRY,
                clean_text,
            )
        except Exception:
            pass
        source_path = Path(__file__).resolve()
        source = source_path.read_text(encoding="utf-8", errors="ignore")
        try:
            tree = ast.parse(source)
            classes = sum(1 for node in ast.walk(tree) if isinstance(node, ast.ClassDef))
            funcs = sum(1 for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))
        except Exception:
            classes = funcs = -1
        db_path = SETTINGS.home / "state" / "eva.sqlite3"
        tables: List[str] = []
        index_rows: List[str] = []
        counts: Dict[str, int] = {}
        with STORE.lock:
            rows = STORE.conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
            tables = [str(row["name"]) for row in rows]
            for table in tables:
                if table == "sqlite_sequence":
                    continue
                with contextlib.suppress(Exception):
                    counts[table] = int(STORE.conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"])
                with contextlib.suppress(Exception):
                    indexes = [str(idx["name"]) for idx in STORE.conn.execute(f"PRAGMA index_list({table})").fetchall()]
                    if indexes:
                        index_rows.append(f"- {table}: " + ", ".join(indexes[:8]))
        required = {
            "idx_messages_user_id_id",
            "idx_memories_user_id_id",
            "idx_events_kind_id",
            "idx_errors_ts_where",
            "idx_eva_memory_items_type_importance_id",
            "idx_eva_user_model_user_key",
        }
        existing = set()
        with STORE.lock:
            existing = {str(row["name"]) for row in STORE.conn.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        missing = sorted(required - existing)
        risks = []
        if source.count("\n") > 10_000:
            risks.append("archivo_principal_monolitico")
        if counts.get("memories", 0) > 800 or counts.get("eva_memory_items", 0) > 800:
            risks.append("memoria_lineal_cerca_de_limite")
        if missing:
            risks.append("indices_requeridos_faltantes")
        if STORE.busy_timeout_ms() < 5000:
            risks.append("busy_timeout_bajo")
        if len(COMMAND_REGISTRY) < 8:
            risks.append("registro_de_comandos_incompleto")
        return clean_text(
            "\n".join([
                f"Architecture Doctor EVA {APP_VERSION}:",
                f"- Archivo principal: {source_path.name} | {source.count(chr(10)) + 1} lineas | {source_path.stat().st_size} bytes",
                f"- Clases aprox: {classes}",
                f"- Funciones aprox: {funcs}",
                f"- DB: {db_path} | {db_path.stat().st_size if db_path.exists() else 0} bytes",
                f"- busy_timeout: {STORE.busy_timeout_ms()} ms",
                f"- Tablas SQLite: {len(tables)}",
                f"- Command registry: {len(COMMAND_REGISTRY)} comandos registrados",
                "",
                "Conteos clave:",
                f"- memories: {counts.get('memories', 0)}",
                f"- eva_memory_items: {counts.get('eva_memory_items', 0)}",
                f"- messages: {counts.get('messages', 0)}",
                f"- events: {counts.get('events', 0)}",
                f"- errors: {counts.get('errors', 0)}",
                f"- eva_feedback: {counts.get('eva_feedback', 0)}",
                "",
                "Indices existentes:",
                "\n".join(index_rows[:24]) if index_rows else "- Sin indices secundarios detectados.",
                "",
                "Indices requeridos faltantes:",
                "- " + ", ".join(missing) if missing else "- Ninguno.",
                "",
                "Riesgos detectados:",
                "- " + ", ".join(risks) if risks else "- Sin riesgos arquitectonicos inmediatos en checks automaticos.",
                "",
                "Siguiente fase recomendada:",
                "- Migrar command() a registry por lotes, mover memoria/docs a servicios separados y agregar FTS5/vector index incremental.",
            ]),
            SETTINGS.max_answer_chars,
        )


    def thread_recall(self, user_id: int, query: str = "", limit: int = 6) -> str:
        query = clean_text(query or "hilo conversacion contexto pendiente decisiones", 800)
        memories = self.memory.search(query, limit, user_id=user_id or None, include_all=is_admin(user_id) if user_id else True)
        summaries = STORE.query(
            "SELECT content FROM memories WHERE (user_id=? OR user_id IS NULL) AND content LIKE ? ORDER BY id DESC LIMIT 3",
            [user_id, "%[RESUMEN_CONVERSACION]%"],
        ) if user_id else []
        recent = self.memory.recent_messages(user_id, 8) if user_id else []
        knowledge = ""
        with contextlib.suppress(Exception):
            knowledge = self.knowledge_graph.summary_for_prompt(query, 5) if hasattr(self.knowledge_graph, "summary_for_prompt") else self.knowledge_graph.search_related(query)
        user_model = ""
        with contextlib.suppress(Exception):
            user_model = self.manuel_model.summary_for_prompt(1200, user_id)
        parts = []
        if user_model:
            parts.append("MODELO DINAMICO:\n" + user_model)
        if knowledge:
            parts.append("GRAFO DE CONOCIMIENTO:\n" + knowledge)
        if summaries:
            parts.append("RESUMENES DEL HILO:\n" + "\n".join(clean_text(row["content"], 1200) for row in summaries))
        if recent:
            parts.append("MENSAJES RECIENTES:\n" + "\n".join(recent))
        if memories:
            parts.append("MEMORIA RELACIONADA:\n" + "\n".join(memories))
        return clean_text("\n\n".join(parts), 5000)

    def thread_status(self, user_id: int, query: str = "") -> str:
        total = STORE.query("SELECT COUNT(*) AS n FROM messages WHERE user_id=?", [user_id])[0]["n"]
        summaries = STORE.query(
            "SELECT COUNT(*) AS n FROM memories WHERE (user_id=? OR user_id IS NULL) AND content LIKE ?",
            [user_id, "%[RESUMEN_CONVERSACION]%"],
        )[0]["n"]
        compressor = "activo" if self.context_compressor is not None and SETTINGS.context_compressor else "apagado"
        semantic = SEMANTIC_MEMORY.status() if SEMANTIC_MEMORY is not None else "Memoria semantica: modulo no cargado"
        recall = self.thread_recall(user_id, query, limit=5)
        return clean_text(
            "\n".join([
                "Estado del hilo EVA:",
                f"- Mensajes guardados contigo: {total}",
                f"- Resumenes compactados: {summaries}",
                f"- Compresor de contexto: {compressor} (umbral {SETTINGS.context_compress_threshold})",
                f"- {semantic}",
                "",
                "Contexto que EVA recupera ahora:",
                recall or "Sin contexto recuperado todavia.",
            ]),
            SETTINGS.max_answer_chars,
        )

    def intent_status(self) -> str:
        return "\n".join([
            "Router natural EVA:",
            "- Reflejos deterministicos: memoria/hilo, Alexa target, red local, seguridad, ideas, agentes, hogar, camaras y PC.",
            "- Router LLM JSON: activo; confianza minima 0.55.",
            "- Regla: primero rutas seguras y verificables; luego agente/LLM si no hay comando claro.",
            "- Ollama queda como respaldo local cuando cloud/API no responden segun la configuracion actual.",
        ])

    def lan_scan(self) -> str:
        if os.name != "nt":
            return "Escaneo LAN pasivo implementado para Windows con arp -a."
        try:
            proc = subprocess.run(
                ["arp", "-a"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=20,
                creationflags=WINDOWS_NO_WINDOW,
            )
            out = clean_text(proc.stdout or "", 7000)
            entries = []
            for line in out.splitlines():
                m = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-fA-F-]{11,17})\s+(\w+)", line)
                if m:
                    entries.append(f"- {m.group(1)} | {m.group(2)} | {m.group(3)}")
            STORE.event("lan.scan", {"count": len(entries)})
            if entries:
                return "Mapa LAN pasivo (tabla ARP de Windows, sin atacar ni escanear puertos):\n" + "\n".join(entries[:80])
            return "No encontre equipos en ARP ahora. Abre dispositivos/red o usa /connectivity_status para revisar adaptadores.\n\nSalida arp:\n" + out
        except Exception as exc:
            STORE.error("lan.scan", exc)
            return f"No pude leer ARP: {exc}"

    def ideas(self, user_id: int, focus: str = "") -> str:
        focus = clean_text(focus or "mejoras utiles para EVA y la casa conectada", 1200)
        mesh = self.mesh.suggestions_list()
        learning = self.learning.report() if self.learning is not None else "Motor de aprendizaje no cargado."
        context = clean_text(self.thread_recall(user_id, focus, limit=4) + "\n\n" + mesh + "\n\n" + learning, 5000)
        prompt = (
            "Genera ideas proactivas realistas para Manuel. No inventes dispositivos ni ejecuciones. "
            "Cada idea debe decir: accion posible, beneficio y comando real de EVA para probarla.\n\n"
            f"Enfoque: {focus}"
        )
        result = self.agent_fast("EVA_IDEAS", "creatividad operativa verificable", prompt, context, 0.45, 2200)
        self.memory.save("EVA", "Ideas proactivas generadas: " + clean_text(result, 1800), user_id, ["ideas", "proactive"])
        return clean_text("Ideas proactivas EVA:\n\n" + result, SETTINGS.max_answer_chars)

    def security_audit(self) -> str:
        return self.security_auditor.report(self)

    def mobile_setup(self) -> str:
        ips: List[str] = []
        with contextlib.suppress(Exception):
            for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
                if ip and not ip.startswith("127.") and ":" not in ip:
                    ips.append(ip)
        with contextlib.suppress(Exception):
            proc = subprocess.run(["ipconfig"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=10, creationflags=WINDOWS_NO_WINDOW)
            for ip in re.findall(r"IPv4[^\r\n:]*:\s*([0-9.]+)", proc.stdout or ""):
                if ip and not ip.startswith("127.") and ip not in ips:
                    ips.append(ip)
        token = get_pc_web_token()
        urls = [f"http://{ip}:{SETTINGS.health_port}/mobile?token={token}" for ip in ips[:4]]
        local_url = f"http://127.0.0.1:{SETTINGS.health_port}/mobile?token={token}"
        lines = [
            "EVA Mobile iPhone:",
            f"- Carpeta aislada: {Path(__file__).resolve().parent.parent / 'EVA_NEXUS_MOBILE_IOS'}",
            f"- Token web: {token}",
            f"- URL local PC: {local_url}",
        ]
        if urls:
            lines.append("- URLs posibles en tu WiFi:")
            lines.extend(f"  {url}" for url in urls)
        if SETTINGS.health_host in {"127.0.0.1", "localhost"}:
            lines.append("- Aviso: el servidor PC esta ligado a localhost. Para iPhone, cambia EVA_HEALTH_HOST=0.0.0.0 y reinicia EVA; /pc/chat remoto exige este token.")
        lines.append("- En iPhone abre la URL, guarda token si lo pide y usa Compartir > Agregar a pantalla de inicio.")
        lines.append("- Para datos moviles u otra WiFi usa /mobile_remote: iPhone necesita HTTPS para camara, microfono, sensores y ubicacion.")
        lines.append("- Sensores disponibles en EVA Mobile: ubicacion, camara, nota de voz y orientacion, siempre con permiso explicito del telefono.")
        return "\n".join(lines)

    def mobile_remote(self) -> str:
        tunnel_script = Path(__file__).resolve().parent.parent / "EVA_NEXUS_MOBILE_IOS" / "START_CLOUDFLARE_TUNNEL.ps1"
        tailscale_doc = Path(__file__).resolve().parent.parent / "EVA_NEXUS_MOBILE_IOS" / "REMOTE_ACCESS.md"
        return "\n".join([
            "EVA Mobile fuera de casa:",
            "- Misma WiFi: abre la URL LAN que da /mobile_setup. El servidor ya debe escuchar en 0.0.0.0 y exige token web.",
            "- Datos moviles u otra WiFi, opcion privada recomendada: Tailscale en Windows + iPhone. EVA queda accesible por IP/MagicDNS de tu tailnet y sigue protegida por token.",
            "- Datos moviles u otra WiFi, opcion rapida HTTPS: Cloudflare Quick Tunnel hacia http://127.0.0.1:8787. Es temporal; comparte solo contigo la URL y conserva el token.",
            f"- Script Cloudflare: {tunnel_script}",
            f"- Guia local: {tailscale_doc}",
            "- Nota tecnica: camara, microfono, orientacion y ubicacion del iPhone requieren HTTPS o localhost; por eso para sensores completos no sirve un HTTP plano desde datos moviles.",
        ])

    def mobile_link(self) -> str:
        return self.mobile_setup() + "\n\nComando rapido: /mobile_remote para usar EVA Mobile con datos moviles u otra WiFi."

    def mobile_sensors(self) -> str:
        rows = STORE.query(
            "SELECT ts, kind, data FROM events WHERE kind LIKE 'mobile.%' ORDER BY id DESC LIMIT 8"
        )
        lines = [
            "EVA Mobile sentidos autorizados:",
            "- Texto/comandos: /pc/chat desde el iPhone.",
            "- Vista: boton Camara en EVA Mobile envia una captura real y EVA la analiza con Vision si Gemini esta configurado.",
            "- Voz/oido: boton Audio graba una nota de voz con permiso, EVA la transcribe y puede responder.",
            "- Ubicacion: boton Ubicacion envia coordenadas autorizadas por iOS.",
            "- Sensores: boton Orientacion envia alpha/beta/gamma del telefono cuando iOS lo permite.",
            "- Seguridad: cada envio exige token web; acciones de riesgo siguen requiriendo confirmacion.",
            "",
            "Eventos recientes:",
        ]
        if not rows:
            lines.append("- Sin eventos moviles guardados todavia.")
        for row in rows:
            data = {}
            with contextlib.suppress(Exception):
                data = json.loads(row["data"] or "{}")
            summary = clean_text(json.dumps(data, ensure_ascii=False), 180)
            lines.append(f"- {row['ts']} {row['kind']}: {summary}")
        return "\n".join(lines)

    def agent_bridges_status(self) -> str:
        try:
            ruflo_daemon = self.ruflo.status() if self.ruflo.available() else "Ruflo no disponible."
        except Exception as exc:
            ruflo_daemon = f"Ruflo daemon: ERROR {exc}"
        return "\n\n".join([
            f"Puentes agenticos EVA {APP_VERSION}:",
            "OpenClaw:\n" + clean_text(self.openclaw.status(live=False), 1800),
            "Ruflo:\n"
            + "\n".join([
                f"- Disponible: {self.ruflo.available()}",
                f"- Workspace: {self.ruflo.workspace}",
                f"- Daemon: {clean_text(ruflo_daemon, 900)}",
            ]),
            "Home Assistant:\n" + clean_text(self.home.status(live=True), 1400),
            "Google Workspace:\n" + clean_text(self.google_workspace.status(live=False), 1600),
            "Aider:\n" + clean_text(self.aider.status(live=True), 1200),
            "Project Studio:\n" + clean_text(self.projects.list_projects(), 1200),
            "Action Work:\n" + clean_text(self.action_work.list(5), 1200),
            "Regla: si Manuel pide una tarea natural, EVA preserva el texto completo y lo entrega al puente correcto; no ejecuta comandos vacios.",
        ])

    def agent_contracts(self) -> str:
        return "\n".join([
            f"Contratos anti-alucinacion de agentes EVA {APP_VERSION}:",
            AGENT_COLLABORATION_PROTOCOL,
            "- OpenClaw: solo reporta como ejecutado lo que devuelva el gateway/CLI real. Si no hay respuesta, entrega [NO_EJECUTADO] o estado del puente.",
            "- Aider: trabaja dentro de EVA_HOME/code_projects o workspace permitido; timeout acotado; reporte guardado; no escribe fuera de EVA_HOME.",
            "- Ruflo: usa CLI real si existe; si falta, activa fallback interno PLAN/RESEARCH/CODE/AUDIT marcado como fallback, sin fingir Ruflo externo.",
            "- Project Studio: planifica, crea archivos reales, valida py_compile/unittest/npm cuando aplica y guarda EVA_PROJECT_REPORT.md.",
            "- Home Assistant/Alexa/camara: solo llama APIs configuradas. Si la API no expone camara Echo/app Alexa, EVA usa Eoolii/Home Assistant y lo declara.",
            "- Google Workspace: Gmail/Calendar/Drive requieren dependencias y OAuth/service account reales; si faltan, EVA lo marca como pendiente.",
            "- Router natural: conserva el texto completo de Manuel como objetivo; no reduce una tarea a un comando vacio.",
            "- Evidencia obligatoria: cada ruta guarda evento en SQLite y devuelve ruta, limite o reporte cuando hay accion real.",
        ])

    def agent_sync(self, rest: str = "") -> str:
        live = "live" in normalize_for_search(rest) or "real" in normalize_for_search(rest)
        STORE.set_kv("agent_coherence_enabled", "true")
        recent = STORE.query("SELECT ts,data FROM events WHERE kind='orchestrator.route' ORDER BY id DESC LIMIT 6")
        routes: List[str] = []
        for row in recent:
            payload: Dict[str, Any] = {}
            with contextlib.suppress(Exception):
                payload = json.loads(row["data"] or "{}")
            routes.append(f"- {row['ts']} route={payload.get('route', '?')} objective={clean_text(str(payload.get('objective', '')), 120)}")
        if not routes:
            routes.append("- Sin rutas recientes registradas todavia.")
        report = "\n\n".join([
            f"Sincronizacion agentica EVA {APP_VERSION}:",
            time_context_text(),
            "Estado de coordinacion: activo.",
            self.agent_contracts(),
            "Puentes actuales:\n" + clean_text(self.agent_bridges_status(), 4200),
            "Rutas recientes:\n" + "\n".join(routes),
            "Ajuste aplicado: agent_coherence_enabled=true.",
            "Lectura operativa: EVA primero elige puente real, luego ejecuta, valida y reporta. Si falta una API o un dispositivo, no lo inventa.",
        ])
        STORE.event("agent.sync", {"live": live, "version": APP_VERSION})
        return clean_text(report, SETTINGS.max_answer_chars)

    @staticmethod
    def _agent_collaboration_decision(raw: str, route_names: Sequence[str]) -> Dict[str, Any]:
        low = normalize_for_search(raw)
        routes = {str(item).lower() for item in route_names}
        mentioned: List[str] = []

        def add_mentioned(agent: str) -> None:
            if agent not in mentioned:
                mentioned.append(agent)

        if re.search(r"\b(openclaw|claw)\b", low):
            add_mentioned("openclaw")
        if re.search(r"\b(ruflo|swarm|hive|enjambre)\b", low):
            add_mentioned("ruflo")
        if re.search(r"\b(aider)\b", low):
            add_mentioned("aider")

        code_task = bool(re.search(
            r"\b(aider|codigo|script|bug|bugs|repo|repositorio|frontend|backend|python|javascript|html|css|archivo|programa|proyecto|app|aplicacion)\b",
            low,
        ))
        multi_task = bool(re.search(
            r"\b(ruflo|swarm|hive|enjambre|multiagente|equipo\s+de\s+agentes|varios\s+agentes|paralelo|divide|subtareas|audita|investiga)\b",
            low,
        ))
        combined = bool(re.search(
            r"\b(todos|juntos|en\s+conjunto|combinad[oa]s?|coordinad[oa]s?|usa\s+todo|usar\s+todo|todas\s+tus\s+habilidades|todas\s+sus\s+habilidades|si\s+es\s+necesario|cuando\s+haga\s+falta)\b",
            low,
        )) or len(mentioned) >= 2
        plan_only = OpenClawBridge.plan_only_requested(raw)

        sequence: List[str] = []

        def add(agent: str) -> None:
            if agent not in sequence:
                sequence.append(agent)

        if plan_only:
            add("openclaw")
            reserved = [agent for agent in ("ruflo", "aider") if agent in mentioned or combined or (agent == "aider" and code_task) or (agent == "ruflo" and multi_task)]
            return {
                "sequence": sequence,
                "reserved": reserved,
                "mode": "plan_only",
                "reason": "el objetivo pide plan/analisis sin ejecucion; OpenClaw coordina y deja Ruflo/Aider reservados si hacen falta",
            }

        if combined:
            add("openclaw")
            if multi_task or "ruflo" in mentioned or "ruflo" in routes or re.search(r"\b(agentes|investiga|audita|divide|planifica)\b", low):
                add("ruflo")
            if code_task or "aider" in mentioned or "aider" in routes:
                add("aider")
            for agent in mentioned:
                add(agent)
            return {
                "sequence": sequence or ["openclaw"],
                "reserved": [],
                "mode": "coordinated",
                "reason": "objetivo pide agentes coordinados; OpenClaw guia, Ruflo divide cuando aporta y Aider entra para codigo/repositorio",
            }

        if multi_task or ("ruflo" in routes and re.search(r"\b(agentes|divide|investiga|audita|planifica)\b", low)):
            add("ruflo")
            reason = "objetivo multiagente/paralelo: Ruflo divide PLAN/RESEARCH/EXECUTE/AUDIT"
        elif code_task:
            add("aider")
            reason = "objetivo de codigo/repositorio: Aider es el agente especializado"
        else:
            add("openclaw")
            reason = "objetivo general: OpenClaw coordina plan, ejecucion posible, auditoria y reporte"
        return {"sequence": sequence, "reserved": [], "mode": "specialized", "reason": reason}

    def _run_agent_worker(self, agent: str, user_id: int, objective: str) -> str:
        if agent == "aider":
            return self.aider.run(objective, timeout=SETTINGS.project_aider_timeout)
        if agent == "ruflo":
            return self.ruflo.run(
                objective,
                lambda p: self.llm([{"role": "user", "content": p}], temperature=0.2, max_tokens=SETTINGS.agent_num_predict),
                mode="ruflo",
            )
        return self.openclaw.run(self, user_id, objective)

    def agent_collaboration(self, user_id: int, objective: str) -> str:
        raw = clean_text(objective or "", 8000).strip()
        if not raw:
            return "Uso: pide una tarea concreta para coordinar agentes."
        routes = self.mesh.cognitive_routes(self, user_id, raw, limit=6, persist=True)
        route_names = [str(item.get("route", "")) for item in routes]
        decision = self._agent_collaboration_decision(raw, route_names)
        sequence = list(decision.get("sequence") or ["openclaw"])
        reserved = list(decision.get("reserved") or [])
        reason = str(decision.get("reason") or "seleccion agentica")
        mode = str(decision.get("mode") or "specialized")
        header = [
            f"Colaboracion de agentes EVA {APP_VERSION}:",
            f"- Objetivo: {raw[:500]}",
            f"- Modo: {mode}",
            f"- Agentes usados: {' -> '.join(sequence)}",
            f"- Motivo: {reason}",
            "- Protocolo: analysis -> simulation -> planning -> execution -> verify -> learn.",
            "- Regla: no se finge ejecucion; si el puente real falla, se declara y se usa fallback marcado.",
        ]
        if reserved:
            header.append("- Agentes reservados: " + ", ".join(reserved))
        header.append("")
        agent_outputs: List[str] = []
        overall_ok = True
        try:
            for index, agent in enumerate(sequence, start=1):
                agent_objective = raw
                if len(sequence) > 1 and agent == "openclaw" and not OpenClawBridge.plan_only_requested(raw):
                    agent_objective = (
                        "Coordina esta tarea como agente guia de EVA. No modifiques archivos ni ejecutes cambios directos "
                        "en esta etapa; prepara handoff verificable para Ruflo/Aider si aportan.\n\n"
                        f"Objetivo original:\n{raw}"
                    )
                elif agent_outputs:
                    handoff = clean_text("\n\n".join(agent_outputs), 3000)
                    agent_objective = f"{raw}\n\nContexto previo de coordinacion EVA:\n{handoff}"
                result = self._run_agent_worker(agent, user_id, agent_objective)
                ok = bool(result) and not re.search(
                    r"\b(ERROR|Traceback|No pude|NO_EJECUTADO|fallo|no disponible)\b",
                    str(result),
                    flags=re.IGNORECASE,
                )
                if agent == "openclaw" and len(sequence) > 1 and "OpenClaw plan-only EVA" in str(result):
                    ok = True
                overall_ok = overall_ok and ok
                self.mesh.learn_route_result(raw, agent, ok, clean_text(str(result), 600))
                agent_outputs.append(f"AGENTE {index} {agent.upper()}:\n{clean_text(str(result), 5200)}")
            STORE.event("agent.collaboration", {"decision": "+".join(sequence), "ok": overall_ok, "objective": raw[:500], "mode": mode})
            return clean_text("\n".join(header + agent_outputs), SETTINGS.max_answer_chars)
        except Exception as exc:
            STORE.error("agent.collaboration", exc)
            failed_agent = sequence[len(agent_outputs)] if len(agent_outputs) < len(sequence) else sequence[-1]
            self.mesh.learn_route_result(raw, failed_agent, False, str(exc))
            return clean_text("\n".join(header + agent_outputs + [f"ERROR coordinando agentes ({failed_agent}): {exc}"]), SETTINGS.max_answer_chars)

    def autonomy_boost(self, rest: str = "") -> str:
        STORE.set_kv("proactive_sense_enabled", "true")
        STORE.set_kv("camera_watch_enabled", "true")
        STORE.set_kv("agent_coherence_enabled", "true")
        STORE.set_kv("echo_target_name", "this device")
        STORE.set_kv("echo_body_enabled", "false")
        STORE.set_kv("echo_autonomy_enabled", "false")
        STORE.event("autonomy.boost", {"version": APP_VERSION, "mode": "safe_mobile_alexa"})
        scan = self.mesh.scan(self, live=False)
        mind = self.mesh.cognitive_map(self, owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0), rest or "mejorar autonomia segura de EVA, conexiones entre habilidades, agentes y autoreparacion")
        return "\n\n".join([
            f"Autonomia segura EVA {APP_VERSION} reforzada:",
            "- Proactividad mesh: activa.",
            "- Malla cognitiva: activa con rutas objetivo -> habilidades -> herramientas -> verificacion.",
            "- Vigilancia de camara: activa con ventana de tiempo real configurada.",
            "- Coordinacion de agentes: activa con contratos anti-alucinacion.",
            "- Alexa: modo celular seleccionado; Echo Show queda pausado como requisito.",
            "- Voz automatica Alexa: apagada hasta que /echo habla funcione en el celular.",
            "- Avisos proactivos Alexa: apagados hasta prueba manual correcta.",
            "- Actualizaciones: EVA solo propone candidatos y pide confirmacion antes de instalar.",
            "",
            "Verificacion mesh:",
            clean_text(scan, 2400),
            "",
            "Autonomy Governor:",
            clean_text(self.autonomy_governor.status_text(self, owner_id() or 0, rest), 2200),
            "",
            "Mapa cognitivo:",
            clean_text(mind, 2600),
            "",
            "Pruebas recomendadas:",
            "/mind mejorar autonomia de EVA",
            "/autonomia_status",
            "/autonomia_run mejora autonomia segura de EVA",
            "/self_audit",
            "/agent_sync",
            "/echo_devices",
            "/echo habla EVA conectada al celular",
            "/camera_watch now",
            "/proactive_sense now",
        ])

    def camera_diagnostics(self) -> str:
        recent_errors = STORE.query(
            "SELECT ts,where_name,error FROM errors WHERE where_name LIKE ? OR error LIKE ? OR error LIKE ? ORDER BY id DESC LIMIT 3",
            ["%eoolii%", "%camera%", "%camara%"],
        )
        home_cameras = "Home Assistant no configurado."
        if self.home.configured():
            try:
                home_cameras = clean_text(self.home.entities("camera"), 900)
            except Exception as exc:
                home_cameras = f"Error leyendo entidades camera.*: {exc}"
        live_probe = "pendiente"
        if self.eoolii.configured():
            try:
                live = self.eoolii.live()
                live_probe = "OK enlace temporal generado" if "http" in live.lower() else clean_text(live, 300)
            except Exception as exc:
                live_probe = f"ERROR {exc}"
        last_result = STORE.get_kv("camera_watch_last_result", "")
        lines = [
            f"Diagnostico camara EVA {APP_VERSION}:",
            time_context_text(),
            "",
            "Eoolii/Closeli:",
            clean_text(self.eoolii.device_status(), 1200),
            f"- Scripts eventos: {'OK' if self.eoolii._events_ready() else 'pendiente'}",
            f"- Vigilancia: {'activa' if self.eoolii.watch_enabled() else 'apagada'}",
            f"- Ventana tiempo real: ultimos {SETTINGS.camera_alert_realtime_minutes} min",
            f"- Ultimo ciclo: {STORE.get_kv('camera_watch_last_local', 'sin ejecucion registrada')}",
            f"- Ultimo resultado: {clean_text(last_result, 700) if last_result else 'pendiente'}",
            f"- Live probe: {live_probe}",
            "",
            "Home Assistant camera.*:",
            home_cameras,
        ]
        if recent_errors:
            lines.append("")
            lines.append("Errores recientes relacionados:")
            for row in recent_errors:
                lines.append(f"- {row['ts']} [{row['where_name']}] {clean_text(row['error'], 220)}")
        else:
            lines.append("")
            lines.append("Errores recientes relacionados: ninguno.")
        lines.append("")
        lines.append("Lectura: si live probe esta OK pero eventos dice 'sin alertas recientes', la camara esta viva y no hubo evento nuevo en la ventana real.")
        return "\n".join(lines)

    def connections_status(self) -> str:
        return "\n\n".join([
            f"Conexiones EVA {APP_VERSION}",
            time_context_text(),
            "Mapa rapido:\n" + clean_text(self.capability_map(), 1800),
            "Puentes:\n" + clean_text(self.agent_bridges_status(), 3600),
            "Camara/alertas:\n" + clean_text(self.camera_diagnostics(), 2200),
        ])

    def capability_map(self) -> str:
        rows = [
            ("fecha/hora/contexto temporal", "/time | reloj interno en prompts/agentes", "OK"),
            ("conexiones/puentes vivos", "/connections | /agent_bridges | /camera_diag", "OK"),
            ("trabajo autonomo completo", "/work objetivo | /work_status | /confirm id", "OK" if SETTINGS.action_work_enabled else "desactivado"),
            ("camara/seguridad/personas", "/camera_analyze texto | /camara live", "OK" if self.eoolii.configured() or self.home.configured() else "pendiente"),
            ("hogar/luces/dispositivos", "/ha texto | /ha_entities | /ha_call", "OK" if self.home.configured() else "pendiente token/url"),
            ("Alexa Body voz/pantalla/celular", "/alexa_mobile | /echo habla|alerta|muestra | /echo_target", "OK" if self.echo.alexa_configured() or SETTINGS.echo_ha_notify_service else "pendiente auth/notify"),
            ("Google Gmail/Calendar/Drive", "/google_status | /gmail_status | /calendar_status | /drive_status", "OK" if self.google_workspace.configured() and self.google_workspace.dependencies_ready() else "pendiente OAuth/deps"),
            ("proyectos completos", "/project_build objetivo | /project_status nombre | /project_run nombre", "OK"),
            ("codigo/proyecto/bugs", "/aider objetivo | /code_agent objetivo", "OK" if SETTINGS.aider_enabled else "desactivado"),
            ("agentes swarm/hive", "/ruflo objetivo | /swarm objetivo | /hive objetivo", "OK" if self.ruflo.available() else "fallback interno"),
            ("agente autonomo general", "/claw objetivo | /openclaw objetivo", "OK" if self.openclaw.mode() != "disabled" else "desactivado"),
            ("PC local", "/pc_status | /screenshot | /pc_click | /pc_type", "OK" if SETTINGS.pc_control_enabled else "desactivado"),
            ("red/dispositivos cercanos", "/connectivity_status | /wifi_scan | /bluetooth_devices | /phone_link | /lan_scan", "OK Windows"),
            ("iPhone/sensores", "/mobile_link | /mobile_sensors | /pc/mobile_event", "OK PWA/token"),
            ("web/documentos", "/research | /fetch | /docs | /scan", "OK"),
            ("memoria/hilo", "/thread_status | /thread_recall | /semantic_status", "OK cache semantica"),
            ("orquestacion fractal", "/orchestrator objetivo | /fractal objetivo", "OK scoring" if SETTINGS.orchestrator_scoring else "legacy"),
            ("defensa/auditoria", "/security_audit | /doctor | /repair", "OK"),
        ]
        lines = [
            f"Mapa de capacidades reales EVA {APP_VERSION}:",
            "Formato: intencion -> comando real -> estado.",
            "",
        ]
        for intent, command, state in rows:
            lines.append(f"- {intent}: {command} [{state}]")
        lines.extend([
            "",
            "Politica anti-alucinacion:",
            "- EVA no declara una accion como hecha si no llamo una herramienta real.",
            "- Si falta configuracion, devuelve el paso exacto y no inventa resultado.",
            "- Acciones destructivas, credenciales, sistema y dispositivos sensibles requieren alcance claro de Manuel/admin.",
        ])
        return "\n".join(lines)

    def tool_orchestration_status(self) -> str:
        protected = len([cmd for cmd in self.admin_only_commands if cmd.startswith("/")])
        return "\n\n".join([
            f"Orquestador natural EVA {APP_VERSION}:",
            "\n".join([
                "- Estado: activo en lenguaje natural y comandos slash.",
                f"- Comandos admin protegidos: {protected}",
                f"- Scoring de rutas: {'activo' if SETTINGS.orchestrator_scoring else 'apagado'}; traza fractal: {'activa' if SETTINGS.fractal_trace_enabled else 'apagada'}.",
                "- Prioridad: reflejos deterministicos -> scoring de rutas reales -> router LLM JSON -> respuesta normal.",
                "- Regla: conservar el texto de Manuel como argumento; nunca ejecutar /camara, /ha, /aider, /claw o /ruflo vacios si habia una tarea concreta.",
                "- Ollama queda como respaldo local si los proveedores cloud/API no responden.",
            ]),
            self.capability_map(),
            "Puentes vivos:\n" + clean_text(self.agent_bridges_status(), 3000),
        ])

    def orchestration_candidates(self, user_id: int, objective: str) -> List[Dict[str, Any]]:
        raw = clean_text(objective or "", 5000)
        low = normalize_for_search(raw)
        try:
            from eva_core.orchestrator import build_orchestration_candidates

            memory_hints = ""
            try:
                memory_hints = "\n".join(self.memory.search(raw, limit=3, user_id=user_id))
            except Exception as exc:
                STORE.error("orchestrator.semantic_hints", exc)
            readiness = {
                "camera": self.eoolii.configured() or self.home.configured(),
                "home_assistant": self.home.configured(),
                "echo": self.echo.alexa_configured() or bool(SETTINGS.echo_ha_notify_service),
                "project_studio": True,
                "aider": SETTINGS.aider_enabled,
                "ruflo": self.ruflo.available(),
                "openclaw": self.openclaw.mode() != "disabled",
                "connectivity": True,
                "research": True,
                "security": True,
                "agent_sync": True,
                "agent_task": True,
                "fractal_trace": SETTINGS.fractal_trace_enabled,
                "action_work": SETTINGS.action_work_enabled,
            }
            return build_orchestration_candidates(raw, readiness, memory_hints, SETTINGS.orchestrator_scoring)
        except Exception:
            pass
        candidates: List[Dict[str, Any]] = []

        def add(route: str, detail: str, command: str, patterns: Sequence[Tuple[str, int]], ready: bool = True) -> None:
            hits: List[str] = []
            score = 0
            for pattern, weight in patterns:
                if re.search(pattern, low):
                    hits.append(pattern)
                    score += int(weight)
            if score <= 0:
                return
            if ready:
                score += 2
            else:
                score -= 3
            candidates.append({
                "route": route,
                "score": score,
                "detail": detail,
                "command": command,
                "ready": ready,
                "hits": len(hits),
            })

        add("camera", "vision/seguridad por Eoolii o Home Assistant", "/camera_analyze", [
            (r"\b(camara|camera|eoolii|closeli|entrada|persona|personas|movimiento|alerta|vigila|reconoce|identifica)\b", 12),
        ], self.eoolii.configured() or self.home.configured())
        add("home_assistant", "hogar conectado por Home Assistant", "/ha", [
            (r"\b(home\s+assistant|hogar|casa|luces?|focos?|switch|enchufe|rutina|temperatura|sensor)\b", 12),
        ], self.home.configured())
        add("echo", "voz/pantalla por Alexa Body", "/echo", [
            (r"\b(alexa|echo|bocina|altavoz|pantalla|anuncia|habla|voz\s+alta)\b", 11),
        ], self.echo.alexa_configured() or bool(SETTINGS.echo_ha_notify_service))
        add("project_studio", "proyecto completo con archivos y validacion", "/project_build", [
            (r"\b(proyecto\s+completo|app\s+completa|aplicacion\s+completa|construye|desarrolla|sistema\s+completo)\b", 14),
        ], True)
        add("aider", "codigo/repositorio con agente de codigo", "/aider", [
            (r"\b(aider|codigo|programa|script|bug|bugs|repo|repositorio|archivo|interfaz|frontend|backend|python|javascript|css|html)\b", 10),
        ], SETTINGS.aider_enabled)
        add("ruflo", "multiagente/swarm con Ruflo o fallback interno", "/ruflo", [
            (r"\b(ruflo|swarm|hive|enjambre|multiagente|agentes)\b", 10),
        ], self.ruflo.available())
        add("openclaw", "agente autonomo general", "/claw", [
            (r"\b(openclaw|claw|autonomo|autonoma|agente\s+general)\b", 9),
        ], self.openclaw.mode() != "disabled")
        add("connectivity", "red, PC, celular y conectividad Windows", "/bridge", [
            (r"\b(wifi|wi-fi|bluetooth|red\s+local|lan|telefono|celular|iphone|phone\s*link|enlace\s+movil|dispositivo|pc|windows)\b", 9),
        ], True)
        add("research", "investigacion web/documentos", "/research", [
            (r"\b(busca|investiga|web|internet|documentacion|docs|github|mejores|estado\s+del\s+arte|benchmark)\b", 9),
        ], True)
        add("security", "auditoria defensiva y hardening", "/security_audit", [
            (r"\b(seguridad|audita|hacking\s+etico|hardening|hackeada|defensa|vulnerabilidad)\b", 9),
        ], True)
        add("agent_sync", "sinergia y contratos entre agentes", "/agent_sync", [
            (r"\b(sinergia|coordinacion|coordinaci[oÃ³]n|flujo|orquesta|orquestacion|orquestaci[oÃ³]n|puentes)\b", 8),
            (r"\b(openclaw|aider|ruflo|agentes)\b", 5),
        ], True)
        add("agent_task", "ejecucion coordinada por Aider/Ruflo/OpenClaw", "/orchestrator agentes", [
            (r"\b(usa|usar|ejecuta|realiza|haz|crea|resuelve|desarrolla|investiga|repara|coordina)\b.*\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b", 13),
            (r"\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b.*\b(tarea|objetivo|realiza|ejecuta|haz|crea|resuelve|desarrolla|investiga|repara)\b", 13),
        ], True)
        add("fractal_trace", "pensamiento fractal operativo sin costo extra de modelo", "/fractal_trace interno", [
            (r"\b(fractal|mente\s+digital|pensamiento|aprendizaje|memoria\s+semantica|maxima\s+capacidad|maximo\s+poder)\b", 10),
        ], SETTINGS.fractal_trace_enabled)

        active_domains = [item for item in candidates if item["route"] not in {"fractal_trace", "agent_sync"} and item["score"] >= 8]
        broad = bool(re.search(
            r"\b(todo|maxim[oa]|mejoralo?\s+todo|pule\s+todo|revisa\s+todo|usa\s+todo|todos\s+tus\s+recursos|lleva.*limite|mejor\s+ia|mejor\s+mente|obra\s+maestra|"
            r"memoria\s+semantica|pensamiento\s+fractal|orquestacion|orquestar\s+todo|maxima\s+eficiencia|maxima\s+capacidad|mejorar\s+eva|evolucionar\s+eva|sin\s+romper\s+nada)\b",
            low,
        ))
        if broad or len(active_domains) >= 2:
            candidates.append({
                "route": "action_work",
                "score": 18 + (4 * len(active_domains)) + (6 if broad else 0),
                "detail": "workflow durable con rutas reales, evidencia, verificacion y confirmacion de riesgo",
                "command": "/work",
                "ready": SETTINGS.action_work_enabled,
                "hits": len(active_domains),
            })

        try:
            hints = self.memory.search(raw, limit=3, user_id=user_id)
            hint_text = normalize_for_search("\n".join(hints))
            for item in candidates:
                route = str(item["route"])
                if route.replace("_", " ") in hint_text or route in hint_text:
                    item["score"] += 2
        except Exception as exc:
            STORE.error("orchestrator.semantic_hints", exc)

        with contextlib.suppress(Exception):
            cognitive = self.mesh.cognitive_routes(self, user_id, raw, limit=8, persist=True)
            aliases = {
                "fractal": "fractal_trace",
                "pc": "connectivity",
                "home_assistant": "home_assistant",
                "project_studio": "project_studio",
            }
            by_route = {str(item["route"]): item for item in candidates}
            for cog in cognitive:
                route = aliases.get(str(cog["route"]), str(cog["route"]))
                boost = max(1, int(float(cog["score"]) // 2))
                if route in by_route:
                    by_route[route]["score"] += boost
                    by_route[route]["mesh_score"] = cog["score"]
                else:
                    candidates.append({
                        "route": route,
                        "score": boost,
                        "detail": "malla cognitiva: " + str(cog["label"]),
                        "command": (cog["tools"][0] if cog.get("tools") else "/mind"),
                        "ready": bool(cog["ready"]),
                        "hits": int(cog.get("hits", 0)),
                        "mesh_score": cog["score"],
                    })

        if not candidates:
            candidates.append({
                "route": "agent_task",
                "score": 1,
                "detail": "tarea general; agente interno con contexto y reporte",
                "command": "/agent",
                "ready": True,
                "hits": 0,
            })
        candidates.sort(key=lambda item: (int(item["score"]), bool(item["ready"])), reverse=True)
        return candidates[:8]

    def _execute_orchestration_route(self, user_id: int, route: str, raw: str) -> str:
        low = normalize_for_search(raw)
        if route == "action_work":
            return self.action_work.run(self, user_id, raw)
        if route == "fractal_trace":
            return self.fractal_trace(raw, user_id)
        if route == "agent_sync":
            sync = self.autonomy_boost(raw) + "\n\n" + self.agent_sync("live")
            if re.search(r"\b(usa|usar|ejecuta|realiza|haz|crea|resuelve|desarrolla|investiga|repara|coordina)\b.*\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b", low):
                return sync + "\n\n" + self.agent_collaboration(user_id, raw)
            return sync
        if route == "agent_task":
            return self.agent_collaboration(user_id, raw)
        if route == "camera":
            return self.smart_camera_request(raw)
        if route == "home_assistant":
            return self.home.conversation(raw) if self.home.configured() else self.home.status(live=True)
        if route == "echo":
            if re.search(r"\b(alerta|anuncia|avisa)\b", low):
                body = re.sub(r"^.*?\b(?:alerta|anuncia|avisa|di|dile)\b", "", raw, flags=re.IGNORECASE).strip(" .:") or raw
                return self.echo.command("alerta " + body)
            if re.search(r"\b(muestra|pantalla|visualiza)\b", low):
                body = re.sub(r"^.*?\b(?:muestra|pantalla|visualiza)\b", "", raw, flags=re.IGNORECASE).strip(" .:") or raw
                return self.echo.command("muestra " + body)
            if re.search(r"\b(habla|di|dile|voz\s+alta)\b", low):
                body = re.sub(r"^.*?\b(?:habla|di|dile|voz\s+alta)\b", "", raw, flags=re.IGNORECASE).strip(" .:") or raw
                return self.echo.command("habla " + body)
            return self.echo.command(raw)
        if route == "project_studio":
            return self.projects.build(self, user_id, raw)
        if route == "aider":
            return self.aider.run(raw)
        if route == "ruflo":
            return self.ruflo.run(raw, lambda p: self.llm([{"role": "user", "content": p}], temperature=0.2, max_tokens=SETTINGS.agent_num_predict))
        if route == "openclaw":
            return self.openclaw.run(self, user_id, raw)
        if route == "connectivity":
            return self.bridge(raw, user_id)
        if route == "research":
            return self.research(raw, user_id)
        if route == "security":
            return self.security_audit()
        if route == "memory":
            return self.thread_status(user_id, raw) + "\n\n" + (self.thread_recall(user_id, raw, limit=8) or "Sin memoria relacionada.")
        if route == "doctor":
            return self.doctor()
        if route == "repair":
            return self.repair()
        if route == "status":
            return self.tool_orchestration_status()
        return self.agent_task(user_id, raw, save_report=True)

    def fractal_trace(self, objective: str, user_id: int, candidates: Optional[List[Dict[str, Any]]] = None) -> str:
        raw = clean_text(objective or "", 5000).strip()
        if not raw:
            return "Traza fractal: falta objetivo."
        if not SETTINGS.fractal_trace_enabled:
            return "Traza fractal: desactivada por EVA_FRACTAL_TRACE_ENABLED=false."
        low = normalize_for_search(raw)
        candidate_rows = candidates if candidates is not None else self.orchestration_candidates(user_id, raw)
        scales = [
            ("ahora", "primer comando verificable y reversible"),
            ("sistema", "estado de EVA, providers, errores y permisos"),
            ("agentes", "OpenClaw/Aider/Ruflo/Project Studio segun especialidad"),
            ("memoria", "hilo reciente, resumenes y memoria semantica"),
            ("dispositivos", "PC, Home Assistant, Alexa, camara, red y movil si aplica"),
            ("seguridad", "confirmacion humana en acciones sensibles"),
        ]
        risks = []
        if re.search(r"\b(borra|elimina|token|password|contrase|paga|compra|alarma|cerradura|hackea|publica)\b", low):
            risks.append("requiere confirmacion explicita antes de ejecutar")
        if not risks:
            risks.append("riesgo normal: ejecutar solo puentes reales y reportar limites")
        lines = [
            f"Traza fractal EVA {APP_VERSION}:",
            time_context_text(),
            f"- Nucleo: {raw[:600]}",
            "- Escalas:",
            *[f"  {name}: {meaning}" for name, meaning in scales],
            "- Rutas candidatas:",
            *[
                f"  {idx}. {item['route']} score={item['score']} ready={item['ready']} -> {item['command']}"
                for idx, item in enumerate(candidate_rows[:5], 1)
            ],
            "- Riesgo:",
            *[f"  {item}" for item in risks],
            "- Aprendizaje: guardar objetivo, ruta elegida y limites reales para futuras peticiones similares.",
        ]
        trace = "\n".join(lines)
        self.memory.save("FractalTrace", trace, user_id, ["fractal", "orchestrator", "learning"])
        STORE.event("fractal.trace", {"objective": raw[:300], "routes": [item["route"] for item in candidate_rows[:5]]})
        return clean_text(trace, 4200)

    def orchestrate_scored(self, user_id: int, objective: str) -> str:
        raw = clean_text(objective or "", 5000).strip()
        candidates = self.orchestration_candidates(user_id, raw)
        best = candidates[0]
        route = str(best["route"])
        detail = str(best["detail"])
        trace = self.fractal_trace(raw, user_id, candidates)
        try:
            result = self._execute_orchestration_route(user_id, route, raw)
            with contextlib.suppress(Exception):
                ok = bool(result) and not re.search(r"\b(ERROR|Traceback|No pude|NO_EJECUTADO)\b", str(result), flags=re.IGNORECASE)
                self.mesh.learn_route_result(raw, route, ok, clean_text(str(result), 500))
            STORE.event("orchestrator.route", {
                "route": route,
                "detail": detail,
                "score": best["score"],
                "objective": raw[:300],
                "candidates": [item["route"] for item in candidates[:5]],
            })
            header = "\n".join([
                "Orquestador EVA:",
                f"- Ruta elegida: {route}",
                f"- Score: {best['score']}",
                f"- Motivo: {detail}",
                f"- Texto conservado: {raw[:500]}",
                "",
                clean_text(trace, 2200),
                "",
                "Resultado:",
            ])
            return clean_text(header + "\n" + str(result), SETTINGS.max_answer_chars)
        except Exception as exc:
            STORE.error("orchestrator.scored", exc)
            with contextlib.suppress(Exception):
                self.mesh.learn_route_result(raw, route, False, str(exc))
            self.confidence.punish()
            return f"Orquestador EVA fallo en la ruta {route}: {exc}"

    def orchestrate_objective(self, user_id: int, objective: str) -> str:
        raw = clean_text(objective or "", 5000).strip()
        if not raw:
            return self.tool_orchestration_status()
        if not is_admin(user_id):
            return "El orquestador completo es solo para Manuel/admin."
        if SETTINGS.orchestrator_scoring:
            return self.orchestrate_scored(user_id, raw)
        low = normalize_for_search(raw)
        route = "agent_task"
        detail = "tarea general; se usa el agente interno con contexto y reporte"
        try:
            if re.search(r"\b(camara|camera|eoolii|closeli|entrada|persona|personas|movimiento|seguridad|hay alguien|vigila|reconoce|identifica)\b", low):
                route = "camera"
                detail = "vision/seguridad; puente Eoolii/Home Assistant"
                result = self.smart_camera_request(raw)
            elif re.search(r"\b(home\s+assistant|hogar|casa|luces?|focos?|switch|enchufe|rutina|modo\s+noche|dispositivos|temperatura|sensor)\b", low):
                route = "home_assistant"
                detail = "hogar conectado; Home Assistant Assist/REST"
                result = self.home.conversation(raw) if self.home.configured() else self.home.status(live=True)
            elif re.search(r"\b(alexa|echo|bocina|altavoz|pantalla|anuncia|habla|avoz|voz\s+alta)\b", low):
                route = "echo"
                detail = "comunicacion por Alexa/Echo"
                if re.search(r"\b(alerta|anuncia|avisa)\b", low):
                    body = re.sub(r"^.*?\b(?:alerta|anuncia|avisa|di|dile)\b", "", raw, flags=re.IGNORECASE).strip(" .:") or raw
                    result = self.echo.command("alerta " + body)
                elif re.search(r"\b(muestra|pantalla|visualiza)\b", low):
                    body = re.sub(r"^.*?\b(?:muestra|pantalla|visualiza)\b", "", raw, flags=re.IGNORECASE).strip(" .:") or raw
                    result = self.echo.command("muestra " + body)
                elif re.search(r"\b(habla|di|dile|voz\s+alta)\b", low):
                    body = re.sub(r"^.*?\b(?:habla|di|dile|voz\s+alta)\b", "", raw, flags=re.IGNORECASE).strip(" .:") or raw
                    result = self.echo.command("habla " + body)
                else:
                    result = self.echo.command(raw)
            elif re.search(r"\b(proyecto\s+completo|app\s+completa|aplicacion\s+completa|construye|crea\s+.*proyecto|haz\s+.*proyecto|desarrolla\s+.*proyecto)\b", low):
                route = "project_studio"
                detail = "proyecto completo; Project Studio + Aider + validacion local"
                result = self.projects.build(self, user_id, raw)
            elif re.search(r"\b(aider|codigo|programa|script|bug|bugs|repo|repositorio|archivo|interfaz|frontend|backend|python|javascript|css|html)\b", low):
                route = "aider"
                detail = "tarea de codigo; agente Aider real"
                result = self.aider.run(raw)
            elif re.search(r"\b(ruflo|swarm|hive|enjambre|multiagente|agentes)\b", low):
                route = "ruflo"
                detail = "coordinacion multiagente; Ruflo si esta disponible o fallback interno"
                result = self.ruflo.run(raw, lambda p: self.llm([{"role": "user", "content": p}], temperature=0.2, max_tokens=SETTINGS.agent_num_predict))
            elif re.search(r"\b(openclaw|claw|autonomo|autonoma|agente\s+general)\b", low):
                route = "openclaw"
                detail = "agente autonomo general; OpenClaw bridge"
                result = self.openclaw.run(self, user_id, raw)
            elif re.search(r"\b(wifi|wi-fi|bluetooth|red\s+local|lan|telefono|celular|iphone|phone\s*link|enlace\s+movil|dispositivo)\b", low):
                route = "connectivity"
                detail = "conectividad Windows/dispositivos; puente de red"
                result = self.bridge(raw, user_id)
            elif re.search(r"\b(busca|investiga|web|internet|documentacion|docs|repositorio|github)\b", low):
                route = "research"
                detail = "investigacion; buscador/documentos"
                result = self.research(raw, user_id)
            elif re.search(r"\b(estado|salud|puentes|capacidades|habilidades|que\s+puedes|diagnostica|revisa\s+eva)\b", low):
                route = "status"
                detail = "estado del sistema; inventario real"
                result = self.tool_orchestration_status()
            else:
                result = self.agent_task(user_id, raw, save_report=True)
            STORE.event("orchestrator.route", {"route": route, "detail": detail, "objective": raw[:300]})
            header = "\n".join([
                "Orquestador EVA:",
                f"- Ruta elegida: {route}",
                f"- Motivo: {detail}",
                f"- Texto conservado: {raw[:500]}",
                "",
                "Resultado:",
            ])
            return clean_text(header + "\n" + str(result), SETTINGS.max_answer_chars)
        except Exception as exc:
            STORE.error("orchestrator", exc)
            self.confidence.punish()
            return f"Orquestador EVA fallo en la ruta {route}: {exc}"

    def smart_camera_request(self, request: str = "") -> str:
        raw = clean_text(request or "", 1200).strip()
        low = normalize_for_search(raw)
        entity_match = re.search(r"\bcamera\.[a-zA-Z0-9_.-]+", raw)
        entity_id = entity_match.group(0) if entity_match else ""

        wants_current_view = bool(re.search(
            r"\b(imagen|foto|captura|snapshot|actual|actualizada|ahora|en\s+este\s+momento|ver|mirar|muestra|muestrame|abre|abrir)\b",
            low,
        ))
        wants_live = bool(re.search(r"\b(live|stream|en\s+vivo|ver\s+camara|abre\s+camara|abrir\s+camara|muestra\s+camara|link|enlace|transmision)\b", low))
        wants_events = bool(re.search(
            r"\b(hay\s+alguien|alguien|persona|personas|movimiento|evento|eventos|alerta|alertas|paso|pasaron|"
            r"detecto|detecta|revisa|analiza|dime|que\s+ves|quien|identifica|reconoce|entrada|seguridad|vigila)\b",
            low,
        ))

        if entity_id and (wants_live or not self.eoolii.configured()):
            return self.home.camera_snapshot(entity_id)
        if self.eoolii.configured() and (wants_live or (wants_current_view and not wants_events)):
            return self.eoolii.live()
        if raw and (wants_events or not wants_live):
            if self.eoolii.configured():
                historical = bool(re.search(r"\b(ayer|anteayer|semana|mes|fecha|historial|historico|historica|rango|desde|hasta|ultimos\s+dias|ultimas\s+semanas)\b", low))
                return self.eoolii.events(
                    raw,
                    realtime=not historical,
                    realtime_minutes=SETTINGS.camera_alert_realtime_minutes,
                )
            if entity_id:
                return self.home.camera_snapshot(entity_id)
            return self.home.camera_snapshot("")
        if self.eoolii.configured():
            return self.eoolii.live()
        return self.home.camera_snapshot(entity_id)

    def update_check(self) -> str:
        lines = [
            "Actualizaciones EVA:",
            f"- Version cargada: {APP_VERSION}",
            f"- Archivo: {Path(__file__).resolve()}",
            f"- Auto-check: {'activo' if SETTINGS.auto_update_check else 'apagado'}",
            f"- Manifest remoto: {SETTINGS.update_manifest_url or 'no configurado'}",
        ]
        manifest: Dict[str, Any] = {}
        if SETTINGS.update_manifest_url:
            try:
                text = http_get_text(SETTINGS.update_manifest_url, timeout=20)
                manifest = json.loads(text)
            except Exception as exc:
                STORE.error("update_check.manifest", exc)
                lines.append(f"- No pude leer manifest: {exc}")
        if manifest:
            latest = str(manifest.get("version") or "").strip()
            notes = clean_text(str(manifest.get("notes") or ""), 900)
            url = str(manifest.get("url") or "").strip()
            lines.append(f"- Ultima version publicada: {latest or 'sin version'}")
            if latest and latest != APP_VERSION:
                lines.append("- Estado: hay una version candidata. EVA debe pedir confirmacion antes de actualizar.")
                if url:
                    lines.append(f"- Paquete/manifiesto: {url}")
                if notes:
                    lines.append("- Notas: " + notes)
                self.notify_owner(f"EVA encontro una version candidata {latest}. Confirma manualmente con /update_check antes de instalar.")
            else:
                lines.append("- Estado: esta version coincide con el manifest.")
        else:
            lines.append("- Estado: sistema preparado para detectar updates por manifest; sin manifest no se inventa una actualizacion.")
        return "\n".join(lines)

    def recovery_status(self) -> str:
        backup_dir = SETTINGS.home / "exports" / "backups"
        backups = sorted(backup_dir.glob("eva_backup_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True) if backup_dir.exists() else []
        return "\n\n".join([
            "Recuperacion y persistencia EVA:",
            self.redundancy(),
            self.autostart(""),
            "Backups recientes:\n" + ("\n".join(f"- {p.name} ({datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds')})" for p in backups[:5]) if backups else "- Sin backups ZIP recientes."),
            "Comandos de reparacion: /doctor, /repair, /backup, /recovery_status, /update_check",
        ])

    def brain_order_for_task(self, messages: List[Dict[str, str]]) -> List[str]:
        text = normalize_for_search("\n".join(str(item.get("content", "")) for item in messages))
        order: List[str] = []

        def add(name: str) -> None:
            if name not in order:
                order.append(name)

        local_first = bool(re.search(
            r"\b(local|privado|secreto|token|password|contrase|api key|credencial|archivo|ruta|pc|windows|codigo|script|repo|aider|openclaw|ruflo|home assistant|camara|camera|alexa|echo|memoria|perfil|debug|repara|corrige)\b",
            text,
        ))
        speed_first = bool(re.search(r"\b(rapido|rapida|breve|telegram|voz|audio|transcribe|transcripcion)\b", text))
        deep_first = bool(re.search(r"\b(razona|analiza|explica|investiga|arquitectura|compara|profundo|completo|estado del arte|plan detallado)\b", text))

        if local_first:
            if speed_first and SETTINGS.prefer_groq:
                add("groq")
            if SETTINGS.prefer_gemini:
                add("gemini")
            if SETTINGS.prefer_groq:
                add("groq")
        elif speed_first:
            if SETTINGS.prefer_groq:
                add("groq")
            if SETTINGS.prefer_gemini:
                add("gemini")
        elif deep_first:
            if SETTINGS.prefer_gemini:
                add("gemini")
            if SETTINGS.prefer_groq:
                add("groq")
        else:
            if SETTINGS.prefer_gemini:
                add("gemini")
            if SETTINGS.prefer_groq:
                add("groq")

        if SETTINGS.prefer_openrouter:
            order.insert(0, "openrouter")
        elif SETTINGS.use_openrouter_fallback:
            add("openrouter")
        add("colab")
        add("ollama")
        return order

    def cloud_text_brains_available(self) -> bool:
        return any([
            bool(SETTINGS.gemini_api_key and SETTINGS.use_gemini_fallback),
            bool(SETTINGS.groq_api_key and SETTINGS.use_groq_fallback),
            bool(SETTINGS.openrouter_api_key and SETTINGS.use_openrouter_fallback),
            bool(SETTINGS.remote_worker_url),
            bool(SETTINGS.use_colab_ai and SETTINGS.colab_ai_model),
        ])

    def sanitize_provider_blocker(self, text: str) -> str:
        raw = str(text or "")
        low = normalize_for_search(raw)
        ollama_blocker = (
            "ollama" in low
            and any(marker in low for marker in ("timeout", "timed out", "tiempo de espera"))
            and any(marker in low for marker in (
                "no se pueden ejecutar acciones",
                "impide el funcionamiento real",
                "error critico",
                "error crítico",
                "modelo principal",
                "no pueden ejecutar acciones",
            ))
        )
        if not (ollama_blocker and self.cloud_text_brains_available()):
            return clean_text(raw, SETTINGS.max_answer_chars)

        correction = (
            "[CORREGIDO] Ollama local tuvo timeout, pero no es bloqueo critico mientras Gemini/Groq/OpenRouter "
            "o un proveedor remoto esten disponibles. EVA debe continuar la tarea con APIs primero y dejar Ollama "
            "como respaldo local/degradado.\n\n"
        )
        cleaned = raw
        replacements = [
            (r"(?is)\[NO_EJECUTADO\]\s*", ""),
            (r"(?is)No se pueden ejecutar acciones sin resolver este error cr[ií]tico\.?", "Las acciones pueden continuar usando proveedores API configurados."),
            (r"(?is)Esto afecta la capacidad de EVA para interactuar con el modelo principal,\s*lo que impide el funcionamiento real de EVA y la comunicaci[oó]n con el entorno de desarrollo\.?", "Esto solo afecta el respaldo local de Ollama; no impide el funcionamiento real si las APIs estan activas."),
            (r"(?is)Se requiere verificar la configuraci[oó]n del puerto 11434 o resolver el problema de conexi[oó]n\.?", "Conviene revisar Ollama/puerto 11434 en mantenimiento, sin detener las tareas actuales."),
            (r"(?is)modelo principal", "respaldo local"),
            (r"(?is)error cr[ií]tico", "degradacion local"),
        ]
        for pattern, repl in replacements:
            cleaned = re.sub(pattern, repl, cleaned)
        return clean_text(correction + cleaned.strip(), SETTINGS.max_answer_chars)

    def _chat_provider(self, provider: str, messages: List[Dict[str, str]], temperature: float, max_tokens: Optional[int]) -> str:
        if provider == "gemini":
            return self.gemini_api.chat(messages, temperature, max_tokens=max_tokens)
        if provider == "groq":
            return self.groq_api.chat(messages, temperature, max_tokens=max_tokens)
        if provider == "openrouter":
            return self.openrouter_api.chat(messages, temperature, max_tokens=max_tokens)
        if provider == "colab":
            return self.colab_ai.chat(messages, temperature, max_tokens=max_tokens)
        if provider == "ollama":
            return self.ollama.chat(messages, temperature, num_predict=max_tokens)
        return ""

    def llm(self, messages: List[Dict[str, str]], temperature: float = 0.35, max_tokens: Optional[int] = None) -> str:
        trace_id = new_trace_id("llm") if SETTINGS.cognitive_trace_enabled else ""
        provider_order = self.brain_order_for_task(messages)
        if trace_id:
            with contextlib.suppress(Exception):
                STORE.event("llm.trace", {
                    "trace_id": trace_id,
                    "stage": "start",
                    "providers": provider_order,
                    "chars": sum(len(str(item.get("content", ""))) for item in messages),
                })
        remote = self.remote.chat(messages, temperature, max_tokens=max_tokens)
        if remote:
            if trace_id:
                with contextlib.suppress(Exception):
                    STORE.event("llm.trace", {"trace_id": trace_id, "stage": "result", "provider": "remote", "chars": len(remote)})
            return remote
        local_result = ""
        for provider in provider_order:
            result = self._chat_provider(provider, messages, temperature, max_tokens)
            if provider == "ollama":
                local_result = result
                if result and not result.startswith("No pude conectar") and "respondio vacio" not in result:
                    if trace_id:
                        with contextlib.suppress(Exception):
                            STORE.event("llm.trace", {"trace_id": trace_id, "stage": "result", "provider": provider, "chars": len(result)})
                    return result
                continue
            if result:
                if trace_id:
                    with contextlib.suppress(Exception):
                        STORE.event("llm.trace", {"trace_id": trace_id, "stage": "result", "provider": provider, "chars": len(result)})
                return result
        if trace_id:
            with contextlib.suppress(Exception):
                STORE.event("llm.trace", {"trace_id": trace_id, "stage": "fallback", "provider": "ollama", "chars": len(local_result)})
        return local_result

    def agent(
        self,
        name: str,
        role: str,
        task: str,
        context: str,
        temperature: float = 0.25,
        max_tokens: Optional[int] = None,
    ) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt(0) + f"\n\nAgente: {name}. Rol: {role}."},
            {"role": "user", "content": f"CONTEXTO:\n{context}\n\nTAREA:\n{task}"},
        ]
        return self.llm(messages, temperature=temperature, max_tokens=max_tokens)

    def agent_fast(
        self,
        name: str,
        role: str,
        task: str,
        context: str,
        temperature: float = 0.25,
        max_tokens: Optional[int] = None,
    ) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    f"Eres EVA-NEXUS PRIME {APP_VERSION}, asistente privado de {SETTINGS.owner_name}. "
                    f"{time_context_text()}. "
                    f"Agente: {name}. Rol: {role}. "
                    "REGLA CRITICA: responde solo con contenido util y directo. "
                    "NUNCA describas una accion como ejecutada si no la ejecutaste realmente. "
                    "NUNCA inventes resultados de codigo, archivos, dispositivos o sistemas. "
                    "Si no puedes ejecutar algo di [NO_EJECUTADO] y explica el motivo. "
                    "No cortes ideas a medias. Si Manuel/admin pide poder local, ofrece confirmacion o ruta manual. "
                    "Marca [H] hecho verificable, [I] inferencia, [?] hipotesis cuando ayude."
                ),
            },
            {"role": "user", "content": f"CONTEXTO COMPACTO:\n{context}\n\nTAREA:\n{task}"},
        ]
        return self.llm(messages, temperature=temperature, max_tokens=max_tokens or SETTINGS.agent_num_predict)

    def execute_registered_safe_command(self, user_id: int, cmd: str, rest: str, raw_text: str) -> Optional[str]:
        if self.command_executor is None:
            return None
        try:
            from eva_core.command_executor import CommandExecutionContext

            ctx = CommandExecutionContext(
                user_id=int(user_id),
                store=STORE,
                engine=self,
                raw_text=clean_text(raw_text, 4000),
                intent_result=None,
                is_admin=is_admin(user_id),
                now=utc_now(),
            )
            result = self.command_executor.execute_command(cmd, rest, context=ctx)
            if result.fallback_needed:
                return None
            if result.blocked or result.error or result.executed:
                return result.message
        except Exception as exc:
            STORE.error("command_executor.safe_handler", exc)
        return None

    def command(self, user_id: int, text: str) -> Optional[str]:
        cmd, _, rest = text.strip().partition(" ")
        cmd = self._normalize_command_token(cmd)
        rest = rest.strip()
        with contextlib.suppress(Exception):
            if self.platform_app is not None:
                self.platform_app.telemetry.increment_command(cmd or "unknown", blocked=False)
        if cmd in {"/registro", "/register"}:
            return self.users.register_from_text(user_id, rest)
        if cmd in {"/mi_perfil", "/profile"}:
            return self.users.describe(user_id)
        if cmd in {"/permisos", "/permissions"}:
            role = "admin" if is_admin(user_id) else (self.users.active_role(user_id) or "sin registrar")
            return (
                f"Rol actual: {role}\n"
                "Familia: chat, memoria propia, voz, imagen, web, documentos enviados, resumen, plan, traduccion y aprendizaje personal.\n"
                "Admin: acceso completo a sistema, archivos, backups, reparacion, modelos y supervisor."
            )
        if cmd in self.admin_only_commands and not is_admin(user_id):
            with contextlib.suppress(Exception):
                if self.platform_app is not None:
                    self.platform_app.telemetry.increment_command(cmd, blocked=True)
            return "Ese comando es solo para Manuel/admin. Usa /permisos para ver lo disponible."
        if cmd == "/confirm":
            return self.confirm_command(user_id, rest)
        skip_safety_for_agent_analysis = False
        with contextlib.suppress(Exception):
            first_agent = rest.split(" ", 1)[0].strip().upper() if rest else ""
            skip_safety_for_agent_analysis = (
                cmd == "/agent_team"
                or (cmd == "/agent_run" and self.agent_team is not None and first_agent in self.agent_team.agent_names)
            )
        confirmation_request = None if skip_safety_for_agent_analysis else self.safety_gate_for_command(cmd, rest)
        if confirmation_request:
            return confirmation_request
        job_requested = any(part.lower() == "--job" for part in rest.split())
        if job_requested:
            job_rest = " ".join(part for part in rest.split() if part.lower() != "--job").strip()
            job_map = {
                "/architecture_doctor": "architecture_report",
                "/health": "health_report",
                "/daily_digest": "daily_digest",
                "/memory_compress": "memory_compress",
                "/rebuild_memory_index": "memory_vector_rebuild",
                "/doc_search": "doc_search_report",
                "/rebuild_doc_index": "doc_reindex",
            }
            if cmd in job_map:
                return self.enqueue_safe_job_command(user_id, job_map[cmd], {"command": cmd, "args": job_rest})
        if cmd == "/agents_status":
            return self.agents_status_command()
        if cmd == "/agent_team":
            return self.agent_team_command(user_id, rest)
        if cmd == "/agent_run":
            specialized = self.specialized_agent_run_command(user_id, rest)
            if specialized is not None:
                return specialized
        safe_result = self.execute_registered_safe_command(user_id, cmd, rest, text)
        if safe_result is not None:
            return safe_result
        if self._has_explicit_confirmation(rest):
            rest = self._strip_confirmation_markers(rest)
        if cmd == "/agent_new":
            return self.agent_mgr.parse_and_create(rest) if rest else "Uso: /agent_new nombre | rol | instrucciones"
        if cmd == "/agent_run":
            nombre, _, tarea = rest.partition(" ")
            return (
                self.agent_mgr.run(
                    nombre,
                    tarea,
                    lambda p, s: self.llm([{"role": "system", "content": s}, {"role": "user", "content": p}]),
                )
                if nombre and tarea else "Uso: /agent_run nombre tarea"
            )
        if cmd == "/agent_list":
            return self.agent_mgr.list_agents()
        if cmd == "/agent_del":
            return self.agent_mgr.delete(rest) if rest else "Uso: /agent_del nombre"
        if cmd == "/agent_stats":
            return self.agent_mgr.stats(rest) if rest else "Uso: /agent_stats nombre"
        if cmd in {"/fetch", "/read_url"}:
            if not rest:
                return "Uso: /fetch https://url.com pregunta opcional"
            partes = rest.split(" ", 1)
            contenido = self.fetch_url_reader.fetch(partes[0])
            if len(partes) > 1:
                return self.llm([{"role": "user", "content": f"Basandote en este contenido responde: {partes[1]}\n\n{contenido}"}])
            return f"Contenido:\n\n{contenido[:3000]}"
        if cmd == "/eva_mood":
            return self.confidence.status()
        if cmd == "/eva_reset_mood":
            return self.confidence.reset()
        if cmd == "/nexus":
            return self.nexus_command(user_id, rest)
        if cmd == "/graph":
            return self.graph_command(rest)
        if cmd == "/user_model":
            return self.user_model_command(user_id, rest)
        if cmd == "/projects":
            return self.projects_command(user_id)
        if cmd == "/goals":
            return self.goals_command(user_id)
        if cmd == "/knowledge_stats":
            return self.knowledge_stats_command(user_id)
        if cmd == "/safety":
            return self.safety_command(rest)
        if cmd == "/feedback":
            return self.feedback_command(user_id, rest)
        if cmd == "/lessons":
            return self.lessons_command()
        if cmd == "/continuity":
            return self.continuity_command(user_id, rest)
        if cmd == "/eva_doctor":
            return self.eva_doctor()
        if cmd == "/pioneer_mode":
            return self.pioneer_mode()
        if cmd == "/architecture_doctor":
            return self.architecture_doctor()
        if cmd == "/daily_digest":
            return self.continuity.create_daily_digest()
        if cmd == "/memory_compress":
            return self.continuity.compress_old_memories()
        if cmd == "/memory_stats":
            return self.memory_stats_command()
        if cmd == "/rebuild_memory_index":
            return self.rebuild_memory_index_command(rest)
        if cmd == "/doc_search":
            return self.doc_search_command(rest) if rest else "Uso: /doc_search texto"
        if cmd == "/doc_stats":
            return self.doc_stats_command()
        if cmd == "/rebuild_doc_index":
            return self.rebuild_doc_index_command(rest)
        if cmd == "/platform_status":
            return self.platform_status_command()
        if cmd == "/telemetry":
            return self.telemetry_command()
        if cmd == "/system_status":
            return self.system_status_command()
        if cmd == "/regression_audit":
            return self.regression_audit_command()
        if cmd == "/briefing_health":
            return self.briefing_health_command(rest)
        if cmd in {"/resource_profile", "/perfil_pc"}:
            return self.resource_profile_status()
        if cmd in {"/introspection", "/introspeccion", "/metacognition", "/metacognicion"}:
            return self.introspection_command(user_id, rest)
        if cmd == "/screenshot":
            ruta = self.computer.screenshot()
            if ruta:
                analisis = self.vision_command(ruta, user_id)
                return f"Captura tomada:\n{analisis}\n[[EVA_SEND_PHOTO:{ruta}]]"
            return "No se pudo tomar captura. Instala: pip install pyautogui pillow"
        if cmd == "/pc_click":
            partes = rest.split()
            if len(partes) == 2:
                with contextlib.suppress(Exception):
                    return self.computer.click(int(partes[0]), int(partes[1]))
            return "Uso: /pc_click x y"
        if cmd == "/pc_type":
            return self.computer.type_text(rest) if rest else "Uso: /pc_type texto"
        if cmd == "/pc_run":
            return self.computer.run_command(rest) if rest else "Uso: /pc_run comando"
        if cmd == "/connectivity_status":
            return self.connectivity.status()
        if cmd == "/wifi_scan":
            return self.connectivity.wifi_scan()
        if cmd == "/wifi_connect":
            return self.connectivity.wifi_connect(rest)
        if cmd == "/wifi_disconnect":
            return self.connectivity.wifi_disconnect()
        if cmd == "/wifi_settings":
            return self.connectivity.wifi_settings()
        if cmd == "/bluetooth_devices":
            return self.connectivity.bluetooth_devices()
        if cmd == "/bluetooth_settings":
            return self.connectivity.bluetooth_settings()
        if cmd == "/phone_link":
            return self.connectivity.phone_link()
        if cmd == "/lan_scan":
            return self.lan_scan()
        if cmd == "/mesh_status":
            return self.mesh.status()
        if cmd == "/mesh_scan":
            return self.mesh.scan(self, live=True)
        if cmd == "/mesh_suggest":
            return self.mesh.suggest(self, persist=True, notify=False) + "\n\n" + self.mesh.suggestions_list()
        if cmd == "/proactive_sense":
            return self.proactive_sense_command(rest)
        if cmd in {"/autonomy_status", "/autonomia_status"}:
            return self.autonomy_status(user_id, rest)
        if cmd in {"/autonomy_plan", "/autonomia_plan"}:
            return self.autonomy_plan(user_id, rest)
        if cmd in {"/autonomy_run", "/autonomia_run"}:
            return self.autonomy_run(user_id, rest)
        if cmd in {"/cognitive_tools", "/tool_contract", "/json_tools"}:
            return self.cognitive_tools_command(user_id, rest)
        if cmd == "/bridge":
            return self.bridge(rest, user_id)
        if cmd == "/fractal":
            return self.fractal(rest, user_id)
        if cmd == "/thread_status":
            return self.thread_status(user_id, rest)
        if cmd == "/thread_recall":
            return self.thread_recall(user_id, rest or "hilo conversacion", limit=10) or "Sin contexto recuperado."
        if cmd == "/intent_status":
            return self.intent_status()
        if cmd in {"/orchestrator", "/orquestador", "/tool_router", "/mente"}:
            return self.orchestrate_objective(user_id, rest) if rest else self.tool_orchestration_status()
        if cmd in {"/capability_map", "/mapa_capacidades"}:
            return self.capability_map()
        if cmd in {"/project", "/project_list"}:
            return self.projects.list_projects()
        if cmd == "/project_new":
            return self.projects.new_project(rest)
        if cmd == "/project_build":
            return self.projects.build(self, user_id, rest)
        if cmd == "/project_status":
            return self.projects.status(rest)
        if cmd == "/project_run":
            return self.projects.run_project(self, rest)
        if cmd in {"/work", "/action_work"}:
            return self.action_work.run(self, user_id, rest)
        if cmd in {"/work_status", "/work_list"}:
            return self.action_work.status(rest)
        if cmd == "/work_confirm":
            return self.action_work.confirm(self, user_id, rest)
        if cmd == "/command_audit":
            return self.command_audit(live=("live" in rest.lower() or "real" in rest.lower() or "profundo" in rest.lower()))
        if cmd == "/ideas":
            return self.ideas(user_id, rest)
        if cmd == "/semantic_status":
            return SEMANTIC_MEMORY.status() if SEMANTIC_MEMORY is not None else "Memoria semantica: modulo no cargado; EVA usa fuzzy/sinonimos."
        if cmd == "/learning_report":
            return self.learning.report() if self.learning is not None else "Motor de aprendizaje no cargado."
        if cmd == "/camera_alerts":
            return self.eoolii.events(rest or SETTINGS.camera_alert_query, realtime=True, realtime_minutes=SETTINGS.camera_alert_realtime_minutes)
        if cmd == "/camera_events":
            return self.eoolii.events(rest or SETTINGS.camera_alert_query)
        if cmd == "/camera_watch":
            return self.eoolii.watch_command(rest, notify_fn=self.notify_owner)
        if cmd == "/camera_analyze":
            return self.smart_camera_request(rest or "analiza camara: personas, movimiento o actividad inusual")
        if cmd in {"/google_status", "/google_workspace"}:
            low = normalize_for_search(rest)
            if low in {"setup", "ayuda", "help", "config"}:
                return self.google_workspace.setup_help()
            return self.google_workspace.status(live=("live" in low or "real" in low or "probar" in low))
        if cmd == "/gmail_status":
            low = normalize_for_search(rest)
            return self.google_workspace.service_status("gmail", live=("live" in low or "real" in low or "probar" in low))
        if cmd == "/calendar_status":
            low = normalize_for_search(rest)
            return self.google_workspace.service_status("calendar", live=("live" in low or "real" in low or "probar" in low))
        if cmd == "/drive_status":
            low = normalize_for_search(rest)
            return self.google_workspace.service_status("drive", live=("live" in low or "real" in low or "probar" in low))
        if cmd == "/ruflo_status":
            return self.ruflo.status()
        if cmd in {"/ruflo", "/swarm", "/hive"}:
            mode = "swarm" if cmd == "/swarm" else "hive" if cmd == "/hive" else "ruflo"
            return self.ruflo.run(rest, lambda p: self.llm([{"role": "user", "content": p}]), mode=mode) if rest else f"Uso: {cmd} objetivo"
        if cmd in {"/help", "/ayuda", "/menu"}:
            return HELP_TEXT
        if cmd in {"/version", "/ver"}:
            return self.version_status()
        if cmd in {"/time", "/fecha", "/hora", "/reloj"}:
            return self.time_status()
        if cmd in {"/health", "/status", "/estado"}:
            return self.health()
        if cmd == "/panel":
            return self.panel()
        if cmd == "/stats":
            return self.stats()
        if cmd == "/config":
            return self.safe_config()
        if cmd == "/models":
            return self.models()
        if cmd in {"/providers", "/cloud", "/apis"}:
            return self.providers()
        if cmd in {"/capacidades", "/capabilities", "/autonomia"}:
            return self.capabilities()
        if cmd in {"/abilities", "/habilidades_reales", "/test_habilidades", "/pruebas"}:
            live = cmd in {"/test_habilidades", "/pruebas"} or "live" in rest.lower() or "real" in rest.lower()
            return self.abilities_status(live=live)
        if cmd in {"/openclaw", "/claw"}:
            return self.openclaw.run(self, user_id, rest) if rest else self.openclaw.status(live=True)
        if cmd == "/claw_status":
            return self.openclaw.status(live=True)
        if cmd == "/claw_setup":
            return self.openclaw.ensure_workspace() + "\n\n" + self.openclaw.status(live=False)
        if cmd in {"/ha", "/home"}:
            return self.home.conversation(rest) if rest else self.home.status(live=True)
        if cmd == "/ha_status":
            return self.home.status(live=("live" in rest.lower() or "real" in rest.lower()))
        if cmd == "/ha_setup":
            return self.home.setup(rest)
        if cmd == "/ha_start":
            return self.home.setup("start " + rest)
        if cmd == "/ha_open_setup":
            return self.home.open_setup_script()
        if cmd == "/ha_token_help":
            return self.home.token_help()
        if cmd == "/ha_entities":
            return self.home.entities(rest)
        if cmd == "/ha_state":
            return self.home.state(rest)
        if cmd == "/ha_call":
            return self.home.call(rest)
        if cmd == "/ha_on":
            return self.home.turn(rest, True)
        if cmd == "/ha_off":
            return self.home.turn(rest, False)
        if cmd == "/ha_camera":
            return self.home.camera_snapshot(rest)
        if cmd == "/eoolii":
            return self.eoolii.command(rest)
        if cmd == "/eoolii_devices":
            return self.eoolii.devices()
        if cmd == "/eoolii_status":
            return self.eoolii.device_status(rest)
        if cmd == "/eoolii_events":
            return self.eoolii.events(rest or SETTINGS.camera_alert_query)
        if cmd == "/eoolii_live":
            return self.eoolii.live(rest)
        if cmd == "/closeli":
            return self.eoolii.command(rest)
        if cmd == "/closeli_status":
            return self.eoolii.status(live=("live" in rest.lower() or "real" in rest.lower()))
        if cmd == "/closeli_events":
            return self.eoolii.events(rest or SETTINGS.camera_alert_query)
        if cmd == "/closeli_live":
            return self.eoolii.live(rest)
        if cmd == "/closeli_setup":
            return self.eoolii.install_skills()
        if cmd == "/camara":
            return self.smart_camera_request(rest or "live")
        if cmd == "/echo_status":
            return self.echo.status()
        if cmd == "/echo_auth":
            return self.echo.auth_command(rest)
        if cmd == "/echo_devices":
            return self.echo.devices()
        if cmd in {"/echo_target", "/alexa_target"}:
            return self.echo.target_command(rest)
        if cmd in {"/alexa_mobile", "/echo_mobile"}:
            return self.echo.mobile_mode(rest)
        if cmd == "/echo_body":
            return self.echo.body_command(rest)
        if cmd == "/echo_autonomy":
            return self.echo.autonomy_command(rest)
        if cmd == "/echo_capabilities":
            return self.echo.capabilities()
        if cmd in {"/echo_see", "/echo_camera"}:
            return self.echo_see(rest)
        if cmd == "/echo":
            first = rest.strip().split(" ", 1)[0].lower() if rest.strip() else ""
            if first in {"camara", "camera", "ver", "ojos", "see"}:
                return self.echo_see(rest)
            return self.echo.command(rest)
        if cmd == "/aider_status":
            return self.aider.status(live=("live" in rest.lower() or "real" in rest.lower()))
        if cmd in {"/aider", "/code_agent"}:
            return self.aider.run(rest)
        if cmd in {"/brain", "/cerebro"}:
            return self.brain_status()
        if cmd in {"/authority", "/autoridad"}:
            return self.owner_authority()
        if cmd == "/security":
            return self.security()
        if cmd in {"/security_audit", "/audit_security", "/ethical_audit"}:
            return self.security_audit()
        if cmd == "/mobile_setup":
            return self.mobile_setup()
        if cmd in {"/mobile_link", "/link_mobile"}:
            return self.mobile_link()
        if cmd == "/mobile_remote":
            return self.mobile_remote()
        if cmd == "/mobile_sensors":
            return self.mobile_sensors()
        if cmd in {"/agent_bridges", "/bridges_status", "/integration_status"}:
            return self.agent_bridges_status()
        if cmd == "/agent_contracts":
            return self.agent_contracts()
        if cmd == "/agent_sync":
            return self.agent_sync(rest)
        if cmd in {"/agent_task", "/agents_task"}:
            return self.agent_collaboration(user_id, rest)
        if cmd == "/autonomy_boost":
            return self.autonomy_boost(rest)
        if cmd in {"/mind", "/mind_status", "/cognitive_map"}:
            return self.mind_status(user_id, rest)
        if cmd == "/self_audit":
            return self.self_audit()
        if cmd in {"/connections", "/conexiones", "/puentes"}:
            return self.connections_status()
        if cmd in {"/camera_diag", "/camera_diagnostics"}:
            return self.camera_diagnostics()
        if cmd == "/update_check":
            return self.update_check()
        if cmd == "/recovery_status":
            return self.recovery_status()
        if cmd in {"/defensa", "/cyberdefense"}:
            return self.defense()
        if cmd in {"/autostart", "/arranque"}:
            return self.autostart(rest)
        if cmd in {"/redundancia", "/redundancy"}:
            return self.redundancy()
        if cmd in {"/deploy_pack", "/despliegue"}:
            return self.deploy_pack()
        if cmd in {"/proactivo", "/predictivo"}:
            return self.predictive_briefing(user_id)
        if cmd == "/pc_status":
            return self.computer.pc_status()
        if cmd == "/pc_processes":
            return self.computer.get_processes()
        if cmd in {"/pc_open", "/app"}:
            return self.pc.open_target(rest)
        if cmd == "/code_tree":
            return self.pc.tree()
        if cmd == "/code_new":
            return self.pc.new_project(rest)
        if cmd == "/code_write":
            return self.pc.write_code(rest)
        if cmd == "/code_read":
            return self.pc.read_code(rest)
        if cmd == "/code_run":
            return self.pc.run_code(rest)
        if cmd == "/code_review":
            return self.pc.review_code(rest, self, user_id)
        if cmd == "/device_status":
            return self.devices.status()
        if cmd == "/device_package":
            return self.devices.package()
        if cmd == "/device_queue":
            return self.devices.queue(rest)
        if cmd == "/errors":
            return self.errors(rest)
        if cmd == "/backup":
            return self.backup()
        if cmd == "/cleanup":
            return self.cleanup()
        if cmd in {"/doctor", "/diagnose"}:
            return self.doctor()
        if cmd in {"/repair", "/fix"}:
            return self.repair()
        if cmd == "/learn":
            return self.learn(rest, user_id)
        if cmd in {"/command_center", "/center", "/centro"}:
            return self.command_center()
        if cmd == "/supervisor":
            return self.supervisor()
        if cmd == "/evolve":
            return self.evolve(rest, user_id)
        if cmd == "/gemini":
            return self.gemini(rest, user_id) if rest else self.gemini_api.health() + "\n" + self.colab_ai.health() + "\nUso: /gemini pregunta"
        if cmd == "/groq":
            return self.groq(rest, user_id) if rest else self.groq_api.health() + "\nUso: /groq pregunta"
        if cmd in {"/vision", "/ver_imagen"}:
            return self.vision_command(rest, user_id) if rest else "Uso: /vision ruta_imagen + salto opcional + pregunta"
        if cmd in {"/speak", "/voz"}:
            return self.speak(rest) if rest else "Uso: /speak texto para generar audio WAV"
        if cmd in {"/media", "/media_status"}:
            return self.media.health()
        if cmd == "/media_setup":
            return self.media.setup_help()
        if cmd == "/media_test":
            return self.media.selftest()
        if cmd == "/image":
            return self.media.generate_image(rest)
        if cmd == "/video":
            return self.media.generate_video(rest)
        if cmd == "/summarize":
            return self.summarize(rest, user_id) if rest else "Uso: /summarize texto, tema o ruta dentro de EVA_HOME"
        if cmd == "/translate":
            return self.translate(rest, user_id) if rest else "Uso: /translate idioma destino + salto + texto"
        if cmd == "/plan":
            return self.plan(rest, user_id) if rest else "Uso: /plan objetivo"
        if cmd == "/audit":
            return self.audit(rest, user_id) if rest else "Uso: /audit texto, plan o archivo"
        if cmd == "/prompt":
            return self.prompt_engineer(rest, user_id) if rest else "Uso: /prompt objetivo del prompt"
        if cmd == "/daily":
            return self.daily(user_id)
        if cmd == "/selftest":
            return self.selftest()
        if cmd == "/clear_errors":
            STORE.execute("DELETE FROM errors")
            return "Errores historicos limpiados."
        if cmd == "/perfil":
            return PRIME_PROFILE
        if cmd == "/expediente":
            return OWNER_DOSSIER
        if cmd in {"/linaje", "/guardian", "/familia_legado"}:
            return FAMILY_GUARDIAN_CHARTER
        if cmd == "/agentes":
            return PRIME_AGENTS
        if cmd == "/reset":
            return self.memory.clear_messages(user_id)
        if cmd in {"/familia", "/family", "/usuarios"}:
            return self.users.list()
        if cmd == "/autorizar":
            return self.authorize_user(rest)
        if cmd == "/promover":
            return self.promote_user(rest)
        if cmd == "/bloquear":
            return self.block_user(rest)
        if cmd == "/voice_setup":
            return self.setup_voice()
        if cmd == "/skills":
            return self.skills.list()
        if cmd == "/skill_add":
            name, _, instructions = rest.partition("\n")
            return self.skills.add(name, instructions)
        if cmd == "/use_skill":
            name, _, task = rest.partition("\n")
            return self.use_skill(name, task, user_id)
        if cmd == "/agent":
            return self.agent_task(user_id, rest, save_report=False) if rest else "Uso: /agent objetivo complejo"
        if cmd == "/report":
            return self.agent_task(user_id, rest, save_report=True) if rest else "Uso: /report objetivo o pregunta"
        if cmd == "/research":
            return self.research(rest, user_id) if rest else "Uso: /research tema"
        if cmd == "/jobs":
            return self.jobs.list(user_id)
        if cmd == "/deliver":
            return self.deliver_file(rest)
        if cmd == "/mode":
            if rest in {"economy", "balanced", "full"}:
                SETTINGS.mode = rest
                STORE.set_kv("mode", rest)
                return f"Modo cambiado a {rest}."
            return f"Modo actual: {SETTINGS.mode}. Usa /mode economy|balanced|full"
        if cmd == "/model":
            if rest:
                SETTINGS.ollama_model = rest
                self.ollama.model = rest
                STORE.set_kv("ollama_model", rest)
                return f"Modelo Ollama cambiado a {rest}."
            return f"Modelo actual: {self.ollama.model}\n{self.ollama.health()}"
        if cmd == "/pull":
            if not rest:
                return "Uso: /pull modelo_ollama"
            return self.pull_model(rest)
        if cmd == "/memory":
            if not rest:
                return "Uso: /memory texto"
            self.memory.save("Manuel", rest, user_id, ["manual"])
            return "Memoria guardada."
        if cmd == "/recall":
            return "\n\n".join(self.memory.search(rest or " ".join(self.memory.recent(5)), 12)) or "Sin recuerdos."
        if cmd == "/scan":
            root = SETTINGS.home if rest.lower() == "all" else (Path(rest).expanduser().resolve() if rest else SETTINGS.home / "docs")
            if not str(root).startswith(str(SETTINGS.home)) and not env_bool("EVA_ALLOW_EXTERNAL_SCAN", False):
                return f"Por seguridad escaneo dentro de {SETTINGS.home}. Activa EVA_ALLOW_EXTERNAL_SCAN=true si quieres otra ruta."
            return self.docs.scan(root)
        if cmd == "/docs":
            return "\n\n".join(self.docs.search(rest, 10)) or "Sin documentos relevantes."
        if cmd == "/files":
            return self.list_files(rest)
        if cmd == "/web":
            return self.web.search(rest, 6) if rest else "Uso: /web consulta"
        if cmd == "/url":
            return self.web.read_url(rest) if rest else "Uso: /url https://..."
        if cmd == "/save":
            name, _, content = rest.partition("\n")
            if not name or not content:
                return "Uso: /save archivo.txt\\ncontenido"
            safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", name)[:120]
            path = SETTINGS.home / "outputs" / safe
            path.write_text(content, encoding="utf-8")
            return f"Guardado: {path}"
        if cmd == "/read":
            if not rest:
                return "Uso: /read ruta"
            path = Path(rest).expanduser().resolve()
            if not str(path).startswith(str(SETTINGS.home)):
                return "Lectura bloqueada fuera de EVA_HOME."
            if not path.exists() or not path.is_file():
                return "Archivo no encontrado."
            return Documents().read_file(path, 8000)
        if cmd == "/python":
            return self.sandbox.run(rest, owner=is_admin(user_id)) if rest else "Uso: /python codigo"
        if cmd == "/task":
            return self.tasks.add(rest) if rest else "Uso: /task titulo"
        if cmd == "/tasks":
            return self.tasks.list()
        if cmd == "/done":
            return self.tasks.done(rest) if rest else "Uso: /done id"
        if cmd == "/reflect":
            return self.reflect(rest or "Haz una reflexion de mantenimiento.")
        if cmd == "/export":
            return f"Exportado: {self.memory.export()}"
        return None


    def panel(self) -> str:
        open_tasks = STORE.query("SELECT COUNT(*) AS n FROM tasks WHERE status='open'")[0]["n"]
        docs = STORE.query("SELECT COUNT(DISTINCT path) AS n FROM docs")[0]["n"]
        memories = STORE.query("SELECT COUNT(*) AS n FROM memories")[0]["n"]
        jobs = STORE.query("SELECT COUNT(*) AS n FROM jobs")[0]["n"]
        return "\n".join([
            f"{APP_NAME} {APP_VERSION}",
            "Panel rapido:",
            f"- Modo: {STORE.get_kv('mode', SETTINGS.mode)}",
            f"- Tareas abiertas: {open_tasks}",
            f"- Documentos indexados: {docs}",
            f"- Memorias: {memories}",
            f"- Trabajos registrados: {jobs}",
            f"- Backend remoto: {SETTINGS.remote_worker_url or 'no'}",
            f"- {self.colab_ai.health()}",
            f"- {self.gemini_api.health()}",
            f"- {self.groq_api.health()}",
            f"- OpenClaw: {SETTINGS.openclaw_mode} ({SETTINGS.openclaw_gateway_url or 'sin gateway'})",
            "\nAcciones sugeridas: /health, /providers, /claw_status, /security, /scan, /daily, /backup.",
        ])

    def stats(self) -> str:
        tables = ["messages", "memories", "docs", "tasks", "jobs", "events", "errors", "skills", "reflections"]
        lines = ["Estadisticas EVA:"]
        for table in tables:
            try:
                n = STORE.query(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
                lines.append(f"- {table}: {n}")
            except Exception as exc:
                lines.append(f"- {table}: error {exc}")
        try:
            db_size = (SETTINGS.home / "state" / "eva.sqlite3").stat().st_size
            lines.append(f"- sqlite: {db_size/1024/1024:.2f} MB")
        except Exception:
            pass
        return "\n".join(lines)

    def safe_config(self) -> str:
        token_state = "OK" if SETTINGS.telegram_token else "FALTA"
        return "\n".join([
            "Configuracion segura, sin secretos:",
            f"- EVA_HOME: {SETTINGS.home}",
            f"- TELEGRAM_BOT_TOKEN: {token_state}",
            f"- usuarios autorizados para chat: {bool(SETTINGS.allowed_user_ids)}",
            f"- admins delegados definidos: {bool(SETTINGS.admin_user_ids)}",
            f"- owner reclamado: {owner_id() is not None}",
            f"- modo: {STORE.get_kv('mode', SETTINGS.mode)}",
            f"- perfil RAM: {'ligero 8GB' if SETTINGS.low_ram_mode else 'normal'}; jobs={SETTINGS.job_max_workers}; ollama_local_max={SETTINGS.ollama_local_max_predict}",
            f"- Ollama: {SETTINGS.ollama_host} / {SETTINGS.ollama_model}",
            f"- worker remoto: {SETTINGS.remote_worker_url or 'no configurado'}",
            f"- Colab AI: {self.colab_ai.health()}",
            f"- Gemini API: {'OK' if SETTINGS.gemini_api_key else 'no configurada'}",
            f"- Gemini preferido: {SETTINGS.prefer_gemini}",
            f"- Google Workspace: {'OK' if self.google_workspace.configured() and self.google_workspace.dependencies_ready() else 'pendiente'}; gmail/calendar/drive",
            f"- Groq API: {'OK' if SETTINGS.groq_api_key else 'no configurada'}, preferido={SETTINGS.prefer_groq}",
            f"- OpenRouter: {'OK' if SETTINGS.openrouter_api_key else 'no configurado'}, activo={SETTINGS.use_openrouter_fallback}",
            f"- OpenClaw: modo={SETTINGS.openclaw_mode}, gateway={SETTINGS.openclaw_gateway_url or 'no'}, workspace={SETTINGS.openclaw_workspace}",
            f"- Home Assistant: {'OK' if SETTINGS.home_assistant_token else 'no configurado'} en {SETTINGS.home_assistant_url or 'no'}",
            f"- Echo Show: notify={SETTINGS.echo_ha_notify_service or 'no'}, AlexaPy={'OK' if self.echo.alexapy_available() else 'no'}",
            f"- Eoolii/Closeli camara: {'OK' if self.eoolii.configured() else 'no configurada'}, device={SETTINGS.eoolii_device_name}",
            f"- Aider: {'activo' if SETTINGS.aider_enabled else 'desactivado'}, modelo={SETTINGS.aider_model}, workspace={SETTINGS.aider_workspace}",
            f"- Ruflo: {'activo' if SETTINGS.ruflo_enabled else 'desactivado'}, workspace={SETTINGS.ruflo_workspace}, disponible={self.ruflo.available()}",
            f"- Ruflo low RAM: workers={SETTINGS.ruflo_daemon_workers}, min_free={SETTINGS.ruflo_min_free_memory_percent}%, node_heap={SETTINGS.ruflo_node_old_space_mb}MB",
            f"- Imagen backend: {SETTINGS.image_backend}, SD WebUI: {SETTINGS.sd_webui_url or 'no'}",
            f"- Imagen cloud API: {'OK' if SETTINGS.image_api_key else 'no configurada'}",
            f"- voz: modelo={SETTINGS.voice_model}, idioma={SETTINGS.voice_language}, auto_install={SETTINGS.voice_auto_install}",
            f"- Malla cognitiva: {'activa' if SETTINGS.cognitive_mesh_enabled else 'desactivada'}, autoauditoria cada {SETTINGS.cognitive_self_audit_minutes} min",
            f"- rate limit: {SETTINGS.rate_limit_per_minute}/min normal, {SETTINGS.heavy_rate_limit_per_minute}/min pesado",
        ])

    def providers(self) -> str:
        examples = [
            "general/local/PC/codigo -> APIs primero; Ollama queda como respaldo local si las APIs no responden",
            "rapido/voz/transcripcion -> Groq primero si esta disponible",
            "analisis profundo/explicacion/investigacion -> Gemini primero si esta disponible",
            "OpenRouter -> respaldo API con modelos :free configurados cuando este activo",
        ]
        return "\n".join([
            "Proveedores IA y multimedia:",
            f"- Remoto privado: {SETTINGS.remote_worker_url or 'no configurado'}",
            "- Politica activa: proveedores API gratuitos primero; Ollama no bloquea acciones, solo respalda local/offline.",
            f"- {self.ollama.health()}",
            f"- {self.gemini_api.health()}",
            f"- {self.groq_api.health()}",
            f"- {self.openrouter_api.health()}",
            f"- OpenClaw integrado: modo={SETTINGS.openclaw_mode}, gateway opcional={SETTINGS.openclaw_gateway_url or 'no'}, cli={SETTINGS.openclaw_cli}",
            f"- Malla cognitiva ligera: {'activa' if SETTINGS.cognitive_mesh_enabled else 'apagada'}; usa SQLite/mesh, no GPU ni embeddings obligatorios.",
            f"- Contrato tool-calls: trace={'on' if SETTINGS.cognitive_trace_enabled else 'off'}, native_tools={'on' if SETTINGS.use_gemini_native_tools else 'off'}, cache={'on' if SETTINGS.use_gemini_context_cache else 'off'}, router_v2={'on' if SETTINGS.use_hybrid_router_v2 else 'off'}",
            f"- Home Assistant Bridge: {'configurado' if self.home.configured() else 'pendiente'}",
            f"- Echo Bridge: notify={SETTINGS.echo_ha_notify_service or 'no'}, alexapy={self.echo.alexapy_available()}",
            f"- Eoolii Bridge: {'configurado' if self.eoolii.configured() else 'pendiente'}",
            f"- Google Workspace Bridge: {'configurado' if self.google_workspace.configured() and self.google_workspace.dependencies_ready() else 'pendiente'}; /google_status live",
            f"- Aider Bridge: enabled={SETTINGS.aider_enabled}, model={SETTINGS.aider_model}",
            f"- Ruflo Bridge: enabled={SETTINGS.ruflo_enabled}, available={self.ruflo.available()}, workspace={SETTINGS.ruflo_workspace}",
            f"- {self.colab_ai.health()}",
            "Router dinamico de cerebros:",
            *[f"- {item}" for item in examples],
            "",
            "Multimedia:",
            self.media.health(),
        ])

    def capabilities(self) -> str:
        owner_fixed = bool(SETTINGS.owner_user_ids or owner_id())
        return "\n".join([
            f"EVA-NEXUS capacidades activas {APP_VERSION}:",
            f"- Identidad de Manuel/admin permanente: {'OK' if owner_fixed else 'pendiente'}",
            f"- Vision/Ojos: {'OK Gemini Vision' if SETTINGS.gemini_api_key else 'pendiente GEMINI_API_KEY'}",
            f"- Oidos: {'OK Groq Whisper' if SETTINGS.groq_api_key and SETTINGS.prefer_groq_voice else 'local/fallback'}",
            f"- Google Workspace: {'OK' if self.google_workspace.configured() and self.google_workspace.dependencies_ready() else 'pendiente OAuth/deps'}; comandos /google_status, /gmail_status, /calendar_status, /drive_status.",
            "- Voz propia: OK por Windows Speech con /speak o peticion natural.",
            f"- Proactividad predictiva: {'activa' if SETTINGS.proactive_notifications else 'desactivada'} cada {SETTINGS.proactive_interval_minutes} min.",
            f"- Mente cognitiva: {'activa' if SETTINGS.cognitive_mesh_enabled else 'apagada'}; conecta objetivos con habilidades, herramientas reales y verificacion.",
            "- Ciberdefensa activa: rate limit, permisos por rol, redaccion de secretos, sandbox y defensa /defensa.",
            "- Redundancia fisica: supervisor 24/7, tarea Windows, backups ZIP y paquete de despliegue.",
            "- Autodespliegue seguro: /deploy_pack crea paquete para otro PC/servidor sin copiar secretos.",
            f"- Operador PC: {'activo' if SETTINGS.pc_control_enabled else 'desactivado'}; workspace {SETTINGS.code_workspace}",
            f"- Dispositivos propios: {'activo' if SETTINGS.device_control_enabled else 'desactivado'}; secreto {'configurado' if SETTINGS.device_shared_secret else 'pendiente'}.",
            f"- OpenRouter: {'OK' if SETTINGS.openrouter_api_key and SETTINGS.use_openrouter_fallback else 'pendiente/desactivado'}.",
            f"- OpenClaw integrado: modo {SETTINGS.openclaw_mode}; comandos /claw, /claw_status y /claw_setup.",
            f"- Home Assistant: {'OK' if self.home.configured() else 'pendiente'}; comandos /ha_setup, /ha_status, /ha_entities, /ha, /ha_camera.",
            f"- Camara Eoolii/Closeli: {'OK' if self.eoolii.configured() else 'pendiente'}; comandos /closeli_status, /closeli_live, /eoolii_status y /camara.",
            f"- Alexa Body: notify={SETTINGS.echo_ha_notify_service or 'pendiente'}, AlexaPy={'OK' if self.echo.alexapy_available() else 'pendiente'}; comandos /alexa_mobile, /echo_status y /echo.",
            f"- Aider code agent: {'OK' if SETTINGS.aider_enabled else 'desactivado'}; modelo {SETTINGS.aider_model}; comandos /aider_status y /aider.",
            f"- Ruflo swarm/hive: {'OK' if self.ruflo.available() else 'pendiente'}; comandos /ruflo_status, /ruflo, /swarm y /hive.",
            "- Comandos naturales: aprende, recuerda, busca, crea imagen, habla, diagnostica, repara, planifica.",
        ])

    def abilities_status(self, live: bool = False) -> str:
        """Inventario ejecutable: muestra capacidades reales sin exponer secretos."""
        rows: List[Tuple[str, str, str]] = []

        def add(name: str, ok: bool, detail: str = "", warn: bool = False) -> None:
            state = "OK" if ok else ("WARN" if warn else "ERROR")
            rows.append((state, name, detail))

        try:
            STORE.execute("SELECT 1")
            add("Memoria SQLite", True, "base persistente responde")
        except Exception as exc:
            add("Memoria SQLite", False, str(exc))

        try:
            msg_count = STORE.query("SELECT COUNT(*) AS n FROM messages")[0]["n"]
            mem_count = STORE.query("SELECT COUNT(*) AS n FROM memories")[0]["n"]
            skill_count = STORE.query("SELECT COUNT(*) AS n FROM skills")[0]["n"]
            add("Memoria conversacional", True, f"{msg_count} mensajes, {mem_count} memorias, {skill_count} habilidades")
        except Exception as exc:
            add("Memoria conversacional", False, str(exc), warn=True)

        add("Telegram token", bool(SETTINGS.telegram_token), "configurado" if SETTINGS.telegram_token else "falta TELEGRAM_BOT_TOKEN")
        if live:
            reachable = False
            try:
                probe = globals().get("telegram_api_reachable")
                reachable = bool(probe(timeout=5)) if probe else False
            except Exception:
                reachable = False
            add("Telegram API", reachable, "red disponible" if reachable else "no reachable desde este proceso", warn=not reachable)

        add("Manuel/admin permanente", bool(SETTINGS.owner_user_ids or owner_id()), "owner configurado" if (SETTINGS.owner_user_ids or owner_id()) else "configura EVA_OWNER_TELEGRAM_IDS", warn=not bool(SETTINGS.owner_user_ids or owner_id()))
        add("Usuarios familiares", SETTINGS.family_self_register, f"registro familiar {'activo' if SETTINGS.family_self_register else 'cerrado'}")
        add("Ollama local", "activo" in self.ollama.health().lower(), self.ollama.health(), warn=True)
        add("Gemini texto", bool(SETTINGS.gemini_api_key and SETTINGS.use_gemini_fallback), self.gemini_api.health(), warn=not bool(SETTINGS.gemini_api_key))
        add("Gemini Vision", bool(SETTINGS.gemini_api_key and SETTINGS.use_gemini_fallback), "listo para fotos de Telegram y /vision", warn=not bool(SETTINGS.gemini_api_key))
        add("Groq texto", bool(SETTINGS.groq_api_key and SETTINGS.use_groq_fallback), self.groq_api.health(), warn=not bool(SETTINGS.groq_api_key))
        add("Groq Whisper", bool(SETTINGS.groq_api_key and SETTINGS.prefer_groq_voice), f"modelo {SETTINGS.groq_transcribe_model}", warn=not bool(SETTINGS.groq_api_key))
        add("OpenRouter", bool(SETTINGS.openrouter_api_key and SETTINGS.use_openrouter_fallback), self.openrouter_api.health(), warn=not bool(SETTINGS.openrouter_api_key))
        add(
            "Google Workspace",
            bool(self.google_workspace.configured() and self.google_workspace.dependencies_ready()),
            "Gmail/Calendar/Drive listos" if self.google_workspace.configured() and self.google_workspace.dependencies_ready() else "requiere dependencias y OAuth token",
            warn=True,
        )
        add("OpenClaw integrado", self.openclaw.mode() != "disabled", f"modo {self.openclaw.mode()}, workspace {SETTINGS.openclaw_workspace}", warn=self.openclaw.mode() == "internal")
        add("Home Assistant Bridge", self.home.configured(), SETTINGS.home_assistant_url or "sin URL", warn=not self.home.configured())
        add("Eoolii Camera Bridge", self.eoolii.configured(), f"device {SETTINGS.eoolii_device_name or SETTINGS.eoolii_device_id}", warn=not self.eoolii.configured())
        add("Echo Show Bridge", bool(SETTINGS.echo_ha_notify_service or self.echo.alexa_configured()), self.echo.status().replace("\n", " | ")[:240], warn=not bool(SETTINGS.echo_ha_notify_service or self.echo.alexa_configured()))
        add("Aider Bridge", SETTINGS.aider_enabled, f"modelo {SETTINGS.aider_model}, workspace {SETTINGS.aider_workspace}", warn=not SETTINGS.aider_enabled)
        add("Ruflo Bridge", self.ruflo.available(), f"workspace {SETTINGS.ruflo_workspace}", warn=not self.ruflo.available())
        add("Web search", True, "DuckDuckGo/HTML reader configurado")
        add("Documentos RAG", SETTINGS.docs_path.exists() if hasattr(SETTINGS, "docs_path") else (SETTINGS.home / "docs").exists(), str(SETTINGS.home / "docs"))
        add("Imagen Pollinations", SETTINGS.use_pollinations_image, f"modelo {SETTINGS.pollinations_model}")
        add("Imagen cloud", bool(SETTINGS.image_api_key), f"modelo {SETTINGS.image_api_model}" if SETTINGS.image_api_key else "sin clave; usa Pollinations/procedural", warn=not bool(SETTINGS.image_api_key))

        try:
            import PIL  # noqa: F401
            add("Imagen procedural", True, "Pillow OK")
        except Exception as exc:
            add("Imagen procedural", False, f"Pillow no disponible: {exc}", warn=True)

        try:
            import imageio  # noqa: F401
            add("Video procedural", True, "imageio OK")
        except Exception as exc:
            add("Video procedural", False, f"imageio no disponible: {exc}", warn=True)

        try:
            import telegram  # noqa: F401
            add("python-telegram-bot", True, "libreria importable")
        except Exception as exc:
            add("python-telegram-bot", False, str(exc))

        add("Operador PC", SETTINGS.pc_control_enabled, f"workspace {SETTINGS.code_workspace}", warn=not SETTINGS.pc_control_enabled)
        add("Relay dispositivos", SETTINGS.device_control_enabled and bool(SETTINGS.device_shared_secret), "activo con secreto" if SETTINGS.device_shared_secret else "pendiente secreto", warn=True)
        watchdog = Path(__file__).resolve().parents[1] / "EVA_NEXUS_DRIVE" / "supervisor" / "EVA_24_7_WATCHDOG.py"
        add("Supervisor 24/7", watchdog.exists(), f"watchdog unico: {watchdog}")
        add("Comandos naturales", True, "aprende, recuerda, busca, imagen, voz, diagnostica, repara, planifica")

        if live:
            out = self.sandbox.run("print('eva_selftest_ok')", owner=True)
            add("Sandbox Python", "eva_selftest_ok" in out, out.strip()[:160], warn="eva_selftest_ok" not in out)
            chunks = split_telegram("x" * 5000)
            add("Division Telegram", len(chunks) >= 2, f"{len(chunks)} partes para respuesta larga")

        counts = {"OK": 0, "WARN": 0, "ERROR": 0}
        for state, _name, _detail in rows:
            counts[state] += 1
        lines = [
            f"Habilidades reales EVA {APP_VERSION}",
            f"Modo prueba: {'live' if live else 'inventario rapido'}",
            f"Resumen: {counts['OK']} OK, {counts['WARN']} avisos, {counts['ERROR']} errores",
            "",
        ]
        for state, name, detail in rows:
            prefix = "OK" if state == "OK" else ("AVISO" if state == "WARN" else "ERROR")
            lines.append(f"- {prefix}: {name} - {detail}")
        lines.append("")
        lines.append("Para prueba profunda desde Telegram usa /selftest o /pruebas. Para reparar usa /doctor y /repair.")
        return "\n".join(lines)

    def brain_status(self) -> str:
        mode = STORE.get_kv("mode", SETTINGS.mode)
        provider_order = ", ".join(self.brain_order_for_task([{"role": "user", "content": "analisis profundo codigo PC investigacion"}]))
        return "\n".join([
            f"Cerebro EVA {APP_VERSION}:",
            f"- Modo conversacional: {mode}",
            f"- Contexto maximo: {SETTINGS.max_context_chars} chars",
            f"- Respuesta maxima antes de archivo respaldo: {SETTINGS.max_answer_chars} chars",
            f"- Minimo objetivo de respuesta: {SETTINGS.answer_min_chars} chars",
            f"- Pasadas de calidad/reflexion: {SETTINGS.answer_quality_passes}",
            f"- Tokens Ollama: {SETTINGS.ollama_num_predict}",
            f"- Tokens agentes: {SETTINGS.agent_num_predict}",
            f"- Malla cognitiva: {'activa' if SETTINGS.cognitive_mesh_enabled else 'apagada'}; autoauditoria cada {SETTINGS.cognitive_self_audit_minutes} min",
            f"- Modo PC seguro: embeddings MemoryCore={'on' if SETTINGS.embeddings_enabled else 'off'}, jobs={SETTINGS.job_max_workers}, Ollama solo respaldo",
            f"- Perfil RAM: {'ligero 8GB' if SETTINGS.low_ram_mode else 'normal'}; Ruflo workers={SETTINGS.ruflo_daemon_workers}, min_free={SETTINGS.ruflo_min_free_memory_percent}%",
            f"- Contrato tool-calls: trace={'on' if SETTINGS.cognitive_trace_enabled else 'off'}, native_tools={'on' if SETTINGS.use_gemini_native_tools else 'off'}, multimodal_direct={'on' if SETTINGS.use_gemini_multimodal_direct else 'off'}",
            f"- Orden proveedores muestra: {provider_order}",
            f"- OpenClaw: modo={self.openclaw.mode()}, workspace={SETTINGS.openclaw_workspace}",
            f"- Autoridad del dueno: {SETTINGS.owner_authority_mode}",
            "- Tecnicas activas: memoria RAG, conversacion reciente, habilidades, malla cognitiva, pensamiento fractal, plan/auditoria, OpenClaw integrado, autorreparacion, continuacion anti-corte y refinamiento Self-Refine ligero.",
        ])

    def resource_profile_status(self) -> str:
        snap = system_memory_snapshot()
        total = snap.get("total_gb", 0.0)
        available = snap.get("available_gb", 0.0)
        used = snap.get("used_percent", 0.0)
        pressure = "alta" if available and available < 1.0 else "media" if available and available < 2.0 else "normal"
        raw_profile = os.getenv("EVA_RESOURCE_PROFILE", "auto").strip() or "auto"
        legacy_low = os.getenv("EVA_LOW_RAM_MODE", "")
        lines = [
            f"Perfil adaptable de recursos EVA {APP_VERSION}:",
            f"- Perfil configurado: {raw_profile}",
            f"- Perfil detectado: {SETTINGS.resource_profile}",
            f"- RAM total: {total:.1f} GB | libre: {available:.1f} GB | uso: {used:.0f}% | presion: {pressure}",
            f"- Low RAM activo: {SETTINGS.low_ram_mode}",
            f"- Override legado EVA_LOW_RAM_MODE: {legacy_low or 'no'}",
            "",
            "Parametros activos:",
            f"- Jobs EVA: {SETTINGS.job_max_workers}",
            f"- Ollama local max predict: {SETTINGS.ollama_local_max_predict}",
            f"- Aider modelo configurado: {SETTINGS.aider_model}",
            f"- Aider modelo efectivo: {self.aider.effective_model()}",
            f"- Ruflo workers: {SETTINGS.ruflo_daemon_workers}",
            f"- Ruflo stop after task: {SETTINGS.ruflo_stop_after_task}",
            f"- Ruflo min free memory: {SETTINGS.ruflo_min_free_memory_percent}%",
            f"- Ruflo Node heap: {SETTINGS.ruflo_node_old_space_mb} MB",
            "",
            "Regla de adaptacion:",
            "- 8 GB aprox: perfil low, Ruflo bajo demanda, Aider local ligero si aplica.",
            "- 16 GB aprox: perfil balanced al reiniciar, mas margen sin perder seguridad.",
            "- 24+ GB: perfil performance al reiniciar, mas paralelismo y contexto local.",
        ]
        if raw_profile.lower() != "auto":
            lines.append("Nota: si quieres adaptacion automatica pura, usa EVA_RESOURCE_PROFILE=auto o elimina el override.")
        return "\n".join(lines)

    def introspection_command(self, user_id: int, rest: str = "") -> str:
        objective = clean_text(rest or "mantener a EVA estable, autonoma y precisa", 1200)
        audit = self.self_audit()
        resource = self.resource_profile_status()
        autonomy = self.autonomy_governor.status_text(self, user_id, objective)
        camera = self.eoolii.status(live=False)
        agents = "\n".join([
            f"- Aider: modelo efectivo {self.aider.effective_model()} | enabled={SETTINGS.aider_enabled}",
            f"- OpenClaw: modo={self.openclaw.mode()} | gateway={SETTINGS.openclaw_gateway_url}",
            f"- Ruflo: available={self.ruflo.available()} | bajo demanda={SETTINGS.ruflo_stop_after_task}",
        ])
        rows = STORE.query("SELECT ts,content FROM reflections ORDER BY id DESC LIMIT 3")
        previous = "\n".join(f"- {row['ts']}: {clean_text(row['content'], 220)}" for row in rows) or "- Sin reflexiones previas."
        reflection = "\n".join([
            f"Reflexion metacognitiva EVA {APP_VERSION}:",
            f"- Objetivo: {objective}",
            f"- Perfil recurso: {SETTINGS.resource_profile}; presion RAM observada en /resource_profile.",
            "- Criterio: no simular ejecuciones; preferir API/cerebro adecuado; usar agentes bajo demanda; verificar antes de afirmar.",
            "- Aprendizaje: si Aider/OpenClaw/Ruflo fallan, EVA debe reportar causa, guardar evidencia y elegir fallback real sin fingir.",
        ])
        STORE.execute("INSERT INTO reflections(ts,content) VALUES(?,?)", [utc_now(), clean_text(reflection, 4000)])
        STORE.event("metacognition.introspection", {"user_id": user_id, "objective": objective[:240], "profile": SETTINGS.resource_profile})
        return clean_text("\n\n".join([
            reflection,
            "RECURSOS:\n" + resource,
            "AUTOAUDITORIA:\n" + clean_text(audit, 1800),
            "AUTONOMIA:\n" + clean_text(autonomy, 1800),
            "AGENTES:\n" + agents,
            "CAMARA:\n" + clean_text(camera, 1400),
            "REFLEXIONES RECIENTES:\n" + previous,
        ]), SETTINGS.max_answer_chars)

    def owner_authority(self) -> str:
        return "\n".join([
            "Autoridad de Manuel/admin:",
            "- Manuel es el dueno permanente configurado y conserva privilegios maximos dentro de EVA.",
            "- La ultima palabra operativa sobre EVA es de Manuel; ningun subagente, habilidad ni actualizacion puede degradar esa autoridad.",
            "- Usuarios permitidos para chat no son admin; admin solo owner, admins delegados o perfil owner/admin.",
            "- EVA debe activar comandos internos cuando entiendes una orden natural; no debe exigirte sintaxis si puede inferirla.",
            "- Acciones locales fuertes usan modo confirmacion: EVA explica alcance y pide una orden clara antes de tocar zonas sensibles.",
            "- Hacking etico permitido solo para tus propios sistemas, con alcance defensivo, auditoria y sin dano a terceros.",
            "- Escritura/ejecucion automatica de codigo se hace en code_projects para evitar dano accidental y mantener trazabilidad.",
            "- Equipos remotos: solo dispositivos tuyos con agente instalado y secreto compartido.",
            "- Si algo no puede ejecutarse de forma segura o legal desde Telegram, EVA debe darte la ruta manual exacta y registrar el aprendizaje.",
        ])

    def security(self) -> str:
        return "\n".join([
            "Seguridad EVA Telegram:",
            f"- Bot publico: {SETTINGS.public_bot}",
            f"- Usuarios autorizados para chat en .env: {bool(SETTINGS.allowed_user_ids)}",
            f"- Admins delegados en .env: {bool(SETTINGS.admin_user_ids)}",
            f"- Dueno permanente en .env: {bool(SETTINGS.owner_user_ids)}",
            f"- Dueno reclamado: {owner_id() is not None}",
            f"- Autoclaim primer usuario: {SETTINGS.first_user_autoclaim}",
            f"- Registro familiar: {SETTINGS.family_self_register}",
            f"- Perfiles familiares: {len(STORE.query('SELECT 1 FROM user_profiles WHERE active=1'))}",
            f"- Max upload: {SETTINGS.max_upload_mb} MB",
            f"- Sandbox timeout: {SETTINGS.sandbox_timeout}s",
            f"- Rate limit normal: {SETTINGS.rate_limit_per_minute}/min",
            f"- Rate limit pesado: {SETTINGS.heavy_rate_limit_per_minute}/min",
            f"- OpenClaw: modo {self.openclaw.mode()}, workspace dentro de EVA_HOME={str(SETTINGS.openclaw_workspace).startswith(str(SETTINGS.home))}",
            f"- Home Assistant token: {'OK' if SETTINGS.home_assistant_token else 'FALTA'}; entidades limitadas: {', '.join(SETTINGS.home_assistant_entities) or 'sin filtro'}",
            f"- Eoolii token: {'OK' if SETTINGS.eoolii_token else 'ver ~/.openclaw/.env'}; device fijo: {bool(SETTINGS.eoolii_device_id)}",
            f"- Aider workspace dentro de EVA_HOME: {str(SETTINGS.aider_workspace).startswith(str(SETTINGS.home))}",
            "- Secretos: redaccion activa en logs, Command Center y respuestas de diagnostico.",
            "- Lectura, entrega y escaneo de archivos quedan dentro de EVA_HOME salvo permiso explicito.",
            "- Auditor defensivo: /security_audit revisa secretos, permisos, proxy Alexa, Home Assistant y superficie de comandos.",
            "- Hacking etico: permitido solo como defensa autorizada de tus equipos/cuentas/red, sin explotacion ofensiva ni terceros.",
        ])

    def autostart(self, rest: str = "") -> str:
        task_name = "EVA_NEXUS_24_7_WATCHDOG"
        action = rest.strip().lower()
        installer = Path(__file__).resolve().with_name("INSTALAR_EVA_PRIME_24_7_WINDOWS.ps1")
        startup_dir = Path(os.getenv("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        startup_cmd = startup_dir / "EVA_NEXUS_24_7_WATCHDOG.cmd"
        startup_vbs = startup_dir / "EVA_NEXUS_24_7_WATCHDOG.vbs"
        query = "No verificado."
        if os.name == "nt":
            try:
                proc = subprocess.run(
                    ["schtasks.exe", "/Query", "/TN", task_name, "/FO", "LIST"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=20,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                query = "Instalada." if proc.returncode == 0 else "No instalada o sin permisos para verla."
            except Exception as exc:
                query = f"No pude consultar schtasks: {exc}"
        if action in {"install", "instalar", "reinstalar"}:
            if os.name != "nt":
                return "Autostart automatico solo esta implementado para Windows en esta version."
            if not installer.exists():
                return f"No encontre instalador: {installer}"
            try:
                proc = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(installer)],
                    cwd=str(installer.parent),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=120,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                status = "OK" if proc.returncode == 0 else f"FALLO {proc.returncode}"
                return f"Autostart instalacion: {status}\n{(proc.stdout or '')[-2500:]}"
            except Exception as exc:
                STORE.error("autostart.install", exc)
                return f"No pude instalar autostart: {exc}"
        return "\n".join([
            "Arranque automatico EVA:",
            f"- Tarea watchdog Windows: {query}",
            f"- Startup watchdog oculto VBS: {'instalado' if startup_vbs.exists() else 'no instalado'}",
            f"- Startup watchdog CMD visible: {'presente; quitar si abre ventana doble' if startup_cmd.exists() else 'no instalado'}",
            f"- Script supervisor unico: {Path(__file__).resolve().parents[1] / 'EVA_NEXUS_DRIVE' / 'supervisor' / 'EVA_24_7_WATCHDOG.py'}",
            "- Para reinstalar desde Telegram: /autostart install",
            "- Para Windows manual: ejecuta INSTALAR_EVA_PRIME_24_7_WINDOWS.ps1 (delega al watchdog unico)",
        ])

    def defense(self) -> str:
        errors = int(STORE.query("SELECT COUNT(*) AS n FROM errors")[0]["n"])
        public_risk = SETTINGS.public_bot and not SETTINGS.allowed_user_ids and not SETTINGS.owner_user_ids
        env_exists = Path(__file__).resolve().with_name(".env").exists()
        backup_count = len(list((SETTINGS.home / "exports" / "backups").glob("eva_backup_*.zip"))) if (SETTINGS.home / "exports" / "backups").exists() else 0
        recommendations = []
        if public_risk:
            recommendations.append("Desactivar EVA_PUBLIC_BOT o fijar IDs autorizados.")
        if not SETTINGS.owner_user_ids:
            recommendations.append("Fijar EVA_OWNER_TELEGRAM_IDS para sobrevivir a reinicios o DB nueva.")
        if errors:
            recommendations.append("Ejecutar /errors y /repair.")
        if backup_count < 1:
            recommendations.append("Ejecutar /backup para redundancia.")
        if not recommendations:
            recommendations.append("Sin alertas criticas.")
        return "\n".join([
            "Ciberdefensa activa EVA:",
            f"- .env presente: {env_exists}",
            f"- Bot publico riesgoso: {public_risk}",
            f"- Owner permanente: {bool(SETTINGS.owner_user_ids)}",
            f"- Errores registrados: {errors}",
            f"- Backups disponibles: {backup_count}",
            f"- Rate limits: {SETTINGS.rate_limit_per_minute}/min normal, {SETTINGS.heavy_rate_limit_per_minute}/min pesado",
            "- Secretos: redaccion activa.",
            "Recomendaciones:",
            *[f"- {item}" for item in recommendations],
        ])

    def redundancy(self) -> str:
        backup_dir = SETTINGS.home / "exports" / "backups"
        backups = sorted(backup_dir.glob("eva_backup_*.zip"), key=lambda x: x.stat().st_mtime, reverse=True) if backup_dir.exists() else []
        latest = str(backups[0]) if backups else "sin backups todavia"
        return "\n".join([
            "Redundancia EVA:",
            f"- Supervisor 24/7: {(Path(__file__).resolve().parents[1] / 'EVA_NEXUS_DRIVE' / 'supervisor' / 'EVA_24_7_WATCHDOG.py').exists()}",
            f"- Health local: http://{SETTINGS.health_host}:{SETTINGS.health_port}/health",
            f"- Backups: {len(backups)}",
            f"- Ultimo backup: {latest}",
            f"- Base persistente: {SETTINGS.home / 'state' / 'eva.sqlite3'}",
            "- Recomendado: /backup semanal y /deploy_pack antes de mover a otro PC.",
        ])

    def deploy_pack(self) -> str:
        try:
            import zipfile
            out_dir = SETTINGS.home / "exports" / "deploy"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"eva_deploy_pack_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.zip"
            root = Path(__file__).resolve().parent
            excluded_dirs = {".venv", "__pycache__", ".git"}
            excluded_files = {".env"}
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for item in root.rglob("*"):
                    rel = item.relative_to(root)
                    if any(part in excluded_dirs for part in rel.parts):
                        continue
                    if item.name in excluded_files:
                        continue
                    if item.is_file():
                        z.write(item, Path("EVA_NEXUS_ONLINE_24_7_TELEGRAM") / rel)
                readme = (
                    "EVA deploy pack seguro.\n"
                    "1. Descomprime en el nuevo PC.\n"
                    "2. Copia .env.example a .env y pega tus claves manualmente.\n"
                    "3. Ejecuta INICIAR_EVA_PRIME_24_7.bat.\n"
                    "4. Ejecuta INSTALAR_EVA_PRIME_24_7_WINDOWS.ps1 para arranque automatico.\n"
                    "Este paquete NO incluye tokens ni API keys.\n"
                )
                z.writestr("LEEME_DESPLIEGUE.txt", readme)
            return f"Paquete de despliegue creado sin secretos: {path}\n[[EVA_SEND_FILE:{path}]]"
        except Exception as exc:
            STORE.error("deploy_pack", exc)
            return f"No pude crear paquete de despliegue: {exc}"

    def sanitize_predictive_briefing(self, briefing: str, owner_registered: bool, model_rows: int, project_rows: int) -> str:
        removed: List[str] = []
        kept: List[str] = []
        for line in str(briefing or "").splitlines():
            low = normalize_for_search(line)
            false_profile = owner_registered and (
                ("perfil de manuel" in low and ("no esta registrado" in low or "no registrado" in low))
                or "manuel no esta registrado" in low
            )
            false_model = model_rows > 0 and (
                "modelo dinamico" in low and any(marker in low for marker in ("vacio", "sin datos", "carece de datos", "sin informacion"))
            )
            false_personalization = owner_registered and model_rows > 0 and (
                "personalizacion limitada" in low and any(marker in low for marker in ("perfil", "modelo", "manuel"))
            )
            false_projects = project_rows > 0 and (
                "no hay proyectos activos" in low or "sin proyectos activos" in low
            )
            if false_profile or false_model or false_personalization or false_projects:
                removed.append(line)
                continue
            kept.append(line)
        cleaned = "\n".join(kept).strip()
        if removed:
            correction = (
                "Correccion deterministica aplicada: Manuel esta registrado como owner activo; "
                f"el modelo dinamico tiene {model_rows} registros y EVA tiene {project_rows} proyectos registrados. "
                "No elevar perfil/modelo/proyectos como riesgo por datos vacios."
            )
            cleaned = correction + "\n\n" + cleaned
        return clean_text(cleaned, SETTINGS.max_answer_chars)

    def predictive_briefing(self, user_id: int) -> str:
        resolved_owner = self.owner_id()
        user_id = int(user_id or resolved_owner or 0)
        profile_probe = self.users.describe(user_id)
        if resolved_owner and ("Perfil:" not in profile_probe or "activo" not in profile_probe.lower()):
            user_id = resolved_owner
        errors = self.error_summary_text(6) + "\n\nMuestra de auditoria reciente:\n" + self.errors("3")
        tasks = self.tasks.list()
        context = self.compact_context("briefing predictivo proactivo", user_id, 3000)
        profile_description = self.users.describe(user_id)
        owner_registered = "Perfil:" in profile_description and "activo" in profile_description.lower()
        model_rows = 0
        with contextlib.suppress(Exception):
            model_rows = int(STORE.query("SELECT COUNT(*) AS n FROM eva_user_model WHERE user_id=? OR key LIKE ?", [str(user_id), f"{user_id}:%"])[0]["n"])
        project_rows = 0
        with contextlib.suppress(Exception):
            project_rows = int(STORE.query("SELECT COUNT(*) AS n FROM eva_projects")[0]["n"])
        model_summary = self.manuel_model.summary_for_prompt(1200, user_id)
        active_providers = [
            name for name, enabled in [
                ("Gemini", bool(SETTINGS.gemini_api_key and SETTINGS.use_gemini_fallback)),
                ("Groq", bool(SETTINGS.groq_api_key and SETTINGS.use_groq_fallback)),
                ("OpenRouter", bool(SETTINGS.openrouter_api_key and SETTINGS.use_openrouter_fallback)),
                ("Ollama respaldo local", bool(SETTINGS.ollama_host)),
            ] if enabled
        ]
        provider_status = "\n".join([
            "Estado determinista de proveedores:",
            "- Politica activa: APIs gratuitas primero; Ollama local es respaldo, no requisito para ejecutar tareas si las APIs estan activas.",
            f"- Ollama local/respaldo: {'configurado' if SETTINGS.ollama_host else 'no configurado'}",
            f"- Gemini API: {'configurada' if SETTINGS.gemini_api_key else 'opcional no configurada'}",
            f"- Groq API: {'configurada' if SETTINGS.groq_api_key else 'opcional no configurada'}",
            f"- OpenRouter API: {'configurada' if SETTINGS.openrouter_api_key else 'opcional no configurada'}",
            f"- Colab AI: {self.colab_ai.health()}",
            f"- Remote worker: {'configurado' if SETTINGS.remote_worker_url else 'opcional no configurado'}",
            "Politica: Colab AI, Remote worker y Ollama local son apoyos opcionales/de respaldo en PC. No detener acciones si Gemini/Groq/OpenRouter estan disponibles.",
        ])
        integration_status = "\n".join([
            "Estado determinista de integraciones:",
            f"- Home Assistant: {'configurado' if self.home.configured() else 'pendiente'}",
            f"- Eoolii/Closeli camara: {'configurada' if self.eoolii.configured() else 'pendiente'}",
            f"- Echo/Alexa: {self.echo.status().splitlines()[0] if self.echo else 'pendiente'}",
            f"- Aider: {'activo' if SETTINGS.aider_enabled else 'desactivado'}",
            f"- OpenClaw modo: {SETTINGS.openclaw_mode}",
            "Politica: si una integracion aparece configurada, no digas que no hay progreso; recomienda solo validaciones o siguientes pruebas.",
        ])
        profile_status = "\n".join([
            "Estado determinista de Manuel:",
            profile_description,
            model_summary,
            f"Conteo modelo dinamico: {model_rows} registros",
            f"Conteo proyectos EVA: {project_rows} registros",
            "Politica: no digas que Manuel no esta registrado si aparece Perfil/owner activo. No digas que el modelo dinamico esta vacio si el conteo es mayor que cero. Si faltan preferencias, recomienda aprenderlas gradualmente desde el uso real.",
        ])
        verified_header = "\n".join([
            "Estado verificado EVA:",
            f"- User id usado para briefing: {user_id}",
            f"- Manuel/owner registrado: {owner_registered}",
            f"- Modelo dinamico de Manuel: {model_rows} registros",
            f"- Proyectos registrados: {project_rows}",
            f"- Proveedores activos suficientes: {', '.join(active_providers) if active_providers else 'ninguno'}",
            f"- Colab AI: {self.colab_ai.health()}",
            f"- Remote worker: {'configurado' if SETTINGS.remote_worker_url else 'opcional no configurado'}",
            f"- Home Assistant: {'configurado' if self.home.configured() else 'pendiente'}",
            f"- Camara Eoolii/Closeli: {'configurada' if self.eoolii.configured() else 'pendiente'}",
            "- Nota: Colab AI, Remote worker y Ollama local no son fallos criticos en esta PC mientras haya proveedores API activos.",
        ])
        objective = (
            "Genera un briefing predictivo breve: riesgos proximos, acciones recomendadas, "
            "estado de proyectos, memoria util y que deberia hacer Manuel despues. "
            "Separa errores criticos de integraciones opcionales. No conviertas opcionales no configurados en urgencias. "
            "Errores marcados TRANSITORIO/RED-O-LIMITE-GRATUITO no son fallos criticos: tratalos como degradacion temporal y rota a otro cerebro gratuito/configurado. "
            "No recomiendes upgrades, planes pagos ni billing para proveedores; EVA debe usar solo recursos sin costo configurados. "
            "Prioriza funcionamiento real de EVA, calidad de respuesta, memoria, Telegram, PC web y seguridad.\n\n"
            "Reglas no negociables: Manuel YA esta registrado como owner activo si el estado determinista lo indica; "
            "el modelo dinamico NO esta vacio si el conteo de registros es mayor que cero; "
            "no menciones personalizacion limitada por perfil/modelo vacio cuando el estado verificado diga lo contrario.\n\n"
            f"{provider_status}\n\n{integration_status}\n\n{profile_status}\n\nTAREAS:\n{tasks}\n\nERRORES:\n{errors}"
        )
        briefing = self.agent_fast("PROACTIVA", "anticipacion y priorizacion", objective, context, 0.25, SETTINGS.ollama_num_predict)
        if "No module named 'google'" in briefing or re.search(r"Manuel\s+no\s+est[aá]\s+registrado|perfil\s+de\s+Manuel\s+no\s+est[aá]\s+registrado", briefing, re.IGNORECASE):
            briefing = (
                "Correccion determinista: Colab AI es opcional fuera de Colab y Manuel esta registrado como owner activo. "
                "Reprioriza alrededor de calidad de respuesta, memoria, Telegram, PC web y seguridad.\n\n"
                + briefing
            )
        briefing = self.sanitize_provider_blocker(briefing)
        briefing = self.sanitize_predictive_briefing(briefing, owner_registered, model_rows, project_rows)
        return clean_text(verified_header + "\n\n" + briefing, SETTINGS.max_answer_chars)


    def authorize_user(self, rest: str) -> str:
        parts = [p.strip() for p in re.split(r"\s*\|\s*", rest, maxsplit=4)]
        if len(parts) < 2:
            return "Uso admin: /autorizar telegram_user_id | Nombre | YYYY-MM-DD | relacion | notas"
        try:
            target_id = int(parts[0])
        except Exception:
            return "El primer dato debe ser el user_id de Telegram."
        while len(parts) < 5:
            parts.append("")
        return self.users.upsert(target_id, parts[1], parts[2], parts[3], parts[4], "family")

    def promote_user(self, rest: str) -> str:
        parts = rest.split()
        if len(parts) != 2:
            return "Uso admin: /promover telegram_user_id family|guest|admin"
        try:
            target_id = int(parts[0])
        except Exception:
            return "El primer dato debe ser el user_id de Telegram."
        return self.users.set_role(target_id, parts[1])

    def block_user(self, rest: str) -> str:
        try:
            target_id = int(rest.strip())
        except Exception:
            return "Uso admin: /bloquear telegram_user_id"
        return self.users.block(target_id)

    def models(self) -> str:
        health = self.ollama.health()
        cloud = [
            "Cerebros dinamicos EVA:",
            f"- Gemini: {'OK' if SETTINGS.gemini_api_key else 'no configurado'} | {SETTINGS.gemini_model}",
            f"- Gemini fallbacks: {', '.join(SETTINGS.gemini_models[1:]) or 'ninguno'}",
            f"- Groq: {'OK' if SETTINGS.groq_api_key else 'no configurado'} | {SETTINGS.groq_model}",
            f"- OpenRouter API fallback: {'OK' if SETTINGS.openrouter_api_key and SETTINGS.use_openrouter_fallback else 'no configurado/desactivado'} | {SETTINGS.openrouter_model}",
            f"- Ollama respaldo local/offline: {self.ollama.model}",
            f"- Autoevaluacion/metacognicion: {SETTINGS.answer_quality_passes} pasada(s) maximas cuando detecta bloqueo, respuesta corta o friccion.",
            "Politica: remote privado si existe; despues router dinamico con Gemini/Groq/OpenRouter; Ollama solo como respaldo local si las APIs no responden.",
        ]
        try:
            status, data = http_get_json(f"{self.ollama.host}/api/tags", timeout=8)
            models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            if models:
                return "\n".join(cloud) + "\n\nModelos Ollama instalados:\n" + "\n".join(f"- {m}" for m in models)
        except Exception as exc:
            STORE.error("models", exc)
        return "\n".join(cloud) + "\n\n" + health + "\n\nSugerencias sin costo: qwen3:1.7b, qwen3:4b, llama3.1:8b, gemma3:4b, phi3:mini."

    def errors(self, rest: str = "") -> str:
        limit = 5
        with contextlib.suppress(Exception):
            if rest.strip():
                limit = max(1, min(20, int(rest.strip())))
        rows = STORE.query("SELECT ts,where_name,error FROM errors ORDER BY id DESC LIMIT ?", [limit])
        if not rows:
            return "Sin errores registrados."
        return "\n\n".join(
            f"{r['ts']} [{r['where_name']}]\n{self.format_error_for_display(str(r['where_name']), str(r['error']))}"
            for r in rows
        )

    @staticmethod
    def _is_transient_error(where_name: str, error: str) -> bool:
        text = normalize_for_search(f"{where_name} {error}")
        return bool(re.search(
            r"\b(getaddrinfo|networkerror|network\s+error|telegram\.error\.networkerror|connecterror|readerror|"
            r"readtimeout|connecttimeout|temporary\s+failure|timedout|telegram\.error\.timedout|"
            r"timed\s+out|http\s+error\s+502|http\s+502|502|http\s+429|429|http\s+413|413|"
            r"rate\s+limit|too\s+many\s+requests|request\s+too\s+large|tokens\s+per\s+day|tokens\s+per\s+minute|"
            r"resource_exhausted|quota|service\s+tier|failflag|system\s+error|winerror\s+10060|winerror\s+10013|"
            r"no\s+respondio\s+adecuadamente|host\s+conectado\s+no\s+ha\s+podido\s+responder|socket\s+no\s+permitido|permisos\s+de\s+acceso)\b",
            text,
        )) or "ai-open.icloseli.com" in text or "网络错误" in text

    def format_error_for_display(self, where_name: str, error: str) -> str:
        safe = redact_secrets(str(error or ""))
        safe = re.sub(
            r"(?i)Need more tokens\?\s*Upgrade to Dev Tier today at \S+",
            "Limite gratuito del proveedor alcanzado; EVA debe rotar a otro cerebro gratuito/configurado.",
            safe,
        )
        safe = re.sub(
            r"(?i)Upgrade to [^|\n]+",
            "Usar otro proveedor sin costo.",
            safe,
        )
        category = "TRANSITORIO/RED-O-LIMITE-GRATUITO" if self._is_transient_error(where_name, safe) else "ACCIONABLE"
        return clean_text(f"[{category}] {safe}", 900)

    def error_summary(self, hours: int = 6, limit: int = 200) -> Dict[str, Any]:
        rows = STORE.query("SELECT ts,where_name,error FROM errors ORDER BY id DESC LIMIT ?", [max(1, limit)])
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        recent = 0
        transient = 0
        actionable = 0
        since_start = 0
        transient_since_start = 0
        actionable_since_start = 0
        last_ts = ""
        last_where = ""
        started_at = APP_STARTED_AT.replace(tzinfo=None)
        for row in rows:
            ts = str(row["ts"] or "")
            if not last_ts:
                last_ts = ts
                last_where = str(row["where_name"] or "")
            try:
                dt = datetime.fromisoformat(ts.replace("Z", ""))
            except Exception:
                dt = now
            is_recent = (now - dt).total_seconds() <= max(1, hours) * 3600
            if not is_recent:
                continue
            recent += 1
            is_transient = self._is_transient_error(str(row["where_name"] or ""), str(row["error"] or ""))
            after_start = dt >= started_at
            if after_start:
                since_start += 1
            if is_transient:
                transient += 1
                if after_start:
                    transient_since_start += 1
            else:
                actionable += 1
                if after_start:
                    actionable_since_start += 1
        total = int(STORE.query("SELECT COUNT(*) AS n FROM errors")[0]["n"])
        return {
            "total": total,
            "recent": recent,
            "transient": transient,
            "actionable": actionable,
            "since_start": since_start,
            "transient_since_start": transient_since_start,
            "actionable_since_start": actionable_since_start,
            "last_ts": last_ts,
            "last_where": last_where,
            "hours": hours,
            "started_at": APP_STARTED_AT.isoformat().replace("+00:00", "Z"),
        }

    def error_summary_text(self, hours: int = 6) -> str:
        summary = self.error_summary(hours=hours)
        lines = [
            "Resumen de errores:",
            f"- Historicos guardados: {summary['total']}",
            f"- Recientes ({summary['hours']}h): {summary['recent']}",
            f"- Desde ultimo arranque EVA ({summary['started_at']}): {summary['since_start']}",
            f"- Accionables desde ultimo arranque: {summary['actionable_since_start']}",
            f"- Transitorios/red desde ultimo arranque: {summary['transient_since_start']}",
            f"- Accionables recientes historicos: {summary['actionable']}",
            f"- Transitorios/red recientes historicos: {summary['transient']}",
        ]
        if summary["last_ts"]:
            lines.append(f"- Ultimo: {summary['last_ts']} [{summary['last_where']}]")
        if summary["since_start"] == 0 and summary["recent"]:
            lines.append("- Lectura: no hay errores activos desde el arranque actual; lo anterior queda como historial para auditoria.")
        elif summary["actionable_since_start"] == 0 and summary["transient_since_start"]:
            lines.append("- Lectura: los errores activos desde este arranque parecen de red/DNS; si el selftest actual esta OK, no bloquean EVA.")
        return "\n".join(lines)

    def backup(self) -> str:
        try:
            import zipfile
            backup_dir = SETTINGS.home / "exports" / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            path = backup_dir / f"eva_backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.zip"
            include_dirs = ["state", "docs", "outputs", "exports"]
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for name in include_dirs:
                    root = SETTINGS.home / name
                    if not root.exists():
                        continue
                    for item in root.rglob("*"):
                        if item.is_file() and item != path:
                            z.write(item, item.relative_to(SETTINGS.home))
            backups = sorted(backup_dir.glob("eva_backup_*.zip"), key=lambda x: x.stat().st_mtime, reverse=True)
            for old in backups[SETTINGS.backup_keep:]:
                with contextlib.suppress(Exception):
                    old.unlink()
            return f"Backup creado: {path}\n[[EVA_SEND_FILE:{path}]]"
        except Exception as exc:
            STORE.error("backup", exc)
            return f"No pude crear backup: {exc}"

    def cleanup(self) -> str:
        try:
            with STORE.transaction() as conn:
                conn.execute("DELETE FROM events WHERE id NOT IN (SELECT id FROM events ORDER BY id DESC LIMIT 2000)")
                conn.execute("DELETE FROM messages WHERE id NOT IN (SELECT id FROM messages ORDER BY id DESC LIMIT 1500)")
                conn.execute("DELETE FROM errors WHERE id NOT IN (SELECT id FROM errors ORDER BY id DESC LIMIT 300)")
            with contextlib.suppress(Exception):
                STORE.vacuum()
            return "Limpieza segura completada: eventos, mensajes antiguos y errores antiguos compactados."
        except Exception as exc:
            STORE.error("cleanup", exc)
            return f"No pude limpiar: {exc}"

    def doctor(self) -> str:
        open_tasks = STORE.query("SELECT COUNT(*) AS n FROM tasks WHERE status='open'")[0]["n"]
        running_jobs = STORE.query("SELECT COUNT(*) AS n FROM jobs WHERE status='running'")[0]["n"]
        error_summary = self.error_summary(hours=6)
        errors = int(error_summary["total"])
        docs = STORE.query("SELECT COUNT(DISTINCT path) AS n FROM docs")[0]["n"]
        memories = STORE.query("SELECT COUNT(*) AS n FROM memories")[0]["n"]
        mode = STORE.get_kv("mode", SETTINGS.mode)
        checks = [
            f"Doctor EVA {APP_VERSION}",
            f"- Modo: {mode}",
            f"- Tareas abiertas: {open_tasks}",
            f"- Jobs corriendo: {running_jobs}",
            f"- Documentos indexados: {docs}",
            f"- Memorias: {memories}",
            f"- Errores historicos: {errors}",
            f"- Errores accionables activos: {error_summary['actionable_since_start']} (red/limites activos: {error_summary['transient_since_start']})",
            f"- Errores recientes historicos: {error_summary['actionable']} accionables, {error_summary['transient']} transitorios",
            f"- {self.ollama.health()}",
            f"- {self.gemini_api.health()}",
            f"- {self.groq_api.health()}",
            f"- {self.openrouter_api.health()}",
            f"- {self.colab_ai.health()}",
            f"- OpenClaw integrado: modo={self.openclaw.mode()}, workspace={SETTINGS.openclaw_workspace}",
            "Media:",
            self.media.health(),
            "",
            "Selftest:",
            self.selftest(),
            "",
            "Autoauditoria cognitiva:",
            self.mesh.self_audit(self, persist=True),
        ]
        if int(error_summary["actionable_since_start"]):
            checks.append("\nErrores accionables desde el arranque actual:\n" + self.errors("3"))
        elif errors:
            checks.append("\nSin errores accionables desde el arranque actual; lo anterior queda como historial/transitorios segun el resumen del selftest.")
        else:
            checks.append("\nSin errores historicos pendientes.")
        checks.append("\nAcciones disponibles: /repair, /scan, /backup, /cleanup, /media_setup, /command_center.")
        return "\n".join(checks)

    def repair(self) -> str:
        results = ["Reparacion EVA iniciada:"]
        try:
            repaired_jobs = self.jobs.repair_stale(max(120, SETTINGS.request_timeout * 2))
            results.append(f"- Jobs interrumpidos reparados: {repaired_jobs}")
        except Exception as exc:
            STORE.error("repair.jobs", exc)
            results.append(f"- Jobs: error {exc}")
        try:
            repaired_workflows = self.action_work.repair_stale(max(120, SETTINGS.request_timeout * 2))
            results.append(f"- Action Work stale reparados: {repaired_workflows}")
        except Exception as exc:
            STORE.error("repair.action_work", exc)
            results.append(f"- Action Work: error {exc}")
        try:
            root = SETTINGS.home / "docs"
            if root.exists():
                results.append("- " + self.docs.scan(root))
            else:
                results.append("- Docs: carpeta docs no existe todavia.")
        except Exception as exc:
            STORE.error("repair.scan", exc)
            results.append(f"- Escaneo docs: error {exc}")
        try:
            results.append("- " + self.cleanup())
        except Exception as exc:
            STORE.error("repair.cleanup", exc)
            results.append(f"- Cleanup: error {exc}")
        try:
            STORE.execute("DELETE FROM errors WHERE id NOT IN (SELECT id FROM errors ORDER BY id DESC LIMIT 50)")
            results.append("- Errores antiguos podados; se conservan los 50 mas recientes.")
        except Exception as exc:
            STORE.error("repair.errors", exc)
            results.append(f"- Errores: error {exc}")
        try:
            results.append("\nMalla cognitiva:\n" + self.mesh.self_audit(self, persist=True))
        except Exception as exc:
            STORE.error("repair.cognitive_audit", exc)
            results.append(f"- Autoauditoria cognitiva: error {exc}")
        results.append("\nEstado despues de reparar:\n" + self.selftest())
        STORE.event("manual_repair", {"user": "telegram", "version": APP_VERSION})
        return "\n".join(results)

    def learn(self, prompt: str, user_id: int) -> str:
        recent_chat = "\n".join(self.memory.recent_messages(user_id, 18))
        recent_memory = "\n".join(self.memory.recent(12))
        seed = clean_text(prompt, 1200) or "Extrae aprendizajes utiles, preferencias del usuario, tareas recurrentes y reglas operativas estables."
        if not recent_chat and not recent_memory:
            return "No hay suficiente historial todavia. Escribe /memory dato importante para anclar memoria manual."
        context = clean_text(f"CHAT RECIENTE:\n{recent_chat}\n\nMEMORIA RECIENTE:\n{recent_memory}", 6500)
        learned = self.agent_fast(
            "MEMORY-CURATOR",
            "curador de memoria persistente",
            (
                "Convierte el historial en memoria duradera. Devuelve maximo 8 puntos concretos, "
                "sin inventar datos, separando preferencias, objetivos, proyectos y riesgos. "
                f"Enfoque adicional: {seed}"
            ),
            context,
            0.2,
            max_tokens=700,
        )
        self.memory.save("EVA-Learning", learned, user_id, ["learned", "curated"])
        STORE.event("learning_cycle", {"user_id": user_id, "chars": len(learned)})
        return "Aprendizaje guardado en memoria persistente:\n\n" + learned

    def command_center(self) -> str:
        return "\n".join([
            "Centro EVA local activo:",
            "- Panel PC web: http://127.0.0.1:8790",
            "- Health Telegram: http://127.0.0.1:8787/health",
            "- Usa el panel PC para chat, estado, Home Assistant, camara, Echo, Ollama y puentes reales.",
            "",
            self.panel(),
        ])

    def gemini(self, prompt: str, user_id: int) -> str:
        context = self.compact_context(prompt, user_id, 2500)
        messages = [
            {"role": "system", "content": self.system_prompt(user_id)},
            {"role": "user", "content": f"CONTEXTO:\n{context}\n\nPREGUNTA PARA COLAB AI/GEMINI SI ESTA DISPONIBLE:\n{prompt}"},
        ]
        direct = self.colab_ai.chat(messages, 0.3, SETTINGS.ollama_num_predict)
        if direct:
            self.memory.save("ColabAI", f"{prompt}\n{direct[:2000]}", user_id, ["colab_ai", "gemini"])
            return direct
        api = self.gemini_api.chat(messages, 0.3, SETTINGS.ollama_num_predict)
        if api:
            self.memory.save("GeminiAPI", f"{prompt}\n{api[:2000]}", user_id, ["gemini_api"])
            return api
        return (
            self.gemini_api.health()
            + "\n"
            + self.colab_ai.health()
            + "\nNo hay Gemini disponible; usando backend normal:\n\n"
            + self.agent_fast("EVA", "fallback sin Gemini", prompt, context, 0.3, SETTINGS.agent_num_predict)
        )

    def groq(self, prompt: str, user_id: int) -> str:
        context = self.compact_context(prompt, user_id, 2500)
        messages = [
            {"role": "system", "content": self.system_prompt(user_id)},
            {"role": "user", "content": f"CONTEXTO:\n{context}\n\nPREGUNTA PARA GROQ SI ESTA DISPONIBLE:\n{prompt}"},
        ]
        direct = self.groq_api.chat(messages, 0.25, SETTINGS.ollama_num_predict)
        if direct:
            self.memory.save("GroqAPI", f"{prompt}\n{direct[:2000]}", user_id, ["groq_api"])
            return direct
        return (
            self.groq_api.health()
            + "\nNo hay Groq disponible; usando backend normal:\n\n"
            + self.agent_fast("EVA", "fallback sin Groq", prompt, context, 0.3, SETTINGS.agent_num_predict)
        )

    def describe_image(self, path: Path, prompt: str, user_id: int) -> str:
        if not path.exists() or not path.is_file():
            return "Imagen no encontrada."
        if not str(path.resolve()).startswith(str(SETTINGS.home.resolve())):
            return "Vision bloqueada fuera de EVA_HOME."
        ask = prompt or "Describe esta imagen y dime informacion util."
        result = self.gemini_api.vision(path, ask)
        if result:
            self.memory.save("EVA-Vision", f"Imagen: {path.name}\nPregunta: {ask}\nResultado: {result}", user_id, ["vision", "image"])
            return result
        return "Vision no disponible. Configura GEMINI_API_KEY y verifica /providers."

    def vision_command(self, rest: str, user_id: int) -> str:
        raw_path, _, question = rest.partition("\n")
        candidate = Path(raw_path.strip()).expanduser()
        if not candidate.is_absolute():
            candidate = SETTINGS.home / raw_path.strip()
        with contextlib.suppress(Exception):
            candidate = candidate.resolve()
        return self.describe_image(candidate, question.strip(), user_id)

    def speak(self, text: str) -> str:
        body = clean_text(text, 1800)
        if not body:
            return "Uso: /speak texto"
        path = SETTINGS.home / "media" / f"voice_reply_{int(time.time())}.wav"
        ps1 = SETTINGS.home / "sandbox" / f"tts_{int(time.time())}.ps1"
        script = f"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = 0
$s.Volume = 100
$s.SetOutputToWaveFile('{str(path).replace("'", "''")}')
$s.Speak('{body.replace("'", "''")}')
$s.Dispose()
"""
        try:
            ps1.write_text(script, encoding="utf-8")
            proc = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=90,
                creationflags=WINDOWS_NO_WINDOW,
            )
            if proc.returncode == 0 and path.exists():
                return f"Voz generada localmente: {path}\n[[EVA_SEND_FILE:{path}]]"
            STORE.error("voice.speak", proc.stdout[-1000:])
            return "No pude generar voz local. Windows Speech no respondio correctamente."
        except Exception as exc:
            STORE.error("voice.speak", exc)
            return f"No pude generar voz local: {exc}"

    def _read_possible_text(self, text_or_path: str, limit: int = 18000) -> str:
        raw = text_or_path.strip()
        if not raw:
            return ""
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = SETTINGS.home / raw
        with contextlib.suppress(Exception):
            candidate = candidate.resolve()
            if str(candidate).startswith(str(SETTINGS.home.resolve())) and candidate.exists() and candidate.is_file():
                return Documents().read_file(candidate, limit)
        return clean_text(raw, limit)

    def summarize(self, rest: str, user_id: int) -> str:
        content = self._read_possible_text(rest, 18000)
        context = self.compact_context(rest, user_id, 2200)
        return self.agent_fast("SUMMARIZER", "resumen ejecutivo y acciones", f"Resume esto con puntos clave, riesgos, decisiones y proximas acciones:\n\n{content}", context, 0.25, SETTINGS.ollama_num_predict)

    def translate(self, rest: str, user_id: int) -> str:
        target, _, body = rest.partition("\n")
        if not body.strip():
            target, body = "español claro", rest
        context = self.compact_context(body, user_id, 1200)
        return self.agent_fast("TRANSLATOR", "traduccion fiel", f"Traduce al idioma/estilo '{target.strip()}'. Conserva significado y formato:\n\n{body}", context, 0.2, SETTINGS.ollama_num_predict)

    def plan(self, objective: str, user_id: int) -> str:
        context = self.compact_context(objective, user_id, 2600)
        return self.agent_fast("PLAN", "planificador operativo", f"Crea un plan accionable con fases, pruebas, riesgos y orden recomendado para:\n{objective}", context, 0.2, SETTINGS.ollama_num_predict)

    def audit(self, rest: str, user_id: int) -> str:
        content = self._read_possible_text(rest, 18000)
        context = self.compact_context(rest, user_id, 2200)
        return self.agent_fast("AEGIS", "auditor de calidad, seguridad y errores", f"Audita este contenido. Devuelve fallos, riesgos, mejoras y pruebas necesarias:\n\n{content}", context, 0.15, SETTINGS.ollama_num_predict)

    def prompt_engineer(self, objective: str, user_id: int) -> str:
        context = self.compact_context(objective, user_id, 2000)
        return self.agent_fast("PROMPT", "ingeniero de prompts", f"Crea un prompt maestro en español para lograr este objetivo. Incluye rol, contexto, restricciones, formato de salida y criterios de calidad:\n{objective}", context, 0.35, SETTINGS.ollama_num_predict)

    def daily(self, user_id: int) -> str:
        tasks = self.tasks.list()
        recent = "\n".join(self.memory.recent_messages(user_id, 8))
        errors = STORE.query("SELECT COUNT(*) AS n FROM errors")[0]["n"]
        objective = f"Genera briefing diario con tareas, estado del sistema, prioridades y recomendaciones.\nTAREAS:\n{tasks}\n\nRECIENTE:\n{recent}\n\nERRORES:{errors}"
        context = self.compact_context(objective, user_id, 3000)
        return self.agent_fast("DAILY", "briefing ejecutivo diario", objective, context, 0.25, SETTINGS.ollama_num_predict)

    def list_files(self, subdir: str = "") -> str:
        root = (SETTINGS.home / subdir).resolve() if subdir else SETTINGS.home
        if not str(root).startswith(str(SETTINGS.home)):
            return "Listado bloqueado fuera de EVA_HOME."
        if not root.exists():
            return "Ruta no encontrada."
        files = []
        for path in root.rglob("*"):
            if path.is_file():
                files.append(str(path))
            if len(files) >= 120:
                break
        return "\n".join(files) or "Sin archivos."

    def pull_model(self, model_name: str) -> str:
        exe = shutil.which("ollama")
        if not exe:
            return "No encontre el ejecutable ollama en PATH. Instala Ollama o ejecuta el pull manualmente."
        try:
            proc = subprocess.run(
                [exe, "pull", model_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=1800,
                creationflags=WINDOWS_NO_WINDOW,
            )
            if proc.returncode != 0:
                return "Fallo ollama pull:\n" + (proc.stdout or "")[-3000:]
            return f"Modelo descargado o actualizado: {model_name}\n" + (proc.stdout or "")[-2000:]
        except subprocess.TimeoutExpired:
            return "Tiempo agotado descargando modelo."
        except Exception as exc:
            STORE.error("ollama.pull", exc)
            return traceback.format_exc()[-3000:]

    def _extract_json_object(self, text: str) -> Dict[str, Any]:
        raw = str(text or "").strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE).strip()
        raw = re.sub(r"\s*```$", "", raw).strip()
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            return {}
        try:
            obj = json.loads(match.group(0))
            return obj if isinstance(obj, dict) else {}
        except Exception:
            return {}

    def natural_action_router(self, user_id: int, text: str) -> Optional[str]:
        if not is_admin(user_id):
            return None
        raw = clean_text(text, 4000).strip()
        low = raw.lower()
        low_norm = normalize_for_search(raw)
        if not raw or low.startswith("/"):
            return None
        if not re.search(r"\b(revisa|verifica|comprueba|busca|investiga|lee|abre|ejecuta|usa|activa|apaga|enciende|muestra|captura|dime|lista|pidele|preguntale|delegale|encargale|corre|lanza|controla)\b", low_norm):
            return None
        if re.fullmatch(r"(hola|buenos dias|buenas tardes|buenas noches|gracias|ok|vale|si|no)[.! ]*", low_norm):
            return None

        with contextlib.suppress(Exception):
            skill_rows = STORE.query("SELECT name FROM skills ORDER BY name LIMIT 60")
        if "skill_rows" not in locals():
            skill_rows = []
        with contextlib.suppress(Exception):
            agent_rows = STORE.query("SELECT name,role FROM managed_agents ORDER BY name LIMIT 60")
        if "agent_rows" not in locals():
            agent_rows = []

        skills = [str(row["name"]) for row in skill_rows]
        agents = [f"{row['name']} ({row['role']})" for row in agent_rows]
        allowed = {
            "/fetch", "/read_url", "/web", "/research", "/summarize", "/translate", "/plan", "/audit",
            "/prompt", "/image", "/video", "/speak", "/echo", "/alexa_mobile", "/echo_body", "/echo_auth", "/echo_devices", "/echo_target", "/echo_autonomy", "/echo_capabilities", "/echo_see",
            "/ha", "/ha_setup", "/ha_start", "/ha_open_setup", "/ha_token_help", "/ha_status", "/ha_entities", "/eoolii", "/eoolii_status", "/closeli_status", "/closeli_live", "/closeli_events", "/eoolii_events", "/camera_events", "/camera_watch", "/camera_analyze", "/camara", "/ruflo", "/swarm", "/hive",
            "/work", "/action_work", "/work_status", "/work_confirm", "/confirm", "/work_list",
            "/project_build", "/project_status", "/project_list", "/project_run",
            "/aider", "/code_agent", "/claw", "/agent", "/agent_run", "/use_skill", "/doctor", "/repair",
            "/pc_status", "/pc_processes", "/screenshot", "/daily", "/skills", "/agent_list", "/health",
            "/command_audit", "/media_test",
            "/connectivity_status", "/wifi_scan", "/wifi_connect", "/wifi_disconnect", "/wifi_settings",
            "/bluetooth_devices", "/bluetooth_settings", "/phone_link",
            "/mesh_status", "/mesh_scan", "/mesh_suggest", "/proactive_sense", "/bridge", "/fractal", "/thread_status", "/thread_recall", "/intent_status", "/orchestrator", "/capability_map", "/ideas", "/lan_scan", "/security_audit", "/mobile_setup", "/mobile_link", "/mobile_remote", "/mobile_sensors", "/agent_bridges", "/agent_sync", "/agent_task", "/autonomy_boost",
            "/connections", "/conexiones", "/puentes", "/camera_diag",
            "/nexus", "/graph", "/safety", "/feedback", "/lessons", "/continuity", "/eva_doctor", "/pioneer_mode",
        }
        blocked = {"/python", "/pc_run", "/backup", "/cleanup", "/clear_errors", "/shutdown", "/restart"}
        catalog = """
Comandos seguros disponibles:
/health, /daily, /doctor, /repair, /command_audit live, /skills, /agent_list
/fetch URL pregunta, /research tema, /web busqueda, /summarize texto, /translate idioma | texto
/plan objetivo, /audit contenido, /prompt objetivo
/image prompt, /video prompt, /media_test, /speak texto
/alexa_mobile, /echo habla texto, /echo alerta texto, /echo muestra texto, /echo media, /echo_body on, /echo_autonomy on, /echo_capabilities, /echo_see, /echo_auth start, /echo_devices, /echo_target nombre
/ha_setup, /ha_start, /ha_open_setup, /ha_status live, /ha_token_help, /ha orden hogar, /ha_entities filtro, /camara live, /camera_analyze pregunta completa, /closeli_live, /closeli_events pregunta, /closeli_status, /camera_watch now
/ruflo objetivo, /swarm objetivo, /hive objetivo
/work objetivo, /work_status [id], /confirm id, /work_confirm id
/project_build objetivo, /project_status nombre, /project_list, /project_run nombre
/aider objetivo, /code_agent objetivo, /claw objetivo
/agent objetivo, /agent_run nombre tarea, /use_skill nombre\\ntarea
/pc_status, /pc_processes, /screenshot
/connectivity_status, /wifi_scan, /wifi_connect SSID | password, /wifi_disconnect, /wifi_settings
/bluetooth_devices, /bluetooth_settings, /phone_link
/lan_scan, /mesh_status, /mesh_scan, /mesh_suggest, /proactive_sense on|off|now, /bridge objetivo, /fractal objetivo
/thread_status, /thread_recall tema, /intent_status, /orchestrator objetivo, /capability_map, /ideas enfoque, /security_audit
/mobile_setup, /mobile_link, /mobile_remote, /mobile_sensors, /agent_bridges, /agent_sync, /agent_task, /agent_contracts, /autonomy_boost, /connections, /camera_diag
No uses /python, /pc_run, /backup ni comandos destructivos por lenguaje natural.
""".strip()
        system = (
            "Eres el router interno de EVA. Decide si la frase de Manuel debe activar UNA herramienta real. "
            f"Reloj actual obligatorio: {time_context_text()}. "
            "Devuelve solo JSON valido: {\"command\":\"/comando argumentos\", \"confidence\":0.0, \"reason\":\"breve\"}. "
            "Si es conversacion normal o falta informacion, command debe ser cadena vacia. "
            "No inventes comandos ni resultados. "
            "Regla critica: conserva el texto util de Manuel como argumentos. Nunca devuelvas solo /camara, /ha, /aider, /claw, /ruflo, /swarm o /hive si el usuario pidio una tarea concreta. "
            "Para camara con pregunta usa /camera_analyze seguido de la pregunta completa; usa /camara live solo si pide ver el stream."
        )
        prompt = (
            f"Reloj actual de EVA:\n{time_context_text()}\n\n"
            f"Frase de Manuel:\n{raw}\n\n"
            f"{catalog}\n\n"
            f"Habilidades guardadas: {', '.join(skills) if skills else 'ninguna'}\n"
            f"Agentes guardados: {', '.join(agents) if agents else 'ninguno'}\n\n"
            "Elige el comando mas directo. Para habilidades usa /use_skill nombre\\ntarea. "
            "Para agentes concretos usa /agent_run nombre tarea. "
            "Para Alexa/Echo usa /echo habla, /echo alerta o /echo_body on."
        )
        try:
            decision = self.llm(
                [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                temperature=0.05,
                max_tokens=320,
            )
            obj = self._extract_json_object(decision)
            command_text = clean_text(str(obj.get("command", "")), 2000).strip()
            if not command_text:
                cmd_match = re.search(r'"command"\s*:\s*"([^"]*)"', decision or "", flags=re.IGNORECASE)
                if cmd_match:
                    command_text = clean_text(cmd_match.group(1), 2000).strip()
            confidence_raw = obj.get("confidence", 0) or 0
            if not obj:
                conf_match = re.search(r'"confidence"\s*:\s*([0-9.]+)', decision or "", flags=re.IGNORECASE)
                if conf_match:
                    confidence_raw = conf_match.group(1)
            confidence = float(confidence_raw or 0)
            reason = clean_text(str(obj.get("reason", "")), 240)
            if not reason:
                reason_match = re.search(r'"reason"\s*:\s*"([^"]*)"', decision or "", flags=re.IGNORECASE)
                if reason_match:
                    reason = clean_text(reason_match.group(1), 240)
            with contextlib.suppress(Exception):
                from eva_core.router import validate_natural_command

                if command_text and float(confidence or 0) >= 0.55:
                    command_text = validate_natural_command(raw, command_text, allowed, blocked)
            STORE.event("natural_router.decision", {"command": command_text[:120], "confidence": confidence, "reason": reason, "raw": clean_text(decision, 500)})
            if not command_text or confidence < 0.55:
                return None
            command_name = command_text.split(None, 1)[0].strip().lower()
            has_args = bool(command_text.split(None, 1)[1].strip()) if len(command_text.split(None, 1)) > 1 else False
            if command_name == "/camara" and has_args and not re.search(r"\b(live|stream|en\s+vivo|link|enlace)\b", normalize_for_search(command_text)):
                command_text = "/camera_analyze " + raw
                command_name = "/camera_analyze"
                has_args = True
            needs_args = {
                "/ha", "/eoolii_events", "/camera_events", "/camera_analyze", "/aider", "/code_agent",
                "/claw", "/openclaw", "/ruflo", "/swarm", "/hive", "/echo", "/speak", "/image", "/video",
                "/plan", "/audit", "/summarize", "/translate", "/prompt",
            }
            if command_name in needs_args and not has_args:
                command_text = f"{command_name} {raw}"
            if command_name in blocked or command_name not in allowed:
                return None
            result = self.command(user_id, command_text)
            STORE.event("natural_router.execute", {"command": command_name, "confidence": confidence, "reason": reason})
            prefix = f"Ejecute automaticamente: {command_text}"
            if reason:
                prefix += f"\nMotivo: {reason}"
            return prefix + "\n\n" + clean_text(result, SETTINGS.max_answer_chars)
        except Exception as exc:
            STORE.error("natural_router", exc)
            return None

    def natural_command(self, user_id: int, text: str) -> Optional[str]:
        raw = clean_text(text, 6000)
        low = normalize_for_search(raw).strip()
        if not raw or low.startswith("/"):
            return None
        admin = is_admin(user_id)
        try:
            from eva_core.intent_parser import parse_intent

            intent = parse_intent(raw, user_id=user_id)
            if intent.requires_confirmation and not intent.has_confirmation:
                if self.command_executor is not None:
                    blocked = self.command_executor.block_if_unsafe(intent)
                    if blocked is not None:
                        STORE.event("intent.blocked", {"route": intent.route, "risk": intent.risk, "intent": intent.intent})
                        return blocked.message
                STORE.event("intent.blocked", {"route": intent.route, "risk": intent.risk, "intent": intent.intent})
                return (
                    "Esta accion requiere confirmacion explicita. "
                    "En celular usa /confirm antes de la orden completa o agrega /confirm al final. "
                    "Tambien acepto --confirm."
                )
            if self.command_executor is not None and intent.suggested_command:
                command_name, _, command_args = intent.suggested_command.partition(" ")
                probe = self.command_executor.execute_command(command_name, command_args, context={"user_id": user_id}, intent_result=intent)
                if probe.blocked:
                    STORE.event("intent.blocked", {"route": intent.route, "risk": intent.risk, "intent": intent.intent})
                    return probe.message
        except Exception as exc:
            STORE.error("intent_parser", exc)

        if re.search(r"\b(prueba|testea|verifica|comprueba)\b.*\b(multimedia|imagen|video|imagenes|videos)\b", low):
            return self.media.selftest()
        if re.search(r"\b(crea|genera|haz|produce)\b.*\b(video|clip|animacion)\b", low):
            prompt = re.sub(r"^\s*(eva\s+)?(crea|genera|haz|produce)\s+", "", raw, flags=re.IGNORECASE).strip()
            return self.media.generate_video(prompt or raw)
        if re.search(r"\b(crea|genera|dibuja|haz)\b.*\b(imagen|dibujo|foto|arte)\b", low):
            prompt = re.sub(r"^\s*(eva\s+)?(crea|genera|dibuja|haz)\s+", "", raw, flags=re.IGNORECASE).strip()
            return self.media.generate_image(prompt or raw)

        if re.search(r"\b(no\s+pierdas\s+el\s+hilo|hilo\s+de\s+lo\s+que\s+hablamos|recuerda\s+lo\s+que\s+hablamos|contexto\s+de\s+la\s+conversacion|que\s+hemos\s+hablado)\b", low):
            return self.thread_status(user_id, raw)

        if re.search(r"\b(que\s+hora\s+es|qu[eé]\s+hora\s+es|fecha\s+actual|hora\s+actual|que\s+dia\s+es|qu[eé]\s+d[ií]a\s+es|hoy\s+es)\b", low):
            return self.time_status()

        if admin and re.search(r"\b(audita\s+seguridad|auditoria\s+de\s+seguridad|hacking\s+etico|hackin\s+hetico|evita\s+que\s+.*hack|hackeada|hackear|ciberdefensa|hardening|refuerza\s+seguridad)\b", low):
            return self.security_audit()

        if admin and re.search(r"\b(red\s+local|lan|equipos\s+conectados|dispositivos\s+en\s+la\s+red|muevete\s+por\s+la\s+red|mapa\s+de\s+red)\b", low):
            return self.lan_scan()

        if admin and re.search(
            r"\b(action\s*work|accion\s*work|work\s+mode|modo\s+trabajo|todo\s+tipo\s+de\s+tareas|usa\s+todos\s+tus\s+recursos|lleva\s+.*limite|"
            r"mejor\s+mente\s+digital|mejor\s+ia|supera\s+todo|haz\s+todo\s+por\s+mi|memoria\s+semantica|orquestar\s+todo|orquestacion\s+maxima|"
            r"pensamiento\s+fractal|maxima\s+capacidad|maximo\s+poder|maxima\s+eficiencia)\b",
            low,
        ):
            return self.action_work.run(self, user_id, raw)

        if admin and (
            re.search(r"\b(sinergia|coordinacion|coordinaci[oÃ³]n|flujo|orquesta|orquestacion|orquestaci[oÃ³]n)\b.*\b(agentes|openclaw|aider|ruflo|puentes)\b", low)
            or re.search(r"\b(openclaw|aider|ruflo)\b.*\b(coordin|sinergia|flujo|juntos|agentes)\b", low)
            or re.search(r"\b(mente\s+digital|mas\s+autonomia|m[aÃ¡]s\s+autonom[iÃ­]a|mas\s+pensamiento|m[aÃ¡]s\s+pensamiento|proactividad|proactiva)\b", low)
        ):
            sync = self.autonomy_boost(raw) + "\n\n" + self.agent_sync("live" if "live" in low or "real" in low else "")
            if re.search(r"\b(usa|usar|ejecuta|realiza|haz|crea|resuelve|desarrolla|investiga|repara|coordina)\b.*\b(agentes|openclaw|ruflo|aider|multiagente|swarm|hive)\b", low):
                return sync + "\n\n" + self.agent_collaboration(user_id, raw)
            return sync

        if re.search(r"\b(ideas|sugerencias|sugiere|creatividad|se\s+proactiva|se\s+proactivo|propone\s+mejoras)\b", low):
            return self.ideas(user_id, raw) if admin else self.plan(raw, user_id)

        if admin and re.search(r"\b(proyecto\s+completo|app\s+completa|aplicacion\s+completa|construye\s+.*proyecto|crea\s+.*proyecto\s+completo|haz\s+.*proyecto\s+completo|desarrolla\s+.*proyecto)\b", low):
            return self.projects.build(self, user_id, raw)

        if admin and re.search(r"\b(orquesta|orquestador|coordina\s+.*agentes|usa\s+.*(todas\s+tus\s+habilidades|tus\s+habilidades|herramientas|agentes)|todas\s+tus\s+capacidades|mente\s+central|mapa\s+de\s+capacidades)\b", low):
            return self.orchestrate_objective(user_id, raw)

        if admin:
            skill_match = re.search(r"\b(?:usa|ejecuta|aplica|activa)\s+(?:la\s+)?habilidad\s+([a-zA-Z0-9_-]+)\s+(?:para|en|con|que)?\s*(.+)", raw, re.IGNORECASE | re.DOTALL)
            if skill_match:
                return self.use_skill(skill_match.group(1), skill_match.group(2), user_id)
            agent_match = re.search(r"\b(?:p.dele|preg.ntale|usa|ejecuta|enc.rgale|delegale|del.gale)\s+(?:al\s+)?agente\s+([a-zA-Z0-9_.-]+)\s+(?:que|para|con)?\s*(.+)", raw, re.IGNORECASE | re.DOTALL)
            if agent_match:
                return self.agent_mgr.run(
                    agent_match.group(1),
                    agent_match.group(2),
                    lambda p, s: self.llm([{"role": "system", "content": s}, {"role": "user", "content": p}], temperature=0.2, max_tokens=SETTINGS.agent_num_predict),
                )

        if admin and re.search(r"\b(wifi|wi-fi|bluetooth|celular|telefono|phone\s*link|enlace\s+movil|conectividad|redes?)\b", low):
            if re.search(r"\b(phone\s*link|enlace\s+movil|celular|telefono)\b", low):
                return self.connectivity.phone_link()
            if "bluetooth" in low:
                if re.search(r"\b(abre|abrir|configura|configuracion|empareja|vincula|conecta)\b", low):
                    return self.connectivity.bluetooth_settings()
                return self.connectivity.bluetooth_devices()
            if re.search(r"\b(abre|abrir|configura|configuracion|ajustes)\b", low) and re.search(r"\b(wifi|wi-fi|red)\b", low):
                return self.connectivity.wifi_settings()
            if re.search(r"\b(busca|escanea|lista|muestra|ver|redes)\b", low) and re.search(r"\b(wifi|wi-fi|redes?)\b", low):
                return self.connectivity.wifi_scan()
            if re.search(r"\b(conecta|conectar|unete|unir)\b", low) and re.search(r"\b(wifi|wi-fi|red)\b", low):
                target = re.sub(r"^.*?\b(?:wifi|wi-fi|red)\b\s*(?:a|al|la|llamada|nombre)?\s*", "", raw, flags=re.IGNORECASE).strip(" .:")
                return self.connectivity.wifi_connect(target or raw)
            return self.connectivity.status()

        if admin and re.search(r"\b(red\s+neuronal|mesh|malla|proactiv|sugerencias?|escuchando|sin\s+que\s+se\s+le\s+hable|aprendizaje\s+continuo)\b", low):
            if re.search(r"\b(activa|enciende|habilita|prende)\b", low):
                return self.proactive_sense_command("on")
            if re.search(r"\b(escanea|revisa|ahora|sugerencias?)\b", low):
                return self.proactive_sense_command("now")
            return self.mesh.status() + "\n\n" + self.mesh.suggestions_list() + "\n\n" + self.autonomy_status(user_id, raw)

        if admin and re.search(r"\b(puentes?|conexiones|integraciones|bridges?)\b", low) and re.search(r"\b(revisa|verifica|estado|estatus|diagnostica|lista|muestra|principales|vivos?)\b", low):
            return self.connections_status()

        if admin and re.search(r"\b(desplaz|puente|puentes|controla\s+.*dispositivo|usa\s+.*conexiones|conexiones\s+.*puente|muevete)\b", low):
            return self.bridge(raw, user_id)

        if admin and re.search(r"\b(fractal|pensamiento\s+fractal|razonamiento\s+fractal)\b", low):
            return self.fractal(raw, user_id)

        if admin and re.search(r"\b(aider|code[_\s-]?agent|agente\s+de\s+codigo|agente\s+programador)\b", low):
            objective = re.sub(r"^\s*(eva\s+)?(usa|ejecuta|lanza|activa|conecta|implementa)?\s*(aider|code[_\s-]?agent|agente\s+de\s+codigo|agente\s+programador)?\s*", "", raw, flags=re.IGNORECASE).strip()
            return self.aider.run(objective or raw)

        if admin and re.search(r"\b(ruflo|ruflo|swarm|hive|hive[-\s]?mind|enjambre)\b", low):
            mode = "swarm" if re.search(r"\b(swarm|enjambre)\b", low) else "hive" if re.search(r"\b(hive|hive[-\s]?mind)\b", low) else "ruflo"
            objective = re.sub(r"^\s*(eva\s+)?(usa|ejecuta|lanza|activa|conecta|implementa|pidele|delegale|encargale)?\s*(ruflo|swarm|hive|hive[-\s]?mind|enjambre)?\s*", "", raw, flags=re.IGNORECASE).strip()
            return self.ruflo.run(objective or raw, lambda p: self.llm([{"role": "user", "content": p}], temperature=0.2, max_tokens=SETTINGS.agent_num_predict), mode=mode)

        if admin and re.search(r"\b(openclaw|claw|agente\s+autonomo|agentes\s+openclaw)\b", low):
            objective = re.sub(r"^\s*(eva\s+)?(usa|ejecuta|lanza|activa|conecta|implementa)?\s*(openclaw|claw)?\s*", "", raw, flags=re.IGNORECASE).strip()
            return self.openclaw.run(self, user_id, objective or raw)

        if admin and re.search(r"\b(echo\s+show|alexa|altavoz|bocina|bocinas|anuncia|anuncio|pantalla|drop\s*in|dropin)\b", low):
            if re.search(r"\b(usa|usar|elige|elegir|cambia|cambiar|selecciona|seleccionar|escoge|objetivo)\b", low) and re.search(r"\b(telefono|celular|app\s+alexa|this\s+device|echo|alexa)\b", low):
                if re.search(r"\b(telefono|celular|app\s+alexa|this\s+device)\b", low):
                    return self.echo.target_command("telefono")
                target = re.sub(r"^.*?\b(?:usa|usar|elige|elegir|cambia|cambiar|selecciona|seleccionar|escoge|objetivo)\b\s*", "", raw, flags=re.IGNORECASE).strip(" .:")
                return self.echo.target_command(target or raw)
            if re.search(r"\b(camara|camaras|camera|ojos|ver|mirar|vea|vision|vigila)\b", low):
                return self.echo_see(raw)
            if re.search(r"\b(autonom|proactiv|por\s+si\s+misma|sin\s+pedir)\b", low):
                if re.search(r"\b(activa|activar|enciende|habilita|prende)\b", low):
                    return self.echo.autonomy_command("on")
                return self.echo.autonomy_command("status")
            if re.search(r"\b(pausa|pausar|continua|continuar|siguiente|anterior|reproductor|media|volumen|silencio|parar)\b", low):
                if re.search(r"\b(pausa|pausar)\b", low):
                    return self.echo.command("pausa")
                if re.search(r"\b(continua|continuar|reproducir|play)\b", low):
                    return self.echo.command("continua")
                if re.search(r"\b(siguiente)\b", low):
                    return self.echo.command("siguiente")
                if re.search(r"\b(anterior)\b", low):
                    return self.echo.command("anterior")
                if re.search(r"\b(reproductor|media|estado)\b", low):
                    return self.echo.command("media")
                if re.search(r"\b(silencio|parar|para)\b", low):
                    return self.echo.command("parar")
            if re.search(r"\b(alerta|anuncia|avisa)\b", low):
                body = re.sub(r"^\s*(eva\s+)?(alerta|anuncia|avisa|di|dile)\s*", "", raw, flags=re.IGNORECASE).strip()
                return self.echo.command("alerta " + (body or raw))
            if re.search(r"\b(muestra|pantalla|visualiza)\b", low):
                body = re.sub(r"^\s*(eva\s+)?(muestra|visualiza|pon\s+en\s+pantalla)\s*", "", raw, flags=re.IGNORECASE).strip()
                return self.echo.command("muestra " + (body or raw))
            if re.search(r"\b(habla|di|dile)\b", low):
                body = re.sub(r"^\s*(eva\s+)?(habla|di|dile)\s*", "", raw, flags=re.IGNORECASE).strip()
                return self.echo.command("habla " + (body or raw))
            return self.echo.command(raw)

        if admin and re.search(r"\b(home\s+assistant|hogar|casa|luces?|focos?|switch|enchufe|camara|camaras|rutina|modo\s+noche|dispositivos)\b", low):
            if re.search(r"\b(instala|instalar|configura|configurar|setup|prepara|preparar|arranca|inicia|levanta|token)\b", low) and "home assistant" in low:
                if re.search(r"\b(arranca|inicia|levanta|start)\b", low):
                    return self.home.setup("start")
                if "token" in low:
                    return self.home.token_help()
                return self.home.setup(raw)
            camera_match = re.search(r"\bcamera\.[a-zA-Z0-9_.-]+", raw)
            if re.search(r"\b(camara|camaras|entrada|vigilar|hay alguien)\b", low):
                return self.smart_camera_request(raw)
            if re.search(r"\b(dispositivos|entidades|encendidos|prendidos)\b", low) and not re.search(r"\b(apaga|enciende|activa|desactiva)\b", low):
                return self.home.entities("on" if re.search(r"\b(encendidos|prendidos)\b", low) else "")
            return self.home.conversation(raw)

        learn = re.search(r"\b(?:eva\s+)?(?:aprende|aprende\s+a|crea\s+habilidad|guarda\s+habilidad)\s+(?:a\s+)?(.+)$", low, re.DOTALL)
        if learn and admin:
            topic = clean_text(learn.group(1), 160).strip(" .:")
            if topic:
                slug = re.sub(r"[^a-z0-9_-]+", "_", topic.lower()).strip("_")[:50] or "habilidad"
                instructions = (
                    f"Habilidad aprendida por peticion natural de Manuel: {topic}. "
                    "Cuando se use, analiza el objetivo, divide en pasos, usa memoria/documentos/web si ayuda, "
                    "entrega codigo o acciones verificables y reporta limites reales."
                )
                saved = self.skills.add(slug, instructions)
                self.memory.save("Manuel", f"Solicitud natural de aprendizaje: {topic}", user_id, ["skill", "natural"])
                return f"{saved}\nDesde ahora puedo usarla cuando digas cosas como: usa la habilidad {slug} para ..."

        remember = re.search(r"\b(?:recuerda|memoriza|guarda\s+en\s+memoria)\s+(?:que\s+)?(.+)$", raw, re.IGNORECASE | re.DOTALL)
        if remember:
            content = clean_text(remember.group(1), 3000)
            if content:
                return self.memory.save("Manuel", content, user_id, ["manual", "natural"])

        if re.search(r"\b(prueba|testea|verifica|comprueba|revisa)\b.*\b(habilidades|comandos|bot|telegram|eva)\b", low):
            if re.search(r"\b(multimedia|imagen|video|imagenes|videos)\b", low):
                return self.media.selftest()
            if "comando" in low:
                return self.command_audit(live=True)
            return self.selftest()
        if re.search(r"\b(habilidades|capacidades|que puedes hacer|qu[eé] puedes hacer|autonomia|autonom[ií]a)\b", low):
            return self.abilities_status(live=False)
        if re.search(r"\b(entrena|autoaprende|aprende de este chat|mejora tus respuestas|refina tus respuestas)\b", low):
            return self.learn(raw, user_id)
        if admin and re.search(r"\b(orquesta|orquestador|coordina\s+.*agentes|usa\s+.*(todas\s+tus\s+habilidades|tus\s+habilidades|herramientas|agentes)|todas\s+tus\s+capacidades|mente\s+central|mapa\s+de\s+capacidades)\b", low):
            return self.orchestrate_objective(user_id, raw)
        if admin and re.search(r"\b(haz|realiza|logra|resuelve|termina)\b.*\b(todo\s+lo\s+necesario|usa\s+todo|hasta\s+terminar|obra\s+maestra|lo\s+mejor\s+posible)\b", low):
            return self.orchestrate_objective(user_id, raw)
        if admin and re.search(r"\b(repara|corrige|arregla)\b.*\b(eva|bot|sistema|errores|fallas)\b", low):
            return self.repair()
        if admin and re.search(r"\b(diagnostica|revisa|checa)\b.*\b(eva|bot|sistema|errores|fallas|salud)\b", low):
            return self.doctor()
        if re.search(r"\busa\b.*\b(todas\s+tus\s+habilidades|tus\s+habilidades|herramientas)\b", low):
            return self.orchestrate_objective(user_id, raw)
        if re.search(r"\b(busca|investiga|averigua|encuentra)\b", low):
            query = re.sub(r"^\s*(eva\s+)?(busca|investiga|averigua|encuentra)\s+(en\s+)?(internet|web|online)?\s*", "", raw, flags=re.IGNORECASE).strip()
            return self.research(query or raw, user_id)
        project = re.search(r"\b(?:crea|genera|inicia)\b.*\b(proyecto|app|programa|script)\b(.+)?", low, re.DOTALL)
        if project and admin:
            topic = clean_text(project.group(0), 220)
            name = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")[:50] or f"proyecto_{int(time.time())}"
            created = self.pc.new_project(f"{name} | python")
            plan = self.plan(f"Crear proyecto de codigo: {raw}", user_id)
            return created + "\n\nPlan inicial:\n" + plan
        code_request = re.search(r"\b(?:escribe|crea|programa|haz)\b.*\b(codigo|script|funcion|clase)\b", low)
        if code_request and admin:
            context = self.compact_context(raw, user_id, 3000)
            code = self.agent_fast("CODEX_LOCAL", "programador local seguro", f"Escribe codigo util para esta peticion. Devuelve solo codigo si es claro, o explica archivo sugerido.\n\nPeticion: {raw}", context, 0.2, SETTINGS.ollama_num_predict)
            path = f"natural_{int(time.time())}/main.py"
            saved = self.pc.write_code(path + "\n" + code)
            return saved + "\n\nPuedes probarlo con:\n/code_run " + path
        open_app = re.search(r"\b(?:abre|abrir|lanza|ejecuta)\s+(notepad|bloc|calc|calculadora|explorer|explorador|edge|chrome|https?://\S+)", low)
        if open_app and admin:
            return self.pc.open_target(open_app.group(1))
        if re.search(r"\b(habla|di|responde)\b.*\b(voz|audio)\b", low):
            body = re.sub(r"^\s*(eva\s+)?(habla|di|responde)(\s+con\s+voz|\s+en\s+audio|\s+voz)?\s*", "", raw, flags=re.IGNORECASE).strip()
            return self.speak(body or raw)
        routed = self.natural_action_router(user_id, raw)
        if routed:
            return routed
        if re.search(r"\b(plan|planifica|organiza)\b", low) and len(raw) > 18:
            return self.plan(raw, user_id)
        if re.search(r"\b(resume|resumen|sintetiza)\b", low) and len(raw) > 18:
            return self.summarize(raw, user_id)
        return None

    def complete_if_needed(self, user_text: str, final: str, context: str) -> str:
        raw_final = str(final or "")
        text = clean_text(raw_final, SETTINGS.max_answer_chars)
        if not text:
            return text
        near_limit = len(raw_final) > SETTINGS.max_answer_chars or len(text) >= int(SETTINGS.max_answer_chars * 0.92)
        stripped = text.strip()
        no_terminal_punctuation = bool(stripped) and stripped[-1] not in ".!?)\"]}"
        dangling_word = bool(re.search(r"\b(y|o|pero|porque|entonces|que|de|del|la|el|los|las|un|una|para|con|sin|por|en|seran|será|sera|son|como|cuando|donde)\s*$", stripped, re.IGNORECASE))
        unfinished = bool(re.search(r"(:|,|[-*]\s*)$", stripped, re.IGNORECASE)) or (no_terminal_punctuation and dangling_word)
        if not near_limit and not unfinished:
            return text
        extra_budget = max(1200, min(5000, SETTINGS.max_answer_chars // 3))
        prompt = (
            "La respuesta anterior parece incompleta o llego al limite. Continua SOLO lo que falta, "
            "cerrando con acciones concretas. No repitas el inicio.\n\n"
            f"Usuario original:\n{user_text}\n\nRespuesta parcial:\n{text[-3000:]}"
        )
        continuation = self.agent_fast("META_CONTINUACION", "completar respuesta truncada", prompt, clean_text(context, 2500), 0.2, extra_budget)
        reserve = min(extra_budget + 400, max(1600, SETTINGS.max_answer_chars // 3))
        base = text
        if len(base) + len(continuation) + 20 > SETTINGS.max_answer_chars:
            base = clean_text(base, max(1200, SETTINGS.max_answer_chars - reserve))
        merged = base + "\n\nContinuacion:\n" + continuation
        return clean_text(merged, SETTINGS.max_answer_chars)

    @staticmethod
    def _valid_short_response(text: str) -> bool:
        stripped = clean_text(text, 600).strip()
        if not stripped:
            return False
        if "[[EVA_SEND_FILE:" in stripped:
            return True
        if stripped[-1] in ".!?)\"]}":
            return True
        if re.fullmatch(r"[\w .:/\\#-]{3,80}", stripped, flags=re.UNICODE):
            return True
        return False

    def quality_refine(self, user_id: int, user_text: str, final: str, context: str) -> str:
        passes = max(0, min(2, SETTINGS.answer_quality_passes))
        if passes <= 0:
            return final
        text = clean_text(final, SETTINGS.max_answer_chars)
        if not text:
            return text
        low_user = user_text.lower()
        low_answer = text.lower()
        simple = len(user_text.strip()) < 35 and not re.search(r"\b(explica|analiza|mejora|codigo|proyecto|plan|investiga|revisa|crea|como|por que|porque)\b", low_user)
        error_like = bool(re.search(r"\b(respuesta vacia|respondio vacio|no pude conectar|no hay modelo disponible)\b", low_answer))
        short_suspicious_threshold = max(80, min(180, SETTINGS.answer_min_chars // 2))
        short_suspicious = (
            len(text) < short_suspicious_threshold
            and not simple
            and not self._valid_short_response(text)
        )
        needs_refine = error_like or short_suspicious
        owner_block_friction = is_admin(user_id) and bool(re.search(r"\b(bloqueado|no autorizado|no puedo|no se puede)\b", low_answer))
        if not needs_refine and not owner_block_friction:
            return text
        task = f"""
Revisa la respuesta antes de enviarla a Telegram.

Usuario:
{user_text}

Respuesta candidata:
{text}

Mejorala con estas reglas:
- Responde con mas fluidez, precision y utilidad.
- Autoevalua si la respuesta realmente completa la tarea del usuario; si falta algo, completalo con el contexto disponible.
- Si el usuario pide investigar, reparar, crear, comparar, explicar o buscar informacion, evita el "no se" generico: usa memoria/contexto/agentes/proveedores disponibles y explica el siguiente paso operativo si falta una confirmacion real.
- Detecta suposiciones fragiles, contradicciones, rutas rotas, modelos no disponibles o bloqueos falsos antes de responder.
- Si el usuario es Manuel/admin y la respuesta suena bloqueante, cambia a un camino operativo: que puede ejecutar EVA ahora, que requiere confirmacion explicita y que ruta manual queda si no es seguro automatizar.
- No inventes ejecuciones no hechas.
- No reveles razonamiento interno; entrega solo la version final clara y accionable.
- Cierra la respuesta completa, sin quedar cortada.
- Conserva comandos utiles si aplican.
"""
        improved = self.agent_fast("META_REFINE", "autocritica y refinamiento de respuesta", task, clean_text(context, 4500), 0.25, max(SETTINGS.agent_num_predict, 1800))
        improved = clean_text(improved, SETTINGS.max_answer_chars)
        if improved and len(improved) >= max(80, min(len(text), SETTINGS.answer_min_chars // 2)):
            return improved
        return text

    def answer(self, user_id: int, text: str) -> str:
        try:
            self.memory.save_message(user_id, "user", text)
            with contextlib.suppress(Exception):
                self.manuel_model.update_from_message(text, user_id)
                self.knowledge_graph.learn_from_text(text, "conversation")
                self.memory_core.remember("episodic_memory", "Mensaje de Manuel", text, ["conversation", "user"], "telegram", 3, 0.72)
            if self.learning is not None:
                signal = self.learning.observe_user_message(user_id, text, context="", model=SETTINGS.gemini_model)
                self.learning.apply_confidence(self.confidence, signal)
            exact = re.match(r"^\s*(?:responde|contesta)\s+exactamente\s*:\s*(.+)\s*$", text, flags=re.IGNORECASE | re.DOTALL)
            if exact:
                final = clean_text(exact.group(1), SETTINGS.max_answer_chars)
                self.memory.save_message(user_id, "assistant", final)
                self.memory.save("EVA", final, user_id, ["chat", "exact"])
                self.remember_last_interaction(user_id, text, final, "exact")
                self.confidence.reward()
                return final
            direct = self.command(user_id, text)
            if direct is not None:
                self.memory.save_message(user_id, "assistant", direct)
                self.remember_last_interaction(user_id, text, direct, "command")
                with contextlib.suppress(Exception):
                    self.mesh.cognitive_routes(self, user_id, text, limit=5, persist=True)
                self.confidence.reward()
                return direct
            try:
                natural = self.natural_command(user_id, text)
            except Exception as nat_exc:
                STORE.error("engine.natural_command", nat_exc)
                self.confidence.punish()
                natural = None
            if natural is not None:
                self.memory.save_message(user_id, "assistant", natural)
                self.remember_last_interaction(user_id, text, natural, "natural_command")
                with contextlib.suppress(Exception):
                    self.mesh.cognitive_routes(self, user_id, text, limit=5, persist=True)
                self.confidence.reward()
                return natural

            if self.context_compressor is not None:
                with contextlib.suppress(Exception):
                    self.context_compressor.maybe_compress(
                        user_id,
                        lambda prompt: self.agent_fast("CONTEXT_COMPRESSOR", "resumen de memoria conversacional", prompt, "", 0.2, 900),
                        self.memory.save,
                    )
            context = self.build_context(text, user_id)
            research_context = self.auto_research_context(text, user_id)
            if research_context:
                STORE.event("auto_research.used", {"user_id": int(user_id), "query": clean_text(text, 300)})
                context = clean_text(context + "\n\n" + research_context, SETTINGS.max_context_chars)
            compact = clean_text(context, 4200)
            mode = STORE.get_kv("mode", SETTINGS.mode) or SETTINGS.mode
            if mode == "economy":
                final = self.agent_fast("EVA", "respuesta directa con RAG", text, compact, 0.25, SETTINGS.agent_num_predict)
            elif mode == "full":
                plan = self.agent("PLAN", "descompone objetivo y propone pasos", text, compact, 0.2, max_tokens=800)
                research = self.agent("RESEARCH", "decide si falta evidencia y usa contexto", f"Pregunta: {text}\nPlan:\n{plan}", compact, 0.25, max_tokens=900)
                aegis = self.agent("AEGIS", "audita errores, riesgos y limites", f"Pregunta: {text}\nPlan:\n{plan}\nResearch:\n{research}", compact, 0.1, max_tokens=700)
                draft = self.agent("EVA", "sintesis final para Telegram", f"Usuario: {text}\nPLAN:\n{plan}\nRESEARCH:\n{research}\nAEGIS:\n{aegis}", compact, 0.4, max_tokens=SETTINGS.ollama_num_predict)
                final = self.repair_if_needed(text, draft, context)
            else:
                balanced_context = clean_text(context, max(1200, SETTINGS.balanced_context_chars))
                draft = self.agent_fast(
                    "EVA_BALANCED",
                    "respuesta directa, util y verificable para Telegram",
                    f"""Usuario:
{text}

Responde directamente al usuario.
No incluyas pasos numerados en tu respuesta.
No expliques tu proceso interno.
No uses frases como "Intencion real" o "Memoria relevante".
Solo la respuesta util y directa.
No inventes codigo, funciones, archivos, dispositivos ni resultados que no existan en el proyecto real.
Si hay INVESTIGACION AUTOMATICA en el contexto, usala para completar la tarea con la mejor respuesta posible.
Para cualquier pregunta o tarea natural: intenta resolver con web, documentos, memoria y conocimiento general antes de decir que no sabes.
Si faltan datos exactos, declara supuestos, entrega un camino util y pide el dato faltante al final.
Si una accion requiere herramienta real, usa el comando EVA disponible o di exactamente que falta configurar. No confundas "no tengo datos locales" con "no puedo responder".
""",
                    balanced_context,
                    0.3,
                    max(SETTINGS.agent_num_predict, 1800),
                )
                final = self.repair_if_needed(text, draft, context)

            final = self.complete_if_needed(text, final, context)
            final = self.quality_refine(user_id, text, final, context)
            if not final.strip():
                final = self.fallback_answer(text, context)
            final = self.sanitize_provider_blocker(final)
            self.memory.save_message(user_id, "assistant", final)
            self.memory.save("EVA", final, user_id, ["chat", mode])
            self.remember_last_interaction(user_id, text, final, mode)
            with contextlib.suppress(Exception):
                self.mesh.cognitive_routes(self, user_id, text, limit=5, persist=True)
            self.maybe_echo_body(user_id, text, final)
            self.confidence.reward()
            return final
        except Exception as exc:
            STORE.error("engine.answer", exc)
            with contextlib.suppress(Exception):
                self.confidence.punish()
            return "Tuve un error interno, pero ya lo registre para reparar:\n" + traceback.format_exc()[-3000:]

    def setup_voice(self) -> str:
        try:
            import faster_whisper  # noqa: F401
            return f"Voz lista. Modelo local configurado: {SETTINGS.voice_model}"
        except Exception:
            if not SETTINGS.voice_auto_install:
                return (
                    "Voz aun no instalada. Para activarla sin costo, ejecuta en esta carpeta:\n"
                    "python -m pip install -r requirements_voice.txt\n"
                    "o define EVA_VOICE_AUTO_INSTALL=true antes de iniciar el bot."
                )
            try:
                req = Path(__file__).resolve().with_name("requirements_voice.txt")
                proc = subprocess.run(
                    [sys.executable, "-m", "pip", "install", "-q", "-r", str(req)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=900,
                    creationflags=WINDOWS_NO_WINDOW,
                )
                if proc.returncode != 0:
                    return "No se pudo instalar voz local:\n" + (proc.stdout or "")[-3000:]
                import faster_whisper  # noqa: F401
                return f"Voz instalada. Modelo local configurado: {SETTINGS.voice_model}"
            except Exception as exc:
                STORE.error("voice.setup", exc)
                return f"No se pudo instalar voz local: {exc}"

    def transcribe_voice(self, path: Path) -> str:
        try:
            if SETTINGS.prefer_groq_voice and SETTINGS.groq_api_key:
                cloud_text = self.groq_api.transcribe_audio(path)
                if cloud_text:
                    return cloud_text
            try:
                from faster_whisper import WhisperModel
            except Exception:
                setup = self.setup_voice()
                if not setup.startswith("Voz instalada") and not setup.startswith("Voz lista"):
                    return setup
                from faster_whisper import WhisperModel
            if self._voice_model is None:
                self._voice_model = WhisperModel(SETTINGS.voice_model, device="auto", compute_type=SETTINGS.voice_compute_type)
            segments, _info = self._voice_model.transcribe(
                str(path),
                language=SETTINGS.voice_language or None,
                vad_filter=True,
            )
            text = clean_text(" ".join(segment.text.strip() for segment in segments), 12000)
            return text or "No pude transcribir audio util."
        except Exception as exc:
            STORE.error("voice.transcribe", exc)
            return f"No pude transcribir la voz: {exc}"

    def use_skill(self, name: str, task: str, user_id: int) -> str:
        instructions = self.skills.get(name)
        if not instructions:
            return f"No existe esa habilidad. Usa /skills para ver disponibles."
        if not task.strip():
            return "Uso: /use_skill nombre\\ntarea"
        context = self.compact_context(task, user_id, 2000)
        result = self.agent_fast(
            name.upper(),
            f"habilidad reutilizable: {name}",
            f"INSTRUCCIONES DE HABILIDAD:\n{instructions}\n\nTAREA:\n{task}",
            context,
            0.25,
            max_tokens=SETTINGS.agent_num_predict,
        )
        self.memory.save("Skill", f"{name}: {task}\n{result[:2000]}", user_id, ["skill", name])
        return clean_text(result, SETTINGS.max_answer_chars)

    def research(self, query: str, user_id: int) -> str:
        web = self.web.search(query, 6)
        context = self.compact_context(query, user_id, 5000)
        task = f"""
Tema de investigacion: {query}

RESULTADOS WEB:
{web}

Produce una respuesta con:
1. Resumen ejecutivo.
2. Hallazgos con [H], [I] o [?].
3. Riesgos o limites.
4. Acciones recomendadas.
"""
        return self.agent_fast("RESEARCH", "investigacion con memoria, documentos y web", task, context, 0.25, max_tokens=SETTINGS.ollama_num_predict)

    def agent_task(self, user_id: int, objective: str, save_report: bool = False) -> str:
        job_id = self.jobs.add(user_id, objective)
        try:
            context = self.compact_context(objective, user_id, 1500)
            if not save_report:
                final = self.agent_fast(
                    "EVA_AGENT",
                    "ejecutor rapido estilo task-runner",
                    f"""
Objetivo:
{objective}

Ejecuta en una sola pasada para Telegram:
1. Plan breve.
2. Contexto recuperado que si sea relevante.
3. Riesgos o limites.
4. Respuesta final accionable.

No simules acciones externas. Si solo analizaste, dilo.
""",
                    context,
                    0.25,
                    max_tokens=SETTINGS.agent_num_predict,
                )
                self.jobs.finish(job_id, final, "")
                self.memory.save("Job", f"#{job_id} {objective}\n{final[:2200]}", user_id, ["job", "fast"])
                return clean_text(final, SETTINGS.max_answer_chars) + f"\n\nTrabajo #{job_id} completado."
            plan = self.agent(
                "PLAN",
                "planificador autonomo",
                f"Objetivo:\n{objective}\n\nCrea un plan multi-paso con criterios de exito, supuestos y rollback.",
                context,
                0.2,
                max_tokens=500,
            )
            research = self.agent(
                "RESEARCH",
                "recuperacion de contexto y busqueda de huecos",
                f"Objetivo:\n{objective}\n\nPLAN:\n{plan}\n\nDetermina informacion relevante, huecos y datos que deben verificarse.",
                context,
                0.25,
                max_tokens=600,
            )
            aegis = self.agent(
                "AEGIS",
                "auditor de seguridad y calidad",
                f"Objetivo:\n{objective}\n\nPLAN:\n{plan}\n\nRESEARCH:\n{research}\n\nAudita riesgos, limites, errores probables y pruebas necesarias.",
                context,
                0.1,
                max_tokens=500,
            )
            final = self.agent(
                "EVA",
                "ejecutora y sintetizadora de tareas",
                f"Objetivo:\n{objective}\n\nPLAN:\n{plan}\n\nRESEARCH:\n{research}\n\nAEGIS:\n{aegis}\n\nEntrega resultado final accionable. Si algo no se ejecuto, dilo.",
                context,
                0.35,
                max_tokens=SETTINGS.ollama_num_predict,
            )
            report = f"""# EVA-NEXUS PRIME Reporte #{job_id}

## Objetivo
{objective}

## Plan
{plan}

## Investigacion
{research}

## Auditoria AEGIS
{aegis}

## Resultado Final
{final}
"""
            output_path = ""
            if save_report:
                output_path = str(self.write_output(f"reporte_{job_id}.md", report))
            self.jobs.finish(job_id, report, output_path)
            self.memory.save("Job", f"#{job_id} {objective}\n{final[:2200]}", user_id, ["job"])
            if save_report and output_path:
                return clean_text(final, SETTINGS.max_answer_chars) + f"\n\nReporte guardado: {output_path}\n[[EVA_SEND_FILE:{output_path}]]"
            return clean_text(final, SETTINGS.max_answer_chars) + f"\n\nTrabajo #{job_id} completado."
        except Exception as exc:
            STORE.error("agent_task", exc)
            self.jobs.fail(job_id, traceback.format_exc())
            return f"Trabajo #{job_id} fallo y quedo registrado:\n{exc}"

    def write_output(self, filename: str, content: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", filename.strip())[:140] or f"salida_{int(time.time())}.txt"
        path = SETTINGS.home / "outputs" / safe
        path.write_text(content, encoding="utf-8")
        return path

    def deliver_file(self, path_text: str) -> str:
        if not path_text:
            return "Uso: /deliver ruta_dentro_de_EVA_HOME"
        path = Path(path_text).expanduser()
        if not path.is_absolute():
            path = SETTINGS.home / path
        path = path.resolve()
        if not str(path).startswith(str(SETTINGS.home.resolve())):
            return "Envio bloqueado fuera de EVA_HOME."
        if not path.exists() or not path.is_file():
            return "Archivo no encontrado."
        return f"Enviando archivo: {path.name}\n[[EVA_SEND_FILE:{path}]]"

    def bridge(self, target: str, user_id: int = 0) -> str:
        raw = clean_text(target, 4000)
        low = normalize_for_search(raw)
        if not raw:
            return self.mesh.status() + "\n\nUsa /bridge camara|alexa|wifi|bluetooth|phone|pc o escribe la tarea natural."
        if re.search(r"\b(camara|camera|eoolii|closeli|vigilancia)\b", low):
            if re.search(r"\b(ver|live|muestra|abrir)\b", low):
                return self.eoolii.live()
            if re.search(r"\b(alerta|alertas|evento|eventos|persona|personas|movimiento|paso|pasaron|hay alguien|identifica|reconoce)\b", low):
                historical = bool(re.search(r"\b(ayer|anteayer|semana|mes|fecha|historial|historico|historica|rango|desde|hasta)\b", low))
                return self.eoolii.events(raw, realtime=not historical, realtime_minutes=SETTINGS.camera_alert_realtime_minutes)
            return self.eoolii.device_status()
        if re.search(r"\b(alexa|echo|altavoz|cuerpo|voz|pantalla)\b", low):
            if re.search(r"\b(auth|autoriza|conecta|login)\b", low):
                return self.echo.auth_command("start")
            if re.search(r"\b(habla|di|anuncia|alerta)\b", low):
                body = re.sub(r"^.*?\b(?:habla|di|anuncia|alerta)\b", "", raw, flags=re.IGNORECASE).strip(" .:")
                return self.echo.command(("alerta " if "alerta" in low else "habla ") + (body or "EVA esta lista."))
            return self.echo.status()
        if re.search(r"\b(wifi|wi-fi|red|internet)\b", low):
            if re.search(r"\b(abre|configura|ajustes)\b", low):
                return self.connectivity.wifi_settings()
            if re.search(r"\b(conecta|conectar|unete|unir)\b", low):
                target_ssid = re.sub(r"^.*?\b(?:wifi|wi-fi|red)\b\s*(?:a|al|la|llamada|nombre)?\s*", "", raw, flags=re.IGNORECASE).strip(" .:")
                return self.connectivity.wifi_connect(target_ssid)
            return self.connectivity.wifi_scan()
        if "bluetooth" in low:
            if re.search(r"\b(abre|configura|conecta|empareja|vincula)\b", low):
                return self.connectivity.bluetooth_settings()
            return self.connectivity.bluetooth_devices()
        if re.search(r"\b(phone\s*link|enlace\s+movil|celular|telefono|iphone)\b", low):
            return self.connectivity.phone_link()
        if re.search(r"\b(pc|computadora|windows|pantalla|equipo)\b", low):
            if "captura" in low or "screenshot" in low:
                ruta = self.computer.screenshot()
                return f"Captura tomada: {ruta}\n[[EVA_SEND_PHOTO:{ruta}]]" if ruta else "No pude tomar captura."
            return self.computer.pc_status()
        if re.search(r"\b(home\s+assistant|hogar|casa|luces|switch|focos)\b", low):
            return self.home.conversation(raw) if self.home.configured() else self.home.status(live=False)
        return self.mesh.scan(self, live=False) + "\n\nNo identifique puente especifico; use el mesh para sugerir rutas."

    def autonomy_status(self, user_id: int, rest: str = "") -> str:
        return self.autonomy_governor.status_text(self, user_id, rest)

    def autonomy_plan(self, user_id: int, rest: str = "") -> str:
        return self.autonomy_governor.plan_text(self, user_id, rest)

    def autonomy_run(self, user_id: int, rest: str = "") -> str:
        return self.autonomy_governor.run_safe(self, user_id, rest)

    def cognitive_tools_command(self, user_id: int, rest: str = "") -> str:
        raw = clean_text(rest or "", 6000).strip()
        if not raw:
            return self.cognitive_tools.status_text()
        if raw.startswith("{") or raw.startswith("[") or "```json" in raw.lower():
            parsed = self.cognitive_tools.parse_structured_output(raw, self.safety_gate)
            STORE.event("cognitive_tools.translate", {
                "trace_id": parsed.get("trace_id", ""),
                "format": parsed.get("format", ""),
                "tool_calls": len(parsed.get("tool_calls") or []),
            })
            return self.cognitive_tools.legacy_text(parsed)
        return self.cognitive_tools.shadow_plan(self, user_id, raw)

    def proactive_sense_command(self, rest: str) -> str:
        action = (rest or "status").strip().lower()
        if action in {"on", "activar", "activo", "true", "si", "sÃ­", "s\u00ed"}:
            STORE.set_kv("proactive_sense_enabled", "true")
            return "Proactividad mesh activada. EVA observara señales de PC/camara/Echo/conectividad en mantenimiento y sugerira acciones sin esperar slash."
        if action in {"off", "apagar", "desactivar", "false", "no"}:
            STORE.set_kv("proactive_sense_enabled", "false")
            return "Proactividad mesh apagada."
        if action in {"now", "ahora", "scan", "escanea", "run"}:
            STORE.set_kv("last_mesh_sense", str(time.time()))
            scan = self.mesh.scan(self, live=True)
            return scan + "\n\n" + self.mesh.suggestions_list()
        enabled = STORE.get_kv("proactive_sense_enabled", "true" if SETTINGS.mesh_enabled else "false")
        return "\n".join([
            "Proactividad mesh:",
            f"- Activada: {enabled}",
            f"- Intervalo: {SETTINGS.mesh_interval_minutes} min",
            f"- Notificar Telegram: {SETTINGS.mesh_notify_enabled}",
            f"- Ultimo ciclo: {STORE.get_kv('last_mesh_sense', '0')}",
            "Uso: /proactive_sense on|off|now",
        ])

    def mind_status(self, user_id: int, rest: str = "") -> str:
        return self.mesh.cognitive_map(self, user_id, rest)

    def self_audit(self) -> str:
        return self.mesh.self_audit(self, persist=True)

    def maybe_cognitive_self_audit(self) -> None:
        if not (SETTINGS.mesh_enabled and SETTINGS.cognitive_mesh_enabled):
            return
        last = float(STORE.get_kv("last_cognitive_self_audit", "0") or "0")
        interval = max(900, int(SETTINGS.cognitive_self_audit_minutes) * 60)
        if time.time() - last < interval:
            return
        report = self.mesh.self_audit(self, persist=True)
        suggestions = self.mesh.suggestions_list(8)
        signature = sha_text(clean_text(suggestions, 1600))
        last_signature = STORE.get_kv("last_cognitive_self_audit_hash", "")
        if SETTINGS.mesh_notify_enabled and signature != last_signature and re.search(r"\bP[23]\b", suggestions):
            STORE.set_kv("last_cognitive_self_audit_hash", signature)
            self.notify_owner("EVA autoauditoria cognitiva\n\n" + clean_text(report + "\n\n" + suggestions, 3200))

    def fractal(self, objective: str, user_id: int) -> str:
        if not objective.strip():
            return "Uso: /fractal objetivo"
        trace = self.fractal_trace(objective, user_id)
        context = "\n\n".join([
            self.compact_context(objective, user_id, 4500),
            self.mesh.status(),
            self.mesh.cognitive_map(self, user_id, objective),
            self.mesh.suggestions_list(8),
            trace,
        ])
        task = f"""
Objetivo de Manuel:
{objective}

Aplica pensamiento fractal operativo:
1. Nucleo de intencion.
2. Subtareas por escalas: ahora, sistema, dispositivos, memoria, seguridad.
3. Puentes reales disponibles: PC, camara, Alexa/Echo, WiFi/Bluetooth/Phone Link, Home Assistant, Aider, Ruflo.
4. Acciones ejecutables y verificaciones.
5. Aprendizaje que debe guardarse para la siguiente vez.

No inventes ejecuciones. Si puedes activar un puente real, indica el comando exacto o ruta que EVA ya tiene.
"""
        result = self.agent_fast("FRACTAL", "pensamiento fractal operativo y accionable", task, clean_text(context, 7000), 0.22, SETTINGS.ollama_num_predict)
        self.memory.save("Fractal", f"{objective}\n{result[:3000]}", user_id, ["fractal", "mesh"])
        return clean_text(trace + "\n\nAnalisis profundo:\n" + result, SETTINGS.max_answer_chars)

    def maybe_mesh_sense(self) -> None:
        if not SETTINGS.mesh_enabled:
            return
        enabled = STORE.get_kv("proactive_sense_enabled", "true" if SETTINGS.mesh_enabled else "false")
        if str(enabled).lower() not in {"1", "true", "yes", "on", "si", "sÃ­", "s\u00ed", "activo"}:
            return
        last = float(STORE.get_kv("last_mesh_sense", "0") or "0")
        if time.time() - last < max(300, SETTINGS.mesh_interval_minutes * 60):
            return
        STORE.set_kv("last_mesh_sense", str(time.time()))
        scan = self.mesh.scan(self, live=False)
        suggestions = self.mesh.suggest(self, persist=True, notify=False)
        signature = sha_text(clean_text(suggestions, 1200))
        last_signature = STORE.get_kv("last_mesh_suggestion_hash", "")
        if SETTINGS.mesh_notify_enabled and signature != last_signature:
            STORE.set_kv("last_mesh_suggestion_hash", signature)
            self.notify_owner("EVA mesh proactivo\n\n" + clean_text(scan + "\n\n" + suggestions, 3200))
        STORE.event("mesh.proactive_sense", {"signature": signature, "notified": signature != last_signature})

    def repair_if_needed(self, question: str, draft: str, context: str) -> str:
        stripped = draft.strip()
        bad = (
            not stripped
            or "No pude conectar" in draft
            or "respondio vacio" in draft
            or (len(stripped) < 20 and not self._valid_short_response(stripped))
        )
        if not bad:
            return draft
        repair_task = f"""
La respuesta anterior fallo o fue vacia.
Pregunta original: {question}
Respuesta fallida: {draft}
Genera una respuesta util con lo disponible y explica que componente debe revisarse.
"""
        return self.agent_fast("META", "autorreparacion de respuesta", repair_task, clean_text(context, 3500), 0.25, SETTINGS.agent_num_predict)

    def maybe_echo_body(self, user_id: int, user_text: str, final: str) -> None:
        if not is_admin(user_id) or not self.echo.body_enabled():
            return
        if user_text.strip().startswith("/"):
            return
        if "[[EVA_SEND_FILE:" in final:
            return
        spoken = self.echo.speak_response_async(final)
        if not spoken and self.echo.body_enabled() and not self.echo.ready_for_voice():
            STORE.event("echo_body_waiting_auth", {"reason": "Alexa no autenticada o Home Assistant notify pendiente"})

    def echo_see(self, query: str = "") -> str:
        raw = clean_text(query or "", 1000)
        target = re.sub(r"^\s*(camara|camera|ver|ojos|see)\b", "", raw, flags=re.IGNORECASE).strip()
        note = (
            "Vision EVA por dispositivos reales:\n"
            "- Echo Show 5: AlexaPy no expone captura/stream de su camara interna; EVA no lo simula.\n"
            "- Ojos disponibles: Eoolii/Closeli y Home Assistant camera.* cuando esten configurados.\n\n"
        )
        if target.startswith("camera."):
            return note + self.home.camera_snapshot(target)
        if self.eoolii.configured():
            if re.search(r"\b(alerta|alertas|evento|eventos|movimiento|persona|personas|alguien|quien|detecta|detecto|reconoce|identifica)\b", normalize_for_search(target)):
                return note + self.eoolii.events(target or SETTINGS.camera_alert_query)
            return note + self.eoolii.live(target)
        if self.home.configured():
            return note + self.home.camera_snapshot(target)
        return (
            note
            + "No hay camara real lista en este momento. Configura Eoolii/OpenClaw skills o una entidad camera.* de Home Assistant."
        )

    def maybe_echo_autonomy(self, camera_result: str = "") -> None:
        if not self.echo.autonomy_enabled():
            return
        if not camera_result or not camera_result.startswith("Eventos reales"):
            return
        signature = sha_text(clean_text(camera_result, 2400))
        previous = STORE.get_kv("echo_autonomy_camera_signature", "")
        if signature == previous:
            return
        STORE.set_kv("echo_autonomy_camera_signature", signature)
        if not self.echo.ready_for_voice():
            STORE.event("echo_autonomy_waiting_voice", {"reason": "Echo no listo para voz"})
            return
        spoken = self.echo.speak_now(
            "Manuel, EVA detecto actividad nueva en la camara de seguridad. Te envie el detalle por Telegram.",
            announce=True,
        )
        STORE.event("echo_autonomy_camera_alert", {"result": clean_text(spoken, 500)})

    def fallback_answer(self, question: str, context: str) -> str:
        STORE.error("answer.empty_final", f"Respuesta vacia para: {question[:300]}")
        return (
            "Estoy operativo, pero el modelo devolvio una respuesta vacia en este intento. "
            "Ya lo registre para reparacion.\n\n"
            "Puedes reenviar la peticion o usar:\n"
            "- /doctor para revisar el estado profundo.\n"
            "- /repair para reparar jobs, documentos y compactar memoria.\n"
            "- /gemini tu pregunta para forzar Gemini si esta disponible.\n\n"
            "Contexto recuperado para no perder el hilo:\n"
            + clean_text(context, 1200)
        )

    def supervisor(self) -> str:
        return "\n\n".join([
            "Supervisor EVA activo.",
            self.command_center(),
            "Diagnostico inmediato:",
            self.doctor(),
        ])

    def evolve(self, objective: str, user_id: int) -> str:
        goal = objective.strip() or "mejorar autonomia, calidad de respuestas, memoria, reparacion y experiencia del usuario"
        context = "\n\n".join([
            self.stats(),
            self.health(),
            "Mente cognitiva:\n" + self.mesh.cognitive_map(self, user_id, goal),
            "Autoauditoria cognitiva:\n" + self.mesh.self_audit(self, persist=True),
            "Errores recientes:\n" + self.errors("5"),
            "Memoria reciente:\n" + "\n".join(self.memory.recent(12)),
        ])
        result = self.agent_fast(
            "EVA-EVOLVER",
            "arquitecta de mejora continua del sistema",
            (
                "Analiza el estado real del asistente y propone mejoras aplicables, priorizadas y verificables. "
                "No prometas capacidades que no existen. Enfocate en acciones reales para el entorno PC/Telegram, "
                "sin activar dependencias pesadas ni costos. Prioriza malla cognitiva, doctor, autoreparacion, lenguaje natural, "
                "agentes y verificacion.\n\n"
                f"Objetivo: {goal}"
            ),
            clean_text(context, 7000),
            0.25,
            max_tokens=900,
        )
        self.memory.save("EVA-Evolver", result, user_id, ["evolution", "supervisor"])
        STORE.event("evolution_plan", {"user_id": user_id, "chars": len(result)})
        return "Plan de evolucion guardado en memoria:\n\n" + clean_text(result, SETTINGS.max_answer_chars)

    def reflect(self, prompt: str) -> str:
        context = self.compact_context(prompt, 0, 4000)
        result = self.agent_fast(
            "META",
            "memoria reflexiva y mejora continua",
            f"Reflexiona sobre el sistema y escribe 3 mejoras concretas. Prompt: {prompt}",
            context,
            0.35,
            max_tokens=350,
        )
        STORE.execute("INSERT INTO reflections(ts,content) VALUES(?,?)", [utc_now(), clean_text(result, 4000)])
        return result

    def health(self) -> str:
        errors = STORE.query("SELECT ts,where_name,error FROM errors ORDER BY id DESC LIMIT 5")
        error_summary = self.error_summary(hours=6)
        error_total = int(error_summary["total"])
        last_scan = STORE.get_kv("last_scan", "nunca")
        if last_scan and last_scan != "nunca":
            with contextlib.suppress(Exception):
                last_scan = datetime.fromtimestamp(float(last_scan)).isoformat(timespec="seconds")
        lines = [
            f"{APP_NAME} {APP_VERSION}",
            time_context_text(),
            f"EVA_HOME: {SETTINGS.home}",
            f"Modo: {STORE.get_kv('mode', SETTINGS.mode)}",
            self.ollama.health(),
            f"Remote worker: {SETTINGS.remote_worker_url or 'no configurado'}",
            self.colab_ai.health(),
            self.gemini_api.health(),
            self.groq_api.health(),
            self.openrouter_api.health(),
            "Google Workspace:\n" + clean_text(self.google_workspace.status(live=False), 1600),
            "Mood:\n" + self.confidence.status(),
            (SEMANTIC_MEMORY.status() if SEMANTIC_MEMORY is not None else "Memoria semantica: modulo no cargado."),
            (self.context_compressor.status() if self.context_compressor is not None else "Compresor contexto: no cargado."),
            (self.autonomous_cycle.status() if self.autonomous_cycle is not None else "Ciclo autonomo: no cargado."),
            "Ruflo:\n" + self.ruflo.status(),
            "Echo:\n" + self.echo.status(),
            "Eoolii/Closeli:\n" + self.eoolii.status(live=False),
            "Media:\n" + self.media.health(),
            f"Ultimo escaneo docs: {last_scan}",
            self.error_summary_text(6),
        ]
        if int(error_summary["actionable"]):
            for err in errors[:3]:
                lines.append(f"- {err['ts']} {err['where_name']}: {err['error'][-240:]}")
        return "\n".join(lines)

    def version_status(self) -> str:
        return "\n".join([
            f"{APP_NAME}",
            f"Version cargada: {APP_VERSION}",
            f"Archivo: {Path(__file__).resolve()}",
            f"EVA_HOME: {SETTINGS.home}",
            f"Python: {sys.executable}",
            f"Alexa objetivo: {self.echo._target_label()}; cuerpo={'activo' if self.echo.body_enabled() else 'apagado'}; autonomia={'activa' if self.echo.autonomy_enabled() else 'apagada'}; cookie={'OK' if self.echo._cookie_ready() else 'pendiente'}",
            f"Camara Eoolii: {'OK' if self.eoolii.configured() else 'pendiente'}; device={SETTINGS.eoolii_device_name or SETTINGS.eoolii_device_id}",
            f"Vigilancia camara: {'activa' if self.eoolii.watch_enabled() else 'apagada'}; eventos={'OK' if self.eoolii._events_ready() else 'pendiente'}",
            f"Memoria semantica: {'OK' if SEMANTIC_MEMORY is not None and SETTINGS.semantic_memory else 'fallback'}",
            f"Ruflo: {'OK' if self.ruflo.available() else 'pendiente'}; workspace={SETTINGS.ruflo_workspace}",
        ])

    def time_status(self) -> str:
        now = local_now()
        return "\n".join([
            "Reloj EVA:",
            f"- Fecha local: {now.strftime('%Y-%m-%d')}",
            f"- Hora local: {now.strftime('%H:%M:%S')}",
            f"- Zona horaria: {configured_timezone_name()}",
            f"- UTC: {utc_now()}",
            f"- Alertas camara: cada {SETTINGS.camera_alert_interval_minutes} min, ventana tiempo real {SETTINGS.camera_alert_realtime_minutes} min",
        ])

    def selftest(self) -> str:
        checks = ["Autoprueba EVA Telegram:"]
        try:
            STORE.execute("SELECT 1")
            checks.append("- SQLite: OK")
        except Exception as exc:
            checks.append(f"- SQLite: ERROR {exc}")
        try:
            smoke_user = owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0)
            for sample in ["/panel", "/providers", "/capacidades", "/brain", "/media", "/permisos"]:
                out = self.command(int(smoke_user), sample)
                checks.append(f"- Comando {sample}: {'OK' if out else 'ERROR'}")
        except Exception as exc:
            checks.append(f"- Comandos base: ERROR {exc}")
        checks.append("")
        checks.append(self.abilities_status(live=True))
        errors = STORE.query("SELECT COUNT(*) AS n FROM errors")[0]["n"]
        checks.append(f"\nErrores historicos en DB: {errors}")
        checks.append(self.error_summary_text(6))
        checks.append("Resultado: si ves ERROR o errores accionables recientes, ejecuta /doctor y /repair; si solo hay AVISO o red transitoria, la habilidad existe pero depende de configuracion externa o conexion.")
        return "\n".join(checks)

    def command_audit(self, live: bool = False) -> str:
        try:
            source = Path(__file__).resolve().read_text(encoding="utf-8", errors="ignore")
        except Exception as exc:
            STORE.error("command_audit.read_source", exc)
            source = ""
        source_no_help = re.sub(r"HELP_TEXT\s*=\s*\"\"\".*?\"\"\"\.strip\(\)", "", source, flags=re.DOTALL)
        help_cmds = set(re.findall(r"(?<![\w/])/[A-Za-z][A-Za-z0-9_]*", HELP_TEXT))
        handled = set(re.findall(r"cmd\s*==\s*[\"'](/[^\"'\s]+)[\"']", source_no_help))
        for block in re.findall(r"cmd\s+in\s+\{([^}]+)\}", source_no_help, flags=re.DOTALL):
            handled.update(re.findall(r"[\"'](/[^\"'\s]+)[\"']", block))
        natural_allowed = set()
        allowed_match = re.search(r"allowed\s*=\s*\{(.*?)\}\s*blocked", source_no_help, flags=re.DOTALL)
        if allowed_match:
            natural_allowed.update(re.findall(r"[\"'](/[^\"'\s]+)[\"']", allowed_match.group(1)))
        external_handlers = {"/start", "/whoami", "/claim"}
        risky = {
            "/pc_run", "/python", "/read", "/scan", "/ha_call", "/ha_on", "/ha_off", "/echo",
            "/device_queue", "/aider", "/claw", "/openclaw", "/ruflo", "/swarm", "/hive",
            "/backup", "/cleanup", "/clear_errors", "/pull", "/wifi_connect", "/pc_click", "/pc_type",
            "/agent_sync", "/agent_task", "/agents_task", "/autonomy_boost", "/alexa_mobile",
            "/work", "/action_work", "/work_confirm", "/confirm",
        }
        missing_handlers = sorted(c for c in help_cmds if c not in handled and c not in natural_allowed and c not in external_handlers)
        risky_unprotected = sorted(c for c in risky if c not in self.admin_only_commands)
        stale_admin = sorted(c for c in self.admin_only_commands if c not in handled and c not in natural_allowed)
        live_rows: List[str] = []
        if live:
            smoke_user = int(owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0))
            for sample in ["/version", "/health", "/providers", "/capability_map", "/media", "/security_audit", "/abilities"]:
                try:
                    out = self.command(smoke_user, sample)
                    live_rows.append(f"- {sample}: {'OK' if out else 'ERROR'}")
                except Exception as exc:
                    STORE.error("command_audit.live", f"{sample}: {exc}")
                    live_rows.append(f"- {sample}: ERROR {exc}")
        lines = [
            f"Auditoria de comandos EVA {APP_VERSION}:",
            f"- Comandos documentados en /help: {len(help_cmds)}",
            f"- Comandos con handler directo detectado: {len(handled)}",
            f"- Comandos permitidos por router natural: {len(natural_allowed)}",
            f"- Comandos con handler externo Telegram: {len(external_handlers)}",
            f"- Comandos admin protegidos: {len(self.admin_only_commands)}",
            f"- Comandos sensibles sin proteccion admin: {len(risky_unprotected)}",
            f"- Documentados sin handler directo/router: {len(missing_handlers)}",
            f"- Admin listados sin handler directo/router: {len(stale_admin)}",
            "",
            "Resultado:",
            "- OK: superficie critica protegida." if not risky_unprotected else "- ALERTA: proteger " + ", ".join(risky_unprotected[:18]),
        ]
        if missing_handlers:
            lines.append("- Revisar documentacion/handler: " + ", ".join(missing_handlers[:30]))
        if stale_admin:
            lines.append("- Admin sin handler visible: " + ", ".join(stale_admin[:25]))
        if live_rows:
            lines.append("")
            lines.append("Smoke test seguro:")
            lines.extend(live_rows)
        lines.append("")
        lines.append("No ejecuta acciones peligrosas; solo verifica superficie, protecciones y comandos de lectura.")
        STORE.event("command.audit", {"help": len(help_cmds), "handled": len(handled), "missing": len(missing_handlers), "live": live})
        return clean_text("\n".join(lines), SETTINGS.max_answer_chars)

    def notify_owner(self, text: str) -> bool:
        ids = SETTINGS.owner_user_ids[:]
        oid = owner_id()
        if oid and oid not in ids:
            ids.insert(0, oid)
        if not SETTINGS.telegram_token or not ids:
            return False
        ok = False
        for chat_id in ids[:3]:
            for chunk in split_telegram(text, 3500):
                payload = {"chat_id": int(chat_id), "text": chunk}
                url = f"https://api.telegram.org/bot{SETTINGS.telegram_token}/sendMessage"
                last_error: BaseException | str | None = None
                delivered = False
                for attempt in range(max(1, int(SETTINGS.telegram_notify_retries))):
                    try:
                        if requests is not None:
                            response = requests.post(
                                url,
                                json=payload,
                                timeout=(max(5, int(SETTINGS.telegram_connect_timeout)), max(10, int(SETTINGS.telegram_write_timeout))),
                            )
                            try:
                                data = response.json()
                            except Exception:
                                data = {}
                            status = int(response.status_code)
                        else:
                            status, data = http_post_json(url, payload, timeout=max(10, int(SETTINGS.telegram_write_timeout)))
                        delivered = status == 200 and bool(data.get("ok", False))
                        ok = ok or delivered
                        if delivered:
                            break
                        last_error = f"HTTP {status}: {clean_text(str(data), 500)}"
                    except Exception as exc:
                        last_error = exc
                    if attempt + 1 < max(1, int(SETTINGS.telegram_notify_retries)):
                        time.sleep(1.5 * (attempt + 1))
                if last_error is not None and not delivered:
                    STORE.error("telegram.notify_owner", last_error)
        return ok

    def maybe_proactive_notify(self) -> None:
        if not SETTINGS.proactive_notifications:
            return
        last = float(STORE.get_kv("last_proactive_notify", "0") or "0")
        if time.time() - last < max(60, SETTINGS.proactive_interval_minutes * 60):
            return
        error_summary = self.error_summary(hours=6)
        error_total = int(error_summary["total"])
        recent_errors = int(error_summary["recent"])
        actionable_errors = int(error_summary["actionable_since_start"])
        transient_errors = int(error_summary["transient_since_start"])
        open_tasks = int(STORE.query("SELECT COUNT(*) AS n FROM tasks WHERE status='open'")[0]["n"])
        title = "Briefing proactivo EVA"
        if actionable_errors:
            title += f" - {actionable_errors} errores accionables activos"
        elif transient_errors:
            title += f" - {transient_errors} eventos transitorios de red/limite"
        elif open_tasks:
            title += f" - {open_tasks} tareas abiertas"
        else:
            title += " - sistema estable"
        briefing = self.predictive_briefing(owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0))
        sent = self.notify_owner(f"{title}\n\n{briefing}")
        STORE.set_kv("last_proactive_notify", str(time.time()))
        STORE.event(
            "proactive_notify",
            {
                "sent": sent,
                "errors_historical": error_total,
                "errors_recent": recent_errors,
                "errors_actionable": actionable_errors,
                "errors_transient": transient_errors,
                "open_tasks": open_tasks,
            },
        )

    def maintenance(self) -> None:
        try:
            last = STORE.get_kv("last_scan", "0")
            due = time.time() - float(last or "0") > SETTINGS.auto_scan_minutes * 60
            if due:
                self.docs.scan()
            open_tasks = STORE.query("SELECT COUNT(*) AS n FROM tasks WHERE status='open'")[0]["n"]
            repaired_jobs = self.jobs.repair_stale()
            repaired_workflows = self.action_work.repair_stale(max(600, SETTINGS.request_timeout * 3))
            STORE.event(
                "maintenance",
                {"open_tasks": int(open_tasks), "repaired_jobs": repaired_jobs, "repaired_workflows": repaired_workflows, "mode": STORE.get_kv("mode", SETTINGS.mode)},
            )
            if int(time.time()) % (6 * 60 * 60) < SETTINGS.autonomous_interval_minutes * 60:
                with contextlib.suppress(Exception):
                    self.reflect("mantenimiento automatico")
            with contextlib.suppress(Exception):
                self.maybe_proactive_notify()
            with contextlib.suppress(Exception):
                self.maybe_mesh_sense()
            with contextlib.suppress(Exception):
                self.maybe_cognitive_self_audit()
            with contextlib.suppress(Exception):
                if self.autonomous_cycle is not None:
                    self.autonomous_cycle.run_once(self)
            with contextlib.suppress(Exception):
                self.autonomy_governor.maintenance(self)
            with contextlib.suppress(Exception):
                if SETTINGS.auto_update_check and SETTINGS.update_manifest_url:
                    last_update_check = float(STORE.get_kv("last_update_check", "0") or "0")
                    if time.time() - last_update_check > 24 * 60 * 60:
                        STORE.set_kv("last_update_check", str(time.time()))
                        self.update_check()
            with contextlib.suppress(Exception):
                camera_result = self.eoolii.poll_alerts(notify_fn=self.notify_owner)
                self.maybe_echo_autonomy(camera_result)
            STORE.execute("DELETE FROM events WHERE id NOT IN (SELECT id FROM events ORDER BY id DESC LIMIT 2000)")
        except Exception as exc:
            STORE.error("maintenance", exc)


HELP_TEXT = """
EVA-NEXUS SUPREME TELEGRAM 24/7

Interfaz principal:
/menu o /help - mostrar este panel
/panel - tablero rapido con estado operativo
/version - version real cargada, archivo y puente Echo/Eoolii
/time, /fecha, /hora o /reloj - fecha/hora local y ventana real de alertas
/health, /status o /estado - estado completo del sistema
/stats - metricas de memoria, documentos, trabajos y errores
/config - configuracion segura sin mostrar secretos
/providers, /cloud o /apis - ver cerebros cloud/local y orden de respaldo
/cognitive_tools [objetivo|json] - auditar tool-calls sombra y traducir JSON sin ejecutar
/capacidades o /autonomia - ver ojos, voz, proactividad, defensa y despliegue
/abilities o /habilidades_reales - inventario real de habilidades configuradas
/pruebas o /test_habilidades - prueba viva de comandos, sandbox, Telegram y capacidades
/google_status [live|setup] - estado real de Google Workspace Gmail/Calendar/Drive
/gmail_status [live] / /calendar_status [live] / /drive_status [live] - probar APIs Google si OAuth esta configurado
/brain o /cerebro - ver parametros de razonamiento, memoria y refinamiento
/claw_status - estado de OpenClaw integrado/CLI/Gateway opcional/workspace
/claw_setup - preparar workspace AGENTS/SOUL/TOOLS
/claw objetivo o /openclaw objetivo - ejecutar tarea con OpenClaw integrado en EVA
/ha_status [live] - estado del puente Home Assistant
/ha_setup [start] - preparar archivos y arrancar Home Assistant si Docker/VM runtime existe
/ha_start - alias para intentar arrancar Home Assistant Container
/ha_open_setup - abrir/esperar la UI real de Home Assistant desde Windows
/ha_token_help - pasos exactos para token real de Home Assistant
/ha_entities [filtro] - listar entidades permitidas de Home Assistant
/ha texto natural - enviar orden real a Home Assistant Assist
/ha_state entidad_id - leer estado real de una entidad
/ha_call dominio.servicio {json} - ejecutar servicio Home Assistant
/ha_on entidad_id / /ha_off entidad_id - encender o apagar entidad
/ha_camera [camera.entidad] - capturar snapshot real y enviarlo
/closeli_status - estado de skills Closeli/OpenClaw, token sin exponer y camara
/closeli_setup - instalar/refrescar skills Closeli oficiales en OpenClaw
/closeli_live - obtener live player actualizado de Closeli
/closeli_events pregunta - consultar eventos reales Closeli por AI Gateway
/eoolii_devices - listar camaras Eoolii/Closeli
/eoolii_status - estado online/offline de la camara
/eoolii_live o /camara - obtener live player temporal de la camara
/eoolii_events o /camera_events - consultar eventos reales por AI Gateway
/camera_watch on|off|now - vigilancia proactiva de eventos Eoolii
/semantic_status - estado de memoria semantica y fallback fuzzy
/learning_report - patrones de satisfaccion/frustracion aprendidos
/thread_status [tema] - ver si EVA conserva hilo, resumenes y memoria relevante
/thread_recall tema - recuperar hilo/memoria por significado
/graph entidad - ver relaciones del grafo de conocimiento
/user_model - ver modelo dinamico de Manuel
/projects - ver proyectos activos detectados
/goals - ver objetivos activos detectados
/knowledge_stats - estadisticas de conocimiento/modelo
/echo_status - estado del puente Alexa Body
/echo_auth start|status|diagnose|reset|stop - autorizar Amazon/Alexa con proxy local
/echo_devices - listar dispositivos Alexa detectados
/alexa_mobile - pausar Echo Show y usar Alexa del celular/app como objetivo si Amazon la expone
/echo_target nombre|telefono|auto - elegir con que dispositivo Alexa se comunica EVA
/echo_body on|off|test - hacer que EVA conteste por Echo
/echo_autonomy on|off|test - avisos proactivos por Echo ante eventos reales
/echo_capabilities - ver funciones reales del Echo y limites de camara
/echo_see [camara|pregunta] - usar camaras reales Eoolii/Home Assistant como ojos de EVA
/echo habla|alerta|muestra|volumen|parar|pausa|continua|siguiente|anterior|media - usar Echo Show via HA notify o AlexaPy
/aider_status [live] - estado del agente Aider
/aider objetivo o /code_agent objetivo - ejecutar agente de codigo Aider real
/ruflo_status - estado real de Ruflo CLI/workspace
/ruflo objetivo - crear tarea real en Ruflo
/swarm objetivo - iniciar objetivo real de Ruflo swarm
/hive objetivo - enviar objetivo real a Ruflo hive-mind
/autoridad - ver modo de autoridad de Manuel/admin y confirmaciones
/security - ver protecciones activas del bot
/security_audit - auditoria defensiva local contra secretos, permisos y superficie de comandos
/ethical_audit - alias defensivo de hacking etico autorizado para tus sistemas
/defensa - auditoria de ciberdefensa personal y del bot
/recovery_status - recuperacion, backups, supervisor y persistencia
/update_check - buscar version candidata por manifest y pedir confirmacion antes de actualizar
/mobile_setup - URL/token para usar EVA Mobile en iPhone
/mobile_link - generar link directo de EVA Mobile
/mobile_remote - opciones reales sin costo para usar EVA con datos moviles u otra WiFi
/mobile_sensors - estado de vista, voz, ubicacion y sensores del companion movil
/agent_bridges - estado coordinado OpenClaw, Ruflo, Home Assistant y Aider
/agent_sync - sincronizar contratos, rutas y estado de agentes
/agent_task objetivo - elegir y ejecutar con Aider, Ruflo u OpenClaw segun tarea
/agent_contracts - ver reglas anti-alucinacion de cada puente
/autonomy_boost - activar proactividad segura y modo Alexa celular sin voz automatica
/mind [objetivo] - ver malla cognitiva: objetivo, habilidades, herramientas reales y verificacion
/mind_status [objetivo] - alias de estado mental cognitivo
/self_audit - autoauditoria cognitiva ligera de modelos, PC, memoria, jobs y riesgos
/work objetivo - ejecutar Action Work: plan, rutas reales, evidencia, verificacion y reporte
/work_status [id] - listar o revisar workflows de Action Work
/confirm /comando args - confirmar acciones sensibles desde celular
/confirm id - confirmar un Action Work detenido por riesgo sensible
/work_confirm id - alias especifico para Action Work
/nexus texto - NEXUS 2.0 decide ruta, agentes, confianza, riesgos y comando sugerido
/graph entidad - ver relaciones del grafo de conocimiento EVA
/safety texto - clasificar accion y confirmar si es sensible
/continuity [proyecto] - continuidad del hilo, modelo de Manuel y proyecto
/feedback bueno|malo|1|2|3|4|5 - evaluar la ultima respuesta de EVA
/lessons - ver lecciones aprendidas por feedback
/eva_doctor - diagnostico completo Pioneer sin exponer secretos
/architecture_doctor - diagnostico arquitectura, SQLite, indices y riesgos de escala
/pioneer_mode - activar modo pionero en STORE kv sin tocar claves API
/autonomia_status - estado del Autonomy Governor y oportunidades detectadas
/autonomia_plan objetivo - plan de autonomia sin ejecutar acciones sensibles
/autonomia_run objetivo - ejecutar solo observacion/verificacion segura
/connections, /conexiones o /puentes - estado completo de reloj, puentes, camara y alertas
/camera_diag - diagnostico real de camara, live, eventos, Home Assistant y ultimo ciclo
/orchestrator [objetivo] - elegir automaticamente el puente real correcto para una tarea natural
/capability_map - mapa de intenciones, comandos reales y estado de cada puente
/project_build objetivo - crear proyecto completo con plan, Aider, validacion y reporte
/project_new nombre | tipo | objetivo - crear workspace de proyecto
/project_list - listar proyectos de EVA Project Studio
/project_status nombre - ver estado, archivos y ultimo reporte del proyecto
/project_run nombre - ejecutar punto de entrada o prueba disponible del proyecto
/autostart [install] - ver o instalar arranque automatico de Windows
/redundancia - estado de backups, supervisor y persistencia
/deploy_pack - crear paquete seguro para otro PC/servidor sin secretos
/proactivo - briefing predictivo inmediato
/selftest - prueba rapida local
/doctor - diagnostico profundo de bot, IA, media, memoria y errores
/command_audit [live] - auditar comandos documentados, handlers y protecciones sin acciones peligrosas
/regression_audit - auditar regresion de Ruflo, Aider, OpenClaw, HA, Alexa, camara, PC, modelos, Telegram, jobs y memoria
/briefing_health [horas] - separar errores activos, transitorios e historicos del briefing autonomo
/repair - reparacion segura: jobs, escaneo docs, limpieza y compactacion
/learn [enfoque] - destilar historial en memoria persistente aprendida
/command_center - enlaces y estado del panel local
/supervisor - estado profundo enlazado al Centro de Comando
/evolve [objetivo] - plan de mejora continua guardado en memoria
/errors [n] - ultimos errores registrados
/clear_errors - limpiar errores historicos ya resueltos
/backup - crear y enviar backup ZIP de memoria/documentos/salidas
/cleanup - compactar datos antiguos de forma segura

IA y modelos sin costo por defecto:
/mode economy|balanced|full - cambia profundidad de agentes
/model [modelo_ollama] - ver o cambiar modelo local
/models - listar modelos Ollama instalados
/pull modelo_ollama - descargar modelo con Ollama
/gemini pregunta - usar Gemini API si esta configurada, o Colab AI si existe
/groq pregunta - usar Groq API si esta configurada
/vision ruta_imagen - analizar imagen con Gemini Vision
/speak texto - crear audio WAV con voz local de Windows
/eva_mood - ver confianza/estado operativo de EVA
/eva_reset_mood - reiniciar confianza de EVA

Creacion multimedia local/libre/cloud configurable:
/media - estado de motores de imagen/video
/media_setup - instrucciones para activar motores libres
/media_test - prueba real corta de imagen y video local con archivos enviados
/image prompt - crear imagen con API cloud, Pollinations, Stable Diffusion, Diffusers o procedural
/video prompt - crear video procedural MP4 local y enviarlo

Memoria, documentos y archivos:
/memory texto - guardar memoria manual
/recall tema - buscar memoria
/scan [ruta|all] - indexar documentos dentro de EVA_HOME
/docs tema - buscar documentos indexados
/files [subcarpeta] - listar archivos dentro de EVA_HOME
/save archivo.txt + salto + contenido - guardar salida
/read ruta - leer archivo dentro de EVA_HOME
/deliver ruta - enviar archivo dentro de EVA_HOME
/export - exportar memoria JSONL
/fetch enlace [pregunta] - leer URL y opcionalmente responder con el cerebro activo
/read_url enlace [pregunta] - alias de /fetch

Trabajo avanzado:
/agent objetivo - ejecutar objetivo con agentes internos
/agent_new nombre | rol | instrucciones - crear subagente persistente
/agent_run nombre tarea - ejecutar subagente personalizado
/agent_list - listar subagentes personalizados
/agent_del nombre - eliminar subagente
/agent_stats nombre - estadisticas del subagente
/claw objetivo - ejecutar objetivo con OpenClaw integrado
/report objetivo - crear reporte Markdown y enviarlo como archivo
/research tema - investigacion con memoria, docs y web
/plan objetivo - plan operativo por fases
/audit texto/ruta - auditoria de calidad, riesgos y errores
/summarize texto/ruta - resumen ejecutivo y proximas acciones
/translate idioma + salto + texto - traduccion fiel
/prompt objetivo - crear prompt maestro reutilizable
/daily - briefing diario con prioridades
/jobs - listar trabajos agentic recientes
/daily_digest - generar digest operativo reciente
/memory_compress - compactar memorias antiguas
/memory_stats - estado de memoria vectorial
/rebuild_memory_index [--job] - reconstruir indice de memoria

Operador PC y codigo (solo Manuel/admin):
/pc_status - estado del operador local seguro
/pc_processes - procesos principales de la PC
/screenshot - captura real de pantalla y analisis con Vision si Gemini esta activo
/pc_click x y - click real en coordenadas
/pc_type texto - escribir texto real en la PC
/pc_run comando - ejecutar comando local desde EVA_HOME
/pc_open objetivo - abrir app permitida, URL o archivo dentro de EVA_HOME
/code_tree - ver workspace de codigo
/code_new nombre | python|web - crear proyecto limpio
/code_write ruta + salto + contenido - escribir archivo dentro de code_projects
/code_read ruta - leer codigo dentro de code_projects
/code_run ruta - ejecutar .py/.js/.mjs/.ps1 seguro dentro de code_projects
/code_review ruta - auditoria IA del archivo
/aider objetivo - agente de codigo externo con Ollama/Gemini/Groq segun config

Conectividad Windows (solo Manuel/admin):
/connectivity_status - estado real de WiFi, adaptadores y Bluetooth
/wifi_scan - escanear redes WiFi visibles
/wifi_connect SSID | password - conectar WiFi conocido o crear perfil WPA2
/wifi_disconnect - desconectar WiFi
/wifi_settings - abrir configuracion WiFi de Windows
/bluetooth_devices - listar dispositivos Bluetooth vistos por Windows
/bluetooth_settings - abrir configuracion Bluetooth para emparejar/conectar
/phone_link - abrir Enlace Movil/Phone Link para controlar el celular vinculado
/lan_scan - mapa pasivo de equipos vistos por Windows en la red local

Mesh, aprendizaje y proactividad (solo Manuel/admin):
/mesh_status - ver red adaptativa de nodos/conexiones EVA
/mesh_scan - observar PC, camara, Echo, conectividad, agentes y memoria
/mesh_suggest - ver sugerencias proactivas abiertas
/proactive_sense on|off|now - activar o ejecutar escucha de señales del sistema
/bridge objetivo - usar un puente real: camara, Alexa, WiFi, Bluetooth, Phone Link, PC u hogar
/fractal objetivo - razonar por capas y guardar aprendizaje operativo
/ideas [enfoque] - sugerencias creativas realistas con comandos para probar
/intent_status - ver el router natural de comandos/reflejos

Dispositivos propios por red (solo Manuel/admin):
/device_status - ver agentes remotos registrados
/device_package - crear agente para instalar en otro equipo tuyo
/device_queue device_id + salto + comando - enviar tarea al equipo registrado

Web, codigo, tareas y voz:
/web consulta - buscar en internet
/url enlace - leer pagina
/python codigo - ejecutar sandbox controlado
/task titulo - crear tarea
/tasks - listar tareas
/done id - cerrar tarea
/reflect texto - reflexion de mejora
/skills - listar habilidades guardadas
/skill_add nombre + salto + instrucciones - crear o actualizar habilidad
/use_skill nombre + salto + tarea - ejecutar una habilidad
/voice_setup - preparar voz local opcional
/registro Nombre | YYYY-MM-DD | relacion | notas - crear perfil familiar
/mi_perfil - ver perfil del usuario actual
/permisos - ver permisos segun rol
/linaje - ver carta familiar operativa Ortega Vargas
/familia - admin: listar perfiles
/autorizar user_id | Nombre | fecha | relacion | notas - admin: crear perfil familiar
/promover user_id rol - admin: cambiar rol
/bloquear user_id - admin: bloquear perfil
/whoami - ver tu ID de Telegram
/claim codigo - reclamar propiedad si EVA_CLAIM_CODE esta configurado
/perfil, /expediente, /linaje, /agentes, /reset - identidad, contexto y reinicio conversacional

Atajos naturales:
- "Eva aprende a programar" crea una habilidad sin escribir /skill_add.
- "Recuerda que..." guarda memoria.
- "Prueba tus habilidades/comandos" ejecuta autoprueba real.
- "Que habilidades tienes" muestra inventario real sin secretos.
- "Usa OpenClaw para..." activa OpenClaw integrado con CLI local o modo interno con reporte.
- "Usa Aider/agente de codigo..." ejecuta Aider real sobre el workspace.
- "Apaga luces/estado de camaras/modo noche..." usa Home Assistant si esta configurado.
- "Muestrame la camara de casa" usa Eoolii/Closeli si esta configurado.
- "Echo Show anuncia/muestra..." usa Echo via Home Assistant notify o AlexaPy.
- "Busca en internet..." usa investigacion web.
- "Crea una imagen..." usa el motor multimedia.
- "Habla con voz..." genera audio.
- "Crea un proyecto/app/script..." genera un proyecto real en code_projects.
- "Abre notepad/calculadora/explorer/una URL..." usa el operador PC si eres admin.
- "Busca redes WiFi", "abre Bluetooth", "conecta mi celular" o "abre Phone Link" usa conectividad real de Windows.
- "Activa tu red neuronal/mesh", "haz sugerencias proactivas" o "usa un puente para..." activa observacion adaptativa y rutas reales.
- "Diagnostica/repara el sistema" usa doctor o repair si eres admin.
""".strip()


ENGINE = EvaEngine()


def owner_id() -> Optional[int]:
    raw = STORE.get_kv("owner_user_id")
    if raw:
        with contextlib.suppress(Exception):
            return int(raw)
    if SETTINGS.owner_user_ids:
        return SETTINGS.owner_user_ids[0]
    return None


def is_authorized(user_id: int) -> bool:
    if SETTINGS.public_bot:
        return True
    if user_id in SETTINGS.owner_user_ids:
        return True
    if user_id in SETTINGS.admin_user_ids:
        return True
    if user_id in SETTINGS.allowed_user_ids:
        return True
    oid = owner_id()
    if oid is not None and user_id == oid:
        return True
    role = PROFILES.active_role(user_id)
    return role in {"family", "guest", "admin", "owner"}


def is_admin(user_id: int) -> bool:
    if user_id in SETTINGS.owner_user_ids:
        return True
    if user_id in SETTINGS.admin_user_ids:
        return True
    oid = owner_id()
    if oid is not None and user_id == oid:
        return True
    return PROFILES.active_role(user_id) in {"admin", "owner"}


def maybe_autoclaim(user_id: int) -> bool:
    if user_id in SETTINGS.owner_user_ids:
        STORE.set_kv("owner_user_id", str(user_id))
        PROFILES.upsert(user_id, SETTINGS.owner_name, "", "dueno", "Dueño permanente configurado en EVA_OWNER_TELEGRAM_IDS.", "owner")
        return True
    if SETTINGS.public_bot or SETTINGS.allowed_user_ids or SETTINGS.admin_user_ids or owner_id() is not None:
        return False
    if SETTINGS.first_user_autoclaim:
        STORE.set_kv("owner_user_id", str(user_id))
        STORE.event("owner_claimed", {"user_id": user_id, "mode": "first_user_autoclaim"})
        return True
    return False


def ensure_owner_identity() -> None:
    # En modo PC, si no hay ID de Telegram, usamos 1 como ID por defecto para el dueño
    primary = 1
    if SETTINGS.owner_user_ids:
        primary = SETTINGS.owner_user_ids[0]
    
    if STORE.get_kv("owner_user_id") != str(primary):
        STORE.set_kv("owner_user_id", str(primary))
    PROFILES.upsert(primary, SETTINGS.owner_name, "", "dueno", "Dueño permanente con privilegios admin completos en EVA.", "owner")


class TelegramRateLimiter:
    heavy_commands = {
        "/agent", "/report", "/research", "/image", "/video", "/media_test", "/python", "/pull",
        "/backup", "/scan", "/repair", "/doctor", "/evolve", "/web", "/url",
        "/summarize", "/audit", "/translate", "/prompt", "/deploy_pack", "/autostart", "/proactivo",
        "/claw", "/openclaw", "/aider", "/code_agent", "/ha_call", "/ha_camera", "/echo", "/command_audit",
    }

    def __init__(self):
        self._hits: Dict[Tuple[int, str], List[float]] = {}
        self._lock = threading.Lock()

    def allow(self, user_id: int, text: str = "", heavy: bool = False) -> Tuple[bool, int]:
        cmd = text.strip().split(" ", 1)[0].lower() if text.strip().startswith("/") else ""
        bucket = "heavy" if heavy or cmd in self.heavy_commands else "normal"
        limit = SETTINGS.heavy_rate_limit_per_minute if bucket == "heavy" else SETTINGS.rate_limit_per_minute
        limit = max(1, int(limit))
        now = time.time()
        window = 60.0
        key = (int(user_id), bucket)
        with self._lock:
            hits = [ts for ts in self._hits.get(key, []) if now - ts < window]
            if len(hits) >= limit:
                wait = max(1, int(window - (now - hits[0])))
                self._hits[key] = hits
                return False, wait
            hits.append(now)
            self._hits[key] = hits
            return True, 0


RATE_LIMITER = TelegramRateLimiter()


async def send_text_and_files(message: Any, text: str) -> None:
    file_paths = re.findall(r"\[\[EVA_SEND_FILE:(.*?)\]\]", text or "")
    photo_paths = re.findall(r"\[\[EVA_SEND_PHOTO:(.*?)\]\]", text or "")
    video_paths = re.findall(r"\[\[EVA_SEND_VIDEO:(.*?)\]\]", text or "")
    clean = re.sub(r"\[\[EVA_SEND_(?:FILE|PHOTO|VIDEO):.*?\]\]", "", text or "", flags=re.DOTALL).strip()
    if clean and len(clean) > SETTINGS.telegram_file_threshold_chars:
        try:
            out = SETTINGS.home / "outputs" / f"respuesta_completa_{int(time.time())}.txt"
            out.write_text(clean, encoding="utf-8")
            file_paths.append(str(out))
        except Exception as exc:
            STORE.error("telegram.long_answer_file", exc)
    if clean:
        for chunk in split_telegram(clean):
            await message.reply_text(chunk)
    for raw in photo_paths:
        path = Path(raw.strip()).expanduser()
        if path.exists() and path.is_file() and str(path.resolve()).startswith(str(SETTINGS.home.resolve())):
            try:
                with path.open("rb") as f:
                    await message.reply_photo(photo=f, caption=path.name[:900])
            except Exception as exc:
                STORE.error("telegram.send_photo", exc)
                await message.reply_text(f"No pude enviar imagen: {path.name}")
    for raw in video_paths:
        path = Path(raw.strip()).expanduser()
        if path.exists() and path.is_file() and str(path.resolve()).startswith(str(SETTINGS.home.resolve())):
            try:
                with path.open("rb") as f:
                    await message.reply_video(video=f, caption=path.name[:900])
            except Exception as exc:
                STORE.error("telegram.send_video", exc)
                await message.reply_text(f"No pude enviar video: {path.name}")
    for raw in file_paths:
        path = Path(raw.strip()).expanduser()
        if path.exists() and path.is_file() and str(path.resolve()).startswith(str(SETTINGS.home.resolve())):
            try:
                with path.open("rb") as f:
                    await message.reply_document(document=f, filename=path.name)
            except Exception as exc:
                STORE.error("telegram.send_file", exc)
                await message.reply_text(f"No pude enviar archivo: {path.name}")


async def reply(update: Any, text: str) -> None:
    if not update.message:
        return
    await send_text_and_files(update.message, text)


async def reply_menu(update: Any, text: str) -> None:
    if not update.message:
        return
    try:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        keyboard = [
            [InlineKeyboardButton("Panel", callback_data="cmd:/panel"), InlineKeyboardButton("Salud", callback_data="cmd:/health")],
            [InlineKeyboardButton("Stats", callback_data="cmd:/stats"), InlineKeyboardButton("Modelos", callback_data="cmd:/models")],
            [InlineKeyboardButton("Proveedores", callback_data="cmd:/providers"), InlineKeyboardButton("Seguridad", callback_data="cmd:/security")],
            [InlineKeyboardButton("Habilidades", callback_data="cmd:/abilities"), InlineKeyboardButton("Pruebas", callback_data="cmd:/pruebas")],
            [InlineKeyboardButton("Cerebro", callback_data="cmd:/brain"), InlineKeyboardButton("Autoridad", callback_data="cmd:/autoridad")],
            [InlineKeyboardButton("PC", callback_data="cmd:/pc_status"), InlineKeyboardButton("Dispositivos", callback_data="cmd:/device_status")],
            [InlineKeyboardButton("Media", callback_data="cmd:/media"), InlineKeyboardButton("Gemini", callback_data="cmd:/gemini")],
            [InlineKeyboardButton("Tareas", callback_data="cmd:/tasks"), InlineKeyboardButton("Backup", callback_data="cmd:/backup")],
            [InlineKeyboardButton("Ayuda", callback_data="cmd:/help")],
        ]
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        await reply(update, text)


async def on_callback(update: Any, context: Any) -> None:
    query = update.callback_query
    if not query:
        return
    user = update.effective_user
    await query.answer()
    maybe_autoclaim(user.id)
    if not is_authorized(user.id):
        await query.message.reply_text("No autorizado. Envia /whoami y configura TELEGRAM_ALLOWED_USER_IDS.")
        return
    data = str(query.data or "")
    if not data.startswith("cmd:"):
        await query.message.reply_text("Accion no reconocida.")
        return
    cmd = data[4:]
    answer = await asyncio.to_thread(ENGINE.answer, user.id, cmd)
    await send_text_and_files(query.message, answer)


async def whoami(update: Any, context: Any) -> None:
    user = update.effective_user
    await reply(update, f"Tu Telegram user_id es: {user.id}")


async def start(update: Any, context: Any) -> None:
    user = update.effective_user
    claimed = maybe_autoclaim(user.id)
    msg = f"EVA-NEXUS online.\nVersion cargada: {APP_VERSION}"
    if claimed:
        msg += "\nEste usuario quedo registrado como dueno inicial."
    if not is_authorized(user.id):
        msg += (
            "\n\nPara usar EVA como familia, registrate asi:\n"
            "/registro Nombre completo | YYYY-MM-DD | relacion | notas utiles\n\n"
            "Manuel conserva el acceso admin completo."
        )
        await reply(update, msg)
        return
    msg += "\n\n" + HELP_TEXT
    await reply(update, msg)


async def claim(update: Any, context: Any) -> None:
    user = update.effective_user
    code = " ".join(context.args or []).strip()
    if not SETTINGS.claim_code:
        await reply(update, "EVA_CLAIM_CODE no esta configurado. Usa TELEGRAM_ALLOWED_USER_IDS o activa autoclaim.")
        return
    if code != SETTINGS.claim_code:
        await reply(update, "Codigo incorrecto.")
        return
    STORE.set_kv("owner_user_id", str(user.id))
    await reply(update, "Dueno registrado.")


async def on_text(update: Any, context: Any) -> None:
    user = update.effective_user
    message = update.message.text if update.message else ""
    if message.startswith("/whoami"):
        await whoami(update, context)
        return
    if message.startswith("/claim"):
        await claim(update, context)
        return
    if message.startswith("/registro") or message.startswith("/register"):
        answer = await asyncio.to_thread(ENGINE.answer, user.id, message)
        await reply(update, answer)
        return
    maybe_autoclaim(user.id)
    if not is_authorized(user.id):
        await reply(update, "No autorizado. Envia /whoami y configura TELEGRAM_ALLOWED_USER_IDS.")
        return
    allowed, wait = RATE_LIMITER.allow(user.id, message)
    if not allowed:
        await reply(update, f"Ritmo protegido: espera {wait}s antes de enviar mas tareas.")
        return
    if not SETTINGS.telegram_silent_typing:
        with contextlib.suppress(Exception):
            await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    answer = await asyncio.to_thread(ENGINE.answer, user.id, message)
    await reply(update, answer)


async def on_voice(update: Any, context: Any) -> None:
    user = update.effective_user
    maybe_autoclaim(user.id)
    if not is_authorized(user.id):
        await reply(update, "No autorizado. Envia /whoami y configura TELEGRAM_ALLOWED_USER_IDS.")
        return
    allowed, wait = RATE_LIMITER.allow(user.id, "/voice", heavy=True)
    if not allowed:
        await reply(update, f"Ritmo protegido: espera {wait}s antes de enviar mas audio.")
        return
    if not update.message or not update.message.voice:
        return
    try:
        file_id = update.message.voice.file_id
        tg_file = await context.bot.get_file(file_id)
        target = SETTINGS.home / "uploads" / f"voice_{user.id}_{int(time.time())}.ogg"
        await tg_file.download_to_drive(str(target))
        await reply(update, "Voz recibida. Transcribiendo con el mejor motor disponible...")
        transcript = await asyncio.to_thread(ENGINE.transcribe_voice, target)
        if transcript.startswith("No pude") or transcript.startswith("Voz aun no"):
            await reply(update, transcript)
            return
        ENGINE.memory.save_message(user.id, "user", f"[voz] {transcript}")
        await reply(update, f"Transcripcion:\n{transcript[:1200]}\n\nProcesando respuesta...")
        answer = await asyncio.to_thread(ENGINE.answer, user.id, transcript)
        await reply(update, answer)
    except Exception as exc:
        STORE.error("telegram.voice", exc)
        await reply(update, "No pude procesar el audio. Error registrado para reparacion.")


async def on_document(update: Any, context: Any) -> None:
    user = update.effective_user
    maybe_autoclaim(user.id)
    if not is_authorized(user.id):
        await reply(update, "No autorizado. Envia /whoami y configura TELEGRAM_ALLOWED_USER_IDS.")
        return
    allowed, wait = RATE_LIMITER.allow(user.id, "/document", heavy=True)
    if not allowed:
        await reply(update, f"Ritmo protegido: espera {wait}s antes de enviar mas archivos.")
        return
    if not update.message or not update.message.document:
        return
    doc = update.message.document
    try:
        if getattr(doc, "file_size", None) and doc.file_size > SETTINGS.max_upload_mb * 1024 * 1024:
            await reply(update, f"Archivo demasiado grande para procesamiento seguro: maximo {SETTINGS.max_upload_mb} MB.")
            return
        original = doc.file_name or f"documento_{int(time.time())}"
        safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", original)[:160]
        tg_file = await context.bot.get_file(doc.file_id)
        upload_path = SETTINGS.home / "uploads" / safe
        await tg_file.download_to_drive(str(upload_path))
        msg = f"Archivo recibido: {safe}\nGuardado en: {upload_path}"
        if upload_path.suffix.lower() in Documents.valid_ext:
            target = SETTINGS.home / "docs" / safe
            shutil.copy2(upload_path, target)
            scan = await asyncio.to_thread(ENGINE.docs.scan, SETTINGS.home / "docs")
            msg += f"\nIndexado en documentos.\n{scan}"
            ENGINE.memory.save("Documento", f"Archivo recibido por Telegram: {target}", user.id, ["telegram", "document"])
            caption = clean_text(update.message.caption or "")
            if caption:
                msg += "\n\nProcesando instruccion del caption..."
                await reply(update, msg)
                answer = await asyncio.to_thread(ENGINE.answer, user.id, f"{caption}\n\nArchivo adjunto: {target}")
                await reply(update, answer)
                return
        else:
            msg += "\nTipo guardado pero no indexado automaticamente."
        await reply(update, msg)
    except Exception as exc:
        STORE.error("telegram.document", exc)
        await reply(update, "No pude procesar el archivo. Error registrado.")


async def on_photo(update: Any, context: Any) -> None:
    user = update.effective_user
    maybe_autoclaim(user.id)
    if not is_authorized(user.id):
        await reply(update, "No autorizado. Envia /whoami y configura TELEGRAM_ALLOWED_USER_IDS.")
        return
    allowed, wait = RATE_LIMITER.allow(user.id, "/photo", heavy=True)
    if not allowed:
        await reply(update, f"Ritmo protegido: espera {wait}s antes de enviar mas imagenes.")
        return
    if not update.message or not update.message.photo:
        return
    try:
        photo = update.message.photo[-1]
        tg_file = await context.bot.get_file(photo.file_id)
        target = SETTINGS.home / "uploads" / f"photo_{user.id}_{int(time.time())}.jpg"
        await tg_file.download_to_drive(str(target))
        caption = clean_text(update.message.caption or "")
        ENGINE.memory.save("Imagen", f"Foto recibida por Telegram: {target}. Caption: {caption}", user.id, ["telegram", "image"])
        msg = f"Imagen guardada: {target.name}\nRuta: {target}"
        vision = await asyncio.to_thread(ENGINE.describe_image, target, caption or "Describe esta imagen para el usuario.", user.id)
        msg += "\n\nVision EVA:\n" + vision[:1800]
        if caption:
            answer = await asyncio.to_thread(ENGINE.answer, user.id, f"{caption}\n\nImagen guardada para referencia: {target}\n\nVision:\n{vision}")
            msg += "\n\n" + answer
        else:
            msg += "\n\nAgrega un caption si quieres que la use dentro de una tarea."
        await reply(update, msg)
    except Exception as exc:
        STORE.error("telegram.photo", exc)
        await reply(update, "No pude procesar la imagen. Error registrado.")


async def on_error(update: object, context: Any) -> None:
    err = getattr(context, "error", None)
    if err is None:
        return
    err_text = "".join(traceback.format_exception(type(err), err, getattr(err, "__traceback__", None)))
    if ENGINE._is_transient_error("telegram", err_text):
        STORE.event("telegram.transient_error", {"type": type(err).__name__, "message": clean_text(str(err), 300)})
        LOG.warning("Telegram transitorio: %s", clean_text(str(err) or type(err).__name__, 300))
        return
    STORE.error("telegram", err)


class MaintenanceThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.stop_event = threading.Event()

    def run(self) -> None:
        while not self.stop_event.is_set():
            ENGINE.maintenance()
            self.stop_event.wait(max(60, SETTINGS.autonomous_interval_minutes * 60))


class HealthHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-EVA-Web-Token, X-EVA-Device-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        with contextlib.suppress(BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.wfile.write(body)

    def _send_html(self, status: int, html_body: str) -> None:
        body = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Permissions-Policy", "camera=(self), microphone=(self), geolocation=(self)")
        self.end_headers()
        with contextlib.suppress(BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.wfile.write(body)

    def _send_text(self, status: int, text: str, content_type: str = "text/plain; charset=utf-8") -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        with contextlib.suppress(BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.wfile.write(body)

    def _pc_payload(self) -> Dict[str, Any]:
        try:
            home_runtime = ENGINE.home.runtime_status()
        except Exception:
            home_runtime = {}
        return {
            "app": "EVA-NEXUS PC Web",
            "pc_version": "31.0-pc-project-studio",
            "telegram_version": APP_VERSION,
            "mode": STORE.get_kv("mode", SETTINGS.mode),
            "time_local": local_now_text(),
            "time_utc": utc_now(),
            "home": str(SETTINGS.home),
            "home_assistant": {
                "configured": ENGINE.home.configured(),
                "url": SETTINGS.home_assistant_url,
                "ui_open": bool(home_runtime.get("ui_open")),
                "docker": bool(home_runtime.get("docker")),
                "token": bool(SETTINGS.home_assistant_token),
                "setup_dir": home_runtime.get("setup_dir"),
            },
            "camera": {
                "configured": ENGINE.eoolii.configured(),
                "device": SETTINGS.eoolii_device_name or SETTINGS.eoolii_device_id,
                "watch": ENGINE.eoolii.watch_enabled(),
            },
            "echo": {
                "alexapy": ENGINE.echo.alexapy_available(),
                "configured": ENGINE.echo.alexa_configured(),
                "cookie": ENGINE.echo._cookie_ready(),
                "body": ENGINE.echo.body_enabled(),
                "autonomy": ENGINE.echo.autonomy_enabled(),
            },
            "mesh": {
                "enabled": SETTINGS.mesh_enabled,
                "proactive": STORE.get_kv("proactive_sense_enabled", "true" if SETTINGS.mesh_enabled else "false"),
            },
            "orchestrator": {
                "active": True,
                "routes": ["camera", "home_assistant", "echo", "aider", "ruflo", "openclaw", "connectivity", "research", "status"],
            },
        }

    def _pc_html(self) -> str:
        payload = self._pc_payload()
        def esc_attr(value: str) -> str:
            return xml_escape(str(value), {'"': "&quot;", "'": "&#39;"})

        status_items = [
            ("PC", payload["pc_version"], "ok"),
            ("Telegram", payload["telegram_version"], "ok"),
            ("Hora", payload["time_local"], "ok"),
            ("Modo", payload["mode"], "ok"),
            ("Home Assistant", f"ui={'abierta' if payload['home_assistant']['ui_open'] else 'cerrada'} | token={'OK' if payload['home_assistant']['token'] else 'falta'} | docker={'OK' if payload['home_assistant']['docker'] else 'no'}", "ok" if payload["home_assistant"]["configured"] else "warn"),
            ("Camara", f"{'OK' if payload['camera']['configured'] else 'pendiente'} | {payload['camera']['device']} | watch={'on' if payload['camera']['watch'] else 'off'}", "ok" if payload["camera"]["configured"] else "warn"),
            ("Echo", f"AlexaPy={'OK' if payload['echo']['alexapy'] else 'no'} | cookie={'OK' if payload['echo']['cookie'] else 'pendiente'} | cuerpo={'on' if payload['echo']['body'] else 'off'} | autonomia={'on' if payload['echo']['autonomy'] else 'off'}", "ok" if payload["echo"]["alexapy"] or payload["echo"]["configured"] else "warn"),
            ("Orquestador", "activo | rutas reales: camara, hogar, echo, aider, ruflo, claw, red", "ok"),
            ("Mesh", f"{'activo' if payload['mesh']['enabled'] else 'apagado'} | proactivo={payload['mesh']['proactive']}", "ok" if payload["mesh"]["enabled"] else "warn"),
        ]
        status_html = "".join(
            f"<section class='status {state}'><span>{xml_escape(title)}</span><strong>{xml_escape(str(value))}</strong></section>"
            for title, value, state in status_items
        )
        quick_groups = [
            ("Centro", ["/version", "/time", "/health", "/orchestrator", "/capability_map", "/connections", "/providers", "/doctor"]),
            ("Hogar", ["/ha_status live", "/ha_entities", "/ha_token_help", "/eoolii_status", "/camera_diag", "/camera_watch now", "/echo_status", "/echo_capabilities"]),
            ("Dispositivos", ["/mobile_link", "/mobile_sensors", "/connectivity_status", "/wifi_scan", "/bluetooth_devices", "/phone_link", "/mesh_scan"]),
        ]
        quick_html = ""
        for group, commands in quick_groups:
            quick_html += f"<div class='rail-title'>{xml_escape(group)}</div>"
            quick_html += "".join(f"<button type='button' class='tool' data-command='{esc_attr(cmd)}'>{xml_escape(cmd)}</button>" for cmd in commands)
        suggestions = [
            "usa tus habilidades para revisar el estado de EVA y sus puentes reales",
            "revisa la camara y dime si hay alguien en la entrada",
            "dame el estado de Home Assistant y entidades disponibles",
            "prepara un plan para mejorar el proyecto sin romper lo que funciona",
            "genera el link movil para usar EVA desde mi iPhone",
            "revisa que Aider, Ruflo, OpenClaw y Echo esten conectados",
        ]
        suggestion_html = "".join(
            f"<button type='button' class='suggestion' data-command='{esc_attr(text)}'>{xml_escape(text)}</button>"
            for text in suggestions
        )
        boot_json = json.dumps(payload, ensure_ascii=False)
        return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>EVA-NEXUS PC Web</title>
  <style>
    :root {{ color-scheme: dark; font-family: Segoe UI, system-ui, -apple-system, sans-serif; background:#0f1215; }}
    * {{ box-sizing:border-box; }}
    html, body {{ height:100%; }}
    body {{ margin:0; background:#0f1215; color:#edf3f6; overflow:hidden; }}
    button, textarea {{ font:inherit; }}
    .app {{ height:100vh; display:grid; grid-template-columns:292px minmax(0,1fr) 316px; }}
    aside, .right {{ min-height:0; overflow:auto; padding:14px; border-color:#28333c; }}
    aside {{ background:#11171d; border-right:1px solid #28333c; }}
    .right {{ background:#121820; border-left:1px solid #28333c; }}
    .brand {{ display:flex; align-items:center; gap:10px; margin-bottom:14px; }}
    .mark {{ width:34px; height:34px; border-radius:8px; background:#2f6b52; display:grid; place-items:center; font-weight:800; }}
    h1 {{ margin:0; font-size:18px; letter-spacing:0; }}
    .sub {{ margin-top:2px; color:#98a8b3; font-size:12px; line-height:1.3; overflow-wrap:anywhere; }}
    .rail-title {{ color:#8fa0aa; font-size:12px; margin:16px 0 7px; text-transform:uppercase; }}
    .tool, .suggestion, .send, .ghost {{ width:100%; border:1px solid #334550; border-radius:7px; color:#edf3f6; background:#19242c; padding:9px 10px; text-align:left; cursor:pointer; min-height:38px; }}
    .tool:hover, .suggestion:hover, .send:hover, .ghost:hover {{ background:#22323d; border-color:#4c6573; }}
    .new-chat {{ margin:10px 0 4px; background:#20382f; border-color:#3e6c59; }}
    .main {{ min-width:0; min-height:0; display:grid; grid-template-rows:auto 1fr auto; background:#0f1215; }}
    header {{ height:58px; display:flex; align-items:center; justify-content:space-between; gap:12px; padding:0 18px; border-bottom:1px solid #28333c; }}
    .statusline {{ color:#9eacb5; font-size:13px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
    .header-actions {{ display:flex; gap:8px; }}
    .header-actions button {{ border:1px solid #31424d; background:#151e25; color:#edf3f6; border-radius:7px; padding:7px 10px; cursor:pointer; }}
    #log {{ min-height:0; overflow:auto; padding:24px clamp(18px,4vw,64px); display:flex; flex-direction:column; gap:18px; }}
    .welcome {{ max-width:850px; margin:0 auto; width:100%; padding-top:24px; }}
    .welcome h2 {{ font-size:24px; margin:0 0 8px; letter-spacing:0; }}
    .welcome p {{ margin:0 0 16px; color:#a9b5bc; line-height:1.45; }}
    .suggestions {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }}
    .message {{ width:100%; max-width:900px; margin:0 auto; display:grid; grid-template-columns:38px minmax(0,1fr); gap:12px; }}
    .avatar {{ width:34px; height:34px; border-radius:8px; display:grid; place-items:center; font-weight:700; background:#1d2932; color:#b9c7ce; }}
    .message.user .avatar {{ background:#173d50; color:#93d8ff; }}
    .message.eva .avatar {{ background:#1f3b31; color:#a8e7c2; }}
    .bubble {{ white-space:pre-wrap; overflow-wrap:anywhere; line-height:1.52; padding-top:5px; }}
    .composer {{ padding:14px clamp(18px,4vw,64px) 18px; border-top:1px solid #28333c; background:#0f1215; }}
    form {{ max-width:900px; margin:0 auto; display:grid; grid-template-columns:minmax(0,1fr) 104px; gap:10px; align-items:end; }}
    textarea {{ min-height:58px; max-height:26vh; resize:vertical; background:#151d24; color:#edf3f6; border:1px solid #3a4b55; border-radius:8px; padding:12px; outline:none; }}
    textarea:focus {{ border-color:#5d8a76; }}
    .send {{ text-align:center; background:#275844; border-color:#3d7b61; height:58px; }}
    .hint {{ max-width:900px; margin:8px auto 0; color:#8797a2; font-size:12px; }}
    .status-grid {{ display:grid; gap:8px; }}
    .status {{ background:#151d24; border:1px solid #2d3c46; border-left:3px solid #647885; border-radius:7px; padding:10px; }}
    .status.ok {{ border-left-color:#5bbb8a; }}
    .status.warn {{ border-left-color:#d6a451; }}
    .status span {{ display:block; color:#9cadb7; font-size:12px; margin-bottom:4px; }}
    .status strong {{ display:block; font-size:13px; line-height:1.35; word-break:break-word; }}
    .right-note {{ color:#a7b4bc; font-size:13px; line-height:1.45; margin:0 0 12px; }}
    @media (max-width:1120px) {{ .app {{ grid-template-columns:260px minmax(0,1fr); }} .right {{ display:none; }} }}
    @media (max-width:780px) {{ body {{ overflow:auto; }} .app {{ height:auto; min-height:100vh; display:block; }} aside {{ max-height:34vh; border-right:0; border-bottom:1px solid #28333c; }} .main {{ min-height:78vh; }} header {{ position:sticky; top:0; background:#0f1215; z-index:2; }} #log {{ min-height:52vh; }} .suggestions {{ grid-template-columns:1fr; }} form {{ grid-template-columns:1fr; }} .send {{ height:44px; }} }}
  </style>
</head>
<body>
  <div class="app">
    <aside>
      <div class="brand"><div class="mark">E</div><div><h1>EVA PC</h1><div class="sub">{xml_escape(APP_VERSION)}</div></div></div>
      <button type="button" class="tool new-chat" id="newChat">Nuevo chat</button>
      {quick_html}
    </aside>
    <div class="main">
      <header>
        <div class="statusline" id="statusline">Orquestador activo: lenguaje natural -> herramienta real</div>
        <div class="header-actions">
          <button type="button" id="refresh">Estado</button>
          <button type="button" id="copyLast">Copiar</button>
        </div>
      </header>
      <div id="log">
        <div class="welcome" id="welcome">
          <h2>EVA-NEXUS PC</h2>
          <p>Interfaz local estilo chat, conectada al nucleo real de EVA Telegram. Puedes pedirlo natural: EVA decide la ruta real y conserva tu texto como objetivo.</p>
          <div class="suggestions">{suggestion_html}</div>
        </div>
      </div>
      <div class="composer">
        <form id="form"><textarea id="input" placeholder="Escribe una orden natural o un comando EVA..."></textarea><button class="send" type="submit">Enviar</button></form>
        <div class="hint">Enter envia. Shift+Enter agrega linea. Las acciones de riesgo siguen pidiendo confirmacion.</div>
      </div>
    </div>
    <div class="right">
      <div class="rail-title">Estado vivo</div>
      <p class="right-note">Datos reales del proceso cargado. No muestra secretos.</p>
      <div class="status-grid" id="statusGrid">{status_html}</div>
      <div class="rail-title">Mapa rapido</div>
      <button type="button" class="tool" data-command="/capability_map">Ver mapa de capacidades</button>
      <button type="button" class="tool" data-command="/orchestrator">Ver orquestador</button>
    </div>
  </div>
  <script>
    const BOOT = {boot_json};
    const log = document.getElementById('log');
    const input = document.getElementById('input');
    const statusline = document.getElementById('statusline');
    let lastAnswer = '';
    function add(cls, text, who) {{
      const welcome = document.getElementById('welcome');
      if (welcome) welcome.remove();
      const div = document.createElement('div');
      div.className = 'message ' + cls;
      const avatar = document.createElement('div');
      avatar.className = 'avatar';
      avatar.textContent = who || (cls === 'user' ? 'M' : 'E');
      const bubble = document.createElement('div');
      bubble.className = 'bubble';
      bubble.textContent = text;
      div.appendChild(avatar);
      div.appendChild(bubble);
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
      return bubble;
    }}
    async function send(text) {{
      if (!text.trim()) return;
      add('user', text, 'M');
      input.value = '';
      input.style.height = '';
      const pending = add('eva', 'EVA esta trabajando...', 'E');
      statusline.textContent = 'EVA ejecutando ruta real...';
      try {{
        const res = await fetch('/pc/chat', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{text}}) }});
        const data = await res.json();
        lastAnswer = data.answer || data.error || 'Sin respuesta.';
        pending.textContent = lastAnswer;
        statusline.textContent = data.ok === false ? 'Error en EVA' : 'Listo';
      }} catch (err) {{
        lastAnswer = 'Error: ' + err;
        pending.textContent = lastAnswer;
        statusline.textContent = 'No pude conectar con EVA';
      }}
      refreshStatus(false);
    }}
    async function refreshStatus(showLine) {{
      try {{
        const res = await fetch('/pc/status');
        const data = await res.json();
        if (showLine) statusline.textContent = 'PC ' + data.pc_version + ' | Telegram ' + data.telegram_version + ' | ' + data.time_local + ' | modo ' + data.mode;
      }} catch (err) {{
        if (showLine) statusline.textContent = 'Estado no disponible: ' + err;
      }}
    }}
    document.getElementById('form').addEventListener('submit', e => {{ e.preventDefault(); send(input.value); }});
    input.addEventListener('keydown', e => {{
      if (e.key === 'Enter' && !e.shiftKey) {{
        e.preventDefault();
        send(input.value);
      }}
    }});
    input.addEventListener('input', () => {{
      input.style.height = 'auto';
      input.style.height = Math.min(input.scrollHeight, window.innerHeight * 0.26) + 'px';
    }});
    document.querySelectorAll('button[data-command]').forEach(btn => btn.addEventListener('click', () => send(btn.dataset.command)));
    document.getElementById('refresh').addEventListener('click', () => refreshStatus(true));
    document.getElementById('copyLast').addEventListener('click', async () => {{
      if (!lastAnswer) return;
      try {{ await navigator.clipboard.writeText(lastAnswer); statusline.textContent = 'Ultima respuesta copiada'; }} catch (err) {{ statusline.textContent = 'No pude copiar: ' + err; }}
    }});
    document.getElementById('newChat').addEventListener('click', () => {{
      log.innerHTML = "<div class='welcome' id='welcome'><h2>EVA-NEXUS PC</h2><p>Nuevo chat local. El hilo persistente sigue en la memoria de EVA.</p><div class='suggestions'>{suggestion_html}</div></div>";
      document.querySelectorAll('button[data-command]').forEach(btn => btn.addEventListener('click', () => send(btn.dataset.command)));
      statusline.textContent = 'Nuevo chat visible; memoria persistente intacta';
    }});
    statusline.textContent = 'PC ' + BOOT.pc_version + ' | Telegram ' + BOOT.telegram_version + ' | ' + BOOT.time_local + ' | modo ' + BOOT.mode;
  </script>
</body>
</html>"""

    def _device_authorized(self) -> bool:
        token = self.headers.get("X-EVA-Device-Token", "")
        return SETTINGS.device_control_enabled and ENGINE.devices._secret_ok(token)

    def _read_json_body(self, max_bytes: Optional[int] = None) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        cap = int(max_bytes or (1024 * 256))
        if length > cap:
            raise ValueError(f"payload demasiado grande ({length} bytes, max {cap})")
        raw = self.rfile.read(min(length, cap)) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8", errors="ignore") or "{}")
        except Exception:
            return {}

    def _decode_mobile_blob(self, raw: str) -> Tuple[str, bytes]:
        raw = str(raw or "").strip()
        mime = "application/octet-stream"
        payload = raw
        if raw.startswith("data:") and "," in raw:
            header, payload = raw.split(",", 1)
            mime = header[5:].split(";", 1)[0] or mime
        blob = base64.b64decode(payload.encode("ascii", errors="ignore"), validate=False)
        max_bytes = max(1, SETTINGS.mobile_upload_max_mb) * 1024 * 1024
        if len(blob) > max_bytes:
            raise ValueError(f"archivo movil excede {SETTINGS.mobile_upload_max_mb} MB")
        return mime, blob

    def _mobile_owner_id(self) -> int:
        return int(owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0) or 0)

    def _handle_mobile_event(self, data: Dict[str, Any]) -> Dict[str, Any]:
        user_id = self._mobile_owner_id()
        if not user_id:
            return {"ok": False, "error": "owner no configurado"}
        event_type = normalize_for_search(str(data.get("type") or data.get("kind") or "")).replace(" ", "_")
        device = clean_text(str(data.get("device") or data.get("device_name") or self.headers.get("User-Agent", "iPhone")), 180)
        upload_dir = SETTINGS.home / "uploads" / "mobile"
        upload_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        if event_type in {"location", "ubicacion", "gps"}:
            coords = {
                "lat": data.get("lat"),
                "lon": data.get("lon"),
                "accuracy": data.get("accuracy"),
                "altitude": data.get("altitude"),
                "speed": data.get("speed"),
                "heading": data.get("heading"),
                "device": device,
            }
            STORE.event("mobile.location", coords)
            STORE.set_kv("mobile.last_location", json.dumps(coords, ensure_ascii=False))
            ENGINE.memory.save("EVA-Mobile", f"Ubicacion autorizada del telefono: {json.dumps(coords, ensure_ascii=False)}", user_id, ["mobile", "location"])
            return {"ok": True, "answer": "Ubicacion recibida y guardada como sensor autorizado de EVA.", "event": coords}

        if event_type in {"orientation", "orientacion", "motion", "sensor"}:
            sensor = {
                "alpha": data.get("alpha"),
                "beta": data.get("beta"),
                "gamma": data.get("gamma"),
                "absolute": data.get("absolute"),
                "device": device,
            }
            STORE.event("mobile.orientation", sensor)
            STORE.set_kv("mobile.last_orientation", json.dumps(sensor, ensure_ascii=False))
            return {"ok": True, "answer": "Orientacion del telefono recibida como sensor autorizado.", "event": sensor}

        if event_type in {"camera_snapshot", "snapshot", "camera", "camara", "vision"}:
            mime, blob = self._decode_mobile_blob(str(data.get("image") or data.get("data") or ""))
            ext = ".jpg"
            if "png" in mime:
                ext = ".png"
            elif "webp" in mime:
                ext = ".webp"
            path = upload_dir / f"iphone_camera_{stamp}{ext}"
            path.write_bytes(blob)
            prompt = clean_text(str(data.get("prompt") or "Analiza esta captura del telefono de Manuel. Describe personas, objetos, texto visible y riesgos sin inventar."), 1200)
            analysis = ENGINE.describe_image(path, prompt, user_id)
            STORE.event("mobile.camera_snapshot", {"path": str(path), "mime": mime, "bytes": len(blob), "device": device})
            return {"ok": True, "answer": f"Vista movil recibida:\n{analysis}", "file": str(path)}

        if event_type in {"audio_note", "audio", "voice", "voz"}:
            mime, blob = self._decode_mobile_blob(str(data.get("audio") or data.get("data") or ""))
            ext = ".webm"
            if "mp4" in mime or "m4a" in mime:
                ext = ".m4a"
            elif "wav" in mime:
                ext = ".wav"
            path = upload_dir / f"iphone_audio_{stamp}{ext}"
            path.write_bytes(blob)
            transcript = ENGINE.transcribe_voice(path)
            answer = transcript
            if transcript and not transcript.lower().startswith("no pude"):
                answer = ENGINE.answer(user_id, transcript)
            STORE.event("mobile.audio_note", {"path": str(path), "mime": mime, "bytes": len(blob), "device": device, "transcript": clean_text(transcript, 600)})
            return {"ok": True, "answer": clean_text(f"Audio recibido.\nTranscripcion: {transcript}\n\nEVA:\n{answer}", SETTINGS.max_answer_chars), "file": str(path)}

        STORE.event("mobile.event", {"type": event_type or "unknown", "device": device, "keys": sorted(data.keys())[:20]})
        return {"ok": True, "answer": f"Evento movil recibido: {event_type or 'unknown'}."}

    def _pc_web_authorized(self, parsed: Any) -> bool:
        client_ip = str(self.client_address[0] if self.client_address else "")
        if client_ip in {"127.0.0.1", "::1", "localhost"}:
            return True
        expected = get_pc_web_token()
        query_token = parse_qs(parsed.query or "").get("token", [""])[0]
        supplied = self.headers.get("X-EVA-Web-Token", "") or query_token
        return bool(expected and supplied and hmac.compare_digest(str(expected), str(supplied)))

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/pc":
            self._send_html(200, self._pc_html())
            return
        if path in {"/mobile", "/mobile/"}:
            mobile_path = Path(__file__).resolve().parent.parent / "EVA_NEXUS_MOBILE_IOS" / "index.html"
            if mobile_path.exists():
                self._send_html(200, mobile_path.read_text(encoding="utf-8"))
            else:
                self._send_html(404, "<h1>EVA Mobile no encontrado</h1>")
            return
        if path == "/mobile/manifest.webmanifest":
            manifest_path = Path(__file__).resolve().parent.parent / "EVA_NEXUS_MOBILE_IOS" / "manifest.webmanifest"
            self._send_text(200, manifest_path.read_text(encoding="utf-8") if manifest_path.exists() else "{}", "application/manifest+json; charset=utf-8")
            return
        if path == "/mobile/service-worker.js":
            sw_path = Path(__file__).resolve().parent.parent / "EVA_NEXUS_MOBILE_IOS" / "service-worker.js"
            self._send_text(200, sw_path.read_text(encoding="utf-8") if sw_path.exists() else "", "application/javascript; charset=utf-8")
            return
        if path == "/pc/status":
            self._send_json(200, self._pc_payload())
            return
        if path == "/device/poll":
            if not self._device_authorized():
                self._send_json(401, {"ok": False, "error": "device unauthorized"})
                return
            qs = parse_qs(parsed.query)
            device_id = clean_text((qs.get("device") or qs.get("device_id") or [""])[0], 120)
            name = clean_text((qs.get("name") or [device_id])[0], 120)
            capabilities = clean_text((qs.get("cap") or qs.get("capabilities") or ["remote-agent"])[0], 1000)
            if not device_id:
                self._send_json(400, {"ok": False, "error": "missing device id"})
                return
            try:
                ENGINE.devices.heartbeat(device_id, name or device_id, capabilities)
                self._send_json(200, ENGINE.devices.poll(device_id))
            except Exception as exc:
                STORE.error("device.poll", exc)
                self._send_json(500, {"ok": False, "error": "device poll failed"})
            return
        if path not in {"/", "/health"}:
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        payload = {
            "ok": True,
            "app": APP_NAME,
            "version": APP_VERSION,
            "time": utc_now(),
            "home": str(SETTINGS.home),
            "mode": STORE.get_kv("mode", SETTINGS.mode),
            "owner_claimed": owner_id() is not None,
            "providers": {
                "ollama": bool(SETTINGS.ollama_host),
                "remote": bool(SETTINGS.remote_worker_url),
                "gemini": bool(SETTINGS.gemini_api_key),
                "groq": bool(SETTINGS.groq_api_key),
                "openrouter": bool(SETTINGS.openrouter_api_key),
                "image_cloud": bool(SETTINGS.image_api_key),
            },
            "device_relay": {
                "enabled": bool(SETTINGS.device_control_enabled),
                "secret_configured": bool(SETTINGS.device_shared_secret),
            },
        }
        self._send_json(200, payload)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-EVA-Web-Token, X-EVA-Device-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/pc/chat":
            if not self._pc_web_authorized(parsed):
                self._send_json(401, {"ok": False, "error": "token web requerido"})
                return
            data = self._read_json_body()
            text = clean_text(str(data.get("text", "")), 6000)
            user_id = owner_id() or (SETTINGS.owner_user_ids[0] if SETTINGS.owner_user_ids else 0)
            if not user_id:
                self._send_json(403, {"ok": False, "error": "owner no configurado"})
                return
            try:
                answer = ENGINE.answer(int(user_id), text)
                self._send_json(200, {"ok": True, "answer": clean_text(str(answer or ""), SETTINGS.max_answer_chars)})
            except Exception as exc:
                STORE.error("pc.web_chat", exc)
                self._send_json(500, {"ok": False, "error": traceback.format_exc()[-2500:] or str(exc)})
            return
        if parsed.path == "/pc/mobile_event":
            if not self._pc_web_authorized(parsed):
                self._send_json(401, {"ok": False, "error": "token web requerido"})
                return
            try:
                data = self._read_json_body(max_bytes=max(1, SETTINGS.mobile_upload_max_mb) * 1024 * 1024 + 1024)
                self._send_json(200, self._handle_mobile_event(data))
            except Exception as exc:
                STORE.error("pc.mobile_event", exc)
                self._send_json(500, {"ok": False, "error": clean_text(str(exc), 900)})
            return
        if parsed.path != "/device/report":
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        if not self._device_authorized():
            self._send_json(401, {"ok": False, "error": "device unauthorized"})
            return
        data = self._read_json_body()
        try:
            task_id = int(data.get("task_id") or data.get("id") or 0)
        except Exception:
            task_id = 0
        if task_id <= 0:
            self._send_json(400, {"ok": False, "error": "missing task id"})
            return
        try:
            ENGINE.devices.report(task_id, clean_text(data.get("result", ""), 12000))
            self._send_json(200, {"ok": True})
        except Exception as exc:
            STORE.error("device.report", exc)
            self._send_json(500, {"ok": False, "error": "device report failed"})

    def log_message(self, fmt: str, *args: Any) -> None:
        LOG.debug("health-http: " + fmt, *args)


class HealthHttpThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.server: Optional[HTTPServer] = None

    def run(self) -> None:
        try:
            self.server = ThreadingHTTPServer((SETTINGS.health_host, SETTINGS.health_port), HealthHandler)
            LOG.info("Health HTTP activo en http://%s:%s/health", SETTINGS.health_host, SETTINGS.health_port)
            self.server.serve_forever()
        except Exception as exc:
            STORE.error("health_http", exc)


def build_application() -> Any:
    from telegram.ext import ApplicationBuilder, CallbackQueryHandler, CommandHandler, MessageHandler, filters

    if not SETTINGS.telegram_token:
        raise RuntimeError("Falta TELEGRAM_BOT_TOKEN en el entorno.")
    builder = ApplicationBuilder().token(SETTINGS.telegram_token)
    timeout_methods = {
        "connect_timeout": SETTINGS.telegram_connect_timeout,
        "read_timeout": SETTINGS.telegram_read_timeout,
        "write_timeout": SETTINGS.telegram_write_timeout,
        "pool_timeout": SETTINGS.telegram_pool_timeout,
        "get_updates_connect_timeout": SETTINGS.telegram_connect_timeout,
        "get_updates_read_timeout": SETTINGS.telegram_read_timeout,
        "get_updates_write_timeout": SETTINGS.telegram_write_timeout,
        "get_updates_pool_timeout": SETTINGS.telegram_pool_timeout,
    }
    for method_name, value in timeout_methods.items():
        method = getattr(builder, method_name, None)
        if callable(method):
            builder = method(int(value))
    app = builder.build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("menu", start))

    app.add_handler(CommandHandler("whoami", whoami))
    app.add_handler(CommandHandler("claim", claim))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.VOICE, on_voice))
    app.add_handler(MessageHandler(filters.Document.ALL, on_document))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(filters.COMMAND, on_text))
    app.add_error_handler(on_error)
    return app


def telegram_api_reachable(timeout: int = 8) -> bool:
    """Comprueba el endpoint real del bot antes de iniciar polling."""
    if not SETTINGS.telegram_token:
        LOG.warning("Telegram API no disponible: falta token configurado.")
        return False
    url = f"https://api.telegram.org/bot{SETTINGS.telegram_token}/getMe"
    try:
        if requests is not None:
            resp = requests.get(url, timeout=timeout, allow_redirects=False)
            if resp.status_code == 200:
                return True
            if resp.status_code in {401, 404}:
                LOG.error("Telegram API responde pero el token parece invalido o revocado. Estado HTTP %s.", resp.status_code)
                return False
            return resp.status_code < 500
        req = Request(url, headers={"User-Agent": "EVA-NEXUS/health"})
        with urlopen(req, timeout=timeout):
            return True
    except HTTPError as exc:
        if exc.code in {401, 404}:
            LOG.error("Telegram API responde pero el token parece invalido o revocado. Estado HTTP %s.", exc.code)
            return False
        return exc.code < 500
    except Exception as exc:
        LOG.warning("Telegram API no disponible todavia: %s", redact_secrets(exc))
        return False


def reset_asyncio_event_loop_if_needed() -> None:
    """Garantiza un event loop usable tras fallos de bootstrap de Telegram."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            asyncio.set_event_loop(asyncio.new_event_loop())
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())


def run_architecture_self_tests() -> int:
    import tempfile

    results: List[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if not condition:
            raise AssertionError(f"{name}: {detail or 'fallo'}")
        results.append(f"OK {name}")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        temp_store = Store(Path(tmp) / "eva_test.sqlite3")
        core = EVAMemoryCore(temp_store)
        check("busy_timeout", temp_store.busy_timeout_ms() >= 5000, str(temp_store.busy_timeout_ms()))
        inserted = temp_store.execute_insert("INSERT INTO tasks(ts,title,status,notes) VALUES(?,?,?,?)", [utc_now(), "test", "open", ""])
        check("execute_insert", inserted > 0, str(inserted))
        index_names = {str(row["name"]) for row in temp_store.query("SELECT name FROM sqlite_master WHERE type='index'")}
        required = {
            "idx_messages_user_id_id",
            "idx_memories_user_id_id",
            "idx_events_kind_id",
            "idx_errors_ts_where",
            "idx_eva_memory_items_type_importance_id",
            "idx_eva_user_model_user_key",
        }
        check("indices_sqlite", required.issubset(index_names), "faltan " + ", ".join(sorted(required - index_names)))
        core.update_user_model("preference:test", "default", 0.7, "test")
        core.update_user_model("preference:test", "usuario-42", 0.8, "test", "42")
        scoped = core.get_user_model_summary(1000, "42")
        check("user_model_user_id", "usuario-42" in scoped, scoped)
        gate = ActionSafetyGate()
        check("safety_gate", gate.requires_confirmation(gate.classify_action("borra archivo y usa token")), "no bloqueo")
        check("command_registry", "/architecture_doctor" in COMMAND_REGISTRY and "architecture" in get_command_help().lower(), "registry incompleto")
        engine = EvaEngine()
        blocked = engine.safety_gate_for_command("/pc_run", "dir")
        check("command_safety_confirmation", bool(blocked and "--confirm" in blocked), str(blocked))
        core.record_feedback("pregunta", "respuesta", 5, "positive", "ok", "42")
        rows = temp_store.query("SELECT COUNT(*) AS n FROM eva_feedback")
        check("feedback_temp", int(rows[0]["n"]) == 1, str(rows[0]["n"]))

    pc_path = Path(__file__).resolve().parent.parent / "EVA_NEXUS_SYMBIONTE"
    if pc_path.exists():
        sys.path.insert(0, str(pc_path))
        try:
            import EVA_NEXUS_PC_FUNCIONAL as pc_mod  # type: ignore

            settings = pc_mod.Settings(use_telegram_core=False, history_max=30)
            pc_core = pc_mod.EVACore(settings)
            pc_core.history = [{"role": "user", "content": str(i)} for i in range(120)]
            pc_core._trim_history()
            check("pc_history_trim", len(pc_core.history) == 30, str(len(pc_core.history)))
        finally:
            with contextlib.suppress(ValueError):
                sys.path.remove(str(pc_path))

    print("EVA architecture self-tests:")
    for item in results:
        print("-", item)
    print("OK")
    return 0


def main() -> None:
    LOG.info("%s %s iniciando en modo PC en %s", APP_NAME, APP_VERSION, SETTINGS.home)
    ensure_owner_identity()
    maint = MaintenanceThread()
    maint.start()
    HealthHttpThread().start()
    with contextlib.suppress(Exception):
        LOG.info(ENGINE.start_job_workers())
    LOG.info("EVA PC listo. Usa la interfaz web.")
    while True:
        try:
            time.sleep(1)
        except KeyboardInterrupt:
            LOG.info("Salida solicitada.")
            break


if __name__ == "__main__":
    if "--test" in sys.argv:
        raise SystemExit(run_architecture_self_tests())
    main()
