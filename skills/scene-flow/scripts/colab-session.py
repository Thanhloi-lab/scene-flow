# Starts, checks, and stops the Colab GPU session that runs colab/server.py, or colab/media_server.py
# with --server media, using the colab CLI. One server runs at a time; up with the other one replaces it.
#
#   python "<skill>/scripts/colab-session.py" up       # new T4 session, install, start server, wait for /health
#   python "<skill>/scripts/colab-session.py" up --server media [--models image|video|all]
#   python "<skill>/scripts/colab-session.py" status
#   python "<skill>/scripts/colab-session.py" down     # stop the session, delete the session file
#
# up reuses a healthy server. The URL and token go to colab.STATE_PATH (mode 0600), which colab.py
# reads when COLAB_URL and COLAB_TOKEN are not set in ~/.config/scene-flow/.env. The token is never printed. Each session spends
# Colab compute units until down runs.
#
# Agents in several project folders share one server. up with the other server and down refuse while another
# folder used the server in the last IDLE_SECONDS, a job runs, or another folder started it that recently;
# --force overrides. A lock file keeps two agents from running up or down at the same time.
import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from colab import CLIENT_ID, STATE_PATH

COLAB_DIR = Path(__file__).resolve().parent.parent / "colab"
# server: (file, pip packages, seconds until the tunnel URL; media downloads its weights first)
SERVERS = {
    "speech": ("server.py", ["vieneu==3.8.5", "openai-whisper", "fastapi", "uvicorn"], 180),
    "media": ("media_server.py", ["fastapi", "uvicorn"], 3600),
}
REMOTE_DIR = "/content"
REMOTE_STATE = REMOTE_DIR + "/.scene-flow-colab.json"
INSTALL_TIMEOUT = 1200
READY_TIMEOUT = 900
IDLE_SECONDS = 600
LOCK_PATH = STATE_PATH.with_name("colab.lock")
LOCK_STALE = 7200  # longer than the slowest up


def colab(*args, stdin=None, timeout=120):
    """Run a colab CLI command; return its combined output, exit on failure."""
    try:
        done = subprocess.run(["colab", *args], input=stdin, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        sys.exit("colab %s timed out after %d s" % (args[0], timeout))
    out = done.stdout + done.stderr
    if done.returncode:
        sys.exit("colab %s failed:\n%s" % (args[0], out.strip()))
    return out


def remote(session, code, timeout):
    """Run Python in the session kernel; exit unless it prints the done marker."""
    out = colab("exec", "-s", session, "--timeout", "0", stdin=code + "\nprint('SCENE_FLOW_OK')\n", timeout=timeout)
    if "SCENE_FLOW_OK" not in out:
        sys.exit("Colab step failed:\n%s" % out.strip()[-2000:])


def health(url):
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=10) as response:
            return response.status
    except (urllib.error.URLError, OSError):
        return None


def load_state():
    return json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.is_file() else None


def in_use(state):
    """Why another agent may still need the running server, or None when it is free or down."""
    if health(state["url"]) != 200:
        return None
    request = urllib.request.Request(state["url"].rstrip("/") + "/activity",
                                     headers={"Authorization": "Bearer " + state["token"]})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            activity = json.load(response)
    except (urllib.error.URLError, OSError, ValueError):
        return "it does not report activity, so it may predate this check"
    if activity["active"]:
        return "%d request(s) or job(s) in progress" % activity["active"]
    others = [seconds for client, seconds in activity["clients"].items()
              if client != CLIENT_ID and seconds < IDLE_SECONDS]
    if others:
        return "another project folder called it %d s ago" % min(others)
    if state.get("client") != CLIENT_ID and activity["uptime"] < IDLE_SECONDS:
        return "another project folder started it %d s ago" % activity["uptime"]
    return None


def refuse_if_in_use(state, force, action):
    reason = state and not force and in_use(state)
    if reason:
        sys.exit("Not %s: the %s server is in use (%s). Wait until it has been idle for %d s, or pass --force once "
                 "the author confirms no other agent needs it." % (action, state.get("server", "speech"), reason,
                                                                   IDLE_SECONDS))


