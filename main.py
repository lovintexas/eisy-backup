#!/usr/bin/env python3

import atexit
import json
import os
import signal
import threading
import time
from pathlib import Path

import udi_interface
from backup import Controller
from backup_oauth import BackupOAuth, install_oauth_log_filter

LOGGER = udi_interface.LOGGER
BASE = Path(__file__).resolve().parent

web_server = None
web_thread = None
gateway_server = None
gateway_thread = None
google_oauth = None


def load_config_doc(polyglot):
    """Publish configuration instructions in the PG3x Config tab."""
    config_file = BASE / "CONFIG.md"

    if not config_file.is_file():
        LOGGER.warning("CONFIG.md not found")
        return

    try:
        import markdown2
        html = markdown2.markdown_path(
            str(config_file),
            extras=["tables", "fenced-code-blocks"],
        )
        polyglot.setCustomParamsDoc(html)
        LOGGER.info("Published configuration documentation")
    except Exception:
        LOGGER.exception("Failed to publish CONFIG.md")


def start_web_server(plugin_token=None):
    global web_server, web_thread, gateway_server, gateway_thread

    if web_thread is not None and web_thread.is_alive():
        return

    import uvicorn
    from web_server import app, set_eisy_ui_token, set_google_oauth
    set_eisy_ui_token(plugin_token)
    set_google_oauth(google_oauth)

    certificates = list(BASE.glob("plugin_*.cert"))
    if len(certificates) != 1:
        raise RuntimeError(
            f"Expected one PG3x certificate, found {len(certificates)}"
        )

    cert = certificates[0]
    key = cert.with_suffix(".key")

    if not key.is_file():
        raise RuntimeError(f"HTTPS key missing: {key}")

    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=8769,
        ssl_certfile=str(cert),
        ssl_keyfile=str(key),
        access_log=False,
        log_config=None,
    )

    web_server = uvicorn.Server(config)
    web_thread = threading.Thread(
        target=web_server.run,
        name="EisyBackupWeb",
        daemon=True,
    )
    web_thread.start()
    try:
        from https_gateway import start_gateway
        gateway_server, gateway_thread = start_gateway(port=8768, backend_port=8769)
    except Exception:
        web_server.should_exit = True
        web_thread.join(timeout=5)
        web_server = None
        web_thread = None
        raise
    LOGGER.info("eisy Backup HTTPS gateway started on port 8768")


def stop_web_server():
    global web_server, web_thread, gateway_server, gateway_thread

    if gateway_server is not None:
        gateway_server.shutdown()
        gateway_server.server_close()
    if gateway_thread is not None and gateway_thread.is_alive():
        gateway_thread.join(timeout=5)
    gateway_server = None
    gateway_thread = None

    if web_server is not None:
        web_server.should_exit = True

    if web_thread is not None and web_thread.is_alive():
        web_thread.join(timeout=5)

    web_server = None
    web_thread = None


def handle_sigterm(signum, frame):
    LOGGER.info("eisy Backup: SIGTERM received, shutting down")
    try:
        stop_web_server()
    finally:
        if google_oauth is not None:
            google_oauth.shutdown()
        os._exit(0)


signal.signal(signal.SIGTERM, handle_sigterm)
atexit.register(stop_web_server)


if __name__ == "__main__":
    try:
        polyglot = udi_interface.Interface([])
        polyglot.start("1.3.3")

        isy = udi_interface.ISY(polyglot)

        load_config_doc(polyglot)

        polyglot.updateProfile()

        install_oauth_log_filter()
        google_oauth = BackupOAuth(polyglot)

        polyglot.subscribe(
            polyglot.CUSTOMNS, google_oauth.customNsHandler
        )
        polyglot.subscribe(
            polyglot.OAUTH, google_oauth.oauthHandler
        )

        polyglot.ready()
        Controller(polyglot)

        LOGGER.info("eisy Backup plugin initialized")

        for _ in range(30):
            if isy.valid:
                LOGGER.info("eisy Backup: IoX credentials received")

                break

            if isy.unauthorized:
                LOGGER.warning("eisy Backup: IoX access not authorized")
                break

            time.sleep(1)
        else:
            LOGGER.warning(
                "eisy Backup: timed out waiting for IoX credentials"
            )

        start_web_server(isy._isy_pass if isy.valid else None)

        polyglot.runForever()

    except Exception:
        LOGGER.exception("eisy Backup startup failed")
        raise

    finally:
        stop_web_server()
        if google_oauth is not None:
            google_oauth.shutdown()
