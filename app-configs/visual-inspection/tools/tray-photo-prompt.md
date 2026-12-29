# Photo-Like Tray Pictures (Experimental)

The kit tray pictures of this example are drawings, made by [make_tray_images.py](make_tray_images.py). This
page holds a prompt for an image generator that describes the same tray as a photograph, for anyone who wants
Track A to look real.

> [!IMPORTANT]
> **Status, December 2026: not tested.** No picture set has been generated from this prompt and no model has
> been trained on one. The example, the guide and the hand-out still use the drawn pictures. Record what you
> find here.

## The Risk to Check First

A visual anomaly model learns what a good tray looks like from the training pictures. That only works when the
good trays are the same tray every time, with small differences. A generator that works from text alone draws
each picture afresh: the compartments, the parts and their places may differ from one picture to the next. A
model trained on good trays that all differ will not flag defects.

So generate three good trays first and compare them. Go on only if all three show the same five compartments
and the same parts in the same places.

If the generator accepts a reference picture, use it: generate one good tray you like, attach it to every
later request and add the sentence "Match the attached reference picture exactly: same tray, same parts, same
positions, same camera and light." If it can edit a picture, make each defect by editing a good tray instead
of generating it from scratch.

## The Prompt

It describes the layout of the drawn tray (see `assets/samples/tray/good-01.jpg`). Replace `{STATE}` in the
last line with one of the lines of the next section.

```text
A photograph taken by a fixed inspection camera looking straight down at a sterile
procedure-kit tray on a packing line. Square image, 1:1.

Camera and light: exactly top-down, with no perspective tilt, and the tray's edges
parallel to the edges of the frame. The tray is centred and fills about 88% of the
frame, with a narrow margin of matte light-grey work surface visible all around it.
Soft, even, diffuse white light from above, as in a light tent: short soft shadows
under the parts, no hard reflections, no glare. Everything is in sharp focus.
Natural colours and the slight grain of a real camera sensor.

The tray: one square tray of matte white thermoformed plastic with rounded corners
and a raised rim. It has five shallow recessed compartments with rounded corners,
separated by flat ridges:
- Across the whole top: one wide, low compartment.
- Down the left side, below it: one tall, narrow compartment.
- To the right of that, in the middle: one wide compartment.
- Bottom centre: one roughly square compartment.
- Bottom right: one roughly square compartment, slightly narrower.

The parts, one set, each lying flat in its own compartment:
- Top compartment: one empty 10 mL plastic syringe without a needle, lying
  horizontally. Its tip points left and its plunger end is on the right. Clear
  barrel with black graduation marks, a black rubber stopper, a white plunger rod.
- Left compartment: two identical round orange plastic caps with ribbed edges and
  a small white centre, seen from above. One sits in the upper half of the
  compartment and one in the lower half, with a clear gap between them.
- Middle compartment: one 10 mL clear glass vial of colourless liquid, lying on its
  side, horizontal. Its blue flip-off cap and aluminium crimp ring are on the left.
  A white label with a teal band reads "SODIUM CHLORIDE 0.9%" and "10 mL".
- Bottom centre compartment: one square alcohol prep pad in a sealed white foil
  sachet with crimped edges. A blue band on it reads "ALCOHOL PREP PAD".
- Bottom right compartment: one blue plastic pinch clamp, a rounded rectangle with
  a keyhole-shaped slot.

Nothing else is in the picture: no hands, no tools, no packaging film, no brand
names or logos, no captions, borders or watermarks.

Small natural differences from one picture to the next, and only these: the tray
sits a few millimetres off centre and is turned by less than one degree; each part
lies a millimetre or two off, or turned a degree or two, inside its compartment;
the light is very slightly brighter on one side.

State of this tray: {STATE}
```

## The State Lines

Use the first line for every good tray. Each of the others is one of the 13 defects of the drawn set: add
"Everything else is exactly as described." after it.

| Picture | Line to put in place of `{STATE}` |
| --- | --- |
| Good tray | Complete and correct. Every part is present, in its own compartment, exactly as described. |
| Missing cap | One of the two orange caps is missing, and its place is empty. |
| Missing syringe | The top compartment is empty. |
| Missing vial | The middle compartment is empty. |
| Missing pad | The bottom centre compartment is empty. |
| Missing clamp | The bottom right compartment is empty. |
| Wrong-colour cap | One of the two caps is blue instead of orange. |
| Syringe reversed | The syringe is turned end for end: its tip points right and its plunger end is on the left. |
| Vial unseated | The vial lies crooked, turned about 20 degrees, with one end riding up on the edge of its compartment. |
| Cap misplaced | One orange cap lies at the right end of the syringe compartment, and its place in the left compartment is empty. |
| Extra cap | A third orange cap lies in the left compartment, between the other two. |
| Thread | A thin dark thread about 4 cm long lies across the tray. |
| Debris | A few small dark particles lie in one compartment. |
| Stain | A yellow-brown liquid stain about 1.5 cm across is on the tray's surface. |

## With Edge Impulse's Synthetic Data Form

Edge Impulse Studio can generate pictures straight into a project. The form, as seen in December 2026, has
the fields below and none for a reference picture, so the check of the first section matters most here.
Above them it asks for a value that it stores as a secret. Use a project of its own for the trays, with
`Track A` or `tray` in its name.

| Field | Good trays | Defective trays |
| --- | --- | --- |
| **Prompt** | The prompt, ending with the good-tray line | The prompt, ending with one defect line |
| **Label** | `no anomaly` (the form opens with another label) | `anomaly` |
| **Number of images** | `3` for the first check, then about 190 | `4` for each of the 13 defects |
| **Quality** | `Low` for the first check, then a higher setting: the labels on the vial and the pad read better | The same |
| **Upload to category** | `Split 80/20 between training and testing` | The choice that sends everything to testing |

Defective trays must never be in the training set. About 190 good trays, split 80/20, give some 150 for training
and 40 for testing, close to the drawn set (160 and 30). Four of each defect give its 52 defective test trays.

Before training, look through the good trays and delete any in which a part changed its shape, its number or
its place. Then train as [LAB.md](../LAB.md) describes for Track A.

## If You Adopt the Generated Pictures

The app's samples must be made the same way as the pictures the model was trained on, or the results on the
page mean nothing. So these change together:

- `assets/samples/tray`: replace the 18 drawn samples with 5 good and 13 defective generated ones, one of each
  defect.
- `assets/samples/tray/usecase.json`: the notice on the page says "computer-drawn pictures". Make it
  "computer-generated pictures".
- `README.md`, `LAB.md`, `PRESENTER.md` and `assets/samples/README.md` describe the tray pictures as drawings
  and name `tray-pictures.zip` as the hand-out.
- The hand-out for Track A: a zip of the generated training and testing pictures, named `no anomaly.<id>.jpg`
  and `anomaly.<id>.jpg`.
