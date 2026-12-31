# SPDX-FileCopyrightText: Copyright (C) ARDUINO SRL (http://www.arduino.cc)
#
# SPDX-License-Identifier: MPL-2.0
#
# Visual inspection: the Arduino "Concrete Crack Detector" example adapted to a pass/fail inspection station.
# A visual anomaly model trained on pictures of normal items flags whatever differs from them. What the items
# are is a "use case": a folder of sample pictures and the words the page uses for them. Two come with the
# example, kit trays and blood cells, and the one in use is chosen on the page or from /IOTCONNECT. Every
# inspection is a pass/fail record for the current lot, published to /IOTCONNECT with the lot's running totals.

import base64
import io
import json
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

from arduino.app_utils import *
from arduino.app_bricks.web_ui import WebUI
from arduino.app_bricks.visual_anomaly_detection import VisualAnomalyDetection
from arduino.app_utils.image import draw_anomaly_markers

# ---- IOTCONNECT Relay (App Lab TCP bridge) ----
from iotc_relay_client import IoTConnectRelayClient

RELAY_ENDPOINT = "tcp://172.17.0.1:8899"
RELAY_CLIENT_ID = "visual_inspection"
UNOQ_DEMO_NAME = "visual-inspection"

MAX_LOT_ID_LEN = 32
MAX_IMAGE_NAME_LEN = 64
MAX_IMAGE_SIDE_PX = 1024  # larger pictures are scaled down before inference and before the result is drawn
MAX_CELLS_IN_TELEMETRY = 10  # the anomaly grid can hold hundreds of cells: the cloud gets the worst ones
RESULT_JPEG_QUALITY = 85
MODEL_INFO_ATTEMPTS = 6  # the model runner can take a while to start; the brick itself retries each request
MODEL_INFO_RETRY_S = 5
REPEATED_COMMAND_S = 0.5  # the relay service hands every cloud command to an app twice, one right after the other
RELAY_KEEPALIVE_S = 25  # the relay service drops an app it has not heard from for 60 seconds

APP_DIR = Path(__file__).resolve().parent.parent
SAMPLES_DIR = APP_DIR / "assets" / "samples"
SAMPLE_SUFFIXES = {".jpg", ".jpeg", ".png"}
CHOICE_FILE = APP_DIR / "data" / "use_case"  # remembers the use case across restarts

# ---- Model installer (boards prepared for a workshop) ----
# scripts/workshop/model_agent.py runs on the board itself and installs a model from an Edge Impulse project API
# key, so that a model can be put in use without App Lab. A board without it simply does not offer this.
MODEL_AGENT_URL = "http://172.17.0.1:8898"
MODEL_AGENT_POLL_S = 2
MODEL_JOB_FILE = APP_DIR / "data" / "model_job"  # the last install whose outcome was reported to the cloud
REPORT_ATTEMPTS = 5  # right after a start the relay may not be connected yet
REPORT_RETRY_S = 3

# ---- Use cases ----
# Every folder of assets/samples that holds a usecase.json is a use case: the folder name is its id, the pictures
# in it are its samples, and usecase.json replaces any of the words below. See assets/samples/README.md.
USE_CASE_FILE = "usecase.json"
USE_CASE_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,23}")
WORDING = {
    "title": "Visual inspection",  # page title
    "item": "item",  # what one picture shows, singular
    "normal": "normal items",  # what the model was trained on, plural
    "lot": "Lot",  # what a run of inspections is counted against
    "default_lot": "LOT-0001",
    "pass": "PASS",  # verdict when nothing is flagged
    "fail": "FAIL",  # verdict when something is flagged
    "failed": "rejected",  # "a tray is rejected when ..."
    "inspected": "Inspected",  # the three totals
    "rejected": "Rejected",
    "yield": "Yield",
    "notice": "",  # a line under the title
    "model_hint": "",  # what the model's name should contain ("cell, Track B"); the page warns when it has none
}
MAX_WORDING_LEN = {"notice": 200, "default_lot": MAX_LOT_ID_LEN}
DEFAULT_WORDING_LEN = 40
GENERIC_USE_CASE = "inspection"  # used when assets/samples has no use case folder: its samples are in assets/samples


