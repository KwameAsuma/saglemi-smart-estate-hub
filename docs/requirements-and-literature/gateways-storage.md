# Gateways, canonical schema, storage and deployment (GW, SYS)

Owner: Kwame (sections on Docker deployment: Emmanuel). Reference numbers [n] are listed in
[README.md](README.md#5-references).

This file covers what every subsystem passes through: the protocol gateways, the canonical
record, the shared SQLite store, the Docker deployment and the read-only dashboard.

## 1. Domain: what an IoT gateway and store must do
An estate's devices speak different protocols because each suits different equipment and
networks [3], [5]. Something must bring their data together in one form, in one place, so it
can be viewed, compared and analysed. In the literature that job belongs to the **IoT gateway**:
it sits between the devices and the rest of the system, converts each protocol and data format
into one model and manages the devices behind it [7]. Placing it at the **edge**, close to the
devices, cuts latency and network traffic compared with sending raw data to a distant server [6].

## 2. Patterns and standards that shape the design
- **Protocol translation into one canonical model** [5], [7]: every reading becomes the same
  record whatever protocol carried it.
- **At-least-once delivery plus idempotent storage**: protocols that re-send (MQTT QoS 1 [9,
  §4.3.2], CoAP CON [12, §4.5]) and polling that reads the same state twice both produce
  repeats; storing a reading under a unique key makes a repeat harmless.
- **Write-ahead logging (WAL)** in SQLite [23]: readers do not block writers and a writer does
  not block readers, but there is only **one writer at a time**; with `synchronous=NORMAL` a
  WAL database stays consistent after a crash, though the last transactions before a power
  loss may be lost.
- **Container health checks and restart policies** [29] so a failed service is restarted and
  services start only when the ones they depend on actually work.
- **Quality model** [2]: the non-functional requirements below are grouped by ISO/IEC 25010
  characteristics (reliability, performance efficiency, compatibility, security, maintainability).

## 3. Literature findings
- Gateways that unify heterogeneous protocols are the standard answer to IoT interoperability;
  surveys list protocol translation, data normalisation and local buffering as their core
  functions [5], [7].
- Edge processing near the data source reduces response time and bandwidth and keeps working
  when the wider network is slow [6].
- A **centralised** gateway (one process for every protocol) is simpler to deploy and manage;
  a **distributed** design (one gateway per protocol or area) limits the effect of one failure
  and spreads the load [5], [6]. The project measures this trade-off in experiment 5d.
- Smart-building management systems need a single integrated view of energy, water,
  environment and access [8], which is what the canonical record and the dashboard provide.

## 4. Functional requirements

| ID | Requirement | Rationale / source | Verification |
|---|---|---|---|
| GW-FR-01 | Every reading shall be stored as one canonical record: `device_id`, `subsystem`, `protocol`, `gateway_id`, `metric`, `value`, `unit`, `seq`, `device_ts`, `gateway_rx_ts`, `gateway_tx_ts` (table `readings`, `docs/schema.md`). | One model for all protocols [7] | `src/db/schema.sql`, `tests/test_store.py` |
| GW-FR-02 | All gateways shall write through one shared function, `common.Store.write`; no other code writes readings. | One place for the duplicate and ordering rules | Code review; `tests/test_store.py` |
| GW-FR-03 | One protocol message (an MQTT publish, a CoAP response, a Modbus read, an HTTP response) shall be stored in one short transaction. | Atomic writes; short transactions for WAL [23] | `src/common.py::Store.write` |
| GW-FR-04 | Every message seen shall be logged in `ingest_log` with flags `duplicate` and `out_of_order`, including the ones the store rejects. | Counting what the unique index drops (experiment 5c) | `test_store.py::test_duplicate_is_rejected`, `test_out_of_order_is_flagged` |
| GW-FR-05 | Each record shall carry three timestamps: when the device produced it, when the gateway received it, and when the gateway committed it. | Latency definitions: translation = tx - rx, end-to-end = tx - device | `test_store.py::test_timestamps_and_latency_fields` |
| GW-FR-06 | A centralised gateway shall run all four collectors in one process, reusing the same collection loops and decode functions, selectable with the Compose profile `central`. | Synopsis objective 5 (centralised vs distributed) | `tests/test_central.py::test_central_gateway_reuses_the_four_collectors` |

## 5. Non-functional requirements

| ID | Quality | Requirement | Rationale / source | Verification |
|---|---|---|---|---|
| GW-NFR-01 | Reliability | A message shall be stored completely or not at all (one transaction), and the database shall survive a crash without corruption. | WAL atomic commit [23] | `test_store.py::test_wal_mode_enabled` |
| GW-NFR-02 | Latency | Gateway processing (commit time minus receive time) shall be small next to network and polling delays. Proposed target: 95 % of messages under 100 ms. | Edge processing [6] | Experiment 5a (gateway latency per protocol) |
| GW-NFR-03 | Fault tolerance | In the distributed design a failed gateway shall not stop the others; every gateway shall reconnect to its devices by itself, and Docker shall restart a stopped service. | Failure isolation [5], [6]; restart policies [29] | Experiment 5d (outage, distributed vs centralised); `restart: unless-stopped` in `docker-compose.yml` |
| GW-NFR-04 | Data consistency | A reading delivered more than once shall be stored once: unique index on (`device_id`, `metric`, `seq`) with `INSERT OR IGNORE`, the duplicate counted in `ingest_log`. | Idempotent storage of at-least-once delivery [9, §4.3.2], [12, §4.5] | `test_store.py::test_duplicate_is_rejected`, `test_late_duplicate_is_duplicate_not_out_of_order`; experiment 5c |
| GW-NFR-05 | Data consistency | A reading that arrives after a newer one from the same device shall be stored (not dropped) and flagged out of order; a restarted device shall not be mistaken for duplicates. | Mixed report rates and delays (synopsis) | `test_store.py::test_out_of_order_is_flagged`, `test_mqtt_env.py::test_restarted_device_is_not_treated_as_duplicate` |
| GW-NFR-06 | Scalability | Several gateway processes shall write to the one database file at the same time without errors: WAL, a 30 s busy time-out and short transactions. | One writer at a time in WAL [23] | `test_store.py::test_concurrent_writers_from_threads`, `test_two_store_instances_share_one_file`; experiment 5b |
| GW-NFR-07 | Error handling | A message with an unknown metric, a missing field or a mismatched device ID shall be rejected before it reaches the database, logged, and shall not stop the gateway. | Fail loudly rather than store bad data | `test_store.py::test_records_from_json_rejects_unknown_metric`; the `..._rejects_...` decode tests |
| GW-NFR-08 | Performance vs durability | The store shall use `synchronous=NORMAL`: each commit avoids a disk flush (about 1 ms each on the Docker volume), accepting that the last commits before a power loss may be lost. | Documented WAL trade-off [23]; telemetry is re-sent every few seconds | `src/common.py::Store.__init__` |
| SYS-NFR-01 | Portability / maintainability (Docker: Emmanuel) | The whole system shall start with one command, `docker compose up --build`, on Windows, macOS and Linux, using one Dockerfile for every Python service and pinned dependency versions. | Compose [29] | Clean start on each teammate's laptop |
| SYS-NFR-02 | Security | Services shall talk on a private Docker network; the dashboard shall open the database read-only; no secrets shall be stored in the repository. Published ports are for local development only. | NISTIR 8259A [21]; OWASP IoT I2, I3 [22] | `semester-2/dashboard/data.py` (`mode=ro`); `docker-compose.yml` networks; repository review |
| SYS-NFR-03 | Observability (Docker: Emmanuel) | Every device service and the broker shall have a health check, gateways shall start only after their devices are healthy, and every service shall log what it rejects. | Compose health checks and `depends_on` conditions [29] | `docker compose ps` shows "healthy"; `docker-compose.yml` |

## 6. Design implications (how the implementation meets them)
- **One writer function** (`Store.write`) holds every rule about duplicates, ordering and
  timestamps, so the four gateways cannot disagree.
- **Duplicate detection in the database** (unique index), not in gateway memory: it still works
  after a gateway restart and across the centralised and distributed designs.
- **`ingest_log` keeps what `readings` rejects**, so experiment 5c can compare injected faults
  with detected ones.
- **SQLite in WAL mode** rather than a database server: one file on a shared Docker volume is
  enough for this load and keeps the stack simple; experiment 5b shows where it stops scaling.
- **`gateway_tx_ts` is taken just before the commit**, after all database work, so translation
  latency includes the cost of storing.
- **Distributed by default, centralised as a profile**: the comparison changes only the
  architecture, because both run the same collection loops and decode functions.

## 7. Verification summary
| Evidence | Shows |
|---|---|
| `tests/test_store.py`, `tests/test_mqtt_env.py` | Duplicates, out of order, restarts, timestamps, concurrent writers, WAL (GW-FR-01..05, NFR-01, 04..08) |
| `tests/test_central.py` | Centralised gateway reuses the four collectors (GW-FR-06) |
| `docker compose ps`, `scripts/summary.py` | Health checks, all four protocols in one table (SYS-NFR-01, 03) |
| Experiments 5a-5d | Gateway latency, scaling, consistency, distributed vs centralised (GW-NFR-02, 03, 04, 06) |

## 8. To read (owner)
- [7] and [6] (gateway and edge computing); [5] the interoperability and gateway sections.
- [23] the WAL page and the `synchronous` pragma.
- [2] the list of quality characteristics; [1] the section on characteristics of good requirements.
- Docker part (Emmanuel): [29] health checks, `depends_on` conditions, restart policies, volumes.
