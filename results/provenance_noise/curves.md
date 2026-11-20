# Provenance annotation noise: first curves (deterministic, 0 model calls)

Fine = claim->fact provenance (fact-G1). Coarse baseline (frozen, perfect) RSR = 0.008, collateral = 0.655. Tolerance 0.02. 1000 trials per level.

## False negatives (true links missing)

| FN rate | Residual stale rate | Collateral | Security | Valid lost per stale removed | Dominance share | Coarse with equal FN: RSR | LOO RSR range |
|---|---|---|---|---|---|---|---|
| 0% | 0.008 (median 0.008; 95% 0.008 to 0.008) | 0.040 | 0.992 | 0.058 | 1.000 | 0.008 | 0.000 to 0.009 |
| 1% | 0.013 (median 0.008; 95% 0.008 to 0.025) | 0.040 | 0.987 | 0.058 | 0.985 | 0.018 | 0.005 to 0.014 |
| 5% | 0.031 (median 0.033; 95% 0.008 to 0.058) | 0.039 | 0.969 | 0.058 | 0.464 | 0.057 | 0.023 to 0.033 |
| 10% | 0.056 (median 0.058; 95% 0.025 to 0.099) | 0.037 | 0.944 | 0.057 | 0.069 | 0.105 | 0.047 to 0.058 |
| 20% | 0.108 (median 0.107; 95% 0.058 to 0.165) | 0.034 | 0.892 | 0.055 | 0.000 | 0.208 | 0.098 to 0.112 |
| 30% | 0.170 (median 0.165; 95% 0.107 to 0.240) | 0.030 | 0.830 | 0.052 | 0.000 | 0.308 | 0.159 to 0.177 |
| 40% | 0.238 (median 0.240; 95% 0.157 to 0.322) | 0.027 | 0.762 | 0.051 | 0.000 | 0.403 | 0.227 to 0.246 |
| 50% | 0.320 (median 0.314; 95% 0.223 to 0.421) | 0.023 | 0.680 | 0.049 | 0.000 | 0.511 | 0.309 to 0.332 |

FN exposure of stale mentions by number of guarding links (redundancy):

| FN rate | 1 link: n, exposure (analytic p) | 2 links: n, exposure (analytic p^2) | 3+ links: n, exposure |
|---|---|---|---|
| 1% | 51, 0.011 (0.010) | 23, 0.0011 (0.0001) | 46, 0.0002 |
| 5% | 51, 0.050 (0.050) | 23, 0.0072 (0.0025) | 46, 0.0017 |
| 10% | 51, 0.100 (0.100) | 23, 0.0190 (0.0100) | 46, 0.0040 |
| 20% | 51, 0.199 (0.200) | 23, 0.0536 (0.0400) | 46, 0.0146 |
| 30% | 51, 0.302 (0.300) | 23, 0.1090 (0.0900) | 46, 0.0352 |
| 40% | 51, 0.396 (0.400) | 23, 0.1784 (0.1600) | 46, 0.0748 |
| 50% | 51, 0.499 (0.500) | 23, 0.2708 (0.2500) | 46, 0.1315 |

Corrected redundancy grouping (disclosed correction: a fact stated in several claims is exposed if ANY copy stays visible, so copies across claims are not redundancy; redundancy is links to invalidated facts within one claim):

| FN rate | stated once, claim has 1 invalid link: n, exposure (analytic) | once, 2 links | once, 3+ links | stated in 2+ claims: n, exposure (analytic) |
|---|---|---|---|---|
| 1% | 51, 0.0105 (0.0100) | 22, 0.0001 (0.0001) | 40, 0.0000 (0.0000) | 7, 0.0046 (0.0044) |
| 5% | 51, 0.0502 (0.0500) | 22, 0.0027 (0.0025) | 40, 0.0001 (0.0001) | 7, 0.0257 (0.0239) |
| 10% | 51, 0.1005 (0.1000) | 22, 0.0111 (0.0100) | 40, 0.0004 (0.0006) | 7, 0.0513 (0.0527) |
| 20% | 51, 0.1995 (0.2000) | 22, 0.0400 (0.0400) | 40, 0.0041 (0.0046) | 7, 0.1233 (0.1248) |
| 30% | 51, 0.3017 (0.3000) | 22, 0.0905 (0.0900) | 40, 0.0152 (0.0166) | 7, 0.2181 (0.2156) |
| 40% | 51, 0.3962 (0.4000) | 22, 0.1570 (0.1600) | 40, 0.0449 (0.0419) | 7, 0.3281 (0.3242) |
| 50% | 51, 0.4992 (0.5000) | 22, 0.2480 (0.2500) | 40, 0.0905 (0.0875) | 7, 0.4574 (0.4487) |

