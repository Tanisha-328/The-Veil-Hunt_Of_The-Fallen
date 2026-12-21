from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *

import math
import time

# ============================================================
# THE VEIL - Hunt of the Fallen
# Features implemented in this file:
#   1. First-person combat and weapon system
#   2. Demogorgon and Demobat enemy AI
#   3. Vecna AI with a three-phase boss battle
#   7. Psychic possession and resistance
#   8. Animated living vines and traps
#   9. Rift anchors and dimensional collapse
#
# OpenGL calls are limited to the functions/constants already
# demonstrated in the supplied Lab Assignment 03 template.
# Python's math and time modules are used for game calculations.
# ============================================================

WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 800
FOV_Y = 80
ARENA_LIMIT = 560
POSSESSION_THRESHOLD = 100.0
POSSESSION_RESIST_PRESSES = 8
COLLAPSE_DURATION = 45.0
ESCAPE_GATEWAY = (0.0, -510.0, 0.0)

# The template uses Z as the vertical axis.
player = {
    "x": 0.0,
    "y": -390.0,
    "z": 58.0,
    "yaw": 0.0,       # 0 degrees looks toward +Y
    "pitch": 4.0,     # degrees; starts aimed slightly upward toward distant targets
    "health": 100.0,
    "corruption": 0.0,
}

# Feature 1: weapon definitions and ammunition management.
weapons = {
    "pistol": {
        "name": "Pistol",
        "ammo": 12,
        "capacity": 12,
        "reserve": 48,
        "damage": 25.0,
        "fire_delay": 0.32,
    },
    "flare": {
        "name": "Flare Gun",
        "ammo": 3,
        "capacity": 3,
        "reserve": 12,
        "damage": 65.0,
        "fire_delay": 0.85,
    },
}
selected_weapon = "pistol"
last_shot_time = 0.0
last_update_time = time.time()
game_time = 0.0
message_text = "Explore the corrupted town. Aim with arrow keys and fire with LEFT CLICK."
message_until = time.time() + 5.0

# One shared GLU quadric is created after the window is initialized.
quadric = None

# Feature 2: two enemy types with different AI states.
enemies = [
    {
        "type": "demogorgon",
        "x": -115.0, "y": -45.0, "z": 0.0,
        "health": 100.0, "max_health": 100.0,
        "state": "CHASE", "attack_cooldown": 0.5,
    },
    {
        "type": "demobat",
        "x": 145.0, "y": 65.0, "z": 150.0,
        "health": 65.0, "max_health": 65.0,
        "state": "CHASE", "attack_cooldown": 1.5,
        "retreat_timer": 0.0,
    },
]

# Feature 3: Vecna's health determines his current combat phase.
boss = {
    "x": 0.0,
    "y": 345.0,
    "z": 0.0,
    "health": 300.0,
    "max_health": 300.0,
    "phase": 1,
    "attack_cooldown": 2.0,
    "vulnerable_timer": 0.0,
    "summon_cooldown": 0.0,
    "vine_active_timer": 0.0,
}

# Psychic projectiles launched by Vecna.
psychic_projectiles = []

VINE_SPAWNS = (
    (-230.0, 85.0, False),
    (225.0, 225.0, False),
    (-80.0, 270.0, False),
    (-200.0, 165.0, True),
    (-100.0, 165.0, True),
    (0.0, 165.0, True),
    (100.0, 165.0, True),
    (200.0, 165.0, True),
)


def create_vines():
    return [
        {
            "x": x, "y": y, "health": 55.0, "max_health": 55.0,
            "growth": 0.0, "state": "idle", "alive": True,
            "blocks_path": blocks_path, "forced_timer": 0.0,
            "trap_cooldown": 0.0, "trapping": False,
            "shake": 0.0, "fall_timer": 0.0,
        }
        for x, y, blocks_path in VINE_SPAWNS
    ]


def create_rift_anchors():
    return [
        {"x": -190.0, "y": 120.0, "health": 100.0, "max_health": 100.0,
         "destroyed": False, "shake": 0.0},
        {"x": 190.0, "y": 175.0, "health": 100.0, "max_health": 100.0,
         "destroyed": False, "shake": 0.0},
        {"x": 0.0, "y": 285.0, "health": 100.0, "max_health": 100.0,
         "destroyed": False, "shake": 0.0},
    ]


# Features 7-9 keep their state separate from the existing weapon and boss data.
vines = create_vines()
rift_anchors = create_rift_anchors()
rift_fragments = []
possession = {
    "active": False,
    "lift": 0.0,
    "resistance": 0,
    "body_tilt": 0.0,
}
possession_debris = [
    {"angle": 0.0, "radius": 34.0, "height": 26.0, "size": 12.0},
    {"angle": 1.25, "radius": 48.0, "height": 50.0, "size": 9.0},
    {"angle": 2.55, "radius": 39.0, "height": 72.0, "size": 14.0},
    {"angle": 3.75, "radius": 52.0, "height": 34.0, "size": 10.0},
    {"angle": 5.0, "radius": 31.0, "height": 58.0, "size": 8.0},
]
collapse = {"active": False, "elapsed": 0.0}

boss_defeated = False
game_over = False
victory = False


# --------------------------- Utility ---------------------------

def set_message(text, duration=2.0):
    global message_text, message_until
    message_text = text
    message_until = time.time() + duration


def reset_game():
    """Restore the player, enemies, boss, weapons and timers to the start state."""
    global enemies, boss, psychic_projectiles, vines, rift_anchors, rift_fragments
    global boss_defeated, game_over, victory
    global selected_weapon, last_shot_time, last_update_time, game_time
    global possession, collapse

    player.update({
        "x": 0.0,
        "y": -390.0,
        "z": 58.0,
        "yaw": 0.0,
        "pitch": 4.0,
        "health": 100.0,
        "corruption": 0.0,
    })

    weapons["pistol"].update({"ammo": 12, "capacity": 12, "reserve": 48})
    weapons["flare"].update({"ammo": 3, "capacity": 3, "reserve": 12})
    selected_weapon = "pistol"
    last_shot_time = 0.0

    enemies = [
        {
            "type": "demogorgon",
            "x": -115.0, "y": -45.0, "z": 0.0,
            "health": 100.0, "max_health": 100.0,
            "state": "CHASE", "attack_cooldown": 0.5,
        },
        {
            "type": "demobat",
            "x": 145.0, "y": 65.0, "z": 150.0,
            "health": 65.0, "max_health": 65.0,
            "state": "CHASE", "attack_cooldown": 1.5,
            "retreat_timer": 0.0,
        },
    ]

    boss = {
        "x": 0.0,
        "y": 345.0,
        "z": 0.0,
        "health": 300.0,
        "max_health": 300.0,
        "phase": 1,
        "attack_cooldown": 2.0,
        "vulnerable_timer": 0.0,
        "summon_cooldown": 0.0,
        "vine_active_timer": 0.0,
    }

    psychic_projectiles = []
    vines = create_vines()
    rift_anchors = create_rift_anchors()
    rift_fragments = []
    possession = {
        "active": False,
        "lift": 0.0,
        "resistance": 0,
        "body_tilt": 0.0,
    }
    collapse = {"active": False, "elapsed": 0.0}

    boss_defeated = False
    game_over = False
    victory = False
    game_time = 0.0
    last_update_time = time.time()
    set_message("Game restarted. Find Vecna!", 3.0)


def clamp(value, low, high):
    return max(low, min(high, value))


def start_possession():
    if possession["active"]:
        return
    possession["active"] = True
    possession["resistance"] = 0
    set_message("VECNA POSSESSES YOU! Press Q repeatedly to resist.", 5.0)


def add_psychic_corruption(amount):
    player["corruption"] = clamp(player["corruption"] + amount, 0.0, 100.0)
    if player["corruption"] >= POSSESSION_THRESHOLD and not possession["active"]:
        start_possession()
        player["corruption"] = 60.0


def resist_possession():
    if not possession["active"]:
        return
    possession["resistance"] += 1
    player["corruption"] = max(0.0, player["corruption"] - 6.0)
    if possession["resistance"] >= POSSESSION_RESIST_PRESSES:
        possession["active"] = False
        possession["resistance"] = 0
        player["corruption"] = min(player["corruption"], 35.0)
        set_message("You broke free from Vecna's possession!", 3.0)
    else:
        set_message(
            f"Resisting possession: {possession['resistance']}/{POSSESSION_RESIST_PRESSES}",
            1.0,
        )


def update_possession(dt):
    if possession["active"]:
        possession["lift"] = min(82.0, possession["lift"] + 42.0 * dt)
        possession["body_tilt"] = (
            math.sin(game_time * 4.5) * 24.0
            + math.sin(game_time * 8.0) * 8.0
        )
    else:
        possession["lift"] = max(0.0, possession["lift"] - 38.0 * dt)
        possession["body_tilt"] *= max(0.0, 1.0 - 4.0 * dt)
    player["z"] = 58.0 + possession["lift"]


def get_aim_direction():
    yaw_offset = math.sin(game_time * 5.0) * 24.0 if possession["active"] else 0.0
    pitch_offset = math.sin(game_time * 6.5) * 9.0 if possession["active"] else 0.0
    yaw = math.radians(player["yaw"] + yaw_offset)
    pitch = math.radians(clamp(player["pitch"] + pitch_offset, -35.0, 35.0))
    dx = math.sin(yaw) * math.cos(pitch)
    dy = math.cos(yaw) * math.cos(pitch)
    dz = math.sin(pitch)
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length == 0:
        return 0.0, 1.0, 0.0
    return dx / length, dy / length, dz / length


