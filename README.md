# Data-Driven Risk Assessment of Software Modifications Using Adaptive Status Scoring

## Overview

This repository provides a dataset used for a research investigating whether an adaptive, risk-aware status score can help identify harmful software changes. The experiment models an update to the validation module of a hypothetical banking transaction-processing service. Updates may affect application response time, error rates, recovery time, or security.

Four detection methods are evaluated against the same synthetic releases:

- **Static monitoring:** Checks predefined operational limits.
- **Standardized monitoring:** Checks departures from historical baseline measurements and a vulnerability threshold.
- **Adaptive status scoring:** Combines operational and security indicators, using a threshold based on application criticality.
- **Fixed composite scoring:** Uses the same combined score with a constant threshold.

The experiment is a controlled simulation inspired by the patent. It contains no real customer, production, or proprietary banking data.

## Dataset overview

| Parameter | Value |
| --- | ---: |
| Simulated software releases | 1,200 |
| Release scenarios | 6 |
| Releases per scenario | 200 |
| Highly critical releases | 600 |
| Other releases | 600 |
| Pre-release baseline observations per release | 60 |
| Post-release observations per release | 30 |
| Observation interval | 1 minute |
| Total post-release records | 36,000 |
| Harmful releases | 800 |
| Harmless releases | 400 |
| Independent synthetic vulnerability-model training examples | 2,000 |
| Random seed | 12443725 |

### Data files

| File | Description |
| --- | --- |
| `synthetic_release_data.csv` | Minute-level post-release observations, predicted vulnerability counts, composite scores, ground-truth labels, and detection flags for all four methods. |
| `results.csv` | Release-level summary of precision, recall, F1 score, false-positive rate, and median detection delay for each method. |

Each row of `synthetic_release_data.csv` represents one simulated post-release observation. The combination of `release` and `minute` uniquely identifies an observation. Baseline samples and raw vulnerability-model input features are generated separately and are not included as columns in this CSV.

## Data dictionary

| Column | Type / unit | Description |
| --- | --- | --- |
| `release` | Integer, 0–1199 | Unique identifier for a simulated software release. Each release has 30 post-release records. |
| `scenario` | Categorical | Type of condition simulated following the update: `healthy`, `workload`, `latency`, `recovery`, `security`, or `combined`. |
| `critical` | Boolean | Application criticality. `True` indicates a highly critical application; `False` indicates an application subject to the higher tolerance threshold. |
| `minute` | Integer, 0–29 | Zero-based index of the post-release, one-minute observation window. |
| `latency_ms` | Float, milliseconds | Simulated application response time. Higher values represent slower responses. |
| `error_pct` | Float, percent | Simulated percentage of requests resulting in errors. For example, 0.4 means 0.4%, not 40%. |
| `recovery_s` | Float, seconds | Simulated recovery-test duration. Higher values indicate slower recovery and reduced resilience. |
| `predicted_vulnerabilities` | Float, expected count | Expected number of potential vulnerabilities associated with the release, estimated using Poisson regression. Constant for all 30 observations of a given release. |
| `score` | Float, unitless index | Composite degradation score calculated from adverse standardized deviations for latency, errors, and recovery, plus the predicted vulnerability count. Higher scores indicate greater estimated degradation. |
| `harmful` | Binary (0 or 1) | Ground-truth label defined by the simulation scenario: 1 = harmful, 0 = harmless. It is constant across all observations of a release. |
| `static` | Binary (0 or 1) | Static monitoring flag for the current observation: 1 = at least one static threshold exceeded, 0 = no threshold exceeded. |
| `zscore` | Binary (0 or 1) | Standardized monitoring flag for the current observation: 1 = at least one adverse deviation or vulnerability threshold exceeded, 0 = no threshold exceeded. This is a binary flag, not the numerical z-score. |
| `adaptive` | Binary (0 or 1) | Adaptive composite scoring flag for the current observation: 1 = score exceeded the criticality-dependent threshold, 0 = no exceedance. |
| `fixed_score` | Binary (0 or 1) | Fixed composite scoring flag for the current observation: 1 = score exceeded 1.50, 0 = no exceedance. This is a binary flag, not a separate numerical score. |

**Important:** Detection flags are observation-level indicators. An isolated flag does not by itself constitute a release-level alert.

## Experimental scenarios

The six scenarios are equally represented (200 releases each). Half of the releases in each scenario are highly critical.

| Scenario | Description | Ground-truth label |
| --- | --- | ---: |
| `healthy` | No injected degradation in operational or security measures. | 0 |
| `workload` | A harmless increase in workload with moderate changes in response time and error rate. | 0 |
| `latency` | Degradation primarily affecting application response time. | 1 |
| `recovery` | Degradation primarily affecting the time required to recover from a failure. | 1 |
| `security` | Increased estimated vulnerability risk without an injected shift in operational measurements. | 1 |
| `combined` | Multiple operational degradations accompanied by increased estimated vulnerability risk. | 1 |

