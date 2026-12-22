# THE VEIL - Hunt of the Fallen

A procedural 3D survival-horror shooter inspired by Stranger Things. Clear fallen Hawkins, survive the Upside Down, unlock the laboratory route, defeat Vecna, and escape his collapsing dimension. The single playable entry point is **`veil_features_1_2_3_reference_scene.py`**.

## Run on Windows / VS Code

Use 64-bit Python 3.10 or newer, an OpenGL-capable graphics driver, PyOpenGL, and a matching GLUT/freeglut runtime. Tested locally with Python 3.14 and PyOpenGL 3.1.10.

Open the repository folder in VS Code and run these commands in its PowerShell terminal:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe veil_features_1_2_3_reference_scene.py
```

Select `.venv\Scripts\python.exe` with **Python: Select Interpreter** if using VS Code's Run button. No textures, assets, absolute paths, or additional Python packages are required.

If `glutInit` is unavailable, install the **same architecture** freeglut runtime as Python. Obtain it through the [freeglut project's Windows package links](https://freeglut.sourceforge.net/), put its DLL directory on `PATH`, and restart the terminal. For a session-local path, use `$env:PATH = "C:\path\to\freeglut\bin;" + $env:PATH`. PyOpenGL also supports its packaged `OpenGL\DLLS` runtime location. See [PyOpenGL installation](https://pyopengl.sourceforge.net/documentation/installation.html).

## Controls

| Input | Action |
| --- | --- |
| W / A / S / D | Move forward / left / backward / right |
| Arrow keys | Turn and aim vertically |
| Left mouse button / Space | Fire |
| 1 / 2 | Pistol / flare gun |
| R | Reload; restart after death or victory |
| E | Use the Hawkins gateway/escape rift or enter/leave the mechanical lock |
| J / L | Rotate selected puzzle ring anticlockwise / clockwise |
| K | Select next ring |
| F | Deploy/retract shield in Levels 2 and 3 |
| Q | Resist possession; eight presses release the player |
| Window close / Alt+F4 | Exit |

Movement and aiming use GLUT press/repeat events. Mouse movement does not aim. Repeated fire inputs obey the weapon's firing delay. The HUD shows puzzle controls during interaction, Q during possession, and teaches F when mouth projectiles first become relevant.

## How to Play

Use WASD to move and the arrow keys to place the crosshair on a target. Click or press Space to shoot, switch between pistol and flare gun with 1/2, and press R when ammunition runs low. The ammunition display is **loaded/reserve**; reloading transfers reserve rounds into the selected weapon.

1. **Survive / Fallen Hawkins:** two Demobats approach together from the start. Defeat five in total along the low abandoned storefronts. Bats dive and recover with brief lateral movement while facing you, separate from each other, and follow if you move away. Aim at their central bodies and keep moving between attacks. Once the tear opens, follow the abandoned street north and press E nearby.
2. **Break Through / The Upside Down:** follow the pale trail and HUD bearing across the expanded black-and-crimson wasteland (**x -1000 to 1000, y -900 to 2450**). Defeat **eight Demogorgons**, with six along the southern route and two elites beyond the bridge. Waves contain at most two active attackers. **No Demobats or Vecna appear in Level 2.** Solve the three-ring lock, wait for the actual door and bridge to open, let the cabinet slide aside and walk straight through the entrance across the bridge. Clear the northern encounters and follow the route to its end (y 2280). Entry to Level 3 is automatic: no second portal or E press. Health, ammunition, shield durability and collected crystals carry over unchanged.
3. **Escape / Vecna's Final Domain:** enter a larger arena (**x -375 to 375, y -450 to 465**) with a short protected introduction and one huge Vecna. This is a single consistent boss fight with **no health phases**. Destroy the **three crimson anchors during combat** to reduce his protection and lengthen recovery windows; both guns damage their cores. Dodge psychic bolts, shield incoming fire, keep out of claw range and attack during his recovery. Flares deal more damage, but active anchors prevent a permanent kill. Only **all three anchors destroyed plus Vecna defeated** starts the **45-second collapse**. Reach the blue-grey escape rift at **(0, -365)** and press **E** before time expires.

Cleared waves and the first Hawkins gateway crossing provide modest health/ammunition recovery. Maximum player health is **150**. Marked supply crates replenish low pistol ammunition and a little health, with a 20-second cooldown. The flare gun is particularly effective against bats and living vines. The ending's escape rift is inside Level 3's movement bounds, separate from ordinary travel gateways.

**Practical tips:** track bat bodies during approach or lateral recovery; their short dives stop clear of the camera. Bats have 65 HP and take three pistol hits or one flare; Demogorgons have 125 HP (150 for elites) and take five/six pistol hits or two/three flares. Reload between encounters, strafe instead of standing through a claw windup, and deploy F before a bolt reaches you. Use the HUD bearing if you leave the trail; blue-grey crystals restore shield energy. Health reaching zero or missing the collapse deadline loses the game. Escape through the final rift to win; **R after either ending restarts the entire game**.

## Mechanical lock

The lock is directly before the laboratory's sliding door, in the forecourt at **(0, 1170)**. The HUD leads to its approach; press E when the interaction prompt appears. Inspection is available before combat is complete. A fixed view frames all three rings, pauses combat, and preserves the player's position and aiming direction.

Use J/L to rotate and K to select. The brass outline highlights the selected ring; pale markers and an **OK** label confirm each completed alignment. A central hub connects the three rings. The clue is visible immediately: **"North faces home. The reflection points South. Escape lies East."**

<details>
<summary>Puzzle solution</summary>

Outer **North**, middle **South**, inner **East**. Align all three markers and wait for the rings to finish turning.

</details>

Solving awards 300 points once, slides open the door, and extends the bridge over time. The cabinet and its collider slide aside with the door. Walk straight through the cleared entrance and across the bridge. The gap remains impassable until extension finishes. The northern boundary opens only after all eight Demogorgons are defeated; the puzzle never teleports the player.

## Shield, crystals, and attacks

Press F to deploy orbiting shield panels. They intercept **both Demogorgon mouth bolts and Vecna's psychic projectiles**, spend durability, react to impacts, and shatter at zero. Maximum durability is 100; the final blocked hit protects you even if it breaks the shield. Melee attacks bypass it, and retracting removes protection immediately. It retracts during puzzle interaction and Hawkins gateway travel.

Floating blue-grey crystals on the Level 2/3 combat routes restore up to 25 durability automatically when approached. Each is collected once; full durability leaves it available for later. A prominent temporary **+25 SHIELD ENERGY** message (or the actual smaller recovery near the cap) confirms collection. Restart resets every crystal and the shield.

- **Health:** reduced by melee and unblocked projectile hits; zero means death.
- **Shield durability:** spent blocking projectiles; crystals restore it.
- **Corruption:** unblocked psychic hits, bat strikes, Vecna's psychic grip and proximity influence build it. Mouth bolts do not add corruption. Reaching 100 triggers possession and levitation: movement and shooting are restricted, the first-person camera rolls and sways, and the HUD counts eight Q presses. Eight Q presses release the player; height and camera recover smoothly. Attacks pause during possession, followed by a brief protected recovery so a trapped player cannot suffer unavoidable chained damage. The shield blocks projectile corruption, but cannot prevent melee, vines or proximity influence.

## Living vines and the ending

Six living vines are shared across Levels 2 and 3. They grow toward approaching players, bend, and can constrict and damage them. Keep clear or select **2**, aim at a visible vine segment, and fire a flare. Pistol bullets cannot burn vines. Destruction immediately releases a trap and clears its collision, followed by a falling animation. An undestroyed vine releases its hold after 2.2 seconds and rests briefly, allowing escape even without flares. Vecna awakens visible vines during psychic grip and possession; alternate routes remain available.

Rift anchors are visible and damageable throughout the final fight. Each takes four pistol hits or two flare hits, sheds fragments when destroyed and weakens Vecna. With 0/1/2/3 anchors broken, his post-attack vulnerability lasts **1/1.5/2/2.5 seconds** and he receives **45/60/75/90%** of weapon boss damage. Pistol hits deal **11.25/15/18.75/22.5**; flares deal **36.5625/48.75/60.9375/73.125**. Vecna has 300 HP and remains at 1 HP while any anchor survives. Invulnerability still blocks both guns. Destroying the third anchor alone never starts collapse. Once both objectives are complete, follow the urgent timer and bearing south to escape. Restart resets every enemy, puzzle, crystal, vine, possession state, anchor and ending timer.

Scores: Demobat 150, Demogorgon 100, puzzle 300, vine 50, final Vecna defeat 1,000, each anchor 200, escape 500. The required path totals **3,950**, plus destroyed vines and optional summoned enemies.

## Scope and graphics restrictions

All nine features are integrated: (1) first-person combat/weapons, (2) Demogorgon/Demobat AI, (3) Vecna's final boss AI, (4) dimensional gateways, (5) mechanical rings/door/bridge, (6) shield/crystals, (7) possession/levitation/resistance, (8) living vines/traps, and (9) anchors/collapse/final escape. Member 03's event systems were adapted into the current game; the older standalone executable remains in Git history.

Every OpenGL/GLU/GLUT function is restricted to the **36 explicitly called functions in the faculty Lab 03 template**, with the original five callbacks. No lighting, blending, fog, textures, shaders, model loaders, or extra input callbacks are used. Geometry colours and coarse drawing order supply depth; some overlap artefacts remain under this restriction. On Windows, the window fills the available desktop work area with a small border, preserving the title bar and taskbar. Native client-size polling keeps perspective, viewport, crosshair and HUD aligned when resized; no additional GLUT callbacks are registered. True GLUT fullscreen is unavailable under the faculty whitelist. Other platforms fall back to the original 1000 x 800 window. Display/DPI combinations still need checking on the faculty PC. Native graphics drivers/freeglut are required; this is a desktop game.
