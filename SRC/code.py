import time
import board
import busio
import displayio
import i2cdisplaybus
import adafruit_adxl34x
from digitalio import DigitalInOut, Direction, Pull
import neopixel
from adafruit_display_text import label
import terminalio
from adafruit_displayio_ssd1306 import SSD1306


# ======================
# DISPLAY INIT
# ======================
displayio.release_displays()

try:
    i2c
except NameError:
    i2c = busio.I2C(board.SCL, board.SDA)

try:
    display_bus
except NameError:
    display_bus = i2cdisplaybus.I2CDisplayBus(i2c, device_address=0x3C)

try:
    display
except NameError:
    display = SSD1306(display_bus, width=128, height=64)

try:
    group
except NameError:
    group = displayio.Group()
    display.root_group = group
else:
    display.root_group = group



# ======================
# HARDWARE INIT
# ======================
try:
    accel
except NameError:
    accel = adafruit_adxl34x.ADXL345(i2c)

try:
    enc_a
except NameError:
    enc_a = DigitalInOut(board.D7)
    enc_a.direction = Direction.INPUT
    enc_a.pull = Pull.UP

try:
    enc_b
except NameError:
    enc_b = DigitalInOut(board.D8)
    enc_b.direction = Direction.INPUT
    enc_b.pull = Pull.UP

try:
    fire_button
except NameError:
    fire_button = DigitalInOut(board.D2)
    fire_button.direction = Direction.INPUT
    fire_button.pull = Pull.UP

try:
    pixel
except NameError:
    pixel = neopixel.NeoPixel(board.D10, 1, brightness=0.4)



# ======================
# 清屏函数
# ======================
def clear_group():
    global group
    group = displayio.Group()
    display.root_group = group



# ======================
# 快速火箭动画 STARTUP
# ======================
def startup_animation():
    clear_group()
    rocket = "8===D"
    
    # ★ 加速飞行 step=6
    for x in range(-30, 140, 6):
        clear_group()
        rocket_label = label.Label(terminalio.FONT, text=rocket, color=0xFFFFFF)
        rocket_label.x = int(x)
        rocket_label.y = 28
        group.append(rocket_label)
        display.refresh()
        time.sleep(0.005) # ★ 更快刷新

    time.sleep(0.08)
    clear_group()
    title = label.Label(terminalio.FONT, text="SPACESHIP", color=0xFFFFFF)
    title.x = 20
    title.y = 30
    group.append(title)
    display.refresh()

    time.sleep(0.7)
    clear_group()



# ======================
# DIFFICULTY
# ======================
diff_options = ["EASY", "MEDIUM", "HARD"]
difficulty_index = 0
last_a = enc_a.value
last_b = enc_b.value

def update_encoder():
    global difficulty_index, last_a, last_b
    a = enc_a.value
    b = enc_b.value

    if a != last_a:
        if b != a:
            difficulty_index += 1
        else:
            difficulty_index -= 1
        difficulty_index = max(0, min(2, difficulty_index))

    last_a = a
    last_b = b

def difficulty_menu():
    pixel.fill((0,0,255))
    while True:
        update_encoder()
        clear_group()

        for i, item in enumerate(diff_options):
            prefix = "> " if i == difficulty_index else "  "
            t = label.Label(terminalio.FONT, text=prefix + item, color=0xFFFFFF)
            t.x = 15
            t.y = 15 + 15*i
            group.append(t)

        display.refresh()
        time.sleep(0.05)

        if not fire_button.value:
            time.sleep(0.3)
            clear_group()
            break

    pixel.fill((0,0,0))



# ======================
# ENEMY
# ======================
def spawn_enemies():
    return [[i * 20 + 5, 0] for i in range(6)]



# ======================
# SHOW ENDING
# ======================
def show_victory():
    clear_group()
    msg = label.Label(terminalio.FONT, text="VICTORY!", color=0x00FF00)
    msg.x = 25
    msg.y = 30
    group.append(msg)
    display.refresh()
    time.sleep(1)

    for _ in range(4):
        pixel.fill((0,255,0))
        time.sleep(0.15)
        pixel.fill((0,0,0))
        time.sleep(0.15)

    clear_group()


def show_fail():
    clear_group()

    msg = label.Label(terminalio.FONT, text="GAME OVER!", color=0xFFFFFF)
    msg.x = 15
    msg.y = 30
    group.append(msg)
    display.refresh()

    time.sleep(1)

    for _ in range(6):
        pixel.fill((255,0,0))
        time.sleep(0.15)
        pixel.fill((0,0,0))
        time.sleep(0.15)

    clear_group()



# ======================
# GAME CORE
# ======================
def game():
    base_speed = [0.4, 0.8, 1.2][difficulty_index]
    win_target = [2, 3, 4][difficulty_index]
    score = 0
    level = 1

    while True:
        enemies = spawn_enemies()
        bullet = None
        enemy_speed = base_speed + (level - 1) * 0.10  

        while True:
            x, y, z = accel.acceleration
            px = max(0, min((x + 10) * (128 / 20), 120))

            if not fire_button.value and bullet is None:
                bullet = [int(px), 52]
                pixel.fill((255, 255, 255))

            if bullet:
                bullet[1] -= 2
                if bullet[1] < 0:
                    bullet = None
                    pixel.fill((0, 0, 0))

            for e in enemies:
                e[1] += enemy_speed

            for e in enemies:
                if e[1] > 54:
                    return "fail"

            if bullet:
                for e in enemies:
                    if abs(bullet[0] - e[0]) < 6 and abs(bullet[1] - e[1]) < 8:
                        enemies.remove(e)
                        bullet = None
                        score += 1
                        pixel.fill((0, 255, 0))
                        break

            if score >= win_target:
                return "victory"

            if len(enemies) == 0:
                level += 1
                if level > 10:
                    level = 10
                break

            clear_group()

            sc = label.Label(terminalio.FONT, text=f"SCORE:{score}/{win_target}", color=0xFFFFFF)
            sc.x = 0
            sc.y = 8
            group.append(sc)

            lv = label.Label(terminalio.FONT, text=f"LV:{level}/10", color=0xFFFF00)
            lv.x = 70
            lv.y = 8
            group.append(lv)

            pl = label.Label(terminalio.FONT, text="^", color=0xFFFF00)
            pl.x = int(px)
            pl.y = 52
            group.append(pl)

            if bullet:
                bl = label.Label(terminalio.FONT, text="|", color=0x00FF00)
                bl.x = int(bullet[0])
                bl.y = int(bullet[1])
                group.append(bl)

            for e in enemies:
                en = label.Label(terminalio.FONT, text="O", color=0xFFFFFF)
                en.x = int(e[0])
                en.y = int(e[1])
                group.append(en)

            display.refresh()
            time.sleep(0.03)



# ======================
# MAIN LOOP
# ======================
while True:
    startup_animation()
    difficulty_menu()
    result = game()

    if result == "victory":
        show_victory()
    else:
        show_fail()
