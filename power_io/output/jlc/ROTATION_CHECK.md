# power_io: check these in JLC's placement preview

CPL rotations are KiCad's own (bottom side converted to the view from below). JLC's 3D models do not always share KiCad's zero orientation. The offsets below come from the community table used by the JLC KiCad plugins. They are only hints: rotate in the preview until pin 1 and polarity match the silkscreen.

| Part | Footprint | Side | CPL rotation | Typical correction | Note |
|---|---|---|---|---|---|
| D101 | D_SOD-123F | Top | 180.0 | polarity | polarised 2-pin part: check cathode mark |
| D102 | D_SOD-123F | Bottom | 245.0 | polarity | polarised 2-pin part: check cathode mark |
| D302 | Texas_DPY0002A_0.6x1mm_P0.65mm | Bottom | 296.0 | polarity | polarised 2-pin part: check cathode mark |
| D401 | D_SOD-123F | Bottom | 0.0 | polarity | polarised 2-pin part: check cathode mark |
| D402 | D_SOD-123F | Bottom | 180.0 | polarity | polarised 2-pin part: check cathode mark |
| D501 | D_SOD-123F | Bottom | 65.0 | polarity | polarised 2-pin part: check cathode mark |
| D502 | D_SOD-123F | Bottom | 13.0 | polarity | polarised 2-pin part: check cathode mark |
| D503 | D_SOD-123F | Bottom | 13.0 | polarity | polarised 2-pin part: check cathode mark |
| D504 | Texas_DPY0002A_0.6x1mm_P0.65mm | Bottom | 103.0 | polarity | polarised 2-pin part: check cathode mark |
| D505 | Texas_DPY0002A_0.6x1mm_P0.65mm | Bottom | 103.0 | polarity | polarised 2-pin part: check cathode mark |
| D601 | LED_0603_1608Metric | Top | 55.0 | polarity | polarised 2-pin part: check cathode mark |
| D602 | LED_0603_1608Metric | Top | 62.0 | polarity | polarised 2-pin part: check cathode mark |
| D603 | LED_0603_1608Metric | Top | 69.0 | polarity | polarised 2-pin part: check cathode mark |
| J102 | JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical | Bottom | 245.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J301 | JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical | Bottom | 296.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J401 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 334.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J402 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 351.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J403 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 9.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J404 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 26.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J405 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 206.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J406 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 189.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J407 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 171.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J408 | JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical | Bottom | 154.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J501 | JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical | Bottom | 65.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J502 | JST_GH_BM14B-GHS-TBT_1x14-1MP_P1.25mm_Vertical | Bottom | 103.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J601 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Top | 270.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| J602 | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | Top | 270.0 | +180 deg | JST GH: JLC's model is usually turned 180 deg |
| U101 | TI_RPW0010A_VQFN-HR-10_2x2mm | Top | 0.0 | +270 deg | eFuse VQFN-HR (custom footprint, QFN rule) |
| U102 | TI_RPW0010A_VQFN-HR-10_2x2mm | Top | 0.0 | +270 deg | eFuse VQFN-HR (custom footprint, QFN rule) |
| U103 | VSSOP-10_3x3mm_P0.5mm | Top | 0.0 | +270 deg | VSSOP-10 |
| U104 | USON-10_2.5x1.0mm_P0.5mm | Bottom | 155.0 | +270 deg | QFN/DFN-type packages |
| U201 | WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_ThermalVias | Top | 0.0 | +270 deg | QFN/DFN-type packages |
| U202 | SOT-23-5 | Top | 0.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U301 | VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias | Top | 0.0 | +270 deg | QFN/DFN-type packages |
| U302 | VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias | Top | 180.0 | +270 deg | QFN/DFN-type packages |
| U303 | VSSOP-8_2.3x2mm_P0.5mm | Top | 0.0 | +180 deg | VSSOP-8 |
| U401 | USON-10_2.5x1.0mm_P0.5mm | Bottom | 0.0 | +270 deg | QFN/DFN-type packages |
| U402 | USON-10_2.5x1.0mm_P0.5mm | Bottom | 180.0 | +270 deg | QFN/DFN-type packages |
| U501 | SOIC-8_3.9x4.9mm_P1.27mm | Bottom | 155.0 | +270 deg | SOIC |
| U502 | SOT-23 | Bottom | 335.0 | +180 deg | SOT-23 family: pin 1 of JLC's model sits on the other side |
| U503 | USON-10_2.5x1.0mm_P0.5mm | Bottom | 13.0 | +270 deg | QFN/DFN-type packages |
| U504 | USON-10_2.5x1.0mm_P0.5mm | Bottom | 13.0 | +270 deg | QFN/DFN-type packages |

Left out of BOM / CPL: FID1, FID2, FID3, FID4, FID5, FID6, H1, H2, H3, H4, J101, JP501, JP502, R505, R512, R513

No LCSC number (JLC cannot place them until one is set): D601, D602, D603 (green); F401, F402, F403, F404, F405, F406, F407, F408 (MF-MSMF110/16X); F501, F503, F504 (MF-MSMF050/16X)
