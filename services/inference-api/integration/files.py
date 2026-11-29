"""Atomic publication and Windows readers that permit replacement by producers."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from uuid import uuid4


def read_bytes_shared(path: Path) -> bytes:
    if os.name != "nt":
        return path.read_bytes()
    import ctypes
    import msvcrt
    from ctypes import wintypes
    create_file = ctypes.windll.kernel32.CreateFileW
    create_file.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                           ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create_file.restype = wintypes.HANDLE
    handle = create_file(str(path), 0x80000000, 7, None, 3, 0x80, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError()
    descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    with os.fdopen(descriptor, "rb") as source:
        return source.read()


def read_json(path: Path, default=None):
    try:
        return json.loads(read_bytes_shared(path).decode("utf-8"))
    except (FileNotFoundError, PermissionError, json.JSONDecodeError):
        return {} if default is None else default


def atomic_write(path: Path, data: bytes) -> None:
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_bytes(data)
        for attempt in range(150):
            try:
                temporary.replace(path)
                return
            except PermissionError:
                if attempt == 149:
                    raise
                time.sleep(.02)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path: Path, payload: dict) -> None:
    atomic_write(path, json.dumps(payload, ensure_ascii=False).encode("utf-8"))
