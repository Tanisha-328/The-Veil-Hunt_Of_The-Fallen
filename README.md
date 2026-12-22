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
| E | Use nearby travel/escape rift or enter/leave the mechanical lock |
| J / L | Rotate selected puzzle ring anticlockwise / clockwise |
| K | Select next ring |
| F | Deploy/retract shield in Levels 2 and 3 |
| Q | Resist possession; eight presses release the player |
| Window close / Alt+F4 | Exit |

Movement and aiming use GLUT press/repeat events. Mouse movement does not aim. Repeated fire inputs obey the weapon's firing delay. The HUD shows puzzle controls during interaction, Q during possession, and teaches F when mouth projectiles first become relevant.

## How to Play

Use WASD to move and the arrow keys to place the crosshair on a target. Click or press Space to shoot, switch between pistol and flare gun with 1/2, and press R when ammunition runs low. The ammunition display is **loaded/reserve**; reloading transfers reserve rounds into the selected weapon.

1. **Survive / Fallen Hawkins:** two Demobats approach together from the start. Defeat five in total along the low abandoned storefronts. Bats dive and recover with brief lateral movement while facing you, separate from each other, and follow if you move away. Aim at their central bodies and keep moving between attacks. Once the tear opens, follow the abandoned street north and press E nearby.
2. **Break Through / The Upside Down:** follow the pale trail and HUD bearing through a black-and-crimson wasteland. Its actual playable bounds are **x -1000 to 1000, y -900 to 2450**, about 2.6 times the previous area. Encounter **eight Demogorgons before the lock**, in controlled waves of **1, 1, 2, 1, 1 and 2**, starting in the southern approach and continuing toward the forecourt. **No Demobats appear in Level 2**, including boss summons. Demogorgons pursue aggressively, hold a readable combat distance, telegraph short claw lunges, and recover afterward. Sidestep lunges and dodge, interrupt or shield their mouth bolts. Restore the laboratory lock and bridge, then confront Vecna beyond the bridge and force him to retreat. The northern tear is at (0, 2200).
3. **Escape / Vecna's Final Domain:** after clearing Level 2, solving the lock, and forcing Vecna to retreat, cross the northern tear. Vecna advances, casts psychic attacks, uses close strikes, changes phases, and summons at most two living creatures at a time. Fire during vulnerability windows. Defeating him reveals **three rift anchors** and restores ammunition. Shoot their crimson cores, then reach the separate blue-grey escape rift and press **E within 45 seconds**. Only escaping awards victory; a closed rift means game over.

Waves and first visits to dimensions provide modest health/ammunition recovery. Marked supply crates replenish low pistol ammunition and a little health, with a 20-second cooldown. The flare gun is particularly effective against bats and living vines. The ending's escape rift is inside Level 3's movement bounds, separate from ordinary travel gateways.

**Practical tips:** track bat bodies during approach or lateral recovery; their short dives stop clear of the camera. Bats have 65 HP and take three pistol hits or one flare; Demogorgons have 150 HP (175 for elites) and take six/seven pistol hits or three flares. Reload between encounters, strafe instead of standing through a claw windup, and deploy F before a bolt reaches you. Use the HUD bearing if you leave the trail; blue-grey crystals restore shield energy. Health reaching zero or missing the collapse deadline loses the game. Escape through the final rift to win; **R after either ending restarts the entire game**.

## Mechanical lock

The lock is directly before the laboratory's sliding door, in the forecourt at **(0, 1170)**. The HUD leads to its approach; press E when the interaction prompt appears. Inspection is available before combat is complete. A fixed view frames all three rings, pauses combat, and preserves the player's position and aiming direction.

Use J/L to rotate and K to select. The brass outline highlights the selected ring; pale markers and an **OK** label confirm each completed alignment. A central hub connects the three rings. The clue is visible immediately: **"North faces home. The reflection points South. Escape lies East."**

<details>
<summary>Puzzle solution</summary>

Outer **North**, middle **South**, inner **East**. Align all three markers and wait for the rings to finish turning.

</details>

Solving awards 300 points once, slides open the door, and extends the bridge over time. Walk around the console along the left-hand marked path, return to the centre of the door, then cross the bridge. The gap remains impassable until extension finishes. Vecna and the final tear still require the combat objective.

## Shield, crystals, and attacks

Press F to deploy orbiting shield panels. They intercept **both Demogorgon mouth bolts and Vecna's psychic projectiles**, spend durability, react to impacts, and shatter at zero. Maximum durability is 100; the final blocked hit protects you even if it breaks the shield. Melee attacks bypass it, and retracting removes protection immediately. It retracts during puzzle interaction and dimensional transitions.

Floating blue-grey crystals on the Level 2/3 combat routes restore up to 25 durability automatically when approached. Each is collected once; full durability leaves it available for later. Restart resets every crystal and the shield.

- **Health:** reduced by melee and unblocked projectile hits; zero means death.
- **Shield durability:** spent blocking projectiles; crystals restore it.
- **Corruption:** unblocked psychic hits, bat strikes and Vecna's final-phase influence build it. Mouth bolts do not add corruption. Reaching 100 triggers possession and levitation: movement and shooting are restricted, the camera pulls back, and the HUD counts eight Q presses. Resistance releases the player; height and camera recover smoothly. The shield blocks projectile corruption, but cannot prevent melee, vines or proximity influence.

## Living vines and the ending

Five living vines are shared across Levels 2 and 3. They grow toward approaching players, bend, and can constrict and damage them. Keep clear or select **2**, aim at a visible vine segment, and fire a flare. Pistol bullets cannot burn vines. Destruction immediately releases a trap and clears its collision, followed by a falling animation. An undestroyed vine releases its hold after 2.2 seconds and rests briefly, allowing escape even without flares. Vecna can awaken nearby vines during later phases; alternate routes remain available.

Rift anchors become damageable only after the final boss dies. Each takes four pistol hits or two flare hits. The third anchor starts the collapse, falling fragments and shrinking escape rift. Follow the HUD bearing south to the rift at **(0, -245)** and press E nearby. Restart resets every enemy, puzzle, crystal, vine, possession state, anchor and ending timer.

Scores: Demobat 150, Demogorgon 100, puzzle 300, vine 50, final Vecna defeat 1,000, each anchor 200, escape 500. The required path totals **3,950**, plus destroyed vines and optional summoned enemies.

## Scope and graphics restrictions

All nine features are integrated: (1) first-person combat/weapons, (2) Demogorgon/Demobat AI, (3) Vecna's three health phases, (4) dimensional gateways, (5) mechanical rings/door/bridge, (6) shield/crystals, (7) possession/levitation/resistance, (8) living vines/traps, and (9) anchors/collapse/final escape. Member 03's event systems were adapted into the current game; the older standalone executable remains in Git history.

Every OpenGL/GLU/GLUT function is restricted to the **36 explicitly called functions in the faculty Lab 03 template**, with the original five callbacks. No lighting, blending, fog, textures, shaders, model loaders, or extra input callbacks are used. Geometry colours and coarse drawing order supply depth; some overlap artefacts remain under this restriction. The window is fixed at 1000 x 800. Native graphics drivers/freeglut are required; this is a desktop game.
