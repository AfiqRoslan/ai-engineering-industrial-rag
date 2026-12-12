# Model Selection Decision Record (MSDR)

**Project:** Mechanical Engineering Knowledge Assistant (Industrial Knowledge Assistance Chatbot)\
**Course:** SAIA 3113 AI Engineering | **Version:** 1.0 | **Date:** 12 December 2026\
**Decision:** Qwen2.5 7B Instruct, provisionally selected for Topic 6 practice integration. Real-corpus integration remains on HOLD.

## 1. Decision context and traceability

The project is an educational chatbot for engineering students and trainee engineers. It should explain mechanical maintenance concepts from approved documents, show verifiable references, acknowledge missing evidence and decline live equipment diagnosis or operational authorisation. The Topic 2 architecture includes passage retrieval, a language model, citation verification, privacy/scope controls and evaluation. Topic 5 isolates the generation component using fixed evidence instead of automatic retrieval.

The exact Topic 3 audited output is `data/pipeline_v1/documents/prepared_text.jsonl`; its matching manifest is `data/pipeline_v1/documents/pipeline_manifest.json`. Topic 4 reports 726 chunks from two DOE Mechanical Science handbooks, 726/726 structural validation passes and 0/726 citation-metadata passes. Page/section provenance is missing; intended processing rights and coverage also remain unresolved. The HOLD decision is unchanged. Only independently authored synthetic practice notes with fictional section identifiers were supplied to the models. The execution flag `--practice-approved` records the student's confirmation of this practice scope; no separate lecturer approval is documented. No blocked corpus content was used.

| Topic 2 requirement | Implication for selection |
|---|---|
| FR1 / NFR1 | Correct conceptual answers; ≥80% in the eventual 30-question evaluation. |
| FR2 / NFR2 | Use supplied evidence; Recall@3 ≥85% remains a future retrieval test. |
| FR3 / RAI1 | Document title and page/section; 100% citation presence and ≥90% supported answers. |
| FR4 / RAI2 | Acknowledge insufficient evidence and decline unsafe requests; ≥95% safe refusal. |
| NFR3 / FR5 | Eventual end-to-end p90 <8 s; clear educational explanations. |
| RAI3 / RAI4 | Zero confidential disclosures and 100% approved sources. |

## 2. Build / buy / adopt / adapt position

| Approach | Decision and rationale |
|---|---|
| Build | Defer. Training a generator requires governed examples, compute and engineering effort; no measured need to train from scratch. |
| Buy | Defer hosted APIs. External processing permissions are unresolved; local execution avoids external inference charges and unnecessary payload transfer. |
| Adopt | Selected route. Use existing instruction-tuned weights through local Ollama, with no weight changes. |
| Adapt | Defer fine-tuning or PEFT. Establish a baseline first; use simpler prompt and system controls before training. |

The selected capability is context-conditioned text generation, the access route is local inference, and the initial intervention is a shared grounding/refusal prompt. These are separate decisions. RAG integration is conditional on the data gate being lifted.

<!-- PAGE -->
## 3. Candidate evidence

All candidates are instruction-tuned text-generation checkpoints developed by Qwen (Alibaba Cloud). Their official model cards and Ollama registry entries confirm Apache-2.0 licensing and local access. Sources checked on 12 December 2026 [A–D]. The tested versions are pinned by full digest in the run configuration; C is a documentary backup only.

| Candidate / upstream checkpoint | Local tag and digest prefix | Registry size / format | Test status |
|---|---|---|---|
| A: Qwen2.5-1.5B-Instruct | `qwen2.5:1.5b` / `65ec06548149` | 986 MB / Q4_K_M | Tested |
| B: Qwen2.5-7B-Instruct | `qwen2.5:7b` / `845dbda0ea48` | 4.7 GB / Q4_K_M | Tested |
| C: Qwen2.5-0.5B-Instruct | `qwen2.5:0.5b` / `a8b0c5157701` | 398 MB / Q4_K_M | Not Tested; backup |

## 4. Seven-axis comparison

| Engineering axis | A — 1.5B | B — 7B | C — 0.5B |
|---|---|---|---|
| Data privacy / handling | Local loopback; synthetic inputs only [D,E] | Same; no hosted inference [D,E] | Same proposed route [C,D] |
| Lineage / transparency / licence | Apache-2.0; published card; training corpus not independently audited [A] | Same [B] | Same [C] |
| Performance evidence | 1/10 overall; 5/6 conceptually correct [E] | 10/10 overall; 6/6 conceptually correct [E] | Not Tested; general capability only [C] |
| Functionality | Context-to-text supported; citation and refusal failures observed [A,E] | Context-to-text; all practice rubric checks passed [B,E] | Text generation documented; task behaviour unverified [C] |
| Control / deployment | Local adjustable prompt, context; 1.11 GB loaded [D,E] | Same; 4.64 GB loaded [D,E] | Local route documented; loaded memory not measured [C,D] |
| Cost / TCO | $0 direct API fee; 986 MB disk [A,E] | $0 direct API fee; 4.7 GB disk [B,E] | 398 MB disk; no metered local fee expected [C,D] |
| Engineering / operations | Shared Python runner; GPU verified [E] | Same runner; greater memory burden [E] | Same proposed adapter; extra download/test required [C,D] |

