# rf: check these in JLC's placement preview

CPL rotations are KiCad's own (bottom side converted to the view from below). JLC's 3D models do not always share KiCad's zero orientation. The offsets below come from the community table used by the JLC KiCad plugins. They are only hints: rotate in the preview until pin 1 and polarity match the silkscreen.

**Order as Economic PCBA, assemble the top side only.** Every part in the CPL is on the top. The bottom parts and the XT30 are soldered by hand (see HAND_SOLDER_PARTS.md).

| Part | Footprint | Side | CPL rotation | Typical correction | Note |
|---|---|---|---|---|---|
| J401 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Bottom | 90.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J402 | JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical | Bottom | 90.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| U202 | SOT-23-5 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |

Left out of BOM / CPL: C103, C104, C105, D101, H1, H2, H3, H4, J101, L101, LOGO1, R101, R103, R301, R302, TP101, TP102, TP103, TP201, TP301, TP405, TP406, TP407, TP408, TP409, TP410, TP411, TP412
