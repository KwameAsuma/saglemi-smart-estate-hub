# Housing environmental stations over MQTT (ENV)

Owner: Kwame. Reference numbers [n] are listed in [README.md](README.md#5-references).

## 1. Domain: what a real station does
An environmental station in a housing block measures indoor air conditions so the estate can
spot rooms that are too hot, too humid or poorly ventilated. Ours report three quantities:

| Metric | Unit | Why it matters |
|---|---|---|
| `temperature_c` | °C | Comfort and heat stress in a hot climate (Accra) |
| `humidity_pct` | % relative humidity | Comfort, mould risk |
| `co2_ppm` | ppm | Indicator of how well a room is ventilated (outdoor air is about 400 ppm) |

Smart-building literature treats this kind of sensing as one input to a building management
system that also covers energy, water and access [8].
The CO2 levels the dashboard uses come from the UK guidance for school buildings, BB 101 [30].
It takes outdoor air as about 400 ppm. For naturally ventilated rooms it asks for a daily average
below 1500 ppm (1000 ppm with mechanical ventilation), and no more than 20 minutes in a row above
2000 ppm. So the dashboard warns above 1500 ppm (stuffy) and raises a critical alarm above 2000 ppm.

## 2. Protocol: MQTT
MQTT is a lightweight **publish/subscribe** protocol over TCP, standardised by OASIS [9], [10].
Devices do not talk to the gateway directly: they **publish** messages to a named **topic** on a
**broker** (we use Eclipse Mosquitto [11]), and the gateway **subscribes** to the topics it wants.

Points from the standard that shape our design:
- **Topics and wildcards.** Topics are levels separated by `/`; the single-level wildcard `+`
  matches exactly one level [9, §4.7]. One subscription to `saglemi/env/+/telemetry` therefore
  receives every station, however many there are.
- **Quality of Service** [9, §4.3]. QoS 0 = at most once (may be lost); **QoS 1 = at least
  once**: the receiver acknowledges with PUBACK and the sender re-sends until it does, so a
  message **can arrive more than once** [9, §4.3.2]; QoS 2 = exactly once, with a four-packet
  handshake.
- **Keep Alive** [9, §3.1.2.10]. The client promises to send something within the Keep Alive
  period; if the broker hears nothing for 1.5 times that period it treats the client as gone.
- **Small overhead.** The fixed header is only 2 bytes [9, §2.2], which is why MQTT suits
  frequent small sensor messages.
- **Security is left to the transport and the broker** [9, §5]: TLS for encryption, user name
  and password or certificates for authentication.
- **MQTT 5.0** [10] adds reason codes, message expiry and **shared subscriptions** [10, §4.8.2],
  which let several gateway instances split one topic's messages between them.

## 3. Literature findings
- Surveys place MQTT as the most widely used IoT messaging protocol for telemetry because the
  broker decouples senders from receivers in space and time [3], [5].
- Naik's comparison [4] of MQTT, CoAP, AMQP and HTTP rates MQTT as low in message size and
  overhead and high in reliability (through its QoS levels), with HTTP the heaviest of the four.
- Push-based delivery (the device sends as soon as it has a reading) avoids the waiting that
  polling adds; latency then depends on the network and the broker, not on a poll interval [4], [5].
- The broker is a central component: if it stops, no telemetry flows, so it needs health
  monitoring and automatic restart [5], [11].
- Mosquitto is a small, standards-compliant broker that supports MQTT 3.1, 3.1.1 and 5.0 [11].
  From version 2.0 it only listens on localhost and refuses anonymous clients unless the
  configuration says otherwise [24].

## 4. Functional requirements

| ID | Requirement | Rationale / source | Verification |
|---|---|---|---|
| ENV-FR-01 | Each station shall publish one JSON message every `ENV_INTERVAL` seconds (default 2 s) containing `device_id`, `seq`, `ts` (device time, epoch seconds) and `temperature_c`, `humidity_pct`, `co2_ppm`. | Synopsis metrics; JSON [18] | `tests/test_decode_mqtt.py::test_mqtt_decode` |
| ENV-FR-02 | Each station shall publish to the topic `saglemi/env/<device_id>/telemetry`; the gateway shall subscribe to `saglemi/env/+/telemetry`. | One wildcard subscription covers every station [9, §4.7] | `src/devices/mqtt_env.py::topic_for`, `src/gateways/gw_mqtt.py` |
| ENV-FR-03 | The gateway shall reject a message whose topic device ID differs from its payload `device_id`. | Device IDs must be preserved exactly (SYS-FR-01) | `test_decode_mqtt.py::test_mqtt_decode_rejects_topic_payload_mismatch` |
| ENV-FR-04 | Each station shall number its messages with a sequence number that increases by one per message and starts from the boot time in epoch seconds, so a restarted station never reuses a number. | Needed to recognise duplicates (ENV-NFR-04) | `tests/test_mqtt_env.py::test_restarted_device_is_not_treated_as_duplicate` |
| ENV-FR-05 | The gateway shall turn one message into three canonical records (one per metric) with units °C, % and ppm. | Canonical schema (GW-FR-01) | `test_decode_mqtt.py::test_mqtt_decode` |

## 5. Non-functional requirements

| ID | Quality | Requirement | Rationale / source | Verification |
|---|---|---|---|---|
| ENV-NFR-01 | Reliability | Stations shall publish and the gateway shall subscribe with **QoS 1**, so a reading is not lost if a packet is dropped. | QoS 1 = at least once [9, §4.3.2]; QoS 2 costs two extra packets per message for a guarantee the store already gives (ENV-NFR-04) | `semester-1/docs/wireshark/mqtt.pcap`: PUBLISH (QoS 1) followed by PUBACK |
| ENV-NFR-02 | Latency | A reading shall reach the database without waiting for a poll. Proposed target: 95 % of readings stored within 1 s of creation on the Docker network. | Push delivery [4], [5] | Experiment 5a (end-to-end and gateway latency per protocol) |
| ENV-NFR-03 | Fault tolerance | Stations and the gateway shall reconnect by themselves when the broker restarts; the broker shall restart automatically and report its health. Keep Alive 30 s, so a dead client is noticed within 45 s. | Keep Alive [9, §3.1.2.10]; broker as single point of failure [5] | `docker compose restart mosquitto`, then new rows keep arriving; Compose health check on `mosquitto` |
| ENV-NFR-04 | Data consistency | A message delivered twice (QoS 1 re-send or injected duplicate) shall be stored once and counted as a duplicate; a message arriving after a newer one shall be stored and flagged out of order. | QoS 1 can duplicate [9, §4.3.2] | `test_store.py::test_duplicate_is_rejected`, `test_out_of_order_is_flagged`; experiment 5c |
| ENV-NFR-05 | Scalability | Adding stations shall need only a change of `ENV_DEVICES`; the gateway's single wildcard subscription shall cover them all. Target: 200 stations without lost readings. | Wildcards [9, §4.7]; shared subscriptions [10, §4.8.2] as the next step | Experiment 5b |
| ENV-NFR-06 | Security | In this project the broker allows anonymous clients **only** on the isolated Docker network. A real deployment shall use TLS and per-device credentials, and shall not ship default passwords. | MQTT security relies on TLS and the broker [9, §5]; Mosquitto 2.x defaults [24]; NISTIR 8259A data protection and logical access [21]; OWASP IoT I1, I7 [22] | `docker/mosquitto/mosquitto.conf` (`listener 1883`, `allow_anonymous true`) reviewed; stated as a limitation |
| ENV-NFR-07 | Error handling | The gateway shall reject a message with invalid JSON, a missing field or an unknown metric, log it with its topic, and keep running. | Robustness of protocol conversion at the gateway [7] | `test_decode_mqtt.py`, `test_store.py::test_records_from_json_rejects_unknown_metric` |

## 6. Design implications (how the implementation meets them)
- **Libraries**: Eclipse Mosquitto as the broker [11], [24]; the Eclipse Paho client [25] in
  both the stations and the gateway.
- **QoS 1 plus a store that rejects duplicates** instead of QoS 2: the store already makes
  writes idempotent (same `device_id`, `metric`, `seq` = same row), so QoS 2's extra handshake
  would cost latency for nothing. This is why every message carries `seq`.
- **Topic carries the device ID**, and the gateway checks it against the payload, so a
  misconfigured station cannot write under another station's ID.
- **Sequence numbers start at boot epoch seconds** (`common.initial_seq`), so a restarted
  station is not mistaken for a stream of duplicates.
- **The broker is the single point of failure**: it has a Compose health check and
  `restart: unless-stopped`; both clients reconnect in a loop (`connect()` in each file).
- **Security is a documented limitation**, not an oversight: anonymous access is acceptable
  only because the network is private to Docker and the data is simulated.

## 7. Verification summary
| Evidence | Shows |
|---|---|
| `tests/test_decode_mqtt.py` | Message format, ID check (ENV-FR-01, 03, 05, NFR-07) |
| `tests/test_store.py`, `tests/test_mqtt_env.py` | Duplicates, out of order, bad metrics; restart (ENV-FR-04, NFR-04, 07) |
| `semester-1/docs/wireshark/mqtt.pcap` | QoS 1 PUBLISH and PUBACK on the wire (ENV-NFR-01) |
| Experiments 5a, 5b, 5c | Latency, 200 stations, injected duplicates (ENV-NFR-02, 04, 05) |

## 8. To read (owner)
- [9] sections 2.2, 3.1.2.10, 3.3, 4.3, 4.7 and 5; [10] section 4.8.2.
- [4] whole paper (short); the MQTT part of [3]; [11].
- Find and cite a source for the CO2 levels (section 1).
