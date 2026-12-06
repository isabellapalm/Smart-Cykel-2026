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
        self.np.write()
        self.taendt = False


ladekreds = Ladekreds(RELAE_PIN, LED_PIN, LED_INDEX)

lcd = GpioLcd(
    rs_pin=Pin(27),
    enable_pin=Pin(25),
    d4_pin=Pin(33),
    d5_pin=Pin(32),
    d6_pin=Pin(21),
    d7_pin=Pin(22),
    num_lines=4,
    num_columns=20
)


def opdater(co2):
    if co2 < CO2_GRAENSE:
        ladekreds.on()
        print(f"CO2: {co2} g/kWh -> GRØN energi -> ladekreds TÆNDT")
        groen = True
    else:
        ladekreds.off()
        print(f"CO2: {co2} g/kWh -> IKKE grøn energi -> ladekreds SLUKKET")
        groen = False

    lcd.clear()
    lcd.move_to(0, 0)
    lcd.putstr(f"CO2: {int(co2)} g/kWh")
    lcd.move_to(0, 1)
    lcd.putstr(f"Graense: {CO2_GRAENSE} g/kWh")
    lcd.move_to(0, 2)
    if groen:
        lcd.putstr("Ladekreds: TAENDT")
    else:
        lcd.putstr("Ladekreds: SLUKKET")

    return groen


print("Program starter. Ladekreds tændt:", ladekreds.taendt)

if TEST:
    antal_ok = 0
    for i in range(10):
        print(f"--- Forsøg {i + 1} af 10 ---")

        opdater(test_under[i])
        taendt_ved_groen = ladekreds.taendt
        sleep(VENTETID)

        opdater(test_over[i])
        taendt_ved_ikke_groen = ladekreds.taendt
        sleep(VENTETID)

        if taendt_ved_groen and not taendt_ved_ikke_groen:
            antal_ok = antal_ok + 1
            print(f"Forsøg {i + 1}: OK")
        else:
            print(f"Forsøg {i + 1}: FEJL")

    print(f"Godkendte forsøg: {antal_ok} af 10")
    if antal_ok >= 9:
        print("KRAV 8 OPFYLDT")
    else:
        print("KRAV 8 IKKE OPFYLDT")

    if DEMO_DEEPSLEEP:
        opdater(CO2_GRAENSE + 10)
        sleep(5)
        print("Deepsleep i 10 sekunder - programmet starter derefter forfra")
        deepsleep(10000)

else:
    while True:
        svar = requests.get(url=CO2_URL)
        data = svar.json()
        co2 = data["records"][0]["CO2Emission"]
        groen = opdater(co2)

        if groen:
            sleep(5)
        else:
            print("Ingen grøn energi - deepsleep")
            sleep(5)
            deepsleep(DEEPSLEEP_MS)
