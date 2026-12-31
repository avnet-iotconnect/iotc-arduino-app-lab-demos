# Workshop Sign-Up Portal

A sign-up page for a workshop whose boards were onboarded beforehand with
[provision_fleet.py](../provision_fleet.py). An attendee types the event code, the board code from the card next to
their board, their name, email and a password, and gets their own /IOTCONNECT login in the entity of that board:
they see their board and nothing else. A second page gives the presenter the whole room on one screen.

It is an adaptation of the i.MX 95 onboarding portal
([iotc-python-lite-sdk-demos](https://github.com/avnet-iotconnect/iotc-python-lite-sdk-demos/tree/main/nxp-frdm-imx-95/genai-flow-demo/portal)),
cut down to what pre-onboarded boards need: no board kit, no approval mail, no database. The Lambda keeps no
state. What it knows about the boards is a copy of the fleet manifest, packaged with the code.

> [!IMPORTANT]
> **Status, 31 December 2026:** this has never been deployed. Its calls to /IOTCONNECT have run from a PC, by
> calling the Lambda handler with the manifest of one board.
> - **Run against `awspoc` from a PC:**
>   - A sign-up: the user was created, logged in 6 seconds later, and saw one entity and one device, its own.
>     Devices of other entities were not visible to it. A wrong event code, a wrong board code and a weak
>     password were refused. The sign-up took 15 seconds as the first call, with the login and the timezone
>     list: half of the Lambda's 30 seconds.
>   - The fleet data (`GET /api/fleet`), for a board that had not reported yet and for a reporting one.
>     `Device/lookup` returned all 1,089 devices of the account in one answer, and a call took 5 to 8 seconds. A
>     device that has never reported has a row per attribute with no value, dated when it was created: the fleet
>     view no longer counts that as a report.
>   - A command to the board (`POST /api/fleet/command`): it reached the app about 5 seconds later. The value of
>     a command is written to the log. That of `install-model` is an API key and was logged too: it is now
>     left out.
> - **Tested on a PC,** against a stand-in for the /IOTCONNECT REST API: 63 checks of the Lambda handler with
>   API Gateway events (the pages, a sign-up, every sign-up error, two people on one board, the fleet view
>   without, with a wrong and with the right host key, the fleet data, a command to all boards with boards that
>   fail, an expired login) and 22 checks of the two pages in a browser.
> - **Taken from the i.MX 95 portal,** which runs them against `awspoc`: every REST call. Discovery, the login,
>   `POST /User` with a password and no invitation mail, the timezone list, `Device/lookup`,
>   `Telemetry/device/{guid}`, the command lookup of a template and the command send. No call is new.
> - **Not known until it runs against `awspoc`:**
>   - The words /IOTCONNECT uses to refuse an email address it already has. The portal looks for "exist",
>     "duplicate", "already" or "in use" in the answer. For any other refusal it shows a sentence that covers
>     both cases.
>   - Whether /IOTCONNECT accepts ten telemetry calls at a time, every five seconds, for the fleet view. `WORKERS`
>     and the page's refresh interval are the two numbers to lower.
>   - Whether an expired login is answered with HTTP 401. The portal logs in again on a 401, and in any case
>     after ten minutes.
>   - The `aws` commands under [Deploy](#deploy). They were written from the i.MX 95 portal's description, not run.
>
> Deploy it, sign up once with a real board code and open the fleet view before the day. Then update this note.

## How It Works

```
card on the board:  board code  ─┐
slide:              event code  ─┤
                                 ▼
attendee ──> sign-up page ──> Lambda ──> /IOTCONNECT: user in the entity of that board
                                 │                    (administrator of that entity only,
                                 │                     password set, no invitation mail)
                                 ▼
                 "Log in at awspoc.iotconnect.io. Your board's page is http://unoq-XXXX.local:7000"

presenter ──> fleet page ──> Lambda ──> /IOTCONNECT: latest telemetry of every board in the manifest,
              (host key)                             or one command to all of them
```

- More than one person can sign up for the same board, each with their own email address.
- The page a board serves is on the workshop Wi-Fi only. The sign-up page and /IOTCONNECT are on the internet.
- A card can carry its board code in the link: `https://<portal>/?b=ABC234` fills the field in.

## Files

| File | What it is |
| --- | --- |
| `lambda_function.py` | The backend: serves both pages, `POST /api/signup`, `GET /api/fleet` and `POST /api/fleet/command`. |
| `iotc_client.py` | The /IOTCONNECT REST client: discovery, login, user, telemetry and command calls. |
| `site/index.html` | The sign-up page. One file, no outside assets, made for a phone as well. |
| `site/fleet.html` | The presenter's page: every board with its lot, totals, last result and model, refreshed every 5 seconds, and a form that sends one command to all boards. |
| `local_server.py` | Runs the same code on a PC, to try the pages before deploying. |
| `workshop-fleet.csv` | Not in the repository: your copy of the fleet manifest, added when you package. |

## Settings

Environment variables of the Lambda:

| Variable | Default | Meaning |
| --- | --- | --- |
| `EVENT_CODE` | empty | The code attendees type. Upper and lower case do not matter. **Empty closes sign-up.** |
| `HOST_KEY` | empty | The presenter's key for the fleet view, compared exactly. **Empty switches the fleet view off.** |
| `SECRET_ID` | `imx95-portal/iotconnect` | The Secrets Manager secret with `{solution_key, admin_user, admin_pass, env, pf}`: the one the i.MX 95 portal uses. |
| `ADMIN_ROLE` | the i.MX 95 portal's | GUID of the role a new user gets: administrator, which reaches no further than the user's own entity. |
| `CONSOLE_URL` | `https://awspoc.iotconnect.io` | Where the page tells attendees to log in. |
| `PAGE_PORT` | `7000` | Port of the app's page on a board. |
| `MANIFEST` | `workshop-fleet.csv` next to the code | Path of the manifest. |
| `LOG_SIGNUPS` | `1` | `0` stops the log line per sign-up, see [Guardrails](#guardrails). |

With `IOTC_SOLUTION_KEY` in the environment, the code takes the credentials from `IOTC_SOLUTION_KEY`,
`IOTC_ADMIN_USER`, `IOTC_ADMIN_PASS`, `IOTC_ENV` (`poc`) and `IOTC_PF` (`aws`) instead of the secret, and does not
load the AWS library. That is for a run on a PC, not for the Lambda.

## Try It on a PC

With the manifest that `provision_fleet.py` wrote, and the same three credentials in the environment:

```bash
cd scripts/workshop/portal
cp <folder>/workshop-fleet.csv .
export IOTC_SOLUTION_KEY=... IOTC_ADMIN_USER=... IOTC_ADMIN_PASS=...
EVENT_CODE=test HOST_KEY=test python local_server.py
```

Open `http://127.0.0.1:8090/` and `http://127.0.0.1:8090/fleet`. A sign-up there creates a real user in
/IOTCONNECT: use an address of your own and delete the user afterwards.

## Deploy

The Lambda needs Python 3.12, a timeout of 30 seconds, and a role that may read the secret and write logs. The role
of the i.MX 95 portal, `imx95-portal-lambda`, has both. Nothing has to be installed into the package: the code uses
the standard library, and `boto3` comes with the Lambda runtime.

1. Package the code with your manifest. `python -m zipfile` works the same on Windows, macOS and Linux:
   ```bash
   cd scripts/workshop/portal
   cp <folder>/workshop-fleet.csv .
   python -m zipfile -c portal.zip lambda_function.py iotc_client.py site workshop-fleet.csv
   ```
2. Create the function, with an event code and a host key of your choice:
   ```bash
   aws lambda create-function --function-name unoq-workshop-portal --runtime python3.12 \
     --handler lambda_function.lambda_handler --timeout 30 --memory-size 256 \
     --role arn:aws:iam::<account>:role/imx95-portal-lambda --zip-file fileb://portal.zip \
     --environment "Variables={EVENT_CODE=<event code>,HOST_KEY=<host key>}"
   ```
3. Put an HTTP API in front of it and let the API call it:
   ```bash
   aws apigatewayv2 create-api --name unoq-workshop-portal --protocol-type HTTP \
     --target arn:aws:lambda:us-east-1:<account>:function:unoq-workshop-portal
   aws lambda add-permission --function-name unoq-workshop-portal --statement-id apigw \
     --action lambda:InvokeFunction --principal apigateway.amazonaws.com
   ```
   `create-api` prints the `ApiEndpoint`: that address is the sign-up page, and the same address with `/fleet` is
   the presenter's page. Pass it to `provision_fleet.py cards --portal-url` so the cards carry it.
4. After every change to the fleet (a board added, a board provisioned again), package again and update the code:
   ```bash
   aws lambda update-function-code --function-name unoq-workshop-portal --zip-file fileb://portal.zip
   ```
5. When the workshop is over, close sign-up: set `EVENT_CODE` to nothing in the function's configuration.

## The Fleet View

Open `<portal>/fleet` and enter the host key. The browser keeps it for that tab only.

- A row per board of the manifest, in seat order: when it last reported, its lot, how many pictures it inspected
  and rejected, its yield, its last verdict and the model that judged. A board that has not reported for 90
  seconds is shown dimmed.
- The four figures at the top are the room's: boards reporting, pictures inspected, pictures rejected, yield.
- **Command for every board** sends one command to all boards of the manifest: `set-lot`, `set-threshold`,
  `inspect-sample` or `set-use-case`, with one value. The line under the form says how many boards took it and
  names those that did not. A board whose device template lacks the command is one of those.

The figures come from the latest telemetry of each board, so a board shows what its last record said. A board that
is powered off keeps its last figures and goes dim.

## Guardrails

- **Sign-up needs the event code**, and an empty `EVENT_CODE` refuses everyone.
- **A user is only ever created in an entity that the manifest names**, for a board code that the manifest holds.
  The portal creates no entity and no device, and deletes nothing.
- **The password is used for the one call that creates the user.** It is not stored, and it is taken out of
  anything that is logged. The page says that no email is sent: the attendee's login works at once.
- **The fleet data and the commands need the host key**, sent in the `x-host-key` header (or as `?key=`). The page
  itself holds no data. An empty `HOST_KEY` switches all of it off.
- **Commands only go to boards of the manifest.** A device id from outside it is refused, and the answer says so.
- **One log line per sign-up** goes to the function's CloudWatch log: seat, board, device id, name, email address
  and company. With no database, it is the only record of who took which board. `LOG_SIGNUPS=0` turns it off.
- **The manifest holds the board codes.** It is not a secret like a key, but anyone with a board code and the
  event code can create a login for that board: keep it out of the repository. `.gitignore` in this folder
  excludes `workshop-fleet.csv` and `portal.zip`.
- The pages call their own address only, so the Lambda sends no cross-origin headers.

## If Something Goes Wrong

| What the attendee or presenter sees | Likely cause | What to do |
| --- | --- | --- |
| "That event code is not right" | A typing mistake, or `EVENT_CODE` differs from the slide | Check the function's `EVENT_CODE` |
| "No board has that board code" | A typing mistake, or the Lambda carries an old manifest | Package again with the current `workshop-fleet.csv` (step 4) |
| "Board ... is not ready for sign-up yet" | The manifest row has no entity GUID: the board was not provisioned to the end | Run `provision_fleet.py provision` for that board, then package again |
| "/IOTCONNECT already has an account with this email address" | The attendee has an account on this /IOTCONNECT instance, or signed up twice | They log in with that account. To move them to their board's entity, do it in /IOTCONNECT, or let them sign up with another address |
| "/IOTCONNECT could not be reached" | The portal's own login failed, or /IOTCONNECT did not answer | The function's log has the cause. Check the secret named by `SECRET_ID` |
| The fleet view asks for the key again | The key is wrong, or `HOST_KEY` was changed | Enter the current key |
| A board's row says "not in /IOTCONNECT" | Its device was deleted, or the login cannot see it | Check the device in /IOTCONNECT |
| Every row is dim | No board is reporting: the boards are off, or off the network | Check the room's Wi-Fi and the relay service on a board |
