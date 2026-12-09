# 3D models

`make_models.py` (CadQuery) builds coloured STEP models into `lib/RocketX.3dshapes/` for

- every RocketX library part (sensors, Teensy 4.1 on its Mill-Max sockets, buzzer, E28 radio, GNSS patch, TPS25947), and
- stock KiCad footprints whose model file is missing from the KiCad 3D library (JST GH BM15B, AMASS XT30UPB-M, Fuse 1812, Coilcraft XxL4020, VQFN-16 3x3, VSSOP-10, TI DPY0002A, Keystone 5019, u-blox MAX, D 0201).

Bodies follow the datasheet outline and height; internals are not modelled. The Teensy 4.1 (no official STEP from PJRC) and the Mill-Max strips are simplified envelopes: socket 3.0 mm, Teensy PCB bottom at 3.2 mm.

`link_models.py [board.kicad_pcb ...]` adds or repoints only the `(model ...)` entries (path `${KIPRJMOD}/../lib/RocketX.3dshapes/...`) in the library and in the given boards; it checks that nothing else changes. Close KiCad before running it.

    pip install cadquery
    python tools/models3d/make_models.py
    python tools/models3d/link_models.py core/core.kicad_pcb power_io/power_io.kicad_pcb

DNP parts (ADXL375, C305/C306) are hidden in renders unless KiCad's "show DNP" option is on.
