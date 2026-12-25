# floorplan-3d

Give your coding agent the floor plan of a flat. Get back one HTML file you can walk through: every room furnished,
every light switch working, the real sun of your city coming through the windows.

It is an [agent skill](https://code.claude.com/docs/en/skills): a folder with a `SKILL.md` that Claude Code, Codex or another agent reads and follows.
It runs on your own computer. Your plan is not uploaded by the skill, though the agent you use does read it.

**In the page:** walk with W A S D, by clicking the floor, or with a joystick on a phone. Switch lights on the wall. Open doors,
wardrobes and the fridge, turn on the TVs. Drag the clock and see where the sun falls on any day of the year. Look at the whole flat from above.

## Install

You need [Blender 5+](https://www.blender.org/download/) with `blender` on your PATH, [Node 22+](https://nodejs.org), Python 3, and Chrome for the tests.

**Claude Code**

```bash
git clone https://github.com/Shoebtamboli/floorplan-3d ~/.claude/skills/floorplan-3d
bash ~/.claude/skills/floorplan-3d/setup.sh --install
```

**Codex**

```bash
git clone https://github.com/Shoebtamboli/floorplan-3d ~/.codex/skills/floorplan-3d
bash ~/.codex/skills/floorplan-3d/setup.sh --install
```

**Any other agent:** clone it anywhere and tell the agent to read `SKILL.md` in that folder and follow it.

`setup.sh` without `--install` only tells you what is missing. With it, about 180 MB are fetched: three.js, three Python packages,
and plants, a chair and surfaces from Poly Haven, kept in `~/.blueprint`.

## Use

Start a new session in an empty folder, attach your plan and say:

> Make a 3D walkthrough of my flat from this plan. It is in Pune and the living room balcony faces south.

1. The agent reads the plan and **draws it back to you**. Check the sizes; everything after depends on them.
2. It furnishes the rooms and shows you quick pictures. Say what to change.
3. It calculates the light. This is the slow part: up to an hour or so for a large flat on an Apple M3, longer on slower machines.
4. It builds `flat.html`, tests it and opens it.

A plan with printed room sizes works best. Without them, every size is an estimate.

## What it can and cannot do

- Flats on one level with straight walls: 2, 3 and 4 BHK. No stairs, sloped ceilings or curved walls.
- One style: warm contemporary Indian. Ask the agent to change colours and furniture.
- The rules give a sound layout, not an interior designer. Expect to adjust a room or two.
- The view outside is invented.
- Tested on macOS with Apple silicon. Linux with an NVIDIA, AMD or Intel card should work but has not been tried. On Windows, try WSL.

## Look inside

| | |
|---|---|
| `SKILL.md` | the steps the agent follows |
| `engine/` | Blender: plan checker, shell, furniture, furnishing rules, light |
| `web/` | the page (three.js), the packer and the tests |
| `examples/` | three plans: 2 BHK, 3 BHK (furniture placed by hand) and 4 BHK |

To try it without a plan of your own, ask the agent to build `examples/2bhk`.

## Credits and licence

MIT, see `LICENSE`. `engine/bkit.py` comes from the Blueprint skill, MIT, see `engine/bkit.LICENSE`. Plants, chair, wood, marble and
cloth are powered by [Poly Haven](https://polyhaven.com) (CC0); the wood and marble images in `engine/tex` are made from them.
The page uses [three.js](https://threejs.org) (MIT).
