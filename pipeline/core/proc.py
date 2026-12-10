"""Child processes that can really be stopped, and a safe "is this process alive" check.

On Windows `os.kill(pid, 15)` ends only the one process: Manim, ffmpeg, PowerShell and audio.cpp that
vc.py started keep running and keep the GPU. Here every child goes into a Windows Job Object created with
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, so `Tree.kill()` (TerminateJobObject) ends the whole tree, and the
tree also dies if the GUI itself is closed. If the job object can't be made (very old Windows, a
sandbox that forbids it), `taskkill /T /F` is the fallback. On Linux and macOS the child starts its own
session and the whole process group gets SIGTERM, then SIGKILL after a grace period.

Standard library only (ctypes); psutil would also work but would be one more install on two PCs.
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


class Tree:
    """`subprocess.Popen` plus everything it starts. Use `kill()` to stop the lot."""

    def __init__(self, cmd: list[str], **kw):
        self.job = None
        if IS_WINDOWS:
            kw.setdefault("creationflags", 0)
            kw["creationflags"] |= subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kw.setdefault("start_new_session", True)
        self.p = subprocess.Popen(cmd, **kw)
        if IS_WINDOWS:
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
