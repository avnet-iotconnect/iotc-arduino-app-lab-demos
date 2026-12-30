# One-Hour Lab: Visual Inspection at the Edge

In this hour you run a pass/fail inspection station on your own Arduino UNO Q, follow it in /IOTCONNECT, and put a
model you trained yourself on the board. The station inspects procedure-kit trays: a syringe, a vial, a prep pad, a
clamp and two caps. Its model has only ever seen complete trays. On the board it flags whatever differs from them.

Your board is prepared: it is on the workshop Wi-Fi, it is registered in /IOTCONNECT, and it starts the inspection app
by itself. All you need is a browser. Arduino App Lab is optional ([With App Lab](#with-app-lab-optional)).

This is the short form of the [full lab](LAB.md), which starts from a board out of the box and takes two hours.

> [!NOTE]
> This is a demonstration of edge AI with cloud reporting. It is not a validated inspection method.

## Your Card

The card next to your board tells you what is yours:

| On the card | What it is |
| --- | --- |
| **Board** | The board's name, such as `unoq-4f2c` |
| **Device** | Its name in /IOTCONNECT, such as `unoq3a4f2c` |
| **Inspection page** | The address of the page your board serves |
| **Sign up** | The address of the workshop's sign-up page |
| **Board code** | Six characters that tie your account to your board |

## Part 1: Power Up and Sign In (5 minutes)

1. Plug your board into USB power: a port of your laptop or a charger. It takes about a minute to start.
2. Connect your laptop to the workshop Wi-Fi. Your presenter shows its name and password.

   If your laptop cannot join it, stay on your own network and connect your phone to the workshop Wi-Fi instead.
   Use the phone for the board's page, and the laptop for everything else.
3. Open the **Sign up** address from your card. Enter your name, your email address, a password of your choice, the
   event code your presenter shows, and the **Board code** from your card.
4. Log in at the /IOTCONNECT address the page gives you, with that email address and password. You see one device,
   yours, and it is connected.

## Part 2: Inspect (10 minutes)

1. Open the **Inspection page** address from your card.

   If the name does not open, ask your presenter for the board's IP address.
2. Read the line under **Use case**: **Model in use** names the model on your board. It was trained on pictures of
   complete trays only.
3. Click the sample `good 01`, then **Run Inspection**. The verdict is **PASS**.
4. Click **Next tray** and run a few of the `defect ...` samples. Each one is a **FAIL**, with red squares on the
   defect: a missing part, a reversed syringe, a wrong-colour cap, a thread, a stain.
5. Read a result: the verdict box gives the highest anomaly score and how many regions were marked. The totals count
   every inspection of the lot.

The model was never shown a defect. It marks what it has not seen on a complete tray.

## Part 3: Follow It in /IOTCONNECT (10 minutes)

Every inspection is published as it happens. The pictures stay on the board: the cloud gets the verdict, the scores,
the lot and its totals, and the name of the model that judged.

1. In /IOTCONNECT, open your device and look at its live telemetry. Run an inspection on the page and find the new
   record: `result`, `lot_id`, `inspected_count`, `reject_count`, `yield_pct`, `anomaly_max_score`, `image_name`,
   `model_name`.
2. Now run the station from the cloud. Send these commands to your device and watch the page follow:

   | Command | Parameter | What happens on the page |
   | --- | --- | --- |
   | `set-lot` | `LOT-0002` | A new lot starts and the totals go back to zero |
   | `inspect-sample` | `3` | The third sample in the list is inspected and counted, marked as requested from the cloud |
   | `inspect-sample` | `defect-missing-vial` | The sample with that name is inspected |

## Part 4: Train Your Own Model (18 minutes)

The model on your board came from an Edge Impulse project. Now you make your own from the same pictures and put it
on your board.

1. Open the Edge Impulse project your presenter shares and log in, or create your Edge Impulse account.
2. Select **Clone this project** and name your copy `Track A` followed by your initials. The copy holds the pictures:
   160 complete trays for training, and 30 complete and 52 defective trays for testing.
3. Open **Data acquisition** and look at the training set: every picture is labelled `no anomaly`. There is no
   defective tray in it.
4. Open **Visual Anomaly Detection**, under **Impulse design** in the menu on the left. Check that **Capacity** is
   `High` and select **Save & train**. Wait for **Job completed (success)**.
5. Open **Model testing** and select **Classify all**. The model now judges the test pictures, which it has never
   seen. The `anomaly` pictures should be flagged, the `no anomaly` ones not.
6. Open **Dashboard** > **Keys** and copy the project's API key. It starts with `ei_`.
7. On your board's page, open **Use a model you trained**, paste the key and select **Install**. The page shows each
   step: Edge Impulse builds the model for the board, the board downloads it and restarts the app. This takes a few
   minutes, and the page loses its connection for a moment at the end.

   From /IOTCONNECT instead: send the command `install-model` with the key as its parameter.
8. When the page is back, **Model in use** names your project. Run a good and a defective sample again.
9. Look at the telemetry in /IOTCONNECT: `model_name` is now your project's name. Every record says which model
   judged.

If your model is not ready in time, carry on with the one that came with the board: it was made the same way.

Afterwards, delete the API key in Edge Impulse Studio (**Dashboard** > **Keys**): it has done its work.

## Part 5: Tune the Threshold (9 minutes)

The model gives every region of a picture an anomaly score. The scores are not percentages, and their range
depends on the model. The **Anomaly threshold** decides which score fails a tray. `0` uses the threshold built into
the model: the hint under the field shows its value.

1. Run the five good samples and write down the highest score you see among them.
2. Run a few defective samples and write down the lowest score among those. The gap between the two numbers is your
   margin.
3. Set the threshold above that lowest defective score and select **Apply**, or send `set-threshold` from
   /IOTCONNECT. Run that defective sample again: it now passes. A tolerant threshold lets a real defect through.
4. Set the threshold back to `0`.

Your presenter's screen shows every station in the room: lots, counts, yield and the model on each board. Watch what
happens there when a new lot is started on all of them at once.

## What You Built

- A model trained only on normal pictures, which flags what it has never seen.
- An inspection station that judges a picture on the board and keeps the picture there.
- A cloud record of every inspection: verdict, scores, lot, totals and the model that judged.
- A station you can run from the cloud: new lot, new threshold, an inspection on request, a new model.

## The Board Is Yours

- Your /IOTCONNECT account and your device stay. Plug the board in where it has a network it knows and it
  reconnects by itself.
- To put it on your own Wi-Fi, connect it to a PC with [Arduino App Lab](https://www.arduino.cc/en/software/#app-lab-section)
  and add the network in App Lab's settings.
- The app, the [full lab](LAB.md) and the other examples are in the
  [repository](https://github.com/avnet-iotconnect/iotc-arduino-app-lab-demos). The full lab has a second track with
  real microscope pictures.
- Change the board's password if your presenter gave you a workshop password for it.

## With App Lab (optional)

If Arduino App Lab is on your laptop, connect the board by USB, or choose it from App Lab's board list while your
laptop is on the workshop Wi-Fi. Open the app `visual-inspection` under **My Apps** to see what runs on the board:

- `python/main.py` is under 800 lines. `judge()` decides pass or fail, `send_telemetry()` builds the cloud record and
  `on_relay_command()` handles the cloud commands.
- Under **Bricks**, **Visual Anomaly Detection** > **AI models** lists the models on the board, with the one in use.

## If Something Goes Wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The inspection page does not open | The laptop is not on the workshop Wi-Fi, or it does not resolve the board's name | Check the Wi-Fi. Ask your presenter for the board's IP address. Or open the page on a phone that is on the workshop Wi-Fi |
| The page opens but says the connection to the board is lost | The app is starting, or restarting after a model install | Wait a minute and reload the page |
| The sign-up page refuses the board code | A typing mistake: the code has no `0`, `O`, `1`, `I` or `L` | Type it again from the card |
| The sign-up page says the email address is known | You already have an /IOTCONNECT account on this system | Ask your presenter |
| /IOTCONNECT shows no device | You are logged in with another account | Log out, and log in with the email address you signed up with |
| No **Clone this project** in Edge Impulse | You are not logged in | Log in, then open the presenter's link again |
| **Install** answers that the key is not accepted | The key was cut off when it was copied | Copy it again from **Dashboard** > **Keys** |
| **Install** answers that the project has no trained model | Training did not finish | Wait for **Job completed (success)** in step 4 of Part 4, then install again |
| There is no **Use a model you trained** on the page | The board has no model installer | Ask your presenter |
| Every tray fails, or every tray passes | The model in use does not fit the pictures | Read **Model in use**. Ask your presenter to put the ready-made model back |
| **FAIL** without red squares | Your threshold is below the model's own | Nothing is wrong: the model reports a region's position only when its score is over its own threshold |
| Fewer records in the cloud than inspections | The board forwards one record every 5 seconds | Nothing is lost that matters: the next record carries the correct totals |
