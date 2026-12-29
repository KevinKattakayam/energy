# Data-quality audit

Processed timestamps are fabricated; all results are provisional observation sequences. Raw files are locally present, described as Unix timestamps and watts in their README, but origin and download integrity have not been independently authenticated. No clock-time horizon is enabled.

| Building | Status | Rows | Zero % | Longest constant run | Local raw rows |
|---|---|---:|---:|---:|---:|
| boys_hostel | PROVISIONAL_SEQUENCE | 10000 | 0.00 | 1 | 1671546 |
| girls_hostel | PROVISIONAL_SEQUENCE | 10000 | 0.00 | 1 | 1653053 |
| academic | PROVISIONAL_SEQUENCE | 10000 | 0.00 | 1 | 2269530 |
| library | PROVISIONAL_SEQUENCE | 10000 | 0.00 | 1 | 1713637 |
| lecture_hall | PROVISIONAL_SEQUENCE | 10000 | 100.00 | 10000 | 2269309 |
| dining_hall | PROVISIONAL_SEQUENCE | 10000 | 0.00 | 1 | 2013090 |
| facilities | PROVISIONAL_SEQUENCE | 10000 | 0.00 | 1 | 2048910 |

The complete and Vertex exports, timestamp distributions, calendar mismatches, hashes and raw evidence are detailed in data_quality.json. Constant/zero readings do not establish whether consumption is genuine or a sensor fault.
