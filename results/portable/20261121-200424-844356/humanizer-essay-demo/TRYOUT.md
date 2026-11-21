# Independent user trial

The first intended tester is comfortable with Python on macOS or Linux and did not
implement this workflow. The maintainer shares the local bundle manually; this
repository does not contact anyone or collect telemetry.

Aim for a 20–30 minute session. Stop after 15 minutes of setup difficulty, preserve
the error and complete the feedback. An unsuccessful attempt is useful evidence.

1. Record your operating system, Python version, relationship to the authors and
   any prior project involvement in a copy of `feedback.template.json`.
2. Extract into a new directory. Using **only START_HERE.md**, attempt the install
   and replay. Record commands, approximate time and every unclear instruction.
   Capture errors before seeking help. A directory with spaces is welcome.
3. Find the new receipt and result table. In your own words, explain the difference
   between false-positive rate, recall and AUROC, and identify one limitation of
   the demonstrated comparison. This checks what the documentation communicated;
   it is not an exam. Mark anything the instructions did not explain well.
4. Find a saved score row and identify its source, label, detector and condition.
   Explain whether generating another model's text would be possible without new
   inference. Report if locating these fields is difficult.
5. After recording your attempt, inspect `reference/analysis.json` if helpful.
   Complete `feedback.json`, marking any author or AI assistance and the points
   where it was needed. Keep your original feedback even if documentation is fixed.
6. Return the filled feedback and new `trial_receipt.json` to the maintainer through
   a channel you choose. Sharing is manual; the program sends nothing. Include only
   the new output directory, not a re-upload of the whole text corpus. Paths in the
   receipt may contain your local username; you may redact that identifying prefix
   and record the redaction, preserving numeric results and errors.

The maintainer records the attempt as one actual human session with assistance
disclosed, links subsequent fixes to the feedback, and asks for a targeted retry
only if needed. No receipt or template is pre-filled with a successful human result.
An author-side isolated check is recorded separately and does not count as this trial.
