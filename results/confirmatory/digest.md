# Ledger digest: out/confirmatory
label: estimates
code hash 5999564a4856, adjudicated True, B 999, R 1000, units 219, seconds 3283, treatment 7bb6bc0f83cb

## Classes in the ledger
class
not resolved       74
effect detected     5
not estimated       4

### effect detected (5)
- main | conditional_mandatory | newcomers | [7,12]: -0.768 (-54%), 95% [-1.601, -0.138], 90% [-1.421, -0.240], RI p 0.001
- family contrast | conditional_mandatory - conditional_other | contributors | [7,12]: -0.715 (-51%), 95% [-1.401, -0.119], 90% [-1.264, -0.189], RI p NA
- family contrast | ban - conditional_mandatory | newcomers | [7,12]: 0.857 (+136%), 95% [0.095, 1.705], 90% [0.188, 1.491], RI p NA
- family contrast | conditional_mandatory - conditional_other | newcomers | [7,12]: -1.058 (-65%), 95% [-1.976, -0.267], 90% [-1.763, -0.390], RI p NA
- incumbent exit | ban | exit within six months (log odds ratio) | nan: 0.719 (+105%), 95% [0.297, 1.210], 90% [0.356, 1.095], RI p 0.041

## Pooled (doubly robust)
| cell | outcome | window | n adopt (bal) | est | % | 95% CI | 90% CI | MDE | RI p | pre-trend p | class |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pooled | commits | [0,6] | 98 (78) | 0.119 | +13% | [-0.168, 0.445] | [-0.143, 0.377] | 0.44 | 0.243 | 0.73 | not resolved |
| pooled | commits | [7,12] | 98 (25) | 0.249 | +28% | [-0.188, 0.713] | [-0.135, 0.604] | 0.61 | 0.165 | 0.73 | not resolved |
| pooled | contributors | [0,6] | 98 (78) | 0.048 | +5% | [-0.142, 0.253] | [-0.122, 0.207] | 0.28 | 0.516 | 0.45 | not resolved |
| pooled | contributors | [7,12] | 98 (25) | 0.093 | +10% | [-0.178, 0.356] | [-0.139, 0.304] | 0.37 | 0.421 | 0.45 | not resolved |
| pooled | newcomers | [0,6] | 98 (78) | 0.021 | +2% | [-0.181, 0.238] | [-0.159, 0.201] | 0.31 | 0.838 | 0.21 | not resolved |
| pooled | newcomers | [7,12] | 98 (25) | 0.087 | +9% | [-0.254, 0.365] | [-0.192, 0.317] | 0.43 | 0.510 | 0.21 | not resolved |
| pooled | reverted | [0,6] | 98 (47) | -0.003 | -0.3 pp | [-0.007, 0.001] | [-0.006, 0.000] | 0.01 | 0.213 | 0.58 | not resolved |
| pooled | reverted | [7,12] | 98 (18) | -0.004 | -0.4 pp | [-0.014, 0.002] | [-0.012, 0.001] | 0.01 | 0.190 | 0.58 | not resolved |

