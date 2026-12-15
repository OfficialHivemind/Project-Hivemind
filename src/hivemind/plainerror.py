"""One plain sentence for an error a player sees ("Test my setup", its window).

A RuntimeError raised by Hivemind is already our own sentence ("Roblox is not
installed: ..."), so it is said as it is. The everyday failures of a PC (a file
gone, access refused, a slow or dropped connection) get a plain sentence of
their own. Anything else is a bug, so it keeps the error's type name after a
plain lead: that name is what a bug report needs.
"""
from __future__ import annotations

import errno


def _where(exc: OSError) -> str:
    path = getattr(exc, "filename", None)
    return f": {path}" if path else ""


def plain_error(exc: BaseException) -> str:
    """A sentence for `exc` with no Python type name in front, unless it is a
    surprise (then 'something unexpected went wrong (TypeName: ...)')."""
    text = str(exc).strip()
    if type(exc) is RuntimeError:
        return text or "something went wrong"
    if isinstance(exc, FileNotFoundError):
        return f"a file Hivemind needs is missing{_where(exc)}"
    if isinstance(exc, PermissionError):
        return f"Windows or the system refused access{_where(exc)}"
    if isinstance(exc, TimeoutError):
        return "it took too long and was stopped"
    if isinstance(exc, ConnectionError):
        return "the connection dropped or was refused"
    if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
        return "the disk is full"
    if isinstance(exc, MemoryError):
        return "the PC ran out of memory"
    if isinstance(exc, KeyboardInterrupt):
        return "it was stopped"
    name = type(exc).__name__
    return f"something unexpected went wrong ({name}: {text})" if text else \
        f"something unexpected went wrong ({name})"
