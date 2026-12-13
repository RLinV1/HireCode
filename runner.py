"""Run bundled projects on an explicitly trusted developer machine."""

from collections import deque
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading

from server import iter_starter_files


EXERCISES = Path(__file__).resolve().parent / "exercises"
RUNTIMES = {
    "python-checkout": "python",
    "python-directory": "python",
    "python-inventory": "python",
    "python-transfers": "python",
    "typescript-logging": "typescript",
    "typescript-queue": "typescript",
    "typescript-usage": "typescript",
    "typescript-search": "typescript",
    "java-tickets": "maven",
    "java-bookings": "maven",
    "java-delivery": "maven",
    "java-members": "maven",
}
REQUIREMENTS = {"python": (), "typescript": ("tsc", "node"), "maven": ("mvn", "javac")}
_slots = threading.BoundedSemaphore(2)


def unavailable_reason(exercise_id):
    if exercise_id not in RUNTIMES:
        return "Imported exercises are available for editing and agent practice. Run their tests in your own environment."
    if os.getenv("REPO_LAB_RUN_TRUSTED") != "1":
        return "Restart the local server with --run-trusted to execute your edits to built-in exercises."
    missing = [tool for tool in REQUIREMENTS[RUNTIMES[exercise_id]] if not shutil.which(tool)]
    if missing:
        return "Install the required local tools and restart the server: " + ", ".join(missing)
    return ""


def is_runnable(exercise_id):
    return not unavailable_reason(exercise_id)


def _commands(runtime, directory):
    if runtime == "python":
        return [[sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"]]
    if runtime == "typescript":
        tests = sorted(p.relative_to(directory).as_posix() for p in (directory / "test").glob("*.test.cjs"))
        return [[shutil.which("tsc"), "-p", "tsconfig.json"], [shutil.which("node"), "--test", *tests]]
    return [[shutil.which("mvn"), "-B", "-ntp", "test"]]


def _run(command, directory, timeout):
    # Read as the child writes. Keep only the last 64 KiB of diagnostic output.
    env = {key: value for key, value in os.environ.items() if key.upper() in {
        "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR",
        "USERPROFILE", "HOME", "HOMEDRIVE", "HOMEPATH", "LOCALAPPDATA", "APPDATA",
        "JAVA_HOME", "M2_HOME", "MAVEN_HOME", "LANG", "LC_ALL",
    }}
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.Popen(command, cwd=directory, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env,
                            start_new_session=os.name != "nt")
    tail = deque(maxlen=16)

    def read_output():
        for chunk in iter(lambda: proc.stdout.read(4096), b""):
            tail.append(chunk)

    reader = threading.Thread(target=read_output, daemon=True)
    reader.start()
    timed_out = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                           timeout=10, check=False)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.kill()
        proc.wait()
    reader.join(timeout=3)
    if not reader.is_alive():
        proc.stdout.close()
    output = b"".join(tuple(tail)).decode("utf-8", errors="replace")
    if timed_out:
        return False, output + f"\nTest process timed out after {timeout} seconds."
    return proc.returncode == 0, output


def run_tests(exercise_id, files):
    reason = unavailable_reason(exercise_id)
    if reason:
        return {"status": "unavailable", "output": reason}
    if not _slots.acquire(blocking=False):
        return {"status": "unavailable", "output": "Two test runs are active. Try again shortly."}
    try:
        starter = EXERCISES / exercise_id / "starter"
        originals = {p.relative_to(starter).as_posix(): p for p in iter_starter_files(starter)}
        if not originals or not isinstance(files, dict) or not files.keys() <= originals.keys():
            return {"status": "unavailable", "output": "The working copy contains an unknown file."}
        if any(not isinstance(value, str) for value in files.values()):
            return {"status": "unavailable", "output": "The working copy must contain text files."}
        with tempfile.TemporaryDirectory(prefix="repo-interview-run-") as scratch:
            directory = Path(scratch)
            for name, original in originals.items():
                dest = directory / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                if name in files:
                    dest.write_text(files[name], encoding="utf-8")
                else:
                    shutil.copyfile(original, dest)
            logs = []
            runtime = RUNTIMES[exercise_id]
            for command in _commands(runtime, directory):
                ok, output = _run(command, directory, 180 if runtime == "maven" else 40)
                logs.append(output)
                if not ok:
                    return {"status": "failed", "output": "\n".join(logs)}
            return {"status": "passed", "output": "\n".join(logs)}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"status": "unavailable", "output": f"Could not run local tests: {exc}"}
    finally:
        _slots.release()