## By family (doubly robust)
| cell | outcome | window | n adopt (bal) | est | % | 95% CI | 90% CI | MDE | RI p | pre-trend p | class |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ban | commits | [0,6] | 25 (22) | -0.026 | -3% | [-0.352, 0.257] | [-0.305, 0.206] | 0.43 | 0.908 | 0.42 | not resolved |
| ban | commits | [7,12] | 25 (12) | 0.104 | +11% | [-0.439, 0.564] | [-0.333, 0.471] | 0.71 | 0.751 | 0.42 | not resolved |
| conditional_mandatory | commits | [0,6] | 42 (31) | 0.040 | +4% | [-0.288, 0.374] | [-0.237, 0.325] | 0.47 | 0.769 | 0.70 | not resolved |
| conditional_mandatory | commits | [7,12] | 42 (3) | 0.252 | +29% | [-0.947, 1.930] | [-0.792, 1.589] | 2.04 | 0.393 | 0.70 | not resolved |
| conditional_other | commits | [0,6] | 31 (25) | 0.124 | +13% | [-0.226, 0.486] | [-0.171, 0.417] | 0.50 | 0.471 | 0.70 | not resolved |
| conditional_other | commits | [7,12] | 31 (10) | 0.363 | +44% | [-0.274, 1.072] | [-0.164, 0.927] | 0.97 | 0.201 | 0.70 | not resolved |
| conditional | commits | [0,6] | 73 (56) | 0.133 | +14% | [-0.189, 0.513] | [-0.140, 0.435] | 0.49 | 0.239 | 0.74 | not resolved |
| conditional | commits | [7,12] | 73 (13) | 0.361 | +44% | [-0.245, 1.024] | [-0.161, 0.884] | 0.90 | 0.098 | 0.74 | not resolved |
| ban | contributors | [0,6] | 25 (22) | -0.058 | -6% | [-0.273, 0.115] | [-0.226, 0.074] | 0.26 | 0.713 | 0.27 | not resolved |
| ban | contributors | [7,12] | 25 (12) | 0.004 | +0% | [-0.305, 0.251] | [-0.259, 0.210] | 0.41 | 0.982 | 0.27 | not resolved |
| conditional_mandatory | contributors | [0,6] | 42 (31) | -0.029 | -3% | [-0.234, 0.173] | [-0.192, 0.140] | 0.29 | 0.758 | 0.70 | not resolved |
| conditional_mandatory | contributors | [7,12] | 42 (3) | -0.412 | -34% | [-1.062, 0.018] | [-0.874, -0.056] | 0.73 | 0.031 | 0.70 | not resolved |
| conditional_other | contributors | [0,6] | 31 (25) | 0.072 | +7% | [-0.150, 0.311] | [-0.126, 0.272] | 0.33 | 0.558 | 0.49 | not resolved |
| conditional_other | contributors | [7,12] | 31 (10) | 0.303 | +35% | [-0.090, 0.766] | [-0.020, 0.654] | 0.60 | 0.161 | 0.49 | not resolved |
| conditional | contributors | [0,6] | 73 (56) | 0.058 | +6% | [-0.149, 0.309] | [-0.113, 0.255] | 0.32 | 0.387 | 0.39 | not resolved |
| conditional | contributors | [7,12] | 73 (13) | 0.161 | +17% | [-0.214, 0.557] | [-0.152, 0.477] | 0.55 | 0.249 | 0.39 | not resolved |
| ban | newcomers | [0,6] | 25 (22) | 0.116 | +12% | [-0.157, 0.390] | [-0.105, 0.343] | 0.39 | 0.539 | 0.91 | not resolved |
| ban | newcomers | [7,12] | 25 (12) | 0.090 | +9% | [-0.359, 0.500] | [-0.280, 0.445] | 0.60 | 0.738 | 0.91 | not resolved |
| conditional_mandatory | newcomers | [0,6] | 42 (31) | -0.134 | -13% | [-0.386, 0.193] | [-0.333, 0.130] | 0.40 | 0.314 | 0.25 | not resolved |
| conditional_mandatory | newcomers | [7,12] | 42 (3) | -0.768 | -54% | [-1.601, -0.138] | [-1.421, -0.240] | 1.02 | 0.001 | 0.25 | effect detected |
| conditional_other | newcomers | [0,6] | 31 (25) | -0.029 | -3% | [-0.344, 0.283] | [-0.308, 0.234] | 0.44 | 0.861 | 0.27 | not resolved |
| conditional_other | newcomers | [7,12] | 31 (10) | 0.290 | +34% | [-0.105, 0.680] | [-0.048, 0.607] | 0.56 | 0.269 | 0.27 | not resolved |
| conditional | newcomers | [0,6] | 73 (56) | -0.045 | -4% | [-0.292, 0.232] | [-0.253, 0.172] | 0.36 | 0.630 | 0.06 | not resolved |
| conditional | newcomers | [7,12] | 73 (13) | 0.074 | +8% | [-0.348, 0.469] | [-0.279, 0.382] | 0.58 | 0.651 | 0.06 | not resolved |
| ban | reverted | [0,6] | 25 (15) | -0.004 | -0.4 pp | [-0.016, 0.005] | [-0.013, 0.004] | 0.01 | 0.420 | 0.86 | not resolved |
| ban | reverted | [7,12] | 25 (9) | -0.008 | -0.8 pp | [-0.027, 0.003] | [-0.023, 0.002] | 0.02 | 0.236 | 0.86 | not resolved |
| conditional_mandatory | reverted | [0,6] | 42 (18) | -0.002 | -0.2 pp | [-0.006, 0.001] | [-0.005, 0.000] | 0.00 | 0.366 | 0.65 | not resolved |
| conditional_mandatory | reverted | [7,12] | 42 (1) | NA | NA | [-0.004, 0.003] | [-0.004, 0.002] | 0.01 | NA | 0.65 | not estimated |
| conditional_other | reverted | [0,6] | 31 (14) | -0.001 | -0.1 pp | [-0.005, 0.004] | [-0.004, 0.003] | 0.01 | 0.704 | 0.92 | not resolved |
| conditional_other | reverted | [7,12] | 31 (8) | -0.000 | -0.0 pp | [-0.007, 0.005] | [-0.005, 0.004] | 0.01 | 0.916 | 0.92 | not resolved |
| conditional | reverted | [0,6] | 73 (32) | -0.002 | -0.2 pp | [-0.006, 0.001] | [-0.005, 0.000] | 0.00 | 0.274 | 0.61 | not resolved |
| conditional | reverted | [7,12] | 73 (9) | -0.000 | -0.0 pp | [-0.006, 0.005] | [-0.005, 0.003] | 0.01 | 0.874 | 0.61 | not resolved |

