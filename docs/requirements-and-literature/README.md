# Requirements Engineering and Literature Review

Phase 2 of the course assignment (Semester 1, due January 2027). For every subsystem in the
architecture this folder records what the literature says about how such a subsystem should be
designed and operated, the functional and non-functional requirements derived from it, and what
each requirement means for our implementation.

## Contents

| File | Covers | Owner |
|---|---|---|
| [README.md](README.md) | Method, system context, requirement index, traceability, references | Kwame |
| [env-mqtt.md](env-mqtt.md) | Housing environmental stations over MQTT | Kwame |
| [water-coap.md](water-coap.md) | Water-tank and flow stations over CoAP | Wede |
| [power-modbus.md](power-modbus.md) | Feeder and apartment power meters over Modbus TCP | Emmanuel |
| [gate-http.md](gate-http.md) | Estate gate and traffic monitors over HTTP | Wede |
| [gateways-storage.md](gateways-storage.md) | Gateways, canonical schema, SQLite store, deployment, dashboard | Kwame (Docker part: Emmanuel) |

## 1. Method

### 1.1 Sources, in order of weight
1. **Standards and specifications**: the protocol standards themselves (OASIS MQTT, IETF RFCs
   for CoAP, HTTP and JSON, the Modbus Organization specifications), requirements and quality
   standards (ISO/IEC/IEEE 29148, ISO/IEC 25010), the electrical supply standard (IEC 60038).
2. **Peer-reviewed literature**: surveys and comparisons of IoT protocols, IoT gateways, edge
   computing and smart buildings.
3. **Official documentation** of the tools we use (Mosquitto, paho-mqtt, aiocoap, PyModbus,
   FastAPI, HTTPX, SQLite, Docker Compose, Streamlit).
4. **Established patterns**: publish/subscribe, polling, idempotent writes, write-ahead logging.

A claim is only cited to a source that makes it. A figure we could not pin to a source is
marked **(to confirm)** and must be sourced by the file's owner before submission.

### 1.2 How requirements are written
Following ISO/IEC/IEEE 29148 [1], each requirement is one testable "shall" statement with:

| Field | Meaning |
|---|---|
| ID | `<SUBSYSTEM>-FR-nn` (functional) or `<SUBSYSTEM>-NFR-nn` (non-functional). Subsystems: ENV, WTR, PWR, GATE, GW (gateways and storage), SYS (whole system) |
| Requirement | What the system shall do (or how well) |
| Rationale / source | Why, with the reference number from section 5 |
| Verification | How we show it is met: a test in `tests/`, a Wireshark capture, a Docker check, or a Semester 2 experiment (5a latency, 5b scaling, 5c consistency, 5d centralised vs distributed) |

Non-functional requirements are grouped by the qualities the brief asks for, named as in the
ISO/IEC 25010 quality model [2]: **reliability, latency (performance efficiency), fault
tolerance, data consistency, scalability, security and error handling**.

### 1.3 Scope reminder
Everything is software. The devices are Python programs that behave like the real equipment
over the real protocols; there is no hardware. Requirements therefore describe the behaviour
of the virtual devices, the gateways and the store, and state plainly where a real deployment
would need more (mostly security).

## 2. System context

```
Virtual devices                    Gateways (one per protocol)      Store                 Users
ENV-001.. --MQTT publish--> Mosquitto --> gw-mqtt   --\
WTR-001.. <--CoAP GET (poll)-------------- gw-coap   ---\
PWR-001.. <--Modbus TCP read (poll)------- gw-modbus ----> Store.write -> SQLite (WAL) -> dashboard
GATE-001. <--HTTP GET /readings (poll)---- gw-http   ---/   one canonical record per reading
```

The literature motivates this shape: IoT systems mix protocols because no single protocol
suits every device and network [3], [5]; a gateway near the devices that converts each
protocol into one data model is the established way to integrate them [6], [7]; building
management systems combine environmental, water, energy and access data in one view [8].

## 3. Requirement index

