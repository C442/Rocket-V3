# Routing notes: single-side-v1, 2026-12-08 (laptop run)

## Fixed
- **Buck B GND via stubs:** D402's GND pad stubs ran into the `SERVO_B via field` track keep-out. That caused Freerouting's "2 violations" and 2 DRC errors on the pre-route board. `via_ok()` now rejects spots in a via field of another net (`in_field`), and `seg_in_field()` checks the pad → via stub as well. With this fix, `prep.kicad_pcb` (the hand routes before Freerouting) has DRC 0.
- `pio_route.py --passes N` limits the Freerouting passes (default 40).

## Freerouting does not converge on the new placement
The full run stalls at 12–16 unrouted. More passes don't help: the router retries the fanout and loops between 13 and 17.
I imported a 6-pass diagnostic run without the optimizer (`-mp 6 -mt 0`) into prep.kicad_pcb and ran DRC on it. Unconnected items per net:

| Net | Count | Closed by the pours later? |
|---|---|---|
| GND | 63 | yes (planes, pours, stitching) |
| VBAT_PROT | 26 | yes (In2 plane, via fields) |
| SERVO_B | 11 | yes (F/B pours, via field) |
| SERVO_A | 8 | yes |
| /power_input/PAD_V_IN | 8 | yes (PAD_V_IN pours + via field) |
| **/power_input/VBAT_EFUSE** | 1 | **no: U103 pin 8 (VBUS, 98.45 / 88.95) is not tied to the IN+ Kelvin line.** The hand routes have no VBUS tie (ROUTING.md says it exists). Add a short F.Cu stub from pin 8 to the IN+ line / v_in via. |
| **/ARM_STATUS** | 1 | **no:** centre (97.8 / 111.4) → J601 pin 14 (126.95 / 107.5) |
| **/can_expansion/EXP_INT_C** | 1 | **no:** 108.7 / 110.2 → J502 pin 9 (127.07 / 104.33, B.Cu) |
| **/can_expansion/EXP_MISO_C** | 1 | **no:** 110.8 / 109.4 → J502 pin 13 (128.20 / 99.45, B.Cu) |

The actual blocker is the **east side, between the centre (x ≈ 98–111, y ≈ 109–111) and J601 / J502 (x ≈ 127)**. Three long signals can't get through there. Likely causes are the B.Cu SERVO_B bridge keep-out band (y 117–119.7) and the J502 / J601 pin fields. The power-net counts are expected: Freerouting sees those nets as unrouted because the via-field keep-outs block tracks, and the pours connect them afterwards.

Next steps: add the U103 VBUS tie to the hand routes; open a channel to J502 / J601 (hand-route the three signals, or a B.Cu lane under the stack connector); accept power-net "unrouted" counts in Freerouting (pours close them); then the full run and DRC 0/0.

## State of the other steps
- Placement re-check on a scratch copy: overlap 0, frame 0, alignment 0. The regenerated placement is identical to the committed one. In the symmetry report the bucks and eFuses are translated copies (a QFN can't be mirrored), with 1.5–4.5 mm offsets as approved. Log: `output/layout/place_log.txt`.
- `jlc_export.py`: hand-solder list has Mouser / DigiKey numbers (DISTRIBUTORS, checked 2026-12-08); the CPL asserts top side only; ROTATION_CHECK.md notes Economic PCBA. Not run yet (needs the routed board).
- Stock notes: SMF15A, SMF5.0A and BM06B-GHS-TBT have 0 stock at Mouser / DigiKey, so take them from LCSC. BM03B / BM04B / BM14B are in stock at DigiKey only. The Amass XT30UPB-M is LCSC only (C428721).
