# 깊은마당집: the web viewer

A page that opens by double-clicking `index.html`, without a server or the internet. 사진 투어 (path-traced
panoramas), 자유 보행 (the house in real time with baked light), 전체 모형, 사진, 안내.

## Make it

Once: `npm install` in the folder above this one (inside the LecoRoom repository its packages are used). Then, from that folder:

    node web/make.mjs draft     # to look at; out/web-draft/
    node web/make.mjs final     # to hand over; out/web-final/

Hand over the whole folder `out/web-final/`.

| | draft | final |
|---|---|---|
| lightmaps | 62 texels per metre indoors, 96 samples | 80 texels per metre, 192 samples |
| reflections | 1024 x 512, 64 samples | 1024 x 512, 256 samples |
| panoramas | 1536 x 768, 64 samples | by day 6144 x 3072, at dusk 4096 x 2048, 96 samples |
| hours | day | day and dusk |

## The whole final production, unattended

    node web/make.mjs final > out/web-final.log 2>&1              # a new start: builds the house as it is now
    node web/make.mjs final --resume > out/web-final.log 2>&1     # goes on with a run that was broken off

Nobody needs to watch it. It works in five steps, each in a Blender of its own: the geometry, then the
panoramas (they matter most; the page is packed right after them and is complete as a photo tour), then
the baked light, then the reflections, last the country beyond the model (`backdrop`). A step that fails is taken up again where it stopped, up to eight
times. Every finished panorama, lightmap and reflection is noted.

The house is built once and kept in `out/web-raw/final/house.blend`; `--resume` goes on with that very
house. So after any change in `house/` (except `stops.py`) start anew, without `--resume`. A stop that is
moved, or given another `ev` or `wb`, is photographed again by itself with `--resume --only panos`.

Time on this machine (RTX 2060, 6 GB), with the card to itself: geometry 8 min; panoramas by day 16 x 6 min
= 1 h 40; panoramas at dusk 16 x 3 min = 50 min; light 25 min and reflections 8 min for each hour; packing
2 min. **All: about 3 h 50. With `--lights day` only: about 2 h 25.** It shares the card with `shot.py`
and `final.py` through `out/gpu.lock`, one picture at a time, and takes as much longer. Memory is nearly
full during the large panoramas: close other programs that use the card.

Where a command may not run longer than a few minutes, add `--minutes 8`: it then stops between two pieces
of work (exit code 3) and is called again with `--resume` until it ends with 0.

After a new final light look at the walls for stray dark and bright texels (the denoiser leaves a few). `heal.py` fills the
places listed in it; the list belongs to the light of 19 Dec 2026. Then `node web/make.mjs final --pack`.

Parts of it:

    node web/make.mjs draft --pack                    # nothing new from Blender: pack and bundle again
    node web/make.mjs draft --modules arch,ground     # some modules only
    node web/make.mjs draft --lights day,dusk
    node web/build.mjs out/web-draft                  # only the page (src/, index.html) has changed

The panoramas alone, and those of two stops:

    node web/make.mjs final --resume --only panos
    node web/make.mjs final --resume --only panos --lights day --pano-stops living,court

After a change of the conversion only (`export.py`, `soup.py`, `bake.py`), with the panoramas kept, as they show
the very same house: measure the kept house again, then everything that hangs on it. (Reflections and backdrop are
those of the house, and stay as well.)

    node web/make.mjs final --resume --again --only geometry
    node web/make.mjs final --resume --only light,probes,backdrop

Finished panoramas are photographed once more, although nothing has changed, with `--retake` beside `--pano-stops`.

Beside a job that fills the card, `--cpu` works on the processor alone and waits for nobody; `--quick` takes a
quarter of the samples. Both are for looking, not for handing over.

`--pano-res` and `--pano-spp` override their size and samples. `export.py` uses the same queue for the
graphics card as `shot.py` (`out/gpu.lock`).

Stills for the page 사진 are taken from `out/stills/` (made by `develop.py`), or from `out/final/` if that is
missing; `gallery.json` gives their order and titles, and `<name>-dusk` is titled by itself. Without any, the
page is left out. New stills need only `--pack`. The stops of the tour and the rooms (names, exposure, where reflections
are taken, which rooms are open to each other) are in `house/stops.py`.

## Look at it

    set CHROMIUM_PATH=...\chrome.exe
    node web/check.mjs out/web-draft out/web/shots living,kitchen,court 1600x900   # the cameras of house/cameras.py, timings
    node web/try.mjs out/web-draft out/web/try                                     # walks through every mode and says what fails

