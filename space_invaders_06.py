"""
Space Invaders v0.6
Saucer explosion + Reduced power-up frequency + Max 5 lives

Controls:
  LEFT / RIGHT  : Move ship
  SPACE         : Shoot
  R             : Restart after game over
  ESC           : Quit
"""

import pygame
import random
import math

# Window
WIDTH, HEIGHT = 800, 700
FPS = 60

# Colours
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 100)
RED = (255, 50, 50)
CYAN = (0, 200, 255)
YELLOW = (255, 220, 0)
PURPLE = (180, 100, 255)

pygame.init()
pygame.mixer.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Invaders v0.6")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 20)
big_font = pygame.font.SysFont("consolas", 52)
medium_font = pygame.font.SysFont("consolas", 28)

def play_sound(freq, duration_ms, volume=0.4):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_ms / 1000)
    buf = bytearray([128] * n_samples * 2)
    for i in range(n_samples):
        t = i / sample_rate
        val = int(128 + 127 * math.sin(2 * math.pi * freq * t))
        buf[i*2] = val
        buf[i*2+1] = val
    sound = pygame.mixer.Sound(buffer=bytes(buf))
    sound.set_volume(volume)
    sound.play()

# Game state
player_x = WIDTH // 2
player_speed = 5
bullets = []
invaders = []
invader_bullets = []
lives = 3
score = 0
level = 1
game_over = False
invader_direction = 1
session_scores = []

# Power-ups
power_ups = []
fire_rate = 15
spread_shot = False
spread_timer = 0
rapid_timer = 0

# Effects
shake_timer = 0
shake_intensity = 0
invincible = False
invincible_timer = 0
blink_timer = 0
explosions = []

# Flying saucer
saucer = None
saucer_timer = random.randint(500, 1200)