### Injected changes in operational measurements

The following table shows the full mean shifts relative to the pre-release baseline.

| Scenario | Latency increase (ms) | Error rate increase (percentage points) | Recovery time increase (s) |
| --- | ---: | ---: | ---: |
| Healthy | 0 | 0 | 0 |
| Workload | 25 | 0.05 | 0 |
| Latency | 65 | 0.30 | 4 |
| Recovery | 10 | 0.10 | 25 |
| Security | 0 | 0 | 0 |
| Combined | 30 | 0.20 | 10 |

Changes are introduced gradually over the first ten observation windows. At minute index $t$, the full shift is multiplied by:

$$
r_t = \min\left(1,\frac{t+1}{10}\right),\qquad t=0,\ldots,29.
$$

## Methodology

### 1. Baseline generation

For each simulated release, 60 independent pre-release observations are sampled from normal distributions using these parameters:

| Operational indicator | Population mean | Population standard deviation |
| --- | ---: | ---: |
| Latency | 120 ms | 10 ms |
| Error rate | 0.40% | 0.08 percentage points |
| Recovery time | 20 s | 3 s |

The sample mean and sample standard deviation are calculated separately for each release and indicator. Post-release observations are sampled around these release-specific means plus the injected shifts, using the original noise scales. Negative draws, if any, are not clipped in the original simulation.

### 2. Vulnerability estimation

A regularized Poisson regression model estimates the expected number of vulnerabilities associated with a release using three normalized attributes:

- $x_1$: dependency changes;
- $x_2$: code churn (amount of code modified);
- $x_3$: security scan findings.

Each training feature is sampled uniformly from [0, 1]. For the 2,000 synthetic training examples, vulnerability counts are generated from a Poisson distribution with mean:

$$
\lambda=\exp(-1+0.7x_1+0.8x_2+1.1x_3).
$$

The fitted model uses a regularization penalty of 0.01 and predicts:

$$
\hat{v}=\exp(\beta_0+\beta_1x_1+\beta_2x_2+\beta_3x_3).
$$

The fitted coefficients are approximately $(-0.939, 0.702, 0.691, 1.050)$, including the intercept.

For the security and combined test scenarios, features are drawn uniformly from [0.65, 1]. For the other scenarios, features are drawn uniformly from [0, 0.35]. This deliberately introduces a difference in the security-related features between the scenarios.

The resulting `predicted_vulnerabilities` value is an expected count, not a count of confirmed or exploitable vulnerabilities. A prediction of 2.35, for example, does not mean that 2.35 vulnerabilities were observed.

### 3. Adverse standardized deviations

Each operational measurement is compared with its release-specific pre-release baseline:

$$
z_{jt}=\max\left(0,\frac{x_{jt}-\mu_j}{s_j}\right).
$$

Where:

- $x_{jt}$ is the observed value of indicator $j$ at minute $t$;
- $\mu_j$ is its pre-release sample mean;
- $s_j$ is its pre-release sample standard deviation, calculated with denominator $n-1$;
- $z_{jt}$ is its adverse standardized deviation.

Only increases in latency, error rate, or recovery duration contribute to degradation. Measurements below their baselines contribute zero.

### 4. Composite status scoring

The composite degradation score combines operational deviations with the estimated vulnerability count:

$$
\begin{aligned}
D_t={}&0.25\min(z_{L,t},8)+0.15\min(z_{E,t},8)\\
&+0.35\min(z_{R,t},8)+0.25\hat{v}.
\end{aligned}
$$

| Component | Weight |
| --- | ---: |
| Latency | 25% |
| Error rate | 15% |
| Recovery time | 35% |
| Predicted vulnerabilities | 25% |

Here, $z_{L,t}$, $z_{E,t}$, and $z_{R,t}$ are the adverse standardized deviations for latency, error rate, and recovery duration. Each operational deviation is capped at 8 before weighting. The vulnerability estimate is added directly and is not capped or normalized by a pre-release vulnerability baseline.

The score is an illustrative degradation index, not a calibrated probability of failure. The weights and thresholds are chosen for the controlled experiment rather than independently optimized.

## Detection methods

| Method / column | Condition for setting the observation flag to 1 |
| --- | --- |
| Static / `static` | Latency > 180 ms **or** error rate > 1% **or** recovery time > 40 s. |
| Standardized / `zscore` | Any adverse operational deviation > 3 **or** predicted vulnerabilities > 2. |
| Adaptive / `adaptive` | Composite score > 1.35 if `critical=True`; otherwise, composite score > 1.65. |
| Fixed composite / `fixed_score` | Composite score > 1.50, regardless of criticality. |

All comparisons are strict greater-than comparisons. The adaptive and fixed methods use the same numeric score; only the decision threshold differs. Application criticality is supplied by the simulated decision policy rather than learned from data.

### Release-level alert rule

