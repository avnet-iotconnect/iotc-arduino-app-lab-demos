# Lab: Visual Inspection with a Model You Train

In this lab you train a visual anomaly model on pictures of normal items, run it on the UNO Q as a pass/fail
inspection station, and follow every inspection in /IOTCONNECT. The model only ever sees normal pictures during
training. On the board it flags whatever differs from them.

You choose what the station inspects.

| | Track A: kit trays | Track B: blood cells |
| --- | --- | --- |
| The pictures | Computer-drawn pictures of a procedure-kit tray: a syringe, a vial, a prep pad, a clamp and two caps | Real microscope photos of single red blood cells, published by the U.S. National Library of Medicine |
| Normal | A complete, correctly packed tray | An uninfected cell |
| Anomaly | A missing part, a reversed syringe, a wrong-colour cap, a thread, debris, a stain | A cell with a malaria parasite, visible as a dark stained spot |
| What to expect | Clear-cut results: every defect type is easy for the model | Real-data results: with the threshold Edge Impulse suggests, the model flags only the clearest cases. You tune the threshold to find more |
| Choose it for | Manufacturing quality: kit completeness and mix-ups | Real images, and seeing where a model's limits are |

Both tracks use the same app and the same steps. Only the pictures differ, and so does the model you train from
them. You can come back and do the other track afterwards ([Part 7](#part-7-go-further-optional)).

> [!NOTE]
> This is a demonstration of edge AI with cloud reporting. Track A is not a validated inspection method, and
> Track B is not a diagnostic test.

<img src="images/page-tray.png" alt="The inspection page with the kit tray use case: sample pictures on the left, use case, lot, totals and threshold on the right" width="800">

## Before You Start

You need:

- A UNO Q that is onboarded to /IOTCONNECT with the relay service installed: sections 1 to 4 of the
  [main README](../../README.md).
- This repository on the board, at `/home/arduino/iotc-arduino-uno-q-workshop` (section 2 of the main README).
- An Arduino account and an Edge Impulse account.
- The pictures for your track, on your PC: `tray-pictures.zip` or `cell-pictures.zip` from your presenter.
  Unzip it. It holds a `training` and a `testing` folder. To build the pictures yourself instead, see
  [The Pictures](README.md#the-pictures).

## Part 1: Create the App

A circled number in a step, such as ①, points to the mark with that number in the picture below the step.

1. In App Lab, open **Inspirations** ① in the sidebar and pick **Concrete Crack Detector** ②.

   <img src="images/lab-01-inspirations.png" alt="App Lab with Inspirations selected in the sidebar (mark 1) and the Concrete Crack Detector card among the apps (mark 2)" width="800">

2. Click **Copy and edit App** ① at the top right.

   <img src="images/lab-02-copy-and-edit.png" alt="The Concrete Crack Detector app in App Lab, with the Copy and edit App button at the top right (mark 1)" width="800">

3. Name the copy `visual-inspection` ① and click **Create new** ②. From here on you work in your copy: its top
   line reads **Apps / visual-inspection**.

   <img src="images/lab-03-name-the-app.png" alt="The Create new App dialog with the name visual-inspection typed in (mark 1) and the Create new button (mark 2)" width="640">

4. Open the App Lab terminal with the **>_** button at the bottom left of the window (① in the picture of step 5)
   and copy the lab's files into your app. To paste the three lines into the terminal, right-click.
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/python/* /home/arduino/ArduinoApps/visual-inspection/python/ && \
   cp -r /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/assets/* /home/arduino/ArduinoApps/visual-inspection/assets/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/visual-inspection/python/
   ```
   The commands assume that App Lab put your copy in the folder `visual-inspection`: `ls /home/arduino/ArduinoApps`
   shows the folder names. If yours differs, use it in place of `ArduinoApps/visual-inspection` in the three lines.
5. Check the result under **Files**: the `assets` folder now holds `samples` ② and `inspection.css` ③.

   <img src="images/lab-04-terminal-and-files.png" alt="Your copy of the app in App Lab: the terminal button at the bottom left (mark 1), and in the Files list the samples folder (mark 2) and inspection.css (mark 3) under assets" width="560">

The app now has the inspection page, the sample pictures of both tracks and the /IOTCONNECT code. It still has
the model of the concrete example, which knows nothing about trays or cells. That is the next part.

## Part 2: Train the Model

### Open Edge Impulse from App Lab

1. In App Lab, under **Bricks**, select **Visual Anomaly Detection** ① and open its **AI models** tab ②. The table
   lists the model your app uses now, **Concrete crack anomaly detection**: it came with the example.
2. Select **Add model** ③, then **Train new AI model**.

   <img src="images/lab-05-ai-models.png" alt="The Visual Anomaly Detection brick in App Lab: the brick in the Bricks list (mark 1), its AI models tab (mark 2) and the Add model button (mark 3) above the model table" width="800">

3. App Lab shows **Train your AI Model with Edge Impulse Studio**, with two steps. Click **Arduino sign in** ① and
   sign in, or create your Arduino account. Then select **Connect to Edge Impulse Studio** and finish in your
   browser: this connection is what lets App Lab find your project later. When App Lab says that your Arduino
   account is connected to Edge Impulse, select **Start to train your AI Model**. Edge Impulse Studio opens in
   your browser.

   <img src="images/lab-06-arduino-sign-in.png" alt="The page Train your AI Model with Edge Impulse Studio, with its two steps and the Arduino sign in button (mark 1)" width="640">

### Prepare the project

The two moving pictures in this part repeat. The strip under each one says which of its steps it is showing.

4. Edge Impulse Studio greets a new project with a **Welcome** dialog. Select **Or, get started manually** ① at
   its bottom left. The two use cases it offers are guided tours for other kinds of model.

   <img src="images/lab-12-welcome.png" alt="The Welcome dialog of Edge Impulse Studio with the use cases Audio detection and Image classification, and the link Or, get started manually at the bottom left (mark 1)" width="640">

5. Name the project after your track. The project has a generated name, such as `your-user-name-project-1`. On
   the **Dashboard**, click that name at the top of the page, type `Track A` or `Track B` ① and select **Change
   project name** ②. The inspection page shows this name, and warns you when the model in use does not belong to
   the use case you picked. A name that contains `tray` or `cell` is recognised as well.

   <img src="images/lab-09-name-the-project.gif" alt="Animation in two steps of the New project name dialog in Edge Impulse Studio: first with the generated project name, then with Track B typed into the name field (mark 1) and the Change project name button (mark 2)" width="480">

6. Check the project's target. **Target** ①, at the top right of Edge Impulse Studio, must name your board. If it
   shows anything else, such as `Cortex-M4F 80MHz` in the pictures, select it. In the dialog that opens, choose
   `Arduino UNO Q (Qualcomm QRB2210)` as the **Target device** ② and select **Save** ③. You do not need to change
   the other fields. App Lab only lists projects whose target is a board it supports.

   **Target** is this button, not **Devices** in the menu on the left. The **Devices** page connects a board to
   Edge Impulse to record data with it, which this lab does not do: your board never has to appear there.

   <img src="images/lab-10-target.png" alt="The top right corner of Edge Impulse Studio with the Target button (mark 1), here showing Cortex-M4F 80MHz" width="800">

   <img src="images/lab-14-target-device.png" alt="The dialog Configure your target device and application budget, with the Target device selector still on Cortex-M4F 80MHz (mark 2) and the Save button (mark 3)" width="520">

### Upload the pictures

7. On the **Dashboard**, under **Getting started**, select **Add existing data** and go on to the **Upload
   data** dialog. Set it as follows:
   - ① **Upload mode:** **Select a folder**.
   - ② **Choose Files:** the `training` folder of your pictures. The dialog then shows the number of files: 160
     for Track A, 300 for Track B.
   - ③ **Upload into category:** **Training**.
   - ④ **Label:** **Infer from filename**. The pictures are named for that: the label is the part of the file
     name before the first dot, `no anomaly` or `anomaly`.
   - ⑤ Select **Upload data** and wait for **Files that failed to upload: 0** ⑥ at the end of the upload output.
   - ⑦ Edge Impulse then asks **Are you building an object detection project?** Answer **No**. Each of these
     pictures carries one label for the whole picture, and object detection needs boxes drawn around objects.

   <img src="images/lab-11-upload-training.gif" alt="Animation in three steps of the Upload data dialog in Edge Impulse Studio: as it opens; with Select a folder (mark 1), 300 files chosen (mark 2), the category Training (mark 3), the label Infer from filename (mark 4) and the Upload data button (mark 5); and after the upload, with Files that failed to upload: 0 (mark 6) and the answer No (mark 7) to the question Are you building an object detection project?" width="800">

8. Upload the `testing` folder the same way, starting from **Add existing data** again, with one difference:
   **Upload into category** ③ is **Test**.
9. Check the result. Open **Data acquisition**: it shows the number of pictures ①, the training and the test
   set with the number of pictures in each ②, and the label of every picture ③. The picture shows Track B.

   <img src="images/lab-13-dataset.png" alt="The Data acquisition page of Edge Impulse Studio after both uploads of Track B: 420 items collected (mark 1), the tabs Training with 300 and Test with 120 pictures (mark 2) and the label no anomaly in every row of the Label column (mark 3)" width="800">

   The numbers must match this table. The training set must hold normal pictures only: the model learns what
   normal looks like from them, and one defective picture there teaches it that the defect is normal.

   | | Training set | Test set |
   | --- | --- | --- |
   | Track A: kit trays | 160 `no anomaly` | 30 `no anomaly`, 52 `anomaly` |
   | Track B: blood cells | 300 `no anomaly` | 60 `no anomaly`, 60 `anomaly` |

### Build and train the impulse

10. Open **Create impulse**, under **Impulse design** in the menu on the left. The picture shows the finished
    impulse.
    - In **Image data**, set **Image width** and **Image height** to `160` ①. Edge Impulse offers `96`: at `160`
      the model gets more of the fine detail in the pictures. The pictures are square, so the resize mode makes
      no difference.
    - Select **Add a processing block** and add **Image** ②.
    - Select **Add a learning block** and add **Visual Anomaly Detection - FOMO-AD** ③.
    - Select **Save Impulse** ④.

    <img src="images/lab-15-impulse.png" alt="The Create impulse page with the finished impulse: the Image data block with width and height 160 (mark 1), the Image processing block (mark 2), the Visual Anomaly Detection - FOMO-AD learning block (mark 3) and the Save Impulse button (mark 4)" width="800">

11. Open **Image** in the menu on the left. On the **Parameters** tab, leave **Color depth** at `RGB` and select
    **Save parameters** ①. On the **Generate features** tab, select **Generate features** ② and wait for **Job
    completed (success)** ③ in the feature generation output. The feature explorer then shows a dot for every
    training picture ④.

    <img src="images/lab-16-generate-features.gif" alt="Animation in four steps of the Image block in Edge Impulse Studio: the Parameters tab with the Save parameters button (mark 1), the Generate features tab with the Generate features button (mark 2), the output ending with Job completed (success) (mark 3), and the feature explorer filled with dots (mark 4)" width="800">

12. Open **Visual Anomaly Detection** in the menu on the left, where the name is cut short. Under **Training
    settings**, set **Capacity** ① to `High`: it opens on `Low`. A higher capacity lets the model describe the
    normal pictures more closely. Keep the other settings and select **Save & train** ②. Wait for **Model
    training complete** and **Job completed (success)** ③ in the training output. Edge Impulse reports no
    accuracy here, because the model has only seen normal pictures. The test follows in the next step.

    <img src="images/lab-17-train.gif" alt="Animation in two steps of the anomaly detection settings in Edge Impulse Studio: the settings with the Capacity selector set to High (mark 1) and the Save & train button (mark 2), then the training output ending with Model training complete and Job completed (success) (mark 3)" width="800">


### Test it

13. Open **Model testing** and select **Classify all** ①. Edge Impulse runs the test set, which the model has
    never seen. For every picture it lists the anomaly score ② and the result ③: a red row is a picture the model
    judged wrongly. **Results** ④ sums it up with the accuracy and a confusion matrix, which shows how many
    `anomaly` and `no anomaly` pictures landed on each side.

    <img src="images/lab-18-model-testing.png" alt="The Model testing page of Edge Impulse Studio for Track B: the Classify all button (mark 1), the Anomaly column with each picture's score (mark 2), the Result column (mark 3) and the Results panel with an accuracy of 99.17 percent and the confusion matrix (mark 4)" width="800">

14. Read the result:
    - **Track A:** the `anomaly` pictures should be flagged, the `no anomaly` ones not.
    - **Track B:** the picture shows the lab's own run. All 60 `anomaly` pictures were flagged, and 1 of the 60
      `no anomaly` pictures (1.7%): an accuracy of 99.17%. If far fewer of your `anomaly` pictures are flagged,
      check the image size in step 10 and **Capacity** in step 12.

    Edge Impulse sets the model's threshold from the highest scores in the training set. You will try other
    values on the board in [Part 6](#part-6-tune-the-threshold).

## Part 3: Install the Model on the Board

1. Go back to App Lab, to the **AI models** tab of the **Visual Anomaly Detection** brick. Your Edge Impulse
   project ① is now in the model table, under the model that came with the example. If it is not there, close
   App Lab, start it again and open the tab again. A project with the warning **Missing impulse** has not been
   trained yet.
2. Select the download button at the right end of your project's row ②. The row shows **Downloading…** while
   App Lab has the model built in Edge Impulse Studio and installs it on your board. The picture shows the row
   at that moment.

   <img src="images/lab-19-install-model.png" alt="The AI models tab of the Visual Anomaly Detection brick in App Lab: the table lists Concrete crack anomaly detection, with its round button filled, and under it the project Track B (mark 1), whose row shows Downloading at its right end (mark 2)" width="800">

3. When the download ends, App Lab puts your model in use: the round button at the start of its row ③ is now the
   filled one. To go back to another model later, select its round button.

   <img src="images/lab-20-model-in-use.png" alt="The model table after the install: the round button of Track B is filled (mark 3), the one of Concrete crack anomaly detection is empty" width="800">

If your project offers no download, build it in Edge Impulse Studio first: open **Deployment**, choose the UNO Q as
the **Deployment target** and select **Build**. This is the flow in
[Edge Impulse's guide for App Lab](https://docs.edgeimpulse.com/hardware/deployments/run-arduino-app-lab).

## Part 4: Inspect

1. Run the app in App Lab with **Run** at the top right, and open its page.
2. Under **Use case** ①, choose **Kit tray inspection** (Track A) or **Blood cell screening** (Track B). The page
   switches its sample pictures and its wording.
3. Read the line under the selector ②: **Model in use** must name your Edge Impulse project. If it names another
   model, or a warning asks you to check the model, go back to Part 3: a model trained on other pictures still
   answers, but its results mean nothing.
4. Click a normal sample ③, then **Run Inspection**:

   | | Normal samples | Expected verdict |
   | --- | --- | --- |
   | Track A | `good 01` to `good 05` | **PASS** |
   | Track B | `uninfected 01` to `uninfected 06` | **NO FINDING** |

   <img src="images/lab-07-choose-and-pick.png" alt="The inspection page with the kit tray use case: the Use case selector (mark 1), the Model in use line under it (mark 2) and the sample good 05 in the list of samples (mark 3)" width="800">

5. Click **Next tray** or **Next cell**, pick a defective sample and run it:

   | | Defective samples | Expected verdict |
   | --- | --- | --- |
   | Track A | the 13 `defect ...` pictures | **FAIL**, with red squares on the defect |
   | Track B | `parasitized 01` to `parasitized 08` | **FLAGGED**, with red squares on the parasite |

6. Read the result. The picture below shows Track B:
   - The verdict box ① gives the verdict, the highest anomaly score and how many regions were marked.
   - Red squares ② mark the regions the model flagged.
   - The totals ③ count every inspection of the lot or slide, and the line under them names the last one.
   - **Next cell** ④, or **Next tray** in Track A, takes you back to the samples.

   <img src="images/lab-08-read-the-result.png" alt="The inspection page with the blood cell use case after an inspection: the verdict FLAGGED with the highest anomaly score (mark 1), a red square on the parasite (mark 2), the totals and the last inspection (mark 3) and the Next cell button (mark 4)" width="800">

7. Run a handful more samples of both kinds.
8. Try a picture the app has never seen: choose **Upload Image** and upload any picture from the `testing` folder
   on your PC.

The two pictures of the inspection page come from a test model. Your model's name, scores and marks will differ.

## Part 5: Follow It in /IOTCONNECT

Every inspection is published as it happens. The pictures stay on the board: the cloud gets the verdict, the
scores, the lot and its totals, and the name of the model that judged.

1. Open your device in /IOTCONNECT and look at its telemetry, as in section 6 of the main README. Run an
   inspection and find the new record: `result`, `use_case`, `lot_id`, `inspected_count`, `reject_count`,
   `yield_pct`, `anomaly_max_score`, `image_name`, `model_name`.
2. Now drive the station from the cloud. Send these commands to your device and watch the page follow:

   | Command | Parameter | What happens on the page |
   | --- | --- | --- |
   | `set-lot` | `LOT-0002` | A new lot starts and the totals go back to zero |
   | `inspect-sample` | `3` | The third sample in the list is inspected and counted, marked as requested from the cloud |
   | `inspect-sample` | `good-01` (Track A) or `uninfected-01` (Track B) | The sample with that name is inspected |
   | `set-threshold` | a number | The anomaly threshold changes. `0` goes back to the model's own |

Each record carries the lot's totals, so the cloud has the right count even if a record is lost on the way.

## Part 6: Tune the Threshold

The model gives every region of a picture an anomaly score. The scores are not percentages, and their range
depends on your model. The **Anomaly threshold** on the page decides which score fails a picture:

- `0` uses the threshold built into your model. The hint under the field shows its value.
- Any other number fails a picture when its highest score reaches that number.

The verdict box shows the highest anomaly score of every inspection. Use it to find your own threshold.

### Track A: kit trays

1. Run the five good samples and write down the highest score you see among them.
2. Run a few defective samples and write down the lowest score among those. The gap between the two numbers is
   your margin.
3. Set the threshold above that lowest defective score, click **Apply**, and run that defective sample again. It
   now passes. A tolerant threshold lets a real defect through.
4. Set the threshold back to `0`.

### Track B: blood cells

1. Run the six `uninfected` samples and write down the highest score among them.
2. Run the eight `parasitized` samples and the two `parasitized faint` ones, and write down the lowest score
   among them. It is likely to be one of the faint ones: their stain is small. The gap between the two numbers
   is your margin.
3. Make the threshold tolerant: set it above that lowest score, click **Apply**, and run that sample again. It
   now comes back **NO FINDING**. A tolerant threshold lets a faint case through.
4. Make the threshold strict: set it just above the highest uninfected score from step 1. Then choose **Upload
   Image** and inspect several `no anomaly` pictures from the `testing` folder on your PC, one after the other.
   Some of them are likely to be **FLAGGED** now: in the lab's own run, `no anomaly.cell-t017.jpg` and
   `no anomaly.cell-t026.jpg` were among them. A strict threshold is paid for with false alarms.
5. Set the threshold back to `0`.

A picture that is flagged only because of your lower threshold shows no red squares. The model reports the
position of a region only when its score is over the model's own threshold.

### Make it permanent (optional)

The threshold on the page lasts until the app restarts. To keep it, put it into the model: in Edge Impulse Studio,
set the confidence threshold on the **Model testing** page to the value you found, then install the model again
from the brick's **AI models** tab in App Lab (**Update** on its row, or **Model options** > **Uninstall** and a new
download). The marks then follow your threshold too.

## Part 7: Go Further (optional)

- **Do the other track.** Train a second Edge Impulse project on the other pictures (Parts 2 and 3), then choose
  the other use case on the page. The brick runs one model at a time: the one whose round button is filled in its **AI models** tab. You can also
  switch the use case from the cloud with the command `set-use-case` and the parameter `tray` or `cells`.
- **Use your own pictures.** Photograph something of your own, train on the good ones and add it to the app as a
  third use case: [Add Your Own Use Case](README.md#add-your-own-use-case).
- **Read the code.** `python/main.py` in your app is under 600 lines. `judge()` decides pass or fail,
  `send_telemetry()` builds the cloud record and `on_relay_command()` handles the cloud commands.

## If Something Goes Wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The page still shows the concrete crack example | The lab's files were not copied, or the browser shows an old copy | Run the copy command of Part 1 again, restart the app and reload the page with Ctrl+F5 |
| "No sample pictures for this use case yet" | The `assets` folder was copied without its `samples` folder | Run the copy command of Part 1 again: the second line needs `cp -r` |
| **Model in use** names another model, or the page asks you to check the model | Your model is not the one in use, or its name has neither your track (`Track A`, `Track B`) nor `tray` or `cell` in it | In the brick's **AI models** tab, select the round button at the start of your model's row, then restart the app |
| Every picture fails, or every picture passes | The model does not match the use case, or defective pictures went into the training set | Check **Model in use**. In Edge Impulse Studio, check that the training set holds only `no anomaly` pictures, then train again |
| Your project is not in the **AI models** table | App Lab reads your projects through its own connection to Edge Impulse, and lists those whose target is your board and whose impulse fits the brick | 1. In App Lab, select **Add model**, then **Train new AI model**. If App Lab asks you to sign in or to **Connect to Edge Impulse Studio**, do that (Part 2, step 3). 2. In Edge Impulse Studio, set **Target**, the button at the top right, to your board (Part 2, step 6). The **Devices** page is not the place. 3. Check that the learning block is **Visual Anomaly Detection - FOMO-AD** (Part 2, step 10). 4. Close App Lab and start it again: it does not always pick up a change made in Edge Impulse Studio while it is open |
| You answered **Yes** to **Are you building an object detection project?** | The project now expects boxes drawn around objects | In Edge Impulse Studio, open **Dashboard** and set **Labeling method**, under **Project info**, to **One label per data item** |
| Edge Impulse does not offer the visual anomaly detection block | It may not be part of your Edge Impulse plan | Ask your presenter for a ready-made model |
| "No answer from the board" after **Run Inspection** | The app is still starting, or it has stopped | Wait a moment and try again. Check the app's logs in App Lab |
| **FLAGGED** or **FAIL** without red squares | Your threshold is below the model's own | Nothing is wrong: see Part 6 |
| Telemetry arrives without `result`, `lot_id` or `use_case` | The device template in /IOTCONNECT lacks this lab's fields | See [Device Template](README.md#device-template) |
| No telemetry at all | The relay service is not connected | Section 6 of the [main README](../../README.md#6-run-the-app-and-confirm-telemetry) |
| Fewer records in the cloud than inspections | The relay forwards one record every 5 seconds | Nothing is lost that matters: the next record carries the correct totals |

## What You Built

- A model trained only on normal pictures, which flags what it has never seen.
- An inspection station on the UNO Q that judges a picture locally and keeps the picture on the board.
- A cloud record of every inspection: verdict, scores, lot, totals and the model that judged.
- A station you can run from the cloud: new lot, new threshold, an inspection on request.
