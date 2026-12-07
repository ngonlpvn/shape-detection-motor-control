"""Jetson GPIO control for the Group 5 shape detection project."""

from dataclasses import dataclass


LED_PINS = (16, 18, 25, 24, 26)
MOTOR_1_FORWARD, MOTOR_1_BACKWARD = 17, 4
MOTOR_2_FORWARD, MOTOR_2_BACKWARD = 6, 5
MOTOR_PINS = (MOTOR_1_FORWARD, MOTOR_1_BACKWARD, MOTOR_2_FORWARD, MOTOR_2_BACKWARD)
LCD_ADDRESS = 0x27

SQUARE, CYLINDER, CIRCLE = "hinh_vuong", "hinh_tru", "hinh_tron"
SHAPE_CLASSES = frozenset((SQUARE, CYLINDER, CIRCLE))


@dataclass(frozen=True)
class Output:
    label: str
    leds: tuple = ()
    motors: tuple = ()


OUTPUTS = {
    frozenset(): Output("Idle"),
    frozenset((SQUARE,)): Output("Vuong", (18,), (MOTOR_1_FORWARD,)),
    frozenset((CYLINDER,)): Output("Tru", (25, 24), (MOTOR_1_BACKWARD,)),
    frozenset((CIRCLE,)): Output("Tron", (16,), (MOTOR_1_FORWARD, MOTOR_2_BACKWARD)),
    frozenset((SQUARE, CYLINDER)): Output("Vuong-Tru", (16, 18), (MOTOR_2_FORWARD,)),
    frozenset((SQUARE, CIRCLE)): Output(
        "Vuong-Tron", (25, 24, 26), (MOTOR_1_FORWARD, MOTOR_2_FORWARD)
    ),
    frozenset((CYLINDER, CIRCLE)): Output(
        "Tru-Tron", (16, 26), (MOTOR_1_BACKWARD, MOTOR_2_FORWARD)
    ),
    SHAPE_CLASSES: Output("All", LED_PINS),
}


def output_for(labels):
    return OUTPUTS[SHAPE_CLASSES.intersection(labels)]


class JetsonController:
    def __init__(self, use_lcd=False):
        import Jetson.GPIO as gpio

        self.gpio = gpio
        self.display = None
        self.last_output = None
        self.gpio.setmode(self.gpio.BCM)
        try:
            self.gpio.setup(LED_PINS, self.gpio.OUT, initial=self.gpio.HIGH)
            self.gpio.setup(MOTOR_PINS, self.gpio.OUT, initial=self.gpio.LOW)
            if use_lcd:
                from RPi_GPIO_i2c_LCD import lcd

                self.display = lcd.HD44780(LCD_ADDRESS)
                self.display.set("NHOM 5", 1)
        except BaseException:
            self.gpio.cleanup()
            raise

    def apply(self, output):
        if output == self.last_output:
            return

        self.gpio.output(MOTOR_PINS, self.gpio.LOW)
        self.gpio.output(LED_PINS, self.gpio.HIGH)
        if output.leds:
            self.gpio.output(output.leds, self.gpio.LOW)
        if self.display is not None:
            self.display.set(output.label.ljust(20), 3)
        if output.motors:
            self.gpio.output(output.motors, self.gpio.HIGH)
        self.last_output = output

    def close(self):
        try:
            self.gpio.output(MOTOR_PINS, self.gpio.LOW)
        finally:
            self.gpio.cleanup()
