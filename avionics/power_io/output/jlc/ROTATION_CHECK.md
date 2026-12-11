# power_io: check these in JLC's placement preview

CPL rotations are KiCad's own (bottom side converted to the view from below). JLC's 3D models do not always share KiCad's zero orientation. The offsets below come from the community table used by the JLC KiCad plugins. They are only hints: rotate in the preview until pin 1 and polarity match the silkscreen.

**Order as Economic PCBA, assemble the top side only.** Every part in the CPL is on the top. The bottom parts and the XT30 are soldered by hand (see HAND_SOLDER_PARTS.md).

| Part | Footprint | Side | CPL rotation | Typical correction | Note |
|---|---|---|---|---|---|
| D302 | Texas_DPY0002A_0.6x1mm_P0.65mm | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D401 | D_SOD-123F | Top | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| D402 | D_SOD-123F | Top | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| D501 | D_SOD-123F | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D504 | Texas_DPY0002A_0.6x1mm_P0.65mm | Top | 270.0 | polarity | polarised 2-pin part: check cathode mark |
| D505 | Texas_DPY0002A_0.6x1mm_P0.65mm | Top | 90.0 | polarity | polarised 2-pin part: check cathode mark |
| D601 | LED_0603_1608Metric | Top | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| D602 | LED_0603_1608Metric | Top | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| D603 | LED_0603_1608Metric | Top | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| J601 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Top | 270.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J602 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Top | 270.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| U101 | TI_RPW0010A_VQFN-HR-10_2x2mm | Top | 0.0 | +270 deg | eFuse VQFN-HR (custom footprint, QFN rule) |
| U102 | TI_RPW0010A_VQFN-HR-10_2x2mm | Top | 0.0 | +270 deg | eFuse VQFN-HR (custom footprint, QFN rule) |
| U103 | VSSOP-10_3x3mm_P0.5mm | Top | 0.0 | +270 deg | VSSOP-10 |
| U104 | USON-10_2.5x1.0mm_P0.5mm | Top | 90.0 | +270 deg | QFN/DFN-type packages |
| U201 | WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_ThermalVias_0.3mm | Top | 0.0 | +270 deg | QFN/DFN-type packages |
| U202 | SOT-23-5 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U203 | TI_RPW0010A_VQFN-HR-10_2x2mm | Top | 90.0 | +270 deg | eFuse VQFN-HR (custom footprint, QFN rule) |
| U204 | TI_RPW0010A_VQFN-HR-10_2x2mm | Top | 90.0 | +270 deg | eFuse VQFN-HR (custom footprint, QFN rule) |
| U301 | VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias_0.3mm | Top | 0.0 | +270 deg | QFN/DFN-type packages |
| U302 | VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias_0.3mm | Top | 0.0 | +270 deg | QFN/DFN-type packages |
| U303 | VSSOP-8_2.3x2mm_P0.5mm | Top | 0.0 | +180 deg | VSSOP-8 |
| U401 | USON-10_2.5x1.0mm_P0.5mm | Top | 270.0 | +270 deg | QFN/DFN-type packages |
| U402 | USON-10_2.5x1.0mm_P0.5mm | Top | 90.0 | +270 deg | QFN/DFN-type packages |
| U501 | SOIC-8_3.9x4.9mm_P1.27mm | Top | 0.0 | +270 deg | SOIC |
| U502 | SOT-23 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U503 | USON-10_2.5x1.0mm_P0.5mm | Top | 90.0 | +270 deg | QFN/DFN-type packages |
| U504 | USON-10_2.5x1.0mm_P0.5mm | Top | 90.0 | +270 deg | QFN/DFN-type packages |

Left out of BOM / CPL: D101, D102, D502, D503, F401, F402, F403, F404, F405, F406, F407, F408, F501, F502, F503, F504, FID1, FID2, FID3, H1, H2, H3, H4, J101, J102, J301, J401, J402, J403, J404, J405, J406, J407, J408, J501, J502, JP501, JP502, LOGO1, R505, R512, R513
