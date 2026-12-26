# Real n8n 1.123 runs

Node by node, taken from the n8n database on this machine.

## Run 1: approved and sent (status `success`)

| Node | Result | Time |
|---|---|---|
| New request | success | 1 ms |
| Classify and draft | success | 556 ms |
| Reply to caller | success | 17 ms |
| Topic and confidence | success | 34 ms |
| Normal queue | success | 5 ms |
| Register approval link | success | 24 ms |
| Wait for a person | success | 1 ms |
| Approved? | success | 4 ms |
| Send reply | success | 27 ms |

## Run 2: rejected, nothing sent (status `success`)

| Node | Result | Time |
|---|---|---|
| New request | success | 0 ms |
| Classify and draft | success | 56 ms |
| Reply to caller | success | 1 ms |
| Topic and confidence | success | 2 ms |
| Specialist queue | success | 0 ms |
| Register approval link | success | 4 ms |
| Wait for a person | success | 0 ms |
| Approved? | success | 2 ms |
| Nothing is sent | success | 0 ms |

## Run 3: core stopped: 3 attempts, then failed (status `error`)

| Node | Result | Time |
|---|---|---|
| New request | success | 1 ms |
| Classify and draft | failed after retries, error output | 4104 ms |
| Report failure | success | 29 ms |
| Mark as failed | error | 26 ms |
