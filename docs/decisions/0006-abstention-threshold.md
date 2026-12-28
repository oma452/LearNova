# ADR 0006: Abstention threshold calibration

If the best dense retrieval score is below ABSTENTION_THRESHOLD, the tutor
abstains ("could not find this in your lessons") instead of answering from
weak context. The threshold is calibrated, not guessed:
eval/run_answers.py sweeps thresholds over best dense scores and picks the
Youden-J optimum. On the 2026-12-28 fake-backend run the optimum was 0.14,
close to the 0.15 default. Recalibrate after the paid OpenAI eval run,
because real embedding score distributions differ from the fake embedder.
