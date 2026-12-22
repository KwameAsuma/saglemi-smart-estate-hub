"""Virtual housing environmental stations (ENV-001 ...) publishing over MQTT.

Each station produces temperature, humidity and CO2 every ENV_INTERVAL seconds and
PUBLISHes one JSON message to  saglemi/env/<device_id>/telemetry  with QoS 1.

QoS 1 = "at least once": the broker acknowledges with PUBACK, and an unacknowledged
message is re-sent, which is why a subscriber CAN receive duplicates. The gateway's
store handles that with the seq number + unique index.

Run:  python -m devices.mqtt_env
"""

import json
import random
import threading
import time

import paho.mqtt.client as mqtt

from common import (Fault, daily, device_character, device_ids, env_float, env_int, env_str,
                    fault_delays, initial_seq, log_fault_counts, setup_logging, wander)

log = setup_logging("dev-mqtt-env")

BROKER_HOST = env_str("BROKER_HOST", "localhost")
BROKER_PORT = env_int("BROKER_PORT", 1883)
ENV_DEVICES = env_int("ENV_DEVICES", 5)
ENV_INTERVAL = env_float("ENV_INTERVAL", 2)


# Normal values by hour of the day (Ghana time). Design assumptions for homes near Accra,
# not measured at Saglemi.
TEMPERATURE = [(5, 24.5), (14, 31.5), (20, 27.5)]                       # follows the sun
CO2 = [(0, 850), (6, 850), (9, 550), (16, 550), (20, 900)]              # people at home
# About every 5 days a room is full of people with the windows closed, for 30 to 90 minutes.
CROWDED_EVERY_S, CROWDED_FOR_S = 5 * 86400, (1800, 5400)
CROWDED_CO2 = 1750


class EnvStation:
    """Simulated sensor values: they follow the time of day (common.daily) with small
    random changes (common.wander)."""

    def __init__(self, dev_id: str):
        self.dev_id = dev_id
        self.seq = initial_seq()  # see common.initial_seq: survives restarts
        # Rooms differ: some are warmer, damper or fuller than others.
        room = device_character(dev_id)
        self.warmer = room.uniform(-1, 1)
        self.damper = room.uniform(-4, 4)
        self.fuller = room.uniform(0.8, 1.2)
        self.temp, self.co2 = self.normal_temp_co2()
        self.hum = self.normal_hum()
        self.crowded = Fault(CROWDED_EVERY_S, CROWDED_FOR_S)

    def normal_temp_co2(self) -> tuple[float, float]:
        now = time.time()
        return daily(TEMPERATURE, now) + self.warmer, daily(CO2, now) * self.fuller

    def normal_hum(self) -> float:
        # Warm air can hold more water, so relative humidity falls when it gets hotter.
        return 88 - 3.4 * (self.temp - 24.5) + self.damper

    def next_message(self) -> dict:
        self.seq += 1
        normal_temp, normal_co2 = self.normal_temp_co2()
        if self.crowded.active(ENV_INTERVAL):
            normal_co2 = CROWDED_CO2
        self.temp = wander(self.temp, normal_temp, 0.05, 18, 40)
        self.hum = wander(self.hum, self.normal_hum(), 0.2, 20, 100)
        # A weak pull: CO2 in a room takes minutes to build up and to clear.
        self.co2 = wander(self.co2, normal_co2, 5, 380, 3000, pull=0.008)
        return {
            "device_id": self.dev_id,
            "seq": self.seq,
            "ts": time.time(),
            "readings": {
                "temperature_c": round(self.temp, 2),
                "humidity_pct": round(self.hum, 1),
                "co2_ppm": round(self.co2),
            },
        }


def topic_for(dev_id: str) -> str:
    return f"saglemi/env/{dev_id}/telemetry"


def connect() -> mqtt.Client:
    # paho-mqtt 2.x requires the callback API version as the first argument.
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="saglemi-env-sim")
    while True:  # broker may still be starting (Docker), so keep trying
        try:
            client.connect(BROKER_HOST, BROKER_PORT, keepalive=30)
            break
        except OSError as exc:
            log.warning("broker %s:%s not ready (%s), retrying", BROKER_HOST, BROKER_PORT, exc)
            time.sleep(2)
    client.loop_start()  # network thread: sends, receives PUBACKs, reconnects
    return client


def publish(client: mqtt.Client, msg: dict) -> None:
    client.publish(topic_for(msg["device_id"]), json.dumps(msg), qos=1)


def main() -> None:
    client = connect()
    stations = [EnvStation(d) for d in device_ids("env", ENV_DEVICES)]
    log.info("publishing %d stations every %.1fs to %s:%s",
             len(stations), ENV_INTERVAL, BROKER_HOST, BROKER_PORT)
    while True:
        started = time.time()
        for st in stations:
            msg = st.next_message()
            # Fault injection: usually [0.0] = send once now. A delayed copy is
            # sent from a timer thread so it can arrive after newer readings.
            for delay in fault_delays():
                if delay == 0:
                    publish(client, msg)
                else:
                    threading.Timer(delay, publish, args=(client, msg)).start()
        log_fault_counts(log)
        time.sleep(max(0.0, ENV_INTERVAL - (time.time() - started)))


if __name__ == "__main__":
    main()
