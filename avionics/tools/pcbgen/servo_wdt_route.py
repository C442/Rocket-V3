"""Rev B servo watchdog: incremental routing of the new block on the routed core board.

Block between the Teensy socket rows (y 123.9 - 128.9): U104 SN74LVC1G123 one-shot, U105 74LVC2G08,
C102 timing cap, R104 timing resistor, C103/C104 decoupling, R105/R106 SERVO_REQ pull-downs, R107 HB pull-down.

1. hand routes (all F.Cu): one-shot timing (RCext / Cext), Q under U105 to both AND inputs, decoupling,
   CLR high under U104, SERVO_REQ / HB pull-downs, SERVO_HB from Teensy pin 32 (the old In2 run to TP508
   stays as the test point feed), escape vias for SERVO_EN_B and U105 GND, a GND via for the R105 pocket.
   The buzzer (-) via beside U104 pin 3 moves 0.7 mm left so HB can reach U104 pin 2 from the outside.
2. the long runs (SERVO_EN_A/B to J601 pins 11/12, SERVO_REQ_A/B from the TCA9535, the block's +3V3_MCU
   tie-in) with gridroute.py, one net at a time around the fixed board. Freerouting could route each of them
   alone but never all four together (it kept one unrouted for ever), so it is not used here.

Steps (KiCad 9 python unless noted):
    python servo_wdt_route.py prep            -> output/routing/wdt_work.kicad_pcb + wdt_geom.json
    python gridroute.py ../../core/output/routing/wdt_geom.json servo_wdt_jobs.json \
           ../../core/output/routing/wdt_routes.json            (plain python 3 with numpy + matplotlib)
    python servo_wdt_route.py apply           -> adds wdt_routes.json to the work board
    python servo_wdt_route.py finish          -> zone refill, saves core.kicad_pcb
Nothing else on the board moves; run it on the committed placement state only once.
"""
import json
import os
import sys

import pcbnew
from pio_route import Router, F, B, VIA_SIG

HERE = os.path.dirname(os.path.abspath(__file__))
AV = os.path.normpath(os.path.join(HERE, "..", ".."))
PCB = os.path.join(AV, "core", "core.kicad_pcb")
OUT = os.path.join(AV, "core", "output", "routing")
WORK = os.path.join(OUT, "wdt_work.kicad_pcb")
GEOM = os.path.join(OUT, "wdt_geom.json")
ROUTES = os.path.join(OUT, "wdt_routes.json")
MM = pcbnew.FromMM


def move_buzzer_via(b, R):
    rm = []
    for t in b.GetTracks():
        if t.GetNetname() != "Net-(BZ501--)":
            continue
        s, e = t.GetStart(), t.GetEnd()
        pts = {(round(s.x / 1e6, 2), round(s.y / 1e6, 2)), (round(e.x / 1e6, 2), round(e.y / 1e6, 2))}
        if (95.22, 126.72) in pts:
            rm.append(t)
    assert len(rm) == 3, "buzzer via / tracks not found (%d)" % len(rm)
    n = "Net-(BZ501--)"
    R.track(n, F, [(94.5, 126.0), (94.5, 126.75)], 0.2)
    R.via(n, 94.5, 126.75, VIA_SIG)
    R.track(n, B, [(94.5, 126.75), (95.7, 127.95), (96.45, 127.95)], 0.2)
    return rm


