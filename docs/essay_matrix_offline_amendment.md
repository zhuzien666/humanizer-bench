# Offline execution amendment, before resumed inference (v2)

The v1 Qwen view was externally interrupted after all60 rewrites and186 scores
(Fast180,HC3 six); no study score values were inspected. A dependency-source
audit found that Transformers5.20.2 can start an optional background .bin-to-
safetensors service request, which may create a remote model PR. The worker
had no offline/conversion flags. Pause then kill preserved incremental files
without allowing further background execution. Keep the original running summary,
partial scores, external-interruption record and separately recovered manifest.
The v1 matrix remains incomplete; no technical acceptance is retroactively given.

Read-only public metadata lists only the model's2023 SFconvertbot conversion PR.
Its parent equals current model head, satisfying the library's existing-PR reuse
condition. No newly created conversion PR was observed. This supports the
existing-reference path, not a complete claim about past network traffic.

For subsequent workers, before any optional library import set process-local
HF_HUB_OFFLINE=1,TRANSFORMERS_OFFLINE=1,DISABLE_SAFETENSORS_CONVERSION=1 and
HF_HUB_DISABLE_TELEMETRY=1. Assert the actual library offline constants. No global
configuration or dependency source is changed. All model/data files are already
cached. Prove the cached HC3 binary hash and an actual technical-fixture forward
under a Python socket guard before resuming. A new regression first fails on
the old entry point and then verifies the explicit policy.

All cohort/model/scoring/attack/threshold/quality/statistical settings remain
unchanged. The Qwen replay configuration adds only reuse_rewrites_from referencing
the hash-verified recovered manifest. Its complete original60 rewrites are replayed
without loading or executing the humanizer. Rescore the same360 items into a new
directory; preserve original186 partial scores and compare their overlapping
discrete decisions exactly and raw bounded scores within1e-12. Report the measured
maximum difference; a change triggers a validation stop, not outcome selection.
This is a replay-equivalence check, not a revision to any older numerical gate.

The Mistral view has not run; execute its unchanged model/attack configuration
with the same offline worker after replay validation. Keep review seeds and all
outputs, including near-copies. Save a v2 registration with new driver/config,
offline proof, tests and recovered-source hashes before any resumed inference.
The declared main target remains12 cells,720 accepted scores,120 shared rewrites,
90 unique sources. The interrupted186 scores are extra retained evidence, not
extra independent samples. No threshold tuning, generation, prompt repair or
quality requalification follows this interruption.
