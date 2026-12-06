"""STARK real-time motion firmware — MicroPython reference implementation.

Target class: ESP32-S3 / STM32-class MicroPython controller.

This is a commissioning scaffold, not a safety-certified controller. A
hardware-rated E-stop and energy-removal circuit must remain independent of
this firmware. The default configuration has motion disabled.

Host protocol: one JSON object per line over UART, for example:
  {"op":"hello"}
  {"op":"arm","token":"COMMISSION"}
  {"op":"heartbeat"}
  {"op":"set","joints":{"j1":0.10}}
  {"op":"stop"}

Every motion command must be followed by fresh heartbeats/commands before
COMMAND_TIMEOUT_MS expires. Commands are bounded to [-1.0, 1.0] and further
limited by each joint's max_command.
"""

import sys
import time
import ujson as json
import uasyncio as asyncio
from machine import Pin, PWM, UART, WDT

import config


class Faults:
    ESTOP_OPEN = "estop_open"
    BOARD_NOT_CONFIGURED = "board_not_configured"
    COMMAND_TIMEOUT = "command_timeout"
    HEARTBEAT_TIMEOUT = "heartbeat_timeout"
    LIMIT_ACTIVE = "limit_active"
    INVALID_COMMAND = "invalid_command"
    DRIVER_FAULT = "driver_fault"
    BOOT_INTERLOCK = "boot_interlock"


class SafeOutput:
    """Output abstraction that defaults to zero duty and disabled drivers."""

    def __init__(self, pin_no, active=1):
        self.pin = Pin(pin_no, Pin.OUT, value=0) if pin_no is not None else None
        self.active = active

    def set(self, enabled):
        if self.pin is not None:
            self.pin.value(self.active if enabled else (0 if self.active else 1))


class Joint:
    def __init__(self, spec):
        self.name = spec["name"]
        self.mode = spec.get("mode", "pwm_dir")
        self.max_command = abs(float(spec.get("max_command", 0.25)))
        self.command = 0.0
        self.position = None
        self.min_position = spec.get("min_position")
        self.max_position = spec.get("max_position")
        self.limit_min = self._input(spec.get("limit_min_pin"))
        self.limit_max = self._input(spec.get("limit_max_pin"))
        self.encoder_a = self._input(spec.get("encoder_a_pin"))
        self.encoder_b = self._input(spec.get("encoder_b_pin"))
        self.dir = Pin(spec["dir_pin"], Pin.OUT, value=0) if spec.get("dir_pin") is not None else None
        self.pwm = None
        if spec.get("pwm_pin") is not None:
            self.pwm = PWM(Pin(spec["pwm_pin"], Pin.OUT), freq=int(spec.get("pwm_freq_hz", 20000)))
            self.pwm.duty_u16(0)
        self.enable = SafeOutput(spec.get("enable_pin"), active=1)

    @staticmethod
    def _input(pin_no):
        return Pin(pin_no, Pin.IN, Pin.PULL_UP) if pin_no is not None else None

    def limit_min_active(self):
        return self.limit_min is not None and self.limit_min.value() == 0

    def limit_max_active(self):
        return self.limit_max is not None and self.limit_max.value() == 0

    def set_command(self, value):
        value = max(-1.0, min(1.0, float(value)))
        value = max(-self.max_command, min(self.max_command, value))
        if value < 0 and self.limit_min_active():
            value = 0.0
        if value > 0 and self.limit_max_active():
            value = 0.0
        self.command = value

    def stop(self):
        self.command = 0.0
        self.enable.set(False)
        if self.pwm is not None:
            self.pwm.duty_u16(0)

    def apply(self, globally_enabled):
        if not globally_enabled:
            self.stop()
            return
        self.enable.set(True)
        value = self.command
        if self.dir is not None:
            self.dir.value(1 if value >= 0 else 0)
        if self.pwm is not None:
            duty = int(min(1.0, abs(value)) * 65535)
            self.pwm.duty_u16(duty)


