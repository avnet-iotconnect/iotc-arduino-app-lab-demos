# One-Hour Lab: Visual Inspection at the Edge

In this hour you run a pass/fail inspection station on your own Arduino UNO Q, follow it in /IOTCONNECT, and put a
model you trained yourself on the board. The station inspects procedure-kit trays: a syringe, a vial, a prep pad, a
clamp and two caps. Its model has only ever seen complete trays. On the board it flags whatever differs from them.

Your board is prepared: it is on the workshop Wi-Fi, it is registered in /IOTCONNECT, and it starts the inspection app
by itself. All you need is a browser. Arduino App Lab is optional ([With App Lab](#with-app-lab-optional)).

This is the short form of the [full lab](LAB.md), which starts from a board out of the box and takes two hours.

> [!NOTE]
> This is a demonstration of edge AI with cloud reporting. It is not a validated inspection method.

<img src="images/1h-00-overview.png" alt="What you build in this hour: Edge Impulse Studio trains a model on pictures of complete trays and passes it to your UNO Q; the UNO Q judges each tray and keeps the pictures; it sends verdicts, scores, lot totals and the model name to /IOTCONNECT and takes commands from it; you work on the board's inspection page in your browser or on your phone. Below, the five parts of the hour with their minutes" width="800">

A circled number in a step, such as ①, points to the mark with that number in the picture below the step.

## Your Card

The card next to your board tells you what is yours:

<img src="images/1h-01-card.png" alt="A workshop card for seat 7 with five marked lines: Board unoq-4f2c (mark 1), Device unoq3a4f2c (mark 2), Inspection page http://unoq-4f2c.local:7000 (mark 3), Sign up with the address of the sign-up page (mark 4) and Board code K7MQ4T (mark 5)" width="520">

| | On the card | What it is |
| --- | --- | --- |
| ① | **Board** | The board's name |
| ② | **Device** | Its name in /IOTCONNECT |
| ③ | **Inspection page** | The address of the page your board serves |
| ④ | **Sign up** | The address of the workshop's sign-up page |
| ⑤ | **Board code** | Six characters that tie your account to your board |

The values in the pictures of this guide are examples. Yours are on your card.

## Part 1: Power Up and Sign In (5 minutes)

1. Plug your board into USB power: a port of your laptop or a charger. It takes about a minute to start.
2. Connect your laptop to the workshop Wi-Fi. Your presenter shows its name and password.

   If your laptop cannot join it, stay on your own network and connect your phone to the workshop Wi-Fi instead.
   Use the phone for the board's page, and the laptop for everything else.
3. Open the **Sign up** address from your card. Enter your name, your email address and a password of your choice.
   The **Event code** ① is the one your presenter shows, and the **Board code** ② is the one on your card. Select
   **Create my login**.

   The page then names your board and gives you the two addresses you need next, framed in the picture: /IOTCONNECT
   and your board's inspection page.

   <img src="images/1h-02-sign-up.png" alt="The sign-up page on a phone, twice. Left: the form with name, email, company and password filled in, the Event code field (mark 1) and the Board code field (mark 2), and the Create my login button. Right: the answer You are signed up, with the board, the device and the login, and two framed addresses: the /IOTCONNECT address to log in at and the address of the board's inspection page" width="560">

4. Open the /IOTCONNECT address the page gives you. Enter your email address and select **Next**, then enter your
   password and select **Log In**. The **/IOTCONNECT Dashboard** opens after a few seconds.
5. In the menu on the left, point at the **Devices** icon ① and select **Device** ② in the list that opens.

   <img src="images/1h-13-iotc-devices-menu.png" alt="The menu on the left of /IOTCONNECT with the pointer on the Devices icon (mark 1): a list opens beside it, with Device as its second entry (mark 2)" width="480">

   The list has one device, yours: its **Unique ID** ③ is the **Device** on your card, and it is **CONNECTED** ④.
   Leave this browser tab open. You come back to it in Part 3.

   <img src="images/1h-14-iotc-device-list.png" alt="The Devices list of /IOTCONNECT with one row: the device's Unique ID, which is a link (mark 3), its name, the template arduino, its entity, and the green CONNECTED sign under Provisioning Status (mark 4)" width="800">

## Part 2: Inspect (10 minutes)

1. Open the **Inspection page** address from your card in a second browser tab.

   If the name does not open, try it once more. If it still does not, ask your presenter for the board's IP
   address.
2. Read the line under **Use case**: **Model in use** ① names the model on your board. It was trained on pictures
   of complete trays only.
3. Click the sample `good 01` ②, then **Run Inspection** ③.

   <img src="images/1h-03-inspection-page.png" alt="The inspection page with the 18 sample trays on the left and the controls on the right: the line Model in use: Track A, 160 x 160 input (mark 1), the selected sample good 01 (mark 2) and the Run Inspection button (mark 3)" width="800">

   The verdict ① is **PASS**: the model found nothing on this tray that it has not seen on a complete one.

   <img src="images/1h-04-pass.png" alt="The result of a good tray: the picture of the tray without any mark, and the green verdict box PASS with a highest anomaly score of 19.16, 0 regions marked and the time the inspection took (mark 1)" width="800">

4. Click **Next tray** and run a few of the `defect ...` samples. Each one is a **FAIL**, with red squares on the
   defect: a missing part, a reversed syringe, a wrong-colour cap, a thread, a stain.
5. Read a result:
   - The verdict box ① gives the verdict, the highest anomaly score and how many regions were marked.
   - Red squares ② mark the regions the model flagged: the darker the red, the higher the score. Here the clamp
     is missing from its nest.
   - The totals ③ count every inspection of the lot, and the line under them names the last one.
   - **Next tray** ④ takes you back to the samples.

   <img src="images/1h-05-fail.png" alt="The result of a tray without its clamp: the red verdict box FAIL with a highest anomaly score of 40.78 and 60 regions marked (mark 1), red squares over the empty clamp nest of the tray picture (mark 2), the totals 5 inspected, 2 rejected, 60% yield with the last inspection named under them (mark 3) and the Next tray button (mark 4)" width="800">

The model was never shown a defect. It marks what it has not seen on a complete tray.

The pictures of the inspection page were taken on a board with the workshop's kit-tray model. Your scores and
times can differ a little, and they will differ once your own model is on the board.

## Part 3: Follow It in /IOTCONNECT (10 minutes)

Every inspection is published as it happens. The pictures stay on the board: the cloud gets the verdict, the scores,
the lot and its totals, and the name of the model that judged.

<img src="images/1h-06-cloud-record.png" alt="What leaves the board. On the board: the picture of the tray with its red marks, which stays there. An arrow, one record as it happens, leads to /IOTCONNECT: the telemetry of the device with result fail, image_name defect-missing-clamp.jpg, anomaly_max_score 40.783, detection_count 60, lot_id LOT-0001, inspected_count 5, reject_count 2, yield_pct 60.0, threshold 0.0 and model_name Track A" width="800">

Keep two browser tabs side by side for this part: /IOTCONNECT and your board's inspection page.

1. In the /IOTCONNECT tab, select your device's **Unique ID** in the list of devices (mark ③ in Part 1). The
   device's page opens.
2. Select **Live Data** ①. Then run an inspection on your board's page. Within ten seconds its record appears at
   the top of the list ②, as one line of text. Find these names in it, each with its value: `result`, `lot_id`,
   `inspected_count`, `reject_count`, `yield_pct`, `anomaly_max_score`, `image_name`, `model_name`.

   The list holds only the records that arrive while **Live Data** is open. If it stays at **No telemetry data
   available**, run another inspection.

   <img src="images/1h-15-iotc-live-data.png" alt="The device's page in /IOTCONNECT with Live Data selected in the list on its left (mark 1). Under Telemetry, the newest record is on top (mark 2): one line of text with lot_id LOT-0001, inspected_count 2, reject_count 1, yield_pct 50, model_name Track A, result fail, image_name defect-missing-clamp.jpg and anomaly_max_score 40.783. The record of the inspection before it is under it" width="800">

3. Now run the station from the cloud. Select **Command** ①. Open the **Command** list ② and choose `set-lot`: the
   list is long, and typing `set` in it shortens it. Type `LOT-0002` under **Parameter Value** ③ and select
   **Execute Command** ④.

   <img src="images/1h-16-iotc-command.png" alt="The device's page in /IOTCONNECT with Command selected in the list on its left (mark 1): the Command list with set-lot chosen (mark 2), the Parameter Value field with LOT-0002 typed in (mark 3) and the Execute Command button (mark 4)" width="800">

   /IOTCONNECT answers **Command sent**. A few seconds later your board's page shows the lot `LOT-0002`, with its
   totals at zero.
4. Send two more commands the same way and watch the board's page follow:

   | Command | Parameter Value | What happens on the board's page |
   | --- | --- | --- |
   | `inspect-sample` | `3` | The third sample in the list is inspected: the totals count it, and the line under them names it with `requested from the cloud` |
   | `inspect-sample` | `defect-missing-vial` | The sample with that name is inspected and counted the same way |

   Both inspections also arrive under **Live Data**, like the ones you start on the page.

## Part 4: Train Your Own Model (18 minutes)

The model on your board came from an Edge Impulse project. Now you make your own from the same pictures and put it
on your board.

<img src="images/1h-07-your-model.png" alt="How your model gets onto your board, in five steps: 1 Train: clone the project in Edge Impulse Studio and train it. 2 Copy the key from Dashboard, Keys; it starts with ei_. 3 Paste it on your board's page under Use a model you trained and select Install, or send install-model from /IOTCONNECT. 4 The board does the rest: Edge Impulse builds the model, the board downloads it and restarts the app. 5 Your model judges: Model in use names your project, and so does every record" width="800">

1. Open the Edge Impulse project your presenter shares and log in, or create your Edge Impulse account.
2. Select **Clone this project** and name your copy `Track A` followed by your initials. The copy holds the pictures:
   160 complete trays for training, and 30 complete and 52 defective trays for testing.
3. Open **Data acquisition** and look at the training set: every picture is labelled `no anomaly`. There is no
   defective tray in it.
4. Open **Visual Anomaly Detection**, under **Impulse design** in the menu on the left. Check that **Capacity** ① is
   `High` and select **Save & train** ②. Wait for **Model training complete** and **Job completed (success)** ③ in
   the training output. The moving picture repeats: the strip under it says which step it is showing.

   <img src="images/lab-17-train.gif" alt="Animation in two steps of the anomaly detection settings in Edge Impulse Studio: the settings with the Capacity selector set to High (mark 1) and the Save & train button (mark 2), then the training output ending with Model training complete and Job completed (success) (mark 3)" width="800">

5. Open **Model testing** and select **Classify all** ①. The model now judges the test pictures, which it has never
   seen. For every picture it lists the anomaly score ② and the result ③, and **Results** ④ sums it up. The `anomaly`
   pictures should be flagged, the `no anomaly` ones not. The picture shows this page for another project, with
   blood cells in place of trays.

   <img src="images/lab-18-model-testing.png" alt="The Model testing page of Edge Impulse Studio: the Classify all button (mark 1), the Anomaly column with each picture's score (mark 2), the Result column (mark 3) and the Results panel with the accuracy and the confusion matrix (mark 4)" width="800">

6. Get an API key for your project. Open **Dashboard** and its **Keys** tab. If no API key is listed there,
   select **+ Add new API key**, give it a name such as `board`, choose the role `Ingestion + deployment` and
   select **Create API key**. Copy the key and keep it at hand until step 7 is done. It starts with `ei_`.

   The same tab also lists HMAC keys: those are not what the board needs.
7. On your board's page, open **Use a model you trained** ①, paste the key ② and select **Install** ③.

   <img src="images/1h-08-install-model.png" alt="The inspection page with the panel Use a model you trained open under the use case (mark 1): the API key field with a key pasted, shown as dots (mark 2), the optional Project ID field and the Install button (mark 3)" width="800">

   The button reads **Installing...**, and the line under it ① names each step: Edge Impulse builds the model for
   the board, the board downloads it and restarts the app. This takes a minute or two. While the app restarts,
   the page says that the connection to the board is lost. Leave it open: it carries on by itself.

   <img src="images/1h-09-installing.png" alt="The same panel while the board works: the button reads Installing, and the line under it says Edge Impulse is building the model for this board, then the board downloads it (mark 1)" width="800">

   From /IOTCONNECT instead: on the **Command** tab of your device, send the command `install-model` with the key
   as its **Parameter Value**, as in Part 3.
8. When the page is back, **Model in use** ① names your project, and the panel confirms the install ②. The totals
   of the lot start at zero again, because the app was restarted. Run a good and a defective sample again.

   <img src="images/1h-10-model-installed.png" alt="The inspection page after the install: the line Model in use: Track A PT, 160 x 160 input (mark 1), and in the panel the line Model 'Track A PT' is installed and in use (mark 2)" width="800">

9. Look at the next record under **Live Data** in /IOTCONNECT: `model_name` is now your project's name. Every
   record says which model judged.

If your model is not ready in time, carry on with the one that came with the board: it was made the same way.

Afterwards, delete the API key in Edge Impulse Studio (**Dashboard** > **Keys**): it has done its work.

## Part 5: Tune the Threshold (9 minutes)

The model gives every region of a picture an anomaly score. The scores are not percentages, and their range
depends on the model. The **Anomaly threshold** decides which score fails a tray. `0` uses the threshold built into
the model: the hint under the field shows its value.

1. Run the five good samples and write down the highest score you see among them.
2. Run a few defective samples and write down the lowest score among those. The gap between the two numbers is your
   margin.
3. Set the threshold ① above that lowest defective score and select **Apply** ②, or send `set-threshold` with that
   number from /IOTCONNECT. Run that defective sample again: it now passes ③. A tolerant threshold lets a real
   defect through. In the picture, a tray with a blue cap in place of an orange one scores 27.65 and passes a
   threshold of 28.

   <img src="images/1h-11-threshold.png" alt="A tray with a blue cap in place of an orange one, inspected with the anomaly threshold set to 28 (mark 1) and applied (mark 2): the verdict box reads PASS, with a highest anomaly score of 27.65 under the threshold of 28 (mark 3)" width="800">

4. Set the threshold back to `0`.

Your presenter's screen shows every station in the room: lots, counts, yield and the model on each board. Watch what
happens there when a new lot is started on all of them at once.

<img src="images/1h-12-fleet-view.png" alt="The presenter's fleet view: four tiles with 10 of 10 boards reporting, 77 inspected, 25 rejected and a yield of the room of 67.5 percent; a table with one row per board giving seat, board, device, last seen, lot, inspected, rejected, yield, last result and model; and a form that has just sent the command set-lot LOT-0004 to all 10 boards" width="800">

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
| The page opens but says the connection to the board is lost | The app is starting, or restarting after a model install | Wait a minute. If the page does not carry on by itself, reload it |
| The sign-up page refuses the board code | A typing mistake: the code has no `0`, `O`, `1`, `I` or `L` | Type it again from the card |
| The sign-up page says the email address is known | You already have an /IOTCONNECT account on this system | Ask your presenter |
| /IOTCONNECT shows no device | You are logged in with another account | Log out, and log in with the email address you signed up with |
| **Live Data** stays at **No telemetry data available** | It lists only the records that arrive while it is open | Leave it open, run another inspection and wait ten seconds |
| /IOTCONNECT answers **Command sent**, and nothing changes on the board's page | The board lost its connection to /IOTCONNECT at some time and found it again. Since then, commands do not reach it | Unplug the board and plug it in again. It is back in about two minutes, with the model it had |
| No **Clone this project** in Edge Impulse | You are not logged in | Log in, then open the presenter's link again |
| **Install** answers that the key is not accepted | The key was cut off when it was copied, or its role does not allow deployment | Copy it again from **Dashboard** > **Keys**. If that does not help, add a new key there with the role `Ingestion + deployment` |
| **Install** answers that the project has no trained model | Training did not finish | Wait for **Job completed (success)** in step 4 of Part 4, then install again |
| There is no **Use a model you trained** on the page | The board has no model installer | Ask your presenter |
| Every tray fails, or every tray passes | The model in use does not fit the pictures | Read **Model in use**. Ask your presenter to put the ready-made model back |
| **FAIL** without red squares | Your threshold is below the model's own | Nothing is wrong: the model reports a region's position only when its score is over its own threshold |
| Fewer records in the cloud than inspections | The board forwards one record every 5 seconds | Nothing is lost that matters: the next record carries the correct totals |
