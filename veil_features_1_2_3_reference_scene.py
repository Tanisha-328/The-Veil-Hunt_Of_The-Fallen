from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *

import math
import time

# Faculty Lab 03 graphics only.
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 800
window_api, window_handle, window_rect = None, None, None
FOV_Y = 72
LEVEL_BOUNDS = {1: (-205, 205, -430, 370), 2: (-1000, 1000, -900, 2450),
                3: (-375, 375, -450, 465)}
LAB_DOOR, BRIDGE_START, BRIDGE_END = 1350, 1390, 1570
COMBAT_GOALS = {1: 5, 2: 8}
BOSS_SCALE = 2.0
MAX_HEALTH = 150.0
POSSESSION_THRESHOLD, POSSESSION_RESIST_PRESSES = 100.0, 8
COLLAPSE_DURATION = 45.0
ESCAPE_GATEWAY = (0.0, -365.0, 0.0)
SUPPLY_POS = {1: (-140, -350), 2: (-260, 950), 3: (-270, -270)}
TOWN_BUILDINGS = ((-255, -135, 86, 102, 72, (0.12, 0.125, 0.14)),
                  (255, -65, 88, 98, 78, (0.105, 0.12, 0.14)),
                  (-250, 235, 90, 86, 84, (0.10, 0.11, 0.13)))

# Z is up; yaw 0 faces +Y.
player = {
    "x": 0.0,
    "y": -390.0,
    "z": 58.0,
    "yaw": 0.0,
    "pitch": 4.0,
    "health": MAX_HEALTH,
    "corruption": 0.0,
}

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
shot_effects = []
last_update_time = time.perf_counter()
game_time = 0.0

# GLUT repeats renew short input pulses.
input_pulses = {}
INPUT_PULSE = 0.14
PLAYER_SPEED = 155.0
LEVEL_NAMES = {1: "FALLEN HAWKINS", 2: "THE UPSIDE DOWN", 3: "VECNA'S FINAL DOMAIN"}
world = {"level": 1, "elapsed": None, "gateway": None, "switched": False,
         "grace": 0.0, "angle": 0.0, "visited": {1},
         "encounter": False, "title_until": 3.5, "score": 0,
         "kills": {1: 0, 2: 0, 3: 0}, "spawned": {1: 2, 2: 0},
         "wave_timer": {1: 2.5, 2: 2.5}, "rewarded": set(), "supply_after": 0.0}

gateways = [
    {"levels": (1, 2), "positions": {1: (0, 235), 2: (0, -300)},
     "arrival": {1: (0, 80), 2: (0, -720)}},
]
TRAVEL_DURATION = 2.8

WORLD_BLOCKERS = {1: tuple(b[:5] for b in TOWN_BUILDINGS) + ((130, 35, 90, 26, 45),),
                  2: ((0, 1170, 132, 32, 190), (-520, 1760, 160, 260, 180),
                      (520, 1760, 160, 260, 200), (-520, 2130, 170, 150, 145),
                      (520, 2170, 170, 170, 160)), 3: ()}
PUZZLE_POS = (0.0, 1170.0)
PUZZLE_SOLUTION = (0, 4, 2)
puzzle = {"steps": [2, 6, 5], "angles": [90.0, 270.0, 225.0], "selected": 0,
          "mode": False, "solved": False, "unlock": 0.0, "door": 0.0, "bridge": 0.0,
          "view": None}
SHIELD_RADIUS = 72.0
shield = {"durability": 100.0, "active": False, "spread": 0.0, "angle": 0.0,
          "impact": 0.0, "hit_angle": 0.0, "break_time": 0.0, "origin": (0, 0, 58),
          "toggle_after": 0.0, "taught": False, "hint_until": 0.0,
          "pickup_amount": 0, "pickup_until": 0.0}
crystals = [dict(level=level, x=x, y=y, collected=False, effect=0.0)
            for level, x, y in ((2, -300, -220), (2, 320, 850), (2, -240, 1900),
                                (3, -270, -190), (3, 275, 60), (3, -250, 305))]
message_text = "Follow the abandoned street. Stay alert."
message_until = time.time() + 5.0

quadric = None

enemies = [dict(type="demobat", level=1, x=x, y=y, z=z, health=65.0, max_health=65.0,
                state="CHASE", attack_cooldown=1.4, seed=i * math.pi)
           for i, (x, y, z) in enumerate(((-70.0, -70.0, 135.0), (70.0, -30.0, 145.0)))]

boss = {
    "x": 0.0,
    "y": 260.0,
    "z": 0.0,
    "health": 300.0,
    "max_health": 300.0,
    "attack_cooldown": 2.0,
    "vulnerable_timer": 0.0,
    "summon_cooldown": 18.0,
    "vine_active_timer": 0.0,
}

psychic_projectiles = []

def create_vines():
    return [dict(level=level, x=x, y=y, health=55.0, max_health=55.0,
                 growth=0.0, state="idle", alive=True, blocks_path=blocks,
                 forced_timer=0.0, trap_cooldown=0.0, trapping=False,
                 hold_time=0.0, rest_timer=0.0, shake=0.0, fall_timer=0.0)
            for level, x, y, blocks in ((2, -260, 450, False), (2, 300, 990, True),
                                        (2, -260, 2070, False),
                                        (3, -235, -60, False), (3, 235, 185, True),
                                        (3, -100, 355, False))]

def create_rift_anchors():
    return [dict(x=x, y=y, health=100.0, max_health=100.0, destroyed=False, shake=0.0)
            for x, y in ((-270, 40), (270, 140), (0, 380))]

vines = create_vines()
rift_anchors, rift_fragments = create_rift_anchors(), []
possession = dict(active=False, lift=0.0, resistance=0, body_tilt=0.0, view=0.0)
collapse = dict(active=False, elapsed=0.0)

boss_defeated = False
game_over = False
victory = False

def set_message(text, duration=2.0):
    global message_text, message_until
    message_text = text
    message_until = time.time() + duration

def reset_game():
    global enemies, boss, psychic_projectiles, vines, rift_anchors
    global boss_defeated, game_over, victory
    global selected_weapon, last_shot_time, last_update_time, game_time

    player.update({
        "x": 0.0,
        "y": -390.0,
        "z": 58.0,
        "yaw": 0.0,
        "pitch": 4.0,
        "health": MAX_HEALTH,
        "corruption": 0.0,
    })

    weapons["pistol"].update({"ammo": 12, "capacity": 12, "reserve": 48})
    weapons["flare"].update({"ammo": 3, "capacity": 3, "reserve": 12})
    selected_weapon = "pistol"
    last_shot_time = 0.0
    shot_effects.clear()

    enemies = [dict(type="demobat", level=1, x=x, y=y, z=z, health=65.0, max_health=65.0,
                    state="CHASE", attack_cooldown=1.4, seed=i * math.pi)
               for i, (x, y, z) in enumerate(((-70.0, -70.0, 135.0), (70.0, -30.0, 145.0)))]

    boss = {
        "x": 0.0,
        "y": 260.0,
        "z": 0.0,
        "health": 300.0,
        "max_health": 300.0,
        "attack_cooldown": 2.0,
        "vulnerable_timer": 0.0,
        "summon_cooldown": 18.0,
        "vine_active_timer": 0.0,
    }

    psychic_projectiles = []
    vines = create_vines()
    rift_anchors = create_rift_anchors()
    rift_fragments.clear()
    possession.update(active=False, lift=0.0, resistance=0, body_tilt=0.0, view=0.0)
    collapse.update(active=False, elapsed=0.0)

    boss_defeated = False
    game_over = False
    victory = False
    game_time = 0.0
    input_pulses.clear()
    world.update(level=1, elapsed=None, gateway=None, switched=False,
                 grace=0.0, angle=0.0, visited={1},
                 encounter=False, title_until=3.5, score=0,
                 kills={1: 0, 2: 0, 3: 0}, spawned={1: 2, 2: 0},
                 wave_timer={1: 2.5, 2: 2.5}, rewarded=set(), supply_after=0.0)
    puzzle.update(steps=[2, 6, 5], angles=[90.0, 270.0, 225.0], selected=0,
                  mode=False, solved=False, unlock=0.0, door=0.0, bridge=0.0, view=None)
    shield.update(durability=100.0, active=False, spread=0.0, angle=0.0,
                  impact=0.0, hit_angle=0.0, break_time=0.0, origin=(0, 0, 58),
                  toggle_after=0.0, taught=False, hint_until=0.0,
                  pickup_amount=0, pickup_until=0.0)
    for crystal in crystals:
        crystal.update(collected=False, effect=0.0)
    last_update_time = time.perf_counter()
    set_message("Follow the abandoned street. Stay alert.", 3.0)

def clamp(value, low, high):
    return max(low, min(high, value))

def start_possession():
    if possession["active"]:
        return
    input_pulses.clear()
    possession["active"] = True
    possession["resistance"] = 0
    request_vine_activation(4.5)
    set_message("POSSESSED! PRESS Q EIGHT TIMES TO BREAK FREE!", 5.0)

def add_psychic_corruption(amount):
    if possession["active"] or world["grace"] > 0:
        return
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
        world["grace"] = max(world["grace"], 2.5)
        boss["attack_cooldown"] = max(boss["attack_cooldown"], 3.0)
        psychic_projectiles.clear()
        for vine in vines:
            if vine["level"] == world["level"]:
                vine.update(trapping=False, growth=0.15, rest_timer=3.0, forced_timer=0.0)
        set_message("You broke free from Vecna's possession!", 3.0)
    else:
        set_message(
            f"Resisting possession: {possession['resistance']}/{POSSESSION_RESIST_PRESSES}",
            1.0,
        )

def update_possession(dt):
    if possession["active"]:
        possession["lift"] = min(82.0, possession["lift"] + 42.0 * dt)
        target_tilt = math.sin(game_time * 1.8) * 12.0
        possession["body_tilt"] += (target_tilt - possession["body_tilt"]) * min(1, 3.0 * dt)
    else:
        possession["lift"] = max(0.0, possession["lift"] - 38.0 * dt)
        possession["body_tilt"] *= max(0.0, 1.0 - 4.0 * dt)
    target = 1.0 if possession["active"] else 0.0
    possession["view"] += clamp(target - possession["view"], -2.5 * dt, 2.5 * dt)
    player["z"] = 58.0 + possession["lift"]

def get_vine_segments(vine):
    dx = player["x"] - vine["x"]
    dy = player["y"] - vine["y"]
    distance = math.sqrt(dx * dx + dy * dy)
    if distance > 0.001:
        dx /= distance
        dy /= distance
    else:
        dx, dy = 0.0, -1.0

    wave = math.sin(game_time * 2.8 + vine["x"] * 0.025) * (6 + vine["growth"] * 12)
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
    segments = (
        (base, joint, 15.0, 10.0),
        (joint, bend, 10.0, 7.0),
        (bend, tip, 7.0, 3.0),
        (joint, branch, 6.0, 2.5),
    )
    if (vine["level"] == 3 and growth > 0.2 and 120 < distance < 480
            and (vine["forced_timer"] > 0 or possession["active"])):
        side = 1 if vine["x"] < player["x"] else -1
        reach = min(distance - 75, growth * 300)
        lift = possession["lift"]
        curl = (vine["x"] + dx * reach * 0.75 + side_x * side * 65 * growth,
                vine["y"] + dy * reach * 0.75 + side_y * side * 65 * growth,
                30 + growth * (28 + lift * 0.35))
        edge = (vine["x"] + dx * reach + side_x * side * 45 * growth,
                vine["y"] + dy * reach + side_y * side * 45 * growth,
                14 + growth * (24 + lift * 0.45))
        segments += ((bend, curl, 6 * growth, 3 * growth),
                     (curl, edge, 3 * growth, 0.6 * growth))
    return segments

def request_vine_activation(duration):

    boss["vine_active_timer"] = max(boss["vine_active_timer"], duration)
    for vine in vines:
        if vine["level"] == world["level"] and vine["state"] not in ("falling", "destroyed"):
            vine["forced_timer"] = max(vine["forced_timer"], duration)

def update_vines(dt):
    for vine in vines:
        if not vine["alive"] or vine["level"] != world["level"]:
            continue
        if vine["state"] == "falling":
            vine["fall_timer"] += dt
            if vine["fall_timer"] >= 1.4:
                vine["state"] = "destroyed"
                vine["alive"] = False
            continue

        vine["forced_timer"] = max(0.0, vine["forced_timer"] - dt)
        vine["trap_cooldown"] = max(0.0, vine["trap_cooldown"] - dt)
        vine["rest_timer"] = max(0.0, vine["rest_timer"] - dt)
        vine["shake"] = max(0.0, vine["shake"] - dt)
        distance = math.hypot(player["x"] - vine["x"], player["y"] - vine["y"])
        if vine["rest_timer"] <= 0 and (distance <= 260.0 or vine["forced_timer"] > 0.0):
            vine["growth"] = min(1.0, vine["growth"] + 0.38 * dt)
        elif not vine["trapping"]:
            vine["growth"] = max(0.0, vine["growth"] - 0.08 * dt)

        tip = get_vine_segments(vine)[2][1]
        tip_distance = distance_3d(
            tip[0], tip[1], tip[2], player["x"], player["y"], player["z"]
        )
        is_trapping = vine["growth"] >= 0.55 and tip_distance <= 62.0 and vine["rest_timer"] <= 0
        vine["hold_time"] = vine["hold_time"] + dt if is_trapping else 0.0
        if vine["hold_time"] >= 2.2:
            vine.update(growth=0.15, rest_timer=3.0, hold_time=0.0)
            is_trapping = False
        if is_trapping and not vine["trapping"]:
            set_message("Living vines have trapped you! Destroy them with the flare gun.", 2.0)
        vine["trapping"] = is_trapping
        if is_trapping:
            vine["state"] = "trapping"
            if vine["trap_cooldown"] <= 0.0 and not possession["active"] and world["grace"] <= 0:
                player["health"] = max(0.0, player["health"] - 5.0)
                vine["trap_cooldown"] = 1.0
                set_message("The vines constrict and injure you!", 1.0)
        elif vine["growth"] > 0.01:
            vine["state"] = "growing"
        else:
            vine["state"] = "idle"

def is_player_trapped_by_vines():
    return any(vine["alive"] and vine["level"] == world["level"] and vine["trapping"] for vine in vines)

def vine_blocks_position(x, y):
    return any(
        vine["alive"] and vine["level"] == world["level"]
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
        world["score"] += 50
        set_message("Flare hit! The vine shrinks and falls apart; the path is clear.", 2.0)
    else:
        set_message(f"Vine damaged: {int(vine['health'])} health remains.")

def damage_rift_anchor(anchor, damage):
    if world["level"] != 3 or anchor["destroyed"]:
        return
    anchor["health"] = max(0.0, anchor["health"] - damage)
    anchor["shake"] = 0.5
    if anchor["health"] > 0.0:
        set_message(f"Rift anchor damaged: {int(anchor['health'])} health remains.")
        return

    anchor["destroyed"] = True
    world["score"] += 200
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
        f"ANCHOR DESTROYED - VECNA WEAKENED ({destroyed_count}/3)",
        4.0,
    )
    if destroyed_count == 3:
        begin_dimensional_collapse()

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
    if collapse["active"] or not boss_defeated or not all(a["destroyed"] for a in rift_anchors):
        return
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
    if world["level"] != 3 or not collapse["active"]:
        return False
    gateway_x, gateway_y, _ = ESCAPE_GATEWAY
    distance = math.hypot(player["x"] - gateway_x, player["y"] - gateway_y)
    gateway_radius = max(35.0, 90.0 * (1.0 - 0.82 * collapse["elapsed"] / COLLAPSE_DURATION))
    if distance <= gateway_radius:
        collapse["active"] = False
        victory = True
        input_pulses.clear()
        world["score"] += 500
        set_message("You escaped the collapsing dimension!", 20.0)
    else:
        set_message("Reach the shrinking escape rift before pressing E.")
    return True

def combat_complete(level):
    required = COMBAT_GOALS[level]
    return world["kills"][level] >= required and world["spawned"].get(level, 0) >= required

