import requests
from machine import Pin, deepsleep
from neopixel import NeoPixel
from gpio_lcd import GpioLcd
from time import sleep

TEST = True
CO2_GRAENSE = 50
RELAE_PIN = 14
LED_PIN = 26
LED_INDEX = 0
VENTETID = 2
DEEPSLEEP_MS = 60000
DEMO_DEEPSLEEP = False

BASE_URL = "https://api.energidataservice.dk/dataset/"
FILTER = "&filter=%7B%22PriceArea%22%3A%5B%22DK2%22%5D%7D"
CO2_URL = f"{BASE_URL}CO2Emis?limit=1{FILTER}"

test_under = [30, 20, 45, 10, 49, 35, 25, 40, 5, 48]
test_over = [60, 80, 55, 70, 51, 65, 90, 75, 100, 52]


class Ladekreds:
    def __init__(self, relae_pin, led_pin, led_index):
        self.relae = Pin(relae_pin, Pin.OUT)
        self.np = NeoPixel(Pin(led_pin, Pin.OUT), 2)
        self.led_index = led_index
        self.off()

    def on(self):
        self.relae.on()
        self.np[self.led_index] = (0, 255, 0)
        self.np.write()
        self.taendt = True

    def off(self):
        self.relae.off()
        self.np[self.led_index] = (255, 0, 0)