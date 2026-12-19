"""The numbers every module shares. Metres; X east, Y towards the park, Z up.
From Jeonju.blend and the mm drawings, corrected where the film shows otherwise (see SPEC.md)."""

# Levels
L1, L1_CEILING = 0.0, 2.62
L2, L2_CEILING = 2.975, 6.10
ROOF, PARAPET = 7.10, 7.53
GROUND = -0.12  # courts, garage, pavement
ENTRY = -0.10  # the sunken entrance floor, one step below the oak
STUDY = 0.15  # the husband's study, one step above the entrance hall
WIFE_FLOOR, WIFE_CEILING = 3.875, 5.675

# Shell: outside faces. Walls are 0.25 thick: 0.12 of dark render outside, 0.13 of plaster inside.
T, SKIN = 0.25, 0.12

# Openings as (from, to, bottom, top)
LIVING_FRONT = (0.79, 4.74, 0.0, 2.35)
DINING_FRONT = (6.00, 10.26, 0.0, 2.35)
LIVING_BACK = (0.31, 4.75, 0.0, 2.42)
CLERESTORY = (0.57, 4.49, 4.67, 5.54)
HALL_SLIDING = (6.45, 9.66, 0.0, 2.36)  # y
HALL_TALL = (12.60, 13.80, 0.0, 2.34)  # y
HALL_STRIP = (5.98, 9.33, 4.53, 5.12)  # y, upstairs
STAIR_GLASS = (6.25, 10.42, 0.0, 2.44)  # y, crossed by the stair
ENTRANCE = (10.74, 11.82, ENTRY, 2.34)
STUDY_COURT = (13.50, 15.60, 0.92, 2.25)
ENTRY_NORTH = (10.56, 12.30, 0.55, 2.36)
L2_FRONT = [(7.45, 10.03, 4.30, 5.99), (11.79, 14.97, 5.27, 6.00), (16.89, 17.59, 3.70, 5.96)]
MASTER_COURT = (14.34, 16.74, 4.00, 5.52)
DAUGHTER_COURT = (14.46, 16.92, 4.08, 5.53)
WIFE_COURT = (8.50, 10.30, 4.45, 5.45)  # y
FAMILY_NORTH = (6.18, 8.70, 3.42, 5.63)
SON_NORTH = (9.84, 13.32, 4.15, 5.15)
DAUGHTER_NORTH = (14.25, 15.45, 3.95, 5.35)

# Stair: climbs south from y = 10.08 to 5.28 between x = 6.84 and 8.03
STEPS, RISE, GOING = 17, 0.175, 0.30
STAIR_X = (6.84, 8.03)
STAIR_FOOT, STAIR_HEAD = 10.08, 5.28