def spawn_safe(enemy_type, elite=False):
    level = world["level"]
    if level == 2 and enemy_type == "demobat":
        return False
    sites = ({1: [(-140, -120), (140, 60), (-130, 270), (130, 280), (0, -300)],
              2: [(-350, -400), (350, -170), (-400, 200), (380, 520), (-350, 750),
                  (360, 1000), (-340, 1130), (350, 1730), (-380, 1980), (350, 2240)],
              3: [(-290, -260), (290, -230), (-290, 330), (290, 350)]})[level]
    sites = [p for p in sites if not blocked_in_world(*p, 20)
             and (level != 2 or ((p[1] < LAB_DOOR - 50 if player["y"] < BRIDGE_END else p[1] > BRIDGE_END + 35)
                                and abs(p[1] - player["y"]) < 600))
             and math.dist(p, (player["x"], player["y"])) >= 200
             and all(math.dist(p, (e["x"], e["y"])) > 75 for e in enemies
                     if e["level"] == level and e["health"] > 0)]
    if not sites:
        return False
    if level == 2:
        side = -1 if world["spawned"][2] % 2 == 0 else 1
        sites = [p for p in sites if p[0] * side > 0] or sites
        sites = [p for p in sites if p[1] >= player["y"] + 80] or sites
    x, y = min(sites, key=lambda p: math.dist(p, (player["x"], player["y"])))
    if not spawn_enemy(enemy_type, x, y, 145):
        return False
    enemies[-1].update(elite=elite and enemy_type == "demogorgon", seed=len(enemies) * 1.7,
                       awake=True)
    if elite and enemy_type == "demogorgon":
        enemies[-1].update(health=150.0, max_health=150.0)
    return True

def update_waves(dt):
    level = world["level"]
    if level == 3 or puzzle["mode"]:
        return
    living = sum(e["level"] == level and e["health"] > 0 for e in enemies)
    if living:
        return
    spawned = world["spawned"][level]
    reward = (level, spawned)
    if spawned and reward not in world["rewarded"]:
        world["rewarded"].add(reward)
        player["health"] = min(MAX_HEALTH, player["health"] + 10)
        weapons["pistol"]["reserve"] += 12
        weapons["flare"]["reserve"] += 1
        set_message("Wave cleared. Health and reserve ammunition recovered.", 2.5)
    limit = COMBAT_GOALS[level]
    if spawned >= limit:
        return
    if level == 2:
        if player["y"] < (-650, -450, -100, -100, 350, 800, 1680, 1950)[spawned]:
            return
        if spawned >= 6 and (not puzzle["solved"] or puzzle["bridge"] < 1):
            return
    world["wave_timer"][level] = max(0, world["wave_timer"][level] - dt)
    if world["wave_timer"][level] > 0:
        return
    count = 2 if level == 1 or spawned == 2 else 1
    for _ in range(min(count, limit - spawned)):
        index = world["spawned"][level]
        kind = "demobat" if level == 1 else "demogorgon"
        if spawn_safe(kind, elite=level == 2 and index >= COMBAT_GOALS[2] - 2):
            world["spawned"][level] += 1
    world["wave_timer"][level] = 2.0 if level == 2 else 2.5
    set_message("Creatures approach. Keep space and aim at their bodies.", 2.5)

def damage_enemy(enemy, damage):
    if enemy["health"] <= 0:
        return
    enemy.update(health=max(0, enemy["health"] - damage), hit_timer=0.22, awake=True)
    if enemy.get("spit_timer", 0) > 0:
        enemy.update(spit_timer=0.0, ranged_cooldown=1.5, state="CHASE")
    if enemy["health"] <= 0:
        enemy.update(state="DEAD", death_time=0.0)
        if not enemy.get("scored", False):
            enemy["scored"] = True
            world["score"] += 100 if enemy["type"] == "demogorgon" else 150
            world["kills"][enemy["level"]] += 1
        set_message(f"{enemy['type'].title()} eliminated!", 1.2)
    else:
        set_message(f"Hit {enemy['type'].title()} for {int(damage)} damage.", 0.7)

def update_puzzle(dt):
    for i in range(3):
        target = puzzle["steps"][i] * 45
        delta = (target - puzzle["angles"][i] + 180) % 360 - 180
        puzzle["angles"][i] = (puzzle["angles"][i] + clamp(delta, -135 * dt, 135 * dt)) % 360
    aligned = tuple(puzzle["steps"]) == PUZZLE_SOLUTION and all(
        abs((puzzle["angles"][i] - PUZZLE_SOLUTION[i] * 45 + 180) % 360 - 180) < 0.5 for i in range(3))
    if world["level"] == 2 and aligned and not puzzle["solved"]:
        puzzle["solved"] = True
        if puzzle["mode"]:
            player["yaw"], player["pitch"] = puzzle["view"]
        puzzle["mode"] = False
        world["score"] += 300
        player["health"] = min(MAX_HEALTH, player["health"] + 15)
        world["grace"] = max(world["grace"], 1.5)
        set_message("Ring lock aligned! Laboratory door and bridge activating.", 3.0)
    if puzzle["solved"]:
        puzzle["unlock"] = min(2.4, puzzle["unlock"] + dt)
        puzzle["door"] = clamp(puzzle["unlock"] / 1.4, 0, 1)
        puzzle["bridge"] = 1.0 if puzzle["unlock"] >= 2.4 else max(0, (puzzle["unlock"] - 0.8) / 1.6)

def collision_boxes():
    boxes = list(WORLD_BLOCKERS[world["level"]])
    if world["level"] == 2:
        x, y, width, depth, height = boxes[0]
        boxes[0] = (x - 220 * puzzle["door"], y, width, depth, height)
        edge = LEVEL_BOUNDS[2][1]
        for side in (-1, 1):
            boxes.append((side * (edge + 90) / 2, LAB_DOOR, edge - 90, 24, 145))
            boxes.append((side * (45 + 130 * puzzle["door"]), LAB_DOOR, 90, 20, 130))
        middle, gap = (BRIDGE_START + BRIDGE_END) / 2, BRIDGE_END - BRIDGE_START
        if puzzle["bridge"] < 1:
            boxes.append((0, middle, edge * 2, gap, 0))
        else:
            for side in (-1, 1):
                boxes.append((side * (edge + 90) / 2, middle, edge - 90, gap, 0))
    return boxes

def blocked_in_world(x, y, radius=25.0, min_height=0):
    left, right, bottom, top = LEVEL_BOUNDS[world["level"]]
    return (not (left + radius <= x <= right - radius and bottom + radius <= y <= top - radius)
            or any(height >= min_height and abs(x - bx) < sx / 2 + radius
                   and abs(y - by) < sy / 2 + radius
                   for bx, by, sx, sy, height in collision_boxes()))

def move_in_world(actor, dx, dy, radius=25.0, min_height=0):
    left, right, bottom, top = LEVEL_BOUNDS[world["level"]]
    steps = max(1, math.ceil(max(abs(dx), abs(dy)) / max(1, radius / 2)))
    for _ in range(steps):
        for axis, step in (("x", dx / steps), ("y", dy / steps)):
            low, high = (left, right) if axis == "x" else (bottom, top)
            value = clamp(actor[axis] + step, low + radius, high - radius)
            x, y = (value, actor["y"]) if axis == "x" else (actor["x"], value)
            if not blocked_in_world(x, y, radius, min_height):
                actor[axis] = value

def toggle_shield():
    if (world["level"] == 1 or world["elapsed"] is not None or puzzle["mode"]
            or game_over or victory or game_time < shield["toggle_after"]):
        return
    shield["toggle_after"] = game_time + 0.3
    if shield["durability"] <= 0 or shield["break_time"] > 0:
        set_message("Shield depleted. Collect an energy crystal.")
        return
    shield["active"] = not shield["active"]
    set_message("Shield deploying. Melee still hurts!" if shield["active"] else "Shield retracting.", 1.7)

def update_shield(dt):
    incompatible = game_over or victory or world["level"] == 1 or world["elapsed"] is not None or puzzle["mode"]
    if incompatible:
        shield["active"] = False
    shield["spread"] = clamp(shield["spread"] + dt * (3.5 if shield["active"] else -4), 0, 1)
    shield["angle"] = (shield["angle"] + dt * 22) % 360
    shield["impact"] = max(0, shield["impact"] - dt)
    shield["break_time"] = max(0, shield["break_time"] - dt)
    for crystal in crystals:
        crystal["effect"] = max(0, crystal["effect"] - dt)
        if (incompatible or crystal["level"] != world["level"] or crystal["collected"]
                or shield["durability"] >= 100):
            continue
        if math.dist((player["x"], player["y"]), (crystal["x"], crystal["y"])) < 38:
            restored = min(25, 100 - shield["durability"])
            shield["durability"] += restored
            crystal.update(collected=True, effect=0.65)
            shield.update(pickup_amount=restored, pickup_until=game_time + 3.0)
            set_message(f"+{restored:g} SHIELD ENERGY", 3.0)

def intercept_psychic(projectile, start, end):
    if not shield["active"] or shield["durability"] <= 0 or world["level"] == 1:
        return False
    direction = tuple(b - a for a, b in zip(start, end))
    length = math.sqrt(sum(d * d for d in direction))
    center = (player["x"], player["y"], player["z"])
    radius = max(30, SHIELD_RADIUS * shield["spread"])
    if math.dist(start, center) <= radius:
        t = 0.0
    elif length > 0:
        hit = ray_sphere_hit(start, tuple(d / length for d in direction), center, radius)
        if hit is None or hit > length:
            return False
        t = hit / length
    else:
        return False
    impact = tuple(a + d * t for a, d in zip(start, direction))
    shield["hit_angle"] = math.degrees(math.atan2(impact[0] - center[0], impact[1] - center[1]))
    shield["impact"] = 0.4
    shield["durability"] = max(0, shield["durability"] - projectile["damage"])
    if shield["durability"] <= 0:
        shield.update(active=False, spread=0.0, break_time=1.0, origin=center)
        set_message("Shield shattered! Dodge and find energy crystals.", 2.5)
    else:
        set_message("Mouth bolt blocked!" if projectile.get("kind") == "venom" else "Psychic attack blocked!", 1.2)
    return True

def gateway_visible(gate):
    return world["level"] in gate["levels"]

def nearby_gateway():
    return next((gate for gate in gateways if gateway_visible(gate)
                 and math.dist((player["x"], player["y"]), gate["positions"][world["level"]]) <= 105), None)

def boss_present():
    return world["level"] == 3

def handle_interaction():
    if world["elapsed"] is not None or world["grace"] > 0 or game_over or victory:
        return False
    if possession["active"]:
        set_message("Press Q eight times to break possession.")
        return True
    if interact_with_world():
        return True
    if puzzle["mode"]:
        puzzle["mode"] = False
        player["yaw"], player["pitch"] = puzzle["view"]
        input_pulses.clear()
        world["grace"] = max(world["grace"], 0.6)
        return True
    if world["level"] == 2 and math.dist((player["x"], player["y"]), PUZZLE_POS) <= 180:
        if puzzle["solved"]:
            set_message("The ring lock is already open.")
        else:
            puzzle.update(mode=True, view=(player["yaw"], player["pitch"]))
            input_pulses.clear()
        return True
    gate = nearby_gateway()
    if gate is None:
        return False
    if world["level"] == 1 and not combat_complete(1):
        set_message("Defeat five Demobats to unseal this rift.")
        return True
    world.update(elapsed=0.0, gateway=gate, switched=False)
    input_pulses.clear()
    psychic_projectiles.clear()
    for vine in vines:
        vine["trapping"] = False
    set_message("The gateway is opening...", TRAVEL_DURATION)
    return True

def update_gateway(dt):
    world["grace"] = max(0.0, world["grace"] - dt)
    elapsed = world["elapsed"]
    surge = math.sin(math.pi * elapsed / TRAVEL_DURATION) if elapsed is not None else 0.0
    world["angle"] = (world["angle"] + dt * (16 + surge * 210)) % 360
    if elapsed is None:
        if (world["level"] == 2 and player["y"] >= 2280 and puzzle["solved"]
                and puzzle["bridge"] >= 1 and combat_complete(2) and not possession["active"]):
            world.update(level=3, encounter=True, grace=3.5, title_until=game_time + 5)
            world["visited"].add(3)
            player.update(x=0.0, y=-390.0, yaw=0.0, pitch=8.0)
            input_pulses.clear()
            psychic_projectiles.clear()
            shot_effects.clear()
            for vine in vines:
                vine["trapping"] = False
            set_message("VECNA AWAITS. Break his three anchors, then end him.", 5.0)
        return
    world["elapsed"] += dt
    if not world["switched"] and world["elapsed"] >= TRAVEL_DURATION / 2:
        gate = world["gateway"]
        world["level"] = next(level for level in gate["levels"] if level != world["level"])
        if world["level"] not in world["visited"]:
            player["health"] = min(MAX_HEALTH, player["health"] + 25)
            weapons["pistol"]["reserve"] += 24
            weapons["flare"]["reserve"] += 3
        world["visited"].add(world["level"])
        world["encounter"] = False
        world["title_until"] = game_time + 3.5
        threats = [(e["x"], e["y"]) for e in enemies
                   if e["health"] > 0 and e["level"] == world["level"]]
        left, right, bottom, top = LEVEL_BOUNDS[world["level"]]
        ax, ay = gate["arrival"][world["level"]]
        candidates = [(ax + dx, ay + dy) for dy in (0, -120, 120) for dx in (0, -150, 150)]
        candidates = [p for p in candidates if left + 25 <= p[0] <= right - 25
                      and bottom + 25 <= p[1] <= top - 25 and not blocked_in_world(*p)]
        def clearance(p):
            return min((math.hypot(p[0] - x, p[1] - y) for x, y in threats), default=1000)
        if not candidates:
            world.update(elapsed=None, gateway=None, switched=False, grace=1.0)
            set_message("Arrival obstructed. Restart to return to Hawkins.", 4)
            return
        arrival = next((p for p in candidates if clearance(p) >= 170), max(candidates, key=clearance))
        player["x"], player["y"] = arrival
        psychic_projectiles.clear()
        world["switched"] = True
        set_message(f"LEVEL {world['level']}: {LEVEL_NAMES[world['level']]}", 4.0)
    if world["elapsed"] >= TRAVEL_DURATION:
        world.update(elapsed=None, gateway=None, switched=False, grace=0.9)
        input_pulses.clear()

def ray_barrier_hit(origin, direction, barrier):
    bx, by, sx, sy, height = barrier
    near, far = 0.0, 750.0
    for value, speed, low, high in zip(origin, direction,
                                      (bx - sx / 2, by - sy / 2, 0),
                                      (bx + sx / 2, by + sy / 2, height)):
        if abs(speed) < 0.000001:
            if not low <= value <= high:
                return None
        else:
            a, b = (low - value) / speed, (high - value) / speed
            near, far = max(near, min(a, b)), min(far, max(a, b))
            if near > far:
                return None
    return near

def turn_toward(actor, dx, dy, dt, speed=220.0):
    target = math.degrees(math.atan2(dx, -dy))
    previous = actor.get("heading", target)
    delta = (target - previous + 180.0) % 360.0 - 180.0
    step = clamp(delta, -speed * dt, speed * dt)
    actor["heading"] = (previous + step) % 360.0
    return step / max(dt, 0.0001)

