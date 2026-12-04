# Final year project report (outline)

The project produces **one report**: the final year project report, part of synopsis
Deliverable 6 ("Technical documentation, the source code repository and the final year
project report"), written in **Semester 2, weeks 9-16**. There is no separate Semester 1
report in the synopsis.

This outline covers the whole report. Chapters on Semester 1 work can be drafted at the
end of Semester 1 while the work is fresh. Chapters on Semester 2 work are written once the
dashboard and experiments exist. Each member writes the sections on the parts they own
(see the README, Team members and roles); the lead edits the whole.

## Chapters

### Front matter
- Title page, declaration (from the synopsis), abstract, acknowledgements, contents

### 1. Introduction
- The Saglemi estate, the problem (four subsystems, four incompatible protocols), aim and
  objectives, scope and limitations: synopsis sections 1-5.

### 2. Literature review *(to write)*
- IoT protocol fragmentation; MQTT, CoAP, Modbus TCP and HTTP compared; protocol
  translation gateways; centralised vs distributed gateways. Start from the synopsis references.

### 3. System design *(Semester 1 work)*
- Architecture: data path and Docker services diagrams (`docs/architecture.md`; render the
  Mermaid in GitHub or https://mermaid.live).
- Canonical schema: `docs/schema.md` (fields, units, device IDs, latency definitions and how
  they map to the synopsis's wording, duplicate and out-of-order handling).

### 4. Implementation *(Semester 1 work; dashboard and central gateway added in Semester 2)*
- 4.1 Virtual subsystems (Deliverable 1): one subsection per protocol: what is simulated,
  message format, and for Modbus the register map (`src/devices/modbus_power.py` docstring).
- 4.2 Gateways and storage (Deliverable 2): how each gateway collects (push vs poll) and
  decodes; the one-writer rule (`common.Store.write`); SQLite in WAL mode.
- 4.3 Deployment (Deliverable 3): Docker Compose services, network, volume, env-var scaling.
- 4.4 Protocol analysis with Wireshark (Deliverable 3): four annotated screenshots and the
  message-overhead table (`semester-1/docs/wireshark/README.md`, `semester-1/docs/wireshark/message-overhead.md`).
- 4.5 Streamlit dashboard (Deliverable 4): *Semester 2*.
- 4.6 Centralised gateway for experiment 5d: *Semester 2*.

### 5. Testing and verification *(Semester 1 work)*
- Unit tests (`python -m pytest -v`), per-protocol row counts from the Docker stack,
  50-device scaling run, fault-injection run, problems found and fixed during integration.

### 6. Experimental evaluation *(Semester 2, Deliverable 5)*
- 6.1 Method: harness, repetitions, mean and spread, machine used.
- 6.2 Translation latency (5a).
- 6.3 Device scaling (5b).
- 6.4 Mixed-frequency data consistency (5c).
- 6.5 Centralised vs distributed gateways (5d).

### 7. Discussion *(Semester 2)*
- What the results mean for the Saglemi estate; push vs poll; overhead vs latency;
  architecture choice; limitations (Docker network has no real delay or loss; SQLite is a prototype store).

### 8. Conclusion and future work *(Semester 2)*

### References, appendices
- Synopsis references plus new ones; appendices: register map, schema SQL, run instructions (README).

## Planned evidence for Semester 1 chapters

| # | Synopsis deliverable | Proven by (file) | Proven by (command) |
|---|---|---|---|
| 1 | Virtual Saglemi estate subsystems for MQTT, CoAP, Modbus TCP and HTTP | `src/devices/mqtt_env.py`, `src/devices/coap_water.py`, `src/devices/modbus_power.py`, `src/devices/http_gate.py` | `docker compose ps`; `docker compose logs dev-env dev-water dev-power dev-gate` |
| 2 | Python 3 protocol gateways with a documented canonical schema and SQLite database | `src/gateways/gw_*.py`, `docs/schema.md`, `src/db/schema.sql`, `src/common.py`, `tests/` | `python -m pytest -v`; `docker compose exec gw-mqtt python scripts/summary.py` |
| 3 | A Docker Compose deployment with Wireshark captures of cross-protocol traffic | `docker/Dockerfile`, `docker-compose.yml`, `semester-1/docs/wireshark/*.pcap`, `*.png`, `README.md`, `message-overhead.md` | `docker compose up --build -d`; `scripts/capture.sh <protocol> 20 --with-connect`; `python scripts/message_overhead.py` |

Semester 2 rows (Deliverables 4-6) are listed in [DELIVERABLES-SEM2.md](../semester-2/docs/DELIVERABLES-SEM2.md).

## Figures and tables to produce in Semester 1

- Figure: data-path diagram (`docs/architecture.md`).
- Figure: Docker services diagram (`docs/architecture.md`).
- Table: canonical schema columns (`docs/schema.md`).
- Table: Modbus register map, with an example from `modbus.pcap` (`semester-1/docs/wireshark/README.md`).
- Table: `scripts/summary.py` output from the Docker stack (rows, devices, latency per protocol).
- Table: message overhead per protocol (`semester-1/docs/wireshark/message-overhead.md`).
- Table: fault-injection run (seen / duplicates / out-of-order per protocol).
- Figures: four annotated Wireshark screenshots.
- Listing: `pytest -v` output.
