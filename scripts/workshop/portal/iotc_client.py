# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
# -----------------------------------------------------------------------------
# Minimal /IOTCONNECT REST API client for the workshop sign-up portal.
#
# Adapted from the i.MX 95 onboarding portal (iotc-python-lite-sdk-demos,
# nxp-frdm-imx-95/genai-flow-demo/portal/iotc_client.py). Base URLs are resolved
# at runtime from the discovery service, so nothing here is tied to an
# environment.
#
# Auth flow (verified against awspocauth 2026-07-28 by the i.MX 95 portal):
#   1. GET  {auth}/Auth/basic-token          header Solution-Key  -> basic token
#   2. POST {auth}/Auth/login                Authorization: Basic <basic-token>,
#      body {username, password, solutionKey}                    -> bearer token
#   3. All other calls: Authorization: Bearer <access_token>
#
# Secrets (solution key, admin credentials) come from the environment or from
# AWS Secrets Manager, never from this repository.
# -----------------------------------------------------------------------------
import json
import os
import urllib.error
import urllib.parse
import urllib.request

# Same override as scripts/workshop/provision_fleet.py, so both can be pointed at a stand-in.
DISCOVERY = os.environ.get(
    "IOTC_DISCOVERY_URL", "https://discovery.iotconnect.io/api/uisdk/solutionkey/{key}/env/{env}?pf={pf}")


class IoTConnectError(RuntimeError):
    """A REST call that failed. `status` is the HTTP status when the server answered, otherwise None."""

    status = None


class Client:
    def __init__(self, solution_key, env="poc", pf="aws"):
        self.solution_key = solution_key
        self.env = env
        self.pf = pf
        self.urls = {}
        self.token = None

    # -- plumbing -------------------------------------------------------------
    def _req(self, method, url, body=None, headers=None, timeout=20):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        if self.token and "Authorization" not in (headers or {}):
            req.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            err = IoTConnectError("%s %s -> HTTP %s: %s" % (
                method, url, e.code, e.read().decode("utf-8", "replace")[:400]))
            err.status = e.code
            raise err
        except (urllib.error.URLError, OSError) as e:
            raise IoTConnectError("%s %s -> %s" % (method, url, getattr(e, "reason", e)))
        try:
            return json.loads(payload)
        except ValueError:
            raise IoTConnectError("%s %s -> non-JSON response: %s" % (method, url, payload[:200]))

    def discover(self):
        url = DISCOVERY.format(key=urllib.parse.quote(self.solution_key), env=self.env, pf=self.pf)
        data = self._req("GET", url).get("data") or {}
        if not data.get("authBaseUrl"):
            raise IoTConnectError("discovery returned no authBaseUrl for env=%s pf=%s" % (self.env, self.pf))
        self.urls = data
        return data

    # -- auth -----------------------------------------------------------------
    def login(self, username, password):
        if not self.urls:
            self.discover()
        auth = self.urls["authBaseUrl"]
        basic = self._req("GET", auth + "/Auth/basic-token", headers={"Solution-Key": self.solution_key})
        if not basic.get("data"):
            raise IoTConnectError("basic-token failed")
        out = self._req("POST", auth + "/Auth/login",
                        body={"username": username, "password": password, "solutionKey": self.solution_key},
                        headers={"Authorization": "Basic " + basic["data"], "Solution-Key": self.solution_key})
        data = out.get("data") or out  # login returns the token at top level
        self.token = data.get("access_token") or data.get("accessToken")
        if not self.token:
            raise IoTConnectError("login failed: no access token in the response")
        return data

    # -- users ----------------------------------------------------------------
    # Verified payload 2026-07-30 (i.MX 95 portal): userId is the login (use the
    # email), isActive MUST be the integer 1 (booleans and "true" are both
    # rejected), and timezoneGuid is mandatory (lookup via
    # {dashboard}/master/timezone).
    DEFAULT_TZ = "C41A0E73-E62B-4275-B236-19E894B80381"  # (UTC-06:00) Central America

    def create_user(self, email, first, last, role_guid, entity_guid, timezone_guid=None,
                    password=None, send_invitation=True):
        # sendInvitationEmail (a real boolean, unlike isActive) is what makes the
        # platform email the invite: omitted, no mail is ever sent.
        body = {"userId": email, "email": email,
                "firstName": first, "lastName": last,
                "roleGuid": role_guid, "entityGuid": entity_guid,
                "isActive": 1, "sendInvitationEmail": bool(send_invitation),
                "timezoneGuid": timezone_guid or self.DEFAULT_TZ}
        if password is not None:
            # UNDOCUMENTED: the published /User spec has no password field. The
            # platform accepts password + confirmPassword and the user can log in
            # at once (verified on AWS UAT 2026-08-31 by the i.MX 95 portal's
            # probe.py --test-user-password).
            body["password"] = body["confirmPassword"] = password
        return self._req("POST", self.urls["entityBaseUrl"] + "/User", body=body)

    def timezones(self):
        return self._req("GET", self.urls["dashboardBaseUrl"] + "/master/timezone").get("data", [])

    # -- devices, telemetry and commands (the calls of the i.MX 95 cockpit) ---
    def devices(self):
        """Every device the login can see: rows with guid, uniqueId and deviceTemplateGuid."""
        return self._req("GET", self.urls["deviceBaseUrl"] + "/Device/lookup").get("data", [])

    def telemetry(self, device_guid):
        """Latest values of a device: rows with attributeName, attributeValue and deviceUpdatedDate."""
        base = self.urls.get("telemetryBaseUrl") or self.urls["deviceBaseUrl"].replace("device", "telemetry")
        return self._req("GET", base + "/Telemetry/device/" + device_guid).get("data", [])

    def template_commands(self, template_guid):
        """{command name: command guid} of a device template."""
        out = self._req("GET", self.urls["deviceBaseUrl"] + "/template-command/%s/lookup" % template_guid)
        return {x.get("command"): x.get("guid") for x in out.get("data", []) if x.get("command")}

    def send_command(self, device_guid, command_guid, value):
        return self._req("POST", self.urls["deviceBaseUrl"] + "/template-command/device/%s/send" % device_guid,
                         body={"commandGuid": command_guid, "parameterValue": value, "gatewayGuid": ""})
