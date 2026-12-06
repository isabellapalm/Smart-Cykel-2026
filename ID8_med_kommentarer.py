import requests
from machine import Pin, deepsleep
from neopixel import NeoPixel
from gpio_lcd import GpioLcd
from time import sleep

# KRAV ID 8 - GRØN OPLADNING 
#
# Programmet måler, om strømmen er grøn (lav CO2-udledning):
# Grøn strøm: LED4 lyser grøn og ladekredsen tændes
# Ikke grøn strøm: LED4 lyser rød og ladekredsen slukkes
# Status vises på LED4 (NeoPixel), på LCD-skærmen og i shell

# OBS: Filen skal gemmes på ESP32 med navnet main.py

# INDSTILLINGER
TEST = True             # True = accepttest med opfundne tal, False = rigtige tal fra internettet
CO2_GRAENSE = 50        # Under 50 g CO2 pr. kWh = grøn strøm
RELAE_PIN = 14          # Pin der styrer ladekredsen (relæet)
LED_PIN = 26            # Pin til NeoPixel-lysdioderne
LED_INDEX = 0           # Hvilken NeoPixel-lysdiode der er LED4 (man tæller fra 0)
VENTETID = 2            # Sekunder mellem hvert skift i testen
DEEPSLEEP_MS = 60000    # Dvale i LIVE-mode: 60000 millisekunder = 60 sekunder
DEMO_DEEPSLEEP = False  # True = testen viser deepsleep til sidst

# Internetadresse til den nyeste CO2-måling (limit=1 = kun den nyeste)
BASE_URL = "https://api.energidataservice.dk/dataset/"
FILTER = "&filter=%7B%22PriceArea%22%3A%5B%22DK2%22%5D%7D"
CO2_URL = f"{BASE_URL}CO2Emis?limit=1{FILTER}"

# Testtal: hvert forsøg har ét tal UNDER grænsen (grøn) og ét tal OVER (ikke grøn)
test_under = [30, 20, 45, 10, 49, 35, 25, 40, 5, 48]
test_over = [60, 80, 55, 70, 51, 65, 90, 75, 100, 52]

# KLASSE
# En klasse er en "skabelon" til en ting i programmet.
# Her er tingen ladekredsen med LED4: den husker, om den er tændt,og den kan tændes (on) og slukkes (off)

class Ladekreds:
    # __init__ kører automatisk én gang, når ladekredsen oprettes
    def __init__(self, relae_pin, led_pin, led_index):
        self.relae = Pin(relae_pin, Pin.OUT)          # Pin.OUT = ESP32 sender strøm ud til relæet
        self.np = NeoPixel(Pin(led_pin, Pin.OUT), 2)  # 2 NeoPixel-lysdioder i serie
        self.led_index = led_index
        self.off()                                    # Start ALTID slukket (sikkert efter deepsleep)

    def on(self):
        self.relae.on()                               # Ladekreds tændes
        self.np[self.led_index] = (0, 255, 0)         # Farve = (rød, grøn, blå): grøn
        self.np.write()                               # Send farven til lysdioden
        self.taendt = True                            # Husk at ladekredsen er tændt

    def off(self):
        self.relae.off()                              # Ladekreds slukkes
        self.np[self.led_index] = (255, 0, 0)         # Rød
        self.np.write()
        self.taendt = False                           # Husk at ladekredsen er slukket


# Opret ladekredsen ud fra klassen
ladekreds = Ladekreds(RELAE_PIN, LED_PIN, LED_INDEX)

# LCD-skærmen. Tallene er de pins, skærmen er koblet til på Educaboardet
lcd = GpioLcd(
    rs_pin=Pin(27),
    enable_pin=Pin(25),
    d4_pin=Pin(33),
    d5_pin=Pin(32),
    d6_pin=Pin(21),
    d7_pin=Pin(22),
    num_lines=4,         # Skærmen har 4 linjer
    num_columns=20       # 20 tegn på hver linje
)


# FUNKTION
# Afgør om strømmen er grøn, tænder/slukker ladekredsen og viser status
# Giver True tilbage, hvis strømmen er grøn
def opdater(co2):
    if co2 < CO2_GRAENSE:             # Under grænsen = grøn strøm
        ladekreds.on()
        print(f"CO2: {co2} g/kWh -> GRØN energi -> ladekreds TÆNDT")
        groen = True
    else:                             # Over grænsen = ikke grøn strøm
        ladekreds.off()
        print(f"CO2: {co2} g/kWh -> IKKE grøn energi -> ladekreds SLUKKET")
        groen = False

    # Vis status på LCD-skærmen (linjerne tælles fra 0 til 3)
    lcd.clear()                                   # Slet gammel tekst først
    lcd.move_to(0, 0)                             # Gå til linje 0, første plads
    lcd.putstr(f"CO2: {int(co2)} g/kWh")          # Målingen som helt tal
    lcd.move_to(0, 1)
    lcd.putstr(f"Graense: {CO2_GRAENSE} g/kWh")
    lcd.move_to(0, 2)
    if groen:
        lcd.putstr("Ladekreds: TAENDT")
    else:
        lcd.putstr("Ladekreds: SLUKKET")

    return groen


# HOVEDPROGRAM
# Skrives hver gang ESP32 starter (også efter deepsleep): skal altid vise False
print("Program starter. Ladekreds tændt:", ladekreds.taendt)

if TEST:
    # ACCEPTTEST: 10 forsøg. Hvert forsøg går først UNDER og så OVER grænsen
    antal_ok = 0
    for i in range(10):
        print(f"--- Forsøg {i + 1} af 10 ---")

        opdater(test_under[i])
        taendt_ved_groen = ladekreds.taendt        # Skal være True
        sleep(VENTETID)

        opdater(test_over[i])
        taendt_ved_ikke_groen = ladekreds.taendt   # Skal være False
        sleep(VENTETID)

        # Godkendt, hvis ladekredsen var tændt ved grøn OG slukket ved ikke grøn
        if taendt_ved_groen and not taendt_ved_ikke_groen:
            antal_ok = antal_ok + 1
            print(f"Forsøg {i + 1}: OK")
        else:
            print(f"Forsøg {i + 1}: FEJL")

    # Kravet: mindst 9 ud af 10 forsøg skal gå godt
    print(f"Godkendte forsøg: {antal_ok} af 10")
    if antal_ok >= 9:
        print("KRAV 8 OPFYLDT")
    else:
        print("KRAV 8 IKKE OPFYLDT")

    # Valgfri demo af deepsleep
    if DEMO_DEEPSLEEP:
        opdater(CO2_GRAENSE + 10)     # Et tal over grænsen = ikke grøn strøm
        sleep(5)
        print("Deepsleep i 10 sekunder - programmet starter derefter forfra")
        deepsleep(10000)

else:
    # Hent nyeste CO2-måling fra internettet
    while True:
        svar = requests.get(url=CO2_URL)           # Spørg Energi Data Service
        data = svar.json()                         # Omsæt svaret til noget Python kan læse
        co2 = data["records"][0]["CO2Emission"]    # Find CO2-tallet i svaret
        groen = opdater(co2)

        if groen:
            sleep(5)                  # Grøn strøm: ESP32 er vågen, ladekreds tændt, tjek igen om 5 sek.
        else:
            # Ikke grøn strøm: ladekreds er slukket, så ESP32 kan sove og spare batteri
            # Efter 60 sek. starter programmet forfra og måler igen
            print("Ingen grøn energi - deepsleep")
            sleep(5)                  # Tid til at se den røde lysdiode
            deepsleep(DEEPSLEEP_MS)