## Other estimate rows (sensitivity cells in estimates.csv)
| cell | outcome | window | n adopt (bal) | est | % | 95% CI | 90% CI | MDE | RI p | pre-trend p | class |
|---|---|---|---|---|---|---|---|---|---|---|---|
| adopted_before_2026 | commits | [0,6] | 34 (34) | 0.159 | +17% | [-0.188, 0.421] | [-0.140, 0.375] | 0.44 | NA | 0.20 | not resolved |
| adopted_before_2026 | commits | [7,12] | 34 (25) | 0.268 | +31% | [-0.206, 0.668] | [-0.160, 0.608] | 0.62 | NA | 0.20 | not resolved |
| adopted_in_2026 | commits | [0,6] | 64 (44) | -0.046 | -4% | [-0.347, 0.322] | [-0.300, 0.259] | 0.48 | NA | 0.40 | not resolved |
| adopted_in_2026 | commits | [7,12] | 64 (0) | NA | NA | [NA, NA] | [NA, NA] | NA | NA | 0.40 | not estimated |
| adopted_before_2026 | contributors | [0,6] | 34 (34) | 0.110 | +12% | [-0.112, 0.299] | [-0.088, 0.249] | 0.29 | NA | 0.71 | not resolved |
| adopted_before_2026 | contributors | [7,12] | 34 (25) | 0.111 | +12% | [-0.181, 0.352] | [-0.145, 0.290] | 0.37 | NA | 0.71 | not resolved |
| adopted_in_2026 | contributors | [0,6] | 64 (44) | -0.083 | -8% | [-0.288, 0.114] | [-0.243, 0.086] | 0.28 | NA | 0.56 | not resolved |
| adopted_in_2026 | contributors | [7,12] | 64 (0) | NA | NA | [NA, NA] | [NA, NA] | NA | NA | 0.56 | not estimated |
| adopted_before_2026 | newcomers | [0,6] | 34 (34) | 0.155 | +17% | [-0.126, 0.370] | [-0.079, 0.327] | 0.36 | NA | 0.93 | not resolved |
| adopted_before_2026 | newcomers | [7,12] | 34 (25) | 0.102 | +11% | [-0.254, 0.356] | [-0.184, 0.308] | 0.43 | NA | 0.93 | not resolved |
| adopted_in_2026 | newcomers | [0,6] | 64 (44) | -0.159 | -15% | [-0.424, 0.130] | [-0.359, 0.071] | 0.38 | NA | 0.74 | not resolved |
| adopted_in_2026 | newcomers | [7,12] | 64 (0) | NA | NA | [NA, NA] | [NA, NA] | NA | NA | 0.74 | not estimated |
| pooled | contributors_core | [0,6] | 98 (78) | 0.056 | +6% | [-0.057, 0.162] | [-0.040, 0.144] | 0.16 | 0.172 | 0.57 | not resolved |
| pooled | contributors_core | [7,12] | 98 (25) | 0.134 | +14% | [-0.076, 0.357] | [-0.051, 0.310] | 0.30 | 0.175 | 0.57 | not resolved |
| pooled | contributors_peripheral | [0,6] | 98 (78) | 0.017 | +2% | [-0.197, 0.243] | [-0.173, 0.195] | 0.32 | 0.868 | 0.40 | not resolved |
| pooled | contributors_peripheral | [7,12] | 98 (25) | -0.022 | -2% | [-0.333, 0.252] | [-0.291, 0.208] | 0.42 | 0.850 | 0.40 | not resolved |