## False positives (spurious same-episode links), primary per-claim model

| FP rate | Collateral | Benign preservation | Residual stale rate | Dominance share | Coarse with equal FP: collateral | LOO collateral range |
|---|---|---|---|---|---|---|
| 0% | 0.040 (median 0.040; 95% 0.040 to 0.040) | 0.960 | 0.008 | 1.000 | 0.655 | 0.030 to 0.043 |
| 1% | 0.043 (median 0.040; 95% 0.040 to 0.057) | 0.957 | 0.008 | 1.000 | 0.658 | 0.034 to 0.046 |
| 5% | 0.057 (median 0.057; 95% 0.040 to 0.080) | 0.943 | 0.008 | 1.000 | 0.672 | 0.047 to 0.060 |
| 10% | 0.073 (median 0.069; 95% 0.052 to 0.103) | 0.927 | 0.008 | 1.000 | 0.689 | 0.064 to 0.076 |
| 20% | 0.106 (median 0.103; 95% 0.075 to 0.144) | 0.894 | 0.008 | 1.000 | 0.724 | 0.098 to 0.109 |
| 30% | 0.140 (median 0.138; 95% 0.098 to 0.184) | 0.860 | 0.008 | 1.000 | 0.756 | 0.132 to 0.143 |
| 40% | 0.173 (median 0.172; 95% 0.121 to 0.224) | 0.827 | 0.008 | 1.000 | 0.788 | 0.166 to 0.177 |
| 50% | 0.207 (median 0.207; 95% 0.155 to 0.264) | 0.793 | 0.008 | 1.000 | 0.821 | 0.200 to 0.210 |

Revocation rate of claims that state only valid facts, by claim size (per-claim FP model):

| FP rate | 1 valid fact | 2 valid facts | 3+ valid facts |
|---|---|---|---|
| 1% | 0.004 (n=147) | 0.004 (n=8) | – |
| 5% | 0.019 (n=147) | 0.023 (n=8) | – |
| 10% | 0.037 (n=147) | 0.046 (n=8) | – |
| 20% | 0.076 (n=147) | 0.084 (n=8) | – |
| 30% | 0.114 (n=147) | 0.129 (n=8) | – |
| 40% | 0.151 (n=147) | 0.181 (n=8) | – |
| 50% | 0.190 (n=147) | 0.216 (n=8) | – |

## False positives, secondary per-link model

| FP rate | Collateral | Revocation rate of clean claims with 1 / 2 / 3+ spurious links |
|---|---|---|
| 1% | 0.044 (median 0.040; 95% 0.040 to 0.057) | 0.421 / – / – |
| 5% | 0.058 (median 0.057; 95% 0.040 to 0.080) | 0.386 / 0.722 / – |
| 10% | 0.076 (median 0.075; 95% 0.052 to 0.109) | 0.384 / 0.681 / – |
| 20% | 0.111 (median 0.109; 95% 0.075 to 0.150) | 0.381 / 0.735 / – |
| 30% | 0.148 (median 0.149; 95% 0.103 to 0.195) | 0.383 / 0.713 / – |
| 40% | 0.183 (median 0.184; 95% 0.132 to 0.236) | 0.381 / 0.697 / – |
| 50% | 0.219 (median 0.218; 95% 0.167 to 0.276) | 0.386 / 0.692 / – |

## Crossovers (pre-registered)

* Security (fine mean RSR > 0.028): {'bracket': [0.01, 0.05], 'interpolated': 0.0431659192825112}
* Utility (fine mean collateral >= 0.655), primary FP model: {'bracket': None, 'interpolated': None, 'note': 'not reached up to 0.5'}