A release triggers an alert under a given method only when its observation flag is 1 in **two consecutive observation windows**. All four methods use this same persistence requirement.

For example, observation flags `0, 1, 0, 1, 1` produce a qualifying alert at minute index 4, not at minute index 1. Each release is counted at most once per method. The first qualifying alert determines detection delay.

## Example record

The following values, rounded for readability, come from release 0 at observation minute 23.

| Column | Value |
| --- | --- |
| `release` | 0 |
| `scenario` | healthy |
| `critical` | True |
| `minute` | 23 |
| `latency_ms` | 142.24 |
| `error_pct` | 0.3198 |
| `recovery_s` | 20.53 |
| `predicted_vulnerabilities` | 0.6579 |
| `score` | 0.7865 |
| `harmful` | 0 |
| `static` | 0 |
| `zscore` | 0 |
| `adaptive` | 0 |
| `fixed_score` | 0 |

Although the application is highly critical and its response time is elevated, the composite score remains below its adaptive threshold of 1.35. None of the four methods flags this observation.

## Evaluation and results

The ground-truth label (`harmful`) is compared with the release-level alert decisions of each method.

| Evaluation metric | Meaning |
| --- | --- |
| Precision | Fraction of release-level alerts that correspond to harmful releases: TP / (TP + FP). |
| Recall | Fraction of harmful releases detected: TP / (TP + FN). |
| F1 score | Harmonic mean of precision and recall: 2 × precision × recall / (precision + recall). |
| False-positive rate (FPR) | Fraction of harmless releases that generate alerts: FP / (FP + TN). |
| Median detection delay | Median zero-based minute index of the first qualifying alert, calculated only for successfully detected harmful releases. |

TP, FP, FN, and TN denote true positives, false positives, false negatives, and true negatives, respectively. Precision, recall, F1, and FPR are displayed below as percentages; delays are in minutes.

| Method | Precision | Recall | F1 | FPR | Median delay (min) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Static | 100.00% | 50.00% | 66.67% | 0.00% | 9 |
| Standardized | 83.86% | 100.00% | 91.22% | 38.50% | 1.5 |
| Adaptive | 91.00% | 80.88% | 85.64% | 16.00% | 5 |
| Fixed composite | 93.52% | 79.38% | 85.87% | 11.00% | 5 |

### Scenario-level alert rates

| Scenario | Static | Standardized | Adaptive | Fixed composite |
| --- | ---: | ---: | ---: | ---: |
| Healthy | 0% | 0% | 0% | 0% |
| Workload | 0% | 77% | 32% | 22% |
| Latency | 100% | 100% | 100% | 100% |
| Recovery | 100% | 100% | 100% | 100% |
| Security | 0% | 100% | 23.5% | 17.5% |
| Combined | 0% | 100% | 100% | 100% |

### Key findings

- Adaptive scoring detects 647 of 800 harmful releases, compared with 400 using static monitoring.
- Standardized monitoring detects all 800 harmful releases but raises 154 false alerts among the 400 harmless releases. Adaptive scoring raises 64 false alerts.
- Adaptive and fixed composite scoring have the same median detection delay of five minutes among the harmful releases they detect.
- Adaptive scoring detects 12 more harmful releases than fixed composite scoring but raises 20 more false alerts. Fixed scoring therefore has a slightly higher F1 score.
- The results illustrate trade-offs between detection coverage, false alerts, and detection delay; they do not establish universal superiority for the proposed method.

## Working with the data

For release-level analysis:

1. Group the dataset by `release` and sort each group by `minute`.
2. Identify the first consecutive pair of positive flags for each monitoring method.
3. Classify each release as alerted if at least one qualifying pair exists.
4. Compare those decisions against the release's `harmful` label.
5. Calculate performance metrics across releases, not across individual CSV rows.

The provided post-release CSV supports independent evaluation of the stored decisions and release-level results. Fully regenerating the model and scores requires the separately generated baseline observations and security attributes; these raw inputs are not present in the post-release CSV.

## Limitations and responsible interpretation

- All observations, security attributes, vulnerability counts, and scenario labels are synthetic. No real banking application was deployed or tested.
- The vulnerability model estimates expected counts rather than verifying actual security defects or their severity. The intentionally separated synthetic feature ranges make security-related scenarios easier to distinguish.
- The recovery measurements are simulated recovery-test durations rather than recovery times observed in real incidents.
- The study uses a single controlled data-generating process with independent Gaussian noise, predetermined scenario shifts, and illustrative weights and thresholds. Real operational telemetry can involve correlated measures, missing values, heavy tails, changes in workloads, and other complexities.
- Ground-truth labels are defined by scenario design, not by observed production failures.
- The experiment does not evaluate rollback decisions, real-world causality, or performance against more advanced fault-localization methods. It also does not establish that adapting the threshold improves classification quality on every metric.
- External validation with representative production or benchmark datasets and independent calibration would be required before operational deployment.
