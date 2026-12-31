# floorplan-3d

[![Floor plan in, 3D home out: a flat from above, some rooms furnished, the others still a plan](docs/plan-to-home.jpg)](https://shoebtamboli.github.io/floorplan-3d/)

Give your coding agent the floor plan of a flat or a whole house. Get back one HTML file you can walk through: every room furnished,
every light switch working, the real sun of your city coming through the windows.

**[Try it live](https://shoebtamboli.github.io/floorplan-3d/)**: walk through a 2, a 3 and a 4 BHK and a whole house in your browser, nothing to install.
The live homes were made with an earlier version: measurements, finishes, empty rooms, the town outside and whole buildings came after that.

![Watch it build: the walls rise out of the plan, the rooms are furnished one after the other, and you land inside](docs/build.gif)

This is **Watch it build**, a button in every home. There is also [a video](docs/walkthrough.mp4) (41 seconds) of a 2, a 3 and a 4 BHK,
made with an earlier version.

It is an [agent skill](https://code.claude.com/docs/en/skills): a folder with a `SKILL.md` that Claude Code, Codex or another agent reads and follows.
It runs on your own computer. Your plan is not uploaded by the skill, though the agent you use does read it.

**In the page:** walk with W A S D, by clicking the floor, or with a joystick on a phone. Switch lights on the wall. Open doors,
wardrobes and the fridge, turn on the TVs. Drag the clock and see where the sun falls on any day of the year. Look at the whole flat from above.
Or press **Start walkthrough** and be shown every room.

**Outside the window** a town goes about its day: an avenue with moving cars, buses and auto-rickshaws, gardens, towers and hills.

| By day | In the evening | From above |
|---|---|---|
| ![The living room by day](docs/day.jpg) | ![The kitchen in the evening](docs/night.jpg) | ![From above](docs/top.jpg) |

| Measurements | Finishes | Empty rooms |
|---|---|---|
| ![A card with the size of the living room and of its furniture](docs/measure.jpg) | ![The kitchen in other colours](docs/finishes.jpg) | ![The living room without furniture](docs/empty.jpg) |

- **Measurements:** how large a room is, in metres and feet, and how much floor the furniture leaves free. Click a sofa for its size.
- **Finishes:** three choices each for the kitchen cabinets, the kitchen counter and the floor.
- **Empty rooms:** one press takes out the furniture, curtains and pictures. What is built in stays.

| A whole house | Its stairs and lift | Its terrace |
|---|---|---|
| ![The house from outside](docs/house.jpg) | ![The stairs with the lift](docs/lift.jpg) | ![The terrace at night](docs/terrace.jpg) |

The house is invented: `examples/house`.

### A whole building

![Three towers at sunset, with planted balconies and a road in front](docs/tower.jpg)

From outside, by day, at sunset and at night. Point at a floor and it lights up, and a card says what is there. The agent draws the
building with you from pictures and a site plan: one tower, or a row of them with a garden and a pool. If you also have the plan
of a flat in it, a click on a floor flies you to the balcony and in, with the view from that height.

| Point at a floor | The pool |
|---|---|
| ![One floor of a tower glows at night, with a card beside it](docs/tower-floor.jpg) | ![The pool beside the towers](docs/tower-pool.jpg) |

This one is invented too: `examples/tower`.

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
3. It calculates the light. This is the slow part: about 15 to 20 minutes on an Apple M3 for a 2, 3 or 4 BHK, and about
   8 more for the empty rooms of a 2 BHK. A slower machine takes longer.
4. It builds `flat.html`, tests it and opens it.

A plan with printed room sizes works best. Without them, every size is an estimate.

To try it without a plan of your own, ask the agent to build `examples/2bhk`, `examples/house` or `examples/tower`.

## What it can and cannot do

- Flats with straight walls: 2, 3 and 4 BHK. No sloped ceilings or curved walls.
- Houses with several floors: a staircase you climb, a lift you ride, a terrace, and the house on its plot from outside.
  One kind of staircase: up on one side of a square well, across the back, down to the landing. Expect to go floor by floor
  with your agent, not one prompt.
- Buildings from outside: straight fronts, no curves. Expect several rounds with your agent. What the pictures do not show, such as
  the back or the heights, is an estimate, and the page says so. Do not publish a real building without the yes of its makers.
- One style: warm contemporary Indian. Ask the agent to change colours and furniture.
- The rules give a sound layout, not an interior designer. Expect to adjust a room or two.
- The view outside is invented.
- Tested on macOS with Apple silicon. Linux with an NVIDIA, AMD or Intel card should work but has not been tried. On Windows, try WSL.

## Credits and licence

MIT, see `LICENSE`. `engine/bkit.py` comes from the Blueprint skill, MIT, see `engine/bkit.LICENSE`. Plants, chair, wood, marble and
cloth are powered by [Poly Haven](https://polyhaven.com) (CC0); the wood and marble images in `engine/tex` are made from them.
The page uses [three.js](https://threejs.org) (MIT).
