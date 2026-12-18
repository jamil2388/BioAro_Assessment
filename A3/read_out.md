# A3 — Benchmark Read-out: Camera-Based Vitals Estimation

**Recommendation: Do not ship as a medical measurement product in January.**  
HR and SpO₂ meet our proposed error thresholds, but blood pressure fails, and HR shows a concerning skin-tone disparity.

## 1. Benchmark Results

Evaluated 60 synthetic captures from 24 subjects using MAE, bias, 95th-percentile absolute error, and Bland–Altman limits of agreement.

| Measurement | MAE | Proposed Target | Verdict |
|---|---:|---:|---|
| Heart Rate | 3.34 BPM | ≤ 5 BPM | Pass |
| SpO₂ | 1.28 percentage points | ≤ 2 pp | Pass |
| Systolic BP | 7.52 mmHg | ≤ 5 mmHg | Fail |
| Diastolic BP | 6.10 mmHg | ≤ 5 mmHg | Fail |

*Targets are hypothetical internal engineering criteria, not clinical standards.*

## 2. Key Findings

- **HR:** MAE is 9.60 BPM for skin-tone group V–VI, compared with 1.60 and 2.21 BPM for the other groups.
- **Lighting and motion:** HR errors are higher in bright lighting (5.37 BPM) and high motion (5.27 BPM).
- **BP:** Both measurements exceed their proposed error thresholds.
- **Individual errors:** 95th-percentile errors are higher than average errors, indicating occasional larger inaccuracies.

## 3. Sample Size and Stratification

- The dataset has 60 captures from only 24 subjects; repeated captures are not independent.
- This is insufficient to establish reliable population-level or subgroup performance.
- Plan an initial validation study with 100–150 independent subjects, subject to formal sample-size and precision calculations.
- Stratify by skin tone, lighting, and motion to evaluate performance across conditions.

## 4. Limitations and Next Steps

**Limitations:**
- Synthetic data cannot establish actual product accuracy or clinical validity.
- Some reference readings were not synchronized with capture windows.
- Small subgroup sizes limit the reliability of comparisons.

**Next steps:**
1. Improve and revalidate BP estimation.
2. Investigate HR performance across skin tones.
3. Validate using real participants and synchronized reference devices.
4. Expand subgroup representation before making clinical performance claims.

**Final decision:** Current evidence does not support a January medical-product launch. Further development and real-world validation are required.