class StarkController:
    def __init__(self):
        self.boot_ms = time.ticks_ms()
        self.last_command_ms = self.boot_ms
        self.last_heartbeat_ms = self.boot_ms
        self.armed = False
        self.faults = set()
        self.rx_buffer = b""
        self.uart = self._make_uart()
        self.driver_gate = SafeOutput(config.DRIVER_ENABLE_PIN, config.DRIVER_ENABLE_ACTIVE)
        self.status_led = SafeOutput(config.STATUS_LED_PIN, config.STATUS_LED_ACTIVE)
        self.joints = [Joint(j) for j in config.JOINTS]
        self.wdt = WDT(timeout=config.WATCHDOG_TIMEOUT_MS)

        if not config.BOARD_CONFIGURED:
            self.faults.add(Faults.BOARD_NOT_CONFIGURED)
        if config.REQUIRE_ESTOP_HEALTHY_AT_BOOT and not self.estop_healthy():
            self.faults.add(Faults.BOOT_INTERLOCK)
        self.safe_stop()

    def _make_uart(self):
        if config.HOST_UART_TX is None or config.HOST_UART_RX is None:
            return None
        return UART(config.HOST_UART_ID, baudrate=config.HOST_UART_BAUD,
                    tx=config.HOST_UART_TX, rx=config.HOST_UART_RX)

    def estop_healthy(self):
        if config.ESTOP_NC_PIN is None:
            return False
        return Pin(config.ESTOP_NC_PIN, Pin.IN, Pin.PULL_UP).value() == 1

    def clear_transient_faults(self):
        self.faults.discard(Faults.COMMAND_TIMEOUT)
        self.faults.discard(Faults.HEARTBEAT_TIMEOUT)
        self.faults.discard(Faults.INVALID_COMMAND)

    def safe_stop(self):
        self.armed = False
        self.driver_gate.set(False)
        for joint in self.joints:
            joint.stop()
        self.status_led.set(False)

    def can_arm(self):
        if not config.BOARD_CONFIGURED:
            return False
        if not self.estop_healthy():
            self.faults.add(Faults.ESTOP_OPEN)
            return False
        if self.faults - {Faults.INVALID_COMMAND, Faults.COMMAND_TIMEOUT, Faults.HEARTBEAT_TIMEOUT}:
            return False
        return True

    def arm(self, token):
        # Change this token and use a proper commissioning process in production.
        if token != "COMMISSION":
            self.faults.add(Faults.INVALID_COMMAND)
            return False
        if not self.can_arm():
            return False
        self.clear_transient_faults()
        self.armed = True
        self.driver_gate.set(True)
        self.status_led.set(True)
        return True

    def set_joints(self, values):
        if not isinstance(values, dict):
            raise ValueError("joints must be an object")
        known = {j.name: j for j in self.joints}
        for name, value in values.items():
            if name not in known:
                raise ValueError("unknown joint: " + str(name))
            known[name].set_command(value)
        self.last_command_ms = time.ticks_ms()

    def status(self):
        now = time.ticks_ms()
        return {
            "name": "stark",
            "armed": self.armed,
            "estop_healthy": self.estop_healthy(),
            "faults": sorted(self.faults),
            "uptime_ms": time.ticks_diff(now, self.boot_ms),
            "joints": {j.name: j.command for j in self.joints},
        }

    def reply(self, payload):
        if self.uart is not None:
            self.uart.write(json.dumps(payload) + "\n")

    async def command_task(self):
        while True:
            if self.uart is not None and self.uart.any():
                self.rx_buffer += self.uart.read()
                while b"\n" in self.rx_buffer:
                    raw, self.rx_buffer = self.rx_buffer.split(b"\n", 1)
                    try:
                        message = json.loads(raw.decode().strip())
                        result = self.handle(message)
                        self.reply({"ok": True, "result": result})
                    except Exception as exc:
                        self.faults.add(Faults.INVALID_COMMAND)
                        self.reply({"ok": False, "error": str(exc), "status": self.status()})
            await asyncio.sleep_ms(5)

    def handle(self, message):
        if not isinstance(message, dict):
            raise ValueError("message must be an object")
        op = message.get("op")
        if op == "hello":
            return {"name": "stark", "firmware": "0.1.0", "status": self.status()}
        if op == "status":
            return self.status()
        if op == "heartbeat":
            self.last_heartbeat_ms = time.ticks_ms()
            return self.status()
        if op == "arm":
            return {"armed": self.arm(message.get("token")) , "status": self.status()}
        if op in ("stop", "disarm"):
            self.safe_stop()
            return self.status()
        if op == "set":
            if not self.armed:
                raise ValueError("controller is not armed")
            self.set_joints(message.get("joints", {}))
            return self.status()
        raise ValueError("unknown op")

    async def safety_task(self):
        while True:
            now = time.ticks_ms()
            if not self.estop_healthy():
                self.faults.add(Faults.ESTOP_OPEN)
                self.safe_stop()
            if time.ticks_diff(now, self.last_command_ms) > config.COMMAND_TIMEOUT_MS:
                self.faults.add(Faults.COMMAND_TIMEOUT)
                self.safe_stop()
            if time.ticks_diff(now, self.last_heartbeat_ms) > config.HOST_HEARTBEAT_TIMEOUT_MS:
                self.faults.add(Faults.HEARTBEAT_TIMEOUT)
                self.safe_stop()
            await asyncio.sleep_ms(config.CONTROL_PERIOD_MS)

    async def control_task(self):
        while True:
            enabled = self.armed and not self.faults and self.estop_healthy()
            self.driver_gate.set(enabled)
            for joint in self.joints:
                joint.apply(enabled)
            self.wdt.feed()
            await asyncio.sleep_ms(config.CONTROL_PERIOD_MS)


async def main():
    controller = StarkController()
    # Always print a boot status where a REPL/USB console is available.
    sys.stdout.write(json.dumps({"boot": True, "status": controller.status()}) + "\n")
    await asyncio.gather(controller.command_task(), controller.safety_task(), controller.control_task())


try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
