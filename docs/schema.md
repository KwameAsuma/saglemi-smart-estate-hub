# Saglemi canonical schema (part of Deliverable 2: documented canonical schema)

Every virtual device in the estate speaks its own protocol (MQTT, CoAP, Modbus TCP or
HTTP). Each protocol gateway translates what it receives into the **same canonical
record** and stores it in one SQLite table, `readings`. This page is the contract: the
gateways, the dashboard and the experiments all rely on it. Changing it needs team
agreement. Source of truth: [`src/db/schema.sql`](../src/db/schema.sql); the only code that
writes it: `common.Store.write`.

## Device IDs

`<PREFIX>-<NNN>`: prefix plus a three-digit, zero-padded number: `ENV-001`, `WTR-001`,
`PWR-001`, `GATE-001`. A device ID is **preserved exactly** from the device to the
database; no gateway may reformat it.

## Subsystems, protocols and metrics

| Subsystem (`subsystem`) | Prefix | Protocol (`protocol`) | Metric (`metric`) | Unit (`unit`) |
|---|---|---|---|---|
| Housing environmental stations (`env`) | ENV | `mqtt` | `temperature_c` | C |
| | | | `humidity_pct` | % |
| | | | `co2_ppm` | ppm |
| Water tank / flow stations (`water`) | WTR | `coap` | `level_pct` | % |
| | | | `flow_lpm` | L/min |
| | | | `pressure_kpa` | kPa |
| Feeder / apartment power meters (`power`) | PWR | `modbus` | `voltage_v` | V |
| | | | `current_a` | A |
| | | | `power_w` | W |
| | | | `energy_wh` | Wh |
| Estate gate / traffic monitors (`gate`) | GATE | `http` | `vehicle_count` | veh |
| | | | `queue_length` | veh |
| | | | `barrier_open` | bool (0 = closed, 1 = open) |

## Table `readings`: one row per device, metric and sequence number

One device message with three metrics becomes three rows sharing the same `seq`.

| Column | Type | Meaning in plain language |
|---|---|---|
| `id` | INTEGER | Row number SQLite assigns. Not part of the contract. |
| `device_id` | TEXT | Which device produced the reading, e.g. `PWR-003`. |
| `subsystem` | TEXT | Which estate system: `env`, `water`, `power` or `gate`. |
| `protocol` | TEXT | How it travelled: `mqtt`, `coap`, `modbus` or `http`. |
| `gateway_id` | TEXT | Which gateway translated it, e.g. `gw-modbus-1`. |
| `metric` | TEXT | What was measured, from the table above. |
| `value` | REAL | The measured number, already in the unit below (Modbus scaling undone). |
| `unit` | TEXT | Unit of `value`, from the table above. |
| `seq` | INTEGER | The device's own message counter, +1 for each new reading. Lets us spot repeats and late arrivals. It starts at the device's boot time in epoch seconds (not 0), so a restarted device never re-uses old numbers; this holds while a device averages at most one reading per second. |
| `device_ts` | REAL | When the **device** produced the reading (Unix epoch seconds). |
| `gateway_rx_ts` | REAL | When the **gateway received** the raw payload (epoch s). |
| `gateway_tx_ts` | REAL | When the **gateway committed** the canonical row to SQLite (epoch s). |

**Duplicates are rejected** by a unique index on `(device_id, metric, seq)`. If the
same reading arrives twice (MQTT QoS 1 redelivery, an injected fault), the second
insert is silently ignored.

## Table `ingest_log`: every record a gateway saw

Because the unique index throws duplicates away, `readings` alone cannot tell us how
many arrived. `ingest_log` keeps one row per record seen, with two flags:

| Column | Meaning |
|---|---|
| `device_id`, `subsystem`, `protocol`, `gateway_id`, `metric`, `seq`, `device_ts`, `gateway_rx_ts` | Same as in `readings`. |
| `logged_ts` | When this log row was written. |
| `duplicate` | 1 if this `(device_id, metric, seq)` was already stored, so it was dropped. |
| `out_of_order` | 1 if it was stored but its `seq` is lower than one already stored for that device and metric (it arrived late). |

## Latency definitions

All timestamps are Unix epoch seconds with sub-second precision.

- **Translation latency** = `gateway_tx_ts - gateway_rx_ts`: the time the gateway
  spends decoding, translating and storing one message.
- **End-to-end latency** = `gateway_tx_ts - device_ts`: from the device producing the
  reading to the canonical row existing in the database. For polled protocols (CoAP,
  Modbus, HTTP) this includes waiting for the next poll.

All containers share the host clock, so the two clocks are comparable.

**Naming in the synopsis.** The project synopsis calls the device-to-SQLite time
"translation latency". That is the **end-to-end latency** above. The report should state
which definition each figure uses; both come from the same three timestamp columns.

## Storage

SQLite in WAL mode (several gateways write while readers read), file `/data/saglemi.db`
on a shared Docker volume. Each message is written in one short transaction (`BEGIN IMMEDIATE`, `synchronous=NORMAL`).
