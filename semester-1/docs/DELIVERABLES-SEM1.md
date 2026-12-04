# Semester 1 deliverables

Source: the approved project synopsis. Its **Expected Deliverables** (section 7) follow
its objectives, and "Objectives 1 to 3 fall in the first semester". So at the end of
Semester 1 the project delivers the first three. Deliverables 4-6 are Semester 2:
[DELIVERABLES-SEM2.md](../../semester-2/docs/DELIVERABLES-SEM2.md).

The tasks behind each deliverable, with owners: [TODO-CHECKLIST.md](TODO-CHECKLIST.md).
Roles and workload: [README, Team members and roles](../../README.md#3-team-members-and-roles).

## Status

- [ ] **1. Virtual Saglemi estate subsystems for MQTT, CoAP, Modbus TCP and HTTP** (Objective 1)
- [ ] **2. Python 3 protocol gateways with a documented canonical schema and SQLite database** (Objective 2)
- [ ] **3. A Docker Compose deployment with Wireshark captures of cross-protocol traffic** (Objective 3)

Tick a deliverable only when every item under it is merged into `main` and its evidence exists.

## Deliverable 1: Virtual Saglemi estate subsystems (Objective 1)

| Item | Owner | Done when |
|---|---|---|
| Housing environmental stations `ENV-001...` publish over **MQTT** through Eclipse Mosquitto | Kwame | `src/devices/mqtt_env.py` publishes temperature, humidity and CO2 for every station |
| Water-tank and flow stations `WTR-001...` expose **CoAP** resources with aiocoap | Wede | `src/devices/coap_water.py` answers `GET /water/<id>` with level, flow and pressure |
| Feeder and apartment power meters `PWR-001...` hold readings in **Modbus TCP** registers with PyModbus | Emmanuel | `src/devices/modbus_power.py` serves voltage, current, power and energy in holding registers (unit id = meter) |
| Estate gate and traffic monitors `GATE-001...` serve readings over **HTTP** with FastAPI | Wede | `src/devices/http_gate.py` serves `GET /readings` with vehicle count, queue length and barrier state |
| Device counts and report rates set by environment variables | each device owner | Changing `ENV_DEVICES` etc. needs no code change |
| Fault injection (duplicates, delays), off by default, for the Semester 2 consistency experiment | Kwame (shared helper), each device owner (uses it) | `DUP_RATE`, `DELAY_RATE`, `DELAY_MAX` work on every device |

**Evidence to produce:** every device service running in Docker; every device ID present in the database.

## Deliverable 2: Protocol gateways, documented canonical schema, SQLite database (Objective 2)

| Item | Owner | Done when |
|---|---|---|
| Canonical schema agreed and documented | Kwame (all agree) | `docs/schema.md` and `src/db/schema.sql` merged; team signed off in an issue |
| One shared writer for all gateways, duplicate rejection, out-of-order flagging | Kwame | `common.Store.write` with store tests passing |
| MQTT gateway (subscribe) | Kwame | `src/gateways/gw_mqtt.py` + decode test |
| CoAP gateway (poll) | Wede | `src/gateways/gw_coap.py` + decode test |
| Modbus TCP gateway (poll registers) | Emmanuel | `src/gateways/gw_modbus.py` + decode test |
| HTTP gateway (poll) | Wede | `src/gateways/gw_http.py` + decode test |
| Device IDs preserved exactly end to end | every gateway owner | Decode tests assert the ID |

**Evidence to produce:** `python -m pytest -v` output; a per-protocol summary (rows, devices,
latency, duplicates, out-of-order) from the running stack.

## Deliverable 3: Docker Compose deployment with Wireshark captures (Objective 3)

| Item | Owner | Done when |
|---|---|---|
| One Dockerfile for all Python services; `docker-compose.yml` with broker, 4 devices, 4 gateways, shared database volume, network, health checks | Emmanuel | `docker compose up --build` works from a clean start on every teammate's laptop |
| Scaling by environment variable checked (e.g. 50 environmental stations) | Emmanuel | All devices stored, no false duplicates |
| Fault-injection run checked (duplicates rejected, late arrivals flagged) | Emmanuel with Kwame | Seen = stored + rejected for every protocol |
| Capture tooling (capture inside the Docker network) | Wede | `scripts/capture.*` save a `.pcap` per protocol |
| Captures of cross-protocol traffic | each protocol owner | `semester-1/docs/wireshark/{mqtt,coap,modbus,http}.pcap` |
| Annotated screenshot per protocol | each protocol owner | `semester-1/docs/wireshark/{mqtt,coap,modbus,http}.png` |
| Message overhead per protocol (bytes on the wire per reading) | Wede | `semester-1/docs/wireshark/message-overhead.md` |
| Architecture document and run guide | Emmanuel | `docs/architecture.md` (diagrams, services, ports) and run instructions in the README |

## Timeline (synopsis, Semester 1)

| Activity | S1 W1-4 | S1 W5-8 | S1 W9-12 | S1 W13-16 |
|---|---|---|---|---|
| Requirements and schema design | X | | | |
| Virtual subsystem nodes | | X | X | |
| Gateways and SQLite storage | | | X | X |
| Docker Compose and Wireshark | | | | X |
