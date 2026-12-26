// needs lib.js in front: every room from its landing spot; LAMPS and HOUR are filled in by check.sh
shot(
  Object.keys(FLAT.scene.rooms).map((r) => ({ r, h: HOUR, lamps: LAMPS })),
  4,
)
