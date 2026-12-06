"""Stack connector pinout Power/IO <-> Core (shared by both board generators; pin n mates pin n)."""
J601 = ["+5V_LOGIC", "GND", "PWM1", "PWM2", "PWM3", "PWM4", "PWM5", "PWM6", "PWM7", "PWM8",
        "SERVO_EN_A", "SERVO_EN_B", "PG_SERVO", "ARM_STATUS", "VBAT_SENSE"]
J602 = ["+5V_LOGIC", "GND", "I2C_SDA", "I2C_SCL", "INA_ALERT", "CAN_TX", "CAN_RX", "UART_TX", "UART_RX", "EXP_INT",
        "GND", "EXP_SPI_SCK", "EXP_SPI_MOSI", "EXP_SPI_MISO", "EXP_SPI_CS"]