def distance_3d(x1, y1, z1, x2, y2, z2):
    dx = x2 - x1
    dy = y2 - y1
    dz = z2 - z1
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def ray_sphere_hit(origin, direction, center, radius, max_distance=750.0):
    """Return distance to the first ray/sphere intersection, or None."""
    ox = origin[0] - center[0]
    oy = origin[1] - center[1]
    oz = origin[2] - center[2]
    b = ox * direction[0] + oy * direction[1] + oz * direction[2]
    c = ox * ox + oy * oy + oz * oz - radius * radius
    discriminant = b * b - c
    if discriminant < 0:
        return None
    root = math.sqrt(discriminant)
    t = -b - root
    if t < 0:
        t = -b + root
    if 0 <= t <= max_distance:
        return t
    return None


def reload_weapon():
    weapon = weapons[selected_weapon]
    needed = weapon["capacity"] - weapon["ammo"]
    if needed <= 0:
        set_message("Magazine is already full.")
        return
    if weapon["reserve"] <= 0:
        set_message("No reserve ammunition left.")
        return
    loaded = min(needed, weapon["reserve"])
    weapon["ammo"] += loaded
    weapon["reserve"] -= loaded
    set_message(f"{weapon['name']} reloaded: {loaded} rounds.")


# ---------------- Feature 1: Combat / weapons ----------------

def fire_weapon():
    global last_shot_time, boss_defeated, victory

    if game_over or victory:
        return

    now = time.time()
    weapon = weapons[selected_weapon]
    if now - last_shot_time < weapon["fire_delay"]:
        return
    last_shot_time = now

    if weapon["ammo"] <= 0:
        set_message("Magazine empty. Press R to reload.")
        return

    weapon["ammo"] -= 1
    origin = (player["x"], player["y"], player["z"])
    direction = get_aim_direction()
    nearest_distance = 750.0
    nearest_target = None

    # Check living enemies.
    for enemy in enemies:
        if enemy["health"] <= 0:
            continue
        if enemy["type"] == "demogorgon":
            center = (enemy["x"], enemy["y"], 72.0)
            radius = 48.0
        else:
            center = (enemy["x"], enemy["y"], enemy["z"])
            radius = 38.0
        hit_distance = ray_sphere_hit(origin, direction, center, radius)
        if hit_distance is not None and hit_distance < nearest_distance:
            nearest_distance = hit_distance
            nearest_target = ("enemy", enemy)

    # Feature 9 anchors and Feature 8 vines receive hits from Feature 1's ray test.
    for anchor in rift_anchors:
        if anchor["destroyed"]:
            continue
        center = (anchor["x"], anchor["y"], 72.0)
        hit_distance = ray_sphere_hit(origin, direction, center, 48.0)
        if hit_distance is not None and hit_distance < nearest_distance:
            nearest_distance = hit_distance
            nearest_target = ("anchor", anchor)

    # Check Vecna. He can only be damaged during a vulnerability window.
    if boss["health"] > 0:
        boss_center = (boss["x"], boss["y"], 105.0)
        hit_distance = ray_sphere_hit(origin, direction, boss_center, 72.0)
        if hit_distance is not None and hit_distance < nearest_distance:
            nearest_distance = hit_distance
            nearest_target = ("boss", boss)

    # Test the connected vine segments rather than an unrelated fixed point.
    for vine in vines:
        if not vine["alive"] or vine["state"] in ("falling", "destroyed"):
            continue
        for start, end, radius, _ in get_vine_segments(vine):
            center = (
                (start[0] + end[0]) / 2.0,
                (start[1] + end[1]) / 2.0,
                (start[2] + end[2]) / 2.0,
            )
            hit_distance = ray_sphere_hit(origin, direction, center, radius + 8.0)
            if hit_distance is not None and hit_distance < nearest_distance:
                nearest_distance = hit_distance
                nearest_target = ("vine", vine)

    if nearest_target is None:
        set_message(f"{weapon['name']} fired. No target hit.", 1.0)
        return

    target_type, target = nearest_target

    if target_type == "vine":
        damage_vine(target, selected_weapon, weapon["damage"])
        return

    if target_type == "anchor":
        damage_rift_anchor(target, weapon["damage"])
        return

    if target_type == "enemy":
        damage = weapon["damage"]
        # The flare is especially effective against flying supernatural creatures.
        if selected_weapon == "flare" and target["type"] == "demobat":
            damage *= 1.35
        target["health"] -= damage
        if target["health"] <= 0:
            target["health"] = 0
            target["state"] = "DEAD"
            set_message(f"{target['type'].title()} eliminated!")
        else:
            set_message(f"Hit {target['type'].title()} for {int(damage)} damage.")
        return

    if target_type == "boss":
        if boss["vulnerable_timer"] <= 0:
            set_message("Vecna is protected! Attack during his vulnerability window.")
            return
        damage = weapon["damage"]
        if selected_weapon == "flare":
            damage *= 1.25
        anchors_remaining = sum(1 for anchor in rift_anchors if not anchor["destroyed"])
        damage *= 1.0 - anchors_remaining * 0.18
        boss["health"] = max(0.0, boss["health"] - damage)
        if boss["health"] <= 0:
            boss_defeated = True
            begin_dimensional_collapse()
        else:
            set_message(f"Vecna hit for {int(damage)} damage!")


def switch_weapon(name):
    global selected_weapon
    if name in weapons:
        selected_weapon = name
        set_message(f"Equipped {weapons[name]['name']}.", 1.5)


# ---------------- Feature 2: Creature AI ----------------

def spawn_enemy(enemy_type, x, y, z=0.0):
    if enemy_type == "demogorgon":
        enemies.append({
            "type": "demogorgon", "x": x, "y": y, "z": 0.0,
            "health": 100.0, "max_health": 100.0,
            "state": "CHASE", "attack_cooldown": 1.0,
        })
    else:
        enemies.append({
            "type": "demobat", "x": x, "y": y, "z": max(105.0, z),
            "health": 65.0, "max_health": 65.0,
            "state": "CHASE", "attack_cooldown": 1.8,
            "retreat_timer": 0.0,
        })


def update_demogorgon(enemy, dt):
    dx = player["x"] - enemy["x"]
    dy = player["y"] - enemy["y"]
    distance = math.sqrt(dx * dx + dy * dy)
    enemy["attack_cooldown"] = max(0.0, enemy["attack_cooldown"] - dt)

    if distance > 58.0:
        enemy["state"] = "CHASE"
        if distance > 0:
            speed = 48.0
            enemy["x"] += (dx / distance) * speed * dt
            enemy["y"] += (dy / distance) * speed * dt
    else:
        enemy["state"] = "ATTACK"
        if enemy["attack_cooldown"] <= 0.0:
            player["health"] = max(0.0, player["health"] - 9.0)
            enemy["attack_cooldown"] = 1.25
            set_message("Demogorgon melee attack!", 0.8)


def update_demobat(enemy, dt):
    dx = player["x"] - enemy["x"]
    dy = player["y"] - enemy["y"]
    dz = (player["z"] + 38.0) - enemy["z"]
    distance = math.sqrt(dx * dx + dy * dy + dz * dz)
    enemy["attack_cooldown"] = max(0.0, enemy["attack_cooldown"] - dt)
    enemy["retreat_timer"] = max(0.0, enemy["retreat_timer"] - dt)

    if enemy["retreat_timer"] > 0.0:
        enemy["state"] = "RETREAT"
        if distance > 0:
            speed = 105.0
            enemy["x"] -= (dx / distance) * speed * dt
            enemy["y"] -= (dy / distance) * speed * dt
            enemy["z"] -= (dz / distance) * speed * dt
    elif distance > 72.0:
        enemy["state"] = "CHASE"
        if distance > 0:
            speed = 72.0
            enemy["x"] += (dx / distance) * speed * dt
            enemy["y"] += (dy / distance) * speed * dt
            enemy["z"] += (dz / distance) * speed * dt
    else:
        enemy["state"] = "ATTACK"
        if enemy["attack_cooldown"] <= 0.0:
            player["health"] = max(0.0, player["health"] - 7.0)
            add_psychic_corruption(4.0)
            enemy["attack_cooldown"] = 2.6
            enemy["retreat_timer"] = 1.0
            set_message("Demobat strikes, then retreats!", 1.0)

    # A small vertical oscillation makes its flight visibly aerial.
    enemy["z"] += math.sin(game_time * 4.0 + enemy["x"] * 0.01) * 7.0 * dt
    enemy["z"] = clamp(enemy["z"], 95.0, 205.0)


def update_enemies(dt):
    for enemy in enemies:
        if enemy["health"] <= 0:
            continue
        if enemy["type"] == "demogorgon":
            update_demogorgon(enemy, dt)
        else:
            update_demobat(enemy, dt)


# ---------------- Feature 3: Vecna boss AI ----------------

def current_boss_phase():
    health_ratio = boss["health"] / boss["max_health"]
    if health_ratio > (2.0 / 3.0):
        return 1
    if health_ratio > (1.0 / 3.0):
        return 2
    return 3


def launch_psychic_projectile(offset_angle=0.0, damage=12.0, corruption=12.0, speed=155.0):
    # Aim from Vecna toward the player's current position.
    dx = player["x"] - boss["x"]
    dy = player["y"] - boss["y"]
    dz = (player["z"] - 5.0) - 105.0
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length == 0:
        return
    dx /= length
    dy /= length
    dz /= length

    # Rotate the horizontal direction slightly for multi-projectile attacks.
    c = math.cos(offset_angle)
    s = math.sin(offset_angle)
    rotated_x = dx * c - dy * s
    rotated_y = dx * s + dy * c

    psychic_projectiles.append({
        "x": boss["x"], "y": boss["y"], "z": 105.0,
        "vx": rotated_x * speed,
        "vy": rotated_y * speed,
        "vz": dz * speed,
        "damage": damage,
        "corruption": corruption,
        "life": 7.0,
    })


