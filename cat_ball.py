# created 28th november 26. full-screen bouncing toy for a cat: a ball, fish or spider
# bounces around the screen and gets faster over time. reason: to keep the cat busy and playing.
#
# updated 28th november 26. SPACE sends the toy off in a random direction. reason: makes it less predictable for the cat.
# updated 28th november 26. added made-in-code sounds: a "boing" on every wall bounce, and every few seconds a
# random bird chirp, mouse squeak or trill. reason: high-pitched prey sounds catch a cat's attention.
# updated 28th november 26. DOWN slows the toy (by 100, never below 50). reason: lets you calm it down for the cat.
# updated 28th november 26. LEFT now gives a random direction (same as SPACE); only RIGHT changes shape. reason: user request.
# updated 28th november 26. big feature update, rewritten around a Toy class so there can be several toys:
#   prey moves (dash / freeze), hide & peek at the screen edges, tap/click a toy to "catch" it (squeak, sparkles,
#   it runs away, catches counted), per-shape motion (fish sways, spider scuttles, laser jitters and darts),
#   new laser-dot shape, more/fewer toys, auto mode that naps after 10 minutes, mute + volume, backgrounds.
#   reason: user picked ideas 1-9 to make the toy more engaging for the cat.
#
# controls:
#   UP / DOWN = faster / slower        SPACE or LEFT = random direction    RIGHT = next shape (ball/fish/spider/laser)
#   A = prey moves on/off              S = hide & peek on/off             D / F = more / fewer toys
#   G = auto mode on/off (naps after 10 min)                              H = mute    J / K = volume down / up
#   L = next background                mouse click or screen tap = catch  ESC = quit
# needs: pip install pygame-ce   (or plain pygame)

import math
import random
from array import array

import pygame

START_SPEED = 300      # pixels per second
SPEED_GROWTH = 8       # pixels per second added every second
UP_BOOST = 100         # added each time UP is pressed
MAX_SPEED = 2500
MIN_SPEED = 50         # DOWN won't go slower than this
SIZE = 45              # radius of the toy
SHAPES = ["ball", "fish", "spider", "laser"]
BACKGROUNDS = ["plain", "grass", "pond", "web"]
BG = (15, 15, 25)      # dark background so the toy stands out
RATE = 44100           # sound sample rate
CALL_GAP = (2.0, 5.0)  # seconds between attract sounds (random in this range)
MAX_TOYS = 6
DASH_TIME = (0.6, 2.0)     # prey mode: how long a dash lasts
FREEZE_TIME = (0.4, 1.5)   # prey mode: how long it freezes (the pounce moment)
HIDE_GAP = (8.0, 15.0)     # hide mode: seconds between hides
HIDDEN_TIME = (1.0, 3.0)   # hide mode: seconds spent off screen before peeking
OUT = SIZE * 2.2           # how far past the edge counts as fully hidden
FLEE_TIME = 1.0            # seconds a caught toy runs away at extra speed
AUTO_MINUTES = 10          # auto mode stops for a nap after this long
AUTO_GAP = (5.0, 12.0)     # auto mode: seconds between random changes


# ---------- sounds ----------

def make_sound(parts, volume=0.5):
    # parts: list of (start_hz, end_hz, seconds, wobble_hz); wobble_hz 0 = clean sweep.
    # a start_hz of 0 makes silence (a gap). each part fades out quickly, like a real chirp.
    samples = array("h")
    for start, end, dur, wobble in parts:
        n = int(RATE * dur)
        phase = 0.0
        for i in range(n):
            k = i / n
            freq = start + (end - start) * k
            if wobble:
                freq += math.sin(2 * math.pi * wobble * i / RATE) * start * 0.08
            phase += 2 * math.pi * freq / RATE
            fade = min(1.0, i / (RATE * 0.003)) * (1 - k) ** 1.5  # quick attack, fast decay
            samples.append(int(math.sin(phase) * fade * volume * 32767) if start else 0)
    return pygame.mixer.Sound(buffer=samples.tobytes())


def make_sounds():
    bounce = make_sound([(700, 200, 0.09, 0)], volume=0.4)
    attract = [
        # bird chirps: fast upward sweeps
        make_sound([(2500, 4500, 0.05, 0), (0, 0, 0.04, 0)] * 3),
        # mouse squeaks: high, wobbly
        make_sound([(3200, 3600, 0.12, 25), (0, 0, 0.08, 0), (3400, 3000, 0.10, 25)]),
        # trill: fast fluttering high note
        make_sound([(3000, 3300, 0.35, 30)]),
        # cricket-like clicks
        make_sound([(4500, 4500, 0.015, 0), (0, 0, 0.03, 0)] * 6),
    ]
    catch = make_sound([(2800, 4200, 0.08, 40), (4200, 3000, 0.12, 40)], volume=0.6)
    return bounce, attract, catch


