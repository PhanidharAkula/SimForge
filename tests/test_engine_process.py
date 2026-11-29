"""
A time limit on an engine run must stop the real engine process.

The eclipse-sumo wheel's ``sumo`` and ``netconvert`` are Python wrappers that
start the real binary as a child process. These tests stand in a script of the
same shape, a wrapper that starts a child which keeps writing to a file, and
check that the writing stops when the time limit fires.
"""

from __future__ import annotations

import inspect
import os
import signal
import stat
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from adapters.common.engine_binaries import run_engine_process
from adapters.sumo import cli as sumo_cli
from adapters.sumo import sumo_adapter

# Long enough for the wrapper to start its child, even on a busy machine.
TIME_LIMIT_S = 1.5


def _fake_wheel_executable(tmp_path: Path) -> tuple[Path, Path]:
    """A wrapper script whose child appends to a heartbeat file until killed."""
    heartbeat = tmp_path / "heartbeat.txt"
    child = tmp_path / "child.py"
    child.write_text(textwrap.dedent(f"""\
        import os, time
        while True:
            with open({str(heartbeat)!r}, "a") as f:
                f.write(f"{{os.getpid()}}\\n")
            time.sleep(0.05)
    """))
    # A shell script, since a #! line cannot hold a path with a space. The
    # "exit" keeps the shell alive as the parent, as the wheel's wrapper stays.
    wrapper = tmp_path / "sumo"
    wrapper.write_text(textwrap.dedent(f"""\
        #!/bin/sh
        "{sys.executable}" "{child}"
        exit $?
    """))
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    return wrapper, heartbeat


def _assert_child_stopped(heartbeat: Path) -> None:
    """The child ran, and it no longer writes. Kills it if it is still alive."""
    assert heartbeat.exists(), "the wrapper's child never started"
    pid = int(heartbeat.read_text().splitlines()[0])
    size = heartbeat.stat().st_size
    time.sleep(0.5)
    still_writing = heartbeat.stat().st_size != size
    if still_writing:
        os.kill(pid, signal.SIGKILL)
    assert not still_writing, "the real process kept running past the time limit"


def test_returns_exit_code_and_output():
    code = "import sys; print('out'); print('err', file=sys.stderr); sys.exit(3)"
    result = run_engine_process([sys.executable, "-c", code], timeout=30)
    assert result.returncode == 3
    assert result.stdout == "out\n"
    assert result.stderr == "err\n"


def test_runs_in_the_given_folder(tmp_path: Path):
    code = "import os; print(os.getcwd())"
    result = run_engine_process([sys.executable, "-c", code], timeout=30, cwd=tmp_path)
    assert Path(result.stdout.strip()).resolve() == tmp_path.resolve()


def test_time_limit_stops_the_wrappers_child(tmp_path: Path):
    wrapper, heartbeat = _fake_wheel_executable(tmp_path)
    with pytest.raises(subprocess.TimeoutExpired) as exc:
        run_engine_process([str(wrapper)], timeout=TIME_LIMIT_S)
    assert exc.value.timeout == TIME_LIMIT_S
    _assert_child_stopped(heartbeat)


def test_interrupt_stops_the_wrappers_child(tmp_path: Path, monkeypatch):
    """Ctrl-C reaches only the harness, because the engine has its own group."""
    wrapper, heartbeat = _fake_wheel_executable(tmp_path)
    real_communicate = subprocess.Popen.communicate

    def interrupted(self, input=None, timeout=None):
        try:
            return real_communicate(self, input, TIME_LIMIT_S)
        except subprocess.TimeoutExpired:
            raise KeyboardInterrupt from None

    monkeypatch.setattr(subprocess.Popen, "communicate", interrupted)
    with pytest.raises(KeyboardInterrupt):
        run_engine_process([str(wrapper)], timeout=None)
    _assert_child_stopped(heartbeat)


def test_run_sumo_time_limit_stops_the_real_process(tmp_path: Path, monkeypatch):
    import adapters.common.engine_binaries as eb
    wrapper, heartbeat = _fake_wheel_executable(tmp_path)
    monkeypatch.setattr(eb, "find_engine_binary", lambda name: str(wrapper))
    cfg = tmp_path / "toy.sumocfg"
    cfg.write_text("<configuration/>")
    ok, _, err = sumo_adapter.run_sumo(cfg, timeout_s=TIME_LIMIT_S)
    assert not ok
    assert err == f"Timeout after {TIME_LIMIT_S}s"
    _assert_child_stopped(heartbeat)


def test_every_sumo_launch_uses_it():
    """The adapter (netconvert and sumo), its CLI and the quick runner."""
    import run
    for source in (inspect.getsource(sumo_adapter), inspect.getsource(sumo_cli),
                   inspect.getsource(run.run_sumo)):
        assert "subprocess.run(" not in source
        assert "run_engine_process(" in source
