"""Bounded, serial execution of short Python exercises in fresh WASI guests."""

import asyncio
import os
import sys
from pathlib import Path

from app.services.errors import ServiceError

WORKER = Path(__file__).with_name("python_worker.py")
IMAGE = WORKER.with_name("python.cwasm")
_gate = asyncio.Semaphore(1)


async def execute(source: str):
    if not IMAGE.is_file():
        raise ServiceError("runner_unavailable", 503)
    data = source.encode()
    if len(data) > 15000 or b"\x00" in data:
        raise ServiceError("invalid_input", 422)
    try:
        await asyncio.wait_for(_gate.acquire(), timeout=4)
    except TimeoutError as exc:
        raise ServiceError("rate_limited", 429) from exc
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-B",
            str(WORKER),
            env={
                k: os.environ[k]
                for k in (
                    "SystemRoot",
                    "WINDIR",
                    "PROCESSOR_ARCHITECTURE",
                    "PROCESSOR_ARCHITEW6432",
                )
                if k in os.environ
            },
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            limit=8192,
        )
        try:
            async with asyncio.timeout(5):
                process.stdin.write(data)
                process.stdin.close()
                out = bytearray()
                while chunk := await process.stdout.read(2048):
                    out.extend(chunk)
                    if len(out) > 8192:
                        return False, "Слишком много вывода (8 КБ)."
                ok = await process.wait() == 0
                result = out.decode(errors="replace").strip()
                if not ok and str(WORKER) in result:
                    raise ServiceError("runner_unavailable", 503)
                return ok, result
        except TimeoutError:
            return False, "Лимит времени — 5 секунд."
        finally:
            if process.returncode is None:
                process.kill()
                await process.communicate()
    finally:
        _gate.release()
