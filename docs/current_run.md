# Execution checkpoint: RAID inference active

Continue through the completed RAID transfer, accepted analysis, and finished
3,000--4,000-word English paper. The user approved this route, including keeping
quality-limited controls and reporting MT as an uncompleted failure. No direction
question is pending. Do not stop at a plan or restart completed model runs.

## Workspace and constraints

- True workspace: `/Users/zienzhu/Developer/humanizer-bench`, branch `sprint`.
- Always use `/Users/zienzhu/Developer/humanizer-bench/.venv/bin/python`.
- All local. No push, PR, gh, external model inference, or global config edits.
  Necessary research downloads are authorized; current inference is offline.
- Local git writes require `require_escalated`; auto-review has accepted them.
  Stage explicit paths, no attribution trailers.
- User wants findings explained directly in Chinese chat, alongside saved reports.
- Stop on a genuine unresolved validation failure; do not tune thresholds, remove
  samples, retry models or increase caps automatically.

## Active RAID process -- do not duplicate

- Tool exec session **87232**, running `/tmp/run_humanizer_raid_four.py`.
- Registered and committed BEFORE inference in local commit **771adce**.
- Registration: `results/raid_source-paired_none_four-control-registration_20261118-0755.json`.
  SHA256 `5e55a92c917cfd4cebc0dfcfd12e65d19dedb08326fb8b9c34c7d4f9c216e1cb`.
- Raw result stem (note leading hyphen in scientific dataset name):
  `results/raid-source-paired_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase_20261118-0755`.
  Files: `.json`, `.rewrites.jsonl`, `.scores.jsonl`.
- Attempt marker: `results/raid_source-paired_none_four-control-attempt_20261118-0755.json`.
- Read-only progress helper: absolute project Python `/tmp/humanizer_raid_progress.py`.
  At07:56:11Z merge/noise/synonym each500, Qwen2/500, scores0; no error.
- All rewriting precedes scoring. Scores0 during Qwen generation is normal.
- Expected completed dimensions: 1,000 rows, 500 source pairs, 2,000 AI rewrites,
  15,000 scores, 12 cells and 12 primary direct contrasts.
- Frozen runner SHA `f3ce11766b794a5d51144429abf951e192ceb12c04b9ed126ff9015f1572f80a`.
- Frozen core SHA `bbb359618c85ab9cd9ff16b56085db057bf3ebddf0da4827fa19515b66754ced`.
  Do not edit runner/core/analyze_p1/analyze_p3/analyze_raid/run_p2/Gates or
  configuration while this run and Gate remain active. Prose/new audit scripts okay.
- Same three detectors and four controls as accepted main. Qwen max_new_tokens1024,
  full input4096, greedy nonthinking, seed0 per text, raw stream unchanged.
  CPU torch threads4, defaultfloat32. Fast production momentsfloat64.
- Wrapper checks registration in HEAD, all frozen input hashes and versions, and
  sets process-local offline variables before imports. MLX GPU needs escalated mode.

## RAID population and known limitations

- Fixed config `scripts/configs/raid_four_controls.json`, SHA
  `a9bbea85e0805d333f8b48a338ac9aafded2033c35e076804eb27a520a4c8474`.
- Corpus `results/raid_source-paired_none_20261118-0549.corpus.jsonl`, SHA
  `849a1e566a7355773d2aeb4e8116c5f299ec540f51cde62298ecf23877fd8071`.
- Prep manifest0549 SHA `5073b3fd003701de9f7a34b39c9a0f4c811caa09f22162a3547b1fce1be44b92`.
- 500 source-ID pairs, 250 news +250 reviews, 1,000 unique texts.499 distinct
  title/domain combinations (two news pairs share a title); no500 independent prompts claim.
- Publisher literal gpt3/sampling/no-penalty/clean tags; backend/source discrepancies
  between references remain unresolved. Source pairing is title/domain context,
  not semantic equivalence or length matching.
- Length audit0603: word stump OOF accuracy0.776, human median313 words vs AI132.5.
  Token audit0551: human168/500 exceed512, AI0/500; keep cohort/cap/threshold unchanged.
- Fast cutoff remains **-0.3237347833091946**, P2 clean reference
  `results/hf-matched_fast_detect_gpt_clean_20261117-2155.json`.

## After raw RAID completion

1. Check process exit, summary status and complete2,000/15,000 archives.
2. Agent `persist_scores` is preparing an independent rewrite audit and may poll;
   execute only at full2,000 rows, check500Qwen prompt/IDs/decode/EOS/caps/resources,
   without score-effect reads. It must report real mismatch immediately.
3. Notify `p2_local_scout` to reuse `scripts/audit_scoring_tokens.py` for all clean/
   attacked full token lengths; no model forwards. Its main audit passed and notes
   explain an earlier retained import-isolation failure and full ID equivalence.
