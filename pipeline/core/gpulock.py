"""One GPU job at a time on the 8 GB card: a machine-wide lock file."""

from __future__ import annotations

import os
import time
from contextlib import contextmanager
from pathlib import Path


def who(path: Path) -> Path:
    """The holder note next to the lock file (.zwork/gpu.who): the lock's own bytes can't be read while held."""
    return Path(path).with_suffix(".who")


@contextmanager
def gpu_lock(path: Path, wait_s: float = 6 * 3600, log=print):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(path, "a+")
    start, told = time.time(), False
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() - start > wait_s:
                    raise TimeoutError(f"GPU busy for {wait_s:.0f}s ({path})")
                if not told:
                    log("waiting for the GPU (another job holds the lock)")
                    told = True
                time.sleep(2)
        fh.seek(0)
        fh.truncate()
        holder = f"pid {os.getpid()} since {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        fh.write(holder)
        fh.flush()
        try:                                     # readable while the lock is held (the GUI shows who has the GPU)
            who(path).write_text(holder, encoding="utf-8")
        except OSError:
            pass
        yield
    finally:
        try:
            who(path).unlink(missing_ok=True)
        except OSError:
            pass
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        fh.close()
