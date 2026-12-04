# Project overview: what this project is, how it works, and why

**Saglemi Housing Project Virtual Smart-Estate Utility & Infrastructure Hub**
Final year project (COE 497), Department of Computer Engineering, KNUST.
Team: Kwame Adom Asuma-Perprem (lead), Wede Kelvin Sena, Emmanuel Amuzu.
Supervisor: Dr. Griffith Selorm Klogo.

This document explains the whole project for any reader. Sections 1-6 need no technical
background. Sections 7 onwards add the technical reasoning; plain-language summaries are
kept at the start of each part. For the plan itself (team roles, tools, architecture,
risks, feasibility and timeline), see the [README](../README.md).

---

## 1. The project in one paragraph

A modern housing estate runs on many separate systems: weather and air sensors, water
tanks, electricity meters, and the security gate. Each comes from different equipment
that "speaks" a different technical language (a **protocol**), so their information sits
in separate places and cannot easily be seen together. This project builds, entirely in
software, a **virtual** version of the Saglemi estate's devices and a set of
**translators** (called **gateways**) that convert all four languages into one common
format and store everything in **one database**. In the second semester, a single
**dashboard** will show the whole estate in one view, and **experiments** will measure how
fast, how scalable and how reliable the translation is.

## 2. Background: why Saglemi

The Saglemi Housing Project in the Greater Accra Region was launched in 2012 as a
5,000-unit affordable housing estate. Construction stalled, and the project has now been
revived with a private developer committed to delivering the first 700 units by
March 2027 and 1,500 units by December 2027.

An estate of that size is effectively a small town. It depends on water distribution,
power metering, and gate and traffic control. Because the estate is **still being built**,
this is the right moment to work out how its utility systems could be monitored together,
before any equipment is installed.

## 3. The problem, in plain words

Think of four people who each speak a different language and must report to one manager:

| Estate system | What it reports | The "language" it speaks |
|---|---|---|
| Environmental stations in the housing blocks | Temperature, humidity, CO2 (air quality) | **MQTT** |
| Water tanks and flow stations | Tank level, water flow, pressure | **CoAP** |
| Feeder and apartment power meters | Voltage, current, power, energy used | **Modbus TCP** |
| Estate gate and traffic monitors | Vehicles arriving, queue length, barrier open or closed | **HTTP** |

These four languages are not invented for the project. They are what such equipment
really uses (see section 9). Without a translator:

- operators have to watch four separate tools;
- readings cannot be compared or combined (e.g. "did a power drop affect the water pumps?");
- each system labels devices and records time differently;
- when messages arrive late, out of order, or twice, a combined picture becomes wrong.

There is also little **measured evidence** on how much delay and cost protocol
translation adds, or on whether one central translator or one translator per system is
the better design. This project addresses both gaps.

## 4. The solution, in plain words

1. **Virtual devices.** Small computer programs pretend to be the estate's devices.
   Each produces realistic readings at regular intervals and sends them in its own
   protocol, exactly as real equipment would.
2. **Gateways (translators).** One gateway per protocol collects those readings and
   rewrites each one into the same standard form, the **canonical record**: which device,
   which system, what was measured, the value, the unit, and when.
3. **One database.** Every translated reading goes into the same table, so all four
   systems can be viewed and compared together.
4. **(Semester 2) Dashboard.** One screen showing the whole estate.
5. **(Semester 2) Experiments.** Measure speed, growth to many devices, correct handling
   of late or repeated messages, and one central gateway vs one per system.

```
 Virtual devices                Gateways (translators)        Storage            View
 ENV stations  --MQTT------->  MQTT gateway   --\
 WTR stations  --CoAP------->  CoAP gateway   ---\
 PWR meters    --Modbus TCP->  Modbus gateway ----> one canonical record -> SQLite -> Dashboard
 GATE monitors --HTTP------->  HTTP gateway   ---/                                   (Semester 2)
```

## 5. Why everything is simulated (virtual), and why that is enough

**Nothing in this project uses physical hardware.** This is a deliberate choice, agreed in
the synopsis, not a shortcut:

