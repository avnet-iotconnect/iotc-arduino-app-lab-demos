# /IOTCONNECT-Enabled: visual-inspection

A pass/fail visual inspection station with a choice of what it inspects, as a medical-device example. It is an
adaptation of the Arduino **Concrete Crack Detector** example:

- https://github.com/arduino/app-bricks-examples/blob/main/inspirational/common/anomaly-detection/README.md

**Boards:** UNO Q and VENTUNO Q, with the same `python/main.py`. Setup for each board is under [How to Use in App Lab](#how-to-use-in-app-lab).

- **Running this as a workshop lab?** Attendees follow [LAB.md](LAB.md), step by step. The presenter prepares with [PRESENTER.md](PRESENTER.md).
- **One hour, prepared boards, attendees with only a browser?** Attendees follow [LAB-1H.md](LAB-1H.md). The presenter prepares with [PRESENTER-1H.md](PRESENTER-1H.md) and the scripts in [scripts/workshop](../../scripts/workshop/README.md).
- This page is the reference: what the example contains and how it works.

> [!IMPORTANT]
> This example needs a model that you train yourself: the model that ships with the Arduino example only knows concrete. The pictures to train it on are provided for both use cases. See [Train the Model](#train-the-model).

> [!NOTE]
> This is a demonstration of edge AI with cloud reporting. It is not a validated inspection method and not a diagnostic test.

## Overview

A visual anomaly model is trained only on pictures of **normal** items. On the board it scores every region of a new picture by how far it is from what it learned, so it flags a defect without ever having seen one.

The app turns that into an inspection station:

- Each picture is judged pass or fail and counted against the current **lot**.
- The web page shows the marked-up picture, the verdict and the lot's inspected, rejected and yield figures.
- Every inspection is published to /IOTCONNECT with the lot's running totals and the name of the model that judged.
- /IOTCONNECT can start a new lot, change the threshold, ask for an inspection and switch the use case.
- On a board prepared for a workshop, the page and /IOTCONNECT can also put a model you trained in use, without Arduino App Lab: see [Install a Model without App Lab](#install-a-model-without-app-lab).

The pictures stay on the board. Only the verdict, the scores and the position of the flagged regions go to the cloud.

## Use Cases

What the station inspects is a **use case**: a set of sample pictures and the words the page uses for them. Two come with the example, and the one in use is chosen on the page or from the cloud. The choice is kept across restarts.

| | Kit tray inspection (`tray`) | Blood cell screening (`cells`) |
| --- | --- | --- |
| Pictures | Computer-drawn pictures of a made-up procedure-kit tray | Real microscope photos of single red blood cells from the U.S. National Library of Medicine |
| Normal | A complete tray: syringe, vial, alcohol prep pad, pinch clamp, two caps | An uninfected cell |
| Anomaly | 13 defects: a missing part, a wrong-colour cap, a reversed syringe, an unseated vial, a misplaced or extra cap, a thread, debris, a stain | A cell with a malaria parasite, visible as a dark stained spot |
| Verdicts on the page | PASS, FAIL | NO FINDING, FLAGGED |
| Counted against | Lot (`LOT-0001`) | Slide (`SLIDE-0001`) |
| Samples in the app | 5 good, 13 defective | 6 uninfected, 8 parasitized, 2 parasitized with a faint spot |

The app does not know what the installed model was trained on. Each use case needs its own model, and the brick runs one model at a time. The page shows the name of the model in use, and warns when that name has neither the use case's track (`Track A`, `Track B`) nor its subject (`tray`, `cell`) in it, so name the Edge Impulse project accordingly.

## Files

- `python/main.py` (/IOTCONNECT-enabled app code)
- `assets/index.html`, `assets/app.js`, `assets/inspection.css` (the inspection page; they replace the page of the Arduino example)
- `assets/samples/tray/`, `assets/samples/cells/` (the sample pictures and the wording of each use case)
- `tools/make_tray_images.py`, `tools/make_cell_images.py` (build the training, test and sample pictures)
- `LAB.md` (the lab guide), `PRESENTER.md` (preparation notes), `images/` (screenshots for the guide)
- `LAB-1H.md`, `PRESENTER-1H.md` (the one-hour lab on prepared boards, and its preparation notes; its pictures are `images/1h-*.png`)
- `config.json` (telemetry/command definitions)
- `device-template.json` (per-example device template)

## The Pictures

The sample pictures are in the repository. The training and test pictures are not: build them on a PC with Python 3.9 or later and Pillow (`pip install pillow`). Both tools write the same layout:

- `training/`: normal pictures only
- `testing/`: normal and anomalous pictures
- `samples/`: the pictures that are also in `assets/samples/`

The file names carry the Edge Impulse labels, which Edge Impulse reads up to the first dot: `no anomaly.<id>.jpg` and `anomaly.<id>.jpg`. Both tools give the same pictures on every run.

### Kit trays

```bash
python tools/make_tray_images.py --out tray-pictures
```

This draws 160 good trays for training, 30 good and 52 defective trays for testing, and the 18 samples, in about a minute. The pictures are drawings, not photographs. Every good tray differs slightly from the others, the way a real station would: the tray is not put down in exactly the same place, the parts sit a little differently, and the light and the image noise change.

### Blood cells

```bash
python tools/make_cell_images.py --out cell-pictures
```

This downloads `cell_images.zip` (337 MB) from the National Library of Medicine into the current folder, unless it is already there or `--source` names it, and takes from it 300 uninfected cells for training, 60 uninfected and 60 parasitized cells for testing, and the 16 samples.

- **Source:** the malaria single-cell image set of the Lister Hill National Center for Biomedical Communications, U.S. National Library of Medicine (NLM): 27,558 photos of single cells from thin blood smears. See the [data sheet](https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html). The set is described in Rajaraman et al., [PeerJ 6:e4568 (2018)](https://doi.org/10.7717/peerj.4568).
- **Credit and licence:** Courtesy of the National Library of Medicine. That is the credit NLM's [web policy](https://www.nlm.nih.gov/web_policies.html) asks for. The page shows it under its title when this use case is selected, and `SOURCE.txt` carries it in the picture set the tool writes. The data sheet offers the set for download and states no licence. The pictures, including the 16 samples in `assets/samples/cells`, are not covered by this repository's [MIT licence](../../LICENSE).
- **Selection:** the tool keeps only clear-cut pictures. The labels of the source set are not perfect: some cells labelled uninfected show a stain, and some labelled parasitized show nothing a camera can see. A few wrong pictures in the training set are enough to hide the real cases. The tool measures how much of each cell is clearly darker than the rest of it. It keeps uninfected cells with no dark spot as normal, and parasitized cells with an easily visible spot as anomalies. `--no-filter` takes the pictures at random by their label instead.
- **Faint samples:** two of the samples are parasitized cells with a small, weak spot. They are there to show the model's limit: expect them to score lowest among the parasitized samples, one of them only just over the model's own threshold.
- Each output picture is the source picture centred on a square and resized to 256 x 256. `manifest.csv` names the source file of every picture.
- **Background:** the source pictures are cells cut out on black, with a jagged edge. The tool paints that black, and the dark rim of the cut-out, in the cell's own median colour, so that the outline of the cell stands out less than a stain inside it. The 16 samples in `assets/samples/cells` are made this way. `--background black` keeps the black: the selection of pictures and the file names are the same either way. The app's samples must be made the same way as the pictures the model was trained on: a model trained on the black pictures gives meaningless results on these samples.

Results with this selection are better than they would be on the whole set. That suits a workshop, and it is one reason this is not a diagnostic test.

### What to expect from the model

**From Edge Impulse, with the lab's settings (one run, blood cells):** an image size of 160 x 160, the **Image** block and **Visual Anomaly Detection - FOMO-AD** (MobileNetV2 0.35, GMM) with capacity High. At the threshold Edge Impulse set, the model flagged all 60 parasitized test cells and 1 of the 60 uninfected ones (1.7%). Model testing reported an accuracy of 99.17%. On a UNO Q the model gave the same result for the same 120 pictures. Every parasitized test cell scored higher there (5.5 to 24) than every uninfected one (1.4 to 5.2), and the model's own threshold is 4.5. Of the page's samples it flagged all 8 parasitized ones (6.7 to 17.8) and both faint ones (4.8 and 8.7), and none of the 6 uninfected ones (1.6 to 2.2). The model took about 0.1 seconds a picture.

**From Edge Impulse, an earlier run:** the cells on black (`--background black`) with Edge Impulse's default settings (96 x 96, capacity Low) flagged 11 of the 60 parasitized test cells (18.3%) and none of the 60 uninfected ones, an accuracy of 59.17%. On a board, no lower threshold rescued that model. Background, image size and capacity were changed together between the two runs, so they do not show how much each one contributes.

No Edge Impulse result exists yet for the kit trays.

**From a stand-in** for this kind of model, not from Edge Impulse (MobileNetV2 features and a Gaussian mixture, at 96 x 96 and 160 x 160). Treat these as indicative: for the cells on black, the stand-in's strongest setting was far more optimistic than the Edge Impulse run.

| Pictures | Result of the trial |
| --- | --- |
| Kit trays | All 52 defective test trays scored above all 30 good ones |
| Blood cells, `--background black` | Depends strongly on the model's capacity. With a threshold at the highest training score, which is what Edge Impulse suggests, the weakest settings caught 0% to 27% of the 60 parasitized test cells, a single full Gaussian 55% to 58%, and the strongest setting 78% to 95%. At most 2% of the uninfected cells were flagged |
| Blood cells, as the tool builds them | The same settings caught more: 15% to 60% with the weakest, 87% to 98% with the middle ones and 100% with the strongest, again with at most 2% of the uninfected cells flagged |
| Blood cells, `--background black --no-filter` | Roughly 60% to 90% of parasitized cells caught when 5% of uninfected cells are flagged (strongest setting) |

In every setting a hand-picked threshold did better than the suggested one, which is what Part 6 of the lab is about.

## Train the Model

[LAB.md](LAB.md#part-2-train-the-model) gives the steps one by one. In short:

1. In App Lab, open the app (after step 1 of [How to Use in App Lab](#how-to-use-in-app-lab)), select the **Visual Anomaly Detection** brick, open its **AI models** tab and choose **Add model** > **Train new AI model**. This opens Edge Impulse Studio. Check **Target** at its top right: App Lab lists only projects that target a supported board, such as `Arduino UNO Q (Qualcomm QRB2210)`. Arduino documents the flow in [AI Models in Arduino App Lab](https://docs.arduino.cc/software/app-lab/integrations/models/).
2. The project must be an image project with a **visual anomaly detection** learning block, which is the type App Lab offers for this brick. Check that your Edge Impulse plan includes that block.
3. Upload `training/` to the training set and `testing/` to the test set, letting Edge Impulse take the label from the file name (**Infer from filename**). Answer **No** when Edge Impulse asks whether you are building an object detection project. In the test set every picture must be labelled exactly `no anomaly` or `anomaly`, as [Edge Impulse describes](https://docs.edgeimpulse.com/studio/projects/learning-blocks/blocks/visual-anomaly-detection-fomo-ad).
4. Build the impulse as the lab does: an image size of 160 x 160, the **Image** processing block and the **Visual Anomaly Detection - FOMO-AD** learning block, with **Capacity** set to `High`. Train, then use **Model testing** to check the result and to choose the threshold. The installed model uses it.
5. Back in the brick's **AI models** tab, download your project's model. App Lab then puts it in use: the round button at the start of its row is the filled one. Without App Lab, see [Install a Model without App Lab](#install-a-model-without-app-lab).

Name the project after its track, `Track A` or `Track B`, or give it a name that contains `tray` or `cell`, so the page can tell whether the model fits the use case.

**With your own subject:** you need the item and a camera or phone on a fixed stand.

- **Photograph normal items** for the training set. Edge Impulse's guidance is to keep the background consistent and to include every orientation you expect to see at inspection time. In practice that means a fixed camera position, fixed lighting, and the item filling most of the frame. Between shots, vary what normally varies. A hundred or more photos is a reasonable starting point, not a rule.
- **Photograph defective items** for the test set only. Choose defects that are easy to see: hairline defects are likely to be too fine for the model on the UNO Q.
- **Keep a few photos aside** as the app's samples, some normal and some defective, not used for training.

## Install a Model without App Lab

A board prepared with [scripts/workshop/board_prep.sh](../../scripts/workshop/README.md) runs a small service, the model installer, next to the app. With it, a model trained in Edge Impulse Studio is put in use from a browser:

1. In Edge Impulse Studio, open **Dashboard** > **Keys** and copy the project's API key. It starts with `ei_`.
2. On the app's page, open **Use a model you trained** under the use case, paste the key and select **Install**. Or send the /IOTCONNECT command `install-model` with the key as its parameter.
3. The board asks Edge Impulse which project the key belongs to, has Edge Impulse build the model for the board, downloads it, selects it for the app and restarts the app. The page shows each step. This takes a few minutes, most of it the build.
4. The page comes back with the new model under **Model in use**, and /IOTCONNECT gets a record with `status` = `model` and the new `model_name`.

Give the project id as well (the number in the address of the project in Edge Impulse Studio) if the board cannot find the project from the key: the second field on the page, or `install-model` with `<project id> <key>`.

The project does not need its **Target** set to the board, and no Arduino account is involved: the board builds for itself. The model lands where App Lab keeps the models it installs, so App Lab lists it too.

About the key:

- From the page, the key goes from your browser to the board over the local network, and from the board to Edge Impulse. The board does not store it and does not write it to its logs.
- With the `install-model` command, the key also passes through /IOTCONNECT, which keeps it in the device's command history, and through the relay service, which prints the commands it receives to the board's journal. Use a key of a project made for the lab, and delete the key in Edge Impulse Studio afterwards.

A board without the installer does not show **Use a model you trained**, and answers `install-model` with a `status` = `error` record.

> [!NOTE]
> This path ran on one board on 31 December 2026, with the App Lab CLI 0.15.0. From the page, the first install of a project took 75 seconds and later ones about 30 seconds. `install-model` from /IOTCONNECT took 35 seconds. The board found the project from the key alone, and a key with the role **Ingestion + deployment** was enough. The path relies on the endpoint App Lab itself uses to install a model, `PUT /v1/models/ei/projects/<id>` of that service.

## Add Your Own Use Case

A use case is a folder in the app's `assets/samples` folder (`/home/arduino/ArduinoApps/<APP_LAB_FOLDER>/assets/samples`):

- The folder name is the use case's id. It must be lower-case letters, digits and hyphens, at most 24 characters.
- Every `.jpg`, `.jpeg` or `.png` file in it is a sample, listed in alphabetical order. The file name is the caption on the page and the `image_name` in telemetry.
- A `usecase.json` file in it makes the folder a use case and sets its wording. Every key is optional:

| Key | Meaning | Default |
| --- | --- | --- |
| `title` | Page title | the folder name |
| `item` | What one picture shows, singular | `item` |
| `normal` | What the model was trained on, plural | `normal items` |
| `lot` | What a run of inspections is counted against | `Lot` |
| `default_lot` | Id of the first lot | `LOT-0001` |
| `pass`, `fail` | The two verdicts | `PASS`, `FAIL` |
| `failed` | The verb for a failed item, as in "a tray is rejected when ..." | `rejected` |
| `inspected`, `rejected`, `yield` | Labels of the three totals | `Inspected`, `Rejected`, `Yield` |
| `notice` | A line shown under the title | none |
| `model_hint` | What the model's name should contain: one or more words or phrases, separated by commas, such as `cell, Track B`. The page warns when the name has none of them. Upper and lower case, spaces and punctuation make no difference: `Track B` also fits `track-b` | none |
| `order` | Position in the selector, lowest first. The lowest is the one a new app starts with | after the others |

The app reads the folders whenever the page asks for its state, so a new use case appears after a page reload. If `assets/samples` has no use case folder, the pictures directly in `assets/samples` are the samples of a single, generic use case.

Keep sample pictures to about 1024 pixels on the long side: the page loads every sample as a thumbnail.

## Device Template

Quickstart: use the shared master template at `app-configs/arduino-app-lab-template.json`. It is imported once during onboarding and contains the telemetry fields and commands of every example, so a single device can run all of them.
- Template code: `arduino`
- Template name: `arduino`

> [!NOTE]
> A master template imported before this example was added lacks its 10 new fields (`result`, `use_case`, `lot_id`, `inspected_count`, `reject_count`, `yield_pct`, `anomaly_max_score`, `anomaly_mean_score`, `image_name`, `model_name`) and 4 new commands (`set-lot`, `inspect-sample`, `set-use-case`, `install-model`). Add them to the template in /IOTCONNECT, or use the per-example template below.

Optional: `device-template.json` in this folder is a per-example template containing only this app's fields. Import it and bind a separate device to it if you prefer one template per example.
- Template code: `UnoQVI`
- Template name: `UnoQVisualInspection`

## Telemetry Fields

One record is sent for every inspection, and one when the lot, the threshold, the use case or the model changes.

| Field | Type | Meaning |
| --- | --- | --- |
| `UnoQdemo` | `STRING` | Always `visual-inspection` |
| `status` | `STRING` | `ok` (inspection), `ready` (page first opened), `lot`, `threshold`, `use-case`, `installing` (a model install started), `model` (a new model is in use), or `error` |
| `use_case` | `STRING` | Id of the use case in use: `tray`, `cells`, or your own |
| `result` | `STRING` | `pass` or `fail`, whatever words the use case shows on the page |
| `has_anomaly` | `STRING` | `true` when the result is `fail` |
| `lot_id` | `STRING` | Current lot |
| `inspected_count` | `INTEGER` | Pictures inspected in this lot |
| `reject_count` | `INTEGER` | Pictures failed in this lot |
| `yield_pct` | `DECIMAL` | Share of this lot that passed, in percent |
| `threshold` | `DECIMAL` | Anomaly threshold in use (`0` = the model's own) |
| `detection_count` | `INTEGER` | Regions marked on the picture |
| `anomaly_max_score` | `DECIMAL` | Highest anomaly score in the picture |
| `anomaly_mean_score` | `DECIMAL` | Mean anomaly score of the picture |
| `processing_time_ms` | `INTEGER` | Inference time |
| `input_type` | `STRING` | `sample`, `upload` or `cloud` |
| `image_name` | `STRING` | File name of the picture |
| `detections_json` | `STRING` | The 10 highest-scoring marked regions: `[{"score","x","y","w","h"}]` |
| `model_name` | `STRING` | Name of the model in use, which is the Edge Impulse project's name. Left out until the model has reported it |

The totals travel with every record, so the cloud keeps the right count even if a record is lost on the way.

## Commands

| Command | Parameters | Effect |
| --- | --- | --- |
| `set-lot` | `lot_id` | Starts a new lot and resets its totals |
| `set-threshold` | `threshold` | Sets the anomaly threshold (see below); `0` goes back to the model's own |
| `inspect-sample` | `sample` | Inspects one of the samples of the use case in use, named by file name (with or without extension) or by its number in the list |
| `set-use-case` | `use_case` | Switches to another use case, named by its id or its title. Starts that use case's first lot and sets the threshold back to `0` |
| `install-model` | `api_key` | Installs the model of an Edge Impulse project and puts it in use: the project's API key, optionally with the project id before or after it. Boards with the model installer only, see [Install a Model without App Lab](#install-a-model-without-app-lab) |

A command that cannot be carried out, such as an unknown sample, is answered with a `status` = `error` record.

## How Pass or Fail Is Decided

The model gives every region of the picture an anomaly score. The scores are not percentages and their range depends on the model, so read a few results before choosing a threshold. The page shows the model's own threshold when the model reports one.

- **Threshold `0` (default):** the picture fails when the model flags at least one region, using the threshold it was built with.
- **Threshold above `0`:** the picture fails when its highest score reaches the threshold, and only the regions reaching it are marked. A higher value fails fewer pictures. A value below the model's own threshold fails more, but those pictures show no marks: the model reports a region's position only when its score is over its own threshold.

## How to Use in App Lab

On either board, start in App Lab: open **Inspirations**, pick **Concrete Crack Detector** and click **Copy and edit App**. Note the folder
name App Lab gives the copy (`<APP_LAB_FOLDER>` below, under `/home/arduino/ArduinoApps`). Then follow the steps for
your board in the App Lab terminal.

### On the UNO Q

Prerequisites: sections 1 to 4 of the [main README](../../README.md) (onboarded device, relay service installed).

1) Copy the /IOTCONNECT-enabled python files, the inspection page and the relay client into the app:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/ && \
   cp -r /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/assets/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/assets/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   ```
   **Or, with the /IOTCONNECT brick** instead of the relay client (same `main.py`, telemetry and commands):
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   cp -r /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/assets/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/assets/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER>
   ```
   `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove` goes back to the relay client.
2) Install your model and select it in the brick's **AI models** tab ([Train the Model](#train-the-model)).
3) Run the app, open its page, choose the use case your model was trained for, inspect a sample and verify telemetry in /IOTCONNECT.

### On the VENTUNO Q

Prerequisites: sections 1 to 3 of the [main README](../../README.md) (onboarded device). The VENTUNO Q has no relay
service, so the app connects through the /IOTCONNECT brick (main README, section 7).

1) Copy the /IOTCONNECT-enabled python files and the inspection page, and add the /IOTCONNECT brick in direct mode:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   cp -r /home/arduino/iotc-arduino-uno-q-workshop/app-configs/visual-inspection/assets/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/assets/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --direct
   ```
   The script copies the brick into the app, lists it in `app.yaml`, turns `python/iotc_relay_client.py` into a
   shim so `main.py` runs unchanged on the brick, and copies the device credentials that `credentials.sh` saved in
   section 3 (`/home/arduino/.iotconnect`, or `/opt/demo` if you created it) into `<APP_LAB_FOLDER>/data/iotconnect`.
   If it reports `Missing .../iotcDeviceConfig.json`, run section 3 again, or point it at the folder with
   `--creds-from <folder>`. Delete `data/iotconnect` before exporting or sharing the app.
2) Install your model and select it in the brick's **AI models** tab ([Train the Model](#train-the-model)). The
   Edge Impulse project's target should be the board you run on: for a project created for the UNO Q, change
   **Target** in Edge Impulse Studio first.
3) Run the app, open its page, choose the use case your model was trained for, inspect a sample and verify telemetry in /IOTCONNECT.
   The first start installs the brick's /IOTCONNECT SDK, so the board needs internet access then. In App Lab's app
   logs, `Connected to /IOTCONNECT` confirms the link; if it does not appear, see
   [main README section 6](../../README.md#6-run-the-app-and-confirm-telemetry).

## Notes
- Telemetry is sent when something happens: opening the page for the first time sends a `ready` record, then each inspection or setting change sends one.
- **Run Again** inspects the same picture again and counts it again.
- The use case is remembered in the app's `data/use_case` file. The lot, its totals and the threshold are kept in memory: restarting the app starts again at the use case's first lot with threshold `0`.
- Switching the use case does not switch the model. Select the matching model in the brick's **AI models** tab and start the app again.
- On the UNO Q with the relay client, the relay forwards one record per app every 5 seconds. Inspections closer together than that still count, and the next record carries the correct totals.
- The relay service hands every cloud command to an app twice. The app ignores the second copy: the same command with the same parameter, arriving while the first is being handled or within half a second after it. An `inspect-sample` from the cloud therefore counts once. To inspect the same sample twice, send the command again a moment later.
- The relay service drops an app that has sent nothing for 60 seconds, and the relay client then waits 5 seconds before it connects again. A cloud command that arrives in those seconds reaches no app. The app therefore registers with the relay service again every 25 seconds, which publishes nothing.
- An uploaded picture is scaled down to 1024 pixels on its long side in the browser before it is sent to the board.
- If you change the device template in /IOTCONNECT, re-create the device or update it to match these fields.