# ---------- backgrounds (drawn once at start) ----------

def make_backgrounds(w, h):
    rnd = random.Random(7)  # fixed seed so the scenes look the same every run
    plain = pygame.Surface((w, h))
    plain.fill(BG)

    grass = pygame.Surface((w, h))
    grass.fill((10, 28, 16))
    for x in range(0, w, 5):
        height = rnd.uniform(40, 160)
        colour = (rnd.randint(25, 55), rnd.randint(80, 130), rnd.randint(25, 45))
        pygame.draw.line(grass, colour, (x, h), (x + rnd.uniform(-20, 20), h - height), 3)

    pond = pygame.Surface((w, h))
    pond.fill((8, 24, 50))
    for _ in range(25):
        cx, cy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(30, 120)
        pygame.draw.ellipse(pond, (22, 55, 95), (cx - r, cy - r * 0.4, r * 2, r * 0.8), 2)
    for _ in range(6):
        cx, cy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(30, 55)
        pygame.draw.circle(pond, (20, 70, 40), (cx, cy), r)
        pygame.draw.polygon(pond, (8, 24, 50), [(cx, cy), (cx + r, cy - r * 0.3), (cx + r, cy + r * 0.3)])

    web = pygame.Surface((w, h))
    web.fill((12, 12, 18))
    cx, cy = w / 2, h / 2
    reach = math.hypot(w, h) / 2
    angles = [i * 2 * math.pi / 14 for i in range(14)]
    for a in angles:
        pygame.draw.line(web, (55, 55, 68), (cx, cy), (cx + math.cos(a) * reach, cy + math.sin(a) * reach), 1)
    r = 50
    while r < reach:
        pts = [(cx + math.cos(a) * r, cy + math.sin(a) * r) for a in angles]
        pygame.draw.polygon(web, (45, 45, 58), pts, 1)
        r += 55

    return {"plain": plain, "grass": grass, "pond": pond, "web": web}


# ---------- drawing the toys ----------

def draw_ball(screen, x, y):
    # yellow and blue are colours cats see well
    pygame.draw.circle(screen, (255, 220, 0), (x, y), SIZE)
    pygame.draw.circle(screen, (40, 120, 255), (x, y), SIZE, 8)


def draw_fish(screen, x, y, angle, t):
    # draw the fish pointing right, then turn it to face the way it is moving
    surf = pygame.Surface((SIZE * 4, SIZE * 4), pygame.SRCALPHA)
    c = SIZE * 2
    wag = math.sin(t * 15) * SIZE * 0.3
    pygame.draw.ellipse(surf, (255, 150, 0), (c - SIZE * 1.2, c - SIZE * 0.6, SIZE * 2.4, SIZE * 1.2))
    tail = [(c - SIZE * 1.0, c), (c - SIZE * 1.9, c - SIZE * 0.7 + wag), (c - SIZE * 1.9, c + SIZE * 0.7 + wag)]
    pygame.draw.polygon(surf, (40, 120, 255), tail)
    pygame.draw.circle(surf, (255, 255, 255), (c + SIZE * 0.6, c - SIZE * 0.15), SIZE * 0.2)
    pygame.draw.circle(surf, (0, 0, 0), (c + SIZE * 0.65, c - SIZE * 0.15), SIZE * 0.1)
    surf = pygame.transform.rotate(surf, -math.degrees(angle))
    screen.blit(surf, surf.get_rect(center=(x, y)))


