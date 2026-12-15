"""Run the presenter shortcuts with the same grants as the manual CLI."""
import argparse
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

import demo
from runtime import NAMESPACE

REPO = Path(__file__).resolve().parents[1]


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


HTTP = build_opener(ProxyHandler({}), LocalOnly())


def settings():
    config = json.loads((REPO / "demo/config.example.json").read_text())
    local = REPO / ".local/demo.json"
    if local.exists():
        overrides = json.loads(local.read_text())
        demo.require(isinstance(overrides, dict) and overrides.keys() <= config.keys(),
                     "Check the keys in .local/demo.json against demo/config.example.json")
        config.update(overrides)
    for key in ("context", "grafana_namespace", "grafana_service"):
        value = config[key]
        demo.require(isinstance(value, str) and value.strip() and not value.startswith("-"), "Invalid " + key)
    demo.require(config["language"] in ("ja", "en"), "Use ja or en for language")
    ports = [config["chat_port"], config["grafana_port"]]
    demo.require(all(type(port) is int and 1024 <= port <= 65535 for port in ports)
                 and ports[0] != ports[1], "Choose two different ports between 1024 and 65535")
    return config


def check_port(port):
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as error:
            raise RuntimeError(f"Port {port} unavailable. Choose a free port in .local/demo.json.") from error


@contextmanager
def forward(context, namespace, service, port, path):
    command = ["kubectl", "--context", context, "-n", namespace, "port-forward",
               "--address=127.0.0.1", "svc/" + service, f"{port}:80"]
    url = f"http://127.0.0.1:{port}" + path
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL)
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            demo.require(process.poll() is None, f"Forwarding failed for {service}")
            try:
                with HTTP.open(url, timeout=2) as response:
                    content = response.read(524288)
                if path == "/chat-ui":
                    demo.require(b"Context Mesh Chat Demo" in content, "Unexpected Chat UI")
                else:
                    demo.require(json.loads(content)["database"] == "ok", "Grafana is unhealthy")
                break
            except OSError:
                time.sleep(0.25)
        else:
            raise RuntimeError(f"Readiness timeout for {service}")
        yield process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def ensure_dashboard(port):
    origin = f"http://127.0.0.1:{port}"
    api = origin + "/grafana/api/dashboards/"
    dashboard = json.loads((REPO / "config/observability/llm-dashboard.json").read_text())
    try:
        with HTTP.open(api + "uid/" + dashboard["uid"], timeout=4) as response:
            current = json.load(response)["dashboard"]
            demo.require(current["title"] == dashboard["title"], "Dashboard UID already in use")
            return
    except HTTPError as error:
        if error.code != 404:
            raise
    payload = json.dumps({"dashboard": dashboard, "overwrite": False}).encode()
    request = Request(api + "db", data=payload, headers={"Content-Type": "application/json", "Origin": origin})
    with HTTP.open(request, timeout=4) as response:
        demo.require(json.load(response)["uid"] == dashboard["uid"], "Dashboard import failed")


def current_run():
    try:
        return json.loads(demo.SESSION.read_text())["run"]
    except FileNotFoundError:
        return None


def present(config, session):
    context = config["context"]
    chat = config["chat_port"]
    grafana = config["grafana_port"]
    with ExitStack() as stack:
        ui = stack.enter_context(forward(context, NAMESPACE, "chat-ui", chat, "/chat-ui"))
        logs = stack.enter_context(forward(context, config["grafana_namespace"], config["grafana_service"],
                                           grafana, "/grafana/api/health"))
        try:
            ensure_dashboard(grafana)
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            print(f"Dashboard unavailable ({error}). Check the Grafana import in INSTRUCTIONS.")
        page = (REPO / "demo/index.html").as_uri()
        params = urlencode({"lang": config["language"], "chat": chat, "grafana": grafana})
        demo.require(current_run() == session["run"], "Session already closed")
        print("READY until", time.ctime(session["expires"] / 1000), flush=True)
        print(f"Chat http://127.0.0.1:{chat}/chat-ui   Grafana http://127.0.0.1:{grafana}/grafana/")
        try:
            subprocess.run(["open", page + "?" + params], check=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            print("Open in your browser:", page + "?" + params)
        print("Use synthetic data only. Press Enter to stop.", flush=True)
        while current_run() == session["run"] and time.time() * 1000 < session["expires"]:
            demo.require(ui.poll() is None and logs.poll() is None, "A port forward exited")
            if select.select([sys.stdin], [], [], 1)[0]:
                sys.stdin.readline()
                break


def interrupt(signum, frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "restore"])
    args = parser.parse_args()
    if args.action == "restore":
        with demo.session_lock(wait=True):
            if demo.SESSION.exists():
                context = json.loads(demo.SESSION.read_text())["context"]
            else:
                context = settings()["context"]
            demo.stop(context)
        return

    config = settings()
    context = config["context"]
    print(f"Starting the demo in {context}...", flush=True)
    check_port(config["chat_port"])
    check_port(config["grafana_port"])
    signals = (signal.SIGHUP, signal.SIGTERM, signal.SIGINT)
    for sig in signals:
        signal.signal(sig, interrupt)
    session = None
    try:
        with demo.session_lock():
            session = demo.start(context)
        present(config, session)
    except KeyboardInterrupt:
        print("Interrupted")
    finally:
        for sig in signals:
            signal.signal(sig, signal.SIG_IGN)
        if session:
            with demo.session_lock(wait=True):
                if current_run() == session["run"]:
                    demo.stop(context)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Demo error: {error}", file=sys.stderr)
        if demo.SESSION.exists():
            print("To end the session, use Restore.command.", file=sys.stderr)
        sys.exit(1)
