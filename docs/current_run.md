# Execution checkpoint: main passed; RAID registration next

Workspace `/Users/zienzhu/Developer/humanizer-bench`, local branch `sprint`.
Continue to finished RAID transfer and a3000--4000word English paper; user
approved this route and MT removal. No direction question pending. Every Python
invocation uses `/Users/zienzhu/Developer/humanizer-bench/.venv/bin/python`.
No push/PR/gh. Necessary downloads permitted; inference entirely local/offline.

## Main P3 completed and Gate accepted

Raw stem:
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase_20261118-0609`
(.json/.scores.jsonl/.rewrites.jsonl/.rewrite-audit.json).
Original model process47222 exited0. Rawwall5808.836195459007s.4000rows,
2000pairs,8000rewrites,60000scores. RawSHA
b5a114bdd894179aeba74431269c9ccb7765e535763fd29f1650fd163288e22c.

Analysis with cell1000/contrast20000/seed0 completed:
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json`
SHA4ad459beb4996f02dead23947fce5b15e1ee959a28a9180ac5cdd85c6497a13f.
Gate passed:
`results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`.
Registered sourcefc74878/runnera973.../corebbb... were unchanged through Gate.
No Gate independently redraws all CIs; point reconstruction + CI provenance/shape.
Main result report `docs/p3_matrix_report.md`, findings and paper3.3 updated.
An independent claim review by agentp1_method_review is currently pending.

Main technicalrewriteaudit passed48178checks. Qwen all2000naturalEOS,no cap/blank.
Complete tokenizer-only audit074028 has20kobservations,zero>512or==512.
An earlier helper import-isolation failure073702 and diagnosis073813 are retained;
Rust-backend retry verifiesall20kcomplete/cappedIDhashes againstAutoTokenizer,
withno torch/MLX imports. Added audit script/test; no model forward orscoreeffectreads.

## Adapter and verification

AFTER main Gate, agentpersist_scores added minimalRAIDalias inrun_experiment.py
and one end-to-end propertytest. Red expectedmissingalias then66focusedpass.
Core remainsbbb359618c85ab9cd9ff16b56085db057bf3ebddf0da4827fa19515b66754ced.
New runnerf3ce11766b794a5d51144429abf951e192ceb12c04b9ed126ff9015f1572f80a.
Fullsuite session47315 printed `351 passed in19.53s`; poll to confirm processexit0.
No commit of these newmainresults/adapter yet. Stage explicit stable paths only.

## RAID next, no RAID inference yet

Config `scripts/configs/raid_four_controls.json` SHA
 a9bbea85e0805d333f8b48a338ac9aafded2033c35e076804eb27a520a4c8474.
Corpus `results/raid_source-paired_none_20261118-0549.corpus.jsonl`
SHA849a1e566a7355773d2aeb4e8116c5f299ec540f51cde62298ecf23877fd8071.
Prepmanifest0549SHA5073b3fd003701de9f7a34b39c9a0f4c811caa09f22162a3547b1fce1be44b92.
Fixed500sourceIDpairs250/domain,1000texts,499title/domaincombinations.
LengthwordstumpOOF.776, hum median313vsAI132.5; human168/500>512,AI0.
Do not changecohort, cutoff, model, controls or caps because ofmainresults.

Nextsteps:
1. Confirmfulltestexit, commitstablemainartifacts/docs/adapter/audit with explicitgitpaths.
2. `/tmp/freeze_humanizer_raid.py <absolute passedP3Gate>`: preflightSavedCorpus
 exactrepeatability, joins/domains/pairs andconfigsettings; emits selfdescribing
 RAIDregistration. It binds sameold0609registrationSHAtoGate input and only runs
 afterrealmainGate. Wrapper source captured from`/tmp/run_humanizer_raid_four.py`.
3. Commitregistration BEFORE inference. Wrapperchecks gitshowHEAD registration,
 allfrozeninputs/core/runner/versions, andforcesprocess-localofflineHFenv.
4. Run wrapper withabsolutePython/registration path under require_escalated forMLXGPU.
 SameQwen1024input4096/nonthinkinggreedyseed0,detectorsCPUthreads4,nomodelchanges.
 Expected2000AIrewrites,15000scores,12cells+12contrasts. Any technicalfailure stops;
 noautomaticrepair/retry/capraise or sampledeletion. Saveerrors/partials.
5. Agentpersist_scores can audit completeRAIDrewrites; scoutp2_local_scout canrun
 tokenizer-only capaudit fromthem (use same script, no inference).
6. Afterrawcomplete analyze_raid.py withcell1000/contrast20000/seed0/P2reference.
 Sourcepair independentwithin-domainbootstrap250each; domaincontrasts points only.
 Then validate_raid_gate.py with3paths+3actualSHA; precisionflag mustresolvefirst.

## Paper and figures

`paper/paper.md` hasacceptedmainmatrix butabstract/RAID/discussion stillpending.
Finish3000--4000words fromacceptedresults; do not promotequality-limitedattacks.
FullmainreportalreadydirectlyexplainedinChinesechat; do sameforRAID/final.
`paper/evidence.md`/`methods_notes.md` carrysourcekeys andscope.
Figure1 acceptedstem `paper/figures/word_count_ecdf_20261118-062149-105583`,
manifest+visualauditinresults. Figure2 usesactualmain+RAIDanalyzedpaths only:
PYTHONPATH=/private/tmp/humanizer-bench-paper-plot-20261118
MPLCONFIGDIR=/private/tmp/humanizer-bench-paper-mplconfig-20261118
XDG_CACHE_HOME=/private/tmp/humanizer-bench-paper-fontcache-20261118
absolutePython scripts/plot_paper.py --figure contrasts --p3 ... --raid ...
InspectPNG,savevisualQA, thenfinishedmanuscript+allnumber/sourcereview andfulltests.
Isolatedplotdepsalreadyinstalled; projectmodelvenvunchanged.
Localcommitsneedrequire_escalated duegitwrite; automaticreviewacceptedpreviously.