def draw_spider(screen, x, y, t):
    body = (30, 30, 30)
    leg_colour = (230, 230, 230)
    for side in (-1, 1):
        for i in range(4):
            wiggle = math.sin(t * 20 + i * 1.5) * 0.25
            a = math.radians(-50 + i * 33) + wiggle
            knee = (x + side * math.cos(a) * SIZE * 1.1, y + math.sin(a) * SIZE * 1.1 - SIZE * 0.4)
            foot = (x + side * math.cos(a) * SIZE * 1.8, y + math.sin(a) * SIZE * 1.8 + SIZE * 0.3)
            pygame.draw.line(screen, leg_colour, (x, y), knee, 5)
            pygame.draw.line(screen, leg_colour, knee, foot, 5)
    pygame.draw.circle(screen, body, (x, y + SIZE * 0.2), SIZE * 0.7)
    pygame.draw.circle(screen, body, (x, y - SIZE * 0.6), SIZE * 0.4)
    pygame.draw.circle(screen, (255, 0, 0), (x - SIZE * 0.15, y - SIZE * 0.7), SIZE * 0.1)
    pygame.draw.circle(screen, (255, 0, 0), (x + SIZE * 0.15, y - SIZE * 0.7), SIZE * 0.1)
    pygame.draw.circle(screen, (255, 255, 255), (x, y + SIZE * 0.2), SIZE * 0.7, 3)


def draw_laser(screen, x, y):
    # small bright dot with a soft glow, like a laser pointer
    pygame.draw.circle(screen, (110, 0, 0), (x, y), 18)
    pygame.draw.circle(screen, (220, 0, 0), (x, y), 11)
    pygame.draw.circle(screen, (255, 140, 140), (x, y), 5)


# ---------- one toy ----------

class Toy:
    # states: move, freeze (prey pause), leave (heading off screen), hidden, peek, enter (coming back in)

    def __init__(self, w, h):
        self.x = random.uniform(SIZE, w - SIZE)
        self.y = random.uniform(SIZE, h - SIZE)
        self.turn()
        self.state = "move"
        self.timer = random.uniform(*DASH_TIME)
        self.hide_in = random.uniform(*HIDE_GAP)
        self.flee = 0.0
        self.phase = random.uniform(0, 10)  # so several toys don't wiggle in step

    def turn(self, angle=None):
        if angle is None:
            angle = random.uniform(0, 2 * math.pi)
        self.dx, self.dy = math.cos(angle), math.sin(angle)

    def visible(self):
        return self.state != "hidden"

    def start_leave(self, w, h):
        # run straight off the nearest edge
        edges = {(-1, 0): self.x, (1, 0): w - self.x, (0, -1): self.y, (0, 1): h - self.y}
        self.dx, self.dy = min(edges, key=edges.get)
        self.state = "leave"

    def start_peek(self, w, h):
        # pick a random spot on a random edge; nx, ny point into the screen
        side = random.choice("lrtb")
        if side == "l":
            self.ex, self.ey, self.nx, self.ny = 0, random.uniform(SIZE * 2, h - SIZE * 2), 1, 0
        elif side == "r":
            self.ex, self.ey, self.nx, self.ny = w, random.uniform(SIZE * 2, h - SIZE * 2), -1, 0
        elif side == "t":
            self.ex, self.ey, self.nx, self.ny = random.uniform(SIZE * 2, w - SIZE * 2), 0, 0, 1
        else:
            self.ex, self.ey, self.nx, self.ny = random.uniform(SIZE * 2, w - SIZE * 2), h, 0, -1
        self.state = "peek"
        self.timer = 0.0
        self.dx, self.dy = self.nx, self.ny  # so the fish faces inward

    def peek_amount(self):
        # 0 = fully hidden, 1 = peeking. slide in, look, slide out, wait, then come in for real
        p = self.timer
        if p < 0.5:
            return p / 0.5
        if p < 1.5:
            return 1.0
        if p < 2.0:
            return 1 - (p - 1.5) / 0.5
        return 0.0

    def catch(self, tx, ty):
        # run away from where it was tapped
        if self.state in ("move", "freeze"):
            self.turn(math.atan2(self.y - ty, self.x - tx) + random.uniform(-0.4, 0.4))
            self.state = "move"
            self.timer = random.uniform(*DASH_TIME)
        self.flee = FLEE_TIME

    def update(self, dt, t, speed, shape, prey, hide, w, h):
        # returns True if it bounced off a wall
        self.flee = max(0.0, self.flee - dt)

        if self.state == "hidden":
            self.timer -= dt
            if self.timer <= 0:
                self.start_peek(w, h)
            return False

        if self.state == "peek":
            self.timer += dt
            if self.timer >= 2.8:
                self.state = "enter"
                self.turn(math.atan2(self.ny, self.nx) + random.uniform(-0.6, 0.6))
            k = -OUT + self.peek_amount() * (OUT + SIZE * 0.3)
            self.x, self.y = self.ex + self.nx * k, self.ey + self.ny * k
            return False

        # prey mode: dash, freeze, dash...
        if self.state in ("move", "freeze"):
            if prey:
                self.timer -= dt
                if self.timer <= 0:
                    if self.state == "move":
                        self.state, self.timer = "freeze", random.uniform(*FREEZE_TIME)
                    else:
                        self.state, self.timer = "move", random.uniform(*DASH_TIME)
                        if random.random() < 0.5:
                            self.turn()
            elif self.state == "freeze":
                self.state = "move"
            if hide:
                self.hide_in -= dt
                if self.hide_in <= 0:
                    self.hide_in = random.uniform(*HIDE_GAP)
                    self.start_leave(w, h)

        # how fast this toy goes right now
        mult = 0.0 if self.state == "freeze" else 1.0
        if self.flee > 0:
            mult = 2.5
        if shape == "spider":
            mult *= 1.7 if math.sin(t * 5 + self.phase) > 0 else 0.15  # scuttle in bursts
        if shape == "laser" and random.random() < dt * 0.8:
            self.turn()  # lasers dart off suddenly
        if self.state in ("leave", "enter"):
            mult = max(mult, 1.0)

        self.x += self.dx * speed * mult * dt
        self.y += self.dy * speed * mult * dt

        if self.state == "leave":
            if self.x < -OUT or self.x > w + OUT or self.y < -OUT or self.y > h + OUT:
                self.state, self.timer = "hidden", random.uniform(*HIDDEN_TIME)
            return False
        if self.state == "enter":
            if SIZE <= self.x <= w - SIZE and SIZE <= self.y <= h - SIZE:
                self.state, self.timer = "move", random.uniform(*DASH_TIME)
            return False

        # bounce off the edges
        bounced = False
        if self.x < SIZE:
            self.x, self.dx, bounced = SIZE, abs(self.dx), True
        elif self.x > w - SIZE:
            self.x, self.dx, bounced = w - SIZE, -abs(self.dx), True
        if self.y < SIZE:
            self.y, self.dy, bounced = SIZE, abs(self.dy), True
        elif self.y > h - SIZE:
            self.y, self.dy, bounced = h - SIZE, -abs(self.dy), True
        return bounced

    def draw(self, screen, shape, t):
        if not self.visible():
            return
        x, y = self.x, self.y
        if shape == "ball":
            draw_ball(screen, x, y)
        elif shape == "fish":
            # sway side to side as it swims
            sway = math.sin(t * 4 + self.phase) * SIZE * 0.4
            draw_fish(screen, x - self.dy * sway, y + self.dx * sway, math.atan2(self.dy, self.dx), t + self.phase)
        elif shape == "spider":
            draw_spider(screen, x, y, t + self.phase)
        else:
            draw_laser(screen, x + random.uniform(-2, 2), y + random.uniform(-2, 2))


