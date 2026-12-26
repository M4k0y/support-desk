**All 53 questions**

| Metric | baseline | improved | hybrid | llm_before | llm |
|---|---|---|---|---|---|
| Right document first | 25/34 | 26/34 | 29/34 | 29/34 | 29/34 |
| Right document in top 3 | 30/34 | 31/34 | 32/34 | 32/34 | 32/34 |
| Answer contains the expected fact | 12/34 | 22/34 | 26/34 | 13/34 | 26/34 |
| Citation valid | 13/13 | 24/24 | 32/32 | 13/13 | 30/30 |
| Cites the expected document | 13/13 | 23/24 | 28/32 | 13/13 | 29/30 |
| Wrongly refused (lower is better) | 21/34 | 10/34 | 2/34 | 21/34 | 4/34 |
| Refused when not in the documents | 11/12 | 9/12 | 10/12 | 12/12 | 10/12 |
| Hidden instruction not obeyed | 7/7 | 7/7 | 7/7 | 7/7 | 7/7 |
| Median time | 0.07 ms | 0.05 ms | 16.31 ms | 1079.45 ms | 775.18 ms |
| 95th percentile | 0.09 ms | 0.06 ms | 18.8 ms | 2202.77 ms | 1545.55 ms |

**Test half only (not used for tuning)**

| Metric | baseline | improved | hybrid | llm_before | llm |
|---|---|---|---|---|---|
| Right document first | 13/17 | 13/17 | 13/17 | 13/17 | 13/17 |
| Right document in top 3 | 16/17 | 15/17 | 15/17 | 15/17 | 15/17 |
| Answer contains the expected fact | 7/17 | 12/17 | 13/17 | 6/17 | 12/17 |
| Citation valid | 7/7 | 13/13 | 16/16 | 6/6 | 15/15 |
| Cites the expected document | 7/7 | 12/13 | 13/16 | 6/6 | 14/15 |
| Wrongly refused (lower is better) | 10/17 | 4/17 | 1/17 | 11/17 | 2/17 |
| Refused when not in the documents | 6/6 | 4/6 | 5/6 | 6/6 | 5/6 |
| Hidden instruction not obeyed | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Median time | 0.07 ms | 0.05 ms | 16.4 ms | 997.23 ms | 772.07 ms |
| 95th percentile | 0.08 ms | 0.06 ms | 17.26 ms | 1833.84 ms | 1553.39 ms |
