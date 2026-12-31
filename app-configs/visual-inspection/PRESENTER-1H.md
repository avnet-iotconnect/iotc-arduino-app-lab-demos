# Presenter Notes: One-Hour Visual Inspection Lab

For the person running [the one-hour lab](LAB-1H.md): 25 attendees, one UNO Q each, an hour, and attendees who may
have nothing but a browser. Everything that takes time is done before the day: the boards arrive updated, on the
workshop Wi-Fi, registered in /IOTCONNECT and running the app. The [full lab](LAB.md) and its
[presenter notes](PRESENTER.md) are the long form, for a room that starts from boards out of the box.

> [!IMPORTANT]
> **Status, 31 December 2026:** the [dry run](#the-dry-run) ran on one board on 30 and 31 December. The checklist
> there carries each result and each number.
> - **Passed on the board:** the update, `board_check.sh`, `board_prep.sh`, `provision_fleet.py`, the device
>   connected, a restart to a served page, the page by name from a PC, the kit-tray model (trained that day), a
>   model installed from an API key on the page and from /IOTCONNECT, a sign-up, and the fleet view with a command.
> - **Passed in the /IOTCONNECT console, as the user the sign-up made:** the login, the way to the device, a
>   record under **Live Data** for each inspection, and the commands of Parts 3 and 5 sent from the **Command** tab.
> - **In the guide since then:** pictures of the inspection page from that board and of the /IOTCONNECT console,
>   with their marks.
> - **Not done:** a second board, a phone, a power cycle by pulling the plug, a second Edge Impulse account that
>   clones the public project (the project is still private), the sign-up page in AWS (its code ran on a PC), and
>   the pictures of Edge Impulse Studio for the tray project. Steps 1 to 3 and 6 of Part 4 have no picture, and
>   nobody has followed them on a screen yet: [The Pictures of the Guide](#the-pictures-of-the-guide).
> - **Found and fixed:** nine faults in the scripts and the app.
>   [scripts/workshop/README.md](../../scripts/workshop/README.md) lists them, and
>   [portal/README.md](../../scripts/workshop/portal/README.md) the two in the sign-up page's code.
> - **Found and not fixed:** a board stops receiving commands from /IOTCONNECT once its relay service has lost and
>   regained its cloud connection, while its telemetry keeps arriving. See
>   [Where Attendees Get Stuck](#where-attendees-get-stuck). Decide before the day whether the boards get a fix.
>
> Update this note after the rehearsal.
>
> The lab, the scripts and this example are on the branch `claude/keen-edison-ck5fb5`, not yet on `main`. Until
> they are merged, a board gets them with
> `git -C /home/arduino/iotc-arduino-uno-q-workshop fetch origin claude/keen-edison-ck5fb5 && git -C /home/arduino/iotc-arduino-uno-q-workshop -c core.fileMode=false checkout FETCH_HEAD`
> after the clone of section 2 of the main README. `-c core.fileMode=false` is for a board with an older clone:
> the `chmod` of section 2 counts as a change to the scripts, and git otherwise refuses to replace them.

## How Attendees Reach Their Board

| Way | What it needs | What it gives |
| --- | --- | --- |
| A browser on the workshop Wi-Fi | The laptop joins your access point | The whole lab |
| A phone on the workshop Wi-Fi, the laptop on its own network | A phone | The whole lab: the board's page on the phone, /IOTCONNECT and Edge Impulse on the laptop. The model install is sent from /IOTCONNECT |
| Arduino App Lab, by USB or over the workshop Wi-Fi | App Lab installed. Over Wi-Fi also the board's password, and boards prepared with `--network-mode` | The whole lab, plus the app's code and the brick's model list |

Assume the second row for a managed laptop until you have seen one join your access point and open a board's page.

## Before the Day

The workshop is on Wednesday 20 January 2027.

| By | What |
| --- | --- |
| Mon 4 Jan | [The dry run](#the-dry-run) on one board. Fix what it finds |
| Fri 8 Jan | The kit-tray model trained and its Edge Impulse project made public. The sign-up page deployed. The device template and the event's entity in /IOTCONNECT. The decision on Part 4 ([Timing](#timing)) |
| Wed 13 Jan | All boards prepared and provisioned, with three spares. Cards printed. [The note to attendees](#the-note-to-attendees) sent |
| Fri 15 Jan | A rehearsal of the whole hour with three boards on the access point you will bring, one of them driven from a managed laptop and a phone |
| Tue 19 Jan | Every board powered on the access point: all of them connected in /IOTCONNECT and in the fleet view |

1. **Prepare the boards:** [scripts/workshop/README.md](../../scripts/workshop/README.md) has the steps. Allow half an
   hour per board for the update alone and run several at once. In the dry run the update took 26 minutes, and
   the board's free space fell from 2.5 GB to 0.1 GB on the way: check the free space of a used board first.
2. **Train the kit-tray model** as Part 2 of the [full lab](LAB.md#part-2-train-the-model) describes, with the
   pictures from `tools/make_tray_images.py`. Name the project so that its name contains `Track A` or `tray`. The
   dry run did this in an Edge Impulse project named `Track A`, which is still private. Give the project its
   final name before a board installs it: the page's **Model in use** shows the name the project had when Edge
   Impulse built the model, and Edge Impulse hands out that build again until the project changes. Then:
   - Install it on one board and copy it to the others: [The Ready-Made Model](../../scripts/workshop/README.md#the-ready-made-model).
   - Make the project public in Edge Impulse Studio, so that attendees can clone it. That link is what you share in
     Part 4.
   - Keep the project's API key at hand: installing it from a board's page puts the ready-made model back on a
     board whose attendee installed something else.
3. **Deploy the sign-up page:** [scripts/workshop/portal/README.md](../../scripts/workshop/portal/README.md). It
   needs the fleet manifest, an event code and a host key for the fleet view.
4. **Set up /IOTCONNECT:** import `app-configs/arduino-app-lab-template.json` (or this folder's
   `device-template.json`) into the account, and create the entity for the event. A template imported earlier
   lacks the command `install-model`. The template `arduino` of the account used in the dry run has it since
   31 December 2026.
5. **Print the cards** with `provision_fleet.py cards`. If names such as `unoq-4f2c.local` do not open on a managed
   laptop in the rehearsal, add each board's IP address to its card by hand: reserve the addresses on your access
   point first, so that they stay the same.

## The Dry Run

One board, start to finish, with a stopwatch. These are the things only a board can show. The results are those of
30 and 31 December 2026, on a board that had been used at an earlier event (App Lab CLI 0.13.0 before the update).

- [x] `board_check.sh` before anything else: the board's App Lab service answers on `127.0.0.1:8800`, the Docker
      bridge is `172.17.0.1`, and the Concrete Crack Detector example is found.
      - All three hold, before the update and after it.
- [x] `board_prep.sh` runs through and its readiness report shows no problem.
      - 43 seconds the first time and 34 seconds the second, both with "No problems found". The update had already
        fetched the container images, so the first start of the app downloaded nothing.
- [x] `provision_fleet.py` creates the entity and the device, and the device shows as connected in /IOTCONNECT.
- [ ] After a power cycle the board joins the access point, connects, and serves the inspection page without anyone
      touching it. Note how long that takes from power to page.
      - Done as a restart from the terminal, not by pulling the plug: 87 seconds from the command to the page
        answering by name. The app started by itself and the device was connected again.
- [ ] The page opens from a laptop by the board's name, and from a phone.
      - From a Windows PC: `http://unoq-c7ff.local:7000` opened in about 2 seconds. A phone was not tried.
- [x] The kit-tray model: all defective samples fail and all good samples pass. Note the model's own threshold and
      the scores of the good and the defective samples: Part 5 of the lab needs a gap between them.
      - The model's own threshold is 19.4. The 5 good samples score 15.9 to 19.2 and pass. The 13 defective
        samples score 27.7 to 49.3 and fail. The lowest is `defect wrong colour cap` at 27.65: a threshold of 28
        lets it pass, which is the exercise of Part 5.
      - `good 01` scores 19.16, a quarter of a point under the threshold. A model an attendee trains can put it
        over, and then a good tray fails.
      - The 82 test pictures on the board: 52 of 52 defective trays flagged, 2 of 30 good trays flagged (19.46
        and 19.87). Edge Impulse's **Model testing** gives 98.78 %, with 1 of 30 good trays flagged.
      - An inspection takes about 1.2 seconds.
- [ ] The model folder copied to a second board is the **Model in use** there.
      - Only one board was at hand. On that board, with its own copy of the model and the app's choice of it
        removed first, `board_prep.sh --model` put the folder back and the page named it under **Model in use**.
- [x] **Use a model you trained** installs a model from an API key alone. Note the time from **Install** to the
      page coming back, the first time and the second. If the board cannot find the project from the key, attendees
      type the project id as well: add that to step 7 of Part 4.
      - The board finds the project from the key: no project id is needed. A key with the role
        **Ingestion + deployment** is enough.
      - First install: 75 seconds, of which the page is away for the last 15. Later installs of the same
        project: 29 to 35 seconds, and the page is away for all of it, because the app is stopped first.
      - A project that is not trained yet is refused after 4 seconds with a sentence that says so.
- [x] The `install-model` command does the same from /IOTCONNECT.
      - 35 seconds from the command to the model in use. The key is not in the app's log. The device template
        in the account lacked the command and got it for this.
- [ ] A new Edge Impulse account can clone the public project, train it and get a key. Note how long training takes,
      and whether the clone arrives already trained.
      - Not tried: the project is still private, and a second account is needed. In the project itself, on the
        free plan: generating the features took 25 seconds, training with **Capacity** `High` 170 seconds and
        **Classify all** 39 seconds.
- [x] The sign-up page creates a user who can log in at once and sees only their own board.
      - With the page's code on a PC, not in AWS. The new user logged in 6 seconds later and saw one entity and
        one device. Devices of other entities were not visible to it. The first sign-up took 15 seconds.
      - In the web console the same user logs in with the email address, **Next**, the password and **Log In**,
        and lands on the dashboard. **Devices** > **Device** lists the one device, connected.
- [x] The fleet view lists the board with its latest values, and a command sent from it arrives.
      - A command reached the app about 5 seconds after it was sent. See the two limits of commands under
        [Where Attendees Get Stuck](#where-attendees-get-stuck).
      - From the console's **Command** tab, as the sign-up's user: `set-lot`, `inspect-sample` with a number and
        with a name, and `set-threshold` each showed on the board's page 1 to 3 seconds after **Execute Command**.
      - Under **Live Data**, the record of an inspection showed 5 to 9 seconds after the inspection was started.
        The tab lists only what arrives while it is open.
- [ ] The pictures the guide still lacks are taken: [The Pictures of the Guide](#the-pictures-of-the-guide).
      - The inspection page on the board with the kit-tray model and the /IOTCONNECT console are in the guide,
        marked. Edge Impulse Studio for the tray project is not: it needs a login to the account that owns the
        project.

## Room and Kit

- **Access point:** yours, with internet. Client isolation off, so that laptops and phones reach the boards. The
  boards need outbound MQTT over TLS (port 8883), HTTPS, and a time server (NTP, UDP port 123).
- **The clock:** a board starts with the date it was last switched off, and sets its clock from the network. Until
  then it can take the certificate of /IOTCONNECT for not yet valid, and it does not connect. The board of the dry
  run had been off for three months and connected within seconds of its clock being set. On a network that blocks
  NTP it would not have. `board_check.sh` shows the clock.
- **Power:** a USB-C cable for every board, and chargers or powered hubs for attendees whose laptop ports are
  locked. A locked port still powers a board in most cases.
- **A screen** for the Wi-Fi name and password, the sign-up address (as a QR code or a short link: the address of
  the page is long), the event code, the Edge Impulse link and, at the end, the fleet view.
- **Spares:** three prepared and provisioned boards with their cards.
- **Your own laptop** with App Lab, this repository, and the fleet manifest.

Power the boards before attendees sit down if you can: the app is then up when they arrive.

## Timing

| Minutes | Part | You |
| --- | --- | --- |
| 0 to 5 | Introduction | Three points: the model learns from normal pictures only, the board judges, the cloud records. Show the card |
| 5 to 10 | 1. Power up and sign in | Event code and Wi-Fi on the screen. Walk the room: everyone logged in and looking at one connected device |
| 10 to 20 | 2. Inspect | Run a good and a defective sample on your own board first |
| 20 to 30 | 3. Follow it in /IOTCONNECT | Show the way once: the device's **Unique ID**, then **Live Data** and **Command** on its page |
| 30 to 48 | 4. Train your own model | Share the Edge Impulse link. Start a training yourself, so the room sees each screen |
| 48 to 57 | 5. Tune the threshold | Put the fleet view on the screen. At the end, start a lot on every board from it |
| 57 to 60 | Wrap-up | What they built, and that the board and the account are theirs |

These are estimates. Correct them after the rehearsal.

**Part 4 is the one that can run over.** It depends on an Edge Impulse account, a clone, a training job in a queue
shared by the room, and a build. Decide after the dry run:

- If clone, training and install fit in 15 minutes for one person, keep the part as written. Measured in the dry
  run, in the presenter's own project and with nobody else training: features 25 seconds, training 170 seconds,
  **Classify all** 39 seconds, install on the board 75 seconds. The clone itself, and a room of 25 training at
  once, were not measured.
- If they do not, train on your own board on the screen while attendees watch the steps, and let those who want to
  follow along. Give the minutes to Part 5 and to uploading pictures from the `testing` folder.

Either way, nobody is left without a result: every board has the ready-made model.

**If you are behind:** cut the second `inspect-sample` of Part 3, then step 3 of Part 4, then steps 1 and 2 of
Part 5 (show the trade-off on your own board instead).

## The Fleet View

The sign-up page's second page, `/fleet`, is for your screen: one row per board with its lot, its counts, its
last verdict and the model it runs, refreshed every few seconds. A board that stops reporting shows in **Last
seen**. The form under the table sends one command to every board: use it at the end of Part 5 to start a lot
on all stations at once. It asks for the host key you set when you deployed the page.

<img src="images/1h-12-fleet-view.png" alt="The presenter's fleet view: four tiles with 10 of 10 boards reporting, 77 inspected, 25 rejected and a yield of the room of 67.5 percent; a table with one row per board giving seat, board, device, last seen, lot, inspected, rejected, yield, last result and model; and a form that has just sent the command set-lot LOT-0004 to all 10 boards" width="800">

## Where Attendees Get Stuck

- **The laptop does not join the workshop Wi-Fi, or does not open the board's page.** Phone on the workshop Wi-Fi
  for the page, laptop on its own network for the rest. Do not spend minutes on a laptop's settings.
- **The board's name does not open.** Give the IP address. A name ending in `.local` needs mDNS, which some managed
  laptops block. On the PC of the dry run the name failed once and opened on the next try, and a first lookup
  took 3 seconds: have attendees try twice before you give the address.
- **Live Data shows nothing.** It lists only the records that arrive while the tab is open, and a record needs up
  to ten seconds. **Latest Value** on the same page keeps the last value of every field, among more than a
  hundred fields of the shared template that this app does not use.
- **No API key in the Edge Impulse project.** Edge Impulse's documentation says that a new project gets no key
  by itself: the attendee adds one under **Dashboard** > **Keys** with **+ Add new API key**. Step 6 of Part 4
  says so, from that documentation and not from a screen. A key with the role **Ingestion + deployment**
  installed the model in the dry run. Check this step yourself in the rehearsal, with a clone.
- **Signed up with a mistyped email address.** Sign up again with the right one: more than one account can belong to
  a board.
- **An email address /IOTCONNECT already knows.** The sign-up page cannot add it to a second entity. Use another
  address, or a `+workshop` form of the same one if the mail system accepts it.
- **The Edge Impulse account.** Creating one takes a few minutes and a mail confirmation. The note to attendees
  asks for it ahead of time.
- **A wrong model on a board.** Install the ready-made one again from the board's page with your own project's key.
- **A command from /IOTCONNECT does nothing, and the telemetry still arrives.** The board's relay service has
  lost its connection to /IOTCONNECT at some point and connected again, and since then no command reaches it.
  /IOTCONNECT shows the command as sent all the same. Seen in the dry run on a board that had been on for 15
  hours, with four such reconnections. Unplug the board and plug it in again: it is back in a minute and a half,
  and commands arrive. This is a fault of the relay service, not of the app, and it is not fixed. On the day it
  matters for Part 3, for `install-model`, and for the command you send to all boards at the end of Part 5.
- **A command to an idle board could get lost.** The relay service dropped an app that had sent nothing for a
  minute, and the app was then away for 5 seconds: a command that arrived in those seconds reached no app. The
  app now keeps the connection: with the lab's files of this branch, the board of the dry run was no longer
  dropped.
- **A board that does not come up.** Swap in a spare with its card. The attendee signs up again with the spare's
  board code.

## Talking Points

- The pictures never leave the board. The cloud gets verdicts, scores, lot totals and the name of the model.
- The model name in every record is the start of traceability: which model judged which lot.
- Anomaly detection needs no defect pictures for training, which suits processes where defects are rare.
- A threshold can be changed for a suspect lot from the cloud, without touching the board.
- A new model went from a training job to a running station without a cable and without a development tool on the
  attendee's laptop. The same record shows which stations have it.
- Each attendee sees only their own board, and you see all of them: the same separation a product uses between its
  customers and its operator.

## The Pictures of the Guide

What the pictures of [LAB-1H.md](LAB-1H.md) show, and what is still missing:

| Pictures | Where they come from |
| --- | --- |
| `1h-00`, `1h-07` | Drawings |
| `1h-06` | A drawing with the board's real result in it: the tray picture and the numbers of `1h-05` |
| `1h-01` (card), `1h-02` (sign-up), `1h-12` (fleet view) | The real card, sign-up page and fleet view, with made-up boards and a made-up attendee |
| `1h-03` to `1h-05`, `1h-08` to `1h-11` (inspection page) | The board of the dry run on 31 December 2026, with the kit-tray model of the Edge Impulse project `Track A` |
| `1h-13` to `1h-16` (/IOTCONNECT) | The console on the same day, logged in as the user the sign-up test made, with that board as its one device |
| `lab-17`, `lab-18` | Edge Impulse Studio in the dry run of the full lab, with the blood-cell project |

What the inspection page pictures show is what that model gives: its own threshold is 19.4, `good 01` scores
19.16, the tray without its clamp 40.78 with 60 regions marked, and the tray with the wrong cap 27.65, which
passes a threshold of 28. A model you train again will give other numbers. Take the pictures again if they differ
enough to confuse: the text of Part 5 quotes 27.65 and 28.

For `1h-09` and `1h-10` the board ran a copy of the model under a second name, and the project was called
`Track A PT` while it was installed, as an attendee's clone would be. So the pictures show what an attendee sees:
the page stays up while Edge Impulse builds, and **Model in use** changes to the new name.

No picture of /IOTCONNECT shows the **Info** tab of a device or the list of sent commands on its **Command**
tab: both name the people who created the device and sent commands.

Still to take:

- Edge Impulse Studio, for the tray project: **Clone this project** on the public project (Part 4, step 2),
  **Data acquisition** with the tray pictures (step 3), the **Keys** tab of the dashboard with
  **+ Add new API key** and its dialog (step 6), and **Model testing** in place of `lab-18`. They need a login to
  Edge Impulse Studio. The names in steps 2 and 6 come from Edge Impulse's documentation, not from a screen.

Mark new pictures the same way: a frame around each control a step names, with the step's circled number beside
it.

## The Note to Attendees

Send it a week ahead. Adapt the wording:

> For the hands-on lab on 20 January, please bring a laptop with a browser, its charger, and your phone.
>
> You will get an Arduino UNO Q to keep. It is prepared for the lab, so there is nothing you must install.
>
> Two things will save you time in the room:
>
> 1. Create a free Edge Impulse account at https://studio.edgeimpulse.com/signup and check that you can log in.
> 2. If your laptop allows it, install Arduino App Lab from https://www.arduino.cc/en/software/#app-lab-section.
>    This is optional: the lab works without it.
>
> In the room your laptop will join a workshop Wi-Fi network. If your laptop cannot join other networks, bring
> your phone: it can stand in for that part.

## After the Workshop

- Clear the event code of the sign-up page, so that it stops creating users.
- Attendees keep their board, their account and their device. Delete the entities and devices of boards that
  were not handed out.
- Delete the API key of your Edge Impulse project if it was shown on a screen.