| Subsystem | Functional | Non-functional | File |
|---|---|---|---|
| ENV (MQTT) | ENV-FR-01..05 | ENV-NFR-01..07 | [env-mqtt.md](env-mqtt.md) |
| WTR (CoAP) | WTR-FR-01..05 | WTR-NFR-01..07 | [water-coap.md](water-coap.md) |
| PWR (Modbus TCP) | PWR-FR-01..05 | PWR-NFR-01..07 | [power-modbus.md](power-modbus.md) |
| GATE (HTTP) | GATE-FR-01..05 | GATE-NFR-01..07 | [gate-http.md](gate-http.md) |
| GW (gateways, store) and SYS | GW-FR-01..06, SYS-FR-01..03 | GW-NFR-01..08, SYS-NFR-01..03 | [gateways-storage.md](gateways-storage.md) |

### Requirements shared by every subsystem
These come from the project synopsis and apply to all four device types; each subsystem
file refines them.

| ID | Requirement | Verification |
|---|---|---|
| SYS-FR-01 | Every device shall have an ID `<PREFIX>-nnn` (ENV, WTR, PWR, GATE; three digits), preserved exactly from device to database. | `tests/test_store.py::test_device_id_format`, `test_device_id_preserved_exactly` |
| SYS-FR-02 | The number of devices and their report interval shall be set by environment variables, with no code change. | `docker-compose.yml`; experiment 5b |
| SYS-FR-03 | Every device shall be able to inject duplicate and delayed messages (`DUP_RATE`, `DELAY_RATE`, `DELAY_MAX`), off by default. | `tests/test_store.py::test_fault_delays`; experiment 5c |

## 4. Traceability: requirement -> design -> evidence

| Quality | Main requirements | Where in the design | Evidence |
|---|---|---|---|
| Reliability | ENV-NFR-01, WTR-NFR-01, PWR-NFR-01, GATE-NFR-01, GW-NFR-01 | MQTT QoS 1, CoAP confirmable messages, TCP for Modbus and HTTP, one transaction per message | Decode tests, `test_store.py`, experiment 5c |
| Latency | *-NFR-02, GW-NFR-02 | Three timestamps per reading (`device_ts`, `gateway_rx_ts`, `gateway_tx_ts`) | Experiment 5a |
| Fault tolerance | *-NFR-03, GW-NFR-03 | Reconnect loops in every gateway, Docker `restart: unless-stopped`, health checks | Docker checks, experiment 5d |
| Data consistency | *-NFR-04, GW-NFR-04/05 | Per-device `seq`, unique index `(device_id, metric, seq)`, `ingest_log` flags | `test_store.py`, experiment 5c |
| Scalability | *-NFR-05, GW-NFR-06 | Device counts by environment variable, WAL for several writers | Experiment 5b |
| Security | *-NFR-06, SYS-NFR-02 | Isolated Docker network, read-only dashboard; real-deployment gaps stated | Architecture review |
| Error handling | *-NFR-07, GW-NFR-07 | Decode functions reject malformed or mismatched messages; the gateway logs them and keeps running | Decode tests (`..._rejects_...`) |

## 5. References

Numbers are shared by every file in this folder. Every entry was checked to exist on
2026-12-04 (DOIs on Crossref, RFCs on rfc-editor.org). Each owner must still read the
parts they cite.

**Requirements and quality**
- [1] ISO/IEC/IEEE 29148:2018, *Systems and software engineering: Life cycle processes,
  Requirements engineering*. ISO, 2018.
- [2] ISO/IEC 25010:2023, *Systems and software engineering: Systems and software Quality
  Requirements and Evaluation (SQuaRE), Product quality model*. ISO, 2023.

**IoT protocols, gateways, smart buildings (peer-reviewed)**
- [3] A. Al-Fuqaha, M. Guizani, M. Mohammadi, M. Aledhari and M. Ayyash, "Internet of Things:
  A survey on enabling technologies, protocols, and applications," *IEEE Communications
  Surveys & Tutorials*, vol. 17, no. 4, pp. 2347-2376, 2015. doi:10.1109/COMST.2015.2444095
- [4] N. Naik, "Choice of effective messaging protocols for IoT systems: MQTT, CoAP, AMQP and
  HTTP," in *Proc. IEEE Int. Systems Engineering Symposium (ISSE)*, 2017.
  doi:10.1109/SysEng.2017.8088251
- [5] J. Dizdarević, F. Carpio, A. Jukan and X. Masip-Bruin, "A survey of communication
  protocols for Internet of Things and related challenges of fog and cloud computing
  integration," *ACM Computing Surveys*, vol. 51, no. 6, art. 116, 2019. doi:10.1145/3292674
