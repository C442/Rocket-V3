# Core board: datasheet layout references (placement stage)

What each IC's datasheet / app note asks for, and how the placement handles it. Routing rules for the next step are marked **route**.

| IC | Source | Recommendation | Placement |
|---|---|---|---|
| ICM-45686 (U301) | TDK AN-000393 IMU PCB design and MEMS assembly guidelines; DS ICM-45686 | 100 nF on VDD and VDDIO right at the pins; no traces or vias under the package; keep away from board stress points (screws, connectors, board edge) and heat | C301/C302 directly below pins 5/8; IMU row between the holes, ~14 mm from the roll axis, away from all regulators. **route:** keep-out under U301/U302/U303 on F.Cu and In2, solid GND on In1 |
| BMI088 (U302) | Bosch BMI08x design guide / BMI088 datasheet (handling, soldering, mounting) | 100 nF on VDD and VDDIO; no vias / copper features under the sensor; avoid mechanical stress | C303 at pin 3 (VDD), C304 at pin 11 (VDDIO), CS pull-ups above. Same keep-out as U301 |
| ADXL375 (U303, DNP) | ADI datasheet + soldering guidelines for MEMS inertial sensors | 0.1 uF + 1 uF at VS, 0.1 uF at VDDIO close to the pins | Pin 1 = VDD I/O, pin 6 = V_S (DS table 5). C305 (1 uF, C_S) at pin 6, C306 (100 nF, C_I/O) at pin 1. Rev A had the two swapped: fixed in the review |
| BMP581 (U401) | Bosch BMP5xy handling, soldering & mounting instructions | Keep vent free; away from heat sources and direct light; 100 nF decoupling | In the baro bar at the rim, far from the Teensy and both LDOs; foam cap over U401 + U402 |
| MS5607 (U402) | TE MS5607-02BA03 datasheet / AN520 | 100 nF close to VDD; protect from light and airflow | C403 beside it, under the same foam cap |
| TPS2116 (U201) | TI SLVSFG1A section 11 Layout | Input caps on VIN1/VIN2 and output cap on VOUT as close as possible; wide traces for the power path | C202 (+5V_LOGIC) / C201 (VUSB) under the input pins, C204/C203 on the VOUT side towards Teensy VIN (pad 48, 3 mm away). **route:** VIN path >= 0.5 mm |
| TPS7A2033 (U202) | TI datasheet layout section | CIN / COUT close to IN / OUT, GND of both caps to the GND pin | CIN | IC | COUT in one row |
| TLV75533 (U203) | TI datasheet layout section | same | CIN | IC | COUT (1 uF + 10 uF) in one row, next to J603 pin 1-2 (+3V3_RF) |
| TCA9535 (U103) | TI datasheet | 100 nF at VCC | C101 at pin 24, I2C pull-ups next to pins 22/23 |
| TPD4E05U06 (U501) | TI datasheet layout | ESD array close to the connector, before any other part | U501 on the top straight above J501 (bottom), ~6 mm; series R and PTC behind it |
| Teensy 4.1 | PJRC | VIN/VUSB trace cut on the Teensy; NAND on the bottom QSPI pads | Nothing on the core top under the module; VUSB wire pad PAD201 right at the USB end |

## Review 2026-12-08 (pinouts + decoupling distances)

Pin-to-net check of every IC footprint against its datasheet pin table (`decap_check.py` lists the nearest caps per supply pin):

| IC | Pins checked | Result |
|---|---|---|
| ICM-45686 | 5 VDDIO, 8 VDD, 6 GND, 1/12/13/14 SPI, 4 INT1, RESV 2/3/7/10/11 + INT2 open (DS: leave open or tie) | OK. C302 (VDDIO) 2.4 mm, C301 (VDD) 2.6 mm, C304 1.6 mm from pin 8 |
| BMI088 | 3 VDD, 11 VDDIO, 4 GNDA, 6 GNDIO, 7 PS = GND (SPI), 14 CSB1 acc, 5 CSB2 gyro, 15/10 SDO1/2 | OK. C303 1.4 mm, C304 1.6 mm |
| ADXL375 | 1 VDD I/O, 6 V_S, 2/4/5 GND, 3 RES (open, DS: V_S or open), 11 RES (open, DS: GND or open) | OK after the C305 / C306 swap: 2.8 / 2.2 mm |
| BMP581 | 1/10 supply, 3/8/9 GND, SPI 2/4/5/6, INT 7 | OK. C401 1.6 mm, C402 3.1 mm |
| MS5607 | 1 VDD, 2 PS = GND (SPI), 3 GND, 4+5 CSB, 6 SDO, 7 SDI, 8 SCLK | OK. C403 1.8 mm |
| TPS2116 | 1 GND, 2+7 VOUT, 3 VIN1 = +5V_LOGIC, 6 VIN2 = VUSB, 5 MODE = VIN1 (priority), 4 PR1 divider, 8 ST | OK. Caps 2.0-3.6 mm |
| TPS7A2033 / TLV75533 | 1 IN, 2 GND, 3 EN = IN, 4 NC, 5 OUT | OK. CIN/COUT 2.2-3.0 mm |
| TCA9535 | 24 VCC, 12 GND, 2/3/21 A0-A2 = GND (0x20), 22 SCL, 23 SDA, 1 INT | OK. C101 3.3 mm |
| TPD4E05U06 | 1/2/4 IO+ (TX, RX, 3V3), 3/8 GND, flow-through pins open | OK. ~6 mm above J501 (J501 is on the bottom); route ESD first, then R/PTC |

| SN74LVC1G123 (U104, rev B) | TI SCES586 sec. 10 (application) / 11 (layout) | 0.1 µF at VCC; Cext / Rext close to pins 6 / 7 | **OK.** C103 100 nF 1.4 mm from VCC pin 8; C102 (1 µF) and R104 (100k) directly right of pins 6 / 7, < 2 mm of track. |
| SN74LVC2G08 (U105, rev B) | TI SCES198 sec. 11 | 0.1 µF at VCC | **OK.** C104 100 nF straight above VCC pin 8. |
