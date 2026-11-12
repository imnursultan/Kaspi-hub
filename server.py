#!/usr/bin/env python3
"""HTTP-сервер Kaspi Hub на стандартной библиотеке.

Запуск:  python3 server.py           (слушает 127.0.0.1:8000)
         KASPI_HUB_DB=/path/db.sqlite python3 server.py

В dev фронтенд поднимается отдельно (`npm run dev`) и проксирует /api сюда —
см. vite.config.js.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from hub import cards, http_api

HOST = os.environ.get("KASPI_HUB_HOST", "127.0.0.1")
PORT = int(os.environ.get("KASPI_HUB_PORT", "8000"))
DB_PATH = os.environ.get("KASPI_HUB_DB", "kaspi_hub.db")
MAX_BODY = 1 << 20  # 1 МБ — карточка со списком ссылок на фото много меньше

log = logging.getLogger("kaspi-hub")

# sqlite3-соединение нельзя делить между потоками, а сервер многопоточный.
_local = threading.local()


def db() -> sqlite3.Connection:
    conn = getattr(_local, "conn", None)
    if conn is None:
        conn = cards.connect(DB_PATH)
        _local.conn = conn
    return conn


# Заголовку X-Tenant верим ТОЛЬКО когда это явно разрешено для разработки.
# Иначе любой смог бы назваться чужим магазином и прочитать его карточки.
TRUST_HEADER = os.environ.get("KASPI_HUB_TRUST_TENANT_HEADER") == "1"
DEV_TENANT = os.environ.get("KASPI_HUB_DEV_TENANT", "").strip()


def tenant_of(handler: BaseHTTPRequestHandler) -> str:
    """Какому магазину принадлежит запрос.

    В бою сюда нужно подставить проверку сессии продавца. Пока её нет,
    работает либо один жёстко заданный магазин (KASPI_HUB_DEV_TENANT),
    либо — только с KASPI_HUB_TRUST_TENANT_HEADER=1 — заголовок X-Tenant.
    Без этих переменных запрос отклоняется, а не обслуживается наугад.
    """
    if TRUST_HEADER:
        header = (handler.headers.get("X-Tenant") or "").strip()
        if header:
            return header
    return DEV_TENANT


class Handler(BaseHTTPRequestHandler):
    server_version = "KaspiHub"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:  # заглушаем вывод в stderr
        log.info("%s %s", self.address_string(), fmt % args)

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> object:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        if length > MAX_BODY:
            raise http_api.ApiError(413, "Запрос слишком большой.")
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise http_api.ApiError(400, "Тело запроса не разобрано.") from exc

    def _dispatch(self, method: str) -> None:
        try:
            status, payload = http_api.handle(
                method, self.path.split("?", 1)[0], self._body(), tenant_of(self), db()
            )
        except http_api.ApiError as exc:
            self._send(exc.status, {"error": exc.message})
        except cards.CardError as exc:
            self._send(404, {"error": str(exc)})
        except Exception:
            # Поток должен пережить любую ошибку обработчика.
            log.exception("Необработанная ошибка запроса %s %s", method, self.path)
            self._send(500, {"error": "Внутренняя ошибка сервера."})
        else:
            self._send(status, payload)

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cards.connect(DB_PATH).close()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    log.info("Kaspi Hub слушает http://%s:%s", HOST, PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("Остановка")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