4. Run `scripts.analyze_raid.analyze(raw, p2_reference=P2, n_bootstrap=1000,
   contrast_bootstrap=20000, seed=0)` via absolute Python. Domains are independently
   resampled source pairs250/domain; domain contrasts descriptive points only.
5. Run `scripts.validate_raid_gate.validate(registration,raw,analysis,
   registration_sha256=actual,experiment_sha256=actual,analysis_sha256=actual)`.
   Three SHA arguments required. Generic analysis completed is not Gate acceptance.
   Any precision.review_required or invalid reference rows require diagnosis.
   Gate reconstructs points/contrasts/transitions/precision and verifies frozen CI
   provenance/method/seed/draw/family/shape; it does not independently redraw all CIs.
6. Ask agent `p1_method_review` for independent actual-RAID/result-to-claim review.
   Do not retune to make transfer good. Preserve opposite/null effects and limitations.

## Accepted main P3 -- do not rerun

Main sourcefc74878 / raw0609 completed, old process47222 exited0.
Raw wall5808.836195459007s;4,000rows,2,000length blocks,8,000rewrites,60,000scores.
Raw SHA `b5a114bdd894179aeba74431269c9ccb7765e535763fd29f1650fd163288e22c`.
Analysis:
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json`
SHA `4ad459beb4996f02dead23947fce5b15e1ee959a28a9180ac5cdd85c6497a13f`.
Passed Gate `results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`.
Independent stdlib point/AUC/transition/coverage/precision review:
`results/hf-matched_three-detectors_p3-independent-review_20261118-075422-324998.json`,
SHA `58dddadc2539bd6fd5f5eaecffb08e8391390ecd44739229327eee6bc15a0590`.
No discrepancy. Review file may remain uncommitted; add at next stable checkpoint.

Results directly explained in Chinese chat; complete tables in `docs/p3_matrix_report.md`.
Drops(H/P/F): merge .0725/.03725/.0255; noise-.00025/.3615/.4235;
syn0/.0035/.003; Qwen-.00525/.0865/.061.11/12 familywise intervals exclude0;
PPL−Fast synonym uncertain. QwenPPL−Fast .0255 FW[.0085,.0425].
Heuristic merge537newlosses(401U,136H),247gains,290net; U+497 includes96already
wrong. PPL150active losses/1gain; Fast107/5; their neutral ID sets unchanged.
Heuristic merge AUC slightly rises despite accuracy loss. Qwen heuristic neutral
net−1 hides11entering/12leaving. Synonym changes133/2000 only. Qwen quality remains
failed (64confirmation joint45<58, severe1); noise is unrealistic destructive control.
Fastfloat32 atproductioncutoff noise flips1/4000, below0.001materiality; ownfixed
float32devcutoff flips0. No reviewflag. Main token audit074028:20kobservations,
all<512; no scoring-window truncation. Technical rewrite audit48178checks passed.
The old five-condition MT failure0557 (15th AI table, punctuation/cap) remains failed;
no further MT retry/repair and no MT accuracy is fabricated.

## Paper, plots and final work

- `paper/paper.md` has accepted main tables/interpretation but remains WIP:
  abstract, actual RAID result and final discussion still pending. Target3k--4kwords.
- `paper/evidence.md`, `paper/methods_notes.md`, findings and decisions are updated
  for four-control scope; add accepted RAID paths/keys and main independent review.
- Need complete all12 primary contrasts per study, pooled RAID full matrix,
  domain descriptive scope, actual coverage/cap/numerical caveats, no causal or
  strictly equivalent humanizer claim. C2 historical scope and current C3 retained.
- Figure1 accepted stem `paper/figures/word_count_ecdf_20261118-062149-105583`;
  source manifest and visual audit saved underresults. Root inspected clear PNG.
- Figure2 after both accepted analyses:
  `PYTHONPATH=/private/tmp/humanizer-bench-paper-plot-20261118`
  `MPLCONFIGDIR=/private/tmp/humanizer-bench-paper-mplconfig-20261118`
  `XDG_CACHE_HOME=/private/tmp/humanizer-bench-paper-fontcache-20261118`
  absolutePython `scripts/plot_paper.py --figure contrasts --p3 <0746> --raid <real>`.
  InspectPNG, preserve manifests and record visual QA. Isolated plot deps installed;
  main modelvenv unchanged. Do not alter generatedSVG bytes for whitespace.
- Latest full verification **351 passed in 19.53s**, exit0 (session47315 ended).
  Repeat fullsuite before final handoff after changes; report actual final line.
- Completed main/adapter local commit749b0ac, registration771adce. No push/PR/gh.
  Git diff whitespace check scoped to Python/Markdown/JSON/JSONL to avoid intentional
  upstreamHTML/MatplotlibSVG whitespace. Finish local commits and clean status.