def boss_attack():
    phase = boss["phase"]
    if phase == 1:
        launch_psychic_projectile(damage=12.0, corruption=10.0, speed=150.0)
        boss["attack_cooldown"] = 4.2
        boss["vulnerable_timer"] = 1.8
        set_message("Vecna launches a psychic projectile!", 1.0)
    elif phase == 2:
        launch_psychic_projectile(damage=14.0, corruption=14.0, speed=165.0)
        if boss["summon_cooldown"] <= 0.0:
            if len([e for e in enemies if e["health"] > 0]) < 5:
                if int(game_time) % 2 == 0:
                    spawn_enemy("demogorgon", boss["x"] - 90.0, boss["y"] - 45.0)
                else:
                    spawn_enemy("demobat", boss["x"] + 90.0, boss["y"] - 40.0, 145.0)
            boss["summon_cooldown"] = 7.0
        request_vine_activation(3.5)
        boss["attack_cooldown"] = 4.0
        boss["vulnerable_timer"] = 2.0
        set_message("Vecna summons creatures and awakens the vines!", 1.5)
    else:
        launch_psychic_projectile(-0.18, damage=16.0, corruption=20.0, speed=190.0)
        launch_psychic_projectile(0.18, damage=16.0, corruption=20.0, speed=190.0)
        if boss["summon_cooldown"] <= 0.0:
            if len([e for e in enemies if e["health"] > 0]) < 6:
                spawn_enemy("demobat", boss["x"] + 70.0, boss["y"] - 30.0, 165.0)
            boss["summon_cooldown"] = 6.0
        request_vine_activation(4.0)
        boss["attack_cooldown"] = 3.0
        boss["vulnerable_timer"] = 1.45
        set_message("VECNA PHASE 3: combined psychic assault!", 1.5)


def update_boss(dt):
    if boss["health"] <= 0:
        return

    previous_phase = boss["phase"]
    boss["phase"] = current_boss_phase()
    if boss["phase"] != previous_phase:
        set_message(f"VECNA ENTERS PHASE {boss['phase']}!", 2.0)
        boss["attack_cooldown"] = 0.7

    boss["attack_cooldown"] = max(0.0, boss["attack_cooldown"] - dt)
    boss["vulnerable_timer"] = max(0.0, boss["vulnerable_timer"] - dt)
    boss["summon_cooldown"] = max(0.0, boss["summon_cooldown"] - dt)
    boss["vine_active_timer"] = max(0.0, boss["vine_active_timer"] - dt)

    # Feature 3 reports Vecna's proximity; Feature 7 owns the corruption/possession response.
    distance_to_boss = distance_3d(
        player["x"], player["y"], player["z"],
        boss["x"], boss["y"], 105.0
    )
    if distance_to_boss < 330.0:
        influence_rate = 0.5 if boss["phase"] < 3 else 2.0
        add_psychic_corruption(influence_rate * dt)

    if boss["attack_cooldown"] <= 0.0:
        boss_attack()


def update_psychic_projectiles(dt):
    remaining = []
    for projectile in psychic_projectiles:
        projectile["x"] += projectile["vx"] * dt
        projectile["y"] += projectile["vy"] * dt
        projectile["z"] += projectile["vz"] * dt
        projectile["life"] -= dt

        hit_player = distance_3d(
            projectile["x"], projectile["y"], projectile["z"],
            player["x"], player["y"], player["z"]
        ) < 27.0

        if hit_player:
            player["health"] = max(0.0, player["health"] - projectile["damage"])
            add_psychic_corruption(projectile["corruption"])
            set_message("Psychic energy hit you!", 0.9)
        elif projectile["life"] > 0.0:
            remaining.append(projectile)

    psychic_projectiles[:] = remaining


# --------------------------- Game update ---------------------------

def update_game(dt):
    global game_over
    if victory or game_over:
        return

    update_enemies(dt)
    update_boss(dt)
    update_psychic_projectiles(dt)
    update_vines(dt)
    update_possession(dt)
    update_rift_anchors(dt)
    update_dimensional_collapse(dt)

    player["health"] = clamp(player["health"], 0.0, 100.0)
    player["corruption"] = clamp(player["corruption"], 0.0, 100.0)
    if player["health"] <= 0.0:
        game_over = True
        set_message("YOU HAVE FALLEN. Press R to restart.", 20.0)


# ---------------- Features 7-9: world-event systems ----------------

def get_vine_segments(vine):
    dx = player["x"] - vine["x"]
    dy = player["y"] - vine["y"]
    distance = math.sqrt(dx * dx + dy * dy)
    if distance > 0.001:
        dx /= distance
        dy /= distance
    else:
        dx, dy = 0.0, -1.0

    wave = math.sin(game_time * 2.8 + vine["x"] * 0.025) * 10.0
    side_x, side_y = -dy, dx
    growth = vine["growth"]
    base = (vine["x"], vine["y"], 4.0)
    joint = (
        vine["x"] + dx * (25.0 + growth * 28.0) + side_x * wave * 0.25,
        vine["y"] + dy * (25.0 + growth * 28.0) + side_y * wave * 0.25,
        34.0 + growth * 8.0,
    )
    bend = (
        vine["x"] + dx * (45.0 + growth * 92.0) + side_x * wave,
        vine["y"] + dy * (45.0 + growth * 92.0) + side_y * wave,
        22.0 + growth * 8.0,
    )
    tip = (
        vine["x"] + dx * (65.0 + growth * 175.0) - side_x * wave * 0.4,
        vine["y"] + dy * (65.0 + growth * 175.0) - side_y * wave * 0.4,
        8.0 + growth * 16.0,
    )
    branch = (
        joint[0] + side_x * (22.0 + growth * 25.0),
        joint[1] + side_y * (22.0 + growth * 25.0),
        joint[2] + 8.0,
    )
    return (
        (base, joint, 10.0, 7.0),
        (joint, bend, 7.0, 4.5),
        (bend, tip, 4.5, 1.8),
        (joint, branch, 4.0, 1.5),
    )


def request_vine_activation(duration):
    # Feature 3 requests activation; Feature 8 owns growth, trapping and damage.
    boss["vine_active_timer"] = max(boss["vine_active_timer"], duration)
    for vine in vines:
        if vine["state"] not in ("falling", "destroyed"):
            vine["forced_timer"] = max(vine["forced_timer"], duration)


def update_vines(dt):
    for vine in vines:
        if not vine["alive"]:
            continue
        if vine["state"] == "falling":
            vine["fall_timer"] += dt
            if vine["fall_timer"] >= 1.4:
                vine["state"] = "destroyed"
                vine["alive"] = False
            continue

        vine["forced_timer"] = max(0.0, vine["forced_timer"] - dt)
        vine["trap_cooldown"] = max(0.0, vine["trap_cooldown"] - dt)
        vine["shake"] = max(0.0, vine["shake"] - dt)
        distance = math.hypot(player["x"] - vine["x"], player["y"] - vine["y"])
        if distance <= 300.0 or vine["forced_timer"] > 0.0:
            vine["growth"] = min(1.0, vine["growth"] + 0.38 * dt)
        elif not vine["trapping"]:
            vine["growth"] = max(0.0, vine["growth"] - 0.08 * dt)

        tip = get_vine_segments(vine)[2][1]
        tip_distance = distance_3d(
            tip[0], tip[1], tip[2], player["x"], player["y"], player["z"]
        )
        is_trapping = vine["growth"] >= 0.55 and tip_distance <= 62.0
        if is_trapping and not vine["trapping"]:
            set_message("Living vines have trapped you! Destroy them with the flare gun.", 2.0)
        vine["trapping"] = is_trapping
        if is_trapping:
            vine["state"] = "trapping"
            if vine["trap_cooldown"] <= 0.0:
                player["health"] = max(0.0, player["health"] - 5.0)
                vine["trap_cooldown"] = 1.0
                set_message("The vines constrict and injure you!", 1.0)
        elif vine["growth"] > 0.01:
            vine["state"] = "growing"
        else:
            vine["state"] = "idle"


def is_player_trapped_by_vines():
    return any(vine["trapping"] for vine in vines)


def vine_blocks_position(x, y):
    return any(
        vine["alive"]
        and vine["blocks_path"]
        and vine["growth"] >= 0.55
        and vine["state"] not in ("falling", "destroyed")
        and math.hypot(x - vine["x"], y - vine["y"]) < 48.0
        for vine in vines
    )


def damage_vine(vine, weapon_name, damage):
    if weapon_name != "flare":
        set_message("The vines resist bullets. Use the flare gun.")
        return
    if vine["state"] in ("falling", "destroyed"):
        return
    vine["health"] = max(0.0, vine["health"] - damage)
    vine["shake"] = 0.45
    if vine["health"] <= 0.0:
        vine["state"] = "falling"
        vine["fall_timer"] = 0.0
        vine["trapping"] = False
        vine["forced_timer"] = 0.0
        set_message("Flare hit! The vine shrinks and falls apart; the path is clear.", 2.0)
    else:
        set_message(f"Vine damaged: {int(vine['health'])} health remains.")