def update_player(dt):
    if dt <= 0.0:
        return
    active = {key: min(dt, left) / dt for key, left in input_pulses.items()}
    for key in list(input_pulses):
        input_pulses[key] -= dt
        if input_pulses[key] <= 0.0:
            del input_pulses[key]

    player["yaw"] = (player["yaw"] + 100.0 * dt * (
        active.get("right", 0.0) - active.get("left", 0.0))) % 360.0
    player["pitch"] = clamp(player["pitch"] + 65.0 * dt * (
        active.get("up", 0.0) - active.get("down", 0.0)), -35.0, 35.0)
    forward = active.get(b'w', 0.0) - active.get(b's', 0.0)
    strafe = active.get(b'd', 0.0) - active.get(b'a', 0.0)
    length = max(1.0, math.hypot(forward, strafe))
    yaw = math.radians(player["yaw"])
    dx = (math.sin(yaw) * forward + math.cos(yaw) * strafe) / length
    dy = (math.cos(yaw) * forward - math.sin(yaw) * strafe) / length
    if not possession["active"] and not is_player_trapped_by_vines():
        old_x, old_y = player["x"], player["y"]
        move_in_world(player, dx * PLAYER_SPEED * dt, dy * PLAYER_SPEED * dt)
        if any(e["level"] == world["level"] and e["health"] > 0 and
               math.dist((player["x"], player["y"]), (e["x"], e["y"])) <
               (115 if e["type"] == "demobat" else 100) for e in enemies):
            player["x"], player["y"] = old_x, old_y
        if vine_blocks_position(player["x"], player["y"]) and not vine_blocks_position(old_x, old_y):
            player["x"], player["y"] = old_x, old_y
        if boss_present() and boss["health"] > 0 and math.dist((player["x"], player["y"]), (boss["x"], boss["y"])) < 240:
            player["x"], player["y"] = old_x, old_y

def get_aim_direction():
    yaw = math.radians(player["yaw"])
    pitch = math.radians(player["pitch"])
    dx = math.sin(yaw) * math.cos(pitch)
    dy = math.cos(yaw) * math.cos(pitch)
    dz = math.sin(pitch)
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length == 0:
        return 0.0, 1.0, 0.0
    return dx / length, dy / length, dz / length

def view_depth(x, y, z):
    dx, dy, dz = get_aim_direction()
    return ((x - player["x"]) * dx + (y - player["y"]) * dy + (z - player["z"]) * dz)

def distance_3d(x1, y1, z1, x2, y2, z2):
    dx = x2 - x1
    dy = y2 - y1
    dz = z2 - z1
    return math.sqrt(dx * dx + dy * dy + dz * dz)

def ray_sphere_hit(origin, direction, center, radius, max_distance=750.0):
    ox = origin[0] - center[0]
    oy = origin[1] - center[1]
    oz = origin[2] - center[2]
    b = ox * direction[0] + oy * direction[1] + oz * direction[2]
    c = ox * ox + oy * oy + oz * oz - radius * radius
    if c <= 0:
        return 0.0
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

def fire_weapon():
    global last_shot_time, boss_defeated

    if game_over or victory or world["elapsed"] is not None or puzzle["mode"]:
        return
    if possession["active"] or possession["view"] > 0.1:
        set_message("Press Q to resist possession." if possession["active"] else "Regaining control...", 1.0)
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
    for barrier in collision_boxes():
        hit = ray_barrier_hit(origin, direction, barrier)
        if hit is not None:
            nearest_distance = min(nearest_distance, hit)

    for enemy in enemies:
        if enemy["health"] <= 0 or enemy["level"] != world["level"]:
            continue
        if enemy["type"] == "demogorgon":
            scale = 0.90 if enemy.get("elite") else 0.82
            center = (enemy["x"], enemy["y"], 72.0 * scale)
            radius = 48.0 * scale
        else:
            center = (enemy["x"], enemy["y"], enemy["z"])
            radius = 46.0
        hit_distance = ray_sphere_hit(origin, direction, center, radius)
        if enemy["type"] == "demogorgon":
            head_hit = ray_sphere_hit(origin, direction, (enemy["x"], enemy["y"], 135 * scale), 38 * scale)
            if head_hit is not None:
                hit_distance = head_hit if hit_distance is None else min(hit_distance, head_hit)
        if hit_distance is not None and hit_distance < nearest_distance:
            nearest_distance = hit_distance
            nearest_target = ("enemy", enemy)

    if boss["health"] > 0 and boss_present():
        boss_center = (boss["x"], boss["y"], 115.0 * BOSS_SCALE)
        hit_distance = ray_sphere_hit(origin, direction, boss_center, 60.0 * BOSS_SCALE)
        heading = math.radians(boss.get("heading", 0))
        head = (boss["x"] + math.sin(heading) * 35 * BOSS_SCALE,
                boss["y"] - math.cos(heading) * 35 * BOSS_SCALE, 178 * BOSS_SCALE)
        head_hit = ray_sphere_hit(origin, direction, head, 32 * BOSS_SCALE)
        if head_hit is not None:
            hit_distance = head_hit if hit_distance is None else min(hit_distance, head_hit)
        if hit_distance is not None and hit_distance < nearest_distance:
            nearest_distance = hit_distance
            nearest_target = ("boss", boss)

    if world["level"] == 3:
        for anchor in rift_anchors:
            if anchor["destroyed"]:
                continue
            hit = ray_sphere_hit(origin, direction, (anchor["x"], anchor["y"], 72), 34)
            if hit is not None and hit < nearest_distance:
                nearest_distance, nearest_target = hit, ("anchor", anchor)
    for vine in vines:
        if not vine["alive"] or vine["level"] != world["level"] or vine["state"] == "falling":
            continue
        for start, end, radius, _ in get_vine_segments(vine):
            samples = max(1, math.ceil(math.dist(start, end) / 14))
            for i in range(samples + 1):
                center = tuple(a + (b - a) * i / samples for a, b in zip(start, end))
                hit = ray_sphere_hit(origin, direction, center, radius + 8)
                if hit is not None and hit < nearest_distance:
                    nearest_distance, nearest_target = hit, ("vine", vine)

    yaw, pitch = math.radians(player["yaw"]), math.radians(player["pitch"])
    right = (math.cos(yaw), -math.sin(yaw), 0)
    up = (-math.sin(yaw) * math.sin(pitch), -math.cos(yaw) * math.sin(pitch), math.cos(pitch))
    reach = 66 if selected_weapon == "pistol" else 68
    muzzle = tuple(a + d * reach + r * 15 - u * 12 for a, d, r, u in zip(origin, direction, right, up))
    endpoint = tuple(a + d * nearest_distance for a, d in zip(origin, direction))

    travel = 0 if nearest_distance <= reach else clamp(
        math.dist(muzzle, endpoint) / (1800 if selected_weapon == "pistol" else 1200),
        0.09 if selected_weapon == "pistol" else 0.14, 0.45)
    shot_effects.append(dict(start=muzzle, end=endpoint, weapon=selected_weapon, age=0.0,
                             travel=travel, level=world["level"],
                             impact=nearest_distance > 8 and (nearest_target is not None or nearest_distance < 750)))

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

        if selected_weapon == "flare" and target["type"] == "demobat":
            damage *= 1.35
        damage_enemy(target, damage)
        return

    if target_type == "boss":
        if not world["encounter"] or boss["vulnerable_timer"] <= 0:
            set_message("Approach Vecna; fire after his psychic cast.")
            return
        damage = weapon["damage"]
        if selected_weapon == "flare":
            damage *= 1.25
        destroyed = sum(a["destroyed"] for a in rift_anchors)
        damage *= 0.45 + destroyed * 0.15
        boss["health"] = max(1.0 if destroyed < 3 else 0.0, boss["health"] - damage)
        if boss["health"] <= 0:
            boss_defeated = True
            world["encounter"] = False
            possession["active"] = False
            for enemy in enemies:
                if enemy["level"] == 3 and enemy["health"] > 0:
                    enemy.update(health=0, state="DEAD", death_time=0.0)
            weapons["pistol"]["reserve"] += 24
            weapons["flare"]["reserve"] += 3
            player["health"] = min(MAX_HEALTH, player["health"] + 15)
            boss["defeat_time"] = 0.0
            input_pulses.clear()
            world["score"] += 1000
            psychic_projectiles.clear()
            begin_dimensional_collapse()
        elif boss["health"] <= 1 and destroyed < 3:
            set_message("THE ANCHORS SUSTAIN VECNA. Destroy every crimson core!", 3.0)
        else:
            set_message(f"Vecna hit for {int(damage)} damage!")

def switch_weapon(name):
    global selected_weapon
    if name in weapons:
        selected_weapon = name
        set_message(f"Equipped {weapons[name]['name']}.", 1.5)

def spawn_enemy(enemy_type, x, y, z=0.0):
    if world["level"] == 2 and enemy_type == "demobat":
        return False
    if enemy_type == "demogorgon":
        enemies.append({
            "type": "demogorgon", "x": x, "y": y, "z": 0.0,
            "level": world["level"],
            "health": 125.0, "max_health": 125.0,
            "state": "CHASE", "attack_cooldown": 1.0,
        })
    else:
        enemies.append({
            "type": "demobat", "x": x, "y": y, "z": max(105.0, z),
            "level": world["level"],
            "health": 65.0, "max_health": 65.0,
            "state": "CHASE", "attack_cooldown": 1.8,
        })
    return True

def advance_ground(actor, target, speed, dt, stop=0, radius=22):
    point = actor.get("detour", target)
    if math.dist((actor["x"], actor["y"]), point) < 2:
        actor.pop("detour", None)
        point = target
    dx, dy = point[0] - actor["x"], point[1] - actor["y"]
    distance = math.hypot(dx, dy)
    travel = min(speed * dt, max(0, distance - (0 if "detour" in actor else stop)))
    if distance < 0.001 or travel <= 0:
        return
    old = actor["x"], actor["y"]
    nx, ny = old[0] + dx / distance * travel, old[1] + dy / distance * travel
    move_in_world(actor, nx - old[0], ny - old[1], radius)
    actor["stride"] = actor.get("stride", 0) + math.dist(old, (actor["x"], actor["y"])) * 0.12
    turn_toward(actor, dx, dy, dt)
    wall = next((b for b in collision_boxes() if abs(nx - b[0]) < b[2] / 2 + radius
                 and abs(ny - b[1]) < b[3] / 2 + radius), None)
    if wall:
        left, right, bottom, top = LEVEL_BOUNDS[world["level"]]
        y = wall[1] + (-1 if target[1] < wall[1] else 1) * (wall[3] / 2 + radius + 10)
        corners = [(wall[0] + side * (wall[2] / 2 + radius + 10), y) for side in (-1, 1)]
        corners = [q for q in corners if left + radius <= q[0] <= right - radius
                   and bottom + radius <= q[1] <= top - radius and not blocked_in_world(*q, radius)]
        if corners:
            actor["detour"] = min(corners, key=lambda q: math.dist(old, q) + math.dist(q, target))

def update_demogorgon(enemy, dt):
    dx, dy = player["x"] - enemy["x"], player["y"] - enemy["y"]
    distance = math.hypot(dx, dy)
    preferred = 185.0
    enemy["attack_cooldown"] = max(0, enemy["attack_cooldown"] - dt)
    enemy["ranged_cooldown"] = max(0, enemy.get("ranged_cooldown", 2.4 + abs(enemy["x"]) % 3) - dt)
    enemy["lunge"] = max(0, enemy.get("lunge", 0) - dt)
    turn_toward(enemy, dx, dy, dt)
    if distance < 105:
        away = (-dx / distance, -dy / distance) if distance > 0.001 else (0, 1)
        move_in_world(enemy, away[0] * (105 - distance), away[1] * (105 - distance), 22)
        distance = math.dist((enemy["x"], enemy["y"]), (player["x"], player["y"]))
    if enemy.get("melee_timer", 0) > 0:
        enemy["melee_timer"] = max(0, enemy["melee_timer"] - dt)
        enemy["state"] = "WINDUP" if enemy["melee_timer"] > 0.48 else "ATTACK"
        if 0.22 < enemy["melee_timer"] <= 0.48 and distance > 115:
            advance_ground(enemy, enemy["melee_target"], 270, dt, stop=115)
            enemy["lunge"] = 0.36
        if enemy["melee_timer"] <= 0.22 and not enemy.get("melee_hit", False):
            enemy["melee_hit"] = True
            distance = math.dist((enemy["x"], enemy["y"]), (player["x"], player["y"]))
            direction = ((player["x"] - enemy["x"]) / max(distance, 0.001),
                         (player["y"] - enemy["y"]) / max(distance, 0.001), 0)
            obstructed = any((hit := ray_barrier_hit((enemy["x"], enemy["y"], 58), direction, box))
                             is not None and hit < distance for box in collision_boxes())
            if distance < 138 and not obstructed:
                player["health"] = max(0, player["health"] - (12 if enemy.get("elite") else 9))
                set_message("Demogorgon claw strike!", 0.8)
        if enemy["melee_timer"] == 0:
            enemy["recovery"] = 0.75
        return
    enemy["recovery"] = max(0, enemy.get("recovery", 0) - dt)
    if enemy["recovery"] > 0 or distance < 150:
        enemy["state"] = "RECOVER"
        if distance < preferred:
            target = (enemy["x"] - dx, enemy["y"] - dy)
            advance_ground(enemy, target, 120, dt, stop=max(0, distance * 2 - preferred))
            turn_toward(enemy, dx, dy, dt)
        return
    if enemy.get("spit_timer", 0) > 0:
        enemy["state"] = "WINDUP"
        enemy["spit_timer"] = max(0, enemy["spit_timer"] - dt)
        if enemy["spit_timer"] == 0:
            mouth, aim = demogorgon_mouth(enemy), enemy["spit_target"]
            length = max(1, math.dist(mouth, aim))
            velocity = [(b - a) / length * 185 for a, b in zip(mouth, aim)]
            psychic_projectiles.append(dict(x=mouth[0], y=mouth[1], z=mouth[2],
                vx=velocity[0], vy=velocity[1], vz=velocity[2], damage=10, corruption=0, life=4, kind="venom"))
            enemy["ranged_cooldown"] = 5.5 if world["level"] == 2 else 6.5
        return
    if 150 <= distance < 540 and enemy["ranged_cooldown"] == 0:
        mouth = demogorgon_mouth(enemy)
        target = (player["x"], player["y"], player["z"])
        length = math.dist(mouth, target)
        direction = tuple((b - a) / length for a, b in zip(mouth, target))
        if not any((hit := ray_barrier_hit(mouth, direction, box)) is not None and hit < length for box in collision_boxes()):
            enemy.update(spit_timer=0.65, spit_target=target, state="WINDUP")
            if not shield["taught"]:
                shield.update(taught=True, hint_until=game_time + 9)
            set_message("Mouth charging - dodge, interrupt, or shield.", 1.0)
            return
    enemy["closing"] = distance > 230 or (enemy.get("closing", True) and distance > preferred + 0.001)
    if enemy["closing"]:
        enemy["state"] = "CHASE"
        speed = (140 if enemy.get("elite") else 125) if world["level"] == 2 else (105 if enemy.get("elite") else 94)
        advance_ground(enemy, (player["x"], player["y"]), speed, dt, stop=preferred)
    elif distance <= 200 and enemy["attack_cooldown"] == 0:
        enemy.pop("detour", None)
        enemy.update(state="WINDUP", melee_timer=0.96, melee_hit=False,
                     melee_target=(player["x"], player["y"]), attack_cooldown=3.2 if world["level"] == 2 else 3.8)
        set_message("Demogorgon draws back its claws - move!", 0.8)
    else:
        enemy["state"] = "STALK"

def demogorgon_mouth(enemy):
    scale = 0.90 if enemy.get("elite") else 0.82
    angle, tilt = math.radians(enemy.get("heading", 0)), math.radians(7)
    front = (-36 * math.cos(tilt) - 135 * math.sin(tilt)) * scale
    return (enemy["x"] - math.sin(angle) * front, enemy["y"] + math.cos(angle) * front,
            (135 * math.cos(tilt) - 36 * math.sin(tilt)) * scale)