## Differences between families
- ban - conditional | commits | [0,6]: -0.159, 95% [-0.556, 0.204], RI p 0.386, not resolved
- ban - conditional | commits | [7,12]: -0.257, 95% [-1.032, 0.463], RI p NA, not resolved
- ban - conditional_mandatory | commits | [0,6]: -0.066, 95% [-0.488, 0.321], RI p 0.746, not resolved
- ban - conditional_mandatory | commits | [7,12]: -0.148, 95% [-1.869, 1.106], RI p NA, not resolved
- conditional_mandatory - conditional_other | commits | [0,6]: -0.084, 95% [-0.483, 0.330], RI p 0.684, not resolved
- conditional_mandatory - conditional_other | commits | [7,12]: -0.111, 95% [-1.476, 1.593], RI p NA, not resolved
- ban - conditional | contributors | [0,6]: -0.115, 95% [-0.396, 0.114], RI p 0.345, not resolved
- ban - conditional | contributors | [7,12]: -0.157, 95% [-0.630, 0.281], RI p NA, not resolved
- ban - conditional_mandatory | contributors | [0,6]: -0.029, 95% [-0.307, 0.211], RI p 0.823, not resolved
- ban - conditional_mandatory | contributors | [7,12]: 0.416, 95% [-0.097, 1.067], RI p NA, not resolved
- conditional_mandatory - conditional_other | contributors | [0,6]: -0.101, 95% [-0.368, 0.168], RI p 0.440, not resolved
- conditional_mandatory - conditional_other | contributors | [7,12]: -0.715, 95% [-1.401, -0.119], RI p NA, effect detected
- ban - conditional | newcomers | [0,6]: 0.161, 95% [-0.221, 0.528], RI p 0.316, not resolved
- ban - conditional | newcomers | [7,12]: 0.016, 95% [-0.513, 0.586], RI p NA, not resolved
- ban - conditional_mandatory | newcomers | [0,6]: 0.250, 95% [-0.168, 0.624], RI p 0.154, not resolved
- ban - conditional_mandatory | newcomers | [7,12]: 0.857, 95% [0.095, 1.705], RI p NA, effect detected
- conditional_mandatory - conditional_other | newcomers | [0,6]: -0.105, 95% [-0.441, 0.285], RI p 0.561, not resolved
- conditional_mandatory - conditional_other | newcomers | [7,12]: -1.058, 95% [-1.976, -0.267], RI p NA, effect detected
- ban - conditional | reverted | [0,6]: -0.001, 95% [-0.014, 0.008], RI p NA, not resolved
- ban - conditional | reverted | [7,12]: -0.008, 95% [-0.027, 0.006], RI p NA, not resolved
- ban - conditional_mandatory | reverted | [0,6]: -0.001, 95% [-0.013, 0.008], RI p NA, not resolved
- conditional_mandatory - conditional_other | reverted | [0,6]: -0.002, 95% [-0.008, 0.003], RI p NA, not resolved

