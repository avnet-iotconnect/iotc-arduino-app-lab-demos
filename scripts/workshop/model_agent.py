#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
"""Model installer for workshop boards: puts an Edge Impulse model in use without Arduino App Lab.

An attendee who trained a model in Edge Impulse Studio gives the app the project's API key (on the app's page,
or with the /IOTCONNECT command install-model). The app passes it here, and this service

  1. asks Edge Impulse which project the key belongs to (unless the project id came with it),
  2. has the board's App Lab service build, download and install the model
     (PUT /v1/models/ei/projects/<id> of arduino-app-cli's daemon, the call App Lab itself uses),
  3. selects the model for the app's brick, and stops and starts the app.

It runs on the board itself, not in an app container, as the board's user: scripts/workshop/board_prep.sh
installs it as the systemd service iotc-model-agent. It listens on the Docker bridge address only, so the apps
on the board can reach it and the Wi-Fi network cannot. The API key is used for the two requests above and is
neither stored nor logged.

  GET  /status    {"job", "state": idle|working|done|failed, "step", "message", "model_id", "model_name", ...}
  POST /install   {"api_key": "ei_...", "project_id": 123 (optional), "impulse_id": 1 (optional)}
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BIND = os.environ.get("AGENT_BIND", "172.17.0.1")  # the Docker bridge: reachable from app containers only
PORT = int(os.environ.get("AGENT_PORT", "8898"))
APPLAB_API = os.environ.get("AGENT_APPLAB_API", "http://127.0.0.1:8800").rstrip("/")
EI_API = os.environ.get("AGENT_EI_API", "https://studio.edgeimpulse.com/v1").rstrip("/")
CLI = os.environ.get("AGENT_CLI", "arduino-app-cli")
APPS_DIR = os.environ.get("ARDUINO_APP_CLI__APPS_DIR", os.path.expanduser("~/ArduinoApps"))
APP = os.environ.get("AGENT_APP", "visual-inspection")
BRICK = os.environ.get("AGENT_BRICK", "arduino:visual_anomaly_detection")
# Edge Impulse builds the deployment on the first request. The board's service waits up to 20 minutes for that
# and then downloads; it drops the install if the one who asked gives up first.
BUILD_TIMEOUT_S = 1800
CLI_TIMEOUT_S = 300
API_KEY = re.compile(r"ei_[0-9A-Za-z]{16,128}")

_lock = threading.Lock()
_status = {"job": 0, "state": "idle", "step": "", "message": "", "model_id": "", "model_name": "",
           "app": APP, "started": None, "ended": None}


class InstallError(Exception):
    """A failure with a message meant for the person who asked for the install."""


class ModelInUse(InstallError):
    """The board refuses to replace a model that the running app is using."""


def log(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def status():
    with _lock:
        return dict(_status)


def update(**changes):
    with _lock:
        _status.update(changes)
    if changes.get("step"):
        log("step: %s" % changes["step"])


def http_json(method, url, api_key, body=None, timeout=30):
    """(HTTP status, parsed JSON or {}) of a request that carries the Edge Impulse key in x-api-key."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/json")
    req.add_header("x-api-key", api_key)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            code, raw = resp.status, resp.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    except (urllib.error.URLError, OSError) as e:
        raise InstallError("No answer from %s (%s)" % (url.split("/v1")[0], getattr(e, "reason", e)))
    try:
        parsed = json.loads(raw.decode("utf-8", "replace") or "{}")
    except ValueError:
        parsed = {}
    return code, parsed if isinstance(parsed, dict) else {}


def find_project(api_key):
    """Id and name of the Edge Impulse project a project API key belongs to."""
    code, out = http_json("GET", EI_API + "/api/projects", api_key)
    if code in (401, 403) or (code == 200 and out.get("success") is False):
        raise InstallError("Edge Impulse did not accept the API key. Copy it again from Dashboard > Keys.")
    projects = [p for p in (out.get("projects") or []) if isinstance(p, dict) and p.get("id")]
    if code != 200 or not projects:
        raise InstallError("Edge Impulse did not name a project for this key (HTTP %s). "
                           "Give the project id as well: it is the number in the Studio address." % code)
    return int(projects[0]["id"]), str(projects[0].get("name") or "")


def applab_install(project_id, impulse_id, api_key):
    """Has the board's App Lab service install the model. Returns (model id, model name)."""
    url = "%s/v1/models/ei/projects/%d" % (APPLAB_API, project_id)
    code, out = http_json("PUT", url, api_key, {"impulse_id": impulse_id}, timeout=BUILD_TIMEOUT_S)
    if code == 200:
        bricks = out.get("brick_ids")
        if isinstance(bricks, list) and BRICK not in bricks:
            raise InstallError("Project %d is not a visual anomaly detection project, so this app cannot use its "
                               "model. Its learning block must be Visual Anomaly Detection - FOMO-AD." % project_id)
        return out.get("id_decoded") or "ei-model-%d-%d" % (project_id, impulse_id), out.get("name") or ""
    details = str(out.get("details") or "")
    if "in use" in details:
        raise ModelInUse(details)
    if code == 401 or code == 403:
        raise InstallError("Edge Impulse did not accept the API key for project %d." % project_id)
    if "incomplete impulse" in details:
        raise InstallError("Project %d has no trained model yet: train it in Edge Impulse Studio first." % project_id)
    if code == 507:
        raise InstallError("Not enough free space on the board for the model.")
    raise InstallError("The board could not install the model (HTTP %s%s)" % (code, ": " + details if details else ""))