def hand(R):
    rc, cx, q = "Net-(U104A-RCext)", "Net-(U104A-Cext)", "Net-(U104A-Q)"
    v3 = "+3V3_MCU"
    # one-shot timing: pin 7 -> C102.1 -> R104.2, pin 6 -> C102.2
    R.track(rc, F, [(99.25, 126.25), (100.15, 126.25), (100.45, 125.95), (101.0, 125.725)], 0.2)
    R.track(rc, F, [(101.0, 125.725), (101.0, 124.41)], 0.2)
    R.track(cx, F, [(99.25, 126.75), (100.15, 126.75), (100.45, 127.05), (101.0, 127.275)], 0.2)
    # Q: pin 5 below C102, under U105 to 1B (pin 2) and 2B (pin 6)
    R.track(q, F, [(99.25, 127.25), (99.95, 127.25), (100.25, 127.55), (100.25, 128.15), (100.55, 128.45),
                   (104.1, 128.45), (104.4, 128.15), (104.4, 126.25), (103.0, 126.25)], 0.2)
    R.track(q, F, [(104.4, 126.75), (105.8, 126.75)], 0.2)
    # decoupling and supply inside the block (0.3 mm), CLR (pin 3) high under the U104 body
    R.track(v3, F, [(99.25, 125.75), (99.25, 124.38)], 0.3)
    R.track(v3, F, [(99.25, 124.38), (100.1, 124.38), (100.1, 123.39), (101.0, 123.39)], 0.3)
    R.track(v3, F, [(105.8, 125.75), (105.8, 124.38)], 0.3)
    R.track(v3, F, [(96.45, 126.75), (97.3, 126.75), (97.85, 126.2), (97.85, 125.75), (99.25, 125.75)], 0.2)
    # SERVO_REQ pull-downs straight onto the AND inputs
    R.track("/teensy_mcu/SERVO_REQ_A", F, [(103.0, 124.41), (103.0, 125.75)], 0.2)
    R.track("/teensy_mcu/SERVO_REQ_B", F, [(105.8, 128.39), (105.8, 127.25)], 0.2)
    # SERVO_HB: Teensy pin 32 -> R107 pull-down -> U104 B (pin 2) from the left
    R.track("/SERVO_HB", F, [(92.38, 129.81), (93.8, 128.39), (96.45, 128.39)], 0.2)
    R.track("/SERVO_HB", F, [(95.4, 128.39), (95.4, 126.6), (95.75, 126.25), (96.45, 126.25)], 0.2)
    # escapes: SERVO_EN_B up between C102 and U105 (SERVO_EN_A is left to Freerouting), U105 GND
    R.track("/SERVO_EN_B", F, [(103.0, 126.75), (102.25, 126.75), (101.95, 126.45), (101.95, 124.85)], 0.2)
    R.via("/SERVO_EN_B", 101.95, 124.85, VIA_SIG)
    R.track("GND", F, [(103.0, 127.25), (102.3, 127.25), (101.95, 127.6), (101.95, 127.7)], 0.2)
    R.via("GND", 101.95, 127.7, VIA_SIG)
    # R105 GND pad: its pour pocket is closed off by REQ_A and the supply tie-in -> own via into In1
    R.via("GND", 102.05, 123.55, VIA_SIG)
    # J501 GND pad: the new B.Cu runs below it leave one thermal spoke -> solid, like J601/J602 (GH, iron ok)
    for p in R.b.FindFootprintByReference("J501").Pads():
        if p.GetNetname() == "GND":
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    os.makedirs(OUT, exist_ok=True)
    if step == "prep":
        b = pcbnew.LoadBoard(PCB)
        R = Router(b)
        rm = move_buzzer_via(b, R)
        hand(R)
        for t in rm:
            b.Remove(t)
        pcbnew.SaveBoard(WORK, b)
        import geom_export
        geom_export.export(pcbnew.LoadBoard(WORK), GEOM)
    elif step == "apply":
        b = pcbnew.LoadBoard(WORK)
        R = Router(b)
        lay = {"F": F, "B": B, "In2": pcbnew.In2_Cu}
        for job in json.load(open(sys.argv[2] if len(sys.argv) > 2 else ROUTES)):
            assert job["segs"], "no route for " + job["net"]
            for L, xa, ya, xb, yb in job["segs"]:
                R.track(job["net"], lay[L], [(xa, ya), (xb, yb)], 0.2)
            for x, y in job["vias"]:
                R.via(job["net"], x, y, VIA_SIG)
        pcbnew.SaveBoard(WORK, b)
    elif step == "finish":
        b = pcbnew.LoadBoard(WORK)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.Save(PCB)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
