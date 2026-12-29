# Presenter Notes: Visual Inspection Lab

For the person running [the lab](LAB.md). Attendees choose between two tracks in the room, kit trays or blood
cells, train their own model in Edge Impulse and run it on their UNO Q. Everything they need on the board is in this
folder. What they need from you is listed here.

> [!IMPORTANT]
> **Status, December 2026:** the lab has been walked through on one board up to the installed model, for Track B
> only, and that model has been measured on the board. Parts 4 to 6 have not been walked through on the page
> with it, and Track A has not been trained. Finish the dry run in step 5 before you rely on the lab, then
> update this note.
>
> Done on a board, a factory-fresh UNO Q updated to App Lab 0.13.0 (App Lab CLI 0.15.0):
> - The preparation, sections 1 to 4 of the main README.
> - Part 1 of the lab, and Part 2 for Track B with an account on Edge Impulse's free plan: 300 training and 120
>   test pictures uploaded, the impulse built, the model trained and tested. The App Lab and Edge Impulse
>   pictures in the guide were taken there.
> - Part 3 for Track B: App Lab listed the project only after its **Target** was set to the board and App Lab
>   was restarted, then installed the model (14 MB) and put it in use.
> - The app itself, with the model that comes with the Concrete Crack Detector, which says nothing about trays
>   or cells: the page, inspections of samples and of an uploaded picture, both use cases, the threshold, the
>   lot, the wrong-model warning, the use case kept across a restart, telemetry with this lab's fields in
>   /IOTCONNECT, and the four cloud commands through the relay service.
>
> - The second Track B model (below): installed on the board from App Lab and measured there over the whole
>   test set and the page's samples.
>
> Not done yet: a walk through Parts 4 to 6 on the page with the second Track B model, and all of Track A.
> For Track A with photo-like pictures in place of the drawn ones, an untested prompt for an image generator
> is in [tools/tray-photo-prompt.md](tools/tray-photo-prompt.md).
>
> **Track B was trained twice.** The first model, with Edge Impulse's default settings on cell pictures with
> a black background, flagged 11 of the 60 parasitized test cells (18%), and a lower threshold did not rescue
> it. The second, with the lab's current pictures and settings (the background in the cell's colour, 160 x
> 160, **Capacity** High), flagged all 60 of them and 1 of the 60 uninfected cells in Edge Impulse's Model
> testing: an accuracy of 99.17%. On the board it gave the same result. See
> [About the Cell Pictures](#about-the-cell-pictures).

## Before the Day

1. **Get this example onto the boards.** Attendees copy the app from the repository clone on their board
   (`/home/arduino/iotc-arduino-uno-q-workshop`). The clone must include `app-configs/visual-inspection`.

   Update the boards before the day. A board fresh from the box came with App Lab 0.7.0. The update of section 1
   of the main README took it to App Lab 0.13.0 (App Lab CLI 0.15.0), the version the guide's pictures show, in
   about 27 minutes on a fast connection: about 400 packages, a new kernel, the microcontroller firmware and
   2.7 GB of container images. After the update and section 4, 1.8 GB of the board's 9.8 GB system partition was
   free. Restart the board after the update, as the README says.
2. **Update the device template.** The lab sends 10 fields and uses 3 commands that a master template imported
   earlier does not have. They are listed under [Device Template](README.md#device-template). Attendees who
   import `app-configs/arduino-app-lab-template.json` from a copy of the repository that includes this example get
   them. In an account whose `arduino` template is already imported, add them by hand: without the fields,
   telemetry arrives without the inspection results.
3. **Check Edge Impulse access.** Every attendee needs an Arduino account and an Edge Impulse account. Sign in with
   an account of the kind attendees will use and confirm that Edge Impulse offers the visual anomaly detection
   learning block there. In the dry run, an account on the free plan offered **Visual Anomaly Detection -
   FOMO-AD** and trained the model.
4. **Build the pictures and zip them.** On a PC with Python and Pillow:
   ```bash
   python tools/make_tray_images.py --out tray-pictures
   python tools/make_cell_images.py --out cell-pictures
   ```
   The second command downloads 337 MB once. Zip the `training` and `testing` folders of each as
   `tray-pictures.zip` (about 40 MB) and `cell-pictures.zip` (about 2.5 MB), and add `SOURCE.txt` to the cell
   zip: it names the source of the pictures and carries their credit. Hand the zips out on a share or a stick, so that nobody downloads 337 MB
   over the room's network.
5. **Do a dry run of both tracks on one board**, start to finish, following [LAB.md](LAB.md). While you do, check
   the things this lab depends on and that only a board can show:
   - The page's **Model in use** line names your Edge Impulse project and its input size. With the model of the
     concrete example it read `Visual crack detection, 160 x 160 input`, which is that model's project name.
   - A normal picture's verdict box shows a highest anomaly score above 0. Part 6 of the lab needs the score of
     pictures that pass. With the concrete model every picture had a score, but none stayed under its threshold.
   - After you change the confidence threshold in Edge Impulse Studio, App Lab offers the model for update.

   Already seen on the board with the concrete model: the use case is still selected after the app restarts, and
   the red squares are readable on the small cell pictures. An inspection took about 0.2 seconds for a cell
   picture and a little over 1 second for a tray picture, which is larger.

   Write down what attendees will ask about: how long training and the model download take, the inference time,
   your model's own threshold, and typical scores of normal and anomalous samples in each track.

   Complete the pictures of the guide. `lab-01` to `lab-06` in `images/` show App Lab on a board, and `lab-09`
   to `lab-18` show Edge Impulse Studio: the Welcome dialog, naming the project, the target and its dialog, the
   upload of the training pictures, the finished data set, the impulse, generating the features, training and
   model testing (four of them are animations). `lab-15`, `lab-17` and `lab-18`, the impulse, the training
   and model testing, are from the second Track B run, with the lab's settings. `lab-16`, generating the
   features, is still from the first run: its first frame shows a cell on black, which the hand-out pictures
   no longer are. Replace that frame. `lab-19` and `lab-20` show the model table of App Lab while the first
   model, `Track B`, installs and afterwards. The three pictures of the inspection page (`page-tray`, `lab-07` and
   `lab-08`) come from the PC test with a stand-in model: replace them with pictures from the board. There are
   no pictures yet of Parts 5 and 6. Mark new pictures the same way: a frame around each control a step names,
   with the step's circled number beside it.
6. **Keep a ready-made model for each track.** Your two Edge Impulse projects from the dry run are the fallback for
   an attendee who cannot train. Arduino's documentation says that an App release bundles the custom models of the
   app, and that an installed release is read-only and locks the model selection. A release of your app with the
   tray model in use, and one with the cell model, would then be installable on any board. This has not been tried.
7. **Check the room's network.** The boards need internet access to download the model, and attendees need Edge
   Impulse Studio in a browser.

## In the Room

**Introducing the choice.** Both tracks teach the same thing, and the steps are identical.

- **Track A, kit trays:** the reliable one. The pictures are drawings, the defects are obvious, and it maps
  directly to kit completeness and mix-ups on a packaging line. Choose it for anyone who wants a clean result.
- **Track B, blood cells:** the realistic one. The photos are real. In the dry run the model flagged every
  parasitized sample, the faintest one only just, and the threshold exercise in Part 6 shows the trade-off
  between missed cases and false alarms. Say clearly that it is a technology demonstration and not a diagnostic
  test. The page says so too.

If time is short, run everyone on Track A and show Track B on your own board.

**Timing.** These are estimates, not measurements. Correct them after your dry run.

| Part | Minutes |
| --- | --- |
| 1. Create the app | 5 |
| 2. Train the model | 20 to 25 |
| 3. Install the model | 5 to 10 |
| 4. Inspect | 10 |
| 5. Follow it in /IOTCONNECT | 10 |
| 6. Tune the threshold | 10 to 15 |

**Where attendees get stuck.**

- **The wrong model is in use.** This is the most likely problem, and the page reports it: the **Model in use**
  line names the model, and a warning appears when that name has neither the track (`Track A`, `Track B`) nor
  `tray` or `cell` in it. That is why the lab asks attendees to name the project after their track.
- **The Edge Impulse project is not ready for App Lab.** In the dry run, Edge Impulse Studio opened with a
  **Welcome** dialog that offers two guided tours, on a project with a generated name and with **Target** set to
  `Cortex-M4F 80MHz`, not to the board. Arduino's documentation
  says App Lab lists only projects that target a supported board, so the lab has attendees check **Target**.
- **The project is not in App Lab's model table.** App Lab 0.13.0 reads the projects from Edge Impulse itself,
  through the connection made with **Connect to Edge Impulse Studio**, and lists a project for this brick when
  its **Target** is a UNO Q or VENTUNO Q and its impulse has the visual anomaly block. In the dry run the project
  stayed missing after **Target** was corrected, and appeared once App Lab was closed and started again. Tell
  attendees to restart App Lab first. Two wrong turns seen in the dry run: the **Devices** page of Edge Impulse
  Studio and its data forwarder. Neither is needed.
- **"Are you building an object detection project?"** Edge Impulse asks this after the first upload of
  pictures. The answer is **No**. The troubleshooting table of the lab says how to undo a **Yes**.
- **Defective pictures in the training set**, from uploading the `testing` folder into the training set. Every
  picture then passes.
- **A threshold below the model's own** flags pictures without drawing red squares. The lab explains it in Part 6.
- **Fewer cloud records than inspections** on the relay client, which forwards one record every 5 seconds. Each
  record carries the lot's totals, so the counts stay right.

## Talking Points

- The pictures never leave the board. The cloud gets verdicts, scores, lot totals and the name of the model.
- The model name in every record is the start of traceability: which model judged which lot.
- The threshold can be changed for a suspect lot from the cloud, without touching the board.
- Anomaly detection needs no defect pictures for training, which suits processes where defects are rare.
- Track B shows the other side: results are only as good as the training pictures. The tool that builds the cell
  set drops mislabelled and unclear pictures, and the [README](README.md#blood-cells) says what that does to the
  figures.

## About the Cell Pictures

They come from the malaria single-cell image set of the U.S. National Library of Medicine (NLM). Its
[data sheet](https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html) offers
the set for download and states no licence, and this repository's MIT licence does not cover the pictures.
NLM's [web policy](https://www.nlm.nih.gov/web_policies.html) asks for the credit "Courtesy of the National Library
of Medicine": the page shows it under its title for the blood-cell use case, and `SOURCE.txt` carries it, so
keep that file in the zip. The [paper](https://doi.org/10.7717/peerj.4568) that describes the set says the
slides were photographed at Chittagong Medical College Hospital in Bangladesh, and that the images are
de-identified and archived at NLM under an ethics approval.

Sixteen of the pictures are in this repository as samples, and `cell-pictures.zip` redistributes 420 more. If
you need an explicit licence for pictures you hand out, give attendees the tool instead of the zip, or run
Track A only.

**How well the model does.** The first dry run used cell pictures on the black background of the source set
and Edge Impulse's default settings (96 x 96, MobileNetV2 0.35, GMM, capacity Low). They gave a weak Track B
model: at the threshold Edge Impulse set, it flagged 11 of the 60 parasitized test cells and none of the 60
uninfected ones, an accuracy of 59.17% in Model testing.

A lower threshold (Part 6) does not rescue that model. Installed on the board, it gave the same 11 of 60 at its
own threshold of 4.5, and these figures for the same 120 test pictures at lower ones:

| Threshold | Parasitized cells flagged | Uninfected cells flagged |
| --- | --- | --- |
| 4.5 (the model's own) | 11 of 60 (18%) | 0 of 60 |
| 3.5 | 24 of 60 (40%) | 2 of 60 (3%) |
| 3.0 | 29 of 60 (48%) | 4 of 60 (7%) |
| 2.5 | 41 of 60 (68%) | 6 of 60 (10%) |
| 2.0 | 52 of 60 (87%) | 14 of 60 (23%) |

Of the page's samples as they were then, on black, it flagged 2 of the 10 parasitized ones at its own threshold
and 5 at 2.5, which is just above the highest score among the 6 uninfected samples (2.49). The model answered
in about 0.1 seconds a picture.

**What the lab uses now.** Three things changed after that run, all at once:

1. **The pictures:** the tool now paints the black around each cell in the cell's own colour. On the board, a
   model trained on other pictures marked the black corners and the jagged edge of every cell picture: they
   are the strongest features in the black pictures, and they hide the stain.
2. **The image size:** 160 x 160 in step 10 of Part 2. Edge Impulse offers 96 x 96.
3. **Capacity:** High in step 12 of Part 2. Edge Impulse offers Low.

With these, the second dry run gave a strong model. In Edge Impulse's Model testing, at the threshold Edge
Impulse set, it flagged all 60 parasitized test cells and 1 of the 60 uninfected ones (1.7%): an accuracy of
99.17%. The three changes were made together, so the runs do not show how much each one contributes.

Installed on the board, the model gave the same result at its own threshold, which is 4.5 again, and these
figures for the 120 test pictures at other thresholds:

| Threshold | Parasitized cells flagged | Uninfected cells flagged |
| --- | --- | --- |
| 8.0 | 51 of 60 (85%) | 0 of 60 |
| 6.0 | 58 of 60 (97%) | 0 of 60 |
| 5.3 to 5.5 | 60 of 60 | 0 of 60 |
| 4.5 (the model's own) | 60 of 60 | 1 of 60 (2%) |
| 3.0 | 60 of 60 | 3 of 60 (5%) |
| 2.5 | 60 of 60 | 11 of 60 (18%) |
| 2.0 | 60 of 60 | 21 of 60 (35%) |

The parasitized test cells scored 5.5 to 24.3, the uninfected ones 1.4 to 5.2: the two groups do not overlap.
The one false alarm is `no anomaly.cell-t013.jpg`, with 5.2. Of the 300 training pictures, 2 score above 4.5.
The model took about 0.1 seconds a picture.

The page's samples: the 8 parasitized ones scored 6.7 to 17.8 and the 6 uninfected ones 1.6 to 2.2. The two
faint ones scored 4.8 and 8.7, so `parasitized faint 01` is flagged only just. Part 6 of the lab uses that: a
threshold of 5 lets it through, and one of 2.3 flags 13 of the 60 uninfected test pictures. Parts 4 and 6 of
the lab were rewritten for this model. With the first one they had attendees recover missed cells.

The 16 pictures in `assets/samples/cells` have the cell-coloured background too: the samples must be made the
same way as the pictures the model was trained on, and a model trained on the black pictures gives
meaningless results on them.