def update_demobat(enemy, dt):
    dx, dy = player["x"] - enemy["x"], player["y"] - enemy["y"]
    distance = math.hypot(dx, dy)
    preferred, minimum, reach = 150.0, 115.0, 165.0
    ux, uy = (dx / distance, dy / distance) if distance > 0.001 else (0, -1)
    enemy["attack_cooldown"] = max(0, enemy["attack_cooldown"] - dt)
    travel = 0.0
    if enemy.get("dive_timer", 0) > 0:
        enemy["state"] = "ATTACK"
        enemy["dive_timer"] = max(0, enemy["dive_timer"] - dt)
        if enemy["dive_timer"] <= 0.55:
            travel = min(170 * dt, max(0, distance - minimum))
        if enemy["dive_timer"] <= 0.2:
            if distance <= reach and abs(enemy["z"] - player["z"]) < 70:
                player["health"] = max(0, player["health"] - 7)
                add_psychic_corruption(4)
                set_message("Demobat strike! Keep moving and fire.", 1)
            enemy.update(dive_timer=0.0, attack_cooldown=1.8)
    elif distance > preferred + 0.01:
        enemy["state"] = "CHASE"
        travel = min((62 if distance < 250 else 54) * dt, distance - preferred)
    elif enemy["attack_cooldown"] <= 0:
        enemy.update(state="ATTACK", dive_timer=0.8)
        set_message("The bat draws back to dive. Aim at its body.", 1)
    else:
        enemy["state"] = "RECOVER"
    weave = math.sin(game_time * 1.2 + enemy.get("seed", 0)) * (20 if enemy["state"] == "RECOVER" else 10) * dt
    move_in_world(enemy, ux * travel - uy * weave, uy * travel + ux * weave, 18, enemy["z"] - 12)
    for other in enemies:
        if other is enemy or other["type"] != "demobat" or other["level"] != world["level"] or other["health"] <= 0:
            continue
        sx, sy = enemy["x"] - other["x"], enemy["y"] - other["y"]
        gap = math.hypot(sx, sy)
        if gap < 80:
            sx, sy = (sx / gap, sy / gap) if gap > 0.001 else (-uy, ux)
            shift = min(40 * dt, 80 - gap)
            move_in_world(enemy, sx * shift, sy * shift, 18, enemy["z"] - 12)
    distance = math.hypot(enemy["x"] - player["x"], enemy["y"] - player["y"])
    if distance < minimum:
        away = ((enemy["x"] - player["x"]) / distance,
                (enemy["y"] - player["y"]) / distance) if distance > 0.001 else (-ux, -uy)
        move_in_world(enemy, away[0] * (minimum - distance), away[1] * (minimum - distance), 18, enemy["z"] - 12)
    turn_rate = turn_toward(enemy, dx, dy, dt, 180)
    target_bank = clamp(-turn_rate * 0.07, -18, 18)
    enemy["bank"] = enemy.get("bank", 0) + (target_bank - enemy.get("bank", 0)) * min(1, 5 * dt)
    height = player["z"] + 42 + math.sin(game_time * 1.6) * 5
    enemy["z"] = clamp(enemy["z"] + (height - enemy["z"]) * min(1, dt * 1.8), 95, 190)
    pitch = -18 if enemy["state"] == "ATTACK" else -4
    enemy["flight_pitch"] = enemy.get("flight_pitch", 0) + (pitch - enemy.get("flight_pitch", 0)) * min(1, dt * 5)
    enemy["wing_phase"] = enemy.get("wing_phase", 0) + dt * (12 if enemy["state"] == "ATTACK" else 8)

def update_enemies(dt):
    for enemy in enemies:
        if enemy["level"] != world["level"]:
            continue
        enemy["hit_timer"] = max(0, enemy.get("hit_timer", 0) - dt)
        if enemy["health"] <= 0:
            enemy["death_time"] = min(1.2, enemy.get("death_time", 0) + dt)
            continue
        if enemy["type"] == "demobat":
            update_demobat(enemy, dt)
            continue
        if not enemy.get("awake", False):
            if math.dist((player["x"], player["y"]), (enemy["x"], enemy["y"])) > 650:
                continue
            enemy["awake"] = True
        update_demogorgon(enemy, dt)
    enemies[:] = [e for e in enemies if e["health"] > 0 or e.get("death_time", 0) < 1.2]

def launch_psychic_projectile(offset_angle=0.0, damage=12.0, corruption=12.0, speed=155.0):
    if world["level"] != 1 and not shield["taught"]:
        shield.update(taught=True, hint_until=game_time + 9)
    dx = player["x"] - boss["x"]
    dy = player["y"] - boss["y"]
    dz = (player["z"] - 5.0) - 115.0 * BOSS_SCALE
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length == 0:
        return
    dx /= length
    dy /= length
    dz /= length

    c = math.cos(offset_angle)
    s = math.sin(offset_angle)
    rotated_x = dx * c - dy * s
    rotated_y = dx * s + dy * c

    psychic_projectiles.append({
        "x": boss["x"], "y": boss["y"], "z": 115.0 * BOSS_SCALE,
        "vx": rotated_x * speed,
        "vy": rotated_y * speed,
        "vz": dz * speed,
        "damage": damage,
        "corruption": corruption,
        "life": 7.0,
    })

def boss_attack():
    destroyed = sum(a["destroyed"] for a in rift_anchors)
    window = 1.0 + destroyed * 0.5
    if math.dist((boss["x"], boss["y"]), (player["x"], player["y"])) < 285:
        boss.update(melee_timer=0.8, melee_hit=False, attack_cooldown=4.0,
                    vulnerable_timer=0.0)
        set_message("Vecna draws back his claws - move away!", 1.0)
        return
    attack = (boss.get("attack", -1) + 1) % 3
    boss["attack"] = attack
    if attack == 0:
        launch_psychic_projectile(damage=9.0, corruption=22.0, speed=170.0)
        if boss["summon_cooldown"] <= 0 and not is_player_trapped_by_vines():
            if not any(e["level"] == 3 and e["health"] > 0 for e in enemies):
                spawn_safe("demobat")
            boss["summon_cooldown"] = 18.0
        set_message("Psychic bolt! Dodge or shield, then fire.", 1.5)
    elif attack == 1:
        for angle in (-0.10, 0.10):
            launch_psychic_projectile(angle, damage=7.0, corruption=16.0, speed=155.0)
        set_message("Vecna spreads his hands - sidestep the twin bolts!", 1.5)
    else:
        request_vine_activation(5.0)
        if math.dist((boss["x"], boss["y"]), (player["x"], player["y"])) < 650:
            add_psychic_corruption(22.0)
        set_message("Psychic grip! Roots awaken; watch your corruption.", 2.0)
    boss["attack_cooldown"] = 4.8
    boss["vulnerable_timer"] = window

def update_boss(dt):
    if boss["health"] <= 0 or not boss_present() or not world["encounter"] or possession["active"]:
        return
    turn_toward(boss, player["x"] - boss["x"], player["y"] - boss["y"], dt, 90.0)
    distance = math.dist((boss["x"], boss["y"]), (player["x"], player["y"]))
    if boss.get("melee_timer", 0) > 0:
        boss["melee_timer"] = max(0, boss["melee_timer"] - dt)
        if boss["melee_timer"] <= 0.2 and not boss.get("melee_hit", False):
            boss["melee_hit"] = True
            boss["lunge"] = 0.4
            boss["vulnerable_timer"] = 1.0 + sum(a["destroyed"] for a in rift_anchors) * 0.5
            if distance < 280:
                player["health"] = max(0, player["health"] - 16)
                set_message("Vecna's strike hit you!", 0.9)
    elif distance > 310:
        advance_ground(boss, (player["x"], player["y"]), 74, dt, stop=300, radius=60)
    if distance < 240:
        dx, dy = boss["x"] - player["x"], boss["y"] - player["y"]
        length = max(0.001, distance)
        move_in_world(boss, dx / length * (240 - distance), dy / length * (240 - distance), 60)
    boss["lunge"] = max(0, boss.get("lunge", 0) - dt)
    boss["attack_cooldown"] = max(0.0, boss["attack_cooldown"] - dt)
    boss["vulnerable_timer"] = max(0.0, boss["vulnerable_timer"] - dt)
    boss["summon_cooldown"] = max(0.0, boss["summon_cooldown"] - dt)
    boss["vine_active_timer"] = max(0.0, boss["vine_active_timer"] - dt)
    if distance < 650:
        add_psychic_corruption(3.0 * dt)
    if boss["attack_cooldown"] <= 0.0 and not possession["active"]:
        boss_attack()

def update_psychic_projectiles(dt):
    remaining = []
    for projectile in psychic_projectiles:
        start = (projectile["x"], projectile["y"], projectile["z"])
        projectile["x"] += projectile["vx"] * dt
        projectile["y"] += projectile["vy"] * dt
        projectile["z"] += projectile["vz"] * dt
        projectile["life"] -= dt

        end = (projectile["x"], projectile["y"], projectile["z"])
        delta = tuple(b - a for a, b in zip(start, end))
        length = math.sqrt(sum(d * d for d in delta))
        direction = tuple(d / max(length, 0.00001) for d in delta)
        wall = min((hit for box in collision_boxes()
                    if (hit := ray_barrier_hit(start, direction, box)) is not None and hit <= length), default=None)
        if wall is not None:
            end = tuple(a + d * wall for a, d in zip(start, direction))
        if intercept_psychic(projectile, start, end):
            continue

        center = (player["x"], player["y"], player["z"])
        hit = ray_sphere_hit(start, direction, center, 27)
        hit_player = math.dist(start, center) < 27 or (hit is not None and hit <= (wall if wall is not None else length))

        if hit_player:
            if possession["active"] or world["grace"] > 0:
                continue
            player["health"] = max(0.0, player["health"] - projectile["damage"])
            add_psychic_corruption(projectile["corruption"])
            set_message("Mouth bolt hit! Health -10." if projectile.get("kind") == "venom" else "Psychic hit: health and corruption affected!", 0.9)
        elif projectile["life"] > 0.0 and wall is None:
            remaining.append(projectile)

    psychic_projectiles[:] = remaining

def update_game(dt):
    global game_over
    for shot in shot_effects:
        shot["age"] += dt
    shot_effects[:] = [s for s in shot_effects if s["age"] < s["travel"] + 0.18
                      and s["level"] == world["level"] and world["elapsed"] is None and not puzzle["mode"]]
    update_shield(dt)
    if boss_defeated:
        boss["defeat_time"] = min(3.0, boss.get("defeat_time", 0.0) + dt)
    if victory:
        return
    if game_over:
        return

    crossing = world["elapsed"] is not None
    update_gateway(dt)
    if crossing:
        return
    update_puzzle(dt)
    if puzzle["mode"]:
        return
    update_possession(dt)
    update_player(dt)
    update_rift_anchors(dt)
    update_dimensional_collapse(dt)
    if game_over:
        input_pulses.clear()
        return
    if world["grace"] <= 0:
        update_waves(dt)
    sx, sy = SUPPLY_POS[world["level"]]
    if (math.dist((player["x"], player["y"]), (sx, sy)) < 60
            and weapons["pistol"]["ammo"] + weapons["pistol"]["reserve"] < 12
            and game_time >= world["supply_after"]):
        weapons["pistol"]["reserve"] += 12
        player["health"] = min(MAX_HEALTH, player["health"] + 10)
        world["supply_after"] = game_time + 20
        set_message("Supply cache: +12 pistol rounds, +10 health. Press R.", 2.5)
    if world["grace"] <= 0:
        if not possession["active"] and possession["view"] <= 0.1:
            update_enemies(dt)
            update_boss(dt)
            if world["level"] != 1 and not possession["active"]:
                update_psychic_projectiles(dt)
        update_vines(dt)

    player["health"] = clamp(player["health"], 0.0, MAX_HEALTH)
    player["corruption"] = clamp(player["corruption"], 0.0, 100.0)
    if player["health"] <= 0.0:
        game_over = True
        input_pulses.clear()
        set_message("YOU HAVE FALLEN. Press R to restart.", 20.0)

def text_width(text):
    return sum(18 if c in "MW@%#mw" else 14 if c.isupper() else
               5 if c in " il.,:;'!|/[]" else 10 for c in text)

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    x, y = x * WINDOW_WIDTH / 1000, y * WINDOW_HEIGHT / 800
    while len(text) > 3 and text_width(text) > WINDOW_WIDTH - 36:
        text = text[:-4] + "..."
    x = clamp(x, 18, max(18, WINDOW_WIDTH - 18 - text_width(text)))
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
    glPushMatrix()
    glTranslatef(x, y, z)
    if rotation != 0.0:
        glRotatef(rotation, axis[0], axis[1], axis[2])
    glScalef(sx, sy, sz)
    glColor3f(color[0], color[1], color[2])
    glutSolidCube(1.0)
    glPopMatrix()

def draw_ellipsoid(x, y, z, sx, sy, sz, color, sculpted=False):
    glPushMatrix()
    glTranslatef(x, y, z)
    glScalef(sx, sy, sz)
    glColor3f(color[0], color[1], color[2])
    gluSphere(quadric, 1.0, 12, 10)
    if sculpted:
        glBegin(GL_QUADS)
        for face in FLESH_FACES:
            for px, py, pz, tint in face:
                glColor3f(color[0] * tint, color[1] * tint, color[2] * tint)
                glVertex3f(px, py, pz)
        glEnd()
    glPopMatrix()

FLESH_FACES = []
for band in range(5):
    for sector in range(6):
        face = []
        for row, col in ((band, sector), (band + 1, sector),
                         (band + 1, sector + 1), (band, sector + 1)):
            latitude, longitude = -math.pi / 2 + row * math.pi / 5, math.pi + col * math.pi / 6
            px = math.cos(latitude) * math.cos(longitude)
            py = math.cos(latitude) * math.sin(longitude)
            pz = math.sin(latitude)
            tint = 0.60 + 0.50 * max(0, -py * 0.7 - px * 0.4 + pz * 0.3)
            face.append((px, py, pz, tint))
        FLESH_FACES.append(face)
FLESH_FACES.sort(key=lambda face: sum(v[1] for v in face), reverse=True)

def draw_segment(x1, y1, z1, x2, y2, z2, radius, color, tip_radius=None):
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

def draw_gateway(gate):
    active = world["gateway"] is gate and world["elapsed"] is not None
    progress = world["elapsed"] / TRAVEL_DURATION if active else 0
    surge = math.sin(progress * math.pi)
    opening = 1 + 0.4 * surge
    glPushMatrix()
    glTranslatef(*gate["positions"][world["level"]], 0)

    for side in (-1, 1):
        points = []
        for i, width in enumerate((9, 28, 21, 42, 25, 5)):
            wave = math.sin(game_time * (0.8 + surge * 2) + i * 1.7 + side) * (3 + surge * 8)
            points.append((side * (width + (5 if side < 0 else 0)) * opening + wave,
                           math.sin(i + game_time * 0.5) * 6, 5 + i * 44))
        for i, (a, b) in enumerate(zip(points, points[1:])):
            draw_segment(*a, *b, 7 + surge * 3, (0.10, 0.025, 0.042), 5)
            draw_segment(a[0] - side * 3, a[1] - 5, a[2], b[0] - side * 3, b[1] - 5, b[2],
                         1.7 + surge, (0.30 + surge * 0.1, 0.05, 0.075), 1)
            if i % 2 == 0:
                draw_box(a[0] + side * 9, a[1], a[2] + surge * 24, 9, 13, 21,
                         (0.15, 0.055, 0.07), world["angle"] + i * 35, (1, 0, 1))
    for i in range(3):
        bend = math.sin(game_time * (1 + surge * 3) + i * 2) * (5 + surge * 7)
        draw_segment(-4 + i * 4, 2, 24, bend, -2, 112, 1.2,
                     (0.22 + surge * 0.12, 0.035, 0.06), 0.6)
        draw_segment(bend, -2, 112, i * 3 - 3, 2, 205, 1.1, (0.22, 0.035, 0.06), 0.3)
    glPopMatrix()

def draw_world_label(x, y, z, text):
    if not puzzle["mode"] and math.dist((x, y, z), (player["x"], player["y"], player["z"])) > 330:
        return
    glPushMatrix()
    glTranslatef(x, y, z)
    glRotatef(90, 1, 0, 0)
    glColor3f(0.48, 0.46, 0.43)
    glRasterPos2f(0, 0)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
    glPopMatrix()

