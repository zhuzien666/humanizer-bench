# Primary background references

These notes supply literature background only. No detector, generation or analysis
experiment was run, no project result is inferred from either article, and no
paper body was edited. `manifest.json` binds the downloaded bytes, versions,
license evidence, access failures and reading locators.

## Liang et al. (2023)

Weixin Liang, Mert Yuksekgonul, Yining Mao, Eric Wu, and James Zou.
“GPT detectors are biased against non-native English writers.” *Patterns* 4(7),
100779. DOI: [10.1016/j.patter.2023.100779](https://doi.org/10.1016/j.patter.2023.100779).
The final published article is available in [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10382961/).
The separately archived author manuscript is [arXiv:2304.02819v3](https://arxiv.org/abs/2304.02819v3).

Suggested background wording:

> Liang et al. (2023) documented false accusations of AI authorship on non-native
> English essays among the public detectors they evaluated, and showed that
> lexical rewriting changed detector decisions. This motivates population-aware
> false-positive evaluation, without establishing the behavior of every detector
> or making our sentence-level matched-correction study a replication of their
> essay-level comparison.

Support: published article sections “GPT detectors exhibit bias against non-native
English authors,” “Mitigating bias through linguistic diversity enhancement of
non-native samples,” and “Discussion.” The second sentence's motivation and
comparison boundary are our methodological interpretation, not a new result by
Liang et al.

Limits for the present paper:

- Their human-group comparison uses different essay populations and assignments;
  it is not our JFLEG learner/correction pairing or a causal native-language
  counterfactual.
- The evaluated public tools and historical versions do not represent all current
  detectors. The author manuscript explicitly discusses limited sample diversity,
  shared backbones and untested detection techniques.
- Wording interventions do not by themselves prove every output preserves meaning.
  This paper does not license a semantic-equivalence claim for our attacks.
- The author manuscript and final published article differ in some summarized
  estimates. Use the final published source for any future quantitative citation;
  do not combine values across versions. No such performance figures are inserted
  here or into the project paper.
- Final-article license is explicitly CC BY-NC-ND 4.0 in the PMC article; the arXiv
  author manuscript instead links the arXiv non-exclusive distribution license.

## Mitchell et al. (2023)

Eric Mitchell, Yoonho Lee, Alexander Khazatsky, Christopher D. Manning, and Chelsea
Finn. “DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability
Curvature.” *Proceedings of the 40th International Conference on Machine Learning*,
PMLR 202:24950–24962.
[Official publication page](https://proceedings.mlr.press/v202/mitchell23a.html);
[official paper](https://proceedings.mlr.press/v202/mitchell23a/mitchell23a.pdf).
The publication page supplies the PMLR citation rather than a DOI.

Suggested background wording:

> Mitchell et al. (2023) introduced DetectGPT, which compares a passage's log
> probability with those of perturbed passages to approximate local probability
> curvature without training a separate detector. Our Fast-DetectGPT surrogate
> uses a different analytic conditional statistic and a shared small scoring
> model, so its results are not a reproduction of DetectGPT.

Support: Sections 3–4, Equation 1 and Algorithm 1 for the first sentence. The second
sentence describes the project's already frozen implementation scope, not an
additional empirical claim from Mitchell et al.

Limits for the present paper:

- DetectGPT's primary formulation evaluates the candidate source model's log
  probabilities and draws textual perturbations from a mask-filling model.
  Access to source scoring, quality of perturbations and cost are explicit
  limitations; separate proxy-model experiments do not make arbitrary surrogates
  interchangeable.
- Curvature is motivated through a local, meaningful-rephrasing interpretation.
  It is not proof that every perturbation preserves content or that our attack
  changes identify a causal linguistic mechanism.
- DetectGPT and Fast-DetectGPT are different algorithms. Cite each for its own
  formulation; do not attribute the latter's analytic same-prefix moments to
  this DetectGPT paper.
- The paper's own performance numbers and model settings are not imported into
  our measured results or treated as replication targets achieved by our run.
- The PDF states author copyright. The archived PMLR publication agreement grants
  CC BY 4.0 as the standard publication license; this is general publisher policy
  evidence, not a separately obtained signed agreement for this specific paper.

## Retrieval limitations

The Cell publisher endpoint returned HTTP 403. PMC serves the final article
courtesy of Elsevier and identifies its DOI, authors, issue and license, so this is
the original published text rather than a secondary account. Its PDF endpoint
returned a browser-check HTML body; that body was not saved under a misleading
`.pdf` filename. The pinned arXiv author PDF was successfully archived, while the
final published version is archived as its original PMC HTML. DetectGPT's official
PMLR HTML and PDF were both successfully archived. See `downloads.json` for every
attempt, HTTP status, bytes and response hash.