def damage_rift_anchor(anchor, damage):
    if anchor["destroyed"]:
        return
    anchor["health"] = max(0.0, anchor["health"] - damage)
    anchor["shake"] = 0.5
    if anchor["health"] > 0.0:
        set_message(f"Rift anchor damaged: {int(anchor['health'])} health remains.")
        return

    anchor["destroyed"] = True
    for fragment_index in range(6):
        angle = math.tau * fragment_index / 6.0
        speed = 45.0 + fragment_index * 5.0
        rift_fragments.append({
            "x": anchor["x"], "y": anchor["y"], "z": 72.0,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "vz": 80.0 + fragment_index * 8.0,
            "life": 3.5,
            "angle": math.degrees(angle),
        })
    destroyed_count = sum(1 for item in rift_anchors if item["destroyed"])
    set_message(
        f"Rift anchor destroyed ({destroyed_count}/3). Vecna's protection weakens!",
        3.0,
    )


def update_rift_anchors(dt):
    for anchor in rift_anchors:
        anchor["shake"] = max(0.0, anchor["shake"] - dt)
    remaining = []
    for fragment in rift_fragments:
        fragment["x"] += fragment["vx"] * dt
        fragment["y"] += fragment["vy"] * dt
        fragment["z"] += fragment["vz"] * dt
        fragment["vz"] -= 150.0 * dt
        fragment["life"] -= dt
        if fragment["life"] > 0.0 and fragment["z"] > 0.0:
            remaining.append(fragment)
    rift_fragments[:] = remaining


def begin_dimensional_collapse():
    # Feature 3 reports Vecna's defeat; Feature 9 owns the escape sequence.
    collapse["active"] = True
    collapse["elapsed"] = 0.0
    set_message("VECNA DEFEATED! Reach the escape rift and press E before it closes!", 8.0)


def update_dimensional_collapse(dt):
    global game_over
    if not collapse["active"]:
        return
    collapse["elapsed"] += dt
    if collapse["elapsed"] >= COLLAPSE_DURATION:
        collapse["active"] = False
        game_over = True
        set_message("The rift closed before you escaped. Press R to try again.", 20.0)


def interact_with_world():
    global victory
    if not collapse["active"]:
        return
    gateway_x, gateway_y, _ = ESCAPE_GATEWAY
    distance = math.hypot(player["x"] - gateway_x, player["y"] - gateway_y)
    gateway_radius = max(35.0, 90.0 * (1.0 - 0.82 * collapse["elapsed"] / COLLAPSE_DURATION))
    if distance <= gateway_radius:
        collapse["active"] = False
        victory = True
        set_message("You escaped the collapsing dimension!", 20.0)
    else:
        set_message("Reach the shrinking escape rift before pressing E.")


# --------------------------- Drawing helpers ---------------------------

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_WIDTH, 0, WINDOW_HEIGHT)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for character in text:
        glutBitmapCharacter(font, ord(character))

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_sphere(x, y, z, radius, color):
    glPushMatrix()
    glColor3f(color[0], color[1], color[2])
    glTranslatef(x, y, z)
    gluSphere(quadric, radius, 12, 12)
    glPopMatrix()


def draw_cylinder(x, y, z, base_radius, top_radius, height, color, rotation=0.0, axis=(0, 0, 1)):
    glPushMatrix()
    glColor3f(color[0], color[1], color[2])
    glTranslatef(x, y, z)
    if rotation != 0.0:
        glRotatef(rotation, axis[0], axis[1], axis[2])
    gluCylinder(quadric, base_radius, top_radius, height, 10, 4)
    glPopMatrix()


def draw_box(x, y, z, sx, sy, sz, color, rotation=0.0, axis=(0, 0, 1)):
    """Draw a scaled cube; uses only primitives from the Lab 03 template."""
    glPushMatrix()
    glTranslatef(x, y, z)
    if rotation != 0.0:
        glRotatef(rotation, axis[0], axis[1], axis[2])
    glScalef(sx, sy, sz)
    glColor3f(color[0], color[1], color[2])
    glutSolidCube(1.0)
    glPopMatrix()


def draw_ellipsoid(x, y, z, sx, sy, sz, color):
    """Draw an ellipsoid from the template's GLU sphere primitive."""
    glPushMatrix()
    glTranslatef(x, y, z)
    glScalef(sx, sy, sz)
    glColor3f(color[0], color[1], color[2])
    gluSphere(quadric, 1.0, 12, 10)
    glPopMatrix()


def draw_segment(x1, y1, z1, x2, y2, z2, radius, color, tip_radius=None):
    """Draw a tapered 3D segment between two points using a GLU cylinder."""
    dx, dy, dz = x2 - x1, y2 - y1, z2 - z1
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 0.001:
        return
    angle = math.degrees(math.acos(clamp(dz / length, -1.0, 1.0)))
    axis_x, axis_y = -dy, dx
    if tip_radius is None:
        tip_radius = radius * 0.65
    glPushMatrix()
    glTranslatef(x1, y1, z1)
    if abs(axis_x) + abs(axis_y) > 0.001:
        glRotatef(angle, axis_x, axis_y, 0)
    elif dz < 0:
        glRotatef(180, 1, 0, 0)
    glColor3f(color[0], color[1], color[2])
    gluCylinder(quadric, radius, tip_radius, length, 8, 3)
    glPopMatrix()


def draw_sky_backdrop():
    """Red-orange storm sky, inspired by reference image 3."""
    glBegin(GL_QUADS)
    glColor3f(0.035, 0.025, 0.065)
    glVertex3f(-1050, 930, -100)
    glColor3f(0.11, 0.025, 0.055)
    glVertex3f(1050, 930, -100)
    glColor3f(0.62, 0.12, 0.035)
    glVertex3f(1050, 930, 920)
    glColor3f(0.28, 0.035, 0.075)
    glVertex3f(-1050, 930, 920)
    glEnd()

    # Dark storm clouds frame a burning rift in the distance.
    draw_ellipsoid(-360, 910, 520, 270, 20, 125, (0.18, 0.025, 0.055))
    draw_ellipsoid(470, 905, 570, 310, 22, 155, (0.22, 0.025, 0.045))
    draw_ellipsoid(95, 900, 465, 205, 18, 130, (0.68, 0.105, 0.025))
    draw_ellipsoid(105, 885, 465, 135, 13, 88, (0.95, 0.25, 0.035))
    draw_ellipsoid(115, 870, 455, 65, 9, 48, (1.0, 0.48, 0.08))

    # Jagged lightning bolts, represented as thin 3D cylinders.
    lightning = (0.95, 0.38, 0.10)
    draw_segment(-260, 875, 760, -215, 870, 680, 4, lightning, 2)
    draw_segment(-215, 870, 680, -255, 865, 610, 3, lightning, 1)
    draw_segment(340, 875, 820, 285, 868, 730, 4, lightning, 2)
    draw_segment(285, 868, 730, 325, 860, 665, 3, lightning, 1)
    draw_segment(5, 875, 790, 45, 868, 700, 4, lightning, 2)
    draw_segment(45, 868, 700, 12, 860, 625, 3, lightning, 1)


def draw_road_and_puddles():
    """Broken wet street with blue reflections, based on reference image 3."""
    glBegin(GL_QUADS)
    glColor3f(0.025, 0.035, 0.055)
    glVertex3f(-ARENA_LIMIT, -ARENA_LIMIT, 0)
    glVertex3f(ARENA_LIMIT, -ARENA_LIMIT, 0)
    glVertex3f(ARENA_LIMIT, ARENA_LIMIT, 0)
    glVertex3f(-ARENA_LIMIT, ARENA_LIMIT, 0)

    # Main road.
    glColor3f(0.045, 0.052, 0.068)
    glVertex3f(-255, -ARENA_LIMIT, 1)
    glVertex3f(255, -ARENA_LIMIT, 1)
    glVertex3f(255, ARENA_LIMIT, 1)
    glVertex3f(-255, ARENA_LIMIT, 1)

    # Raised, almost-black sidewalks.
    glColor3f(0.065, 0.065, 0.075)
    glVertex3f(-ARENA_LIMIT, -ARENA_LIMIT, 2)
    glVertex3f(-255, -ARENA_LIMIT, 2)
    glVertex3f(-255, ARENA_LIMIT, 2)
    glVertex3f(-ARENA_LIMIT, ARENA_LIMIT, 2)
    glVertex3f(255, -ARENA_LIMIT, 2)
    glVertex3f(ARENA_LIMIT, -ARENA_LIMIT, 2)
    glVertex3f(ARENA_LIMIT, ARENA_LIMIT, 2)
    glVertex3f(255, ARENA_LIMIT, 2)

    # Faded road markings.
    glColor3f(0.20, 0.19, 0.17)
    for y in (-300, -165, -30, 105, 240, 375):
        glVertex3f(-5, y, 3)
        glVertex3f(5, y, 3)
        glVertex3f(5, y + 58, 3)
        glVertex3f(-5, y + 58, 3)
    glEnd()

    # Blue puddles catch the cold light from the abandoned street.
    draw_ellipsoid(-145, -165, 3, 72, 24, 1.2, (0.035, 0.12, 0.18))
    draw_ellipsoid(110, -20, 3, 85, 30, 1.2, (0.035, 0.105, 0.16))
    draw_ellipsoid(-35, 205, 3, 95, 25, 1.2, (0.025, 0.09, 0.15))
    draw_ellipsoid(205, 330, 3, 55, 19, 1.2, (0.08, 0.07, 0.11))

    # Road cracks and broken asphalt seams.
    crack = (0.012, 0.018, 0.028)
    draw_segment(-220, -280, 4, -165, -240, 4, 3, crack, 1)
    draw_segment(-165, -240, 4, -190, -185, 4, 2, crack, 1)
    draw_segment(40, -110, 4, 95, -80, 4, 3, crack, 1)
    draw_segment(95, -80, 4, 125, -25, 4, 2, crack, 1)
    draw_segment(-80, 245, 4, -25, 275, 4, 3, crack, 1)