def cli(*args, check=True):
    try:
        p = subprocess.run([CLI] + list(args), capture_output=True, text=True, timeout=CLI_TIMEOUT_S)
    except FileNotFoundError:
        raise InstallError("%s not found on the board" % CLI)
    except subprocess.TimeoutExpired:
        raise InstallError("'%s %s' did not finish" % (CLI, " ".join(args[:2])))
    if check and p.returncode != 0:
        tail = (p.stderr or p.stdout).strip().splitlines()[-1:] or [""]
        raise InstallError("'%s %s' failed: %s" % (CLI, " ".join(args[:2]), tail[0][:200]))
    return p.returncode == 0


def run_install(job, api_key, project_id, impulse_id):
    app_dir = os.path.join(APPS_DIR, APP)
    stopped = False
    try:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", APP) or not os.path.isfile(os.path.join(app_dir, "app.yaml")):
            raise InstallError("The app %s is not on this board" % APP)
        if not project_id:
            update(step="Asking Edge Impulse which project the key belongs to")
            project_id, name = find_project(api_key)
            update(model_name=name)

        update(step="Edge Impulse is building the model for this board, then the board downloads it")
        try:
            model_id, name = applab_install(project_id, impulse_id, api_key)
        except ModelInUse:
            # The app runs an earlier build of this very model: the board replaces it only while the app is stopped.
            update(step="Stopping the app to replace the model it is running")
            cli("app", "stop", app_dir, check=False)
            stopped = True
            update(step="Edge Impulse is building the model for this board, then the board downloads it")
            model_id, name = applab_install(project_id, impulse_id, api_key)
        update(model_id=model_id, model_name=name or status()["model_name"])

        update(step="Selecting the model for the app")
        cli("app", "brick", "config", app_dir, BRICK, "--model", model_id)

        # A stop and a start, not a restart: the model runner must come up again with the new model.
        update(step="Restarting the app with the new model")
        if not stopped:
            cli("app", "stop", app_dir, check=False)
            stopped = True
        cli("app", "start", app_dir)
        stopped = False
        update(state="done", step="", ended=time.time(),
               message="Model '%s' is installed and in use" % (status()["model_name"] or model_id))
        log("job %s done: %s" % (job, model_id))
    except InstallError as e:
        update(state="failed", step="", message=str(e), ended=time.time())
        log("job %s failed: %s" % (job, e))
    except Exception as e:  # noqa: BLE001 - the service must survive whatever a job runs into
        update(state="failed", step="", message="Unexpected error: %r" % (e,), ended=time.time())
        log("job %s failed: %r" % (job, e))
    finally:
        if stopped:  # never leave the board without its app
            cli("app", "start", app_dir, check=False)


def start_install(body):
    """Validates a request and starts the job. Returns (HTTP status, reply)."""
    api_key = str(body.get("api_key") or "").strip()
    if not API_KEY.fullmatch(api_key):
        return 400, {"error": "That is not an Edge Impulse API key: it starts with ei_ (Dashboard > Keys)."}
    try:
        project_id = int(body.get("project_id") or 0)
        impulse_id = int(body.get("impulse_id") or 1)
    except (TypeError, ValueError):
        return 400, {"error": "The project id and the impulse id must be numbers."}
    if project_id < 0 or impulse_id < 1:
        return 400, {"error": "The project id and the impulse id must be positive numbers."}
    with _lock:
        if _status["state"] == "working":
            return 409, {"error": "An install is already running on this board: %s" % _status["step"]}
        job = max(int(time.time()), int(_status["job"]) + 1)  # a number of its own, also after a restart of this service
        _status.update({"job": job, "state": "working", "step": "Starting", "message": "", "model_id": "",
                        "model_name": "", "started": time.time(), "ended": None})
    log("job %s: install requested (project %s, impulse %s)" % (job, project_id or "from the key", impulse_id))
    threading.Thread(target=run_install, args=(job, api_key, project_id, impulse_id), daemon=True).start()
    return 202, status()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # the default log line is not needed; requests never carry the key in the URL
        pass

    def _send(self, code, body):
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.split("?")[0] == "/status":
            return self._send(200, status())
        self._send(404, {"error": "unknown path"})

    def do_POST(self):
        if self.path.split("?")[0] != "/install":
            return self._send(404, {"error": "unknown path"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}") if 0 < length <= 4096 else {}
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        self._send(*start_install(body))


def main():
    # The Docker bridge may not be up yet when the board boots: keep trying.
    while True:
        try:
            server = ThreadingHTTPServer((BIND, PORT), Handler)
            break
        except OSError as e:
            log("cannot listen on %s:%s yet (%s), trying again in 5 s" % (BIND, PORT, e))
            time.sleep(5)
    log("model installer for app '%s' listening on %s:%s" % (APP, BIND, PORT))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