def reset_level(new_level=True):
    global invaders, level, invader_bullets, bullets, invader_direction, saucer, saucer_timer
    invaders = []
    invader_bullets = []
    bullets = []
    saucer = None
    saucer_timer = random.randint(500, 1200)
    invader_direction = 1

    if new_level:
        level += 1

    rows = 4 + min(level // 2, 3)
    cols = 8 + min(level // 3, 4)
    spacing_x = 55
    spacing_y = 45
    start_x = (WIDTH - (cols - 1) * spacing_x) // 2
    start_y = 60

    for row in range(rows):
        for col in range(cols):
            x = start_x + col * spacing_x
            y = start_y + row * spacing_y
            invaders.append({"x": x, "y": y, "alive": True})

def shoot():
    global bullets, spread_shot
    play_sound(880, 60, 0.3)
    if spread_shot:
        for angle in [-0.2, 0, 0.2]:
            vx = math.sin(angle) * 8
            bullets.append({"x": player_x, "y": HEIGHT - 50, "vx": vx, "vy": -10})
    else:
        bullets.append({"x": player_x, "y": HEIGHT - 50, "vx": 0, "vy": -12})

def spawn_powerup(x, y):
    # Reduced frequency + rare life
    kind = random.choices(
        ["rapid", "spread", "life"],
        weights=[48, 48, 4]   # life is now very rare
    )[0]
    power_ups.append({"x": x, "y": y, "kind": kind, "vy": 2})

def spawn_saucer():
    global saucer
    direction = random.choice([-1, 1])
    x = WIDTH - 30 if direction == -1 else 30
    saucer = {"x": x, "y": 50, "vx": direction * 2.8, "alive": True}

def create_explosion(x, y, size="small"):
    explosions.append({"x": x, "y": y, "size": size, "life": 18 if size == "small" else 28})

def update():
    global player_x, bullets, invaders, invader_bullets, lives, score, game_over
    global spread_shot, spread_timer, rapid_timer, fire_rate, power_ups, invader_direction
    global shake_timer, invincible, invincible_timer, blink_timer, saucer, saucer_timer, explosions

    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        player_x = max(30, player_x - player_speed)
    if keys[pygame.K_RIGHT]:
        player_x = min(WIDTH - 30, player_x + player_speed)

    # Player bullets
    for b in bullets[:]:
        b["x"] += b["vx"]
        b["y"] += b["vy"]
        if b["y"] < 0:
            bullets.remove(b)

    # Invader movement
    move_down = False
    speed = 1.0 + level * 0.2
    for inv in invaders:
        if not inv["alive"]:
            continue
        inv["x"] += invader_direction * speed
        if inv["x"] > WIDTH - 25 or inv["x"] < 25:
            move_down = True
            break

    if move_down:
        invader_direction *= -1
        for inv in invaders:
            if inv["alive"]:
                inv["y"] += 22

    # Invader shooting
    if random.randint(1, max(8, 18 - level)) == 1 and invaders:
        alive_invaders = [i for i in invaders if i["alive"]]
        if alive_invaders:
            shooter = random.choice(alive_invaders)
            invader_bullets.append({"x": shooter["x"], "y": shooter["y"] + 10, "vy": 4.5})
            play_sound(440, 80, 0.25)

    # Invader bullets
    for b in invader_bullets[:]:
        b["y"] += b["vy"]
        if b["y"] > HEIGHT:
            invader_bullets.remove(b)

    # Flying Saucer
    saucer_timer -= 1
    if saucer_timer <= 0 and saucer is None:
        spawn_saucer()
        saucer_timer = random.randint(600, 1300)

    if saucer and saucer["alive"]:
        saucer["x"] += saucer["vx"]
        if saucer["x"] < 20 or saucer["x"] > WIDTH - 20:
            saucer = None

    # Collisions
    for b in bullets[:]:
        # Saucer hit
        if saucer and saucer["alive"] and abs(b["x"] - saucer["x"]) < 22 and abs(b["y"] - saucer["y"]) < 18:
            score += 150
            create_explosion(saucer["x"], saucer["y"], "big")   # Saucer explosion
            play_sound(300, 200, 0.5)
            saucer = None
            if b in bullets:
                bullets.remove(b)
            continue

        for inv in invaders:
            if inv["alive"] and abs(b["x"] - inv["x"]) < 18 and abs(b["y"] - inv["y"]) < 18:
                inv["alive"] = False
                if b in bullets:
                    bullets.remove(b)
                score += 10 * level
                create_explosion(inv["x"], inv["y"], "small")
                play_sound(1200, 50, 0.35)
                if random.random() < 0.08:          # Reduced power-up chance
                    spawn_powerup(inv["x"], inv["y"])
                break

    # Player hit
    if not invincible:
        for b in invader_bullets[:]:
            if abs(b["x"] - player_x) < 20 and abs(b["y"] - (HEIGHT - 40)) < 25:
                if b in invader_bullets:
                    invader_bullets.remove(b)
                shake_timer = 30
                shake_intensity = 8
                invincible = True
                invincible_timer = 180
                blink_timer = 0
                lives -= 1
                if lives <= 0:
                    game_over = True
                    session_scores.append(score)
                    create_explosion(player_x, HEIGHT - 40, "big")
                    play_sound(200, 400, 0.6)
                break

    # Power-ups (10 seconds)
    for p in power_ups[:]:
        p["y"] += p["vy"]
        if p["y"] > HEIGHT:
            power_ups.remove(p)
            continue
        if abs(p["x"] - player_x) < 25 and abs(p["y"] - (HEIGHT - 40)) < 30:
            if p["kind"] == "rapid":
                rapid_timer = 600
                fire_rate = 8
            elif p["kind"] == "spread":
                spread_shot = True
                spread_timer = 600
            elif p["kind"] == "life":
                lives = min(5, lives + 1)   # Max 5 lives
            power_ups.remove(p)

    if rapid_timer > 0:
        rapid_timer -= 1
        if rapid_timer <= 0:
            fire_rate = 15
    if spread_shot:
        spread_timer -= 1
        if spread_timer <= 0:
            spread_shot = False

    if invincible:
        invincible_timer -= 1
        blink_timer += 1
        if invincible_timer <= 0:
            invincible = False

    for exp in explosions[:]:
        exp["life"] -= 1
        if exp["life"] <= 0:
            explosions.remove(exp)

    if all(not inv["alive"] for inv in invaders):
        reset_level()

    invaders[:] = [i for i in invaders if i["alive"] or random.random() > 0.97]

def draw():
    offset_x = random.randint(-shake_intensity, shake_intensity) if shake_timer > 0 else 0
    offset_y = random.randint(-shake_intensity, shake_intensity) if shake_timer > 0 else 0

    screen.fill(BLACK)

    if not invincible or (blink_timer // 4) % 2 == 0:
        pygame.draw.polygon(screen, GREEN, [
            (player_x + offset_x, HEIGHT - 60 + offset_y),
            (player_x - 20 + offset_x, HEIGHT - 30 + offset_y),
            (player_x + 20 + offset_x, HEIGHT - 30 + offset_y)
        ])
        pygame.draw.rect(screen, GREEN, (player_x - 8 + offset_x, HEIGHT - 30 + offset_y, 16, 8))

    for b in bullets:
        pygame.draw.circle(screen, CYAN, (int(b["x"] + offset_x), int(b["y"] + offset_y)), 4)

    for inv in invaders:
        if inv["alive"]:
            pygame.draw.rect(screen, RED, (inv["x"] - 15 + offset_x, inv["y"] - 12 + offset_y, 30, 24))
            pygame.draw.circle(screen, WHITE, (int(inv["x"] - 6 + offset_x), int(inv["y"] - 3 + offset_y)), 3)
            pygame.draw.circle(screen, WHITE, (int(inv["x"] + 6 + offset_x), int(inv["y"] - 3 + offset_y)), 3)

    for b in invader_bullets:
        pygame.draw.circle(screen, YELLOW, (int(b["x"] + offset_x), int(b["y"] + offset_y)), 4)

    if saucer and saucer["alive"]:
        sx, sy = saucer["x"], saucer["y"]
        pygame.draw.ellipse(screen, PURPLE, (sx - 22 + offset_x, sy - 8 + offset_y, 44, 16))
        pygame.draw.rect(screen, WHITE, (sx - 8 + offset_x, sy - 3 + offset_y, 16, 6))

    for exp in explosions:
        life_ratio = exp["life"] / (18 if exp["size"] == "small" else 28)
        size = int((18 if exp["size"] == "small" else 40) * life_ratio)
        colour = (255, int(200 * life_ratio), 0)
        pygame.draw.circle(screen, colour, (int(exp["x"] + offset_x), int(exp["y"] + offset_y)), size)

    for p in power_ups:
        if p["kind"] == "rapid":
            colour = CYAN
            label = "RAPID"
        elif p["kind"] == "spread":
            colour = YELLOW
            label = "SPREAD"
        else:
            colour = GREEN
            label = "+1"
        pygame.draw.circle(screen, colour, (int(p["x"] + offset_x), int(p["y"] + offset_y)), 8)
        txt = font.render(label, True, WHITE)
        screen.blit(txt, (p["x"] - 18 + offset_x, p["y"] - 22 + offset_y))

    hud = f"Score: {score}   Level: {level}   Lives: {lives}"
    txt = font.render(hud, True, WHITE)
    screen.blit(txt, (20, 15))

    if spread_shot:
        power_txt = font.render("SPREAD SHOT!", True, YELLOW)
        screen.blit(power_txt, (WIDTH - 180, 15))
    if rapid_timer > 0:
        rapid_txt = font.render("RAPID FIRE!", True, CYAN)
        screen.blit(rapid_txt, (WIDTH - 180, 38))

    if game_over:
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))

        over_txt = big_font.render("GAME OVER", True, RED)
        screen.blit(over_txt, (WIDTH // 2 - 145, HEIGHT // 2 - 80))

        score_txt = medium_font.render(f"Your Score: {score}", True, WHITE)
        screen.blit(score_txt, (WIDTH // 2 - 100, HEIGHT // 2 - 20))

        top_scores = sorted(session_scores, reverse=True)[:5]
        y_pos = HEIGHT // 2 + 30
        rank_txt = font.render("Top Scores This Session:", True, YELLOW)
        screen.blit(rank_txt, (WIDTH // 2 - 110, y_pos))
        y_pos += 28

        for i, s in enumerate(top_scores):
            rank_line = font.render(f"{i+1}. {s}", True, WHITE)
            screen.blit(rank_line, (WIDTH // 2 - 40, y_pos))
            y_pos += 24

        restart_txt = font.render("Press R to play again", True, GREEN)
        screen.blit(restart_txt, (WIDTH // 2 - 100, HEIGHT - 60))

    pygame.display.flip()

# Initial setup
reset_level(new_level=False)
session_scores = []

shoot_cooldown = 0

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if event.key == pygame.K_SPACE and not game_over and shoot_cooldown <= 0:
                shoot()
                shoot_cooldown = fire_rate
            if event.key == pygame.K_r and game_over:
                player_x = WIDTH // 2
                lives = 3
                score = 0
                level = 1
                game_over = False
                bullets = []
                invader_bullets = []
                power_ups = []
                explosions = []
                spread_shot = False
                rapid_timer = 0
                spread_timer = 0
                fire_rate = 15
                invincible = False
                saucer = None
                reset_level(new_level=False)

    if not game_over:
        if shoot_cooldown > 0:
            shoot_cooldown -= 1
        if shake_timer > 0:
            shake_timer -= 1
        update()
    draw()
    clock.tick(FPS)

pygame.quit()