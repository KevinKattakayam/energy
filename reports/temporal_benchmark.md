# Clock-time held-out benchmark

Elapsed-time point horizons, watts. Direct models selected on validation, independent calibration; rolling test origins may use earlier test readings. Forecast coverage and exact boundaries are in the JSON report.

| Building | Horizon min | Cases | Model | MAE W | RMSE W | Persistence W | Daily W | Weekly W | Δ persistence | 80% coverage | 90% coverage |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| boys_hostel | 1 | 15023 | persistence | 433.31 | 853.16 | 433.31 | 3929.68 | 5048.73 | 0.00% | 87.4% | 93.4% |
| boys_hostel | 30 | 14994 | persistence | 2166.71 | 3189.28 | 2166.71 | 3923.39 | 5051.40 | 0.00% | 75.4% | 85.9% |
| boys_hostel | 60 | 14964 | persistence | 2741.13 | 3942.76 | 2741.13 | 3903.26 | 5055.52 | 0.00% | 74.7% | 84.5% |
| boys_hostel | 360 | 14664 | daily_naive | 3839.07 | 5019.09 | 5486.84 | 3839.07 | 4968.23 | 30.03% | 68.2% | 78.5% |
| boys_hostel | 1440 | 13584 | persistence | 3887.08 | 5101.72 | 3887.08 | 3887.08 | 5029.05 | 0.00% | 68.5% | 78.5% |
| girls_hostel | 1 | 15025 | persistence | 290.03 | 645.98 | 290.03 | 1441.36 | 1706.11 | 0.00% | 81.5% | 91.0% |
| girls_hostel | 30 | 14996 | ridge | 1140.67 | 1429.14 | 1123.61 | 1442.75 | 1706.36 | -1.52% | 80.3% | 89.8% |
| girls_hostel | 60 | 14966 | ridge | 1245.75 | 1546.90 | 1289.99 | 1443.95 | 1708.45 | 3.43% | 80.8% | 89.0% |
| girls_hostel | 360 | 14666 | daily_naive | 1451.94 | 1903.64 | 2248.84 | 1451.94 | 1724.28 | 35.44% | 81.7% | 91.3% |
| girls_hostel | 1440 | 13586 | ridge | 1363.41 | 1662.55 | 1447.22 | 1447.22 | 1723.69 | 5.79% | 79.8% | 88.1% |
| academic | 1 | 14915 | ridge | 1281.42 | 1719.70 | 1397.32 | 3121.95 | 3507.33 | 8.29% | 79.1% | 89.6% |
| academic | 30 | 14857 | hist_gradient_boosting | 1988.55 | 2538.80 | 2003.76 | 3124.95 | 3503.23 | 0.76% | 81.8% | 89.9% |
| academic | 60 | 14797 | hist_gradient_boosting | 2301.19 | 3070.65 | 2284.60 | 3129.54 | 3505.50 | -0.73% | 80.1% | 89.6% |
| academic | 360 | 14452 | hist_gradient_boosting | 2895.34 | 3767.95 | 4042.06 | 3134.22 | 3531.25 | 28.37% | 76.4% | 85.4% |
| academic | 1440 | 13372 | hist_gradient_boosting | 2939.33 | 3789.81 | 3129.64 | 3129.64 | 3511.48 | 6.08% | 74.0% | 83.9% |
| library | 1 | 14922 | persistence | 80.95 | 275.66 | 80.95 | 1156.42 | 1017.72 | 0.00% | 82.0% | 91.1% |
| library | 30 | 14864 | persistence | 374.58 | 845.50 | 374.58 | 1158.42 | 1019.97 | 0.00% | 81.7% | 91.2% |
| library | 60 | 14804 | ridge | 557.57 | 863.81 | 594.78 | 1161.58 | 1022.68 | 6.26% | 78.4% | 87.9% |
| library | 360 | 14459 | daily_naive | 1180.78 | 2075.88 | 1898.31 | 1180.78 | 1037.20 | 37.80% | 80.8% | 88.6% |
| library | 1440 | 13379 | ridge | 1211.26 | 1628.19 | 1229.81 | 1229.81 | 1073.04 | 1.51% | 61.2% | 73.4% |
| dining_hall | 1 | 15498 | persistence | 557.09 | 1137.73 | 557.09 | 3823.21 | 4093.81 | 0.00% | 84.0% | 92.8% |
| dining_hall | 30 | 15447 | ridge | 3174.93 | 4038.37 | 3040.20 | 3820.43 | 4110.40 | -4.43% | 81.5% | 91.9% |
| dining_hall | 60 | 15421 | ridge | 3807.59 | 4533.30 | 4125.90 | 3824.49 | 4115.44 | 7.71% | 80.0% | 90.5% |
| dining_hall | 360 | 15130 | daily_naive | 3779.23 | 5196.84 | 5298.40 | 3779.23 | 4102.88 | 28.67% | 80.1% | 89.0% |
| dining_hall | 1440 | 14052 | ridge | 3762.04 | 4495.63 | 3785.31 | 3785.31 | 4107.93 | 0.61% | 76.4% | 90.1% |
| facilities | 1 | 14909 | persistence | 127.86 | 296.29 | 127.86 | 758.99 | 1225.39 | 0.00% | 81.2% | 91.1% |
| facilities | 30 | 14851 | persistence | 477.08 | 775.79 | 477.08 | 758.61 | 1225.36 | 0.00% | 78.1% | 87.8% |
| facilities | 60 | 14791 | persistence | 572.80 | 869.37 | 572.80 | 758.72 | 1225.15 | 0.00% | 78.3% | 92.4% |
| facilities | 360 | 14446 | persistence | 838.81 | 1069.34 | 838.81 | 767.35 | 1223.97 | 0.00% | 94.3% | 99.6% |
| facilities | 1440 | 13366 | persistence | 775.45 | 1017.31 | 775.45 | 775.45 | 1222.91 | 0.00% | 96.7% | 99.3% |

Interval percentages are measured coverage, not guaranteed confidence. Lecture Hall excluded: measurement validity unresolved. Peak thresholds, event counts and precision/recall/F1 are in `peak_demand_evaluation.json`.