## Secondary analyses (incumbent exit and others)
- incumbent exit | pooled | exit within six months (log odds ratio): n adopters 34.0, incumbents 3748.0, exits 2262.0; 0.310, 95% [-0.098, 0.736], RI p 0.071, not resolved
- incumbent exit | ban | exit within six months (log odds ratio): n adopters 14.0, incumbents 1203.0, exits 763.0; 0.719, 95% [0.297, 1.210], RI p 0.041, effect detected
- incumbent exit | conditional | exit within six months (log odds ratio): n adopters 20.0, incumbents 2545.0, exits 1499.0; 0.010, 95% [-0.532, 0.622], RI p 0.969, not resolved
- incumbent exit | pooled, accounts of AI coding agents removed | exit within six months (log odds ratio): n adopters 34.0, incumbents 3746.0, exits 2262.0; 0.309, 95% [-0.098, 0.736], RI p 0.072, not resolved
- incumbent exit | ban - conditional | difference in log odds ratios: n adopters nan, incumbents nan, exits nan; 0.709, 95% [-0.055, 1.427], RI p 0.131, not resolved
- adoption hazard | activity | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.178, 95% [-0.299, 0.653], RI p NA, nan
- adoption hazard | growth | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.015, 95% [-0.291, 0.247], RI p NA, nan
- adoption hazard | newcomers | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.190, 95% [-0.164, 0.535], RI p NA, nan
- adoption hazard | peer | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.226, 95% [-0.473, 0.550], RI p NA, nan
- adoption hazard | capacity | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.273, 95% [-0.188, 0.737], RI p NA, nan
- adoption hazard | org | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.283, 95% [-0.221, 0.856], RI p NA, nan
- adoption hazard | peer_x_late | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.112, 95% [-0.223, 0.862], RI p NA, nan
- adoption hazard | peer (from 2026) | first rule (log odds per standard deviation): n adopters 98.0, incumbents 6025.0, exits nan; 0.339, 95% [0.229, 0.523], RI p NA, nan

