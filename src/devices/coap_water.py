"""Virtual water-tank / flow stations (WTR-001 ...) served over CoAP.

CoAP is "HTTP for tiny devices": the same GET/resource idea, but over UDP port 5683
with a 4-byte binary header instead of text headers. Each station is one resource:

  GET coap://<host>/water/WTR-001  ->  2.05 Content, JSON payload

Payload shape (same as MQTT and HTTP):
  {"device_id": "WTR-001", "seq": 3, "ts": 1764560000.1,
   "readings": {"level_pct": 72.5, "flow_lpm": 14.2, "pressure_kpa": 210.0}}

Run:  python -m devices.coap_water
"""

import asyncio
import json
import random
import time

import aiocoap
import aiocoap.resource as resource

from common import (Fault, daily, device_character, device_ids, env_float, env_int, env_str,
                    initial_seq, load_state, log_fault_counts, own_ipv4, save_state, send_copies,
                    setup_logging, wander)

log = setup_logging("dev-coap-water")

COAP_PORT = env_int("COAP_PORT", 5683)
# Empty = aiocoap's default bind ("::", needs a real IPv6 address on the host).
# "auto" or a concrete IPv4 = the IPv4 workaround (aiocoap's udp6 transport cannot bind
# where the container has no IPv6 address).
# Docker Compose uses "auto": its network gives containers IPv6 loopback only, so
# aiocoap finds no bindable address for "::".
COAP_BIND = own_ipv4(env_str("COAP_BIND", ""))
WATER_DEVICES = env_int("WATER_DEVICES", 5)
WATER_INTERVAL = env_float("WATER_INTERVAL", 5)


# Design assumptions for one block of flats, not measured at Saglemi.
TANK_LITRES = 5000
PUMP_LPM = 40                     # the pump fills faster than the houses use water
PUMP_ON_PCT, PUMP_OFF_PCT = 40, 90
# Litres per minute used by the houses, by hour of the day (Ghana time)
DEMAND_LPM = [(0, 0.3), (4, 0.3), (6, 9), (8, 7), (11, 3), (15, 2.5), (18, 7), (20, 8), (22, 3)]
# Not normal: about every 5 days a pipe bursts and loses more than the pump can fill, until
# it is repaired 40 to 70 minutes later.
BURST_EVERY_S, BURST_FOR_S = 5 * 86400, (2400, 4200)
BURST_LPM = 65


class WaterStation(resource.Resource):
    """One CoAP resource = one water station: a tank that the houses empty and a pump fills."""

    def __init__(self, dev_id: str, saved: dict | None = None):
        super().__init__()
        self.dev_id = dev_id
        self.seq = initial_seq()  # see common.initial_seq: survives restarts
        block = device_character(dev_id)
        self.size = block.uniform(0.8, 1.2)  # some blocks use more water than others
        # After a restart the tank goes on from its last level (saved by sample_loop).
        saved = saved or {"level": block.uniform(50, 88), "filling": False}
        self.level, self.filling = saved["level"], saved["filling"]
        self.used = daily(DEMAND_LPM, time.time()) * self.size
        self.burst = Fault(BURST_EVERY_S, BURST_FOR_S)
        self.visible: dict | None = None  # latest reading served by GET

    def next_message(self) -> dict:
        self.seq += 1
        demand = daily(DEMAND_LPM, time.time()) * self.size
        self.used = wander(self.used, demand, 0.08 * demand, 0, 60)  # water to the houses
        flow = self.used + (BURST_LPM if self.burst.active(WATER_INTERVAL) else 0)
        # The pump starts at 40 % and runs until 90 %, as a float switch does.
        if self.level <= PUMP_ON_PCT:
            self.filling = True
        elif self.level >= PUMP_OFF_PCT:
            self.filling = False
        net_lpm = (PUMP_LPM if self.filling else 0) - flow
        litres = net_lpm * WATER_INTERVAL / 60
        self.level = min(100, max(0, self.level + litres / TANK_LITRES * 100))
        pressure = 150 + self.level * 0.9 + random.gauss(0, 1)  # fuller tank -> more head
        return {
            "device_id": self.dev_id,
            "seq": self.seq,
            "ts": time.time(),
            "readings": {
                "level_pct": round(self.level, 2),
                "flow_lpm": round(flow, 2),
                "pressure_kpa": round(pressure, 1),
            },
        }

    def expose(self, msg: dict) -> None:
        self.visible = msg

    async def render_get(self, request):
        if self.visible is None:
            # 5.03 Service Unavailable until the first reading exists.
            return aiocoap.Message(code=aiocoap.SERVICE_UNAVAILABLE)
        return aiocoap.Message(
            code=aiocoap.CONTENT,  # 2.05 Content
            payload=json.dumps(self.visible).encode(),
            content_format=50,  # application/json
        )


async def sample_loop(stations: list[WaterStation]) -> None:
    while True:
        for st in stations:
            send_copies(st.expose, st.next_message())
        save_state("water", {st.dev_id: {"level": st.level, "filling": st.filling}
                             for st in stations})
        log_fault_counts(log)
        await asyncio.sleep(WATER_INTERVAL)


async def main() -> None:
    saved = load_state("water")
    stations = [WaterStation(d, saved.get(d)) for d in device_ids("water", WATER_DEVICES)]
    root = resource.Site()
    for st in stations:
        root.add_resource(["water", st.dev_id], st)

    if COAP_BIND:
        # IPv4-only workaround: simplesocketserver needs a concrete IP.
        bind = (COAP_BIND, COAP_PORT)
        await aiocoap.Context.create_server_context(
            root, bind=bind, transports=["simplesocketserver"])
    else:
        bind = ("::", COAP_PORT)  # default udp6 transport, also accepts IPv4
        await aiocoap.Context.create_server_context(root, bind=bind)
    log.info("serving %d stations at coap://%s:%d/water/<id>, new reading every %.1fs",
             len(stations), bind[0], COAP_PORT, WATER_INTERVAL)
    await sample_loop(stations)


if __name__ == "__main__":
    asyncio.run(main())