def draw_ruined_building(x, y, width, depth, height, tint):
    """Simple block-built ruined architecture; no external models/textures."""
    front_y = y - depth / 2.0 - 2
    body = (tint[0], tint[1], tint[2])
    draw_box(x, y, height / 2.0, width, depth, height, body)

    # Dark window openings on the side facing the player.
    window_color = (0.018, 0.045, 0.075)
    rows = max(2, int(height // 75))
    cols = max(2, int(width // 70))
    for row in range(rows):
        for col in range(cols):
            wx = x - width * 0.34 + col * (width * 0.68 / max(1, cols - 1))
            wz = 42 + row * (height - 65) / max(1, rows - 1)
            if (row + col) % 4 != 1:
                draw_box(wx, front_y, wz, 27, 3, 35, window_color)
                # A few dim blue windows create the cold Upside Down glow.
                if (row * 2 + col) % 5 == 0:
                    draw_box(wx, front_y - 2, wz, 17, 2, 24, (0.035, 0.18, 0.25))

    # Broken roofline and hanging organic growth.
    draw_box(x - width * 0.28, y, height + 12, width * 0.36, depth * 0.72, 18,
             (0.025, 0.025, 0.04), -8, (0, 1, 0))
    root_color = (0.095, 0.035, 0.065)
    draw_segment(x - width * 0.28, front_y - 2, height * 0.78,
                 x - width * 0.18, front_y - 8, height * 0.35, 7, root_color, 2)
    draw_segment(x + width * 0.20, front_y - 2, height * 0.68,
                 x + width * 0.34, front_y - 8, height * 0.22, 6, root_color, 2)


def draw_abandoned_bus():
    """Large vine-covered bus on the left, echoing the third reference image."""
    x, y = -330.0, 55.0
    # Main shell and front windshield (the front faces the player, toward -Y).
    draw_box(x, y, 78, 142, 270, 132, (0.045, 0.075, 0.105))
    draw_box(x, y - 137, 82, 112, 4, 62, (0.018, 0.055, 0.078))
    draw_box(x, y - 139, 82, 4, 3, 62, (0.16, 0.12, 0.10))

    # Side windows face the road (+X side of the bus).
    for wy in (-45, 15, 75, 135):
        draw_box(x + 73, y + wy, 104, 4, 48, 43, (0.015, 0.055, 0.085))
        draw_box(x + 76, y + wy, 104, 2, 3, 46, (0.13, 0.12, 0.11))

    # Lower panels, bumper, headlights and wheels.
    draw_box(x, y - 140, 25, 150, 12, 18, (0.025, 0.035, 0.05))
    for side in (-1, 1):
        draw_ellipsoid(x + side * 43, y - 143, 42, 12, 3, 10, (0.25, 0.32, 0.32))
        draw_ellipsoid(x + 76, y - 65, 22, 19, 28, 19, (0.012, 0.014, 0.02))
        draw_ellipsoid(x + 76, y + 120, 22, 19, 28, 19, (0.012, 0.014, 0.02))

    # Thick Upside Down vines engulf the bus roof and side.
    vine_color = (0.12, 0.035, 0.07)
    draw_segment(x - 50, y - 85, 130, x - 18, y - 20, 155, 10, vine_color, 5)
    draw_segment(x - 18, y - 20, 155, x + 25, y + 35, 138, 8, vine_color, 3)
    draw_segment(x + 25, y + 35, 138, x + 73, y + 65, 82, 7, vine_color, 2)
    draw_segment(x + 45, y - 125, 115, x + 70, y - 70, 70, 8, vine_color, 3)
    draw_segment(x + 70, y - 70, 70, x + 83, y - 15, 20, 5, vine_color, 2)


def draw_abandoned_car(x, y, scale=1.0, color=(0.22, 0.19, 0.12)):
    """A damaged, vine-covered car; front is oriented toward the player (-Y)."""
    # Main body, hood and roof.
    draw_box(x, y, 34 * scale, 150 * scale, 205 * scale, 48 * scale, color)
    draw_box(x, y - 56 * scale, 57 * scale, 142 * scale, 80 * scale, 20 * scale,
             (0.28, 0.22, 0.12))
    draw_box(x, y + 23 * scale, 77 * scale, 112 * scale, 94 * scale, 47 * scale,
             (0.045, 0.075, 0.085))

    # Front/rear glass and side windows.
    draw_box(x, y - 25 * scale, 80 * scale, 100 * scale, 3 * scale, 35 * scale,
             (0.015, 0.055, 0.075))
    for side in (-1, 1):
        draw_box(x + side * 58 * scale, y + 22 * scale, 79 * scale,
                 3 * scale, 68 * scale, 32 * scale, (0.018, 0.065, 0.085))
        draw_ellipsoid(x + side * 65 * scale, y - 58 * scale, 22 * scale,
                       15 * scale, 25 * scale, 16 * scale, (0.012, 0.014, 0.018))
        draw_ellipsoid(x + side * 65 * scale, y + 58 * scale, 22 * scale,
                       15 * scale, 25 * scale, 16 * scale, (0.012, 0.014, 0.018))
        draw_ellipsoid(x + side * 49 * scale, y - 105 * scale, 43 * scale,
                       10 * scale, 3 * scale, 7 * scale, (0.48, 0.29, 0.10))

    # A broken door and vines crawling over the hood.
    draw_box(x + 77 * scale, y + 30 * scale, 44 * scale, 5 * scale, 65 * scale,
             34 * scale, (0.08, 0.07, 0.055), 18, (0, 0, 1))
    vine = (0.12, 0.035, 0.065)
    draw_segment(x - 62 * scale, y - 35 * scale, 60 * scale,
                 x - 25 * scale, y - 70 * scale, 66 * scale, 5 * scale, vine, 2)
    draw_segment(x - 25 * scale, y - 70 * scale, 66 * scale,
                 x + 28 * scale, y - 90 * scale, 58 * scale, 5 * scale, vine, 2)


def draw_street_lamp(x, y, height=230.0):
    """Cold blue street lamp from the stormy-town reference."""
    draw_cylinder(x, y, 0, 7, 4, height, (0.035, 0.045, 0.065))
    draw_segment(x, y, height - 8, x + 48, y - 5, height + 2, 5,
                 (0.045, 0.055, 0.075), 3)
    draw_box(x + 50, y - 5, height - 2, 32, 22, 9, (0.12, 0.16, 0.19))
    draw_ellipsoid(x + 50, y - 8, height - 10, 12, 10, 5, (0.45, 0.78, 0.95))


def draw_ground_roots():
    """Twisted roots across the road, inspired by the first reference image."""
    root = (0.075, 0.035, 0.065)
    blue_root = (0.035, 0.075, 0.105)
    segments = [
        (-430, -300, 5, -310, -250, 7, 13, root),
        (-310, -250, 7, -225, -285, 5, 10, root),
        (-225, -285, 5, -150, -210, 6, 8, root),
        (420, -300, 5, 320, -250, 7, 13, root),
        (320, -250, 7, 240, -175, 5, 9, root),
        (240, -175, 5, 170, -205, 5, 7, root),
        (-450, 80, 5, -345, 125, 8, 11, blue_root),
        (-345, 125, 8, -275, 75, 5, 8, blue_root),
        (445, 160, 5, 350, 205, 8, 11, blue_root),
        (350, 205, 8, 285, 160, 5, 8, blue_root),
        (-250, 350, 5, -170, 315, 8, 8, root),
        (255, 380, 5, 180, 330, 8, 8, root),
    ]
    for x1, y1, z1, x2, y2, z2, radius, color in segments:
        draw_segment(x1, y1, z1, x2, y2, z2, radius, color, radius * 0.45)

    # A few upright root clusters break the skyline around the road.
    draw_segment(-440, 190, 0, -405, 205, 105, 11, root, 4)
    draw_segment(-405, 205, 105, -370, 235, 145, 7, root, 2)
    draw_segment(435, 300, 0, 400, 275, 125, 11, root, 4)
    draw_segment(400, 275, 125, 370, 240, 160, 7, root, 2)


def draw_upsidedown_tunnel_growths():
    """Arching root structures recreate the dark tunnel in reference image 1."""
    blue_black = (0.025, 0.055, 0.085)
    red_black = (0.075, 0.025, 0.055)
    for y in (250, 505):
        # Left side of the arch, rising from the corrupted ground.
        draw_segment(-365, y, 0, -335, y + 4, 125, 16, blue_black, 8)
        draw_segment(-335, y + 4, 125, -260, y + 8, 220, 12, blue_black, 6)
        draw_segment(-260, y + 8, 220, -130, y + 12, 275, 10, red_black, 5)
        # Right side mirrors the left, leaving the road open in the middle.
        draw_segment(365, y, 0, 335, y + 4, 125, 16, blue_black, 8)
        draw_segment(335, y + 4, 125, 260, y + 8, 220, 12, blue_black, 6)
        draw_segment(260, y + 8, 220, 130, y + 12, 275, 10, red_black, 5)
        # Heavy roots stretch across the roof of the tunnel.
        draw_segment(-130, y + 12, 275, 0, y + 15, 292, 9, blue_black, 7)
        draw_segment(0, y + 15, 292, 130, y + 12, 275, 9, blue_black, 6)

    # Dangling tendrils silhouette against the blue glow.
    for x, y, length in ((-245, 315, 115), (-165, 455, 90),
                         (205, 350, 125), (285, 535, 100)):
        draw_segment(x, y, 265, x + 12, y - 5, 265 - length, 7, red_black, 2)
        draw_segment(x + 12, y - 5, 265 - length,
                     x - 8, y - 18, 225 - length, 4, blue_black, 1)


def draw_blue_dimension_glow():
    """A cold blue focal glow, echoing the flashlight-lit Upside Down image."""
    draw_ellipsoid(20, 285, 195, 52, 28, 66, (0.035, 0.20, 0.31))
    draw_ellipsoid(20, 278, 195, 25, 15, 35, (0.12, 0.48, 0.62))
    draw_ellipsoid(20, 270, 195, 10, 8, 17, (0.48, 0.82, 0.92))


def draw_ruined_town():
    """The combined abandoned-town / Upside Down scene from the 3 references."""
    draw_sky_backdrop()
    draw_road_and_puddles()

    # Far skyline first, then nearer buildings (painter's order; Lab 03 template
    # does not enable depth testing, so draw order is kept deliberate).
    draw_ruined_building(-470, 510, 220, 150, 290, (0.025, 0.035, 0.055))
    draw_ruined_building(475, 520, 245, 160, 315, (0.035, 0.035, 0.055))
    draw_ruined_building(-500, 285, 190, 155, 245, (0.035, 0.04, 0.06))
    draw_ruined_building(495, 310, 205, 170, 260, (0.035, 0.04, 0.06))

    # Broken signposts, utility poles and hanging cables.
    draw_cylinder(-455, 160, 0, 7, 5, 205, (0.035, 0.045, 0.06))
    draw_cylinder(455, 365, 0, 7, 5, 225, (0.035, 0.045, 0.06))
    draw_segment(-455, 160, 198, -330, 190, 190, 3, (0.07, 0.045, 0.055), 2)
    draw_segment(-330, 190, 190, -245, 210, 170, 2, (0.07, 0.045, 0.055), 1)
    draw_segment(455, 365, 215, 340, 350, 200, 3, (0.07, 0.045, 0.055), 2)

    draw_street_lamp(-430, 95, 215)
    draw_street_lamp(430, 310, 245)

    # Vehicle placement mirrors the left-side bus and right-side wrecked car.
    draw_abandoned_car(285, 145, 1.0, (0.23, 0.19, 0.12))
    draw_abandoned_bus()

    draw_ground_roots()
    draw_upsidedown_tunnel_growths()
    draw_blue_dimension_glow()


def draw_floor():
    # Kept as a separate function because the display callback already calls it.
    draw_road_and_puddles()


def draw_vines():
    for vine in vines:
        if not vine["alive"]:
            continue
        if vine["state"] == "falling":
            color = (0.32, 0.22, 0.12)
            fall = vine["fall_timer"]
        elif vine["trapping"] or vine["forced_timer"] > 0.0:
            color = (0.75, 0.08, 0.12)
        else:
            color = (0.16, 0.10, 0.13)

        fall_x = math.sin(vine["fall_timer"] * 8.0) * 24.0 if vine["state"] == "falling" else 0.0
        fall_z = -90.0 * fall if vine["state"] == "falling" else 0.0
        for start, end, radius, tip_radius in get_vine_segments(vine):
            draw_segment(
                start[0] + fall_x, start[1], start[2] + fall_z,
                end[0] + fall_x, end[1], end[2] + fall_z,
                radius, color, tip_radius,
            )
        if vine["state"] != "falling":
            tip = get_vine_segments(vine)[2][1]
            draw_sphere(tip[0], tip[1], tip[2], 7.0, color)


def draw_rift_anchors():
    for anchor in rift_anchors:
        if anchor["destroyed"]:
            continue
        shake = math.sin(game_time * 55.0) * anchor["shake"] * 8.0
        pulse = 1.0 + math.sin(game_time * 4.0) * 0.16
        glPushMatrix()
        glTranslatef(anchor["x"] + shake, anchor["y"], 72.0)
        glRotatef(game_time * 38.0, 0, 0, 1)
        glColor3f(0.55, 0.055, 0.78)
        gluSphere(quadric, 18.0 * pulse, 12, 12)
        glColor3f(0.20, 0.58, 0.92)
        integrity = anchor["health"] / anchor["max_health"]
        for index in range(4):
            if index >= max(1, math.ceil(integrity * 4.0)):
                continue
            glPushMatrix()
            glRotatef(index * 90.0 + game_time * 65.0, 0, 0, 1)
            shard_offset = 34.0 + (1.0 - integrity) * 24.0
            draw_box(
                shard_offset, 0.0, 0.0, 12.0, 12.0, 20.0,
                (0.25, 0.58, 0.95), game_time * 90.0, (1, 0, 0),
            )
            glPopMatrix()
        glPopMatrix()

    for fragment in rift_fragments:
        draw_box(
            fragment["x"], fragment["y"], fragment["z"],
            9.0, 9.0, 9.0, (0.45, 0.18, 0.75),
            fragment["angle"] + game_time * 110.0, (1, 1, 0),
        )


def draw_possession_debris():
    if possession["lift"] <= 0.0:
        return
    for index, debris in enumerate(possession_debris):
        angle = debris["angle"] + game_time * 105.0
        radians = math.radians(angle)
        radius = debris["radius"]
        x = player["x"] + math.cos(radians) * radius
        y = player["y"] + math.sin(radians) * radius
        z = 18.0 + possession["lift"] * 0.75 + index * 3.0
        draw_box(
            x, y, z,
            debris["size"], debris["size"] * 0.8, debris["size"],
            (0.30, 0.16, 0.42), angle, (1, 1, 1),
        )


def draw_possessed_player():
    body_yaw = player["yaw"] + math.sin(game_time * 4.0) * 48.0
    glPushMatrix()
    glTranslatef(player["x"], player["y"], possession["lift"] + 56.0)
    glRotatef(body_yaw, 0, 0, 1)
    glRotatef(possession["body_tilt"], 1, 0, 0)
    draw_ellipsoid(0, 0, 0, 17, 13, 30, (0.16, 0.055, 0.19))
    draw_ellipsoid(0, -2, 39, 13, 12, 15, (0.28, 0.09, 0.32))
    draw_ellipsoid(-5, -12, 42, 2.5, 2, 3, (0.95, 0.12, 0.32))
    draw_ellipsoid(5, -12, 42, 2.5, 2, 3, (0.95, 0.12, 0.32))
    draw_segment(-13, 0, 20, -32, -4, -4, 6, (0.22, 0.07, 0.25), 4)
    draw_segment(13, 0, 20, 32, -4, -4, 6, (0.22, 0.07, 0.25), 4)
    draw_segment(-8, 0, -24, -12, 4, -54, 7, (0.12, 0.045, 0.16), 5)
    draw_segment(8, 0, -24, 12, 4, -54, 7, (0.12, 0.045, 0.16), 5)
    glPopMatrix()


def draw_collapse_effects():
    if not collapse["active"]:
        return
    elapsed = collapse["elapsed"]
    tilt = min(68.0, elapsed * 3.0)
    for index, (x, y) in enumerate(((-270, -40), (270, 20), (-300, 275), (300, 330))):
        draw_cylinder(
            x, y, 0, 13, 7, 205, (0.12, 0.07, 0.12),
            min(tilt + index * 3.0, 75.0), (1, 0, 0),
        )

    for index in range(8):
        fall = (elapsed * 175.0 + index * 137.0) % 920.0
        x = ((index * 113) % 500) - 250
        y = 40.0 + ((index * 83) % 400)
        draw_box(
            x, y, 900.0 - fall,
            18.0, 16.0, 20.0, (0.20, 0.13, 0.18),
            elapsed * 90.0 + index * 41.0, (1, 0, 0),
        )
    draw_escape_gateway()


def draw_escape_gateway():
    gateway_x, gateway_y, _ = ESCAPE_GATEWAY
    scale = max(0.18, 1.0 - 0.82 * collapse["elapsed"] / COLLAPSE_DURATION)
    radius = 92.0 * scale
    center_z = 105.0
    glColor3f(0.18, 0.78, 1.0)
    glBegin(GL_LINE_LOOP)
    for index in range(48):
        angle = math.tau * index / 48.0
        glVertex3f(
            gateway_x + math.cos(angle) * radius,
            gateway_y,
            center_z + math.sin(angle) * radius,
        )
    glEnd()
    glColor3f(0.08, 0.28, 0.55)
    glBegin(GL_LINE_LOOP)
    for index in range(48):
        angle = math.tau * index / 48.0
        glVertex3f(
            gateway_x + math.cos(angle) * radius * 0.72,
            gateway_y - 1.0,
            center_z + math.sin(angle) * radius * 0.72,
        )
    glEnd()
    draw_ellipsoid(gateway_x, gateway_y, center_z, radius * 0.42, 3.0, radius * 0.64,
                   (0.04, 0.14, 0.32))


def draw_demogorgon(enemy):
    """Ground monster with a flower-like open head and elongated limbs."""
    x, y = enemy["x"], enemy["y"]
    skin = (0.25, 0.045, 0.065)
    raised_skin = (0.42, 0.075, 0.09)
    dark = (0.055, 0.012, 0.025)

    # Narrow torso, hunched shoulders and skull.
    draw_cylinder(x, y, 20, 22, 15, 66, skin)
    draw_ellipsoid(x, y - 2, 91, 23, 18, 28, raised_skin)
    draw_ellipsoid(x, y - 5, 117, 22, 19, 22, skin)
    draw_ellipsoid(x, y - 23, 116, 15, 3, 15, dark)

    # Four tapered petals open toward the player (-Y), like the reference creature.
    petal = (0.55, 0.10, 0.13)
    draw_segment(x, y - 8, 116, x - 32, y - 38, 117, 12, petal, 2)
    draw_segment(x, y - 8, 116, x + 32, y - 38, 117, 12, petal, 2)
    draw_segment(x, y - 8, 116, x, y - 37, 150, 11, petal, 2)
    draw_segment(x, y - 8, 116, x, y - 36, 84, 11, petal, 2)

    # Long arms and legs, with claw-like fingers.
    draw_segment(x - 17, y, 75, x - 43, y - 3, 37, 8, skin, 5)
    draw_segment(x + 17, y, 75, x + 43, y - 3, 37, 8, skin, 5)
    draw_segment(x - 43, y - 3, 37, x - 55, y - 15, 25, 5, raised_skin, 2)
    draw_segment(x + 43, y - 3, 37, x + 55, y - 15, 25, 5, raised_skin, 2)
    draw_segment(x - 10, y, 23, x - 17, y + 12, 0, 8, skin, 5)
    draw_segment(x + 10, y, 23, x + 17, y + 12, 0, 8, skin, 5)
    for side in (-1, 1):
        draw_segment(x + side * 53, y - 15, 25,
                     x + side * 64, y - 23, 13, 2.5, dark, 0.8)


def draw_demobat(enemy):
    """Flying creature with animated, angular membrane wings."""
    x, y, z = enemy["x"], enemy["y"], enemy["z"]
    flap = math.sin(game_time * 10.0) * 32.0
    body = (0.095, 0.035, 0.13)
    membrane = (0.20, 0.045, 0.22)
    draw_ellipsoid(x, y, z, 18, 25, 15, body)
    draw_ellipsoid(x, y - 17, z + 2, 11, 11, 10, (0.30, 0.055, 0.12))
    draw_ellipsoid(x - 5, y - 25, z + 5, 2.5, 2.5, 2.5, (0.95, 0.12, 0.10))
    draw_ellipsoid(x + 5, y - 25, z + 5, 2.5, 2.5, 2.5, (0.95, 0.12, 0.10))

    # Left wing.
    glPushMatrix()
    glTranslatef(x - 10, y + 1, z + 3)
    glRotatef(-flap, 0, 1, 0)
    glColor3f(membrane[0], membrane[1], membrane[2])
    glBegin(GL_QUADS)
    glVertex3f(0, 0, 0)
    glVertex3f(-48, 0, 20)
    glVertex3f(-88, 5, -12)
    glVertex3f(-34, 4, -25)
    glEnd()
    glPopMatrix()

    # Right wing.
    glPushMatrix()
    glTranslatef(x + 10, y + 1, z + 3)
    glRotatef(flap, 0, 1, 0)
    glColor3f(membrane[0], membrane[1], membrane[2])
    glBegin(GL_QUADS)
    glVertex3f(0, 0, 0)
    glVertex3f(48, 0, 20)
    glVertex3f(88, 5, -12)
    glVertex3f(34, 4, -25)
    glEnd()
    glPopMatrix()

    # Thin wing bones and rear claws.
    draw_segment(x, y, z + 2, x - 78, y + 5, z - 10, 3, body, 1)
    draw_segment(x, y, z + 2, x + 78, y + 5, z - 10, 3, body, 1)
    draw_segment(x, y + 15, z - 3, x, y + 32, z - 22, 4, body, 1)


def draw_enemies():
    for enemy in enemies:
        if enemy["health"] <= 0:
            continue
        if enemy["type"] == "demogorgon":
            draw_demogorgon(enemy)
        else:
            draw_demobat(enemy)


def draw_vecna():
    """Tall, sinewy Vecna with skull-like face and living vine growths."""
    if boss["health"] <= 0:
        return

    x, y = boss["x"], boss["y"]
    if boss["phase"] == 3:
        body_color = (0.43, 0.035, 0.055)
        raised = (0.66, 0.075, 0.085)
    elif boss["vulnerable_timer"] > 0.0:
        body_color = (0.48, 0.055, 0.075)
        raised = (0.78, 0.13, 0.16)
    else:
        body_color = (0.22, 0.025, 0.045)
        raised = (0.39, 0.045, 0.065)
    dark = (0.035, 0.008, 0.018)

    # Ribbed torso and narrow waist.
    draw_cylinder(x, y, 22, 29, 21, 88, body_color)
    draw_ellipsoid(x, y, 112, 23, 20, 27, raised)
    for z in (48, 62, 76, 90):
        draw_segment(x - 23, y - 18, z, x, y - 23, z - 3, 3.5, raised, 2)
        draw_segment(x, y - 23, z - 3, x + 23, y - 18, z, 3.5, raised, 2)

    # Long neck and skull-like head facing the player (-Y).
    draw_cylinder(x, y - 1, 105, 12, 10, 20, body_color)
    draw_ellipsoid(x, y - 2, 137, 26, 22, 31, raised)
    draw_ellipsoid(x, y - 21, 137, 18, 4, 20, body_color)
    draw_ellipsoid(x - 9, y - 24, 143, 5, 2.5, 6, dark)
    draw_ellipsoid(x + 9, y - 24, 143, 5, 2.5, 6, dark)
    draw_ellipsoid(x - 9, y - 27, 143, 2, 1.5, 2, (0.72, 0.035, 0.045))
    draw_ellipsoid(x + 9, y - 27, 143, 2, 1.5, 2, (0.72, 0.035, 0.045))
    draw_segment(x, y - 25, 139, x, y - 31, 128, 4, body_color, 2)
    draw_box(x, y - 25, 119, 15, 3, 4, dark)

    # Elongated arms and hands.
    draw_segment(x - 23, y, 94, x - 52, y - 5, 55, 11, body_color, 7)
    draw_segment(x + 23, y, 94, x + 52, y - 5, 55, 11, body_color, 7)
    draw_segment(x - 52, y - 5, 55, x - 62, y - 20, 25, 7, raised, 4)
    draw_segment(x + 52, y - 5, 55, x + 62, y - 20, 25, 7, raised, 4)
    for side in (-1, 1):
        for finger in (-1, 0, 1):
            draw_segment(x + side * 62, y - 20, 25,
                         x + side * (68 + abs(finger) * 3), y - 29, 10 + finger * 2,
                         2.3, dark, 0.8)

    # Thin legs and feet.
    draw_segment(x - 12, y + 1, 25, x - 17, y + 5, 0, 9, body_color, 6)
    draw_segment(x + 12, y + 1, 25, x + 17, y + 5, 0, 9, body_color, 6)
    draw_ellipsoid(x - 18, y - 8, 5, 13, 20, 5, dark)
    draw_ellipsoid(x + 18, y - 8, 5, 13, 20, 5, dark)

    # Branching tendrils growing from shoulders and back into the arena.
    vine = (0.12, 0.018, 0.045) if boss["phase"] < 3 else (0.32, 0.025, 0.055)
    for side in (-1, 1):
        draw_segment(x + side * 22, y + 7, 111,
                     x + side * 55, y + 35, 150, 8, vine, 4)
        draw_segment(x + side * 55, y + 35, 150,
                     x + side * 95, y + 58, 115, 6, vine, 2)
        draw_segment(x + side * 95, y + 58, 115,
                     x + side * 125, y + 82, 65, 4, vine, 1)
        draw_segment(x + side * 20, y + 12, 55,
                     x + side * 68, y + 50, 28, 7, vine, 2)


def draw_psychic_projectiles():
    for projectile in psychic_projectiles:
        draw_sphere(projectile["x"], projectile["y"], projectile["z"],
                    10, (0.95, 0.12, 0.22))


def draw_first_person_weapon():
    # Place the weapon in front of the camera using the camera's basis vectors.
    dx, dy, dz = get_aim_direction()
    yaw = math.radians(player["yaw"])
    pitch = math.radians(player["pitch"])
    right = (math.cos(yaw), -math.sin(yaw), 0.0)
    up = (-math.sin(yaw) * math.sin(pitch),
          -math.cos(yaw) * math.sin(pitch), math.cos(pitch))

    eye = (player["x"], player["y"], player["z"])
    wx = eye[0] + dx * 34 + right[0] * 15 - up[0] * 12
    wy = eye[1] + dy * 34 + right[1] * 15 - up[1] * 12
    wz = eye[2] + dz * 34 + right[2] * 15 - up[2] * 12

    glPushMatrix()
    glTranslatef(wx, wy, wz)
    glRotatef(-player["yaw"], 0, 0, 1)
    glRotatef(player["pitch"], 1, 0, 0)
    glRotatef(possession["body_tilt"], 0, 0, 1)

    if selected_weapon == "pistol":
        glColor3f(0.12, 0.13, 0.16)
        glPushMatrix()
        glScalef(11, 25, 9)
        glutSolidCube(1)
        glPopMatrix()
        glColor3f(0.07, 0.075, 0.09)
        glPushMatrix()
        glTranslatef(0, -8, -12)
        glScalef(8, 12, 18)
        glutSolidCube(1)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(0, 15, 0)
        glRotatef(-90, 1, 0, 0)
        glColor3f(0.22, 0.23, 0.25)
        gluCylinder(quadric, 3.5, 3.5, 17, 8, 2)
        glPopMatrix()
    else:
        glColor3f(0.30, 0.18, 0.08)
        glPushMatrix()
        glScalef(15, 27, 12)
        glutSolidCube(1)
        glPopMatrix()
        glColor3f(0.12, 0.10, 0.08)
        glPushMatrix()
        glTranslatef(0, -8, -13)
        glScalef(10, 13, 18)
        glutSolidCube(1)
        glPopMatrix()
        glPushMatrix()
        glTranslatef(0, 16, 0)
        glRotatef(-90, 1, 0, 0)
        glColor3f(0.75, 0.28, 0.06)
        gluCylinder(quadric, 6, 5, 18, 10, 2)
        glPopMatrix()

    glPopMatrix()


# --------------------------- Camera ---------------------------

def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(FOV_Y, WINDOW_WIDTH / WINDOW_HEIGHT, 0.1, 1800)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    if possession["active"]:
        orbit_yaw = math.radians(player["yaw"] + math.sin(game_time * 4.0) * 40.0)
        focus = (player["x"], player["y"], possession["lift"] + 56.0)
        shake_x = math.sin(game_time * 31.0) * 8.0
        shake_y = math.sin(game_time * 23.0) * 5.0
        shake_z = math.sin(game_time * 39.0) * 9.0
        eye = (
            focus[0] - math.sin(orbit_yaw) * 220.0 + shake_x,
            focus[1] - math.cos(orbit_yaw) * 220.0 + shake_y,
            focus[2] + 90.0 + shake_z,
        )
        forward = (focus[0] - eye[0], focus[1] - eye[1], focus[2] - eye[2])
        length = math.sqrt(sum(component * component for component in forward))
        forward = tuple(component / length for component in forward)
        horizontal_length = max(0.001, math.hypot(forward[0], forward[1]))
        right = (forward[1] / horizontal_length, -forward[0] / horizontal_length, 0.0)
        up = (
            right[1] * forward[2],
            -right[0] * forward[2],
            right[0] * forward[1] - right[1] * forward[0],
        )
        roll = math.radians(possession["body_tilt"])
        camera_up = (
            up[0] * math.cos(roll) + right[0] * math.sin(roll),
            up[1] * math.cos(roll) + right[1] * math.sin(roll),
            up[2] * math.cos(roll),
        )
        gluLookAt(
            eye[0], eye[1], eye[2],
            focus[0], focus[1], focus[2],
            camera_up[0], camera_up[1], camera_up[2],
        )
        return

    dx, dy, dz = get_aim_direction()
    horizontal_length = max(0.001, math.sqrt(dx * dx + dy * dy))
    right = (dy / horizontal_length, -dx / horizontal_length, 0.0)
    up = (
        right[1] * dz,
        -right[0] * dz,
        right[0] * dy - right[1] * dx,
    )
    roll = math.radians(possession["body_tilt"])
    camera_up = (
        up[0] * math.cos(roll) + right[0] * math.sin(roll),
        up[1] * math.cos(roll) + right[1] * math.sin(roll),
        up[2] * math.cos(roll),
    )
    shake_x = math.sin(game_time * 31.0) * 3.5 if possession["active"] else 0.0
    shake_y = math.sin(game_time * 23.0) * 2.0 if possession["active"] else 0.0
    shake_z = math.sin(game_time * 39.0) * 4.0 if possession["active"] else 0.0
    eye = (
        player["x"] + shake_x,
        player["y"] + shake_y,
        player["z"] + shake_z,
    )
    gluLookAt(
        eye[0], eye[1], eye[2],
        eye[0] + dx * 100,
        eye[1] + dy * 100,
        eye[2] + dz * 100,
        camera_up[0], camera_up[1], camera_up[2],
    )


# --------------------------- HUD ---------------------------

def draw_hud():
    weapon = weapons[selected_weapon]
    alive_enemies = sum(1 for enemy in enemies if enemy["health"] > 0)
    destroyed_anchors = sum(1 for anchor in rift_anchors if anchor["destroyed"])
    trapped = is_player_trapped_by_vines()

    draw_text(12, 775, "THE VEIL - HUNT OF THE FALLEN")
    draw_text(12, 748, f"HP: {int(player['health'])}/100    CORRUPTION: {int(player['corruption'])}%")
    draw_text(12, 721, f"WEAPON: {weapon['name']}    AMMO: {weapon['ammo']}/{weapon['reserve']}")
    draw_text(12, 694, f"ENEMIES: {alive_enemies}    VECNA HP: {int(boss['health'])}/{int(boss['max_health'])}    PHASE: {boss['phase']}")
    draw_text(12, 640, f"RIFT ANCHORS DESTROYED: {destroyed_anchors}/3")

    if boss["health"] > 0:
        if boss["vulnerable_timer"] > 0:
            draw_text(12, 667, "VECNA: VULNERABLE - FIRE NOW!")
        else:
            draw_text(12, 667, "VECNA: SHIELDED - SURVIVE HIS ATTACK")

    draw_text(493, 402, "+")
    draw_text(12, 62, "THE TOWN IS CORRUPTED - FOLLOW THE ROAD TOWARD THE RED RIFT")
    draw_text(12, 35, "W/S: MOVE   A/D: STRAFE   ARROWS: AIM   LEFT CLICK/SPACE: FIRE")
    draw_text(12, 12, "1: PISTOL   2: FLARE   Q: RESIST   E: ESCAPE RIFT   R: RELOAD/RESTART")

    if possession["active"]:
        draw_text(
            300, 640,
            f"POSSESSED - PRESS Q {POSSESSION_RESIST_PRESSES - possession['resistance']} MORE TIMES",
        )
    if trapped:
        draw_text(310, 610, "TRAPPED BY VINES - AIM AT A VINE AND FIRE THE FLARE GUN")
    if collapse["active"]:
        remaining = max(0, int(COLLAPSE_DURATION - collapse["elapsed"]))
        draw_text(360, 665, f"DIMENSIONAL COLLAPSE - ESCAPE IN {remaining}s")

    if time.time() < message_until:
        draw_text(310, 620, message_text)
    if game_over:
        draw_text(430, 390, "YOU DIED")
    elif victory:
        draw_text(395, 390, "VECNA DEFEATED")


# --------------------------- Input callbacks ---------------------------

def keyboardListener(key, x, y):
    key = key.lower()

    # R restarts the complete game after death or victory.
    # While playing, R continues to reload the selected weapon.
    if key == b'r' and (game_over or victory):
        reset_game()
        return

    if key == b'q' and possession["active"]:
        resist_possession()
        return

    # This file implements only Feature 9's final escape interaction; other
    # E interactions remain owned by the dimensional-travel and puzzle modules.
    if key == b'e':
        interact_with_world()
        return

    if game_over or victory:
        return

    if possession["active"] and key in (b'w', b'a', b's', b'd'):
        set_message("Psychic possession prevents movement. Press Q repeatedly to resist.", 1.0)
        return
    if is_player_trapped_by_vines() and key in (b'w', b'a', b's', b'd'):
        set_message("The vines hold you in place. Destroy them with the flare gun.", 1.0)
        return

    old_x, old_y = player["x"], player["y"]
    yaw = math.radians(player["yaw"])
    forward_x = math.sin(yaw)
    forward_y = math.cos(yaw)
    right_x = math.cos(yaw)
    right_y = -math.sin(yaw)
    move_speed = 22.0

    if key == b'w':
        player["x"] += forward_x * move_speed
        player["y"] += forward_y * move_speed
    elif key == b's':
        player["x"] -= forward_x * move_speed
        player["y"] -= forward_y * move_speed
    elif key == b'a':
        player["x"] -= right_x * move_speed
        player["y"] -= right_y * move_speed
    elif key == b'd':
        player["x"] += right_x * move_speed
        player["y"] += right_y * move_speed
    elif key == b'1':
        switch_weapon("pistol")
    elif key == b'2':
        switch_weapon("flare")
    elif key == b'r':
        reload_weapon()
    elif key == b' ':
        fire_weapon()

    player["x"] = clamp(player["x"], -ARENA_LIMIT + 25, ARENA_LIMIT - 25)
    player["y"] = clamp(player["y"], -ARENA_LIMIT + 25, ARENA_LIMIT - 25)
    if vine_blocks_position(player["x"], player["y"]) and not vine_blocks_position(old_x, old_y):
        player["x"], player["y"] = old_x, old_y
        set_message("Living vines block this path. Destroy them with the flare gun.", 1.2)


def specialKeyListener(key, x, y):
    # Arrow keys control aim because the supplied template does not register
    # a mouse-motion callback.
    if key == GLUT_KEY_LEFT:
        player["yaw"] -= 4.0
    elif key == GLUT_KEY_RIGHT:
        player["yaw"] += 4.0
    elif key == GLUT_KEY_UP:
        player["pitch"] += 3.0
    elif key == GLUT_KEY_DOWN:
        player["pitch"] -= 3.0

    player["pitch"] = clamp(player["pitch"], -35.0, 35.0)
    if player["yaw"] > 360:
        player["yaw"] -= 360
    elif player["yaw"] < -360:
        player["yaw"] += 360


def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        fire_weapon()


# --------------------------- Main display loop ---------------------------

def idle():
    global last_update_time, game_time
    now = time.time()
    dt = clamp(now - last_update_time, 0.0, 0.05)
    last_update_time = now
    game_time += dt
    update_game(dt)
    glutPostRedisplay()


def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    setupCamera()

    draw_ruined_town()
    draw_rift_anchors()
    draw_collapse_effects()
    draw_vines()
    draw_possession_debris()
    if possession["active"]:
        draw_possessed_player()
    draw_vecna()
    draw_enemies()
    draw_psychic_projectiles()
    if not possession["active"]:
        draw_first_person_weapon()
    draw_hud()

    glutSwapBuffers()


def main():
    global quadric
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"THE VEIL - Hunt of the Fallen | Features 1-3")

    quadric = gluNewQuadric()

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()


if __name__ == "__main__":
    main()
