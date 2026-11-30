# Motion Detection Logic

The implemented detector uses OpenCV MOG2 background subtraction. Each frame
is preprocessed, converted to a foreground mask, filtered by minimum contour
area and configured zones, then passed through persistence confirmation and
the event state machine. Bounding boxes and category heuristics are drawn on
recorded event frames.

The UI exposes sensitivity from 1–10 (higher means more sensitive), minimum
contour area as a percentage of frame area, confirmation persistence and the
quiet period. A bounded pre-roll buffer can include frames preceding confirmed
motion. Include zones restrict detection to configured rectangles; exclude
zones suppress motion within them.

The broad human/pet/vehicle labels are based on contour shape and are not a
trained classifier. Motion is not proof of a person or an intrusion.
Lighting/shadows, camera shake, moving backgrounds, compression, low contrast,
occlusion, camera angle and background adaptation can cause false alarms or
missed events. Real-world precision/recall and robustness remain unmeasured
until suitable labelled, consented footage is available.
