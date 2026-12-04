# To-do checklist: Semester 1

Every task in Semester 1, grouped by the synopsis timeline, with its owner. Each task
becomes one GitHub issue on the project board; tick it here when its pull request is
merged (see [CONTRIBUTING.md](../../docs/CONTRIBUTING.md), Definition of done).
What Semester 1 must deliver: [DELIVERABLES-SEM1.md](DELIVERABLES-SEM1.md).
Semester 2 tasks: [../../semester-2/docs/TODO-CHECKLIST.md](../../semester-2/docs/TODO-CHECKLIST.md).

Owners: **K** = Kwame Adom Asuma-Perprem (lead), **W** = Wede Kelvin Sena, **E** = Emmanuel Amuzu.

---

### 1. Project setup (S1 W1-2) (K, everyone)
- [ ] K: Create the GitHub repository, add W and E as collaborators, protect `main`
- [ ] K: Create the GitHub Projects board (To do, In progress, Blocked, In review, Done), milestones and labels
- [ ] K: Turn every task in this file into an issue with owner, milestone and label
- [ ] All: Clone the repo; install Python 3.14, Docker Desktop and Wireshark; confirm `docker run hello-world` works
- [ ] All: Read the README, [PROJECT-OVERVIEW.md](../../docs/PROJECT-OVERVIEW.md) and [CONTRIBUTING.md](../../docs/CONTRIBUTING.md)

### 2. Requirements and schema design (S1 W1-4)
- [ ] K: Write `docs/schema.md`: canonical record fields, units per metric, device ID format, latency definitions, duplicate and out-of-order rules
- [ ] W, E: Review `docs/schema.md` for your protocols (can every one of your metrics and timestamps fit?) and approve the PR
- [ ] K: `src/db/schema.sql` (`readings` with the unique index, `ingest_log`)
- [ ] K: `requirements.txt` with pinned versions, `pytest.ini`
- [ ] Each owner, short spike: run your protocol library's "hello world" (W: aiocoap server and client **inside Docker**; E: PyModbus server and client; K: paho-mqtt against Mosquitto; W: FastAPI + httpx). Write down any surprises in the issue.

### 3. Shared core (S1 W3-10) (K)
- [ ] `src/common.py`: environment-variable helpers, metric and unit table, device IDs
- [ ] `Record` (the canonical record) and `Store.write` (the ONE writer): WAL mode, one short transaction per message, duplicates rejected by the unique index, out-of-order flagged, every message logged in `ingest_log`
- [ ] Device sequence numbers that survive restarts (no false duplicates after a restart)
- [ ] Fault injection helper (`DUP_RATE`, `DELAY_RATE`, `DELAY_MAX`)
- [ ] `tests/test_store.py`: duplicates, out-of-order, device IDs preserved, several writers at once
- [ ] `scripts/summary.py`: rows, devices and latency per protocol

### 4. Virtual subsystem nodes (S1 W5-12)
- [ ] K: MQTT environmental stations `src/devices/mqtt_env.py` + `docker/mosquitto/mosquitto.conf`
- [ ] W: CoAP water stations `src/devices/coap_water.py`
- [ ] E: Modbus TCP power meters `src/devices/modbus_power.py` + the register map (documented in the file)
- [ ] W: HTTP gate monitors `src/devices/http_gate.py`
- [ ] Each device owner: device counts and intervals from environment variables; uses the fault injection helper

### 5. Gateways and SQLite storage (S1 W9-16)
- [ ] K: `src/gateways/gw_mqtt.py` (subscribe `saglemi/env/+/telemetry`) + decode test
- [ ] W: `src/gateways/gw_coap.py` (poll `GET /water/<id>`) + decode test
- [ ] E: `src/gateways/gw_modbus.py` (poll holding registers, unit id = device) + decode test
- [ ] W: `src/gateways/gw_http.py` (poll `GET /readings`) + decode test
- [ ] Each gateway owner: writes only through `common.Store.write`; device IDs preserved exactly

### 6. Docker Compose and Wireshark (S1 W13-16)
- [ ] E: `docker/Dockerfile` (one image for all Python services) and `docker-compose.yml` (broker, 4 devices, 4 gateways, shared volume, network, health checks)
- [ ] E: Clean start check on all three laptops: `docker compose up --build`, every protocol in the summary
- [ ] E: Scaling check (e.g. `ENV_DEVICES=50`): all devices stored, no false duplicates
- [ ] E, K: Fault-injection run: seen = stored + rejected duplicates for every protocol
- [ ] W: Capture scripts (`scripts/capture.sh`, `scripts/capture.ps1`) that capture inside the Docker network
- [ ] K: `mqtt.pcap` + annotated `mqtt.png` (PUBLISH, QoS 1, topic, payload)
- [ ] W: `coap.pcap` + annotated `coap.png` (GET, 2.05 Content, CON/ACK, token)
- [ ] E: `modbus.pcap` + annotated `modbus.png` (MBAP header, unit id, function 3, registers)
- [ ] W: `http.pcap` + annotated `http.png` (`GET /readings`, `200 OK` JSON)
- [ ] W: `semester-1/docs/wireshark/README.md` (filters, what to look at) and `message-overhead.md` (bytes on the wire per reading)
- [ ] E: `docs/architecture.md` (data path and Docker services diagrams, ports) and the run guide section of the README

### 7. End of Semester 1: present Deliverables 1-3
- [ ] K: Update [DELIVERABLES-SEM1.md](DELIVERABLES-SEM1.md) with the evidence and send the supervisor a progress update
- [ ] All: Demo rehearsal: `docker compose up --build -d`, summary, one capture open in Wireshark
- [ ] Each owner: draft the report sections on your parts ([final-report-outline.md](../../docs/final-report-outline.md), chapters 3-5)

### 8. Study list (each owner explains their own part at the defence)
- [ ] K: MQTT publish/subscribe, brokers, topics, QoS 0/1/2 and why QoS 1 can deliver duplicates; SQLite WAL and the unique index
- [ ] W: CoAP vs HTTP (UDP, small binary messages, confirmable messages, tokens); HTTP polling; reading a capture in Wireshark
- [ ] E: Modbus TCP registers, unit id, scaled values (2314 means 231.4 V), 32-bit values over two registers; Docker Compose services, networks, volumes
- [ ] All: why messages arrive late or twice, and how a sequence number plus a unique index handles it
