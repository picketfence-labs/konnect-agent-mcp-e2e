"""Open or revoke a three-hour synthetic demo in a dedicated Kubernetes context."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from runtime import APPS, NAMESPACE, STATE

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / ".local" / "sessions"
SESSION = ROOT / "current.json"
READ_STATE = """
const fs = require('node:fs');
const dir = '/run/e2e-validation/process/';
console.log(JSON.stringify({
  state: JSON.parse(fs.readFileSync(dir + 'state.json')),
  active: fs.existsSync(dir + 'active-grant.json')
}));
"""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def kube(context, *args, data=None):
    result = subprocess.run(["kubectl", "--context", context, "-n", NAMESPACE, *args],
                            input=data, capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"kubectl {args[0]} failed. Check context, Pod readiness and permissions.")
    return result.stdout


def state(context, name):
    return json.loads(kube(context, "exec", "deployment/" + name, "--", "node", "-e", READ_STATE))


def inspect(context, name):
    deployment = json.loads(kube(context, "get", "deployment", name, "-o", "json"))
    meta = deployment["metadata"]
    require(meta["labels"].get("app.kubernetes.io/part-of") == NAMESPACE
            and deployment["spec"]["replicas"] == 1, "Unexpected deployment " + name)
    require(not state(context, name)["active"], "Already running: " + name)
    return deployment


def renew(context, role, deployment, run):
    name = APPS[role]
    container = deployment["spec"]["template"]["spec"]["containers"][0]
    index = next(i for i, item in enumerate(container["env"]) if item["name"] == "E2E_VALIDATION_RUN_ID")
    patch = [
        {"op": "test", "path": "/metadata/resourceVersion", "value": deployment["metadata"]["resourceVersion"]},
        {"op": "replace", "path": f"/spec/template/spec/containers/0/env/{index}/value", "value": run},
    ]
    kube(context, "patch", "deployment", name, "--type=json", "-p", json.dumps(patch))
    kube(context, "rollout", "status", "deployment/" + name, "--timeout=100s")
    current = state(context, name)
    descriptor = current["state"]["descriptor"]
    require(descriptor["run_id"] == run and descriptor["role"] == role and not current["active"]
            and descriptor["max_requests"] is None and descriptor["max_usd"] is None,
            "Unexpected presentation runtime " + name)
    return descriptor


def control(context, descriptor, operation, **fields):
    request = dict(schema="e2e.runtime-control/v1", operation=operation, expected=descriptor, **fields)
    target = "deployment/" + APPS[descriptor["role"]]
    result = json.loads(kube(context, "exec", "-i", target, "--", "node",
                             "/app/shared/validation-runtime-client.mjs", STATE,
                             data=json.dumps(request).encode()))
    require(result["status"] == "PASS" and result["operation"] == operation, operation)
    return result


def ledger(run, action, *args):
    command = ["node", str(HERE / "stage-grant.mjs"), action, "--execute",
               "--directory", str(ROOT / run), "--run-id", run, *args]
    result = subprocess.run(command, capture_output=True, timeout=15)
    require(result.returncode == 0, f"Stage ledger {action} failed")


def issue(session, descriptor):
    run = session["run"]
    role = descriptor["role"]
    nonce = uuid.uuid4().hex
    handoff = control(session["context"], descriptor, "handoff", nonce=nonce)["handoff"]
    request = ROOT / run / (role + ".json")
    grant = ROOT / run / ("grant-" + role + ".json")
    request.write_text(json.dumps(handoff, ensure_ascii=False, separators=(",", ":")))
    ledger(run, "issue", "--request-file", str(request), "--grant-file", str(grant),
           "--stage", "SHOW", "--handoff-nonce", nonce, "--cost-profile", "gemini-flash",
           "--expires-at", str(session["expires"]))
    result = control(session["context"], descriptor, "deliver", nonce=nonce,
                     state_sha256=handoff["state_sha256"], grant=json.loads(grant.read_bytes()))
    require(result["grant_sha256"] == hashlib.sha256(grant.read_bytes()).hexdigest(), "Grant mismatch")


def stop(context):
    if not SESSION.exists():
        require(not any(state(context, name)["active"] for name in APPS.values()),
                "Active session belongs to another checkout. Stop it there.")
        print("STOPPED")
        return
    session = json.loads(SESSION.read_text())
    require(session["context"] == context, "Use the context that started this session")
    errors = []
    try:
        ledger(session["run"], "stop")
    except Exception as error:
        errors.append(str(error))
    for descriptor in reversed(session["targets"]):
        name = APPS[descriptor["role"]]
        try:
            current = state(context, name)
            if current["state"]["descriptor"] == descriptor and (
                    current["active"] or not current["state"]["checkpoint"]["stopped"]):
                require(control(context, descriptor, "revoke")["grant_absent"], "Grant still present")
            require(not state(context, name)["active"], "Grant still present")
        except Exception as error:
            errors.append(f"{name}: {error}")
    require(not errors, "Retry stop. " + " / ".join(errors))
    SESSION.unlink()
    print("STOPPED")


def start(context):
    require(not SESSION.exists(), "Stop the previous session first")
    deployments = {role: inspect(context, name) for role, name in APPS.items()}
    run = uuid.uuid4().hex
    targets = [renew(context, role, deployment, run) for role, deployment in deployments.items()]
    (ROOT / run).mkdir(mode=0o700)
    ledger(run, "init")
    session = dict(context=context, run=run, targets=targets, expires=int(time.time() * 1000) + 10800000)
    pending = SESSION.with_suffix(".tmp")
    pending.write_text(json.dumps(session))
    pending.replace(SESSION)
    try:
        for target in targets:
            issue(session, target)
    except BaseException:
        stop(context)
        raise
    return session


@contextmanager
def session_lock(*, wait=False):
    os.umask(0o077)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (ROOT / "session.lock").open("a") as lock:
        try:
            mode = fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB
            fcntl.flock(lock, mode)
        except BlockingIOError:
            raise RuntimeError("A session operation is in progress. Try again shortly.") from None
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "status", "stop"])
    parser.add_argument("--context", required=True)
    args = parser.parse_args()
    require(args.context.strip(), "Specify a dedicated context")
    with session_lock():
        if args.action == "status":
            for name in APPS.values():
                current = state(args.context, name)
                print(name, "grant_present", current["active"], current["state"]["checkpoint"])
            if SESSION.exists():
                print("Expiry", time.ctime(json.loads(SESSION.read_text())["expires"] / 1000))
        elif args.action == "start":
            session = start(args.context)
            print("READY until", time.ctime(session["expires"] / 1000))
        else:
            stop(args.context)


if __name__ == "__main__":
    main()