def draw_puzzle():
    if world["level"] != 2:
        return
    metal = (0.12, 0.14, 0.16)
    length = puzzle["bridge"] * (BRIDGE_END - BRIDGE_START)
    if length > 0.01:
        draw_box(0, BRIDGE_START + length / 2, 2, 180, length, 5, metal)
        for y in range(BRIDGE_START + 10, int(BRIDGE_START + length), 24):
            draw_box(0, y, 5, 168, 3, 1, (0.075, 0.08, 0.09))
        for side in (-1, 1):
            draw_segment(side * 85, BRIDGE_START, 20, side * 85, BRIDGE_START + length, 20, 2, metal, 2)
    for side in (-1, 1):
        edge = LEVEL_BOUNDS[2][1]
        draw_box(side * (edge + 90) / 2, LAB_DOOR, 72.5, edge - 90, 24, 145, (0.085, 0.075, 0.09))
        for x in (side * 310, side * 680):
            draw_box(x, LAB_DOOR - 11, 70, 260, 2, 132, (0.105, 0.10, 0.105))
            draw_box(x, LAB_DOOR - 12, 134, 275, 2, 8, metal)
            for offset in (-75, 0, 75):
                draw_box(x + offset, LAB_DOOR - 12.5, 91, 40, 1, 38, (0.018, 0.025, 0.03))
                draw_segment(x + offset - 17, LAB_DOOR - 13, 73,
                             x + offset + 12, LAB_DOOR - 13, 107, 1, (0.15, 0.12, 0.12), 0.4)
            draw_segment(x - 110, LAB_DOOR - 13, 20, x - 70, LAB_DOOR - 13, 110,
                         5, (0.10, 0.035, 0.045), 1)
        draw_box(side * 112, LAB_DOOR, 72, 24, 22, 144, (0.14, 0.135, 0.14))
        dx = side * (45 + puzzle["door"] * 130)
        draw_box(dx, LAB_DOOR, 65, 90, 20, 130, metal)
        draw_box(dx, LAB_DOOR - 12, 65, 4, 2, 110, (0.32, 0.12, 0.13))
    draw_box(0, LAB_DOOR, 152, 230, 30, 16, metal)
    draw_world_label(-48, LAB_DOOR - 18, 151, "HNL / NORTH PASSAGE")
    x, y = PUZZLE_POS
    x -= 220 * puzzle["door"]
    draw_box(x, y, 37, 118, 32, 74, (0.09, 0.10, 0.12))
    draw_box(x, y + 5, 126, 132, 15, 122, (0.045, 0.052, 0.065))
    for i, radius in enumerate((52, 36, 21)):
        selected = puzzle["mode"] and i == puzzle["selected"]
        aligned = abs((puzzle["angles"][i] - PUZZLE_SOLUTION[i] * 45 + 180) % 360 - 180) < 0.5
        color = (0.49, 0.39, 0.30) if selected else (0.23 + i * 0.025, 0.24, 0.26)
        glPushMatrix()
        glTranslatef(x, y - 6 - i * 3, 125)
        glRotatef(puzzle["angles"][i], 0, 1, 0)
        for j in range(12):
            a, b = j * math.tau / 12, (j + 1) * math.tau / 12
            draw_segment(math.sin(a) * radius, 0, math.cos(a) * radius,
                         math.sin(b) * radius, 0, math.cos(b) * radius, 3.5, color, 3.5)
        draw_box(0, -4, radius, 10, 7, 12, (0.62, 0.60, 0.48) if aligned else
                 (0.66, 0.49, 0.32) if selected else (0.39, 0.15, 0.16))
        glPopMatrix()
    draw_sphere(x, y - 21, 125, 5, (0.56, 0.51, 0.37) if puzzle["solved"] else (0.24, 0.25, 0.27))
    if not puzzle["mode"]:
        for dx, dz, label in ((-3, 186, "N"), (61, 125, "E"), (-3, 61, "S"), (-69, 125, "W")):
            draw_world_label(x + dx, y - 22, dz, label)
        draw_world_label(x - 42, y - 24, 201, "HNL MECHANICAL LOCK")

def draw_world_obstacles():
    for x, y, sx, sy, height in WORLD_BLOCKERS[1]:
        if height > 60:
            continue
        draw_box(x, y, height / 2, sx, sy, height, (0.15, 0.16, 0.17))
        draw_box(x, y - sy / 2 - 1, height * 0.7, sx * 0.85, 2, 8, (0.22, 0.20, 0.17))

def draw_sky_backdrop():
    left, right, south, north = LEVEL_BOUNDS[world["level"]]
    left, right, south, north = left - 650, right + 650, south - 650, north + 650
    glBegin(GL_QUADS)
    for a, b in (((left, south), (left, north)), ((right, north), (right, south)),
                 ((right, south), (left, south)), ((left, north), (right, north))):
        glColor3f(*((0.038, 0.022, 0.028) if world["level"] != 1 else (0.075, 0.085, 0.10)))
        glVertex3f(*a, -100)
        glVertex3f(*b, -100)
        glColor3f(0.018, 0.023, 0.038)
        glVertex3f(*b, 1400)
        glVertex3f(*a, 1400)
    for x, y in ((left, south), (right, south), (right, north), (left, north)):
        glVertex3f(x, y, 1400)
    glEnd()
    if world["level"] == 1:
        return
    fracture = ((25, 300), (60, 420), (35, 535), (90, 650), (70, 755))
    pulse = 0.48 + 0.035 * math.sin(game_time * 0.7)
    for (x1, z1), (x2, z2) in zip(fracture, fracture[1:]):
        draw_segment(x1, north - 80, z1, x2, north - 80, z2, 11, (0.14, 0.025, 0.045), 6)
        draw_segment(x1, north - 85, z1, x2, north - 85, z2, 2.5, (pulse, 0.07, 0.10), 1)
    draw_segment(35, north - 85, 535, -35, north - 85, 590, 2, (0.28, 0.04, 0.065), 0.5)

    for x, height in ((-650, 340), (-330, 290), (340, 320), (660, 390)):
        draw_segment(x, north - 190, 0, x - 15, north - 190, height, 12, (0.025, 0.028, 0.037), 3)
        draw_segment(x - 10, north - 190, height * 0.6, x + 60, north - 190, height + 30,
                     6, (0.025, 0.028, 0.037), 1)

def draw_road_and_puddles():
    glBegin(GL_QUADS)
    for x1, x2, y1, y2, z, color in (
            (-360, 360, -440, 410, 0, (0.055, 0.061, 0.071)),
            (-155, 155, -430, 375, 1, (0.078, 0.086, 0.10)),
            (-205, 205, 70, 130, 1.2, (0.067, 0.075, 0.085))):
        glColor3f(*color)
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            glVertex3f(x, y, z)
    glColor3f(0.19, 0.19, 0.175)
    for y in (-330, -190, -50, 110, 270):
        for x in (-4, 3):
            for vx, vy in ((x, y), (x + 2, y), (x + 2, y + 35), (x, y + 35)):
                glVertex3f(vx, vy, 2)
    glEnd()
    for x, y in ((-85, -270), (90, -30), (-65, 190)):
        draw_ellipsoid(x, y, 2.5, 43, 14, 0.7, (0.035, 0.05, 0.065))
        draw_ellipsoid(x - 5, y, 3, 26, 1.5, 0.3, (0.11, 0.13, 0.15))
    for side in (-1, 1):
        for y, length in ((-290, 260), (-20, 150), (250, 230)):
            draw_box(side * 160, y, 3, 7, length, 4, (0.16, 0.17, 0.18))
    for x in (-110, -60, 40, 90):
        draw_box(x, -200, 2, 22, 30, 1, (0.18, 0.18, 0.17))
    draw_segment(-130, -140, 3, -90, -100, 3, 2, (0.025, 0.03, 0.04), 0.5)

def draw_ruined_building(x, y, width, depth, height, tint):
    front = y - depth / 2 - 2
    road_side = x - math.copysign(width / 2 + 2, x)
    draw_box(x, y, height / 2, width, depth, height, tint)
    draw_box(road_side, y, height / 2, 3, depth, height, tuple(c * 0.72 for c in tint))
    draw_box(x, y, height + 4, width * 1.05, depth * 0.95, 10,
             (0.065, 0.067, 0.078), -5, (0, 1, 0))
    draw_box(x, front - 6, height * 0.7, width * 0.85, 16, 5, (0.085, 0.065, 0.075))
    for side in (-1, 1):
        wx = x + side * width * 0.29
        draw_box(wx, front - 2, height * 0.45, 22, 3, 28, (0.018, 0.027, 0.038))
        draw_box(wx, front - 4, height * 0.45, 27, 3, 5, (0.125, 0.105, 0.10), side * 24, (0, 1, 0))
        draw_box(road_side, y + side * depth * 0.25, height * 0.46, 3, 22, 26, (0.024, 0.038, 0.052))
    draw_box(x, front - 3, 22, 20, 3, 43, (0.012, 0.017, 0.025))

def draw_abandoned_bus():
    glPushMatrix()
    glTranslatef(-275, 35, 0)
    glScalef(0.56, 0.56, 0.56)
    glRotatef(-5, 0, 0, 1)
    body, glass = (0.075, 0.09, 0.105), (0.022, 0.033, 0.045)
    draw_box(0, 0, 73, 130, 245, 116, body)
    draw_box(0, -124, 83, 108, 3, 47, glass)
    draw_box(0, -126, 81, 4, 2, 51, (0.12, 0.13, 0.14))
    draw_box(67, 0, 45, 3, 225, 18, (0.13, 0.075, 0.08))
    for y in (-65, 0, 65):
        draw_box(67, y, 99, 3, 45, 38, glass)
    draw_box(0, -128, 25, 138, 10, 13, (0.045, 0.05, 0.06))
    for side in (-1, 1):
        draw_box(side * 43, -128, 43, 17, 3, 9, (0.13, 0.15, 0.16))
        for y in (-72, 82):
            draw_ellipsoid(side * 61, y, 20, 14, 24, 19, (0.015, 0.018, 0.025))
    draw_box(13, 30, 137, 86, 80, 6, (0.10, 0.105, 0.12), 16, (0, 1, 0))
    glPopMatrix()

def draw_abandoned_car(x, y, scale=1.0, color=(0.10, 0.115, 0.13)):
    glPushMatrix()
    glTranslatef(x, y, 0)
    glRotatef(12, 0, 0, 1)
    glScalef(scale, scale, scale)
    draw_box(0, 0, 32, 142, 195, 40, color)
    draw_box(0, -55, 56, 133, 77, 14, (0.12, 0.13, 0.145), 9, (0, 1, 0))
    draw_box(0, 23, 72, 107, 88, 43, (0.045, 0.057, 0.07))
    draw_box(0, -24, 74, 94, 3, 30, (0.02, 0.035, 0.048))
    for side in (-1, 1):
        draw_box(side * 55, 24, 75, 3, 65, 27, (0.026, 0.04, 0.052))
        for wy in (-56, 60):
            draw_ellipsoid(side * 64, wy, 18, 13, 23, 16, (0.015, 0.018, 0.024))
        draw_box(side * 46, -100, 40, 19, 3, 8, (0.17, 0.18, 0.185))
    draw_box(78, 25, 40, 4, 59, 32, (0.08, 0.09, 0.10), 28)
    glPopMatrix()

def draw_street_lamp(x, y, height=230.0):
    draw_cylinder(x, y, 0, 5, 3, height, (0.065, 0.075, 0.09))
    draw_segment(x, y, height - 6, x + 35, y - 4, height, 3, (0.085, 0.095, 0.11), 2)
    draw_box(x + 35, y - 4, height - 5, 25, 16, 7, (0.12, 0.14, 0.16))
    pulse = 0.85 + 0.15 * math.sin(game_time * 1.8 + y) ** 6
    draw_box(x + 35, y - 5, height - 9, 15, 10, 2,
             (0.30 * pulse, 0.38 * pulse, 0.44 * pulse))

def draw_lab_remnants():
    draw_ruined_building(265, 190, 92, 92, 78, (0.13, 0.14, 0.155))
    metal = (0.12, 0.14, 0.16)
    for x in (235, 280):
        draw_box(x, 105, 20, 22, 24, 40, metal)
        draw_box(x, 92, 25, 15, 2, 10, (0.02, 0.03, 0.04))
    for y in (80, 205):
        draw_segment(220, y, 0, 220, y + 45, 50, 2.5, metal, 2)
        draw_segment(220, y + 45, 0, 220, y + 90, 42, 2, metal, 1)
    draw_box(265, 141, 61, 55, 3, 13, (0.19, 0.20, 0.21))
    draw_world_label(250, 138, 63, "HNL")

def draw_street_debris():
    for x, y in ((-190, -100), (190, 130)):
        for dx, dy, size, angle in ((0, 0, 15, 20), (12, 8, 9, -15)):
            draw_box(x + dx, y + dy, 4, size, size * 0.6, 7, (0.12, 0.115, 0.12), angle)
    draw_box(180, -105, 24, 48, 6, 11, (0.19, 0.18, 0.17), -15, (0, 1, 0))

def draw_energy_crystals():
    if world["level"] == 1:
        return
    for c in sorted(crystals, key=lambda c: view_depth(c["x"], c["y"], 36), reverse=True):
        if c["level"] != world["level"] or (c["collected"] and c["effect"] <= 0):
            continue
        progress = 1 - c["effect"] / 0.65 if c["collected"] else 0
        glPushMatrix()
        glTranslatef(c["x"], c["y"], 38 + math.sin(game_time * 2 + c["x"]) * 5 + progress * 32)
        glRotatef(game_time * 42 + c["y"], 0, 0, 1)
        size = 1 - progress
        glScalef(size, size, size)
        glBegin(GL_QUADS)
        for side in (-1, 1):
            for i in range(4):
                a, b = i * math.pi / 2, (i + 1) * math.pi / 2
                glColor3f(0.24 + i * 0.035, 0.34 + i * 0.035, 0.39 + i * 0.035)
                glVertex3f(0, 0, side * 21)
                glVertex3f(math.cos(a) * 11, math.sin(a) * 11, 0)
                glVertex3f(math.cos(b) * 11, math.sin(b) * 11, 0)
                glVertex3f(0, 0, side * 21)
        glEnd()
        draw_box(0, 0, 0, 3, 3, 26, (0.50, 0.57, 0.59))
        glPopMatrix()

def draw_shield():
    if world["level"] == 1 or (shield["spread"] <= 0 and shield["break_time"] <= 0):
        return
    broken = shield["break_time"] > 0
    spread = shield["spread"]
    progress = 1 - shield["break_time"] if broken else 0
    x, y, z = shield["origin"] if broken else (player["x"], player["y"], player["z"])
    count = 8 if broken else max(4, math.ceil(shield["durability"] / 12.5))
    radius = SHIELD_RADIUS * (1 + progress * 0.9) if broken else 20 + 52 * spread
    for i in range(count):
        angle = math.radians(shield["angle"] + i * 360 / count)
        px, py = x + math.sin(angle) * radius, y + math.cos(angle) * radius
        if view_depth(px, py, z) < 2:
            continue
        distance = abs((math.degrees(angle) - shield["hit_angle"] + 180) % 360 - 180)
        flash = shield["impact"] / 0.4 * max(0, 1 - distance / 65)
        glPushMatrix()
        glTranslatef(px, py, z + (progress * (i % 3 * 12 + 10) if broken else 0))
        glRotatef(-math.degrees(angle), 0, 0, 1)
        glRotatef(progress * (80 if i % 2 else -80), 0, 1, 0)
        size = (1 - progress) if broken else spread * (0.65 + shield["durability"] * 0.0035)
        glScalef(size, size, size)
        color = (0.24 + flash * 0.30, 0.09 + flash * 0.14, 0.12 + flash * 0.14)

        outline = ((-16, -24), (-10, -40), (10, -40), (16, -24),
                   (16, 24), (10, 40), (-10, 40), (-16, 24))
        for a, b in zip(outline, outline[1:] + outline[:1]):
            draw_segment(a[0], 0, a[1], b[0], 0, b[1], 1.1 + flash, color, 1.1)
        for side in (-1, 1):
            draw_box(0, 0, side * 34, 20, 3, 12, (0.12 + flash * 0.25, 0.14, 0.18))
            draw_box(0, -2, side * 36, 11, 2, 2, color)
        if flash > 0:
            draw_segment(-12, -2, -18, 9, -2, 18, 0.8, color, 0.4)
        glPopMatrix()

