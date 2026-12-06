"""Stark board configuration.

Edit this file for the selected controller board and actuator drivers.
The firmware refuses to enable motion until BOARD_CONFIGURED is True.
Do not copy pin numbers from this template into a real machine without
checking the board schematic and driver datasheets.
"""

# Deliberate commissioning interlock.
BOARD_CONFIGURED = False

# UART used for the host command link. Adjust for the selected board.
HOST_UART_ID = 1
HOST_UART_BAUD = 115200
HOST_UART_TX = None       # replace with a validated GPIO number
HOST_UART_RX = None       # replace with a validated GPIO number

# Hardware safety inputs/outputs. These are intentionally undefined.
# E-stop should be a hardware-rated, normally-closed safety chain in the
# real installation; this input is only a permissive/monitoring signal.
ESTOP_NC_PIN = None       # input reads 1 only when safety chain is healthy
DRIVER_ENABLE_PIN = None  # output to driver enable gate; active level below
DRIVER_ENABLE_ACTIVE = 1

# Optional status LED.
STATUS_LED_PIN = None
STATUS_LED_ACTIVE = 1

# Joint channels. Extend or replace for the actual driver topology.
# mode: "pwm_dir" for a generic brushed/servo-like interface, or "step_dir".
# The default is intentionally empty so no output can move an actuator.
JOINTS = [
    # {
    #     "name": "j1",
    #     "mode": "pwm_dir",
    #     "pwm_pin": 12,
    #     "dir_pin": 13,
    #     "enable_pin": None,       # optional per-driver enable
    #     "limit_min_pin": 14,      # optional N.C. limit input
    #     "limit_max_pin": 15,
    #     "encoder_a_pin": None,    # optional quadrature input
    #     "encoder_b_pin": None,
    #     "pwm_freq_hz": 20000,
    #     "max_command": 0.25,      # commissioning speed limit [-1..1]
    #     "min_position": None,
    #     "max_position": None,
    # },
]

# Control and safety timing.
CONTROL_PERIOD_MS = 10          # 100 Hz supervisory loop
COMMAND_TIMEOUT_MS = 250        # no fresh command => safe stop
HOST_HEARTBEAT_TIMEOUT_MS = 1000
WATCHDOG_TIMEOUT_MS = 2000

# Safe behavior on all faults.
SAFE_PWM_DUTY = 0
REQUIRE_ESTOP_HEALTHY_AT_BOOT = True