class InspectionError(Exception):
    """An inspection or a command that could not be carried out; the message is shown to the operator."""


def clean_text(value, limit):
    return " ".join(str(value).split())[:limit]


_reported = set()  # use cases whose usecase.json was reported as unusable


def load_use_cases():
    """The use cases found in assets/samples, in display order: {id: {"wording", "order", "folder", "url"}}."""
    found = []
    folders = sorted(p for p in SAMPLES_DIR.iterdir() if p.is_dir()) if SAMPLES_DIR.is_dir() else []
    for folder in folders:
        definition = folder / USE_CASE_FILE
        if not definition.is_file() or not USE_CASE_ID.fullmatch(folder.name):
            continue
        try:
            data = json.loads(definition.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("it must hold a JSON object")
        except (OSError, ValueError) as e:
            if folder.name not in _reported:  # the folders are read on every page update: say it once
                _reported.add(folder.name)
                print(f"Use case '{folder.name}': {USE_CASE_FILE} not usable ({e}), default wording used")
            data = {}
        wording = dict(WORDING, title=folder.name)
        for key in WORDING:
            if isinstance(data.get(key), (str, int, float)) and not isinstance(data.get(key), bool):
                text = clean_text(data[key], MAX_WORDING_LEN.get(key, DEFAULT_WORDING_LEN))
                if text or key == "notice":
                    wording[key] = text
        order = data.get("order")
        order = float(order) if isinstance(order, (int, float)) and not isinstance(order, bool) else 1000.0
        found.append((order, folder.name, {"wording": wording, "folder": folder, "url": f"samples/{folder.name}/"}))

    if not found:
        return {GENERIC_USE_CASE: {"wording": dict(WORDING), "folder": SAMPLES_DIR, "url": "samples/"}}
    return {name: case for _, name, case in sorted(found, key=lambda entry: entry[:2])}


def saved_choice():
    try:
        return CHOICE_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def save_choice(use_case):
    try:
        CHOICE_FILE.parent.mkdir(parents=True, exist_ok=True)
        CHOICE_FILE.write_text(use_case + "\n", encoding="utf-8")
    except OSError as e:
        print(f"Use case not saved ({e}): after a restart the app starts with the first one again")


anomaly_detection = VisualAnomalyDetection()
ui = WebUI()

_cases = load_use_cases()
_start_case = saved_choice() if saved_choice() in _cases else next(iter(_cases))

# State shared by the web UI thread and the /IOTCONNECT command thread.
_lock = threading.Lock()
_inspect_lock = threading.Lock()  # one inference at a time, so the totals follow the order of the results
_use_case = _start_case
_lot_id = _cases[_start_case]["wording"]["default_lot"]
_threshold = 0.0  # 0 = fail on any region the model flags; above 0 = fail when the max score reaches it
_model = {}  # name, input size and threshold of the model in use, once the runner has reported them
_model_asked_after_inspection = False
_inspected = 0
_rejected = 0
_last = None  # summary of the last inspection of this lot
_announced = False
_install = None  # the model installer's last status; None on a board without the installer
_follow_lock = threading.Lock()  # one thread follows an install

print(f"Use cases: {', '.join(_cases)}; starting with '{_start_case}'")


# ---- Helpers ----

def to_float(value, default=0.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if number == number and abs(number) != float("inf") else default


def current_case():
    """(id, definition) of the use case in use. If its folder was removed, the first remaining one takes over."""
    global _use_case
    cases = load_use_cases()
    with _lock:
        if _use_case not in cases:
            _use_case = next(iter(cases))
        return _use_case, cases[_use_case]


def list_samples(case):
    folder = case["folder"]
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SAMPLE_SUFFIXES)


def snapshot():
    use_case, _ = current_case()
    with _lock:
        passed = _inspected - _rejected
        return {
            "use_case": use_case,
            "lot_id": _lot_id,
            "threshold": _threshold,
            "model_name": _model.get("name"),
            "model_input": _model.get("input"),
            "model_threshold": _model.get("threshold"),
            "inspected_count": _inspected,
            "reject_count": _rejected,
            "yield_pct": round(100.0 * passed / _inspected, 1) if _inspected else 100.0,
            "last": _last,
        }


def ui_state():
    state = snapshot()
    cases = load_use_cases()
    case = cases.get(state["use_case"]) or next(iter(cases.values()))
    state["use_cases"] = [{"id": name, "title": c["wording"]["title"]} for name, c in cases.items()]
    state["wording"] = case["wording"]
    state["samples"] = list_samples(case)
    state["samples_url"] = case["url"]
    state["installer"] = installer_view()
    return state


def installer_view():
    """What the page shows of the model installer."""
    with _lock:
        status = dict(_install) if _install is not None else None
    if status is None:
        return {"available": False}
    return {
        "available": True,
        "state": status.get("state") or "idle",
        "step": status.get("step") or "",
        "message": status.get("message") or "",
    }


def send_telemetry(status, extra=None):
    state = snapshot()
    payload = {
        "UnoQdemo": UNOQ_DEMO_NAME,
        "status": status,
        "use_case": state["use_case"],
        "lot_id": state["lot_id"],
        "inspected_count": state["inspected_count"],
        "reject_count": state["reject_count"],
        "yield_pct": state["yield_pct"],
        "threshold": float(state["threshold"]),
    }
    if state["model_name"]:
        payload["model_name"] = state["model_name"]
    if extra:
        payload.update(extra)
    print("IOTCONNECT send:", payload)
    ok = relay.send_telemetry(payload)
    print("IOTCONNECT send result:", ok)
    return ok


def publish_state(status, extra=None):
    """Tells the web UI and the cloud about a change made from either side."""
    ui.send_message("state", ui_state())
    send_telemetry(status, extra)


# ---- The model in use ----

def read_model_info():
    """Name, input size and built-in threshold of the model, as the page shows them. None until the runner answers."""
    try:
        info = VisualAnomalyDetection.get_model_info()
    except Exception as e:
        print(f"Model information not available: {e}")
        return None
    if info is None:
        return None

    model = {}
    name = getattr(info, "name", None)
    if name:
        model["name"] = clean_text(name, 64)
    width, height = getattr(info, "image_input_width", -1), getattr(info, "image_input_height", -1)
    if isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0:
        model["input"] = f"{width} x {height}"
    for entry in getattr(info, "thresholds", None) or []:
        if isinstance(entry, dict) and "min_anomaly_score" in entry:
            model["threshold"] = to_float(entry["min_anomaly_score"], None)
            break
    return model


def learn_model(attempts):
    """Asks the runner which model it runs and, once it answers, shows it on the page."""
    global _model
    for attempt in range(attempts):
        model = read_model_info()
        if model is not None:
            with _lock:
                changed, _model = model != _model, model
            if changed:
                print(f"Model in use: {model}")
                ui.send_message("state", ui_state())
            return
        if attempt + 1 < attempts:
            time.sleep(MODEL_INFO_RETRY_S)


# ---- A model of your own, without App Lab ----

def agent_call(path, body=None, timeout=5):
    """Asks the model installer on the board. Returns (HTTP status, reply), or None when it does not answer."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(MODEL_AGENT_URL + path, data=data, method="POST" if data else "GET")
    if data:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            code, raw = response.status, response.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    except OSError:
        return None
    try:
        reply = json.loads(raw or b"{}")
    except ValueError:
        reply = {}
    return code, reply if isinstance(reply, dict) else {}


def note_install(status):
    """Keeps the installer's status and shows a change on the page."""
    global _install
    with _lock:
        changed, _install = status != _install, status
    if changed:
        ui.send_message("model_install", installer_view())


def read_text(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def follow_install():
    """Follows the installer until its job has ended, then reports the outcome to the cloud, once.

    A successful install ends with the installer restarting this app, so its outcome is usually reported by the
    app's next start. The job number kept in data/model_job tells whether it has been reported.
    """
    if not _follow_lock.acquire(blocking=False):
        return
    try:
        while True:
            answer = agent_call("/status")
            if answer is None or answer[0] != 200:
                return  # this board has no installer
            status = answer[1]
            note_install(status)
            if status.get("state") != "working":
                break
            time.sleep(MODEL_AGENT_POLL_S)

        job = str(status.get("job") or "")
        if status.get("state") not in ("done", "failed") or not job or job == read_text(MODEL_JOB_FILE):
            return
        try:
            MODEL_JOB_FILE.parent.mkdir(parents=True, exist_ok=True)
            MODEL_JOB_FILE.write_text(job + "\n", encoding="utf-8")
        except OSError as e:
            print(f"Model install {job} not noted ({e}): it may be reported again after a restart")
        if status["state"] == "done":
            learn_model(MODEL_INFO_ATTEMPTS)  # the record names the new model
            report, extra = "model", None
        else:
            print(f"Model install failed: {status.get('message')}")
            report, extra = "error", {"input_type": "model"}
        for attempt in range(REPORT_ATTEMPTS):
            if send_telemetry(report, extra):
                break
            if attempt + 1 < REPORT_ATTEMPTS:
                time.sleep(REPORT_RETRY_S)
    finally:
        _follow_lock.release()


def install_model(api_key, project_id=""):
    """Hands an Edge Impulse project API key to the installer on the board. The key is neither kept nor printed."""
    api_key = str(api_key or "").strip()
    project_id = str(project_id or "").strip()
    if not api_key:
        raise InspectionError("No Edge Impulse API key given")
    if project_id and not project_id.isdigit():
        raise InspectionError("The project id is a number")
    body = {"api_key": api_key}
    if project_id:
        body["project_id"] = int(project_id)
    answer = agent_call("/install", body, timeout=10)
    if answer is None:
        raise InspectionError("This board has no model installer: install the model from App Lab")
    code, reply = answer
    if code != 202:
        raise InspectionError(clean_text(reply.get("error") or f"The installer refused the request (HTTP {code})", 300))
    print("Model install started")
    note_install(reply)
    send_telemetry("installing")
    threading.Thread(target=follow_install, daemon=True).start()


def split_install_argument(text):
    """The API key and, if given, the project id from the parameter of the install-model command, in any order."""
    parts = [part for part in re.split(r"[\s,;]+", str(text or "")) if part]
    api_key = next((part for part in parts if part.startswith("ei_")), "")
    project_id = next((part for part in parts if part.isdigit()), "")
    return api_key, project_id


# ---- Inspection ----

def judge(results, threshold):
    """Decides pass or fail from the brick's result.

    The model returns the grid cells whose score is over the threshold it was built with, plus the max and mean
    score of the whole image. With `threshold` 0 the item fails when the model returned any cell. With a threshold
    above 0 the item fails when the max score reaches it, and only the cells reaching it are marked: this can be
    stricter or more tolerant than the model's own threshold.

    Returns (failed, flagged_cells, max_score, mean_score).
    """
    cells = [c for c in (results.get("detection") or []) if isinstance(c, dict)]
    scores = [to_float(c.get("score")) for c in cells]

    max_score = results.get("anomaly_max_score")
    max_score = to_float(max_score) if max_score is not None else max(scores, default=0.0)
    mean_score = results.get("anomaly_mean_score")
    mean_score = to_float(mean_score) if mean_score is not None else (sum(scores) / len(scores) if scores else 0.0)

    if threshold > 0:
        flagged = [c for c in cells if to_float(c.get("score")) >= threshold]
        failed = max_score >= threshold
    else:
        flagged = cells
        failed = bool(cells)
    return failed, flagged, max_score, mean_score


def worst_cells(cells):
    """The highest-scoring cells as compact dicts for the `detections_json` telemetry field."""
    out = []
    for cell in sorted(cells, key=lambda c: to_float(c.get("score")), reverse=True)[:MAX_CELLS_IN_TELEMETRY]:
        item = {"score": round(to_float(cell.get("score")), 2)}
        box = cell.get("bounding_box_xyxy")
        if isinstance(box, (list, tuple)) and len(box) >= 4:
            x1, y1, x2, y2 = (to_float(v) for v in box[:4])
            item.update({"x": int(x1), "y": int(y1), "w": int(max(0.0, x2 - x1)), "h": int(max(0.0, y2 - y1))})
        out.append(item)
    return out


def inspect_image(image_bytes, input_type, image_name):
    """Runs one inspection and counts it in the lot.

    Returns (summary, telemetry, result_image_b64). Raises InspectionError when the image cannot be read or the
    model gives no result; such an attempt is not counted.
    """
    global _inspected, _rejected, _last, _model_asked_after_inspection

    try:
        image = Image.open(io.BytesIO(image_bytes))
        image = ImageOps.exif_transpose(image).convert("RGB")  # phone photos carry their rotation in EXIF
        image.thumbnail((MAX_IMAGE_SIDE_PX, MAX_IMAGE_SIDE_PX))
    except Exception as e:
        raise InspectionError(f"Not a readable image: {e}") from e

    image_name = str(image_name or "image")[:MAX_IMAGE_NAME_LEN]

    with _inspect_lock:
        started = time.time()
        results = anomaly_detection.detect(image)
        elapsed_ms = int((time.time() - started) * 1000)
        if results is None:
            raise InspectionError("The model returned no result")

        with _lock:
            threshold = _threshold
            ask_model = not _model and not _model_asked_after_inspection
            _model_asked_after_inspection = True
        failed, flagged, max_score, mean_score = judge(results, threshold)

        summary = {
            "result": "fail" if failed else "pass",
            "image_name": image_name,
            "input_type": input_type,
            "detection_count": len(flagged),
            "anomaly_max_score": round(max_score, 3),
            "anomaly_mean_score": round(mean_score, 3),
            "processing_time_ms": elapsed_ms,
        }
        with _lock:
            _inspected += 1
            if failed:
                _rejected += 1
            _last = summary

    print(f"Inspection: {summary}")
    if ask_model:
        # The runner answered an inference, so it can say which model it runs. Not worth delaying the result for.
        threading.Thread(target=learn_model, args=(1,), daemon=True).start()

    marked = draw_anomaly_markers(image, {**results, "detection": flagged}) or image
    buffer = io.BytesIO()
    marked.convert("RGB").save(buffer, format="JPEG", quality=RESULT_JPEG_QUALITY)
    result_image_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

    telemetry = dict(summary)
    telemetry["has_anomaly"] = "true" if failed else "false"
    telemetry["detections_json"] = json.dumps(worst_cells(flagged), separators=(",", ":"))
    return summary, telemetry, result_image_b64


def resolve_sample(reference, samples):
    """A sample file from its name, its name without extension, or its 1-based position in the list."""
    reference = str(reference or "").strip()
    if not reference:
        raise InspectionError("No sample named")
    if reference.isdigit():
        index = int(reference)
        if 1 <= index <= len(samples):
            return samples[index - 1]
        raise InspectionError(f"No sample number {index}: this use case has {len(samples)} sample(s)")
    for name in samples:
        if reference.lower() in (name.lower(), Path(name).stem.lower()):
            return name
    raise InspectionError(f"No sample named '{reference[:MAX_IMAGE_NAME_LEN]}' in this use case")


def inspect_sample(reference, input_type):
    _, case = current_case()
    name = resolve_sample(reference, list_samples(case))  # only names from the use case's folder are ever opened
    return inspect_image((case["folder"] / name).read_bytes(), input_type, name)


# ---- Settings, changed from the web UI or from /IOTCONNECT ----

def set_threshold(value):
    global _threshold
    try:
        threshold = float(value)
    except (TypeError, ValueError):
        raise InspectionError(f"Threshold is not a number: {str(value)[:20]!r}") from None
    if not (0.0 <= threshold < float("inf")):
        raise InspectionError("Threshold must be 0 or more")
    with _lock:
        _threshold = threshold
    print(f"Anomaly threshold set to {threshold}")
    publish_state("threshold")


def start_lot(value):
    global _lot_id, _inspected, _rejected, _last
    lot_id = clean_text(value or "", MAX_LOT_ID_LEN)
    if not lot_id:
        raise InspectionError("Lot id is empty")
    with _inspect_lock:  # an inspection that is running still belongs to the lot it started in
        with _lock:
            _lot_id = lot_id
            _inspected = 0
            _rejected = 0
            _last = None
    print(f"Lot {lot_id} started")
    publish_state("lot")


def set_use_case(value):
    """Switches to another use case, named by its id or its title, and starts its first lot.

    The threshold goes back to 0: it belongs to the model, and another use case needs another model.
    """
    global _use_case, _lot_id, _threshold, _inspected, _rejected, _last
    wanted = clean_text(value or "", DEFAULT_WORDING_LEN).lower()
    cases = load_use_cases()
    match = next((name for name, case in cases.items() if wanted in (name, case["wording"]["title"].lower())), None)
    if not wanted or match is None:
        raise InspectionError(f"No use case '{wanted}': this app has {', '.join(cases)}")
    with _inspect_lock:
        with _lock:
            _use_case = match
            _lot_id = cases[match]["wording"]["default_lot"]
            _threshold = 0.0
            _inspected = 0
            _rejected = 0
            _last = None
    save_choice(match)
    print(f"Use case set to {match}")
    publish_state("use-case")


def report_failure(what, error, extra=None):
    print(f"{what} failed: {error}")
    send_telemetry("error", extra)


# ---- IOTCONNECT commands ----

def command_arg(parameters, key):
    """The command's parameter. The relay delivers a string; a dict or a list is accepted as well."""
    if isinstance(parameters, dict):
        parameters = parameters.get(key, next(iter(parameters.values()), ""))
    elif isinstance(parameters, (list, tuple)):
        parameters = " ".join(str(p) for p in parameters)
    return str(parameters if parameters is not None else "").strip().strip("\"'").strip()


_command_lock = threading.Lock()
_last_command = None  # [name and parameters, when its handling ended (None while it is being handled)]


def is_repeat(command):
    """True for the relay's second copy of a command: the same command, while the first copy is being handled
    or just after. Otherwise notes the command as the one being handled."""
    global _last_command
    with _command_lock:
        if _last_command and _last_command[0] == command:
            ended = _last_command[1]
            if ended is None or time.monotonic() - ended < REPEATED_COMMAND_S:
                return True
        _last_command = [command, None]
        return False


def command_handled(command):
    with _command_lock:
        if _last_command and _last_command[0] == command:
            _last_command[1] = time.monotonic()


def loggable(command_name, parameters):
    """The parameters as the log may show them: the one of install-model is an API key."""
    return "(not shown)" if command_name == "install-model" else parameters


def on_relay_command(command_name, parameters):
    command = (command_name, repr(parameters))
    if is_repeat(command):
        print(f"IOTCONNECT command delivered twice, second copy ignored: {command_name} {loggable(command_name, parameters)}")
        return
    try:
        handle_relay_command(command_name, parameters)
    finally:
        command_handled(command)


def handle_relay_command(command_name, parameters):
    print(f"IOTCONNECT command: {command_name} {loggable(command_name, parameters)}")
    try:
        if command_name == "set-threshold":
            set_threshold(command_arg(parameters, "threshold"))
        elif command_name == "set-lot":
            start_lot(command_arg(parameters, "lot_id"))
        elif command_name == "set-use-case":
            set_use_case(command_arg(parameters, "use_case"))
        elif command_name == "inspect-sample":
            reference = command_arg(parameters, "sample")
            try:
                _, telemetry, _ = inspect_sample(reference, "cloud")
            except InspectionError as e:
                report_failure("IOTCONNECT inspect-sample", e, {"input_type": "cloud", "image_name": reference[:MAX_IMAGE_NAME_LEN]})
                return
            publish_state("ok", telemetry)
        elif command_name == "install-model":
            install_model(*split_install_argument(command_arg(parameters, "api_key")))
        else:
            print(f"IOTCONNECT command ignored: {command_name}")
    except InspectionError as e:
        report_failure(f"IOTCONNECT {command_name}", e)
    except Exception as e:
        report_failure(f"IOTCONNECT {command_name}", repr(e))


relay = IoTConnectRelayClient(
    RELAY_ENDPOINT,
    client_id=RELAY_CLIENT_ID,
    command_callback=on_relay_command,
)
relay.start()


def keep_relay_connection():
    """Says hello to the relay service now and then, so that it keeps the connection of an idle station.

    The relay service drops an app that has sent nothing for 60 seconds, and the app is then away for 5 seconds
    before it connects again: a cloud command that arrives in that gap reaches no app and is lost. Registering
    again is the one message that publishes nothing to the cloud.
    """
    while True:
        time.sleep(RELAY_KEEPALIVE_S)
        try:
            if relay.is_connected():
                with relay.lock:
                    relay._send_message({"type": "register", "client_id": RELAY_CLIENT_ID})
        except Exception as e:  # noqa: BLE001 - a hello that fails must not end the thread
            print(f"Relay keep-alive failed: {e!r}")


threading.Thread(target=keep_relay_connection, daemon=True).start()


# ---- Web UI messages ----

def parse_data(data):
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except Exception:
            return {}
    return data if isinstance(data, dict) else {}


def on_get_state(client_id, data):
    global _announced
    ui.send_message("state", ui_state())
    with _lock:
        first, _announced = not _announced, True
    if first:
        send_telemetry("ready")  # the cloud learns which app and use case are running before the first inspection


def on_detect_anomalies(client_id, data):
    data = parse_data(data)
    sample = data.get("sample")
    image_name = sample or data.get("name") or "upload"
    input_type = "sample" if sample else "upload"
    try:
        if sample:
            summary, telemetry, result_image = inspect_sample(sample, input_type)
        elif data.get("image"):
            summary, telemetry, result_image = inspect_image(base64.b64decode(data["image"]), input_type, image_name)
        else:
            raise InspectionError("No image data")
    except Exception as e:
        message = str(e) if isinstance(e, InspectionError) else repr(e)
        ui.send_message("detection_error", {"error": message})
        report_failure("Inspection", message, {"input_type": input_type, "image_name": str(image_name)[:MAX_IMAGE_NAME_LEN]})
        return

    state = snapshot()
    ui.send_message("detection_result", {**summary, "result_image": result_image, "threshold": state["threshold"], "lot_id": state["lot_id"]})
    publish_state("ok", telemetry)


def setting_handler(apply, key):
    def handler(client_id, data):
        try:
            apply(parse_data(data).get(key))
        except InspectionError as e:
            ui.send_message("setting_error", {"error": str(e)})

    return handler


def on_install_model(client_id, data):
    data = parse_data(data)
    try:
        install_model(data.get("api_key"), data.get("project_id"))
    except InspectionError as e:
        ui.send_message("model_install", {"available": True, "state": "failed", "step": "", "message": str(e)})


ui.on_message("get_state", on_get_state)
ui.on_message("detect_anomalies", on_detect_anomalies)
ui.on_message("set_threshold", setting_handler(set_threshold, "threshold"))
ui.on_message("set_lot", setting_handler(start_lot, "lot_id"))
ui.on_message("set_use_case", setting_handler(set_use_case, "use_case"))
ui.on_message("install_model", on_install_model)

threading.Thread(target=learn_model, args=(MODEL_INFO_ATTEMPTS,), daemon=True).start()
threading.Thread(target=follow_install, daemon=True).start()  # is there an installer, and an install to report?

App.run()
