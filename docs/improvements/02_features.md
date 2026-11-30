# Features

The brief's minimum (import video, detect motion, save annotated clips) works. The scenario text in the brief also asks for motion in selected areas, categories of movement (human, pet, vehicle) and IoT integration. None of those exist yet. The brief says complex AI models are not necessary, so these tickets lean on classical image processing and say where accuracy will be limited.

Implementation is 40 of 100 marks and the top band needs "excellent coding of additional features that are useful to the application scenario". FEAT-01 to FEAT-04 are the core set.

---

## FEAT-01: Selected areas (zones)

- Priority: P1 · Effort: M · Rubric: Implementation, Design
- Brief: "detect motion in selected areas of the home"

**Problem.** The whole frame is analysed. A resident cannot exclude a window with passing traffic or a TV.

**Acceptance criteria**
- [ ] The user defines one or more zones as rectangles (polygons are optional).
- [ ] Each zone has a name, for example "Front door", and can be set to include or exclude.
- [ ] Motion outside included zones is ignored. Bounding boxes outside zones are not drawn.
- [ ] Zone outlines are drawn faintly on the preview and on clips.
- [ ] The zone name is stored with the event.
- [ ] Synthetic test T15 from `docs/14_TESTING_AND_EVALUATION.md`: motion outside the zone gives 0 events, motion inside gives 1.

**Approach.** Build a binary mask once per video size. Multiply it with the foreground mask in `MotionDetector.detect()` before contour search. Store zones as JSON in settings. For input, use percent sliders for x, y, width and height first. A drawing canvas is a later upgrade.

---

## FEAT-02: Movement categories (human, pet, vehicle, other)

- Priority: P1 · Effort: L · Rubric: Implementation, Evaluation
- Brief: "Categorise different movements e.g., human, pet, vehicle, etc."

**Problem.** Every event is labelled "Motion". A resident cannot tell a person from a cat without opening the clip.

**Acceptance criteria**
- [ ] Each event gets a category: `human`, `pet`, `vehicle` or `unknown`.
- [ ] The category is drawn on the clip, stored in the database and shown in the event list.
- [ ] `unknown` is a valid result. The system never forces a guess.
- [ ] Accuracy is reported as a confusion matrix on labelled clips (TEST-04, TEST-05).
- [ ] The report states the limits plainly (camera angle, distance, lighting).

**Approach (classical, explainable).**
1. Collect per-object features from the motion contour: area as a fraction of the frame, bounding-box aspect ratio, speed in pixels per second from centroid movement, and time in view.
2. Rule set, tuned on the labelled clips: tall and narrow and slow suggests human, small and low suggests pet, wide and fast suggests vehicle.
3. Optional confirmation for `human` with OpenCV's built-in HOG people detector (`cv2.HOGDescriptor`) run on the motion crop. This is a classical method (Dalal and Triggs, 2005, to be checked and cited) and not a deep network.
4. Optional upgrade: a small pretrained detector through `cv2.dnn`. It would be more accurate, but it adds a model file, a licence check, and more to explain in a viva. Only do this if the rule set fails on the evaluation clips.

**Note.** Size rules depend on where the camera sits. Add a per-camera setting such as "typical person height in pixels".

---

## FEAT-03: Simulated IoT alert and light

- Priority: P1 · Effort: M · Rubric: Implementation, Design
- Brief: "may integrate with IoT devices to send alerts or trigger a light. … IoT devices may be simulated."

**Problem.** Nothing reacts when an event happens.

**Acceptance criteria**
- [ ] A new `cctv/alerts.py` defines a small `AlertSink` interface with `on_event_start` and `on_event_saved`.
- [ ] Sink 1: log sink writes to the database and `data/alerts.log`.
- [ ] Sink 2: virtual light. The UI shows a lamp that turns on at event start and off a set time after the event ends.
- [ ] Rules choose what triggers what, for example "human in Front door zone → light on and alert", "pet → log only".
- [ ] An "Away mode" toggle arms or disarms alerts.
- [ ] An alert entry links to its clip.
- [ ] For file analysis the light state is drawn against video time on the motion timeline (UI-04). For live input it changes in real time.
- [ ] Optional: an MQTT sink that publishes to a local broker, behind an off-by-default setting.

