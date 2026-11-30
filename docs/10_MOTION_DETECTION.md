# Motion Detection Logic

Candidate: OpenCV background subtraction MOG2/KNN; compare frame-difference baseline if feasible. Choose from measured results.

Stages: frame prep; light blur; foreground mask; threshold/cleanup morphology if justified; contours/components; minimum area and ROI filter; temporal confirmation; overlay.

Parameters: model learning rate, sensitivity, minimum area, blur/morphology, ROI, persistence threshold, quiet period. Explain UI controls.

For each frame, preprocess, create mask, clean, extract/filter regions, confirm, update event manager, annotate. Challenges include light/shadows, camera shake, moving background, compression, low contrast, occlusion and background adaptation. Motion is not proof of person/intrusion. Evaluate static, movement, noise, lighting and shake; label ground truth.