def draw_floating_particles():
    left, right, bottom, top = LEVEL_BOUNDS[world["level"]]
    glPointSize(2)
    glBegin(GL_POINTS)
    for i in range(22 if world["level"] != 1 else 8):
        pulse = 0.65 + 0.2 * math.sin(game_time * 0.6 + i * 2.4)
        glColor3f(*((0.32 * pulse, 0.065 * pulse, 0.075 * pulse)
                    if world["level"] == 2 and i % 4 == 0 else (0.20 * pulse, 0.23 * pulse, 0.27 * pulse)))
        x = left + (i * 193 + game_time * 2) % (right - left)
        y = bottom + (i * 317 + game_time) % (top - bottom)
        z = 22 + (i * 71 + game_time * 3) % 260
        glVertex3f(x + math.sin(game_time * 0.4 + i) * 4, y, z)
    glEnd()
    glPointSize(1)

def draw_ruined_town():
    draw_sky_backdrop()
    if world["level"] != 1:
        draw_corrupted_world()
        if world["level"] == 2:
            draw_lab_route()
            draw_puzzle()
        draw_supply_cache()
        return
    draw_road_and_puddles()
    landmarks = [(b[0], b[1], draw_ruined_building, b) for b in TOWN_BUILDINGS] + [
        (265, 190, draw_lab_remnants, ()), (-275, 35, draw_abandoned_bus, ()),
        (260, -285, draw_abandoned_car, (260, -285, 0.60))]
    for _, _, draw, args in sorted(landmarks, key=lambda a: view_depth(a[0], a[1], 60), reverse=True):
        draw(*args)
    draw_street_debris()
    draw_street_lamp(-200, -240, 140)
    draw_street_lamp(205, 160, 155)
    draw_world_obstacles()
    draw_supply_cache()

def draw_lab_route():
    metal, root = (0.115, 0.125, 0.135), (0.10, 0.038, 0.05)
    annexes = WORLD_BLOCKERS[2][1:] + ((-1140, 1060, 220, 260, 210), (1140, 1850, 220, 260, 240))
    for x, y, width, depth, height in sorted(annexes, key=lambda a: view_depth(a[0], a[1], a[4] / 2), reverse=True):
        if math.dist((x, y), (player["x"], player["y"])) > 1650:
            continue
        draw_ruined_building(x, y, width, depth, height, (0.09, 0.095, 0.10))
        draw_segment(x, y - depth / 2 - 6, 0, x + 30, y - depth / 2 - 6, height,
                     8, root, 1)
    for side in (-1, 1):
        for y, height in ((-350, 235), (540, 290), (1160, 310), (1940, 330)):
            x = side * 1050
            if math.dist((x, y), (player["x"], player["y"])) > 1500:
                continue
            draw_segment(x, y, 0, x - side * 25, y + 12, height * 0.6, 14, root, 8)
            draw_segment(x - side * 25, y + 12, height * 0.6, x + side * 30, y + 28, height, 8, root, 0.7)
            draw_segment(x - side * 15, y + 8, height * 0.5, x - side * 80, y - 10, height * 0.8, 5, root, 0.5)
        if abs(player["y"] - 1480) < 900:
            draw_segment(side * 300, 1480, -30, side * 245, 1495, 170, 18, root, 10)
            draw_segment(side * 245, 1495, 170, side * 110, 1510, 290, 10, root, 2)
            sway = math.sin(game_time * 0.55 + side) * 5
            draw_segment(side * 180, 1502, 250, side * 180 + sway, 1498, 190, 4, root, 0.6)
        for y in (1700, 2100):
            draw_segment(side * 1060, y, 0, side * 1040, y, 275, 8, metal, 6)
            draw_segment(side * 1040, y, 275, side * 580, y + 40, 255, 5, metal, 3)
            sway = math.sin(game_time * 0.5 + y) * 4
            draw_segment(side * 630, y + 35, 255, side * 620 + sway, y + 20, 170, 5, root, 0.7)
        draw_box(side * 1070, 1250, 28, 30, 28, 52, metal, side * 8)
        draw_box(side * 1070, 1233, 36, 22, 2, 16, (0.025, 0.03, 0.035))
    for x, y in ((-500, 350), (520, 800), (-500, 1080), (520, 2020)):
        draw_segment(x, y, 3, x - math.copysign(85, x), y + 55, 5, 8, root, 3)
        draw_segment(x - math.copysign(85, x), y + 55, 5,
                     x - math.copysign(130, x), y + 105, 3, 3, root, 0.6)
    shadow = math.sin(game_time * 0.18)
    if shadow > 0.75:
        x = -620 + math.sin(game_time * 0.35) * 25
        for side in (-1, 1):
            draw_segment(x, 2550, 310, x + side * 70, 2550, 345, 4, (0.025, 0.018, 0.025), 2)
            draw_segment(x + side * 70, 2550, 345, x + side * 125, 2550, 290 + shadow * 8,
                         2, (0.025, 0.018, 0.025), 0.2)

def draw_supply_cache():
    sx, sy = SUPPLY_POS[world["level"]]
    draw_box(sx, sy, 14, 32, 26, 28, (0.13, 0.14, 0.13))
    draw_box(sx, sy - 14, 17, 22, 2, 5, (0.40, 0.34, 0.25))
    draw_world_label(sx - 25, sy - 16, 40, "SUPPLY")

def draw_corrupted_world():
    draw_floor()
    final = world["level"] == 3
    root = (0.065, 0.058, 0.065)
    sites = ((-410, 40, 345), (410, 280, 425), (-250, 510, 370)) if final else (
        (-1055, -350, 270), (1055, 650, 340), (-1055, 1750, 380), (1055, 2310, 290))
    for x, y, height in sites:
        side = 1 if x > 0 else -1
        draw_segment(x, y, 0, x - side * 22, y + 15, height * 0.65, 22, root, 11)
        draw_segment(x - side * 22, y + 15, height * 0.65,
                     x + side * 28, y + 25, height, 11, root, 2)
        draw_segment(x, y, 5, x - side * 110, y - 65, 3, 8, root, 1)
    if world["level"] == 2:
        for x, y in ((-540, 80), (520, 640), (-470, 1020)):
            side = 1 if x > 0 else -1
            sway = math.sin(game_time * 0.55 + y * 0.01) * 3
            draw_segment(x, y, 3, x - side * 38, y + 20, 36 + sway,
                         11, (0.105, 0.065, 0.078), 8)
            draw_segment(x - side * 38, y + 20, 36 + sway,
                         x - side * 78, y + 38, 8, 8, (0.12, 0.065, 0.078), 2)
            draw_segment(x, y, 4, x + side * 45, y - 22, 5,
                         6, (0.08, 0.055, 0.068), 1)
    if final:
        draw_ellipsoid(0, 300, 2, 175, 110, 0.6, (0.075, 0.026, 0.034))
        for side in (-1, 1):
            draw_segment(side * 165, 510, 0, side * 95, 510, 310, 25, root, 10)
            draw_segment(side * 95, 510, 310, side * 170, 510, 460, 10, root, 1)
        draw_segment(0, 525, 160, 14, 525, 460, 3, (0.29, 0.045, 0.065), 0.5)
        for x, y in ((-340, -220), (340, -160), (-340, 300), (340, 350)):
            sway = math.sin(game_time * 0.7 + y) * 9
            draw_segment(x, y, 0, x * 0.9, y + 30, 80 + sway, 18, root, 10)
            draw_segment(x * 0.9, y + 30, 80 + sway, x * 0.8, y + 65, 25, 10, (0.13, 0.035, 0.055), 2)

def draw_floor():
    if world["level"] == 1:
        draw_road_and_puddles()
        return
    left, right, bottom, top = LEVEL_BOUNDS[world["level"]]
    ranges = ((bottom - 20, BRIDGE_START), (BRIDGE_END, top + 60)) if world["level"] == 2 else ((bottom - 20, top + 60),)
    glBegin(GL_QUADS)
    glColor3f(0.033, 0.032, 0.038)
    for y1, y2 in ranges:
        for x, y in ((left - 70, y1), (right + 70, y1), (right + 70, y2), (left - 70, y2)):
            glVertex3f(x, y, 0)
    if world["level"] == 2:
        glColor3f(0.015, 0.008, 0.018)
        for x, y in ((left - 70, BRIDGE_START), (right + 70, BRIDGE_START), (right + 70, BRIDGE_END), (left - 70, BRIDGE_END)):
            glVertex3f(x, y, -70)
    if world["level"] == 2:
        route = ((0, -800), (-120, -300), (0, 350), (0, 1000), (0, LAB_DOOR), (0, BRIDGE_START))
        paths = list(zip(route, route[1:])) + [((0, BRIDGE_END), (120, 1900)),
                                              ((120, 1900), (0, 2320))]
    else:
        paths = [((0, -415), (-90, -110)), ((-90, -110), (0, 370)),
                 ((-90, -110), (-270, 40)), ((0, 70), (270, 140))]
    for a, b in paths:
        glColor3f(0.058, 0.057, 0.063)
        for x, y in ((a[0] - 65, a[1]), (a[0] + 65, a[1]), (b[0] + 65, b[1]), (b[0] - 65, b[1])):
            glVertex3f(x, y, 1)
    glEnd()
    for x, y in ((80, -80), (-50, 175)):
        draw_ellipsoid(x, y, 2, 45, 22, 0.5, (0.085, 0.025, 0.035))

def draw_vines():
    for vine in vines:
        if not vine["alive"] or vine["level"] != world["level"]:
            continue
        if vine["state"] == "falling":
            color = (0.32, 0.22, 0.12)
            fall = vine["fall_timer"]
        elif vine["trapping"] or vine["forced_timer"] > 0.0:
            color = (0.36, 0.075, 0.09)
        else:
            color = (0.19 + vine["growth"] * 0.08, 0.075, 0.085)

        color = (0.58, 0.25, 0.13) if vine["shake"] > 0 else color
        highlight = (0.40 + 0.1 * math.sin(game_time * 10), 0.13, 0.12) if vine["trapping"] else (0.29, 0.11, 0.12)
        fall_x = math.sin(vine["fall_timer"] * 8.0) * 24.0 if vine["state"] == "falling" else 0.0
        fall_x += math.sin(game_time * 55) * vine["shake"] * 12
        fall_z = -90.0 * fall if vine["state"] == "falling" else 0.0
        size = max(0, 1 - fall / 1.4) if vine["state"] == "falling" else 1
        for start, end, radius, tip_radius in get_vine_segments(vine):
            draw_segment(
                start[0] + fall_x, start[1], start[2] + fall_z,
                end[0] + fall_x, end[1], end[2] + fall_z,
                radius * size, color, tip_radius * size,
            )
            if vine["state"] != "falling":
                draw_segment(start[0] + fall_x, start[1], start[2] + radius * 0.8,
                             end[0] + fall_x, end[1], end[2] + tip_radius * 0.8,
                             radius * 0.18, highlight, tip_radius * 0.18)

def draw_rift_anchors():
    if world["level"] != 3:
        return
    for anchor in rift_anchors:
        if anchor["destroyed"]:
            continue
        shake = math.sin(game_time * 55.0) * anchor["shake"] * 8.0
        pulse = 1.0 + math.sin(game_time * 4.0) * 0.16
        glPushMatrix()
        glTranslatef(anchor["x"] + shake, anchor["y"], 72.0)
        glRotatef(game_time * 38.0, 0, 0, 1)
        glColor3f(0.50, 0.07, 0.11)
        gluSphere(quadric, 18.0 * pulse, 12, 12)
        integrity = anchor["health"] / anchor["max_health"]
        for index in range(4):
            if index >= max(1, math.ceil(integrity * 4.0)):
                continue
            glPushMatrix()
            glRotatef(index * 90.0 + game_time * 65.0, 0, 0, 1)
            shard_offset = 34.0 + (1.0 - integrity) * 24.0
            draw_box(
                shard_offset, 0.0, 0.0, 12.0, 12.0, 20.0,
                (0.27, 0.18, 0.19), game_time * 90.0, (1, 0, 0),
            )
            glPopMatrix()
        glPopMatrix()
        draw_world_label(anchor["x"] - 30, anchor["y"], 125, "RIFT ANCHOR")

    for fragment in rift_fragments:
        draw_box(
            fragment["x"], fragment["y"], fragment["z"],
            9.0, 9.0, 9.0, (0.40, 0.08, 0.12),
            fragment["angle"] + game_time * 110.0, (1, 1, 0),
        )

def draw_possession_debris():
    if possession["lift"] <= 0.0:
        return
    for index in range(5):
        angle = index * 72 + game_time * 105.0
        radians = math.radians(angle)
        radius, size = 44 + index * 6, 8 + index
        x = player["x"] + math.cos(radians) * radius
        y = player["y"] + math.sin(radians) * radius
        z = 18.0 + possession["lift"] * 0.75 + index * 3.0
        draw_box(
            x, y, z,
            size, size * 0.8, size,
            (0.18, 0.12, 0.14), angle, (1, 1, 1),
        )

def draw_collapse_effects():
    if not collapse["active"]:
        return
    elapsed = collapse["elapsed"]
    tilt = min(68.0, elapsed * 3.0)
    for index, (x, y) in enumerate(((-410, 40), (410, 280))):
        draw_cylinder(
            x, y, 0, 13, 7, 205, (0.12, 0.07, 0.12),
            min(tilt + index * 3.0, 75.0), (1, 0, 0),
        )

    for index in range(5):
        fall = (elapsed * 175.0 + index * 137.0) % 920.0
        x = ((index * 173) % 750) - 375
        y = -330.0 + ((index * 137) % 750)
        draw_box(
            x, y, 900.0 - fall,
            18.0, 16.0, 20.0, (0.20, 0.13, 0.18),
            elapsed * 90.0 + index * 41.0, (1, 0, 0),
        )
    draw_escape_gateway()

def draw_escape_gateway():
    x, y, _ = ESCAPE_GATEWAY
    radius = 92 * max(0.18, 1 - 0.82 * collapse["elapsed"] / COLLAPSE_DURATION)
    draw_ellipsoid(x, y, 90, radius * 0.62, 2, radius * 0.85, (0.018, 0.045, 0.055))
    for i in range(16):
        a, b = i * math.tau / 16, (i + 1) * math.tau / 16
        draw_segment(x + math.cos(a) * radius, y, 90 + math.sin(a) * radius,
                     x + math.cos(b) * radius, y, 90 + math.sin(b) * radius,
                     3, (0.20, 0.46, 0.52), 2)
    draw_world_label(x - 30, y, 205, "ESCAPE / E")

def draw_jointed_limb(root, joint, tip, radius, color):
    draw_segment(*root, *joint, radius, color, radius * 0.85)
    draw_sphere(*joint, radius * 0.86, color)
    draw_segment(*joint, *tip, radius * 0.85, color, radius * 0.58)