The other tools (`look.mjs`, `flight-check.mjs`, `live-check.mjs`) draw with the processor unless `--gpu` is given. Both of these take `--soft`: they then draw with the processor and take nothing from a busy graphics card. `try.mjs` then
only looks at the walk and the model, without walking about.

`check.mjs` stands exactly where `shot.py --cam` stands, so its pictures can be laid beside the Cycles ones.

## The PowerPoint (`slides/`)

Every next slide flies the drone to the next room. Each slide holds a content add-in that opens `slide.html` of the public
site; `slides/stops.json` says where the drone stops, its flight being the one of the page (`src/flight.js`).

    node web/slides/make.mjs out/web-publish day,dusk --again                # the slide page and a photograph of every stop
    python web/slides/deck.py out/web-publish https://<site>/slide "out/깊은마당집 파워포인트"   # the deck, the add-in, the installer
    node web/slides/check.mjs out/web-publish 4 --gpu                        # one slide, with a stand-in for Office (20 s)

PowerPoint opens the next slide's page before its turn and keeps old ones: `slide.js` waits until its own slide is on, and
gives its memory back when left. `site.mjs` leaves the slide files alone, so make them anew after it.

## How the page behaves

- It opens on the street (`#court` and so on open another stop, `#walk` and `#model` the real-time house).
- Ways on that are out of view wait at the edge of the screen. A way on keeps the direction one walked in, unless a
  wall is near; a stop chosen on the plan is entered with its own `look`.
- What cannot be read is said in words, without stopping the rest, and is asked for again the next time. Opened without
  its folders (from inside the zip), the page says to unpack first; `먼저 읽어 주세요.txt` says the same. Without WebGL
  there are still the album and the guide. After the card has let go of the page, it loads itself again.
- At most three large panoramas are held at once, two on phones and tablets (known by touch, not by the size of the
  screen), none while one walks or looks at the model.
- An hour without baked light cannot be chosen in the walk and the model, which then show the other one.
- `NAMES` in `src/data.js` gives some places another name than `house/stops.py`.

On a phone a folder cannot be opened from disk: it has to lie on a web server.

## The drone's flight

`src/flight.js` holds the line as a list of places: where the drone is, what it looks at, and the chapter that begins there.
Times follow from the distance and from how far it has to turn; everything is then smoothed. After a change:

    node web/flight-check.mjs out/web-final near              # where it comes closer than 42 cm to anything
    node web/flight-check.mjs out/web-final shots 3,27,60 dusk # pictures at those seconds

`#flight` opens it directly. In the house an hour changes by melting the old picture into the new one (`keepPicture()`).

## What a module may say

Nothing is needed: any object of any module goes through. Optional, on an object:

- `o['web'] = 'skip'`: not in the viewer, and casts no shadow there. (It stays in the panoramas.) `part()` in
  `export.py` makes exceptions for what has become light enough: the neighbours' houses, cars and trees within 45 m,
  weeds near the plot, the second half of a plant's leaves. Beyond 45 m the country is one picture.
- `o['web'] = 'thin'`: one of very many copies; a share of them is kept.
- `o['door'] = 'name'`: pieces that swing together. Objects in a `.../Doors` collection are grouped by their
  names (`entrance_leaf`, `entrance_lever`, ...). `o['hinge'] = (x, y)` and `o['swing'] = degrees` correct a guess.

Lamps, cords and soffits under a ceiling are lifted off with it in the model: `hung()` in `export.py` knows them by
collection, height and name. `plug()` closes a gap in the upper hall's ceiling that `house/` has at the head of the stair.

Large plain surfaces get lightmaps; folded, rounded and small things carry their light in their corners.
Finely modelled things share a budget of triangles (`QUALITY` in `export.py`).

## How it stays true to the renders

The light is Cycles' own: sun, sky, lamps and all bounces, on white receivers a millimetre in front of every
surface, denoised patch by patch with Open Image Denoise (strips a few texels wide are averaged instead: `bake.quiet`). What is too fine for a lightmap carries its light at
its corners, evened out by a smooth field fitted to the samples around (`bake.calm`). Finishes come from the tables in `house/mats.py`. The picture is
developed through a table that Blender itself writes (AgX with the look of `shot.py`), so colours agree with
the stills; exposure and white balance are those of `house/stops.py` in both modes. Light cannot move: lamps and sun are baked. The flat
mirror nearest to the eye is drawn for itself (`src/mirror.js`); everything else that shines shows the room as seen from its
middle, corrected for where one stands. The country beyond the modelled ground is one picture per hour (`far`); the whole
model leaves it out and ends in haze.

The dimensions are estimated from video. Not for construction.