- [6] W. Shi, J. Cao, Q. Zhang, Y. Li and L. Xu, "Edge computing: Vision and challenges,"
  *IEEE Internet of Things Journal*, vol. 3, no. 5, pp. 637-646, 2016.
  doi:10.1109/JIOT.2016.2579198
- [7] Q. Zhu, R. Wang, Q. Chen, Y. Liu and W. Qin, "IOT gateway: Bridging wireless sensor
  networks into Internet of Things," in *Proc. IEEE/IFIP Int. Conf. Embedded and Ubiquitous
  Computing (EUC)*, 2010. doi:10.1109/EUC.2010.58
- [8] D. Minoli, K. Sohraby and B. Occhiogrosso, "IoT considerations, requirements, and
  architectures for smart buildings: Energy optimization and next-generation building
  management systems," *IEEE Internet of Things Journal*, vol. 4, no. 1, pp. 269-283, 2017.
  doi:10.1109/JIOT.2017.2647881

**MQTT**
- [9] OASIS, *MQTT Version 3.1.1*, OASIS Standard, A. Banks and R. Gupta, Eds., 2014.
- [10] OASIS, *MQTT Version 5.0*, OASIS Standard, A. Banks, E. Briggs, K. Borgendale and
  R. Gupta, Eds., 2019.
- [11] R. A. Light, "Mosquitto: server and client implementation of the MQTT protocol,"
  *Journal of Open Source Software*, vol. 2, no. 13, p. 265, 2017. doi:10.21105/joss.00265

**CoAP**
- [12] Z. Shelby, K. Hartke and C. Bormann, *The Constrained Application Protocol (CoAP)*,
  RFC 7252, IETF, June 2014.
- [13] K. Hartke, *Observing Resources in the Constrained Application Protocol (CoAP)*,
  RFC 7641, IETF, September 2015.

**Modbus**
- [14] Modbus Organization, *MODBUS Application Protocol Specification V1.1b3*, 2012.
- [15] Modbus Organization, *MODBUS Messaging on TCP/IP Implementation Guide V1.0b*, 2006.
- [16] Modbus Organization, *MODBUS/TCP Security Protocol Specification*, 2018.

**HTTP and JSON**
- [17] R. Fielding, M. Nottingham and J. Reschke, Eds., *HTTP Semantics*, RFC 9110 (STD 97),
  IETF, June 2022.
- [18] T. Bray, Ed., *The JavaScript Object Notation (JSON) Data Interchange Format*, RFC 8259
  (STD 90), IETF, December 2017.
- [19] S. Loreto, P. Saint-Andre, S. Salsano and G. Wilkins, *Known Issues and Best Practices
  for the Use of Long Polling and Streaming in Bidirectional HTTP*, RFC 6202, IETF, April 2011.

**Power, security, storage**
- [20] IEC 60038:2009, *IEC standard voltages*. IEC, 2009.
- [21] M. Fagan, K. N. Megas, K. Scarfone and M. Smith, *IoT Device Cybersecurity Capability
  Core Baseline*, NISTIR 8259A, NIST, May 2020.
- [22] OWASP Foundation, *OWASP Internet of Things Top 10*, 2018.
- [23] SQLite, "Write-Ahead Logging," https://www.sqlite.org/wal.html, and "PRAGMA
  synchronous," https://www.sqlite.org/pragma.html#pragma_synchronous.

**Tool documentation**
- [24] Eclipse Mosquitto, *mosquitto.conf* manual (version 2.x: listeners and
  `allow_anonymous`), https://mosquitto.org/man/mosquitto-conf-5.html
- [25] Eclipse Paho MQTT Python client, https://eclipse.dev/paho/files/paho.mqtt.python/html/
- [26] aiocoap documentation, https://aiocoap.readthedocs.io/
- [27] PyModbus documentation, https://pymodbus.readthedocs.io/
- [28] FastAPI documentation, https://fastapi.tiangolo.com/ and HTTPX documentation,
  https://www.python-httpx.org/
- [29] Docker Compose documentation (health checks, restart policies, volumes),
  https://docs.docker.com/compose/

**Indoor air quality**
- [30] Department for Education, *Building Bulletin 101: Guidelines on ventilation, thermal
  comfort and indoor air quality in schools*, Version 1, August 2018, section 2.4 and Annex A.
  https://www.gov.uk/government/publications/building-bulletin-101-ventilation-for-school-buildings
