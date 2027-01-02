# Changelog

Versions count as major.minor.patch: something you rely on changed, something new, something fixed.

## 0.4.0 (2027-01-02)

- **A new name:** floorplan-3d is now beforebricks. Install it again with `npx skills add Shoebtamboli/beforebricks` and remove
  the old one, or your agent has both. The old links still work.

## 0.3.1 (2026-12-31)

- **An example building:** `examples/tower`, three invented towers with a garden and a pool.
- **Fixed:** a house did not open when all lamps of its terrace or balcony are furniture: the empty rooms got broken light
  numbers. Pack it again; no new light is needed.
- **Fixed:** in a house the furniture came back when you emptied the rooms from the staircase or the terrace and walked in.
  `web/rebuild.py` puts this into a page you already have.
- **Fixed:** the phone test no longer depends on how fast the screen is.

## 0.3.0 (2026-12-31)

- **Measurements:** a button shows how large the room is, in metres and feet, how much floor the furniture takes and how
  much is left. Click a sofa, a bed or a table, or its name in the list, for its size. It works from above and on a phone.
- **A living view from a flat:** an avenue and a flyover with moving cars, buses and auto-rickshaws, gardens, houses, towers with
  balconies, hills on the horizon. The sun throws the shadows of the town; at dusk windows, street lamps and head lamps come on.
- **Finishes:** a button changes the kitchen cabinets, the kitchen counter and the floor, three choices each.
- **Empty rooms:** one press takes out the furniture, curtains and pictures. What is built in stays. The empty flat has light of
  its own, so no shadow of a sofa is left on the floor; you can walk where it stood, and Measurements counts what is there.
- **A whole building:** describe a tower in one file and get a page to turn around it, by day, at sunset and at night. Point at
  a floor and it glows, its lamps come on and a card says what is there. Behind every window is a room, without building one.
  Click it and you fly to the balcony and into the flat, with the view from that floor. A row of towers with a garden and a pool
  is one description more.
- **An opening shot:** the flat plan fills with colour, then you come down through the open ceiling into the living room, before
  the window at sunset. Eight seconds; any tap or key skips it. Not for who asks the computer for less motion.
- **A flat opens at sunset**, with a narrower lens. Sheer curtains are see-through.
- **A living room somebody lives in:** a blanket over the sofa, a tray with a candle, dried flowers, two more plants.

## 0.2.0 (2026-12-27)

- **Watch it build:** a button plays about half a minute: the plan lies flat, the walls rise out of it, the rooms are
  furnished one after the other, and you land inside. In a house it shows the floor you are on.
- **A kitchen that looks used:** a gas hob with grates and knobs, a steel chimney up to the ceiling, a sink with a bowl
  and a drain, a fridge with seals and handles, a pressure cooker, kettle, fruit, soap and a cloth.
- Steel, brass and dark glass in a kitchen reflect the room itself.
- Every room has its own dice: changing one no longer makes the light of the others out of date.

## 0.1.1 (2026-12-27)

- **Walkthrough button:** the page walks slowly through every room by itself, up the stairs too. Drag to look
  around meanwhile; walk or press Stop to take over.
- The model of a floor can be a file next to the page.

## 0.1.0 (2026-12-26)

The first numbered version.

- **Flats:** a floor plan in, a walkable 3D flat out, in one HTML file. Furniture, doors, lights and
  baked daylight. Examples: 2, 3 and 4 BHK.
- **Houses:** several floors joined by stairs and a lift, a roof terrace, and the outside with its plot,
  wall, gates and roads. Example: an invented house.
- **Fixed:** no thin line of sun any more where a wall meets a slab.
- **Install:** `npx skills add Shoebtamboli/floorplan-3d`, later `npx skills update`.
