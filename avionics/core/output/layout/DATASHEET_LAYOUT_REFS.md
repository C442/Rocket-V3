# Core board: datasheet layout references (placement stage)

What each IC's datasheet / app note asks for, and how the placement handles it. Routing rules for the next step are marked **route**.

| IC | Source | Recommendation | Placement |
|---|---|---|---|
| ICM-45686 (U301) | TDK AN-000393 IMU PCB design and MEMS assembly guidelines; DS ICM-45686 | 100 nF on VDD and VDDIO right at the pins; no traces or vias under the package; keep away from board stress points (screws, connectors, board edge) and heat | C301/C302 directly below pins 5/8; IMU row between the holes, ~14 mm from the roll axis, away from all regulators. **route:** keep-out under U301/U302/U303 on F.Cu and In2, solid GND on In1 |
| BMI088 (U302) | Bosch BMI08x design guide / BMI088 datasheet (handling, soldering, mounting) | 100 nF on VDD and VDDIO; no vias / copper features under the sensor; avoid mechanical stress | C303 at pin 3 (VDD), C304 at pin 11 (VDDIO), CS pull-ups above. Same keep-out as U301 |
| ADXL375 (U303, DNP) | ADI datasheet + soldering guidelines for MEMS inertial sensors | 0.1 uF + 1 uF at VS, 0.1 uF at VDDIO close to the pins | C305 (VS 1 uF) at pin 1, C306 (VDDIO) at pin 6 |
| BMP581 (U401) | Bosch BMP5xy handling, soldering & mounting instructions | Keep vent free; away from heat sources and direct light; 100 nF decoupling | In the baro bar at the rim, far from the Teensy and both LDOs; foam cap over U401 + U402 |
| MS5607 (U402) | TE MS5607-02BA03 datasheet / AN520 | 100 nF close to VDD; protect from light and airflow | C403 beside it, under the same foam cap |
| TPS2116 (U201) | TI SLVSFG1A section 11 Layout | Input caps on VIN1/VIN2 and output cap on VOUT as close as possible; wide traces for the power path | C202 (+5V_LOGIC) / C201 (VUSB) under the input pins, C204/C203 on the VOUT side towards Teensy VIN (pad 48, 3 mm away). **route:** VIN path >= 0.5 mm |
| TPS7A2033 (U202) | TI datasheet layout section | CIN / COUT close to IN / OUT, GND of both caps to the GND pin | CIN | IC | COUT in one row |
| TLV75533 (U203) | TI datasheet layout section | same | CIN | IC | COUT (1 uF + 10 uF) in one row, next to J603 pin 1-2 (+3V3_RF) |
| TCA9535 (U103) | TI datasheet | 100 nF at VCC | C101 at pin 24, I2C pull-ups next to pins 22/23 |
| TPD4E05U06 (U501) | TI datasheet layout | ESD array close to the connector, before any other part | U501 on the top straight above J501 (bottom), ~6 mm; series R and PTC behind it |
| Teensy 4.1 | PJRC | VIN/VUSB trace cut on the Teensy; NAND on the bottom QSPI pads | Nothing on the core top under the module; VUSB wire pad PAD201 right at the USB end |
