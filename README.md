# AMR LearnLab

A Kannada-first quiz that teaches safe antibiotic use (antimicrobial resistance, AMR), answered by voice or tap, and built to measure whether it works. AMRSense challenge, Group 13. Version 0.3 (end-semester build).

**Status:** working prototype, tested end to end with scripted browser runs and unit tests. **Not done yet, and not possible with code alone:** native-speaker and clinical review of the question bank, ethics approval, real participant sessions, and a real Kannada speech recognition test. See [Running a study](#running-a-study).

## Run it

**Easiest:** double-click **`start.bat`**. It starts the app with the on-device Kannada speech model and opens it in the browser. Or in a terminal:

```
cd C:\Users\vaibh\Desktop\amr-learnlab
.venv\Scripts\python server.py
```

The app opens at **http://localhost:8000**. Keep the window open (Ctrl + C stops it). Use `--port 8001` if 8000 is busy.

**First time on a new computer:** double-click **`setup.bat`** once. It creates `.venv`, installs `faster-whisper` and downloads the Kannada model (about 250 MB). Without it the app still runs (`python server.py`, or even `python -m http.server 8000 --directory app`) but Kannada voice then uses the browser's online service.

- **Browser:** Chrome or Edge. Kannada read-aloud needs a Kannada voice: Edge has one, Chrome on Windows does not.
- **Before a demo:** click "Test microphone" on the start screen (it says which speech engine is active), allow the microphone, and leave "Study settings" on *Demo / practice* so the session is excluded from analysis.

## On-device Kannada speech recognition

Kannada voice answers are transcribed **on this computer** by a Whisper model fine-tuned for Kannada by the Speech Lab, IIT Madras (`vasista22/whisper-kannada-small`, Apache-2.0; reported WER 8.6% on its test set), run in its int8 CTranslate2 form (`ukta-app/whisper-kannada-ct2`) by `server.py` with `faster-whisper`. It needs no internet and no browser speech service, and the audio never leaves the computer.

- The page records the microphone, ends the clip about 1.3 s after the learner stops speaking (or on a second tap, or at 12 s), and sends 16 kHz audio to `server.py`.
- A voice-activity filter drops silence and noise first: without it the model invents words for silence (we saw "ಮುಕ್ತಾಯ" from a silent clip and "ಮೂರು" from noise).
- Checked on 8 held-out IISc-MILE Kannada test clips (100 s): character error 6%, word error 20% (mostly spacing and spelling variants), about 2 s to transcribe a short answer on a laptop CPU.
- English answers, and Kannada when the model is not installed, use the browser's speech service. "Study settings → Speech recognition" can force the browser service to compare the two; the engine used is logged per answer (`asr_engine`).

## What a session looks like

1. **Start:** full name, consent, language (Kannada or English), answer mode (Voice, Tap only, or Mixed), microphone test.
2. **Pre-test:** 4 questions, no timer, no feedback (so the test measures rather than teaches).
3. **Quiz game:** 6 rounds chosen adaptively from a 12-question pool. 30-second timer, 100 points per right answer plus up to 50 for speed, streaks, a "health buddy" face and mood bar, sound effects and soft background music.
4. **Post-test:** 4 parallel questions on the same topics (forms A and B swap order between learners).
5. **Results:** score, learning gain, what to remember, and data export.

After each game answer the right tile glows, a wrong one shakes, and a panel shows the correct answer with a one-line reason. "Read question", "Read answers" and "Read aloud" buttons speak the text.

## Voice answers

Learners tap the mic and **read their chosen answer aloud** (a clear part of it is enough; numbers are not used). The app shows a live level meter and the words it hears, and stops listening about a second after it recognises an answer, when the mic is tapped again, or after 12 seconds. Failures are explained on screen (no sound, no internet, microphone blocked). Music pauses while the mic listens or text is read aloud. After a voice answer the learner confirms "Did we hear you right?"; that answer is the ground truth for voice accuracy (H2).

## Study settings (research team only)

On the start screen under "Study settings":
- **Study group:** *Game group* (pre-test, game, post-test) or *Control group* (pre-test and post-test only). Comparing the two shows whether the game itself causes the gain.
- **Recording condition:** *Quiet room*, *Background noise*, *Dialect session*, or *Demo / practice* (excluded from analysis).

Turn the music off (header button) for real voice sessions so it does not affect the conditions.

## Data and analysis

Every answer is stored in the browser with 30 fields (name, group, condition, question, answer, correctness, response time, speech engine, transcript, confidence, speech delay, timeout, misconception, mood, "heard right?" and more). Sessions stay in the browser until exported: "Download this session" or "Download all sessions" on the results screen. Nothing is sent to a server by the app itself.

```
python experiments/analyze_learning.py path\to\amr_all_sessions_*.csv
```

prints H1 per group (mean gain with a 95% bootstrap confidence interval, game minus control) and H2 per condition and per speech engine (confirmed voice accuracy, quiet-to-noise drop), plus accuracy, response time and fallback-to-tap by language, condition and mode.

## Running a study

1. **Before anyone takes part:** a native Kannada speaker and a clinician or public-health reviewer check every question and explanation in `app/data/questions.json` (medically correct, natural Kannada, one right answer, no ambiguity, dialect-neutral). Set `meta.reviewed` to `true` only after both sign off. Get course or ethics approval; no patient data.
2. **Learning (H1):** each learner does one full session. Alternate *Game group* and *Control group* between learners (Study settings). Forms A and B are counterbalanced automatically. Click "Download all sessions" at the end of each day and report confidence intervals, not just the mean.
3. **Voice (H2):** run the same questions in a quiet room, with a fixed background-noise clip at a fixed volume, and with speakers of different dialects, setting the recording condition before each session. Keep each speaker's dialect in your own sheet, not in the app. Turn the music off. Ask learners to answer "Did we hear you right?" after every voice answer. To compare the on-device model with the browser service, run separate sessions with each (Study settings → Speech recognition) on the same questions. For word and character error rates, take the transcripts from the `asr_transcripts` column, write the correct text by hand, and use `experiments/metrics.py`.
4. **Practice and demos** use the *Demo / practice* condition, so they are left out of the analysis.

## Hypotheses

- **H1:** the game improves knowledge. Holds if the mean post-minus-pre gain is at least 1 of 4 with a 95% CI above 0; the control group tests whether the game caused it.
- **H2:** noise lowers voice accuracy. Holds if confirmed voice accuracy drops by at least 10 percentage points from quiet to noisy sessions.

## Tests

```
python tests/test_metrics.py
node tests/agents.test.js
python experiments/smoke_test.py
```

Requires Python 3 and Node 18+; no other dependencies. The unit tests cover the answer matcher (every one of the 120 answer options is recognised when read in full), selector, scoring, mood model, question-bank consistency, speech metrics, and the analysis script on sample data. The smoke test adds **simulated** transcription errors to answer text and checks the real matcher (results in `experiments/results/`); it is a pipeline check, not a measurement of real Kannada speech recognition.

## Project layout

- `server.py`: serves the app and the on-device Kannada speech recogniser. `start.bat` runs it; `setup.bat` installs it (`requirements.txt`). `models/` holds the downloaded model and `.venv/` the Python environment; both are rebuilt by `setup.bat`, so leave them out when sharing the project as a zip.
- `app/index.html`: page and styles. `app/app.js`: screens, game, voice, read-aloud, sound, logging. `app/agents.js`: selector, evaluator, misconception detector, feedback, answer matcher, mood model. `app/data/questions.json`: 20 draft questions (forms A and B with 4 each, game pool G with 12) and 6 misconception explanations, in Kannada and English.
- `experiments/`: `metrics.py` (WER, CER), `smoke_test.py`, `intent_cli.js` (runs the app's matcher for the smoke test), `analyze_learning.py` (H1 and H2).
- `tests/`: unit tests.

## Design choices

- **Rule-based agents:** feedback comes only from a fixed bank of reviewed explanations; nothing is generated, because health content must be predictable and reviewable.
- **No feedback in the tests:** only the game teaches, so the pre-test and post-test measure learning cleanly.
- **Speech delay is subtracted** from response time, so voice users are not penalised for the recogniser's lag.
- **Calm, government-portal look**, so a health department could plausibly adopt it.

## Known limitations

- Question content is a draft: not yet reviewed by a native Kannada speaker or a clinician. G5 to G12 were added for this build and especially need checking.
- Pre-test and post-test have only 4 questions each, so scores may bunch at the top.
- English voice answers still use the browser's online service (Google in Chrome, Microsoft in Edge), as does Kannada if the on-device model is not installed. The consent text says so. The on-device model's accuracy on our own answer phrases, spoken by learners, has not been measured yet.
- Kannada read-aloud depends on the browser's voices (Chrome on Windows has none). The fix is to ship recorded Kannada audio with the app.
- Full names are stored in the logs: cover this in the ethics application, or switch back to anonymous codes, before real sessions.
- CER counts Unicode code points, not graphemes.

## Next steps

1. Native-speaker and clinical review of all questions and explanations; ethics approval.
2. Pilot with at least 20 learners, half game group and half control, music off.
3. Real voice test: recorded Kannada in quiet, noisy and dialect sessions, comparing the on-device model with the browser service.
4. Recorded Kannada audio for read-aloud in every browser; grow the tests to 8 to 10 questions each.