| Reason | Explanation |
|---|---|
| The estate is not built yet | There are no installed devices to connect to. A virtual testbed lets the approach be tested *before* installation, when changes are cheap. |
| The protocols are real | The virtual devices use the same protocol software real devices use (a real MQTT broker, real Modbus TCP packets, and so on). Wireshark captures prove the traffic on the network is genuine protocol traffic. The translation problem being studied is therefore real, even though the sensors are not. |
| Cost and access | Dozens of meters, sensors and gate controllers would be expensive. Software devices cost nothing, and anyone can rerun the project on a laptop. |
| Scale | Going from 5 to 50 or 200 devices is a setting change, not a purchase. The scaling experiment needs this. |
| Controlled faults | To test how the system copes with messages arriving late or twice, those faults can be switched on deliberately and measured. With real hardware they happen randomly and cannot be counted reliably. |
| Repeatability | Every experiment can be run again under identical conditions, which the synopsis requires ("each repeated several times and reported with its average and spread"). |

**What simulation cannot show** (stated honestly in the synopsis): the virtual devices may
not capture every quirk of real field equipment, and the computer's internal network has
much lower delay and loss than a real estate network. Latency results therefore mainly
measure the cost of **translation itself**, not of radio links or long cables.

## 6. What is NOT part of this project (out of scope)

From the synopsis, with the reasoning:

| Not done | Why it is left out |
|---|---|
| Physical sensors, meters or gate hardware | The estate is not built; the project tests the integration approach, not specific devices. |
| Installation at the Saglemi site | Same reason; also outside a student project's access and budget. |
| Connection to live utility systems (ECG, Ghana Water) | Requires agreements and access the project does not have; risky to test against live services. |
| Billing | A business function, not part of monitoring or protocol translation. |
| Automatic control of pumps, feeders or gates | The project **observes** the estate; it does not act on it. Control would need safety engineering beyond the scope. |
| Production-grade security hardening | The system runs on an isolated test network. The MQTT broker accepts connections without passwords, which is acceptable only there. A real deployment would need authentication and encryption. |
| A production database | SQLite suits a prototype. Estate-wide production loads would need a server database. |

Also **not** part of Semester 1: the dashboard and the experiments (Semester 2).

---

## 7. How it will work: the life of one reading (technical)

*Plain summary: a device makes a reading, sends it in its own protocol, the gateway
receives it, translates it into the standard record, and saves it. Three timestamps are
recorded along the way so delays can be measured.*

This is the design the team will build; file names are the planned ones.
Follow one reading from the environmental station `ENV-001`:

1. **The device produces it.** `src/devices/mqtt_env.py` updates its simulated temperature,
   humidity and CO2 (a slow random walk around realistic Accra values), increases its
   **sequence number** (`seq`) by one, and stamps the time (`device_ts`).
2. **It is sent in the device's own protocol.** The station *publishes* a small JSON
   message to the MQTT broker (Eclipse Mosquitto) on the topic
   `saglemi/env/ENV-001/telemetry`, using QoS 1 (the broker must confirm receipt).
3. **The gateway receives it.** `src/gateways/gw_mqtt.py` is *subscribed* to
   `saglemi/env/+/telemetry` (`+` = any device), so the broker forwards the message. The
   gateway notes the arrival time (`gateway_rx_ts`).
4. **The gateway translates it.** The payload becomes three canonical records, one per
   metric (`temperature_c`, `humidity_pct`, `co2_ppm`), each with its unit, the original
   device ID and the same `seq`.
5. **It is stored through the one shared writer.** `common.Store.write` saves the records
   in one short database transaction and stamps `gateway_tx_ts`. If that exact
   reading was stored before, it is rejected as a duplicate. If it is older than one
   already stored, it is kept but flagged as out of order.

The other three protocols differ only in how the gateway **collects** the reading:

| Protocol | Who starts the conversation | How the gateway collects | What travels on the wire |
|---|---|---|---|
| MQTT | The device (push) | Subscribes once; the broker forwards every new message | JSON text |
| CoAP | The gateway (poll) | Sends `GET /water/WTR-001` over UDP every few seconds; reply "2.05 Content" | JSON text |
| Modbus TCP | The gateway (poll) | Reads holding registers 0-9 of unit 3 (= `PWR-003`) every second | Ten 16-bit numbers, no labels |
| HTTP | The gateway (poll) | `GET /readings` every few seconds; one reply lists every gate | JSON text plus text headers |

