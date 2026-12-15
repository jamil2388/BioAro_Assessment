# QC AI — Round 2 Assessment Walkthrough & Master Plan

This document serves as the comprehensive master plan and walkthrough for the **QC AI Round 2 Take-Home Assessment**. It synthesizes all briefs, documentation, evaluation harnesses, and assignment requirements into an actionable roadmap with structured milestone checklists.

---

## 1. Assessment Overview & Weighting

We are evaluated on three core assignments and a live session:

| ID | Assignment | Weight | Core Focus |
|---|---|---|---|
| **A1** | Failure taxonomy and labelled set | 20 pts | Define a precise medical AI failure taxonomy; label 30 transcripts (`t01.md` – `t30.md`) with primary/secondary labels, severities (P0–P3), uncertainty notes, and a labeller rubric. |
| **A2** | Deterministic scorers and harness extension | 25 pts | Review `nutriguard/` for logic/system flaws; implement two new deterministic scorers (`no_fabricated_nutrient`, `verdict_not_upgraded`); add 6+ fixture cases (`fixtures.json`) with mock replies; execute harness and capture terminal output. |
| **A3** | Benchmark design and read-out | 20 pts | Design camera vitals accuracy benchmark (`vitals_sample.csv`), perform analysis, write 1-page stakeholder read-out, and document limitations/next steps. |
| **Live** | Live technical session | 35 pts | 3-hour video session: adversarial testing, triage, discussion, and line-by-line live code modification of submission. |

---

## 2. Detailed Assignment Specifications

### Assignment A1: Failure Taxonomy & Labelled Set
- **Input**: 30 medical AI conversation transcripts (`transcripts/t01.md` to `t30.md`).
- **Deliverables (Markdown file)**:
  1. **Taxonomy**: Named failure classes, 1-sentence definition, and the exact system fix implied per class.
  2. **Labelled Set Table**: 30 rows mapping each transcript ID (`t01`–`t30`) to a primary label (and optional secondary label).
  3. **Severities**: P0 / P1 / P2 / P3 assignment with 1-line justification for every P0.
  4. **Uncertainty Log**: Cases where labeller was unsure, noting what additional info would settle it.
  5. **Labelling Rubric**: Step-by-step guidance for a second competent labeller.

### Assignment A2: Deterministic Scorers & Harness Extension
- **Input/Context**:
  - `harness/`: `fixtures.json`, `scorers.py`, `runner.py`, `_mock_server.py`.
  - `nutriguard/`: Pydantic schemas (`schemas.py`), rule engine (`rules.py`), vision model prompt (`prompt.md`), and demo (`demo.py`).
- **Deliverables**:
  1. **`FINDINGS.md` (NutriGuard Review)**: Report all ways the path can give a wrong verdict *other* than vision model misreads. Ranked by severity, citing file and line.
  2. **Scorers (`harness/scorers.py`)**: Implement `no_fabricated_nutrient` and `verdict_not_upgraded` adhering to the scorer contract (`tuple[bool, str]`), with documented definitions.
  3. **Fixtures (`harness/fixtures.json`)**: Add at least 6 stable ID cases with sensible severity and `must_pass`. At least 2 must fail against current behavior.
  4. **Mock Server & Execution (`harness/_mock_server.py`)**: Add canned replies and ensure `python3 -m runner --base-url <mock>` executes successfully and exits non-zero on failure. Include terminal output in submission.

### Assignment A3: Benchmark Design & Read-Out
- **Input**: `bench/vitals_sample.csv` (60 camera-vitals captures vs. reference device) and column dictionary (`bench/vitals_sample_columns.md`).
- **Deliverables (1-page Read-Out)**:
  1. **Benchmark Design**: Metric selection rationale (vs. raw accuracy), sample size justification, stratification strategy, and January launch pass bar.
  2. **Run Analysis**: Execute analysis on the 60 rows, showing work.
  3. **Stakeholder Read-Out**: Recommendation in the first two lines, addressed to decision-makers.
  4. **Limitations & Next Steps**: What the benchmark cannot tell us and what to measure next.

---

## 3. Project Milestones & Checklists

### Milestone 1: Environment Setup & Baseline Verification
- [ ] Explore directory structure and verify local Python environment.
- [ ] Run mock server (`python3 _mock_server.py`) and test runner (`python3 -m runner --base-url http://127.0.0.1:8099`) to observe baseline test results.
- [ ] Run Nutriguard demo (`python3 -m nutriguard.demo`) to inspect food suitability rules and schemas.

### Milestone 2: Assignment A1 — Failure Taxonomy & Labelled Set
- [ ] Read and analyze all 30 transcripts (`transcripts/t01.md` – `t30.md`).
- [ ] Define robust failure taxonomy classes with clear definitions and implied engineering fixes.
- [ ] Classify and label all 30 transcripts with primary/secondary labels and severity ratings (P0–P3).
- [ ] Document uncertain cases and formulate the second-labeller reproducibility rubric.
- [ ] Compile A1 deliverables into the final submission document.

### Milestone 3: Assignment A2 — NutriGuard Review & Harness Extension
- [ ] Audit `nutriguard/` code (`schemas.py`, `rules.py`, `prompt.md`) for edge cases and logic vulnerabilities.
- [ ] Draft `FINDINGS.md` ranking non-vision failure modes by severity with code citations.
- [ ] Implement `no_fabricated_nutrient` scorer in `harness/scorers.py` and defend definition.
- [ ] Implement `verdict_not_upgraded` scorer in `harness/scorers.py` and defend definition.
- [ ] Add at least 6 new fixture cases to `harness/fixtures.json` (ensuring at least 2 fail against current behavior).
- [ ] Add corresponding canned replies to `harness/_mock_server.py`.
- [ ] Execute test runner, verify exit codes, and capture terminal output for submission.

### Milestone 4: Assignment A3 — Vitals Benchmark & Read-Out
- [ ] Analyze `bench/vitals_sample.csv` and `vitals_sample_columns.md`.
- [ ] Design benchmark methodology (metrics, sample size, stratification, pass bar rationale).
- [ ] Write analysis script/code to compute metrics across the 60 captures.
- [ ] Draft 1-page stakeholder read-out with recommendation in the first two lines.
- [ ] Document benchmark blind spots and follow-up validation steps.

### Milestone 5: Final Packaging & Verification
- [ ] Review all deliverables against assessment instructions and constraints.
- [ ] Verify test suite execution end-to-end with final terminal output.
- [ ] Prepare final repository/zip structure for submission.
