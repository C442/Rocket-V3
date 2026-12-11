"""Rev B servo safety: incremental hand routing of the new parts on the routed power_io board.

Run with KiCad 9 python:  python servo_safety_route.py power_io
Per-rail eFuse groups U203 (rail A) / U204 (rail B), TPS259470 rotated 90 deg (OUT bar up, IN bar down):
- OUT bar -> left into the buck-input island (VBAT_SERVO_x pour); IN bar -> right into C208/C211 and
  two 0.8 mm vias into the In2 VBAT_PROT plane; IN bar left end feeds the EN divider top (R201/R204).
- pin 8 GND -> via into In1; OVLO pin 2 (tied low) -> GND pad of the input cap.
- re-routes the three tracks that crossed the new groups: +3V3_EXP (TP603), PWM1, PG_SERVO (buck B branch).
"""
import sys
import pcbnew
from pio_route import Router, F, B, VIA_SIG, VIA_PWR

CX = 110.5
RAILS = (("A", 78.7, "U203", ("R201", "R202", "R203", "C208", "C209", "C210")),
         ("B", 121.6, "U204", ("R204", "R205", "R206", "C211", "C212", "C213")))


def place_rows(b):
    """Passive rows of each eFuse group: ITIMER/ILM/DVDT row 3.45 mm above (1.2 mm pitch so the pin 8 GND
    trace runs between R_ILM and C_DVDT), EN divider row 2.7 mm below."""
    for _, cy, _, r in RAILS:
        for ref, dx, dy in ((r[4], -1.2, -3.45), (r[2], 0, -3.45), (r[5], 1.2, -3.45),
                            (r[0], -1.05, 2.7), (r[1], 0, 2.7)):
            b.FindFootprintByReference(ref).SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(CX + dx), pcbnew.FromMM(cy + dy)))


# In2 VBAT_PROT plane vias next to the input cap, on spots clear of the bottom-side servo fuses/traces
PLANE_VIAS = {"A": ((113.9, 78.15), (113.5, 77.2)), "B": ((113.1, 120.6), (113.1, 119.6))}


def efuse_group(R, X, cy, u, r):
    vin, vout = "VBAT_PROT", "VBAT_SERVO_" + X
    en, itm, ilm, dvdt = ("Net-(%s-%s)" % (u, n) for n in ("EN{slash}UVLO", "ITIMER", "ILM", "DVDT"))
    top = cy - 3.45            # passive row above
    # OUT bar (y cy-0.25) left end -> buck-input island: bar width past the corner pads, then 0.5 mm
    R.track(vout, F, [(CX - 1.1, cy - 0.25), (108.95, cy - 0.25)], 0.3)
    R.track(vout, F, [(108.95, cy - 0.35), (107.8, cy - 0.35)], 0.5)
    # IN bar (y cy+0.25) right end -> input cap pad 1 -> 2 plane vias
    R.track(vin, F, [(CX + 1.1, cy + 0.25), (112.6, cy + 0.25)], 0.3)
    (ax, ay), (bx, by) = PLANE_VIAS[X]
    if X == "A":
        R.track(vin, F, [(112.85, cy + 0.225), (112.85, ay), (ax, ay)], 0.6)
        R.track(vin, F, [(bx, ay), (bx, by)], 0.6)
    else:
        R.track(vin, F, [(112.85, cy + 0.225), (112.85, cy - 0.5), (ax, cy - 0.75), (bx, by)], 0.6)
    R.via(vin, ax, ay, VIA_PWR)
    R.via(vin, bx, by, VIA_PWR)
    # IN bar left end -> EN divider top resistor pad 1 (uA, 0.2 mm), outside the divider
    R.track(vin, F, [(CX - 1.1, cy + 0.25), (108.75, cy + 0.25), (108.75, cy + 3.21), (CX - 1.05, cy + 3.21)], 0.2)
    # EN: pin 1 straight down, joins both divider pads
    R.track(en, F, [(109.775, cy + 0.9), (109.775, cy + 2.19)], 0.2)
    R.track(en, F, [(CX - 1.05, cy + 2.19), (CX, cy + 2.19)], 0.2)
    # OVLO pin 2 (GND) -> under the NC pins 3/4 -> GND pad 2 of the input cap
    R.track("GND", F, [(110.25, cy + 0.9), (110.25, cy + 1.5), (112.6, cy + 1.5)], 0.2)
    # top row: ITIMER (pin 10 leg), ILM (pin 9 straight up), DVDT (pin 7 corner, right edge up)
    R.track(itm, F, [(109.775, cy - 1.1), (109.775, cy - 1.4), (CX - 1.2, cy - 1.875), (CX - 1.2, top + 0.48)], 0.2)
    R.track(ilm, F, [(110.25, cy - 1.1), (110.25, top + 0.48)], 0.2)
    R.track(dvdt, F, [(111.55, cy - 0.725), (CX + 1.2, cy - 0.725), (CX + 1.2, top + 0.48)], 0.2)
    # GND pin 8 -> up between R_ILM and C_DVDT -> joins the GND pads of the row (F.Cu GND pour)
    gx = 111.105
    R.track("GND", F, [(110.725, cy - 1.1), (110.725, cy - 1.5), (gx, cy - 1.88), (gx, top - 0.3)], 0.2)
    # (ends in the F.Cu GND pour above the row; no track on top of the pour)
    if X == "B":   # the F.Cu pour pieces around group B are islands: stitch them into In1
        R.via("GND", 112.6, top - 0.48, VIA_SIG)
        R.via("GND", 113.9, cy + 1.75, VIA_SIG)


def reroutes(R):
    # +3V3_EXP from TP603 around the right of eFuse A, below it, back onto its old diagonal
    R.track("+3V3_EXP", F, [(118.12, 74.11), (115.6, 76.63), (115.6, 82.4), (115.2, 82.8), (109.4, 82.8),
                            (106.58, 85.62), (106.58, 85.66)], 0.4)
    # PWM1 over the top of eFuse A to its old via
    R.track("/PWM1", F, [(107.57, 73.85), (112.3, 73.85), (112.75, 74.3), (112.75, 75.9), (113.15, 76.31),
                         (114.1, 76.31)], 0.2)
    # PG_SERVO buck-B branch: below and right of eFuse B up to the horizontal run
    R.track("/PG_SERVO", F, [(102.88, 123.83), (104.45, 125.4), (113.7, 125.4), (114.55, 124.55),
                             (114.55, 117.0), (113.95, 116.54)], 0.2)


def main(board):
    P = "/work/avionics/%s/%s.kicad_pcb" % (board, board)
    b = pcbnew.LoadBoard(P)
    R = Router(b)
    rm = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "/PG_SERVO"
          and abs(t.GetStart().y / 1e6 - 123.83) < 0.02 and abs(t.GetEnd().y / 1e6 - 123.83) < 0.02]
    place_rows(b)
    for X, cy, u, r in RAILS:
        efuse_group(R, X, cy, u, r)
    reroutes(R)
    for d in b.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and d.GetText() == "eFUSE 2A" and d.GetPosition().y < pcbnew.FromMM(100):
            d.SetText("eFUSE 2.5A")
            d.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(109.85), d.GetPosition().y))
    for t in rm:
        b.Remove(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(P)
    print("routed; removed", len(rm))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "power_io")
