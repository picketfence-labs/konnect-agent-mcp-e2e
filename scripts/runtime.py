"""Print the Chat UI and two Guide deployments and services as a Kubernetes List."""
import argparse
import json
import uuid
from urllib.parse import urlsplit

NAMESPACE = "agent-mcp-lab"
GATEWAY = f"http://e2e-ai-gateway.{NAMESPACE}.svc.cluster.local:8000"
STATE = "/run/e2e-validation/process"
APPS = {"insurance": "insurance-guide", "weather": "weather-guide", "ui": "chat-ui"}


def environment(role, run_id, mcp_url):
    values = {
        "E2E_VALIDATION_RUN_ID": run_id,
        "E2E_VALIDATION_STAGE_LEDGER": "1",
        "E2E_VALIDATION_CONTROL": "1",
        "E2E_VALIDATION_STATE_DIRECTORY": STATE,
        "E2E_VALIDATION_GRANT_FILE": STATE + "/active-grant.json",
        "E2E_PRESENTATION": "1",
        "E2E_BODY_LOG_ENABLED": "true",
        "E2E_OTEL_ENABLED": "true",
        "E2E_OTLP_TRACES_URL": f"http://e2e-alloy.{NAMESPACE}.svc.cluster.local:4318/v1/traces",
    }
    if role == "ui":
        values.update(LLM_PROVIDER="openai-compatible", CHAT_EXECUTION_MODE="a2a",
                      OPENAI_COMPATIBLE_BASE_URL=GATEWAY + "/e2e/llm/v1",
                      OPENAI_COMPATIBLE_MODEL="e2e-chat", OPENAI_COMPATIBLE_INCLUDE_USAGE="true",
                      A2A_GATEWAY_BASE_URL=GATEWAY)
        keys = ["OPENAI_COMPATIBLE_HEADERS_JSON", "A2A_HEADERS_JSON"]
    else:
        values.update(AGENT_MODE="live", GUIDE_ROLE=role, GUIDE_LLM_MODEL="e2e-chat",
                      AGENT_PUBLIC_BASE_URL=GATEWAY + "/e2e/agents/" + role,
                      GUIDE_LLM_BASE_URL=GATEWAY + "/e2e/llm/v1", GUIDE_MCP_URL=mcp_url)
        keys = ["GUIDE_LLM_HEADERS_JSON", "GUIDE_MCP_HEADERS_JSON"]
    env = [{"name": name, "value": value} for name, value in values.items()]
    env.append({"name": "POD_UID", "valueFrom": {"fieldRef": {"fieldPath": "metadata.uid"}}})
    for key in keys:
        ref = {"name": "e2e-runtime-" + role, "key": key, "optional": key == "GUIDE_MCP_HEADERS_JSON"}
        env.append({"name": key, "valueFrom": {"secretKeyRef": ref}})
    return env


def resources(role, name, run_id, mcp_url):
    ui = role == "ui"
    port = 3000 if ui else 8000
    labels = {"app": name, "app.kubernetes.io/part-of": NAMESPACE}
    metadata = {"name": name, "namespace": NAMESPACE, "labels": labels}
    container = {
        "name": name,
        "image": "agent-lab-ui:local" if ui else "agent-lab-guide:local",
        "imagePullPolicy": "Never",
        "env": environment(role, run_id, mcp_url),
        "ports": [{"containerPort": port}],
        "readinessProbe": {"httpGet": {"path": "/chat-ui" if ui else "/health", "port": port},
                           "periodSeconds": 3, "timeoutSeconds": 2},
        "securityContext": {"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True,
                            "capabilities": {"drop": ["ALL"]}},
        "volumeMounts": [{"name": "state", "mountPath": "/run/e2e-validation"},
                         {"name": "tmp", "mountPath": "/tmp"}],
    }
    pod = {
        "automountServiceAccountToken": False, "enableServiceLinks": False,
        "securityContext": {"runAsNonRoot": True, "runAsUser": 10001, "runAsGroup": 10001,
                            "fsGroup": 10001, "seccompProfile": {"type": "RuntimeDefault"}},
        "containers": [container],
        "volumes": [{"name": "state", "emptyDir": {"medium": "Memory", "sizeLimit": "16Mi"}},
                    {"name": "tmp", "emptyDir": {"sizeLimit": "64Mi"}}],
    }
    yield {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": metadata,
           "spec": {"replicas": 1, "strategy": {"type": "Recreate"}, "selector": {"matchLabels": labels},
                    "template": {"metadata": {"labels": labels}, "spec": pod}}}
    yield {"apiVersion": "v1", "kind": "Service", "metadata": metadata,
           "spec": {"selector": labels, "ports": [{"port": 80 if ui else port, "targetPort": port}]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp-url", required=True)
    args = parser.parse_args()
    url = urlsplit(args.mcp_url)
    if (url.scheme not in ("http", "https") or not (url.hostname or "").endswith(".svc.cluster.local")
            or not url.path.startswith("/mcp/") or url.username or url.password or url.query or url.fragment):
        parser.error("Expected a cluster service URL with /mcp/<interface> and no credentials")
    run_id = uuid.uuid4().hex
    items = [item for role, name in APPS.items() for item in resources(role, name, run_id, args.mcp_url)]
    print(json.dumps({"apiVersion": "v1", "kind": "List", "items": items}, indent=2))
