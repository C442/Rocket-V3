# core: check these in JLC's placement preview

CPL rotations are KiCad's own (bottom side converted to the view from below). JLC's 3D models do not always share KiCad's zero orientation. The offsets below come from the community table used by the JLC KiCad plugins. They are only hints: rotate in the preview until pin 1 and polarity match the silkscreen.

**Order as Economic PCBA, assemble the top side only.** Every part in the CPL is on the top. The bottom parts and the XT30 are soldered by hand (see HAND_SOLDER_PARTS.md).

| Part | Footprint | Side | CPL rotation | Typical correction | Note |
|---|---|---|---|---|---|
| D501 | LED_0603_1608Metric | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D502 | LED_0603_1608Metric | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D503 | LED_0603_1608Metric | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D504 | LED_0603_1608Metric | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D505 | D_SOD-123 | Top | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| J501 | JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal | Bottom | 331.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J601 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Bottom | 270.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J602 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Bottom | 270.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J603 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Top | 90.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J604 | JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical | Top | 90.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| Q501 | SOT-23 | Top | 180.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| Q502 | SOT-23 | Top | 180.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| Q503 | SOT-23 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U103 | TSSOP-24_4.4x7.8mm_P0.65mm | Top | 90.0 | +270 deg | TSSOP |
| U104 | VSSOP-8_2.3x2mm_P0.5mm | Top | 0.0 | +180 deg | VSSOP-8 |
| U105 | VSSOP-8_2.3x2mm_P0.5mm | Top | 0.0 | +180 deg | VSSOP-8 |
| U202 | SOT-23-5 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U203 | SOT-23-5 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U501 | USON-10_2.5x1.0mm_P0.5mm | Top | 0.0 | +270 deg | QFN/DFN-type packages |

Left out of BOM / CPL: C305, C306, H1, H2, H3, H4, LOGO1, PAD201, TP509, TP510, TP511, TP512, TP513, TP514, TP515, TP516, TP517, TP518, TP519, TP520, TP521, TP522, TP523, TP524, TP525, U303

No LCSC number (JLC cannot place them until one is set): U101 (Teensy 4.1)
