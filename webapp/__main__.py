"""``python -m webapp`` entrypoint.

Sets the selector event loop policy on Windows *before* uvicorn creates its
loop, otherwise aiomqtt/paho fail with ``NotImplementedError`` from
``add_reader``/``add_writer`` on the default ProactorEventLoop.
"""
from __future__ import annotations

import asyncio
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn  # noqa: E402  (imported after policy switch on purpose)

from webapp.config import settings  # noqa: E402


def main() -> None:
    uvicorn.run(
        "webapp.main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        log_level=settings.log_level.lower(),
        loop="asyncio",
    )


if __name__ == "__main__":
    main()
