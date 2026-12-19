# 깊은마당집 — production notes

Goal: photographs and a walk-through of this house that a client would take for the real building
and pay for. The reference is the film (stills in REF below); the old drawings are only estimates.
Judge every picture you make the way an architectural photographer would: is it a photograph?

## How it is built
- `house/lib.py` building blocks, `house/mats.py` finishes, `house/plan.py` shared numbers,
  `house/arch.py` the building (done), `house/cameras.py` viewpoints, `shot.py` renders.
- Each module is `house/<name>.py` with `build()`. It adds objects to collections through lib
  (`'L1/Living'`, `'L2/Daughter'`, `'Site/Planting'` ...: first part is one of Site, L1, L2, Shell, Roof, Light).
- Metres. X east, Y north (park), Z up. South = road. L1 floor 0, L2 floor 2.975, ground outside -0.12,
  entrance hall -0.10, study +0.15.
- UVs are in metres and are made by lib. Use `mat('name')` finishes; a new one goes in your own
  module's table via `mats.SCANS.update({...})` / `mats.PLAIN.update({...})` at import, never by
  editing mats.py (others are working in it). Same for `CAMERAS.update` : add extra viewpoints in your module.
- Edit only your own files. If arch.py or lib.py is wrong for you, say so in your report; work around it.
- Scans: `assets/<id>/`, list in `assets.json`. `place('fern_02', (x, y, z), 'Site/Planting', turn=40, scale=1.1)`;
  `asset_parts(id)` names the pieces of a set; `center=True` re-centres one piece.

## Rendering
`"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P shot.py -- --modules arch,ground,living --cam living --res 960x600 --spp 48 --out living/a.png 2>&1 | grep -E "Error|File|line|saved"`
- Pictures land in `out/`. Write yours to `out/<module>/`. `ground` stands in for `site` when you do not need the garden.
- `--eye x,y,z --look x,y,z --fov 60` for close-ups: LOOK AT YOUR DETAILS from 1 m away, then as a whole.
- `--light day|morning|soft|dusk`, `--ev`. One render uses the graphics card at a time; others queue
  (out/gpu.lock). It is a 6 GB card shared by six of you: 960x600 at 48 spp while working, at most 1600x1000 at 128 spp to
  finish. Never start renders in the background. Never kill a process you did not start.
- Read the PNG with the Read tool, and the matching film still, and compare honestly. Iterate at least five times.

## Standards
- No floating, intersecting or z-fighting pieces. Things rest on surfaces. Real sizes.
- Bevels on every edge a hand could touch (lib does 1.5 mm by default); thickness on everything.
- Nothing perfectly repeated: vary turn, tone (tint), spacing. Lived-in but tidy, as before a photo shoot.
- Brightness comes from daylight plus a few warm lamps (`area_light`, `spot_light`, `point_light`, 2700-3000 K, few watts: a
  downlight is 4-8 W here, an LED strip 6-12 W per metre, in collection `Light/<module>`).
- No brand names or logos, no likeness of real people. Art on the walls is our own: draw it in code
  (numpy/PIL into `made/art/`), in the spirit and colours of the film's, not a copy. Generic furniture
  designs, not named designers' pieces copied in detail.
- Weight: the web viewer reuses this geometry. Keep a module under ~400k triangles, not counting
  `scatter`/`gravel` copies and scans. Objects only worth having in the photographs: `o['web'] = 'skip'`.
- Code: plain, short, commented where a number comes from the film. Seeds fixed, so that builds repeat.

## REF: film stills
Folder: kept on the maker's computer only, not in this repository (2x2 sheets; for reference only, never as textures)
- exterior.jpg: car port with fluted pier, road-side aerials, gate and white sectional shutter
- flutes_court.jpg: scalloped wall top, entrance court with long pavers in black gravel, pale flush store doors, steel canopy
- court_livingwindow.jpg: aerial into the court, shrubs/boulders/stepping stones by the triangular stair window, court looking east, living room against the back garden
- entrance_study_hall.jpg: entrance and study shelves, low light, study desk at its window, hall end with tall window and flush closets
- hall_living.jpg: mountain painting, the hall looking south with the slanted stair wall, dining corner and sofa back, TV wall
- skylight_tvwall.jpg: beams and slots of the light well, slate panels with the television, rough cream render above
- kitchen.jpg: steel island and tap, cream folding doors with black edge strips, steel niche with range and louvred hood
- stucco_stair.jpg, family_wifestudy.jpg, tunnel_son_daughter.jpg, daughter_vanity.jpg, aerial2_master_deck_model.jpg
- plans: ../pdf/Jeonju-mm-02.png (ground floor), ../pdf/Jeonju-mm-03.png (upper floor), ../pdf/Jeonju-mm-01.png (site)

## What the film corrects in the drawings
- The study's window faces the court (south wall, x 13.5-15.6), its shelves fill the east wall; the assumed north window is gone.
- West end of the hall is open up to the tall window (y 12.6-13.8); flush cream closets stand on its north side (front at y = 13.95).
- The stair climbs south; under its slope the hall is open to the court through a triangle of glass.
- Living room: double height; daylight from a high north window falls between three deep beams.
- Front yard: timber deck by the house, boulders and slim trees against the ribbed wall. Back garden: grey stones and multi-stem trees.

## White balance and shared names (added in round 2)
- Cameras take `wb`, the colour temperature that is to look white (6500 = none, lower = cooler picture). `--wb` and `--sky` try values.
- `--cam` also accepts the viewpoints that modules add with `CAMERAS.update`.
- Finish names are shared by all modules. A name defined both in SCANS and in PLAIN stops the build; give your own finishes your module's prefix.
