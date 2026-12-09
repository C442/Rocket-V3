# RF board: datasheet layout references (checked 2026-12-09)

## u-blox MAX-M10S (U101)
Integration manual UBX-20053088, section 3.3 / 3.3.1; data sheet UBX-20035208.
- RF_IN: 50 Ohm co-planar waveguide with GND on the next layer, as short as possible, GND vias along it.
  Here: patch pin -> B.Cu GCPW over In2 GND -> via -> R102 -> RF_IN on F.Cu over In1 GND (~5 mm).
- Top layer and layer 2 under the module: GND only, no signal routing. In1 is a solid GND plane; F.Cu under
  the module gets a GND pour, no tracks.
- GND pads with plenty of vias; avoid ground stubs.
- Keep the RF section away from noisy digital supply currents; RF parts >= 5 mm from other circuits.
  The radio module is on the other side, 15+ mm away.
- VCC / V_IO: no more than 0.2 Ohm series resistance (FB101 DCR 0.1 Ohm max). No cap on RESET_N, no load on
  TIMEPULSE that could pull it low at start-up (PPS goes to the harness only).
- Module 10.1 x 9.7 x 2.5 mm, 1.1 mm pitch, copper = mask opening; 150 um stencil (our top stencil, JLC default
  0.12 mm, is fine for this pitch).

## Taoglas CGGBP.18.4.A.02 (AE101)
- Patch on the top, centred on the largest possible ground plane (Taoglas characterises it on 70 x 70 mm; our
  board is a Ø70 mm disc). Solid GND under the patch on F.Cu / In1; pin feed with clearance around the pin hole.

## Ebyte E28-2G4M20S (U201)
- Castellated pads P1.27, land pattern from the user manual drawing (re-check against Ebyte's drawing before
  ordering). Antenna via the module's IPEX, no copper (pour) on B.Cu under the module's antenna half.
- 22 uF + 10 uF (0805, bottom, at pin 1) + 100 nF (0402 on top, via to pin 1) on +3V3_RF.

## Memsic MMC5983MA (U301)
Data sheet rev A.
- CAP pin 10: 10 uF right at the pin (C302). VDD 1 uF (C301), VDDIO 100 nF (C303).
- No traces under the sensor or on the opposite side; away from the radio, inductors, current-carrying traces
  and magnetisable parts (use brass / nylon M2.5 hardware near it).

## TI SN74LVC1G02 (U202)
- 100 nF at VCC (C204), standard SOT-23-5.

## Review against datasheets (2026-12-09)
Full review: Claude Doc "RocketX RF board: datasheet layout review". Applied: patch feed hole 1.0 -> 1.1 mm (pin 0.9 mm,
JLC PTH tolerance -0.08 mm), +3V3_RF re-routed away from the magnetometer, GND via pair at the RF node (fence gap
5.4 -> 4.0 mm). Not changed: GCPW 0.38 / 0.25 mm (calc ~45-50 Ohm, harmless over 22 mm), patch 2 mm off centre.
Order the top stencil at 0.15 mm if possible (u-blox recommends 150 um). Mount AE201 >= 10 cm from the patch, below it.