def draw_demogorgon(enemy):
    stride = enemy.get("stride", 0.0)
    gait = math.sin(stride) if enemy.get("awake", False) and enemy["state"] in ("CHASE", "RECOVER") else 0
    lunge = math.sin(clamp(enemy.get("lunge", 0) / 0.42, 0, 1) * math.pi)
    charging = enemy.get("spit_timer", 0) > 0
    anticipation = clamp((0.96 - enemy.get("melee_timer", 0)) / 0.48, 0, 1) if enemy.get("melee_timer", 0) > 0.48 else 0
    skin, muscle = (0.23, 0.215, 0.20), (0.28, 0.255, 0.23)
    dark = (0.025, 0.018, 0.023)
    glPushMatrix()
    glTranslatef(enemy["x"], enemy["y"], abs(gait) * 1.5)
    glRotatef(enemy.get("heading", 0), 0, 0, 1)
    glTranslatef(0, -lunge * 12, 0)
    glRotatef(7 + lunge * 9, 1, 0, 0)
    glRotatef(gait * 2, 0, 1, 0)
    for side in (-1, 1):
        swing = side * gait
        foot = (side * 15, -swing * 13, 5 + max(0, swing) * 6)
        draw_jointed_limb((side * 13, 2, 62), (side * 18, 5 + swing * 7, 33), foot, 11, skin)
        draw_ellipsoid(foot[0], foot[1] - 5, foot[2], 8, 12, 3, skin)
        for toe in (-1, 1):
            draw_segment(foot[0] + toe * 4, foot[1] - 8, foot[2],
                         foot[0] + toe * 6, foot[1] - 19, foot[2] - 1, 2, dark, 0.4)
    draw_ellipsoid(0, 4, 61, 19, 14, 14, skin, True)
    draw_ellipsoid(0, 2, 78, 17, 13, 23, skin, True)
    draw_ellipsoid(0, 0, 96, 23, 16, 25, muscle, True)
    draw_ellipsoid(0, 5, 110, 28, 18, 14, skin, True)
    for side in (-1, 1):
        swing = side * gait
        hand = (side * 43, -16 + swing * 19 - lunge * 28 + anticipation * 14, 44 + lunge * 24 + anticipation * 18)
        draw_jointed_limb((side * 25, 0, 109),
                          (side * 38, -2 + swing * 11, 78 + lunge * 10), hand, 9, skin)
        for finger in (-1, 0, 1):
            draw_segment(hand[0] + finger * 4, hand[1], hand[2],
                         hand[0] + finger * 6, hand[1] - 8 - lunge * 8, hand[2] - 14,
                         2, dark, 0.4)
        draw_segment(side * 19, -14, 94, side * 10, -15, 72, 2, (0.16, 0.13, 0.13), 1)
    glPushMatrix()
    glTranslatef(0, 0, 126)
    glRotatef(0 if charging else math.sin(game_time * 1.8) * 4, 0, 0, 1)
    glRotatef(0 if charging else math.sin(game_time * 2.1) * 3 - lunge * 6, 1, 0, 0)
    glTranslatef(0, 0, -126)
    draw_ellipsoid(0, -8, 130, 16, 15, 18, skin)

    glBegin(GL_QUADS)
    for petal in range(5):
        angle = math.pi / 2 + petal * math.tau / 5
        c, q = math.cos(angle), math.sin(angle)
        for section in range(3):
            for t, edge in ((section / 3, -1), ((section + 1) / 3, -1),
                            ((section + 1) / 3, 1), (section / 3, 1)):
                r = 13 + t * (32 + lunge * 7 + (6 if charging else 0))
                width = 3 * (1 - t) + math.sin(math.pi * t) ** 0.8 * 12
                glColor3f(0.20 + t * 0.10, 0.055 + t * 0.12, 0.065 + t * 0.10)
                glVertex3f(r * c - edge * width * q, -23 - math.sin(math.pi * t) * 7,
                           135 + r * q + edge * width * c)
    glEnd()
    draw_ellipsoid(0, -30, 135, 14, 2.5, 15, (0.009, 0.006, 0.011))
    if charging:
        draw_sphere(0, -36, 135, 4 + (0.65 - enemy["spit_timer"]) * 9, (0.46, 0.25, 0.12))
    for i in range(15):
        angle = i * math.tau / 15 + math.sin(i * 2.1) * 0.07
        c, q = math.cos(angle), math.sin(angle)
        inner = 9 + i % 3
        draw_segment(c * 13, -33, 135 + q * 14, c * inner, -35, 135 + q * inner,
                     0.8, (0.38, 0.33, 0.27), 0.1)
    glPopMatrix()
    glPopMatrix()

def draw_demobat(enemy):
    phase = enemy.get("wing_phase", game_time * 10.0)
    amplitude = 20 if enemy["state"] == "RECOVER" else 30
    flap = math.sin(phase + 0.35 * math.sin(phase)) * amplitude
    fold = 8 + max(0, math.cos(phase + 0.6)) * 14
    body, membrane, bone = (0.065, 0.067, 0.075), (0.115, 0.115, 0.13), (0.20, 0.18, 0.18)
    glPushMatrix()
    glTranslatef(enemy["x"], enemy["y"], enemy["z"])
    glRotatef(enemy.get("heading", 0), 0, 0, 1)
    glRotatef(enemy.get("bank", 0), 0, 1, 0)
    glRotatef(-enemy.get("flight_pitch", 0), 1, 0, 0)
    draw_ellipsoid(0, 0, 0, 17, 21, 13, body, True)
    draw_ellipsoid(0, -18, 4, 11, 10, 10, body)
    draw_ellipsoid(0, -27, 0, 8, 5, 5, (0.11, 0.085, 0.085))
    for side in (-1, 1):
        draw_segment(side * 8, -16, 10, side * 12, -15, 26, 5, body, 0.2)
        draw_ellipsoid(side * 6, -27, 7, 2, 1.8, 1.7, (0.56, 0.07, 0.065))
        draw_segment(side * 5, -30, -1, side * 5, -30, -6, 1.1, bone, 0.1)
        draw_segment(side * 8, 14, -8, side * 12, 25, -17, 3, body, 1)
        draw_segment(side * 12, 25, -17, side * 15, 19, -22, 1.5, bone, 0.1)
        glPushMatrix()
        glTranslatef(side * 12, 0, 4)
        glRotatef(side * flap, 0, 1, 0)
        glColor3f(*membrane)
        glBegin(GL_QUADS)
        for v in ((0, 0, 0), (side * 43, -8, 10), (side * 40, 28, -8), (0, 26, -11)):
            glVertex3f(*v)
        glEnd()
        draw_segment(0, 0, 0, side * 43, -8, 10, 3, bone, 1.8)
        glTranslatef(side * 43, -8, 10)
        glRotatef(side * fold, 0, 1, 0)
        outline = ((side * 60, -2, -8), (side * 48, 22, -24),
                   (side * 34, 15, -18), (side * 22, 34, -29), (0, 28, -18))
        glBegin(GL_QUADS)
        for a, b in zip(outline, outline[1:]):
            glColor3f(*membrane)
            for v in ((0, 0, 0), a, b, (0, 0, 0)):
                glVertex3f(*v)
        glEnd()
        for tip in (outline[0], outline[1], outline[3]):
            draw_segment(0, 0, 0, *tip, 1.5, bone, 0.25)
        glPopMatrix()
    glPopMatrix()

def draw_creature(enemy):
    scale = (0.90 if enemy.get("elite") else 0.82) if enemy["type"] == "demogorgon" else 0.85
    death = clamp(enemy.get("death_time", 0) / 1.2, 0, 1) if enemy["health"] <= 0 else 0
    recoil = math.sin(enemy.get("hit_timer", 0) / 0.22 * math.pi)
    glPushMatrix()
    glTranslatef(enemy["x"], enemy["y"], enemy["z"])
    glRotatef(death * 80, 1, 0, 0)
    glRotatef(recoil * 6, 0, 1, 0)
    size = scale * (1 - death * 0.65)
    glScalef(size, size, size)
    glTranslatef(-enemy["x"], -enemy["y"], -enemy["z"])
    if enemy["type"] == "demogorgon":
        draw_demogorgon(enemy)
    else:
        draw_demobat(enemy)
    glPopMatrix()

def draw_vecna():
    if not boss_present():
        return
    death = boss.get("defeat_time", 0)
    defeated = boss["health"] <= 0
    if defeated and death >= 3:
        return
    charge = clamp((0.85 - boss["attack_cooldown"]) / 0.85, 0, 1) if world["encounter"] else 0
    if boss.get("melee_timer", 0) > 0:
        charge = max(charge, 1 - boss["melee_timer"] / 0.8)
    lunge = math.sin(clamp(boss.get("lunge", 0) / 0.4, 0, 1) * math.pi)
    gait = math.sin(boss.get("stride", 0))
    window = 1.0 + sum(a["destroyed"] for a in rift_anchors) * 0.5
    release = clamp((boss["vulnerable_timer"] - window + 0.28) / 0.28, 0, 1)
    if defeated:
        age = death
        glPointSize(3)
        glBegin(GL_POINTS)
        for i in range(28):
            angle = i * math.tau / 28 + age
            radius = 28 + age * 70
            glColor3f(0.45, 0.075, 0.10)
            glVertex3f(boss["x"] + math.cos(angle) * radius,
                       boss["y"] + math.sin(angle) * radius, 85 + math.sin(i * 2.4) * radius * 0.4)
        glEnd()
        glPointSize(1)
    if defeated and death >= 2.4:
        return
    skin, raised, scar = (0.19, 0.115, 0.12), (0.28, 0.11, 0.12), (0.075, 0.025, 0.035)
    dark = (0.018, 0.012, 0.02)
    pulse = 0.20 + 0.025 * math.sin(game_time * 1.5)
    glPushMatrix()
    glTranslatef(boss["x"], boss["y"], 0)
    glScalef(BOSS_SCALE, BOSS_SCALE, BOSS_SCALE)
    glRotatef(boss.get("heading", 0), 0, 0, 1)
    glTranslatef(0, -lunge * 12, abs(gait) * 0.7)
    if defeated:
        fall = clamp(death / 2.4, 0, 1)
        glTranslatef(0, 0, -fall * 90)
        glRotatef(fall * 78, 1, 0, 0)
    else:
        glRotatef(math.sin(game_time * 0.9) * 0.8, 0, 1, 0)
        glRotatef(5 + charge * 2 + lunge * 3, 1, 0, 0)
    for side in (-1, 1):
        step = side * gait
        knee = (side * 15, 8 - step * 5, 38)
        foot = (side * 14, step * 8, 7 + max(0, step) * 3)
        draw_segment(side * 12, 5, 77, *knee, 9, skin, 6)
        draw_segment(*knee, *foot, 6, skin, 4)
        draw_segment(*foot, side * 14, step * 8 - 18, 3, 5, dark, 0.8)
        wave = math.sin(game_time * 1.1 + side) * 2
        draw_segment(side * 23, 12, 144, side * 38, 22, 158 + wave, 5, scar, 2)
        draw_segment(side * 38, 22, 158 + wave, side * 28, 24, 100, 2, scar, 0.4)
    for tint, rings in (
            (skin, ((70, 18, 12, 5), (90, 15, 11, 4), (115, 23, 14, 0),
                    (140, 35, 17, -5), (151, 25, 13, -9))),
            ((0.22, 0.14, 0.14), ((151, 8, 7, -15), (164, 12, 10, -19),
                                  (183, 13, 11, -21), (199, 9, 8, -19), (205, 3, 4, -16)))):
        glBegin(GL_QUADS)
        for lower, upper in zip(rings, rings[1:]):
            for i in range(8):
                shade = 0.65 + 0.28 * max(0, -math.sin((i + 0.5) * math.tau / 8))
                glColor3f(*(c * shade for c in tint))
                for ring, sector in ((lower, i), (upper, i), (upper, i + 1), (lower, i + 1)):
                    z, width, depth, forward = ring
                    angle = sector * math.tau / 8
                    glVertex3f(math.cos(angle) * width * (1 + 0.035 * math.sin(sector * 2.4 + z)),
                               forward + math.sin(angle) * depth, z + math.cos(angle) * 1.5)
        glEnd()
    for side in (-1, 1):
        gesture = max(charge, release * 0.85) * (1 if side == -1 else 0.65)
        shoulder = (side * 32, -5, 146 if side == -1 else 138)
        elbow = (side * 45, -7 - gesture * 18, 97 + gesture * 20)
        hand = (side * (48 - gesture * 8), -25 + side * gait * 3 - gesture * 38, 50 + gesture * 70)
        draw_segment(*shoulder, *elbow, 10 if side == -1 else 8, skin, 6)
        draw_segment(*elbow, *hand, 6, skin, 3.5)
        draw_box(*hand, 6, 8, 12, skin, side * 12, (0, 1, 0))
        for finger in (-1, 0, 1):
            knuckle = (hand[0] + finger * 4, hand[1] - 10 - gesture * 5, hand[2] - 19 + gesture * 14)
            draw_segment(hand[0] + finger * 2, hand[1] - 3, hand[2] - 5, *knuckle, 1.6, skin, 0.8)
            draw_segment(*knuckle, hand[0] + finger * 5, hand[1] - 17 - gesture * 7,
                         hand[2] - 27 + gesture * 10, 0.8, dark, 0.1)
        if gesture > 0.2 and not defeated:
            draw_sphere(hand[0], hand[1] - 10, hand[2], 3 + gesture * 2, (0.48, 0.045, 0.08))
        for z in (100, 117, 133):
            draw_segment(side * (24 if z > 110 else 17), -15, z,
                         side * 3, -19, z - 8, 1.8, raised, 0.6)
        draw_segment(side * 16, -12, 81, side * 26, -18, 135, 1.6, (pulse, 0.03, 0.045), 0.4)
        draw_segment(side * 10, -28, 183, side * 3, -33, 185, 2.2, scar, 0.8)
        draw_box(side * 4, -32, 181, 3, 1, 1.5, dark)
        draw_box(side * 4, -33, 181, 1.3, 0.8, 0.6, (0.65 + pulse, 0.035, 0.055))
        draw_segment(side * 11, -26, 176, side * 6, -30, 162, 2, scar, 0.4)
        draw_segment(side * 4, -21, 201, side * 8, -30, 184, 1.1, (pulse, 0.03, 0.045), 0.3)
    draw_segment(0, -31, 187, 0, -35, 174, 1.5, raised, 0.6)
    draw_box(0, -30, 164, 1.8, 1, 6, dark)
    glPopMatrix()

def draw_psychic_projectiles():
    for projectile in sorted(psychic_projectiles,
                             key=lambda p: view_depth(p["x"], p["y"], p["z"]), reverse=True):
        x, y, z = projectile["x"], projectile["y"], projectile["z"]
        if projectile.get("kind") == "venom":
            draw_sphere(x, y, z, 7, (0.32, 0.14, 0.085))
            draw_sphere(x, y - 2, z, 3, (0.57, 0.32, 0.15))
            draw_segment(x, y, z, x - projectile["vx"] * 0.07,
                         y - projectile["vy"] * 0.07, z - projectile["vz"] * 0.07, 3, (0.20, 0.08, 0.06), 0.1)
            continue

        for trail in (4, 3, 2, 1):
            delay = trail * 0.035
            draw_sphere(x - projectile["vx"] * delay, y - projectile["vy"] * delay,
                        z - projectile["vz"] * delay, 7 - trail,
                        (0.40 + (4 - trail) * 0.10, 0.035, 0.13))
        draw_sphere(x, y, z, 10 + math.sin(game_time * 18) * 1.2, (0.95, 0.12, 0.22))
        dx, dy, dz = get_aim_direction()
        draw_sphere(x - dx * 7, y - dy * 7, z - dz * 7, 4, (1.0, 0.65, 0.52))

def draw_shot_effects():
    for shot in shot_effects:
        if shot["level"] != world["level"]:
            continue
        flare = shot["weapon"] == "flare"
        color = (0.95, 0.055, 0.10) if flare else (0.95, 0.80, 0.50)
        start, end = shot["start"], shot["end"]
        if shot["age"] < shot["travel"]:
            length = math.dist(start, end)
            head = clamp(shot["age"] / shot["travel"], 0, 1)
            tail = max(0, head - (55 if flare else 34) / max(1, length))
            front = tuple(a + (b - a) * head for a, b in zip(start, end))
            back = tuple(a + (b - a) * tail for a, b in zip(start, end))
            draw_segment(*back, *front, 2.5 if flare else 1.1, color, 0.2)
            draw_sphere(*front, min(4.5 if flare else 1.6, length * (1 - head)), color)
            if flare:
                draw_segment(*back, *front, 0.8, (1.0, 0.38, 0.16), 0.2)
        elif shot["impact"]:
            fade = clamp(1 - (shot["age"] - shot["travel"]) / 0.18, 0, 1)
            draw_sphere(*end, (8 if flare else 4) * fade,
                        (0.85, 0.12, 0.10) if flare else (0.75, 0.55, 0.32))
            draw_sphere(*end, (3 if flare else 1.5) * fade, (1.0, 0.65, 0.38))

