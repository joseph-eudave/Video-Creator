"""Child processes that can really be stopped, and a safe "is this process alive" check.

On Windows `os.kill(pid, 15)` ends only the one process: Manim, ffmpeg, PowerShell and audio.cpp that
vc.py started keep running and keep the GPU. Here every child goes into a Windows Job Object created with
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, so `Tree.kill()` (TerminateJobObject) ends the whole tree, and the
tree also dies if the GUI itself is closed. If the job object can't be made (very old Windows, a
sandbox that forbids it), `taskkill /T /F` is the fallback. On Linux and macOS the child starts its own
session and the whole process group gets SIGTERM, then SIGKILL after a grace period.

Standard library only (ctypes); psutil would also work but would be one more install on two PCs.

`FileLock` is an operating-system lock on a file (msvcrt on Windows, flock elsewhere). The OS lets go of
it when the process ends, however it ends, so a crashed run never blocks the next one, and a process id
that Windows has since given to another program can't make a dead run look alive.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time

IS_WINDOWS = os.name == "nt"


class _WinJob:
    """A kill-on-close Job Object. All calls are best effort; `ok` says whether the job exists."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.CreateJobObjectW.restype = wintypes.HANDLE
        self.k32.OpenProcess.restype = wintypes.HANDLE
        self.handle = self.k32.CreateJobObjectW(None, None)
        self.ok = bool(self.handle)
        if not self.ok:
            return

        class BASIC(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ("Read", "Write", "Other", "ReadT", "WriteT", "OtherT")]

        class EXTENDED(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]

        info = EXTENDED()
        info.BasicLimitInformation.LimitFlags = 0x2000          # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self.k32.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            self.close()                                         # 9 = JobObjectExtendedLimitInformation

    def assign(self, pid: int) -> bool:
        if not self.ok:
            return False
        h = self.k32.OpenProcess(0x0001 | 0x0100, False, pid)   # PROCESS_TERMINATE | PROCESS_SET_QUOTA
        if not h:
            return False
        try:
            return bool(self.k32.AssignProcessToJobObject(self.handle, h))
        finally:
            self.k32.CloseHandle(h)

    def terminate(self, code: int = 1) -> bool:
        return self.ok and bool(self.k32.TerminateJobObject(self.handle, code))

    def close(self) -> None:
        if self.handle:
            self.k32.CloseHandle(self.handle)
        self.handle, self.ok = None, False


DETACHED_PROCESS = 0x00000008
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


class Tree:
    """`subprocess.Popen` plus everything it starts. Use `kill()` to stop the lot.

    `survive_close=True` is for work that must not be cut off halfway when the GUI closes, such as
    scheduling posts: the child gets no console of its own, leaves any job object the GUI runs in, and is
    not put in the kill-on-close job. `kill()` still stops its whole tree (taskkill /T on Windows)."""

    def __init__(self, cmd: list[str], survive_close: bool = False, **kw):
        self.job = None
        self.survive_close = survive_close
        if IS_WINDOWS:
            kw.setdefault("creationflags", 0)
            kw["creationflags"] |= subprocess.CREATE_NEW_PROCESS_GROUP
            if survive_close:
                kw["creationflags"] |= DETACHED_PROCESS
        else:
            kw.setdefault("start_new_session", True)     # its own session: closing the terminal doesn't end it
        if IS_WINDOWS and survive_close:
            try:                                          # leave the GUI's job, if it runs in one
                self.p = subprocess.Popen(cmd, **dict(kw, creationflags=kw["creationflags"] | CREATE_BREAKAWAY_FROM_JOB))
            except OSError:                               # that job forbids leaving it: start normally
                self.p = subprocess.Popen(cmd, **kw)
        else:
            self.p = subprocess.Popen(cmd, **kw)
        if IS_WINDOWS and not survive_close:
            try:
                job = _WinJob()
                if job.assign(self.p.pid):
                    self.job = job
                else:
                    job.close()
            except (OSError, AttributeError):                    # no job objects here: taskkill fallback
                self.job = None

    @property
    def pid(self) -> int:
        return self.p.pid

    def wait(self, timeout: float | None = None) -> int:
        return self.p.wait(timeout)

    def kill(self, grace: float = 5.0) -> None:
        """Stop the process and all its children. Safe to call more than once or after it exited."""
        if IS_WINDOWS:
            if self.job and self.job.terminate():
                return
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.p.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            return
        try:
            pgid = os.getpgid(self.p.pid)
        except ProcessLookupError:
            return
        for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 0)):
            try:
                os.killpg(pgid, sig)
            except ProcessLookupError:
                return
            t0 = time.time()
            while time.time() - t0 < wait:
                if self.p.poll() is not None and not _group_alive(pgid):
                    return
                time.sleep(0.1)

    def close(self) -> None:
        if self.job:
            self.job.close()                                    # kill-on-close: ends anything still left


class FileLock:
    """An exclusive OS lock on `path`, held until `release()` or until this process ends.

    Never blocks: `acquire()` says whether it got the lock. Other processes can still read the file (on
    Windows the locked byte is far past the end), so the holder can write who it is for display."""

    _WIN_OFFSET = 1 << 30

    def __init__(self, path):
        from pathlib import Path
        self.path = Path(path)
        self.fh = None

    @property
    def held(self) -> bool:
        return self.fh is not None

    def acquire(self) -> bool:
        if self.fh:
            return True
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+b")
        try:
            if IS_WINDOWS:
                import msvcrt
                fh.seek(self._WIN_OFFSET)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self.fh = fh
        return True

    def write(self, text: str) -> None:
        """Replace the file's text (best effort: it is only shown to people)."""
        if not self.fh:
            return
        try:
            self.fh.seek(0)
            self.fh.truncate()
            self.fh.write(text.encode("utf-8"))
            self.fh.flush()
        except OSError:
            pass

    def release(self) -> None:
        """Let go. The file stays: deleting it could let two processes lock two different files."""
        if not self.fh:
            return
        try:
            if IS_WINDOWS:
                import msvcrt
                self.fh.seek(self._WIN_OFFSET)
                msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            self.fh.close()
            self.fh = None


def is_locked(path) -> bool:
    """True if some process holds a FileLock on `path` right now."""
    probe = FileLock(path)
    if probe.acquire():
        probe.release()
        return False
    return True


def _group_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def pid_alive(pid: int | None) -> bool:
    """True if a process with this id is running. Never sends a signal on Windows, where os.kill(pid, 0)
    would end the process."""
    if not pid or pid <= 0:
        return False
    if IS_WINDOWS:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        h = k32.OpenProcess(0x1000, False, int(pid))            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
            return bool(ok) and code.value == 259               # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


if __name__ == "__main__":                                       # manual check: python -m core.proc
    t = Tree([sys.executable, "-c", "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); time.sleep(60)"])
    time.sleep(1)
    t.kill()
    print("exit", t.wait(10))