---

## FEAT-04: Richer clip annotation and sidecar metadata

- Priority: P1 · Effort: S · Rubric: Implementation
- Brief: "Save the video segments … with annotated information"

**Problem.** Annotation is a green box and the text "Motion 00:12.4". There is no event number, category, zone or confidence.

**Acceptance criteria**
- [ ] A banner on every clip frame shows event number, category and clip time.
- [ ] Boxes are labelled with the category.
- [ ] Pre-roll frames are marked (for example "pre-roll") so a reviewer knows the box is not yet confirmed.
- [ ] A `<clip>.json` file is written next to each clip with event id, source name, start and end in source time, category, zone, settings and software version.
- [ ] Text stays readable on bright and dark frames (outline or dark backing).

---

## FEAT-05: Object tracking

- Priority: P2 · Effort: M · Rubric: Implementation
- Brief: "Detecting and tracking moving objects"

**Acceptance criteria**
- [ ] Each moving object gets an ID that persists across frames and appears in the annotation.
- [ ] A short trail (last 20 to 30 centroids) is drawn behind each object.
- [ ] Synthetic test: one object crossing the frame keeps one ID for 50 frames.
- [ ] A crossing test with two objects is run, and any ID swap is documented as a limitation.
- [ ] The tracker supplies speed to FEAT-02.

**Approach.** Nearest-centroid matching with a maximum distance and a `max_disappeared` frame count. About 60 lines and easy to explain.

---

## FEAT-06: Live webcam input

- Priority: P2 · Effort: L · Rubric: Implementation
- Brief: "Live video feed"
- Depends on: TECH-06

**Acceptance criteria**
- [ ] The user picks a camera and starts it explicitly. It never starts on page load.
- [ ] A visible indicator shows when the camera is on.
- [ ] The same detection, clip and alert code runs on live frames.
- [ ] A 60-second live run completes without a crash. Dropped frames and frames per second are measured.
- [ ] Stop closes the camera and saves any open clip.
- [ ] On Windows, `cv2.CAP_DSHOW` is tried first.

---

## FEAT-07: H.264 re-encode, thumbnails, smaller web copies

- Priority: P2 · Effort: M · Rubric: Implementation
- Brief: "Image and video compression for improved online access"
- Closes: BUG-05

**Acceptance criteria**
- [ ] Clips are re-encoded to H.264 MP4 after saving (ffmpeg, preset `veryfast`, CRF around 23). Check which ffmpeg source works on the demo machine: system install or the `imageio-ffmpeg` package.
- [ ] A JPEG thumbnail is saved for each event and shown in the list.
- [ ] Optional 720p copy for sharing.
- [ ] The report gives file size before and after for the test clips.
- [ ] If ffmpeg is missing the app still saves the original clip and tells the user.

---

## FEAT-08: Event statistics and export

- Priority: P3 · Effort: S · Rubric: Implementation

**Acceptance criteria**
- [ ] Events per hour and per category over the stored data.
- [ ] CSV export of the event table.
- [ ] A download button for each clip.

---

## FEAT-09: Camera distortion correction

- Priority: P3 · Effort: M · Rubric: Implementation
- Brief: "Image processing for camera distortion"

**Acceptance criteria**
- [ ] A calibration script produces a camera matrix and distortion coefficients from checkerboard images (`cv2.calibrateCamera`).
- [ ] An option applies `cv2.undistort` before detection.
- [ ] Before and after frames from a wide-angle clip are included in the report, with a straight-line check.

---

## FEAT-10: Multi-camera coordination and stitching

- Priority: P3 · Effort: L · Rubric: Implementation
- Brief: "Multiple camera feed coordination", "Image/video stitching"

Not recommended before every P1 and P2 ticket is done. If time remains, a small demo with `cv2.Stitcher_create` on two overlapping views is enough for the report, and a simple "same time, two sources" event list covers coordination.
