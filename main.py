"""
main_pc.py — Modo PC sin Telegram

Arranca EVA-NEXUS usando solo la interfaz web local.
No requiere TELEGRAM_BOT_TOKEN.

Interfaz:
    http://127.0.0.1:8787/pc      <- chat web completo
    http://127.0.0.1:8787/health  <- estado JSON

Uso:
    python main_pc.py
"""

import contextlib
import sys
import time
import webbrowser
import threading

# Importar todo el motor de EVA (inicializa ENGINE, STORE, SETTINGS, etc.)
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'core'))
from engine import (
    APP_NAME,
    APP_VERSION,
    ENGINE,
    LOG,
    SETTINGS,
    STORE,
    HealthHttpThread,
    MaintenanceThread,
    ensure_owner_identity,
)


def main() -> None:
    LOG.info("%s %s iniciando en modo PC (sin Telegram)", APP_NAME, APP_VERSION)
    LOG.info("EVA_HOME: %s", SETTINGS.home)

    ensure_owner_identity()

    # Mantenimiento en background (igual que el modo Telegram)
    maint = MaintenanceThread()
    maint.start()

    # Servidor HTTP local — la interfaz PC vive aquí
    health_thread = HealthHttpThread()
    health_thread.start()

    # Job workers opcionales
    with contextlib.suppress(Exception):
        LOG.info(ENGINE.start_job_workers())

    url = f"http://{SETTINGS.health_host}:{SETTINGS.health_port}/pc"
    LOG.info("Interfaz PC lista en: %s", url)
    LOG.info("Estado JSON en:       http://%s:%s/health", SETTINGS.health_host, SETTINGS.health_port)
    LOG.info("Ctrl+C para detener.")

    # Abrir el navegador automáticamente
    def _open_browser():
        time.sleep(1.5)
        webbrowser.open(url)

    threading.Thread(target=_open_browser, daemon=True).start()

    # Mantener el proceso vivo
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        LOG.info("EVA PC detenido.")


if __name__ == "__main__":
    main()