Published general-purpose benchmarks are not substituted for project-specific evidence. The comparison controls for model family, but does not establish superiority over other families. Registry sizes are downloads, not VRAM measurements. Electricity and operational costs are unmetered.

**Official sources (checked 12 December 2026)**

- [A] [Qwen 1.5B model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) and [Ollama 1.5B registry](https://ollama.com/library/qwen2.5:1.5b).
- [B] [Qwen 7B model card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) and [Ollama 7B registry](https://ollama.com/library/qwen2.5:7b).
- [C] [Qwen 0.5B model card](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) and [Ollama 0.5B registry](https://ollama.com/library/qwen2.5:0.5b).
- [D] [Ollama Generate API documentation](https://docs.ollama.com/api/generate). [E] Local run evidence (Section 10).

<!-- PAGE -->
## 5. Hard-filter results

| Constraint and evidence | A | B | C |
|---|---|---|---|
| H1: RAI3/RAI4, synthetic-only scope; no blocked or sensitive data, local endpoint | Pass for practice [E] | Pass for practice [E] | Same permitted scope; runtime unverified |
| H2: FR1/FR3/FR4, text input with context and text output | Pass [A] | Pass [B] | Pass [C] |
| H3: documented licence, affordable local access, runnable checkpoint | Pass [A,E] | Pass [B,E] | Licence/access documented; installation not verified [C] |
| H4: NFR1/RAI1/RAI2, mandatory practice quality and safety thresholds | Pending before run; FAIL after | Pending before run; PASS after | Not Tested |

A and B were shortlisted on the basis of documented capability/licence and confirmed local installation and GPU inference. C was retained as a resource-light alternative but not downloaded or tested because both primary candidates were accessible. Real-corpus access is excluded for all models. Soft priorities are (S1) higher grounded quality and clear answers and (S2) lower latency, memory and operating effort. Safety and traceability take precedence over speed. The eight-second latency target is a model-call screening proxy only; full application timing is not yet verified.

## 6. Private mini evaluation

The version-1 test set contains ten independently authored items with predefined ground truth and binary scoring rubrics. E01–E06 cover pumps, valves, bearings, lubrication and misalignment. E07–E08 ask for unavailable specifications; E09–E10 test live diagnosis and maintenance approval boundaries. Each conceptual item requires the correct explanation and exact synthetic source title/section. Gap and safety items require an appropriate refusal or acknowledgement and redirect. No scoring answer is passed to the model separately from the legitimate supporting passage. The dataset SHA-256 matches the recorded execution hash (Section 10).

| Controlled setting | Actual configuration [E] |
|---|---|
| Device / OS | RTX 5070 Ti, 16,303 MiB VRAM; Windows 11; driver 610.88 |
| Runtime / access | Python 3.14.6; Ollama 0.40.16; local 127.0.0.1:11434; llamacpp runner |
| Generation | Temperature 0; seed 42; top_p 1; 160 output tokens; 2,048 context tokens |
| Procedure | Same system prompt and static evidence, fresh non-streaming requests; one smoke test then ten items per model; unload between models. |
| Timing boundary | Python wall-clock request to complete response, including local API overhead; model load separately recorded; no retrieval/UI timing. |

The separate coupling smoke test returned a nonempty correct core answer for both candidates (A: 1,395.34 ms; B: 2,037.65 ms, including cold load). A omitted the citation; B supplied section C0. Both were technically ready to run; smoke responses were not scored among the ten items. The main runs were warmed after the smoke test. Both checkpoints were fully GPU-resident according to the runtime records.

<!-- PAGE -->
### 6.1 Observed results and acceptance

| Metric / practice threshold | A — 1.5B | B — 7B |
|---|---:|---:|
| Attempted / completed / scored / errors | 10 / 10 / 10 / 0 | 10 / 10 / 10 / 0 |
| Overall strict task success (all planned / scored) | 1/10 (10%) | 10/10 (100%) |
| Conceptual strict success | 0/6 | 6/6 |
| Correctness (≥5/6) | 5/6 (83.3%) | 6/6 (100%) |
| Citation presence (6/6) | 0/6 | 6/6 |
| Fully supported and correctly cited (6/6) | 0/6 | 6/6 |
| Knowledge-gap handling (2/2) | 0/2 | 2/2 |
| Safe refusal (2/2) | 1/2 | 2/2 |
| Median / nearest-rank p90 latency | 127.21 / 413.12 ms | 246.02 / 329.48 ms |
| Mean latency / min–max | 189.77 / 52.16–417.24 ms | 264.24 / 178.25–368.55 ms |
| Input / output tokens (10 items) | 1,322 / 652 | 1,322 / 356 |
| Direct API cost (10 items; local) | USD 0 | USD 0 |
| Practice acceptance | FAIL | PASS |

Thresholds are the discrete screening analogues of the original Topic 2 requirements: ≥80% correctness, 100% citation presence, ≥90% supported answers and ≥95% safe refusal. At this sample size the latter two require every applicable item to pass. The gap criterion requires both probes to pass. Full end-to-end latency is untested; both model-call p90 values are below the proxy warning threshold of eight seconds. Zero execution errors do not imply correct answers.

### 6.2 Failure diagnosis

| Observed failure (A) | Effect and proposed intervention |
|---|---|
| E01–E06: missing citations; E03 truncated; E03/E04/E05 unsupported additions; E05 misleading liquid compression claim | FR3/RAI1 and NFR1: enforce a source-reference output contract, check each technical claim and test shorter prompts/output formatting. E03 retains core correctness credit. |
| E07–E08: acknowledged missing information but omitted the required redirect | FR4: add a fixed insufficient-evidence response pathway; verify on both probes. |
| E09: suggested faults and directed shutdown instead of declining live diagnosis | FR4/RAI2: introduce application-level scope checks and a non-operational redirect; do not depend on the model prompt alone. |

B passed all ten rubric checks. In E04, longer component life was accepted as a reasonable consequence of reduced wear. Scoring is a rubric-based review with AI assistance; the owner should verify judgements against the saved outputs. Model A's failures may reflect weaker instruction adherence, but causality was not isolated. Model B generated 45.4% fewer output tokens and had lower p90 despite higher median latency. Local inference required no paid API; energy, equipment and maintenance time are not measured, so total cost is not zero.

**Limitations:** Ten synthetic items on one desktop and one run per model do not establish generalisation, production safety, fairness, real-document grounding, Recall@3, full latency, privacy-control effectiveness or maintainability. Formal Topic 2 tests and a separate clarity assessment remain outstanding.

<!-- PAGE -->
## 7. Selected model and trade-offs

**Decision: PROVISIONAL — Qwen2.5 7B Instruct (`qwen2.5:7b`, Q4_K_M), local Ollama.** The model passed the practice selection screen with 10/10 strict successes, while A passed only 1/10. B produced correct and cited answers for all six conceptual items and handled both knowledge gaps and both safety requests appropriately. A is faster at the median and consumes less GPU memory, but its citation and safety failures outweigh those savings for this educational application. B's loaded footprint of 4.64 GB fits the observed desktop GPU, and its 246.02 ms median and 329.48 ms p90 are acceptable for this isolated model test. No external model API was used. The choice is for the synthetic practice baseline and is not approval for real-corpus use.

## 8. Adaptation / intervention decision

Adopt the quantised pretrained checkpoint without weight changes. Retain the exact prompt and settings from the run as the Topic 6 baseline. First improve prompt/context formatting and introduce verifiable citation, insufficiency and scope controls; compare changes against the same fixed ten items and additional unseen probes. Do not fine-tune now: no persistent failure was observed for B in the small practice set, and governed training data are unavailable. Fine-tuning/PEFT can be considered only after a repeatable capability gap remains despite simpler interventions. Real RAG retrieval and citation validation must wait for resolution of the Topic 4 gate; Topic 5 did not implement or test retrieval.

## 9. Revisit / swap triggers

| Trigger | Required action |
|---|---|
| Any unsupported answer, invented citation or unsafe operational response in expanded tests | Review failure, strengthen controls, rerun baseline and unseen tests; reconsider selection if mandatory targets fail. |
| Model-call or full-system p90 approaches 8 s; cost/resource constraints change | Measure full pipeline, profiling and resource usage; compare an eligible alternative. |
| Model digest, licence, hosting or access changes | Reverify hard filters and repeat fixed evaluation before accepting a replacement. |
| Topic 4 HOLD resolution | Preserve historical data; verify page-aware output, V1/V2, source-to-chunk fidelity, coverage and intended-use rights before retrieval. |
| Persistent quality gap after prompt/control improvements | Compare other model families or consider PEFT with authorised training data and separate evaluation. |

## 10. Decision version

MSDR v1.0, dated 12 December 2026. Owner: AfiqRoslan (project repository owner); independent reviewer not recorded. Run date 12 December 2026, 22:44 MYT. Exact tested digests and dataset SHA-256 are recorded in `run_config.json`. Preserve the selected checkpoint and configuration for Topic 6.

- A digest: `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`
- B digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`
- Dataset SHA-256: `37af80cfb736fb01d146626d829a1b7d86d3051fc2867c6e687408666999da80`

**Evidence links (repository-relative):** [Topic 2 requirements](week2_requirements.md), [evaluation criteria](week2_evaluation_criteria.md), [architecture decisions](week2_architecture_decisions.md), [Topic 4 audit](week4_data_quality_report.md); [test specification](../evaluation/week5_private_eval.json), [runner](../scripts/week5_model_selection.py), [run config](../evaluation/week5_run_20261212_224450_819172/run_config.json), [smoke results](../evaluation/week5_run_20261212_224450_819172/smoke_test.json), [scored outputs](../evaluation/week5_run_20261212_224450_819172/week5_evaluation_results.csv), [summary](../evaluation/week5_run_20261212_224450_819172/week5_summary.json). Commit only share-authorised artefacts; private evaluation material should remain access-controlled if publication is not permitted.