def draw_first_person_weapon():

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

    if shot_effects and shot_effects[-1]["weapon"] == selected_weapon:
        flare = selected_weapon == "flare"
        if shot_effects[-1]["age"] < (0.12 if flare else 0.09):
            draw_sphere(0, 34 if flare else 32, 0, 6 if flare else 4,
                        (0.95, 0.10, 0.14) if flare else (1.0, 0.65, 0.22))
            draw_sphere(0, 34 if flare else 32, 0, 2 if flare else 1.2, (1.0, 0.80, 0.55))
    glPopMatrix()

def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(FOV_Y, WINDOW_WIDTH / WINDOW_HEIGHT, 0.1, 7000)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    if puzzle["mode"]:
        gluLookAt(PUZZLE_POS[0], PUZZLE_POS[1] - 165, 100,
                  PUZZLE_POS[0], PUZZLE_POS[1], 125, 0, 0, 1)
        return
    dx, dy, dz = get_aim_direction()
    view = possession["view"]
    yaw = math.radians(player["yaw"])
    roll = math.radians(possession["body_tilt"] * 0.35 * view)
    sway = math.sin(game_time * 1.4) * 1.8 * view
    eye = (player["x"] + math.cos(yaw) * sway,
           player["y"] - math.sin(yaw) * sway, player["z"])
    gluLookAt(
        *eye,
        eye[0] + dx * 100,
        eye[1] + dy * 100,
        eye[2] + dz * 100,
        math.cos(yaw) * math.sin(roll), -math.sin(yaw) * math.sin(roll), math.cos(roll),
    )

def navigation_target():
    level = world["level"]
    if level == 1:
        living = [e for e in enemies if e["level"] == 1 and e["health"] > 0]
        if not combat_complete(1) and living:
            e = min(living, key=lambda e: math.dist((e["x"], e["y"]), (player["x"], player["y"])))
            return "Demobat", (e["x"], e["y"])
        return ("Dimensional tear", gateways[0]["positions"][1]) if combat_complete(1) else ("Infested street", (0, -190))
    if level == 2:
        living = [e for e in enemies if e["level"] == 2 and e["health"] > 0]
        if living:
            e = min(living, key=lambda e: math.dist((e["x"], e["y"]), (player["x"], player["y"])))
            return "Demogorgon", (e["x"], e["y"])
        if world["kills"][2] < 2:
            return "Southern encounter", (0, -420)
        if world["kills"][2] < 4:
            return "Wasteland crossing", (0, -60)
        if world["kills"][2] < 5:
            return "Corrupted trail", (0, 400)
        if world["kills"][2] < 6:
            return "Lock approach", (0, 850)
        if not puzzle["solved"]:
            return "HNL mechanical lock", (0, PUZZLE_POS[1] - 150)
        if player["y"] < LAB_DOOR - 35:
            return "Open laboratory entrance", (0, LAB_DOOR - 35)
        if player["y"] < BRIDGE_END + 35:
            return "Laboratory bridge", (0, BRIDGE_END + 50)
        if not combat_complete(2):
            return "Northern encounter", (0, 1720 if world["spawned"][2] < 7 else 2000)
        return "Vecna's territory", (0, 2320)
    if level == 3:
        if collapse["active"]:
            return "Escape rift / E", ESCAPE_GATEWAY[:2]
        remaining = [a for a in rift_anchors if not a["destroyed"]]
        if remaining:
            a = min(remaining, key=lambda a: math.dist((a["x"], a["y"]), (player["x"], player["y"])))
            return "Rift anchor", (a["x"], a["y"])
    return "Vecna", (boss["x"], boss["y"])

def draw_hud():
    weapon, level = weapons[selected_weapon], world["level"]
    draw_text(18, 775, f"THE VEIL / {LEVEL_NAMES[level]}")
    draw_text(18, 748, f"HP {int(player['health'])}/{int(MAX_HEALTH)}   Score {world['score']}   "
              f"{weapon['name']} {weapon['ammo']}/{weapon['reserve']}")
    if game_over or victory:
        ending = "YOU DIED - R TO RESTART" if game_over else "ESCAPED THE VEIL - R TO RESTART"
        draw_text((1000 - text_width(ending)) / 2, 390, ending)
        draw_text(390, 355, f"FINAL SCORE {world['score']}")
        return
    if world["elapsed"] is not None:
        draw_text(340, 390, f"CROSSING... {int(100 * world['elapsed'] / TRAVEL_DURATION)}%")
        return
    if puzzle["mode"]:
        names, compass = ("OUTER", "MIDDLE", "INNER"), ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
        values = "   ".join(f"{name} {compass[puzzle['steps'][i]]}" +
                           (" OK" if puzzle["steps"][i] == PUZZLE_SOLUTION[i] and
                            abs((puzzle["angles"][i] - PUZZLE_SOLUTION[i] * 45 + 180) % 360 - 180) < 0.5 else "")
                           for i, name in enumerate(names))
        draw_text(18, 700, "HAWKINS LAB LOCKDOWN / restore the bridge")
        draw_text(18, 670, values)
        draw_text(18, 642, "North faces home. The reflection points South. Escape lies East.")
        draw_text(18, 614, f"Selected: {names[puzzle['selected']]} / highlighted in brass")
        for x, y, label in ((490, 555, "N"), (720, 400, "E"), (490, 165, "S"), (275, 400, "W")):
            draw_text(x, y, label)
        draw_text(18, 65, "Align the rings, then cross the opening door and bridge.")
        draw_text(18, 35, "J/L rotate | K next ring | E leave")
        return
    if world["encounter"] and boss["health"] > 0:
        state = ("STRIKE WINDUP - MOVE" if boss.get("melee_timer", 0) > 0.2 else
                 "VULNERABLE - FIRE" if boss["vulnerable_timer"] > 0 else "DODGE THE CAST")
        draw_text(18, 721, f"VECNA {math.ceil(boss['health'])}/300  {state}")
    elif level in COMBAT_GOALS:
        goal = COMBAT_GOALS[level]
        name = "Demobats" if level == 1 else "Demogorgons"
        draw_text(18, 721, f"{name} cleared: {min(goal, world['kills'][level])}/{goal}")
    elif boss_defeated:
        ending = f"RIFT ANCHORS {sum(a['destroyed'] for a in rift_anchors)}/3"
        if collapse["active"]:
            ending += f"   ESCAPE {max(0, math.ceil(COLLAPSE_DURATION - collapse['elapsed']))}s [E]"
        draw_text(18, 721, ending)
    if level == 3 and not boss_defeated:
        draw_text(18, 695, f"ANCHORS BROKEN {sum(a['destroyed'] for a in rift_anchors)}/3 - break cores to weaken protection")
    living = [e for e in enemies if e["level"] == level and e["health"] > 0]
    if living and level != 3:
        e = min(living, key=lambda e: math.dist((e["x"], e["y"]), (player["x"], player["y"])))
        if math.dist((e["x"], e["y"]), (player["x"], player["y"])) < 300:
            draw_text(18, 695, f"{e['type'].title()}  {int(e['health'])}/{int(e['max_health'])}")
    if level != 1:
        state = "BROKEN" if shield["durability"] <= 0 else "ACTIVE" if shield["active"] else "READY"
        draw_text(18, 668, f"Shield {int(shield['durability'])}/100 {state}   Corruption {int(player['corruption'])}%")
        if game_time < shield["pickup_until"]:
            draw_text(350, 570, f"+{shield['pickup_amount']:g} SHIELD ENERGY")
        if game_time < shield["hint_until"]:
            draw_text(18, 220, "F: deploy/retract shield. Blocks bolts; melee bypasses it.")
    name, target = navigation_target()
    dx, dy = target[0] - player["x"], target[1] - player["y"]
    angle = (math.degrees(math.atan2(dx, dy)) - player["yaw"] + 180) % 360 - 180
    bearing = "ahead" if abs(angle) < 30 else "behind" if abs(angle) > 140 else "right" if angle > 0 else "left"
    draw_text(18, 641, f"{name}: {bearing} / {int(math.hypot(dx, dy))} units")
    if math.dist((player["x"], player["y"]), SUPPLY_POS[level]) < 90:
        draw_text(18, 612, "Supply cache: approach for low-ammo recovery.")
    elif any(v["level"] == level and v["alive"] and v["state"] != "falling"
             and math.dist((v["x"], v["y"]), (player["x"], player["y"])) < 270 for v in vines):
        draw_text(18, 612, "Living roots nearby. Keep clear, or burn them with 2: flare.")
    if possession["active"]:
        draw_text(280, 520, f"POSSESSED - PRESS Q {8 - possession['resistance']} MORE TIMES")
    elif is_player_trapped_by_vines():
        draw_text(220, 520, "TRAPPED - 2: FLARE / AIM AT THE VINE / FIRE")
    elif possession["view"] > 0.1:
        draw_text(360, 520, "REGAINING CONTROL")
    elif game_time < world["title_until"]:
        draw_text(320, 550, f"LEVEL {level} / {('SURVIVE', 'BREAK THROUGH', 'ESCAPE')[level - 1]}")
        draw_text(240, 520, ("Clear the bats, then enter the northern tear.",
                            "Follow the pale trail across the wasteland.",
                            "Break the anchors, defeat Vecna, then escape.")[level - 1])
    if level == 1:
        objective = "Defeat five Demobats. Keep moving and aim at their bodies." if not combat_complete(1) else "Approach the northern tear and press E."
    elif level == 2:
        objective = ("Clear the southern route; restore the laboratory bridge." if not puzzle["solved"] else
                     "The bridge is extending. Wait before crossing." if puzzle["bridge"] < 1 else
                     "Cross the bridge; clear all eight Demogorgons." if not combat_complete(2) else
                     "Follow the northern route into Vecna's territory.")
    else:
        objective = ("Reach the escape rift and press E." if collapse["active"] else
                     "Break all three anchors; shoot Vecna after his attacks.")
    draw_text(18, 65, objective)
    controls = ("Q repeatedly: break psychic possession" if possession["active"] else
                "Wait for control to return" if possession["view"] > 0.1 else
                "2 flare | Arrows aim | Click/Space burn vine" if is_player_trapped_by_vines() else
                "R reload | 1/2 weapons" if weapon["ammo"] == 0 else
                "WASD move | Arrows aim | Click/Space fire | 1/2 weapons")
    draw_text(18, 35, controls)
    draw_text(500 - 7 * 1000 / WINDOW_WIDTH, 400 - 6 * 800 / WINDOW_HEIGHT, "+")
    if time.time() < message_until:
        draw_text(18, 115, message_text)
    if level == 2 and math.dist((player["x"], player["y"]), PUZZLE_POS) <= 180 and not puzzle["solved"]:
        draw_text(260, 170, "Press E to operate the mechanical lock")
    else:
        gate = nearby_gateway()
        if gate is not None and world["grace"] <= 0:
            target = next(v for v in gate["levels"] if v != level)
            prompt = "Defeat five Demobats to unseal this rift" if level == 1 and not combat_complete(1) else f"Press E to enter Level {target}"
            draw_text(280, 170, prompt)

def keyboardListener(key, x, y):
    key = key.lower()

    if key == b'r' and (game_over or victory):
        reset_game()
        return

    if game_over or victory or world["elapsed"] is not None:
        return

    if puzzle["mode"]:
        if key == b'e':
            handle_interaction()
        elif key == b'k':
            puzzle["selected"] = (puzzle["selected"] + 1) % 3
        elif key in (b'j', b'l'):
            i = puzzle["selected"]
            puzzle["steps"][i] = (puzzle["steps"][i] + (1 if key == b'l' else -1)) % 8
        return

    if key == b'q':
        resist_possession()
        return
    if key in (b'w', b's', b'a', b'd'):

        opposite = {b'w': b's', b's': b'w', b'a': b'd', b'd': b'a'}
        input_pulses.pop(opposite[key], None)
        input_pulses[key] = INPUT_PULSE
    elif key == b'1':
        switch_weapon("pistol")
    elif key == b'2':
        switch_weapon("flare")
    elif key == b'r':
        reload_weapon()
    elif key == b' ':
        fire_weapon()
    elif key == b'e':
        handle_interaction()
    elif key == b'f':
        toggle_shield()

def specialKeyListener(key, x, y):

    if game_over or victory or world["elapsed"] is not None or puzzle["mode"]:
        return
    names = {GLUT_KEY_LEFT: "left", GLUT_KEY_RIGHT: "right",
             GLUT_KEY_UP: "up", GLUT_KEY_DOWN: "down"}
    if key in names:
        name = names[key]
        opposite = {"left": "right", "right": "left", "up": "down", "down": "up"}
        input_pulses.pop(opposite[name], None)
        input_pulses[name] = 0.045

def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        fire_weapon()

def idle():
    global last_update_time, game_time
    now = time.perf_counter()
    dt = clamp(now - last_update_time, 0.0, 0.1)
    last_update_time = now

    while dt > 0.000001:
        step = min(dt, 1.0 / 120.0)
        game_time += step
        update_game(step)
        dt -= step
    glutPostRedisplay()

def showScreen():
    global WINDOW_WIDTH, WINDOW_HEIGHT
    if window_handle and window_api.GetClientRect(window_handle, window_rect):
        if window_rect.right <= 0 or window_rect.bottom <= 0:
            return
        WINDOW_WIDTH = max(1, window_rect.right)
        WINDOW_HEIGHT = max(1, window_rect.bottom)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT)
    setupCamera()
    if puzzle["mode"]:
        draw_puzzle()
        draw_hud()
        glutSwapBuffers()
        return

    glPushMatrix()
    if world["elapsed"] is not None:
        warp = math.sin(math.pi * world["elapsed"] / TRAVEL_DURATION)
        glRotatef(warp * math.sin(game_time * 3) * 4, 0, 1, 0)
        glScalef(1 + warp * 0.08, 1, 1 + warp * 0.18)
    draw_ruined_town()
    draw_vines()
    draw_collapse_effects()
    glPopMatrix()
    draw_rift_anchors()
    draw_energy_crystals()

    actors = [(boss["x"], boss["y"], 115.0 * BOSS_SCALE, draw_vecna, None)] if boss_present() else []
    for gate in gateways:
        if gateway_visible(gate):
            gx, gy = gate["positions"][world["level"]]
            actors.append((gx, gy, 112.0, draw_gateway, gate))
    for enemy in enemies:
        if enemy["level"] == world["level"] and (enemy["health"] > 0 or enemy.get("death_time", 0) < 1.2):
            z = 60.0 if enemy["type"] == "demogorgon" else enemy["z"]
            actors.append((enemy["x"], enemy["y"], z, draw_creature, enemy))
    for _, _, _, draw, actor in sorted(actors, key=lambda a: view_depth(*a[:3]), reverse=True):
        if actor is None:
            draw()
        else:
            draw(actor)
    if world["level"] != 1:
        draw_psychic_projectiles()
    draw_floating_particles()
    draw_possession_debris()
    draw_shot_effects()
    draw_shield()
    if not puzzle["mode"] and possession["view"] <= 0.1:
        draw_first_person_weapon()
    draw_hud()

    glutSwapBuffers()

def main():
    global quadric, WINDOW_WIDTH, WINDOW_HEIGHT, window_api, window_handle, window_rect
    window_x, window_y = 0, 0
    try:
        import ctypes
        from ctypes import wintypes
        window_api = ctypes.windll.user32
        area = wintypes.RECT()
        if window_api.SystemParametersInfoW(48, 0, ctypes.byref(area), 0):
            WINDOW_WIDTH = max(640, area.right - area.left - 2 * window_api.GetSystemMetrics(32) - 16)
            WINDOW_HEIGHT = max(480, area.bottom - area.top - 2 * window_api.GetSystemMetrics(33)
                                - window_api.GetSystemMetrics(4) - 16)
            window_x, window_y = area.left + 8, area.top + 8
        window_api.GetActiveWindow.restype = wintypes.HWND
        window_api.GetClientRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
        window_rect = wintypes.RECT()
    except (ImportError, AttributeError, OSError):
        window_api = None
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutInitWindowPosition(window_x, window_y)
    glutCreateWindow(b"THE VEIL - Hunt of the Fallen | Features 1-9")

    if window_api:
        window_handle = window_api.GetActiveWindow()
    quadric = gluNewQuadric()

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__ == "__main__":
    main()
