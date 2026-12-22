# THE VEIL - Hunt of the Fallen

A procedural 3D survival-horror shooter inspired by Stranger Things. Clear fallen Hawkins, cross into its corrupted mirror, unlock Hawkins Laboratory, and confront Vecna. The playable entry point is **`veil_features_1_2_3_reference_scene.py`**.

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
| E | Use nearby rift or enter/leave the mechanical lock |
| J / L | Rotate selected puzzle ring anticlockwise / clockwise |
| K | Select next ring |
| F | Deploy/retract shield in Levels 2 and 3 |
| Window close / Alt+F4 | Exit |

Movement and aiming use GLUT press/repeat events. Mouse movement does not aim. Repeated fire inputs obey the weapon's firing delay.

## Progression

1. **Fallen Hawkins:** defeat five Demobats in controlled waves. Aim at their bodies during approaches and brief recovery pauses. Once the tear opens, follow the abandoned street north and press E nearby.
2. **The Upside Down:** explore the entrance streets, laboratory outskirts, and northern passage. Follow ground chevrons, HNL signs, and the HUD's direction/distance cue. Eight combat threats appear as you advance: seven faster Demogorgons and one Demobat. Demogorgons telegraph mouth bolts; dodge, interrupt the windup by shooting, or shield them.
3. **Vecna's Final Domain:** after clearing Level 2, solving the lock, and forcing Vecna to retreat, cross the northern tear. Vecna advances, casts psychic attacks, uses close strikes, changes phases, and summons at most two living creatures at a time. Fire during the displayed vulnerability windows. Defeat him for victory and the final score.

Waves and first visits to dimensions provide modest health/ammunition recovery. Marked supply crates replenish low pistol ammunition and a little health, with a 20-second cooldown, so ammunition exhaustion has a recovery route. The flare gun is particularly effective against bats and can destroy the existing stationary vine barriers.

## Mechanical lock

The lock is directly before the laboratory's sliding door, in the forecourt at **(0, 850)**. The HUD leads to its approach; press E when the interaction prompt appears. Inspection is available before combat is complete. A fixed view frames all three rings, pauses combat, and preserves the player's position and aiming direction.

Use J/L to rotate and K to select. Cardinal labels and the alignment count show progress. The archive clue appears after a brief inspection: copy Hawkins' record while reversing the middle direction in the mirror world.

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
- **Corruption:** tracked separately for psychic exposure. Mouth bolts do not add corruption. Full possession/levitation remains Member 03's integration work.

Scores: Demobat 150, Demogorgon 100, puzzle 300, final Vecna defeat 1,000. The required path totals 2,900 before optional summoned-enemy kills.

## Scope and graphics restrictions

Features 1-6 are implemented: first-person combat/weapons, creature AI, Vecna's three health phases, dimensional transformation, independent mechanical rings/door/bridge, and deployable shield/crystals. Member 03's possession, living-vine traps, and final rift destruction/escape are not claimed as complete.

The playable entry point restricts every OpenGL/GLU/GLUT function to the **36 explicitly called functions in the faculty Lab 03 template**, with the original five callbacks. No lighting, blending, fog, textures, shaders, model loaders, or extra input callbacks are used there. Geometry colours and coarse drawing order supply depth; some overlap artefacts remain under this restriction. The window is fixed at 1000 x 800. Native graphics drivers/freeglut are required; this is a desktop game, not a website. Other teammate prototypes are preserved separately.