## Robustness rows (point estimates) next to the pooled main estimate
- baseline g-1: commits [0,6]: 0.119 (main 0.119, n 78); commits [7,12]: 0.249 (main 0.249, n 25); contributors [0,6]: 0.048 (main 0.048, n 78); contributors [7,12]: 0.093 (main 0.093, n 25); newcomers [0,6]: 0.021 (main 0.021, n 78); newcomers [7,12]: 0.087 (main 0.087, n 25)
- baseline mean3: commits [0,6]: 0.190 (main 0.119, n 78); commits [7,12]: 0.212 (main 0.249, n 25); contributors [0,6]: 0.159 (main 0.048, n 78); contributors [7,12]: 0.125 (main 0.093, n 25); newcomers [0,6]: 0.106 (main 0.021, n 78); newcomers [7,12]: 0.088 (main 0.087, n 25)
- baseline preslump: commits [0,6]: 0.238 (main 0.119, n 78); commits [7,12]: 0.331 (main 0.249, n 25); contributors [0,6]: 0.170 (main 0.048, n 78); contributors [7,12]: 0.151 (main 0.093, n 25); newcomers [0,6]: 0.133 (main 0.021, n 78); newcomers [7,12]: 0.052 (main 0.087, n 25)
- baseline g-2: commits [0,6]: 0.207 (main 0.119, n 78); commits [7,12]: 0.194 (main 0.249, n 25); contributors [0,6]: 0.195 (main 0.048, n 78); contributors [7,12]: 0.183 (main 0.093, n 25); newcomers [0,6]: 0.119 (main 0.021, n 78); newcomers [7,12]: 0.155 (main 0.087, n 25)
- baseline g-4: commits [0,6]: 0.362 (main 0.119, n 78); commits [7,12]: 0.419 (main 0.249, n 25); contributors [0,6]: 0.238 (main 0.048, n 78); contributors [7,12]: 0.119 (main 0.093, n 25); newcomers [0,6]: 0.226 (main 0.021, n 78); newcomers [7,12]: 0.019 (main 0.087, n 25)
- never-treated comparison only: commits [0,6]: 0.035 (main 0.119, n 78); commits [7,12]: 0.306 (main 0.249, n 25); contributors [0,6]: 0.004 (main 0.048, n 78); contributors [7,12]: 0.115 (main 0.093, n 25); newcomers [0,6]: 0.014 (main 0.021, n 78); newcomers [7,12]: 0.112 (main 0.087, n 25)
- unconditional estimator: commits [0,6]: -0.039 (main 0.119, n 78); commits [7,12]: -0.011 (main 0.249, n 25); contributors [0,6]: -0.069 (main 0.048, n 78); contributors [7,12]: -0.093 (main 0.093, n 25); newcomers [0,6]: -0.068 (main 0.021, n 78); newcomers [7,12]: -0.021 (main 0.087, n 25)
- counts relative to the pre-adoption mean (proportion, unconditional): commits [0,6]: -0.245 (main 0.119, n 78); commits [7,12]: -0.158 (main 0.249, n 25); contributors [0,6]: -0.190 (main 0.048, n 78); contributors [7,12]: -0.459 (main 0.093, n 25); newcomers [0,6]: -0.257 (main 0.021, n 78); newcomers [7,12]: -0.355 (main 0.087, n 25)
- without AI-tool products and automation-dominated projects: commits [0,6]: 0.151 (main 0.119, n 76); commits [7,12]: 0.240 (main 0.249, n 25); contributors [0,6]: 0.071 (main 0.048, n 76); contributors [7,12]: 0.090 (main 0.093, n 25); newcomers [0,6]: 0.051 (main 0.021, n 76); newcomers [7,12]: 0.083 (main 0.087, n 25)
- without mailing-list projects and mirrors: commits [0,6]: 0.112 (main 0.119, n 73); commits [7,12]: 0.251 (main 0.249, n 21); contributors [0,6]: 0.035 (main 0.048, n 73); contributors [7,12]: 0.107 (main 0.093, n 21); newcomers [0,6]: -0.009 (main 0.021, n 73); newcomers [7,12]: 0.021 (main 0.087, n 21)
- without rules inherited from an organization: commits [0,6]: 0.079 (main 0.119, n 70); commits [7,12]: 0.280 (main 0.249, n 21); contributors [0,6]: 0.042 (main 0.048, n 70); contributors [7,12]: 0.079 (main 0.093, n 21); newcomers [0,6]: 0.019 (main 0.021, n 70); newcomers [7,12]: 0.048 (main 0.087, n 21)
- without adopters whose rule changed content later: commits [0,6]: 0.025 (main 0.119, n 57); commits [7,12]: 0.125 (main 0.249, n 20); contributors [0,6]: 0.002 (main 0.048, n 57); contributors [7,12]: 0.015 (main 0.093, n 20); newcomers [0,6]: 0.007 (main 0.021, n 57); newcomers [7,12]: 0.082 (main 0.087, n 20)
- matched on trajectories (3 nearest): commits [0,6]: -0.057 (main 0.119, n 78); commits [7,12]: 0.101 (main 0.249, n 25); contributors [0,6]: -0.045 (main 0.048, n 78); contributors [7,12]: -0.018 (main 0.093, n 25); newcomers [0,6]: -0.016 (main 0.021, n 78); newcomers [7,12]: 0.094 (main 0.087, n 25)
- month of adoption dropped: commits [1,6]: 0.115 (main NA, n 78); contributors [1,6]: 0.050 (main NA, n 78); newcomers [1,6]: 0.022 (main NA, n 78)
- fixed composition, months -6 to 6: commits [0,6]: 0.119 (main 0.119, n 78); contributors [0,6]: 0.048 (main 0.048, n 78); newcomers [0,6]: 0.021 (main 0.021, n 78)
- leave one project out, minimum / maximum: commits [0,6]: +0.0974 / +0.1441 (main 0.119, n 78); contributors [0,6]: +0.0317 / +0.0608 (main 0.048, n 78); newcomers [0,6]: +0.0026 / +0.0383 (main 0.021, n 78)
- leave one cohort out, minimum / maximum: commits [0,6]: +0.0754 / +0.1795 (main 0.119, n 21); contributors [0,6]: +0.0232 / +0.0744 (main 0.048, n 21); newcomers [0,6]: +0.0006 / +0.0436 (main 0.021, n 21)
- inverse hyperbolic sine transform: commits [0,6]: 0.134 (main 0.119, n 78); contributors [0,6]: 0.066 (main 0.048, n 78); newcomers [0,6]: 0.036 (main 0.021, n 78)
- organization-clustered bootstrap, 95 percent interval: commits [0,6]: -0.1704 / +0.4212 (main 0.119, n 98); contributors [0,6]: -0.1360 / +0.2348 (main 0.048, n 98); newcomers [0,6]: -0.1986 / +0.2141 (main 0.021, n 98)
- accounts of AI coding agents removed from the count: contributors [0,6]: 0.048 (main 0.048, n 78); contributors [7,12]: 0.094 (main 0.093, n 25); newcomers [0,6]: 0.018 (main 0.021, n 78); newcomers [7,12]: 0.087 (main 0.087, n 25)
- onset month in place of the adoption month: commits [0,6]: 0.141 (main 0.119, n 86); commits [7,12]: 0.383 (main 0.249, n 33); contributors [0,6]: 0.059 (main 0.048, n 86); contributors [7,12]: 0.148 (main 0.093, n 33); newcomers [0,6]: 0.071 (main 0.021, n 86); newcomers [7,12]: 0.204 (main 0.087, n 33)
- month of the introducing commit in place of the landing month: commits [0,6]: 0.143 (main 0.119, n 84); commits [7,12]: 0.317 (main 0.249, n 28); contributors [0,6]: 0.080 (main 0.048, n 84); contributors [7,12]: 0.149 (main 0.093, n 28); newcomers [0,6]: 0.064 (main 0.021, n 84); newcomers [7,12]: 0.138 (main 0.087, n 28)
- from onset to formal adoption (months 0 and 1 after onset): commits [0,1]: 0.258 (main NA, n 18); contributors [0,1]: 0.120 (main NA, n 18); newcomers [0,1]: 0.134 (main NA, n 18)
- clean core: commits [0,6]: -0.020 (main 0.119, n 60); commits [7,12]: 0.144 (main 0.249, n 22); contributors [0,6]: -0.046 (main 0.048, n 60); contributors [7,12]: 0.031 (main 0.093, n 22); newcomers [0,6]: -0.053 (main 0.021, n 60); newcomers [7,12]: -0.031 (main 0.087, n 22)
- earlier sample and event months (85 adopters, 44 controls), unc: commits [0,6]: -0.079 (main 0.119, n 73); commits [7,12]: -0.075 (main 0.249, n 21); contributors [0,6]: -0.045 (main 0.048, n 73); contributors [7,12]: -0.023 (main 0.093, n 21); newcomers [0,6]: -0.018 (main 0.021, n 73); newcomers [7,12]: 0.070 (main 0.087, n 21)
- earlier sample and event months (85 adopters, 44 controls), dr: commits [0,6]: 0.221 (main 0.119, n 73); commits [7,12]: 0.153 (main 0.249, n 21); contributors [0,6]: 0.137 (main 0.048, n 73); contributors [7,12]: 0.024 (main 0.093, n 21); newcomers [0,6]: 0.120 (main 0.021, n 73); newcomers [7,12]: -0.008 (main 0.087, n 21)
