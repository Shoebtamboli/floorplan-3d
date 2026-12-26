"""The furniture of the terrace, by hand. The other floors are furnished by rule."""

for corner in [(0.55, -0.55), (10.75, -4.70), (0.55, -8.65)]:
    plant("potted_plant_01", *corner, 1.1)

# lounge, its back to the closed wall
sofa((1.60, -0.30), "N", 2.10, 0.90, "flax", [(-0.70, 0.44, "olive", 0.10), (0.70, 0.44, "terra", -0.10)])
plan_box("rug", 0.35, -3.40, 2.95, -1.00, 0.004, 0.016, "jute")
disc("coffee", 1.60, -2.10, 0.38, 0.30, 0.345, "trav", 0.014)
lathe("coffee", 1.60, -2.10, [(0.15, 0.0), (0.15, 0.30)], "walnut")
lounge_chair(3.05, -2.10, -90, "mush")
lamp_string("Terrace", 0.35, 3.60, -3.70)

# under the sunshade, at the glass
disc("table", 9.00, -1.90, 0.55, 0.72, 0.76, "walnut", 0.012)
sunshade(9.00, -1.90)
for x, y, face in ((8.25, -1.90, "E"), (9.75, -1.90, "W"), (9.00, -2.65, "S"), (9.00, -1.15, "N")):
    dining_chair(x, y, face)
lantern("Terrace", 9.25, -1.75, 0.76, 0.08, 14)

swing((2.20, -8.80), "S")
planter(3.85, -7.90, 4.30, -6.60)
for x in (9.10, 10.30):
    lounger((x, -8.75), "S")
for x, y in ((3.90, -4.60), (8.50, -5.50), (3.40, -0.55), (7.00, -0.55)):
    lantern("Terrace", x, y)

FOCUS["Terrace"] = (2.0, -2.2)
SPOTS["Terrace"] = ([], 0)  # no ceiling to put a lamp into