@contextlib.contextmanager
def lock():
    """Hold LOCK_PATH, waiting while another agent holds it; a lock older than LOCK_STALE is dropped."""
    LOCK_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    waiting = False
    while True:
        try:
            os.close(os.open(LOCK_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
            break
        except FileExistsError:
            try:
                if time.time() - LOCK_PATH.stat().st_mtime > LOCK_STALE:
                    LOCK_PATH.unlink()
                    continue
            except FileNotFoundError:
                continue
            if not waiting:
                print("another agent is starting or stopping the Colab server; waiting for %s" % LOCK_PATH, flush=True)
                waiting = True
            time.sleep(10)
    try:
        yield
    finally:
        LOCK_PATH.unlink(missing_ok=True)


def up(session, gpu, server, models, force):
    name, packages, tunnel_timeout = SERVERS[server]
    script = COLAB_DIR / name
    state = load_state()
    if state and state.get("server", "speech") == server and health(state["url"]) == 200:
        print("Colab server already up: %s (session %s)" % (state["url"], state.get("session", "?")))
        return
    refuse_if_in_use(state, force, "starting the %s server" % server)
    if not script.is_file():
        sys.exit("missing %s" % script)

    if "not found" in colab("status", "-s", session):
        print("creating %s session %s" % (gpu, session))
        colab("new", "-s", session, "--gpu", gpu, timeout=600)
    else:
        print("reusing session %s" % session)

    print("installing %s" % " ".join(packages))
    remote(session, "import subprocess, sys\nsubprocess.run([sys.executable, '-m', 'pip', 'install', '-q', %s], check=True)"
           % ", ".join(repr(p) for p in packages), INSTALL_TIMEOUT)

    colab("upload", "-s", session, str(script), REMOTE_DIR + "/" + name)
    args = [REMOTE_DIR + "/" + name, "--state", REMOTE_STATE] + (["--models", models] if server == "media" else [])
    print("starting %s" % name)
    remote(session, "\n".join([
        "import os, subprocess, sys",
        "subprocess.run(['pkill', '-f', 'server.py --state'])",  # matches media_server.py too
        "if os.path.exists(%r): os.remove(%r)" % (REMOTE_STATE, REMOTE_STATE),
        "log = open(%r, 'w')" % (REMOTE_DIR + "/server.log"),
        "subprocess.Popen([sys.executable, *%r], cwd=%r, stdout=log, stderr=subprocess.STDOUT,"
        " start_new_session=True)" % (args, REMOTE_DIR),
    ]), 120)

    # the server writes the state file once the tunnel URL is known, then loads its models before listening
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / "state.json"
        deadline = time.time() + tunnel_timeout
        while True:
            subprocess.run(["colab", "download", "-s", session, REMOTE_STATE, str(local)],
                           capture_output=True, timeout=120)
            if local.is_file() and local.stat().st_size:
                state = json.loads(local.read_text(encoding="utf-8"))
                break
            if time.time() > deadline:
                sys.exit("no tunnel URL after %d s; see %s/server.log on the session" % (tunnel_timeout, REMOTE_DIR))
            time.sleep(10)
    remote(session, "import os\nos.remove(%r)" % REMOTE_STATE, 120)

    state["session"] = session
    state["server"] = server
    state["client"] = CLIENT_ID
    STATE_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with os.fdopen(os.open(STATE_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(state, f)

    print("waiting for %s/health while the server loads its models" % state["url"])
    deadline = time.time() + READY_TIMEOUT
    while health(state["url"]) != 200:
        if time.time() > deadline:
            sys.exit("server not healthy after %d s; see %s/server.log on the session" % (READY_TIMEOUT, REMOTE_DIR))
        time.sleep(15)
    print("Colab %s server up: %s (session %s). Run down when the work is done." % (server, state["url"], session))


def status(session):
    state = load_state()
    if not state:
        print("no session file at %s" % STATE_PATH)
    else:
        code = health(state["url"])
        print("%s server %s: %s (session %s)" % (state.get("server", "speech"), state["url"],
                                                 "healthy" if code == 200 else "not reachable (%s)" % code,
                                                 state.get("session", "?")))
    print(colab("status", "-s", state.get("session", session) if state else session).strip())


def down(session, force):
    state = load_state()
    refuse_if_in_use(state, force, "stopping")
    session = state.get("session", session) if state else session
    print(colab("stop", "-s", session).strip())
    if STATE_PATH.is_file():
        STATE_PATH.unlink()
        print("deleted %s" % STATE_PATH)


def main():
    parser = argparse.ArgumentParser(description="Manage the Colab session for ASR and TTS, or image and video.")
    parser.add_argument("action", choices=["up", "status", "down"])
    parser.add_argument("--server", choices=list(SERVERS), default="speech",
                        help="speech runs server.py for ASR and TTS, media runs media_server.py (default speech)")
    parser.add_argument("--models", choices=["image", "video", "all"], default="all",
                        help="weights the media server loads (default all)")
    parser.add_argument("--force", action="store_true",
                        help="replace or stop the server even when another project folder used it recently")
    parser.add_argument("--session", default="scene-flow", help="colab session name (default scene-flow)")
    parser.add_argument("--gpu", default="T4", help="GPU for a new session (default T4)")
    args = parser.parse_args()
    if not shutil.which("colab"):
        sys.exit("colab CLI not found on PATH; install it and sign in, or start colab/server.py by hand")
    if args.action == "status":
        status(args.session)
        return
    with lock():
        if args.action == "up":
            up(args.session, args.gpu, args.server, args.models, args.force)
        else:
            down(args.session, args.force)


if __name__ == "__main__":
    main()
