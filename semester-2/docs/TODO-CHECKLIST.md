# To-do checklist: Semester 2

Every task in Semester 2, with its owner. Semester 1 comes first
([../../semester-1/docs/TODO-CHECKLIST.md](../../semester-1/docs/TODO-CHECKLIST.md)).
What Semester 2 must deliver: [DELIVERABLES-SEM2.md](DELIVERABLES-SEM2.md).
Section numbers continue from the Semester 1 list (1-8).

Owners: **K** = Kwame Adom Asuma-Perprem (lead), **W** = Wede Kelvin Sena, **E** = Emmanuel Amuzu.

From the synopsis: Objective 4 (dashboard) and Objective 5 (experiments), then the
final documentation and report. Timeline: dashboard S2 W1-8, experiments S2 W5-12,
documentation and report S2 W9-16. Every experiment is **repeated several times and
reported with its average and spread**. The dashboard and experiments only *read* the
database; do not change the schema contract without team agreement.

---

### 9. Before starting (S2 W1)
- [ ] All: agree the latency names for the report: the synopsis's "translation latency"
      (device creation -> stored in SQLite) = **end-to-end latency** (`gateway_tx_ts - device_ts`);
      gateway processing time = `gateway_tx_ts - gateway_rx_ts`. Report both, clearly named.
- [ ] K: Semester 2 milestones and issues on the board
- [ ] All: literature review: each writes the part on their own protocols and experiment (K: MQTT, SQLite, gateway architectures; W: CoAP, HTTP, dashboards and data consistency; E: Modbus TCP, measurement and scaling)

### 10. Streamlit estate operations dashboard (Deliverable 4, S2 W1-8) (W)
- [ ] `semester-2/dashboard/app.py` (Streamlit), reading `/data/saglemi.db` **read-only**
- [ ] Add a `dashboard` service to `docker-compose.yml` (port 8501, mounts the database volume)
- [ ] Single view of all four subsystems: rows, devices and last-update time per subsystem
- [ ] One section per subsystem: latest value of each metric per device, with units
- [ ] Time-series chart per metric (pick a device)
- [ ] Gateway health: latency, duplicates and out-of-order counts (`ingest_log`)
- [ ] Optional, from the synopsis "Significance": highlight faults such as low tank level
      (leak), abnormal power use, or a long gate queue
- [ ] Auto-refresh every few seconds
- [ ] Verify: `docker compose up --build`, open http://localhost:8501, all four subsystems live

### 11. Experiment harness (S2 W5-8) (E)
- [ ] `semester-2/experiments/run_experiment.py`: start the stack with given settings, run N seconds, export results
- [ ] Each run on a fresh volume (`docker compose down -v`), with a warm-up period discarded
- [ ] Repeat each setting several times (e.g. 3-5); report mean and spread (std dev or p5-p95)
- [ ] Raw results as CSV in `semester-2/experiments/results/<experiment>/` with the settings of each run
- [ ] `semester-2/experiments/analyse.py`: tables and plots (matplotlib) from the CSVs
- [ ] Record the machine used (CPU, RAM, Docker Desktop version) with each run

### 12. Translation latency experiment (Deliverable 5a) (E)
- [ ] Device-to-SQLite latency per protocol (mean and spread), plus gateway processing time
- [ ] Explain push (MQTT) vs poll (CoAP, Modbus, HTTP): polled protocols wait for the next poll
- [ ] Effect of poll interval (`COAP_POLL`, `MODBUS_POLL`, `HTTP_POLL`) on latency
- [ ] Note the synopsis limitation: the Docker network has lower delay and loss than a real
      estate network, so results mainly reflect translation overhead

### 13. Device scaling experiment (Deliverable 5b) (E)
- [ ] Increase device counts in steps (e.g. 5, 25, 50, 100, 200 per subsystem)
- [ ] Record latency, throughput (readings stored per second) and **gateway CPU and memory** (`docker stats`)
- [ ] Find and explain the first bottleneck (broker, a gateway, or SQLite writes)
- [ ] Note the Modbus limit: at most 247 units per server

### 14. Mixed-frequency data consistency experiment (Deliverable 5c) (W)
- [ ] Keep the subsystems at different report rates (ENV 2 s, WTR 5 s, PWR 1 s, GATE 3 s)
- [ ] Inject out-of-order and duplicate messages: sweep `DUP_RATE` and `DELAY_RATE` (e.g. 0, 0.05, 0.1, 0.2)
- [ ] Measure the **share handled correctly**: duplicates rejected, late arrivals flagged,
      stored rows + rejected duplicates = records seen (nothing lost or doubled)
- [ ] Compare detected counts with what was injected (log injections on the device side)
- [ ] Explain push vs poll here too: a polled gateway only sees what the device exposes at poll
      time, so fewer injected faults may reach it than with MQTT
- [ ] Device restart mid-run: sequence numbers continue, no false duplicates

### 15. Centralised vs distributed gateway experiment (Deliverable 5d) (K)
- [ ] Distributed = the Semester 1 stack (one gateway container per subsystem)
- [ ] Build `src/gateways/gw_central.py`: ONE process running all four collectors, reusing the
      same decode functions and `common.Store` (only the architecture changes)
- [ ] Compose profile to run either the four gateways or the central one
- [ ] Compare **latency** (same settings, both architectures), using E's harness
- [ ] Compare **scalability** (repeat the scaling steps on both)
- [ ] Compare **fault isolation**: stop one device or crash one collector; do the other
      subsystems keep flowing in each architecture?

### 16. Documentation, repository and final report (Deliverable 6, S2 W9-16)
- [ ] Each owner: results section for your experiment (tables and plots, mean and spread, discussion)
- [ ] K: Update `docs/architecture.md` with the dashboard and the centralised gateway (with E)
- [ ] W: Dashboard screenshots and the dashboard section of the report
- [ ] K: Assemble and edit the final year project report following [final-report-outline.md](../../docs/final-report-outline.md)
- [ ] All: Technical documentation up to date (README, docs/)
- [ ] All: Demo script: `docker compose up`, dashboard, one live capture
- [ ] Each owner: rehearse your protocols and your experiment for the defence
- [ ] K: Final version on GitHub; send the supervisor the final report
