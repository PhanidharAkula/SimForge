"""Locate engine executables, venv-aware.

The eclipse-sumo wheel installs the ``sumo`` / ``netconvert`` binaries into
the environment's own ``bin/`` directory (``Scripts/`` on Windows), right
next to the interpreter. ``shutil.which()`` only searches PATH, so an
unactivated invocation (``.venv/bin/python run.py``) misses them even though
they are siblings of the very interpreter that is running. Every PATH probe
for an engine binary should go through ``find_engine_binary`` so activated
and unactivated invocations behave the same.

Those wheel executables are Python wrappers that start the real binary as a
child process, so every run of one with a time limit should go through
``run_engine_process``, which stops the real binary as well.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Union


def find_engine_binary(name: str) -> Optional[str]:
    """Return an absolute path to the executable ``name``, or None.

    Checks PATH first (activated venv, system install), then the directory
    containing the running interpreter (unactivated venv, where the
    eclipse-sumo wheel placed the binaries next to python itself).
    """
    found = shutil.which(name)
    if found:
        return found

    exe_dir = Path(sys.executable).parent
    for candidate in (exe_dir / name, exe_dir / f"{name}.exe"):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def run_engine_process(
    cmd: List[str],
    *,
    timeout: Optional[float],
    cwd: Optional[Union[str, Path]] = None,
) -> subprocess.CompletedProcess:
    """Run ``cmd``, capture its text output, and stop all of it on a timeout.

    Same result as ``subprocess.run(cmd, capture_output=True, text=True,
    timeout=timeout, cwd=cwd, check=False)``, and it raises
    ``subprocess.TimeoutExpired`` the same way. The difference is what a
    timeout stops: ``subprocess.run`` kills only the process it started, which
    for a wheel executable is the wrapper, and the real binary keeps running
    and writing. Here the command gets its own process group and the whole
    group is killed, on a timeout or on any other exception. Ctrl-C needs that
    too, because a separate group no longer receives the terminal's SIGINT.
    """
    with subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    ) as proc:
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except BaseException:
            _kill_process_group(proc)
            raise
    return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)


def _kill_process_group(proc: subprocess.Popen) -> None:
    """Kill the group ``proc`` leads, or just ``proc`` where groups don't apply."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (AttributeError, OSError):
        # AttributeError: no killpg / SIGKILL on Windows. OSError: the group
        # has already gone. proc.kill() is safe either way.
        proc.kill()