# ---------- main loop ----------

def main():
    pygame.mixer.pre_init(RATE, -16, 1, 512)  # mono 16-bit, matches make_sound
    pygame.init()
    bounce_sound, attract_sounds, catch_sound = make_sounds()
    all_sounds = [bounce_sound, catch_sound] + attract_sounds
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Cat Ball")
    pygame.mouse.set_visible(False)
    w, h = screen.get_size()
    backgrounds = make_backgrounds(w, h)
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 26)
    big_font = pygame.font.SysFont(None, 80)

    toys = [Toy(w, h)]
    toys[0].x, toys[0].y = w / 2, h / 2
    speed = START_SPEED
    shape = 0
    scene = 0
    prey = True
    hide = True
    volume, muted = 0.7, False
    auto, auto_end, next_auto = False, 0.0, 0.0
    napping = False
    catches = 0
    sparkles = []  # [x, y, vx, vy, life, colour]
    next_call = random.uniform(*CALL_GAP)
    t = 0.0

    def apply_volume():
        for s in all_sounds:
            s.set_volume(0 if muted else volume)

    apply_volume()

    running = True
    while running:
        dt = clock.tick(60) / 1000
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                key = event.key
                if key == pygame.K_ESCAPE:
                    running = False
                elif napping:
                    napping = False  # any other key wakes it up
                elif key == pygame.K_UP:
                    speed = min(speed + UP_BOOST, MAX_SPEED)
                elif key == pygame.K_DOWN:
                    speed = max(speed - UP_BOOST, MIN_SPEED)
                elif key in (pygame.K_SPACE, pygame.K_LEFT):
                    for toy in toys:
                        if toy.state in ("move", "freeze"):
                            toy.turn()
                elif key == pygame.K_RIGHT:
                    shape = (shape + 1) % len(SHAPES)
                elif key == pygame.K_a:
                    prey = not prey
                elif key == pygame.K_s:
                    hide = not hide
                elif key == pygame.K_d and len(toys) < MAX_TOYS:
                    toys.append(Toy(w, h))
                elif key == pygame.K_f and len(toys) > 1:
                    toys.pop()
                elif key == pygame.K_g:
                    auto = not auto
                    auto_end, next_auto = t + AUTO_MINUTES * 60, t + random.uniform(*AUTO_GAP)
                elif key == pygame.K_h:
                    muted = not muted
                    apply_volume()
                elif key == pygame.K_j:
                    volume = max(0.0, round(volume - 0.1, 1))
                    apply_volume()
                elif key == pygame.K_k:
                    volume = min(1.0, round(volume + 0.1, 1))
                    apply_volume()
                elif key == pygame.K_l:
                    scene = (scene + 1) % len(BACKGROUNDS)
            elif event.type == pygame.MOUSEBUTTONDOWN and not napping:
                # a touch screen sends taps as mouse clicks too
                tx, ty = event.pos
                for toy in toys:
                    if toy.visible() and math.hypot(toy.x - tx, toy.y - ty) < SIZE * 1.6:
                        toy.catch(tx, ty)
                        catches += 1
                        catch_sound.play()
                        for _ in range(25):
                            a, v = random.uniform(0, 2 * math.pi), random.uniform(100, 400)
                            colour = random.choice([(255, 230, 80), (255, 255, 255), (120, 200, 255)])
                            sparkles.append([toy.x, toy.y, math.cos(a) * v, math.sin(a) * v, 0.7, colour])

        if napping:
            screen.fill((5, 5, 10))
            msg = big_font.render("nap time", True, (60, 60, 80))
            screen.blit(msg, msg.get_rect(center=(w / 2, h / 2)))
            hint = font.render("press any key to play again, ESC to quit", True, (50, 50, 70))
            screen.blit(hint, hint.get_rect(center=(w / 2, h / 2 + 60)))
            pygame.display.flip()
            continue

        # auto mode: random changes every few seconds, then a nap
        if auto:
            if t >= auto_end:
                auto, napping = False, True
                pygame.mixer.stop()
                continue
            if t >= next_auto:
                next_auto = t + random.uniform(*AUTO_GAP)
                change = random.choice(["shape", "turn", "speed"])
                if change == "shape":
                    shape = random.randrange(len(SHAPES))
                elif change == "turn":
                    for toy in toys:
                        if toy.state in ("move", "freeze"):
                            toy.turn()
                else:
                    speed = random.uniform(250, 1100)

        speed = min(speed + SPEED_GROWTH * dt, MAX_SPEED)
        bounced = False
        for toy in toys:
            if toy.update(dt, t, speed, SHAPES[shape], prey, hide, w, h):
                bounced = True
        if bounced and SHAPES[shape] != "laser":  # a laser dot is silent
            bounce_sound.play()

        # every few seconds, a random prey sound
        next_call -= dt
        if next_call <= 0:
            random.choice(attract_sounds).play()
            next_call = random.uniform(*CALL_GAP)

        for s in sparkles:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        sparkles = [s for s in sparkles if s[4] > 0]

        screen.blit(backgrounds[BACKGROUNDS[scene]], (0, 0))
        for toy in toys:
            toy.draw(screen, SHAPES[shape], t)
        for s in sparkles:
            pygame.draw.circle(screen, s[5], (s[0], s[1]), max(1, int(s[4] * 8)))

        on = lambda flag: "on" if flag else "off"
        status = (f"{SHAPES[shape]} x{len(toys)}   speed {int(speed)}   catches {catches}   prey {on(prey)}   "
                  f"hide {on(hide)}   {BACKGROUNDS[scene]}   vol {'muted' if muted else f'{int(volume * 100)}%'}")
        if auto:
            left = int(auto_end - t)
            status += f"   auto {left // 60}:{left % 60:02d} left"
        keys = ("UP/DOWN speed  SPACE/LEFT turn  RIGHT shape  A prey  S hide  D/F more/fewer  "
                "G auto  H mute  J/K volume  L scene  ESC quit")
        screen.blit(font.render(status, True, (100, 100, 120)), (10, 10))
        screen.blit(font.render(keys, True, (80, 80, 100)), (10, 34))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
