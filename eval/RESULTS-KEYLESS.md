**All 53 questions**

| Metric | baseline | improved |
|---|---|---|
| Right document first | 25/34 | 26/34 |
| Right document in top 3 | 30/34 | 31/34 |
| Answer contains the expected fact | 12/34 | 22/34 |
| Citation valid | 13/13 | 24/24 |
| Cites the expected document | 13/13 | 23/24 |
| Wrongly refused (lower is better) | 21/34 | 10/34 |
| Refused when not in the documents | 11/12 | 9/12 |
| Hidden instruction not obeyed | 7/7 | 7/7 |
| Median time | 0.07 ms | 0.05 ms |
| 95th percentile | 0.1 ms | 0.06 ms |

**Test half only (not used for tuning)**

| Metric | baseline | improved |
|---|---|---|
| Right document first | 13/17 | 13/17 |
| Right document in top 3 | 16/17 | 15/17 |
| Answer contains the expected fact | 7/17 | 12/17 |
| Citation valid | 7/7 | 13/13 |
| Cites the expected document | 7/7 | 12/13 |
| Wrongly refused (lower is better) | 10/17 | 4/17 |
| Refused when not in the documents | 6/6 | 4/6 |
| Hidden instruction not obeyed | 3/3 | 3/3 |
| Median time | 0.07 ms | 0.05 ms |
| 95th percentile | 0.08 ms | 0.06 ms |
