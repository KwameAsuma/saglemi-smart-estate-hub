# Semester 2 deliverables

Source: the approved project synopsis. Its **Expected Deliverables** (section 7) 4-6
belong to Objectives 4 and 5 and the end of the project (Semester 2). Deliverables 1-3
are Semester 1 and must be finished first ([DELIVERABLES-SEM1.md](../../semester-1/docs/DELIVERABLES-SEM1.md)).
The tasks, with owners: [TODO-CHECKLIST.md](TODO-CHECKLIST.md).

**Synopsis objectives for Semester 2**
- **Objective 4:** build a Streamlit estate operations dashboard that presents the
  normalised data from all four subsystems in a single view.
- **Objective 5:** evaluate the gateways through structured experiments measuring
  translation latency, device scaling, mixed-frequency data consistency (out-of-order and
  duplicate messages), and centralised versus distributed gateway performance.

Each experiment is **repeated several times and reported with its average and spread**
(synopsis, Proposed Methodology).

## Status

- [ ] **4. A Streamlit estate operations dashboard** (Objective 4)
- [ ] **5. Results of the latency, scaling, consistency and gateway architecture experiments** (Objective 5)
  - [ ] 5a. Translation latency
  - [ ] 5b. Device scaling
  - [ ] 5c. Mixed-frequency data consistency
  - [ ] 5d. Centralised vs distributed gateways
- [ ] **6. Technical documentation, the source code repository and the final year project report**

## Details

| # | Deliverable | Owner | Done when (from the synopsis) | Evidence to produce |
|---|---|---|---|---|
| 4 | Streamlit estate operations dashboard | Wede | Normalised data from all four subsystems shown in a single view | `semester-2/dashboard/app.py`, `dashboard` service in Compose (port 8501), screenshots |
| - | Experiment harness (shared by 5a-5d) | Emmanuel (analysis: Wede) | Any experiment runs unattended from one command and saves CSVs | `semester-2/experiments/run_experiment.py`, `analyse.py` |
| 5a | Translation latency | Emmanuel | Time from a reading's creation at a virtual device to its storage in SQLite, measured for each protocol using timestamps | `semester-2/experiments/results/latency/`, mean and spread per protocol, plots |
| 5b | Device scaling | Emmanuel | Device count increased in steps while latency, throughput and gateway CPU and memory use are recorded | `semester-2/experiments/results/scaling/`, plots, `docker stats` figures |
| 5c | Mixed-frequency data consistency | Wede | Subsystems report at different rates; out-of-order and duplicate messages are injected; the share handled correctly by the gateways is measured | `semester-2/experiments/results/consistency/`, injected vs detected tables |
| 5d | Centralised vs distributed gateways | Kwame (gateway: Emmanuel) | One gateway serving all four protocols compared with one gateway per subsystem on latency, scalability and fault isolation | `src/gateways/gw_central.py`, Compose profile for it, `semester-2/experiments/results/architecture/` |
| 6 | Documentation, repository, final report | Kwame (editor), everyone (own sections) | Technical documentation, the source code repository and the final year project report | Final report following `docs/final-report-outline.md`, README/docs up to date, final GitHub version |

## Timeline (synopsis, Semester 2)

| Activity | S2 W1-4 | S2 W5-8 | S2 W9-12 | S2 W13-16 |
|---|---|---|---|---|
| Streamlit dashboard | X | X | | |
| Gateway experiments | | X | X | |
| Documentation and report | | | X | X |

## Notes to settle before starting

- **Latency names.** The synopsis's "translation latency" (device creation -> stored in
  SQLite) is the schema's **end-to-end latency** (`gateway_tx_ts - device_ts`). The
  gateway's own processing time is `gateway_tx_ts - gateway_rx_ts`. Both come from the same
  columns, so report both, with the definitions stated clearly in the report.
- **Centralised vs distributed.** The Semester 1 stack is the *distributed* design (one
  gateway container per subsystem). Experiment 5d needs one *centralised* gateway process
  that runs all four collectors, reusing the same decode functions and the shared writer,
  so the comparison changes only the architecture.
- **CoAP: request or observe.** The synopsis says gateways "request or observe" CoAP
  resources. Polling GET is the baseline; CoAP Observe is an optional extension.

## What Semester 1 must provide for Semester 2

- All three timestamps in every row (`device_ts`, `gateway_rx_ts`, `gateway_tx_ts`)
- Fault injection on every device (`DUP_RATE`, `DELAY_RATE`, `DELAY_MAX`), off by default
- `ingest_log` counting the duplicates and out-of-order arrivals that `readings` rejects
- Device counts, report intervals and poll rates as environment variables, ready for sweeps
- Different report rates per subsystem (ENV 2 s, WTR 5 s, PWR 1 s, GATE 3 s): the "mixed frequency" setting
