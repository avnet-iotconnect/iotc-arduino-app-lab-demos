# Presenter Notes: One-Hour Visual Inspection Lab

For the person running [the one-hour lab](LAB-1H.md): 25 attendees, one UNO Q each, an hour, and attendees who may
have nothing but a browser. Everything that takes time is done before the day: the boards arrive updated, on the
workshop Wi-Fi, registered in /IOTCONNECT and running the app. The [full lab](LAB.md) and its
[presenter notes](PRESENTER.md) are the long form, for a room that starts from boards out of the box.

> [!IMPORTANT]
> **Status, 30 December 2026:** nothing in this lab has run on a board, against /IOTCONNECT or against Edge Impulse
> yet. The scripts and the model installer were tested on a PC against stand-ins, and the board commands they use
> were checked against the source of the App Lab CLI the boards run (0.15.0):
> [scripts/workshop/README.md](../../scripts/workshop/README.md) says what was covered. The kit-tray model has never
> been trained in Edge Impulse, and cloning a public Edge Impulse project (Part 4 of the lab) has not been tried.
> The [dry run](#the-dry-run) settles these. Update this note after it.
>
> The lab, the scripts and this example are on the branch `claude/keen-edison-ck5fb5`, not yet on `main`. Until
> they are merged, a board gets them with
> `git -C /home/arduino/iotc-arduino-uno-q-workshop fetch origin claude/keen-edison-ck5fb5 && git -C /home/arduino/iotc-arduino-uno-q-workshop checkout FETCH_HEAD`
> after the clone of section 2 of the main README.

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
   hour per board for the update alone and run several at once.
2. **Train the kit-tray model** as Part 2 of the [full lab](LAB.md#part-2-train-the-model) describes, with the
   pictures from `tools/make_tray_images.py`. Name the project so that its name contains `Track A` or `tray`. Then:
   - Install it on one board and copy it to the others: [The Ready-Made Model](../../scripts/workshop/README.md#the-ready-made-model).
   - Make the project public in Edge Impulse Studio, so that attendees can clone it. That link is what you share in
     Part 4.
   - Keep the project's API key at hand: installing it from a board's page puts the ready-made model back on a
     board whose attendee installed something else.
3. **Deploy the sign-up page:** [scripts/workshop/portal/README.md](../../scripts/workshop/portal/README.md). It
   needs the fleet manifest, an event code and a host key for the fleet view.
4. **Set up /IOTCONNECT:** import `app-configs/arduino-app-lab-template.json` (or this folder's
   `device-template.json`) into the account, and create the entity for the event. A template imported earlier
   lacks the command `install-model`.
5. **Print the cards** with `provision_fleet.py cards`. If names such as `unoq-4f2c.local` do not open on a managed
   laptop in the rehearsal, add each board's IP address to its card by hand: reserve the addresses on your access
   point first, so that they stay the same.

## The Dry Run

One board, start to finish, with a stopwatch. These are the things only a board can show:

- [ ] `board_check.sh` before anything else: the board's App Lab service answers on `127.0.0.1:8800`, the Docker
      bridge is `172.17.0.1`, and the Concrete Crack Detector example is found.
- [ ] `board_prep.sh` runs through and its readiness report shows no problem.
- [ ] `provision_fleet.py` creates the entity and the device, and the device shows as connected in /IOTCONNECT.
- [ ] After a power cycle the board joins the access point, connects, and serves the inspection page without anyone
      touching it. Note how long that takes from power to page.
- [ ] The page opens from a laptop by the board's name, and from a phone.
- [ ] The kit-tray model: all defective samples fail and all good samples pass. Note the model's own threshold and
      the scores of the good and the defective samples: Part 5 of the lab needs a gap between them.
- [ ] The model folder copied to a second board is the **Model in use** there.
- [ ] **Use a model you trained** installs a model from an API key alone. Note the time from **Install** to the
      page coming back, the first time and the second. If the board cannot find the project from the key, attendees
      type the project id as well: add that to step 7 of Part 4.
- [ ] The `install-model` command does the same from /IOTCONNECT.
- [ ] A new Edge Impulse account can clone the public project, train it and get a key. Note how long training takes,
      and whether the clone arrives already trained.
- [ ] The sign-up page creates a user who can log in at once and sees only their own board.
- [ ] The fleet view lists the board with its latest values, and a command sent from it arrives.
- [ ] The pictures the guide still lacks are taken: [The Pictures of the Guide](#the-pictures-of-the-guide).

## Room and Kit

- **Access point:** yours, with internet. Client isolation off, so that laptops and phones reach the boards. The
  boards need outbound MQTT over TLS (port 8883) and HTTPS.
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
| 20 to 30 | 3. Follow it in /IOTCONNECT | Show where the telemetry and the command box are on a device's page |
| 30 to 48 | 4. Train your own model | Share the Edge Impulse link. Start a training yourself, so the room sees each screen |
| 48 to 57 | 5. Tune the threshold | Put the fleet view on the screen. At the end, start a lot on every board from it |
| 57 to 60 | Wrap-up | What they built, and that the board and the account are theirs |

These are estimates. Correct them after the rehearsal.

**Part 4 is the one that can run over.** It depends on an Edge Impulse account, a clone, a training job in a queue
shared by the room, and a build. Decide after the dry run:

- If clone, training and install fit in 15 minutes for one person, keep the part as written.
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
  laptops block.
- **Signed up with a mistyped email address.** Sign up again with the right one: more than one account can belong to
  a board.
- **An email address /IOTCONNECT already knows.** The sign-up page cannot add it to a second entity. Use another
  address, or a `+workshop` form of the same one if the mail system accepts it.
- **The Edge Impulse account.** Creating one takes a few minutes and a mail confirmation. The note to attendees
  asks for it ahead of time.
- **A wrong model on a board.** Install the ready-made one again from the board's page with your own project's key.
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
| `1h-00`, `1h-06`, `1h-07` | Drawings |
| `1h-01` (card), `1h-02` (sign-up), `1h-12` (fleet view) | The real card, sign-up page and fleet view, with made-up boards and a made-up attendee |
| `1h-03` to `1h-05`, `1h-08` to `1h-11` (inspection page) | The app's own page and code in a browser on a PC, with a stand-in for the model. The stand-in is not an Edge Impulse model: its scores, marks and model names are examples |
| `lab-17`, `lab-18` | Edge Impulse Studio in the dry run of the full lab, with the blood-cell project |

Replace the inspection page pictures with pictures from a board once the kit-tray model is on it. Until then the
guide says that they were made with a test model.

Still to take, in the dry run:

- /IOTCONNECT: a device's page with its live telemetry, and the place where a command and its parameter are
  sent (Part 3, steps 1 and 2). The guide has no picture of /IOTCONNECT yet.
- Edge Impulse Studio: **Clone this project** on the public project (Part 4, step 2), **Data acquisition** with
  the tray pictures (step 3), **Dashboard** > **Keys** (step 6), and **Model testing** for the tray project in
  place of `lab-18`.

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