**Modbus is the hardest to translate**, because the wire carries only numbers. The
gateway must know the **register map**: register 0 is voltage x10 (2350 means 235.0 V),
register 1 is current x100, registers 3-4 hold energy as one 32-bit number split across
two 16-bit registers, and so on. Device names, units and timestamps are not sent at all;
the gateway adds them.

## 8. Key design decisions and the reasoning behind them

| Decision | Reasoning |
|---|---|
| **One canonical record** (device, subsystem, protocol, gateway, metric, value, unit, seq, three timestamps) | The core of the project. Once every reading has the same shape, the four systems can be stored, compared and displayed together. Fields and units are listed in the [README](../README.md#5-main-architecture) and will be documented in `docs/schema.md`. |
| **Device IDs preserved exactly** (`ENV-001`, `WTR-001`, `PWR-001`, `GATE-001`) | An operator must be able to trace a reading back to the physical device it came from. No gateway may rename a device. |
| **One shared writer** (`common.Store.write`) for all gateways | Duplicate and out-of-order handling is written and tested once, so all four protocols behave identically. It also makes the code easier to defend. |
| **Sequence number + unique database rule** on (device, metric, seq) | Networks can deliver a message twice (MQTT QoS 1 does this by design) or late. The device numbers each reading; the database refuses a second copy of the same number. Rejected copies are still logged, so duplicates can be counted. |
| **Sequence numbers start at the device's boot time** (seconds since 1970), not 0 | If numbering restarted at 1 after a device restart, every new reading would look like an old duplicate and be thrown away. Starting from the clock guarantees a restarted device always continues with higher numbers. |
| **Three timestamps** (device made it, gateway received it, gateway stored it) | Makes delays measurable: the gateway's own processing time and the total device-to-database time. This is what the Semester 2 latency experiment measures. |
| **SQLite** with WAL mode | A single-file database with no server to install, enough for a prototype. WAL mode lets four gateways write while others read. The synopsis notes it is not for production loads. |
| **Docker Compose** | Each device group, gateway and the broker runs in its own container. One command (`docker compose up`) starts the whole estate identically on any machine, and the internal network can be captured with Wireshark. |
| **One gateway per protocol** (distributed design) | Simple to build and explain, and one gateway's failure does not stop the others. Semester 2 compares it with a single central gateway, as the synopsis requires. |
| **Polling for CoAP, Modbus and HTTP** | Matches how these protocols are normally used for monitoring: the client asks, the device answers. MQTT is the only push protocol of the four. |
| **Fault injection built in, off by default** | Settings (`DUP_RATE`, `DELAY_RATE`) make devices send duplicates or late messages on purpose, for the Semester 2 consistency experiment. |
| **Device counts set by environment variables** | The scaling experiment changes the number of devices without code changes. |

## 9. Assumptions

| Assumption | Why it is reasonable |
|---|---|
| Environmental stations use MQTT, water stations CoAP, power meters Modbus TCP, gates HTTP | These are the typical protocols for each kind of equipment (MQTT for sensors, CoAP for constrained devices, Modbus for meters, web services for gate systems), as cited in the synopsis. |
| Simulated values are realistic in range, not real data | The project studies translation and data handling, not the physics of water or power. Values follow plausible ranges (e.g. 26-31 C, 225-235 V) with gradual change. |
| All devices and gateways share one clock | They run on the same computer, so timestamps are directly comparable. Real deployments would need clock synchronisation (e.g. NTP). |
| A device makes at most one reading per second on average | Needed for the boot-time sequence numbers to stay unique after restarts. All configured rates are 1 s or slower. |
| The internal Docker network is close to ideal | Stated in the synopsis. Results reflect translation overhead, not real network conditions. |
| At most 247 power meters per Modbus server | A limit of the Modbus protocol (unit IDs 1-247). More meters would need more servers. |
| No passwords or encryption on the test network | The network is isolated and security hardening is out of scope. |

## 10. How we will know it works (success criteria)

- **All four protocols reach one table**, with device IDs intact: a summary query shows
  rows from every `ENV-`, `WTR-`, `PWR-` and `GATE-` device after a clean start.
- **Duplicates are rejected and late readings flagged**: with faults injected on purpose,
  stored rows + rejected duplicates = messages seen (nothing lost, nothing doubled).
- **It scales by configuration**: changing a device count (e.g. 50 environmental stations)
  needs no code change and produces no false duplicates.
- **Automated tests pass**, including one decode test per protocol (known Modbus registers
  must decode to the right volts and amps, and so on).
- **Real protocol traffic** is captured with Wireshark for all four protocols, and the
  bytes on the network per reading are measured.
- **(Semester 2)** the dashboard shows all four subsystems live in one view, and each
  experiment is repeated several times and reported with its average and spread.

## 11. Plan by semester

| | Semester 1 | Semester 2 |
|---|---|---|
| Objectives | 1. Virtual subsystems; 2. Gateways, canonical schema, SQLite; 3. Docker Compose and Wireshark | 4. Streamlit dashboard; 5. Experiments |
| Deliverables | 1-3 ([DELIVERABLES-SEM1.md](../semester-1/docs/DELIVERABLES-SEM1.md)) | 4-6 ([DELIVERABLES-SEM2.md](../semester-2/docs/DELIVERABLES-SEM2.md)) |
| Output | Working, tested system and protocol captures | Dashboard, four experiment results, documentation and the final year project report |

The four Semester 2 experiments: **translation latency** per protocol; **device scaling**
(more devices, record speed and computer resources); **mixed-frequency data consistency**
(inject late and duplicate messages, measure how many are handled correctly);
**centralised vs distributed gateways** (one translator for everything vs one per system).

## 12. Glossary

| Term | Meaning |
|---|---|
| **Protocol** | The agreed "language" and rules two devices use to exchange data. |
| **Gateway** | A program that receives data in one protocol and translates it into another form; here, into the canonical record. |
| **Canonical record / schema** | The one standard shape every reading is converted into, and the written definition of that shape. |
| **MQTT** | A publish/subscribe protocol: devices *publish* messages to a central **broker**, and anyone *subscribed* to that topic receives them. Common for IoT sensors. |
| **Broker** | The MQTT post office (here Eclipse Mosquitto) that forwards published messages to subscribers. |
| **QoS 1** | MQTT's "at least once" delivery: guaranteed to arrive, but possibly twice. |
| **CoAP** | A lightweight web-style protocol for small devices: like HTTP but over UDP with tiny binary messages. |
| **Modbus TCP** | An industrial protocol where a device exposes numbered **registers** (16-bit numbers) that a client reads. Common in meters. |
| **HTTP** | The protocol of the web; here a gate system offers its readings as a web page in JSON. |
| **JSON** | A text format for data, e.g. `{"device_id": "GATE-001", "vehicle_count": 4}`. |
| **Push vs poll** | Push: the device sends when it has data (MQTT). Poll: the gateway asks at fixed intervals (CoAP, Modbus, HTTP). |
| **Sequence number (seq)** | A counter each device increases with every reading, used to spot duplicates and late arrivals. |
| **Duplicate / out-of-order** | A reading received twice / a reading that arrives after a newer one. |
| **Latency** | Delay: how long a reading takes to get from the device into the database. |
| **SQLite** | A small database stored in a single file. |
| **Docker / container** | A way to package a program with everything it needs so it runs the same anywhere. **Docker Compose** starts many containers together. |
| **Wireshark / pcap** | A tool that records and displays network packets; a `.pcap` file is such a recording. |
| **Testbed** | A controlled environment built to test an idea. |
| **Dashboard** | A screen that displays live data in one view (Semester 2, built with Streamlit). |

## 13. Where to go next

| You want to... | Read |
|---|---|
| See the plan: roles, tools, architecture, risks, feasibility, timeline | [README](../README.md) |
| Know how the team works (branches, pull requests, board) | [CONTRIBUTING.md](CONTRIBUTING.md) |
| See what each semester must deliver | [Semester 1](../semester-1/docs/DELIVERABLES-SEM1.md), [Semester 2](../semester-2/docs/DELIVERABLES-SEM2.md) |
| See the tasks and who owns them | [Semester 1 to-do](../semester-1/docs/TODO-CHECKLIST.md), [Semester 2 to-do](../semester-2/docs/TODO-CHECKLIST.md) |
| See how the final report will be structured | [final-report-outline.md](final-report-outline.md) |
