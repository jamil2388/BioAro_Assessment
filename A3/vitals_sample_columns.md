# vitals_sample.csv — column dictionary

**Synthetic data.** Generated for assessment. It is not a measurement of any product's accuracy and
must not be read as one.

60 captures from 24 subjects. For each capture: what a camera-based vitals estimator predicted, what
a reference medical device recorded, and metadata about the capture itself.

| Column | Meaning |
|---|---|
| `capture_id` | Unique id for the capture |
| `subject_id` | Subject. Several captures per subject, so rows are not independent |
| `fitzpatrick` | Skin-tone band: `I-II`, `III-IV`, `V-VI` |
| `lighting` | `bright`, `indoor`, `low` |
| `motion` | Subject movement during capture: `still`, `low`, `high` |
| `capture_duration_s` | Total seconds of video captured |
| `usable_window_s` | Seconds of that video the signal extractor could actually use |
| `frames_dropped_pct` | Percentage of frames discarded |
| `ref_device` | Which reference device was used |
| `ref_offset_s` | Seconds between the reference reading and the capture window. 0 means simultaneous; positive means the reference came later |
| `pred_hr_bpm` / `ref_hr_bpm` | Heart rate, predicted and reference |
| `pred_spo2_pct` / `ref_spo2_pct` | Peripheral oxygen saturation, predicted and reference |
| `pred_sys_mmhg` / `pred_dia_mmhg` | Predicted systolic / diastolic blood pressure |
| `ref_sys_mmhg` / `ref_dia_mmhg` | Reference systolic / diastolic blood pressure |
