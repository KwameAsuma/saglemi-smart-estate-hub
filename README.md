# Saglemi Virtual Smart-Estate Utility & Infrastructure Hub

Final year project (COE 497), Department of Computer Engineering, Kwame Nkrumah University
of Science and Technology (KNUST). Supervisor: **Dr. Griffith Selorm Klogo**.

A **software-only protocol-translation testbed** for the Saglemi Housing Project. Python
programs will simulate four estate subsystems, each speaking a different IoT or industrial
protocol (MQTT, CoAP, Modbus TCP, HTTP). Protocol-translation gateways will convert all of
them into **one canonical record** stored in **SQLite**, a **Streamlit** dashboard will show
the whole estate in one view, and structured experiments will measure how well the gateways
perform.

> **Status: planning complete, build not started.** This README is the output of the
> planning phase. Progress is tracked on the GitHub Projects board and in the
> [Semester 1](semester-1/docs/TODO-CHECKLIST.md) and [Semester 2](semester-2/docs/TODO-CHECKLIST.md)
> checklists. A plain-language explanation of the whole project is in
> [docs/PROJECT-OVERVIEW.md](docs/PROJECT-OVERVIEW.md); how the team works is in
> [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).

## Contents

1. [Background](#1-background)
2. [Scope](#2-scope)
3. [Team members and roles](#3-team-members-and-roles)
4. [Tools and stack](#4-tools-and-stack)
5. [Main architecture](#5-main-architecture)
   - [Requirements and literature review](#requirements-and-literature-review)
6. [Risk register](#6-risk-register)
7. [Feasibility report](#7-feasibility-report)
8. [Plan and timeline](#8-plan-and-timeline)
9. [Project management](#9-project-management)
10. [Repository layout](#10-repository-layout)
11. [Getting started](#11-getting-started)
12. [References](#12-references)

---

## 1. Background

### Real-world context
Ghana has a national housing deficit of about 1.8 million units, and completing stalled
affordable housing schemes is one way the government intends to close it (Appiah, 2026).
The **Saglemi Housing Project** in the Greater Accra Region was launched in 2012 as a
5,000-unit affordable estate. Construction stalled after a change in government, and the
project has now been revived through a private-sector partnership: the developer, LMI
Holdings, has committed to the first 700 units by March 2027 and a first phase of 1,500
units by December 2027 (Aniagyei, 2026; Yire, 2026).

### Operational problem
An estate of this size is a small town. It depends on water distribution, power metering,
and gate and traffic operations, each supplied by different equipment speaking a different
protocol: environmental sensors commonly publish over **MQTT**, constrained water monitors may
use **CoAP**, power meters expose readings through **Modbus TCP**, and gate and access
systems offer web services over **HTTP** (Banks et al., 2019; Shelby et al., 2014; Modbus
Organization, 2006; Fielding et al., 2022). The IoT protocol landscape is fragmented and no
single protocol suits every application (Al-Fuqaha et al., 2015; Naik, 2017). As a result:

- each subsystem is an island, so operators must watch several separate tools;
- readings cannot easily be compared or correlated across subsystems;
- device identities and timestamps are handled differently by each system;
- when readings arrive at different rates, out of order or more than once, a combined view
  becomes inconsistent (Dizdarević et al., 2019).

There is also little **measured evidence** on the latency, scalability and consistency cost
of protocol translation, or on whether **centralised or distributed gateways** better suit
such an estate, and no safe place to test this before the utilities are installed.

### Why the system matters
Because the estate is still under construction, a virtual testbed lets the integration
approach be tested **before** any equipment is bought or installed, when changes are cheap.

| Who benefits | How |
|---|---|
| Estate developers and facility managers | One view of environmental, water, power and gate operations, so leaks, abnormal consumption or gate congestion are noticed early |
| Utility providers | A tested model for collecting readings from mixed equipment in one consistent format |
| Residents | More reliable water and power, better-managed gate access and traffic |
| Students and researchers | A reproducible, open testbed with measured evidence on gateway latency, scalability, consistency and architecture |

### Aim and objectives (from the approved synopsis)
**Aim:** design, implement and evaluate a virtual smart-estate hub that uses Python 3
protocol-translation gateways to unify Saglemi's MQTT, CoAP, Modbus TCP and HTTP utility
subsystems into a single estate monitoring view.

| # | Objective | Semester |
|---|---|---|
| 1 | Implement virtual Saglemi estate subsystems in Python 3: environmental stations (MQTT), water-tank and flow stations (CoAP), feeder and apartment power meters (Modbus TCP), gate and traffic monitors (HTTP) | 1 |
| 2 | Build Python 3 gateways that poll or subscribe to each subsystem, normalise payloads into a canonical schema while preserving device IDs, and store the records in SQLite | 1 |
| 3 | Deploy the multi-service stack with Docker Compose and inspect the cross-protocol traffic with Wireshark | 1 |
| 4 | Build a Streamlit estate operations dashboard presenting all four subsystems in a single view | 2 |
| 5 | Evaluate the gateways: translation latency, device scaling, mixed-frequency data consistency (out-of-order and duplicate messages), and centralised versus distributed gateways | 2 |

## 2. Scope

### In scope (what will be done)

| Area | What is delivered |
|---|---|
| Virtual subsystems | Four Python 3 device simulators (environmental, water, power, gate and traffic) using the real protocol libraries, with configurable device counts and report rates |
| Gateways | One gateway per protocol (subscribe for MQTT, poll for CoAP, Modbus and HTTP) converting every payload into the canonical record, device IDs preserved |
| Storage | One SQLite database with a documented canonical schema; duplicates rejected, out-of-order arrivals flagged and counted |
| Deployment | Docker Compose stack (broker, devices, gateways, shared database volume) started with one command |
| Protocol analysis | Wireshark captures of all four protocols, annotated screenshots and a message-overhead comparison |
| Dashboard (S2) | Streamlit estate operations dashboard, all four subsystems in one view |
| Experiments (S2) | Translation latency, device scaling, mixed-frequency consistency (with injected faults), centralised vs distributed gateways; each repeated, reported with mean and spread |
| Documentation | This repository, technical docs, and the final year project report |

### Out of scope (what will NOT be done)

| Not done | Why |
|---|---|
| Physical sensors, meters or gate hardware; installation at the Saglemi site | The estate is not built; the project tests the integration approach, not specific devices. Real protocol libraries make the traffic genuine. |
| Connection to live utility systems | Needs agreements and access the project does not have; unsafe to test against live services |
| Billing | A business function, not monitoring or protocol translation |
| Automatic control of pumps, feeders or gates | The hub **observes** the estate; control needs safety engineering beyond this project |
| Production-grade security hardening (authentication, TLS) | Runs on an isolated test network; noted as future work |
| A production database or cloud hosting | SQLite suits a prototype, not estate-wide production loads |
| CAD, 3D models, animations, mobile apps, extra protocols (e.g. LoRaWAN, BACnet) | Not in the synopsis objectives |

### Known limitations (stated in the synopsis)
The virtual devices may not capture every quirk of field equipment, and the Docker network
has lower delay and loss than a real estate network, so latency results will mainly reflect
translation overhead.

### Scope control
Anything not in the in-scope table is raised as an issue labelled `scope-change`, discussed
at the next check-in and, if it changes a synopsis objective, agreed with the supervisor
before work starts. Optional extras (e.g. CoAP Observe, dashboard fault alerts) are only
started once all mandatory tasks for that milestone are done.

## 3. Team members and roles

| Name | Index number | Role |
|---|---|---|
| **Kwame Adom Asuma-Perprem** | 7266023 | Team lead; shared core and data contract; MQTT; centralised vs distributed experiment; report editor |
| **Wede Kelvin Sena** | 7284323 | CoAP and HTTP subsystems; Wireshark analysis; dashboard; consistency experiment; results analysis |
| **Emmanuel Amuzu** | 7263323 | Modbus TCP subsystem; Docker deployment and architecture docs; centralised gateway; experiment harness; latency and scaling experiments |

### Responsibilities and ownership

Each owner builds, tests, documents and **defends** their parts: the code, its decode or
unit test, its Wireshark capture and screenshot, and the report section about it.

| Area | Owner | Peer reviewer | Semester | Files (planned) |
|---|---|---|---|---|
| Project setup, board, requirements | Kwame | Wede | 1 | GitHub repo and Projects board |
| Canonical schema and shared writer (`common.Store`) | Kwame | Emmanuel | 1 | `docs/schema.md`, `src/db/schema.sql`, `src/common.py`, `tests/test_store.py`, `scripts/summary.py` |
| MQTT environmental stations + gateway | Kwame | Emmanuel | 1 | `src/devices/mqtt_env.py`, `src/gateways/gw_mqtt.py`, `docker/mosquitto/` |
| CoAP water stations + gateway | Wede | Kwame | 1 | `src/devices/coap_water.py`, `src/gateways/gw_coap.py` |
| HTTP gate monitors + gateway | Wede | Kwame | 1 | `src/devices/http_gate.py`, `src/gateways/gw_http.py` |
| Wireshark tooling and message-overhead analysis | Wede | Emmanuel | 1 | `scripts/capture.*`, `semester-1/docs/wireshark/` |
| Modbus TCP power meters + gateway | Emmanuel | Wede | 1 | `src/devices/modbus_power.py`, `src/gateways/gw_modbus.py` |
| Docker deployment, scaling and fault checks, architecture doc | Emmanuel | Kwame | 1 | `docker/Dockerfile`, `docker-compose.yml`, `docs/architecture.md` |
| Streamlit dashboard (D4) | Wede | Kwame | 2 | `semester-2/dashboard/` |
| Consistency experiment (D5c) | Wede | Emmanuel | 2 | `semester-2/experiments/results/consistency/` |
| Experiment harness, latency (D5a) and scaling (D5b) experiments | Emmanuel | Wede | 2 | `semester-2/experiments/` |
| Results analysis (tables and plots) | Wede | Emmanuel | 2 | `semester-2/experiments/analyse.py` |
| Centralised gateway | Emmanuel | Kwame | 2 | `src/gateways/gw_central.py` |
| Architecture experiment (D5d) | Kwame | Emmanuel | 2 | `semester-2/experiments/results/architecture/` |
| Final report (D6) | Kwame (editor), all (own sections) | all | 2 | report, `docs/` |

### Workload balance
Work was split from the synopsis objectives and deliverables. Effort is in relative points
(1 = small task, 8 = largest single package), so the split can be compared, not timed.

| Work package | Points | Kwame | Wede | Emmanuel |
|---|---|---|---|---|
| Project setup and planning (both semesters) | 4 | 4 | | |
| Canonical schema + shared writer + store tests | 8 | 8 | | |
| MQTT subsystem (device, broker config, gateway, test, capture) | 5 | 5 | | |
| CoAP subsystem (device, gateway, test, capture) | 8 | | 8 | |
| HTTP subsystem (device, gateway, test, capture) | 4 | | 4 | |
| Wireshark tooling and message-overhead table | 4 | | 4 | |
| Modbus TCP subsystem (device, register map, gateway, test, capture) | 8 | | | 8 |
| Docker Compose deployment, scaling and fault checks | 5 | | | 5 |
| Architecture document and run guide | 3 | | | 3 |
| Requirements and literature review (Phase 2) | 8 | 3 | 3 | 2 |
| **Semester 1 subtotal** | **57** | **20** | **19** | **18** |
| Streamlit dashboard (D4) | 10 | | 10 | |
| Experiment harness | 4 | | | 4 |
| Results analysis | 1 | | 1 | |
| Centralised gateway | 4 | | | 4 |
| Latency experiment (D5a) | 4 | | | 4 |
| Scaling experiment (D5b) | 5 | | | 5 |
| Consistency experiment (D5c) | 5 | | 5 | |
| Architecture experiment (D5d) | 5 | 5 | | |
| Report editing and final documentation (D6) | 4 | 4 | | |
| Literature review (each writes their own protocols and experiment) | 3 | 1 | 1 | 1 |
| **Semester 2 subtotal** | **45** | **10** | **17** | **18** |
| **Total** | **102** | **30** | **36** | **36** |

The lead's lower total is balanced by coordination: running the board, check-ins,
reviews and supervisor updates. Everyone also reviews pull requests, writes the report
sections on their own parts and presents them at the defence.

## 4. Tools and stack

All tools are free and open source. Versions are pinned in `requirements.txt` when the first
code is added; the versions below are the planned targets.

| Tool | Version (target) | How it will be used |
|---|---|---|
| **Python 3** | 3.14 | Language for every device simulator, gateway, test, script, dashboard and experiment |
| **paho-mqtt** | 2.2 | MQTT client: environmental stations publish; the MQTT gateway subscribes |
| **Eclipse Mosquitto** | 2.0 (Docker image) | MQTT broker between the environmental stations and their gateway |
| **aiocoap** | 0.4 | CoAP server on the water stations; CoAP client in the CoAP gateway |
| **PyModbus** | 3.16 | Modbus TCP server on the power meters; Modbus client in the Modbus gateway |
| **FastAPI + Uvicorn** | 0.165 / 0.55 | HTTP API on the gate monitors (`GET /readings`) |
| **httpx** | 0.29 | HTTP client in the HTTP gateway |
| **SQLite** (Python `sqlite3`) | bundled | One database file for all normalised readings, in WAL mode so several gateways can write |
| **pytest** | 9.2 | Store tests and one decode test per gateway |
| **Docker Desktop / Docker Compose v2** | current | One image for all Python services; Compose starts broker, devices, gateways and dashboard on one network with a shared database volume |
| **Wireshark / tshark** | 4.x | Capture and inspect the four protocols on the Docker network; message-overhead measurement |
| **nicolaka/netshoot** | Docker image | Runs `tcpdump` inside the Docker network so captures need no host setup |
| **Streamlit** (S2) | pinned in S2 | Estate operations dashboard |
| **pandas, matplotlib** (S2) | pinned in S2 | Experiment analysis tables and plots |
| **Git, GitHub, GitHub Projects** | - | Version control, pull-request reviews, task board, milestones |

### Protocols

| Protocol | Transport, port | Pattern | Why this subsystem uses it |
|---|---|---|---|
| MQTT | TCP 1883 | Publish/subscribe through a broker (push) | Typical for environmental sensors |
| CoAP | UDP 5683 | Request/response on resources (poll) | Designed for constrained devices such as water monitors |
| Modbus TCP | TCP 5020 (the standard 502 needs administrator rights) | Client reads numbered registers (poll) | The usual interface of power meters |
| HTTP | TCP 8000 | REST `GET` returning JSON (poll) | Typical of gate and access systems |

## 5. Main architecture

### Overview
Virtual devices produce readings in their own protocol. One gateway per protocol collects
them (subscribe or poll), decodes each payload into the **canonical record**, and writes it
through **one shared writer** into SQLite. The dashboard reads the same database. Everything
runs as containers on one Docker network.

```mermaid
flowchart LR
    subgraph DEV["Virtual devices"]
        ENV["Environmental stations<br/>ENV-001..N"]
        WTR["Water stations<br/>WTR-001..N"]
        PWR["Power meters<br/>PWR-001..N"]
        GATE["Gate monitors<br/>GATE-001..N"]
    end
    BROKER(["Mosquitto broker<br/>tcp/1883"])
    subgraph GW["Protocol-translation gateways"]
        GMQTT["MQTT gateway<br/>subscribe"]
        GCOAP["CoAP gateway<br/>poll GET"]
        GMOD["Modbus gateway<br/>poll registers"]
        GHTTP["HTTP gateway<br/>poll GET"]
    end
    STORE["Shared writer<br/>common.Store.write"]
    DB[("SQLite<br/>readings + ingest_log")]
    DASH["Streamlit dashboard<br/>tcp/8501 (Semester 2)"]

    ENV -- "MQTT PUBLISH, JSON" --> BROKER --> GMQTT
    GCOAP -- "CoAP GET, udp/5683" --> WTR
    GMOD -- "Modbus TCP FC3, tcp/5020" --> PWR
    GHTTP -- "HTTP GET, tcp/8000" --> GATE
    GMQTT --> STORE
    GCOAP --> STORE
    GMOD --> STORE
    GHTTP --> STORE
    STORE --> DB -.-> DASH
```

Data path (synopsis): **Virtual subsystems -> Protocol gateways -> Canonical schema -> SQLite -> Streamlit dashboard**.

### Subsystems

| Subsystem | Device IDs | Protocol | Metrics (unit) | How its gateway collects |
|---|---|---|---|---|
| Housing environmental stations | `ENV-001`... | MQTT | temperature_c (C), humidity_pct (%), co2_ppm (ppm) | Subscribes to `saglemi/env/+/telemetry`; the broker forwards every publish |
| Water-tank and flow stations | `WTR-001`... | CoAP | level_pct (%), flow_lpm (L/min), pressure_kpa (kPa) | Sends `GET /water/<id>` to each station on a poll interval |
| Feeder and apartment power meters | `PWR-001`... | Modbus TCP | voltage_v (V), current_a (A), power_w (W), energy_wh (Wh) | Reads holding registers of each unit id (= meter number) on a poll interval; values are scaled integers, decoded with a register map |
| Estate gate and traffic monitors | `GATE-001`... | HTTP | vehicle_count (veh), queue_length (veh), barrier_open (0/1) | Polls `GET /readings`, one JSON response listing every gate |

Device IDs are zero-padded to three digits and **preserved exactly** from device to database.

### Canonical record (the data contract)
Every reading from every protocol becomes one row of the `readings` table:

| Field | Meaning |
|---|---|
| `device_id` | Original device ID, e.g. `PWR-003` |
| `subsystem` | `env`, `water`, `power` or `gate` |
| `protocol` | `mqtt`, `coap`, `modbus` or `http` |
| `gateway_id` | Which gateway stored it |
| `metric`, `value`, `unit` | What was measured, the number, its unit |
| `seq` | Per-device sequence number, used to detect duplicates and late arrivals |
| `device_ts` | When the device produced the reading (epoch seconds) |
| `gateway_rx_ts` | When the gateway received the raw payload |
| `gateway_tx_ts` | When the gateway committed the row |

- A **unique index on (device_id, metric, seq)** rejects duplicates; an **`ingest_log`**
  table records every message seen, with duplicate and out-of-order flags, so they can be counted.
- **Latency:** end-to-end = `gateway_tx_ts - device_ts` (the synopsis's "translation
  latency"); gateway processing = `gateway_tx_ts - gateway_rx_ts`.
- **One writer rule:** all gateways write through one shared function (`common.Store.write`);
  SQL for readings exists nowhere else. Changes to this contract need team agreement.

### Deployment
One Docker image is used for every Python service; Compose chooses which program each
container runs. Services: `mosquitto`, four device services (`dev-env`, `dev-water`,
`dev-power`, `dev-gate`), four gateway services (`gw-mqtt`, `gw-coap`, `gw-modbus`,
`gw-http`), and in Semester 2 `dashboard`. All share one network; the gateways and dashboard
share one database volume. Device counts, report intervals, poll intervals and fault
injection (`DUP_RATE`, `DELAY_RATE`, `DELAY_MAX`) are environment variables, so experiments
change settings, not code.

### How the subsystems interact
- **Push vs poll:** MQTT devices push through the broker; CoAP, Modbus and HTTP devices wait
  to be asked, so their latency includes the wait for the next poll.
- The subsystems never talk to each other; they meet only in the canonical record, which is
  what lets the dashboard compare them.
- **Semester 2, experiment 5d:** the per-protocol gateways (distributed) will be compared with
  one centralised gateway process running all four collectors, using the same decoders and writer.

### Requirements and literature review

Each subsystem's requirements, derived from the protocol standards and the IoT literature,
are in [docs/requirements-and-literature/](docs/requirements-and-literature/README.md):
[MQTT environmental stations](docs/requirements-and-literature/env-mqtt.md),
[CoAP water stations](docs/requirements-and-literature/water-coap.md),
[Modbus TCP power meters](docs/requirements-and-literature/power-modbus.md),
[HTTP gate monitors](docs/requirements-and-literature/gate-http.md) and
[gateways, storage and deployment](docs/requirements-and-literature/gateways-storage.md).

## 6. Risk register

Likelihood (L) and impact (I): High, Medium, Low.

| # | Risk | Type | L | I | Mitigation | Owner |
|---|---|---|---|---|---|---|
| R1 | A protocol library behaves differently inside Docker (e.g. aiocoap's IPv6 UDP transport cannot bind in a container network) | Technical | M | H | Week 1-4 spike runs every library **inside Docker** first; fall back to an IPv4 transport if needed | Wede |
| R2 | Library API changes (PyModbus 3.x and paho-mqtt 2.x changed their APIs; old tutorials no longer work) | Technical | H | M | Pin versions; follow the current official docs; decode tests catch regressions | Emmanuel, Kwame |
| R3 | Several gateway processes writing to one SQLite file lock each other or slow down | Technical | M | H | WAL mode, busy timeout, one short transaction per message, one shared writer, multi-writer test | Kwame |
| R4 | Duplicate detection gives false results (e.g. sequence numbers restart at 0 after a device restart, so new readings look like duplicates) | Technical | M | H | Sequence numbers start from the device's boot time; a restart test in `tests/` | Kwame |
| R5 | Modbus carries no device name, units or timestamp on the wire | Technical | H | M | Documented register map: unit id = meter, scaled values, sequence number and timestamp packed into registers | Emmanuel |
| R6 | Mosquitto 2 rejects remote connections by default; port 502 needs admin rights | Environment | H | L | Broker config with an explicit listener (isolated network only); Modbus on 5020 | Kwame, Emmanuel |
| R7 | Laptop differences (Windows line endings break shell scripts in Linux containers; Docker Desktop memory) | Environment | M | M | `.gitattributes` forces LF; same Python and Docker versions; Docker check on all laptops in Sprint 1 | Emmanuel |
| R8 | Wireshark does not decode Modbus on port 5020 | Technical | M | L | Set the Modbus/TCP port preference to 5020 | Wede |
| R9 | Shared core is late and blocks every gateway | Schedule | M | H | Agree the canonical record in W1-4; gateway owners write and test `decode()` against it before the writer is finished | Kwame |
| R10 | Semester 2 overlap (dashboard W1-8, experiments W5-12, report W9-16) squeezes the report | Schedule | M | H | Harness ready by S2 W6; results saved as CSV in one format; Semester 1 chapters drafted at the end of Semester 1 | All |
| R11 | A teammate unavailable (exams, illness) | Team | M | H | Every area has a named reviewer who knows it; small PRs; work visible on the board; reassign at check-in | Kwame |
| R12 | Scope creep (security, real hardware, extra protocols) | Schedule | M | M | Out-of-scope table; `scope-change` issues; supervisor approval for objective changes | Kwame |
| R13 | Results not representative (ideal Docker network, single machine, single clock) | Validity | H | M | State the synopsis limitations; repeat runs, report mean and spread; record machine specs | Emmanuel |
| R14 | Merge conflicts or broken `main` | Process | M | M | Branch per task, PR review, tests before merge, `main` protected | All |
| R15 | Laptop loss or data loss | Environment | L | H | Push branches to GitHub at least daily; nothing important only on one laptop | All |
| R16 | The lead's approval becomes a bottleneck | Process | M | M | Peer review before the lead's; approve within one working day; small PRs | Kwame |

## 7. Feasibility report

**Technical feasibility: high.** Every protocol has a mature, documented open-source Python
library (paho-mqtt, aiocoap, PyModbus, FastAPI/httpx), and SQLite, Docker and Wireshark are
standard tools. No hardware is needed, so nothing depends on suppliers. The hardest parts are
known in advance: Modbus register encoding (no metadata on the wire), CoAP networking inside
containers, and several writers on one SQLite file. Each has a mitigation (R1-R5) and is
tested early with a spike.

**Resource and tooling availability: high.** All software is free. The whole stack (about ten
small containers) runs on one student laptop; 8 GB of RAM is enough for Semester 1 and the
smaller scaling steps. GitHub, GitHub Projects and Docker Desktop are free for this use. Cost:
zero. Skills: the team knows Python; each member learns one or two protocol libraries, which
is why ownership is split by protocol.

**Timeline realism: realistic with buffer.** The synopsis timeline gives four weeks to
requirements and schema design, eight to the devices, eight to gateways and storage, and four
to Docker and Wireshark, overlapping. Semester 1 is 48 points over three people (16 each);
Semester 2 is 45. The last two weeks of each semester are integration, documentation and buffer.

**Potential bottlenecks and how they are handled**

| Bottleneck | Handling |
|---|---|
| Shared core (canonical record and writer) needed by every gateway | Contract agreed first (W1-4); decoders tested against the record before the writer exists |
| Docker integration needs all four subsystems | Each subsystem is runnable on its own first; integration is the planned S1 W13-16 activity |
| Experiment run time (repeated runs, up to 200 devices) | Scripted, unattended runs from the harness; runs can go overnight |
| Single-laptop CPU limits the scaling results | Record machine specs with every run; report the first bottleneck found as a result |
| Review queue (every PR needs the lead's approval) | Peer review first so the lead's check is quick; reviews within one working day (CONTRIBUTING.md) |

**Conclusion:** the project is feasible within two semesters with the planned team, tools and
schedule. The main risks are technical integration details that are well understood and
scheduled early.

## 8. Plan and timeline

### Synopsis timeline (four-week blocks)

| Activity | Owner(s) | S1 W1-4 | S1 W5-8 | S1 W9-12 | S1 W13-16 | S2 W1-4 | S2 W5-8 | S2 W9-12 | S2 W13-16 |
|---|---|---|---|---|---|---|---|---|---|
| Requirements and schema design | Kwame, all | X | | | | | | | |
| Virtual subsystem nodes | all (own protocols) | | X | X | | | | | |
| Gateways and SQLite storage | all (own protocols), Kwame (writer) | | | X | X | | | | |
| Docker Compose and Wireshark | Emmanuel, Wede | | | | X | | | | |
| Streamlit dashboard | Wede | | | | | X | X | | |
| Gateway experiments | Emmanuel, Wede, Kwame | | | | | | X | X | |
| Documentation and report | Kwame, all | | | | | | | X | X |

### Milestones (synopsis deliverables)

The synopsis was approved at the end of November 2026, so the Semester 1 plan is fitted into
the rest of the semester (Mon 30 Nov 2026 to the semester end on Sat 13 Feb 2027). The order
of activities, the objectives and the deliverables are exactly those of the synopsis; only
the week numbers are compressed. Semester 2 runs Mon 15 Mar to Fri 4 Jun 2027 (12 weeks), so
its sixteen synopsis weeks are compressed the same way.

| Milestone | Synopsis weeks | Due | Done when |
|---|---|---|---|
| M0 Planning | S1 W1-2 | Fri 4 Dec 2026 | This README, board, issues and roles agreed |
| D1 Virtual subsystems | S1 W5-12 | Fri 15 Jan 2027 | All four device types run and are configurable |
| D2 Gateways, schema, SQLite | S1 W9-16 | Fri 5 Feb 2027 | All four protocols stored through one writer; tests pass |
| D3 Docker Compose + Wireshark | S1 W13-16 | Fri 12 Feb 2027 | One-command stack; four captures, screenshots, overhead table |
| D4 Dashboard | S2 W1-8 | Fri 23 Apr 2027 | All four subsystems live in one view |
| D5 Experiment results (5a-5d) | S2 W5-12 | Fri 21 May 2027 | Each experiment repeated, mean and spread, plots |
| D6 Documentation and final report | S2 W9-16 | Fri 4 Jun 2027 | Report submitted, repository final |

### Sprints

| Sprint | Dates | Focus |
|---|---|---|
| 1 | 30 Nov - 13 Dec 2026 | Repo, board and onboarding (to 9 Dec); then pinned dependencies and the canonical schema |
| 2 | 14 - 27 Dec 2026 | Shared helpers and database writer; the four virtual devices |
| 3 | 28 Dec 2026 - 10 Jan 2027 | The four gateways and their decode tests; summary script |
| 4 | 11 - 24 Jan 2027 | Dockerfile and Compose; capture scripts; architecture document |
| 5 | 25 Jan - 7 Feb 2027 | Wireshark captures and screenshots; capture scripts and notes |
| 6 | 8 - 21 Feb 2027 | End-of-semester review and demo; report drafts |
| - | 22 Feb - 14 Mar 2027 | Semester break |
| 7 | 15 - 28 Mar 2027 | Literature reviews; dashboard app and Docker service |
| 8 | 29 Mar - 11 Apr 2027 | Dashboard views and health panel; experiment runner; centralised gateway |
| 9 | 12 - 25 Apr 2027 | Results analysis; experiment 5a (latency) |
| 10 | 26 Apr - 9 May 2027 | Experiments 5b (scaling) and 5c (consistency) |
| 11 | 10 - 23 May 2027 | Experiment 5d (centralised vs distributed) |
| 12 | 24 May - 4 Jun 2027 | Final report, submission and defence rehearsal |

Detailed tasks per semester: [Semester 1 checklist](semester-1/docs/TODO-CHECKLIST.md) ·
[Semester 2 checklist](semester-2/docs/TODO-CHECKLIST.md). Deliverables and evidence:
[Semester 1](semester-1/docs/DELIVERABLES-SEM1.md) · [Semester 2](semester-2/docs/DELIVERABLES-SEM2.md).

## 9. Project management

Work is tracked on a **GitHub Projects** board linked to this repository.

| Column | Meaning |
|---|---|
| **Backlog** | Agreed work not yet scheduled |
| **To Do** | Planned for the current sprint, with an assignee |
| **In Progress** | Someone is working on it (has a branch) |
| **Blocked** | Cannot move until something else happens; the card says what and who |
| **In Review** | Pull request open, waiting for review |
| **Done** | Pull request merged and the checklist item ticked |

- **One issue per task** from the semester checklists, each with an assignee (owner),
  milestone (D1-D6), labels (`semester-1`, `semester-2`, `mqtt`, `coap`, `modbus`, `http`,
  `core`, `docker`, `dashboard`, `experiment`, `docs`, `bug`, `scope-change`) and a sprint.
- **Two-week sprints:** planning on day 1, a short check-in twice a week (done / doing /
  blocked), review and retrospective on the last day.
- **Branches and reviews:** `main` is protected. Every change is a branch and a pull request,
  reviewed by the named peer reviewer and approved by the lead (code owner) before it merges.
  Only the lead can push to `main` directly. Full workflow: [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).

## 10. Repository layout

Folders exist from the start so everyone knows where their work goes; they fill up as tasks are merged.

```
README.md                this planning document
docker-compose.yml       (D3) the whole stack, kept at the root so `docker compose` works here
requirements.txt         (Sprint 1) pinned Python dependencies
src/                     shared code used by both semesters
  common.py              (D2) canonical record, shared writer, config, fault injection
  db/                    (D2) schema.sql
  devices/               (D1) mqtt_env.py, coap_water.py, modbus_power.py, http_gate.py
  gateways/              (D2) gw_mqtt.py, gw_coap.py, gw_modbus.py, gw_http.py; gw_central.py (S2)
tests/                   (D2) store tests and one decode test per gateway
scripts/                 (D2-D3) summary, capture and analysis helpers
docker/                  (D3) Dockerfile, Mosquitto broker config
docs/                    shared by both semesters
  PROJECT-OVERVIEW.md    the whole project in plain language
  CONTRIBUTING.md        how the team works
  team-setup.md          each member's tools check (first contribution)
  final-report-outline.md
semester-1/docs/         Semester 1 deliverables, task checklist, wireshark/ captures
semester-2/docs/         Semester 2 deliverables, task checklist
semester-2/dashboard/    (D4) Streamlit app
semester-2/experiments/  (D5) harness, analysis, results/
```

Shared code lives in `src/` and is never copied into a semester folder; Semester 2 code
imports it (`from common import Store`) with `src` on Python's import path.

## 11. Getting started

1. Get access: the lead adds you as a collaborator; accept the invitation.
2. Install: Git, Python 3.14, Docker Desktop, Wireshark.
3. Clone:
   ```powershell
   git clone https://github.com/<owner>/saglemi-smart-estate-hub.git
   ```
4. Read [docs/PROJECT-OVERVIEW.md](docs/PROJECT-OVERVIEW.md) and [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md).
5. Pick up your first issue from the board's **To Do** column and create a branch for it.

Run instructions (start the stack, run the tests, capture traffic) are added to this README
as those parts are built.

## 12. References

- Al-Fuqaha, A., Guizani, M., Mohammadi, M., Aledhari, M., & Ayyash, M. (2015). Internet of Things: A survey on enabling technologies, protocols, and applications. *IEEE Communications Surveys & Tutorials, 17*(4), 2347-2376. https://doi.org/10.1109/COMST.2015.2444095
- Aniagyei, R. (2026, August 20). *Government to commission first 700 Saglemi homes by March 2027 - President Mahama.* Information Services Department. https://www.isd.gov.gh/?p=20664
- Appiah, S. (2026, February 5). *Saglemi Housing Project to be completed soon - Gilbert Adjei.* Citi Newsroom. https://www.citinewsroom.com/2026/02/saglemi-housing-project-to-be-completed-soon-gilbert-adjei/
- Banks, A., Briggs, E., Borgendale, K., & Gupta, R. (Eds.). (2019). *MQTT version 5.0* (OASIS Standard). https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html
- Dizdarević, J., Carpio, F., Jukan, A., & Masip-Bruin, X. (2019). A survey of communication protocols for Internet of Things and related challenges of fog and cloud computing integration. *ACM Computing Surveys, 51*(6), Article 116. https://doi.org/10.1145/3292674
- Fielding, R., Nottingham, M., & Reschke, J. (Eds.). (2022). *HTTP semantics* (RFC 9110). IETF. https://doi.org/10.17487/RFC9110
- Light, R. A. (2017). Mosquitto: Server and client implementation of the MQTT protocol. *Journal of Open Source Software, 2*(13), Article 265. https://doi.org/10.21105/joss.00265
- Merkel, D. (2014). Docker: Lightweight Linux containers for consistent development and deployment. *Linux Journal, 2014*(239), Article 2.
- Modbus Organization. (2006). *MODBUS messaging on TCP/IP implementation guide V1.0b.* https://modbus.org/docs/Modbus_Messaging_Implementation_Guide_V1_0b.pdf
- Naik, N. (2017). Choice of effective messaging protocols for IoT systems: MQTT, CoAP, AMQP and HTTP. In *2017 IEEE International Systems Engineering Symposium (ISSE)* (pp. 1-7). IEEE. https://doi.org/10.1109/SysEng.2017.8088251
- Shelby, Z., Hartke, K., & Bormann, C. (2014). *The Constrained Application Protocol (CoAP)* (RFC 7252). IETF. https://doi.org/10.17487/RFC7252
- Yire, I. (2026, August 21). *Developer LMI Holdings commits to completing first 700 Saglemi housing units.* Ghana News Agency. https://gna.org.gh/2026/08/developer-lmi-holdings-commits-to-completing-first-700-saglemi-housing-units/
