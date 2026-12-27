# floorplan-3d

[![Floor plan in, 3D home out: a flat from above, some rooms furnished, the others still a plan](docs/plan-to-home.jpg)](https://shoebtamboli.github.io/floorplan-3d/)

Give your coding agent the floor plan of a flat or a whole house. Get back one HTML file you can walk through: every room furnished,
every light switch working, the real sun of your city coming through the windows.

**[Try it live](https://shoebtamboli.github.io/floorplan-3d/)**: walk through a 2, a 3 and a 4 BHK and a whole house in your browser, nothing to install.

![Watch it build: the walls rise out of the plan, the rooms are furnished one after the other, and you land inside](docs/build.gif)

This is **Watch it build**, a button in every home. There is also [a video](docs/walkthrough.mp4) (41 seconds) of a 2, a 3 and a 4 BHK,
made with an earlier version.

It is an [agent skill](https://code.claude.com/docs/en/skills): a folder with a `SKILL.md` that Claude Code, Codex or another agent reads and follows.
It runs on your own computer. Your plan is not uploaded by the skill, though the agent you use does read it.

**In the page:** walk with W A S D, by clicking the floor, or with a joystick on a phone. Switch lights on the wall. Open doors,
wardrobes and the fridge, turn on the TVs. Drag the clock and see where the sun falls on any day of the year. Look at the whole flat from above.
Or press **Start walkthrough** and be shown every room.

| By day | In the evening | From above |
|---|---|---|
| ![The living room by day](docs/day.jpg) | ![The kitchen in the evening](docs/night.jpg) | ![From above](docs/top.jpg) |

| A whole house | Its stairs and lift | Its terrace |
|---|---|---|
| ![The house from outside](docs/house.jpg) | ![The stairs with the lift](docs/lift.jpg) | ![The terrace at night](docs/terrace.jpg) |

The house is invented: `examples/house`.

## Install

You need [Blender 5+](https://www.blender.org/download/) with `blender` on your PATH, [Node 22+](https://nodejs.org), Python 3, and Chrome for the tests.

Then one line, for Claude Code, Codex, Cursor and most other agents:

```bash
npx skills add Shoebtamboli/floorplan-3d
```

It asks which of your agents should get the skill. The first time you use it, the agent checks what is still missing and asks
before it fetches anything: about 180 MB with three.js, three Python packages, and plants, a chair and surfaces from
Poly Haven, kept in `~/.blueprint`. Later, `npx skills update` brings new versions.

<details>
<summary>Without the installer</summary>

Clone the repo into the skills folder of your agent, for Claude Code:

```bash
git clone --depth 1 https://github.com/Shoebtamboli/floorplan-3d ~/.claude/skills/floorplan-3d
```

For Codex use `~/.codex/skills/floorplan-3d`. For any other agent, clone it anywhere and tell the agent to read `SKILL.md`
in that folder and follow it. `bash setup.sh` in the folder says what is missing, `bash setup.sh --install` fetches it.

</details>

## Use

Start a new session in an empty folder, attach your plan and say:

> Make a 3D walkthrough of my flat from this plan. It is in Pune and the living room balcony faces south.

1. The agent reads the plan and **draws it back to you**. Check the sizes; everything after depends on them.
2. It furnishes the rooms and shows you quick pictures. Say what to change.
3. It calculates the light. This is the slow part: about 15 to 20 minutes on an Apple M3 for a 2, 3 or 4 BHK, more on a slower machine.
4. It builds `flat.html`, tests it and opens it.

A plan with printed room sizes works best. Without them, every size is an estimate.

To try it without a plan of your own, ask the agent to build `examples/2bhk` or `examples/house`.

## What it can and cannot do

- Flats with straight walls: 2, 3 and 4 BHK. No sloped ceilings or curved walls.
- Houses with several floors: a staircase you climb, a lift you ride, a terrace, and the house on its plot from outside.
  One kind of staircase: up on one side of a square well, across the back, down to the landing. Expect to go floor by floor
  with your agent, not one prompt.
- One style: warm contemporary Indian. Ask the agent to change colours and furniture.
- The rules give a sound layout, not an interior designer. Expect to adjust a room or two.
- The view outside is invented.
- Tested on macOS with Apple silicon. Linux with an NVIDIA, AMD or Intel card should work but has not been tried. On Windows, try WSL.

## Credits and licence

MIT, see `LICENSE`. `engine/bkit.py` comes from the Blueprint skill, MIT, see `engine/bkit.LICENSE`. Plants, chair, wood, marble and
cloth are powered by [Poly Haven](https://polyhaven.com) (CC0); the wood and marble images in `engine/tex` are made from them.
The page uses [three.js](https://threejs.org) (MIT).
