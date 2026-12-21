# 깊은마당집 – progress and hand-over between sessions

Update this file whenever a stage finishes. Read SPEC.md for how the project is built.

## Standing rules
- The user (Korean; reply in Korean) asked on 2026-12-19 00:01 for the work to resume after the 00:40 usage reset and to go on until morning.
- Original files in `jungin_house/` stay untouched. Nothing is committed or published unless the user asks.
- Downloads: only the approved Poly Haven list in `assets.json`. Ask before anything else is downloaded, bought or sent.
- Film stills are private reference, never textures and never part of the package.
- Stop only processes started by this job. One render at a time (`out/gpu.lock`, handled by `shot.py`).

## State at 00:02, 19 December
- Workflow `wf_9755dd0b-f81` (script under `.claude/projects/.../97689eec-d634-4ab5-a933-84b1ffe13aeb/workflows/scripts/deep-court-house-build-wf_9755dd0b-f81.js`):
  site, living, kitchen, entrance and upper have reported; **web is still working**.
  Reports: `.../subagents/workflows/wf_9755dd0b-f81/journal.jsonl`.
- If the web agent was cut off, resume with Workflow `{scriptPath, resumeFromRunId: "wf_9755dd0b-f81"}`: the five finished agents come from cache.

## Done since
- 00:10 Fixed what the five agents reported in the shared files: floor and slab edges poking into the court, the plate over the
  wife's steps, the well wall, entrance tiles, walnut grain, paler oak and plaster, calmer render, exposures, `court_door` and
  `kitchen` views; `--cam` now accepts viewpoints that modules add. Old copies: session scratchpad `backup/`.
  Not changed on purpose: `well_east` finishes (by the code the rough side already faces the living room; check in a render).
- 00:10 First render of the whole house: `out/whole/a-*.png`, log `out/whole/a.log`. To be judged against the film: lamps and
  walls were too orange and evening-like in the agents' own pictures.

- 00:15 Judged the whole house: strong, but hall, stair, study and court too dark and yellow. Sky raised to 1.25, white balance (`wb`) per
  camera, oak back to honey. Repaired a name clash: entrance's `slate_panel` had overwritten the living room's television panels.
- 00:17 Started round 2, workflow `wf_79305210-f1d` (`deep-court-house-round2-wf_79305210-f1d.js`): five zone owners, then two critics.
  If cut off: resume with scriptPath + resumeFromRunId. Then act on `verdicts` (shared files are the coordinator's).
- Web draft (`out/web-draft`, comparison `out/web/cmp.png`): shapes right, but baked light is mottled on cloth, books are black, trees lose
  their leaves. It needs a round of its own after the geometry is final. The panoramas are the main product; the walk is the extra.

- 00:15-00:40 The usage limit stopped round 2 and the web agent before either reported. All files compile; copy in scratchpad `backup2/`.
- 00:45 Both restarted as ONE workflow, script `deep-court-house-round2b.js` (same scripts folder): run `wf_a9dcb1eb-74d`: five zones + web, then two critics.
  It replaces `wf_9755dd0b-f81` (web part) and `wf_79305210-f1d`: do not resume those. Next usage reset after this one: about 05:40.

- 00:50 Written and tried: `final.py` (final stills, unattended, skips finished ones; needs no model time, so run it when the usage limit is near)
  and `develop.py` (glow, grain, JPEG to `out/stills`). Do not start the finals before round 2 and its fixes are in.
  Still to do for the gallery: `web/pack.mjs` reads `out/final/*.png`; point it at `out/stills`.

- 02:19 Round 2 done: five zones reported, two critics judged (all findings: `out/round3/findings.json`). Only the web agent of `wf_a9dcb1eb-74d` still runs.
- 02:30 Coordinator applied the critics' shared fixes (glass, creams, oak, sky seen by the camera, stucco, copings, beams, ceiling hole, steps' underside, tint 4,
  exposures) and the living/kitchen items. Copy from before: scratchpad `backup3/`. Check renders: `out/round3/c*.png`.
- 02:30 Round 3 started (workflow `deep-court-house-round3`): upper, site, entrance carry out the other findings. When it reports: judge all views, then finals:
  `final.py` (day, then `--light dusk`), `develop.py`, then the web's `--final` panoramas and bake, all resumable.
  02:34 `c*.png` judged: big gain, film-like. ROOMS/STOPS have the new ev/wb; stucco grain made finer.

- 03:20 Round 3: site and entrance reported and look excellent, upper is finishing (renders in `out/round3/`). Shared requests applied (stucco_dark, stair_up,
  entrance, entry stop, court fill 45 W).
- 03:22 FINAL STILLS STARTED: `final.py` with the ground floor and outdoor views, log `out/final-day1.log`, pictures `out/final/`. If no blender runs it, start the same
  command again (it skips what is done). Then: upper views by plain `final.py`, then `--light dusk`, then `develop.py`.

- 03:23 Round 3 complete; the house is FROZEN: no more geometry changes, so that stills, panoramas and bake agree. Dusk exposures (`ev_dusk`, `wb_dusk` keys
  of the cameras) are being tested in `out/tune/dusk/`. The web agent (last part of `wf_a9dcb1eb-74d`) still works on the viewer.

- 04:25 Ten finals done and judged: sellable. `final.py` restarted for ALL remaining day views (log `out/final-day2.log`), now pausing between pictures so that
  the others get the card. If nothing runs it: `blender -b --factory-startup -P final.py --` again. About 4-5 minutes a picture.
  Still waiting for its turn: dusk test `out/tune/dusk/a.png` -> then set `ev_dusk`/`wb_dusk` in the cameras -> `final.py -- --light dusk`.

- 04:48 Dusk: the sky was as bright as by day, so windows did not glow. Test b (`--sky 0.25`, `ev_dusk`/`wb_dusk` in cameras.py and kitchen.py) runs; when it is
  good, put the sky strength into `light.py` SKIES dusk and check the `dusk` values in `house/stops.py`, BEFORE the web final (it bakes dusk as well).
  Titles for all views are in `web/gallery.json`; `pack.mjs` reads `out/stills`. The web final is unattended: `node web/make.mjs final [--resume]` (web/README.md).

- 05:05 Dusk settled: sky 0.12 in light.py, `ev_dusk`/`wb_dusk` of the cameras, `dusk`/`wb_dusk` of the rooms in stops.py (judged on `out/tune/dusk/c.png`, `d.png`).
  Eight dusk stills are listed in final.py; start them when the day run ends: `final.py -- --light dusk`.
  Three processes on the 6 GB card slow each other badly (a still took 1184 s instead of 295 s): run ONE big producer at a time.
  Plan: when the web agent reports, check its draft, then give the card to `node web/make.mjs final` (panoramas first), stills before or after, not beside it.

- 05:21 Check: 15 day finals done (all judged good), day run alive, web agent alive. Its draft beside Cycles (`out/web/cmp2.jpg`) is now very close; open points:
  outside render too light, paper globes flat, gravel missing in the free walk.

- 06:22 Order changed, panoramas before the minor stills. A relay (scratchpad `swap.sh`, background task) pauses `final.py` after its current picture, then runs
  `node web/make.mjs final --only geometry,panos` (log `out/web-final.log`), then `final.py -- --light dusk`, then the remaining day stills, then `develop.py`.
  If the machine is idle: continue with the same commands (`--resume` for the web one). Afterwards `node web/make.mjs final --resume --only geometry,light,probes`
  once the web agent has reported (its latest geometry/bake code, same house.blend, so the panoramas stay valid).
  `vanity_basin` was too yellow: wb now 4700; render it again: `final.py -- --only vanity_basin --again`.

- 06:50 The web agent reported: viewer finished and tested by day; `wf_a9dcb1eb-74d` is DONE, do not resume it. It corrected export.py for dusk (living's evening lamps were
  lost when house.blend is reopened), not yet seen in a picture: LOOK AT THE FIRST DUSK PANORAMA (`out/web-raw/final/panos/street-dusk.jpg`, `front-dusk`, `living-dusk`) before
  the rest of them is rendered. The running panoramas were restarted with the new code; stops entry and hall are brighter now.
  First final panoramas judged: excellent. Never run dusk and day stills in one Blender.

- 06:58 Started workflow `deep-court-house-web-polish` (2 inspectors, 2 fixers, 1 verifier) for the free walk and the viewer: slivers at the entrance window, empty country outside,
  opening view. Backup of all code before it: scratchpad `backup4/`. It must not touch the running panoramas. When it reports `ready`: run its commands for the final light
  (`node web/make.mjs final --resume --only geometry,light,probes` plus a possible `backdrop` step) AFTER the relay's panoramas.

- 06:55 `film.py` written and tried (processor only): 1080p film out of the finished stills, leaves out what is missing. Run it again when all stills are developed:
  `python develop.py && python film.py` -> `out/film.mp4`.

- 07:22 Six of 16 day panoramas done and judged excellent (entry, study, hall at the new exposure). 8 minutes each indoors. The polish workflow has 38 findings and its two
  fixers are at work. A background watcher wakes the coordinator when three dusk panoramas exist: judge them.

- 09:00 The user asked for a web address. Deployed (own static Worker `deep-court-house`, separate from the booking site): https://deep-court-house.turboguy36.workers.dev
  Made by `node web/site.mjs` (packed viewer + final panoramas and stills that are ready -> `out/web-publish`), then from studio/:
  `node ../../node_modules/wrangler/bin/wrangler.js deploy -c web/wrangler.jsonc`; check: `node web/live-check.mjs <address>` (software rendering). noindex is set.
  Contents now: 13 final panoramas, daughter/vanity/master still draft, no dusk, draft light in the free walk. Publishing newer versions: only once the user has said yes.

- 09:28 All 16 day panoramas done. First dusk ones (street, front, court) judged: right, blue sky, lit windows; the rest may run through. `vanity-day.jpg` was greenish: corrected by
  channel gains in the file itself (as rendered: `out/tune/vanity-day-asrendered.jpg`); `vanity_basin` still needs the same look after its new render (compare with master).
  The user has been asked whether the finished version may replace the public page; no answer yet.

- The user said YES: when the finished version is ready, put it on the same public address (deep-court-house). That covers the finished version there, nothing else
  (no other address, no domain change). Before deploying: pack, look at it, run try.mjs and live-check.mjs; build the folder from `out/web-final`, look through `out/web-publish` for strangers.

- 10:05 Indoor dusk panoramas had stained ceilings (too few samples in dark rooms; test in `out/tune/noise/`). export.py: at dusk twice the samples and threshold 0.01, so ALL dusk
  panoramas are taken again (day ones were checked with tripled contrast: clean). Old relay stopped. New relay `relay2.sh` (scratchpad): dusk panoramas (`out/web-final2.log`),
  dusk stills (`out/final-dusk.log`), remaining day stills (`out/final-day3.log`), `vanity_basin` again, develop. If it is dead: run those commands one after the other.
  ALWAYS look at ceilings at full size before calling a picture final.

- 10:35 Retaken dusk panoramas judged at full size (hall, study ceilings clean). Hand-over guide written: `전달안내.md` (update it if folders or the number of pictures change).
  `web/build.mjs` now puts the MIT notices of three.js and meshoptimizer at the head of app.js (they were missing, also on the public page: the finished version repairs that).
  Still running: relay2, and the polish workflow's conversion fixer (its trial bake: `out/web-raw/next`), then its verifier.

- 10:55 Check: living and kitchen dusk panoramas judged clean at full size (8 of 16 retaken). relay2 and the conversion fixer alive.

- 11:58 ALL 32 panoramas done and judged (ceilings clean). `upper-dusk.jpg` and `vanity-dusk.jpg` were too yellow: corrected in the files by channel gains (as rendered:
  `out/tune/*-dusk-asrendered.jpg`). Do not render them again without repeating that. `out/web-final` was packed at 11:44, before this: pack again at the end.
  Dusk stills running (front-dusk judged: excellent), then the day stills. The conversion fixer still makes short trial bakes (8 minutes on the card).

- 13:00 All 8 dusk stills done. `film_front-dusk` had glowing white haze behind the house (the dusk haze of export.py was missing in final.py): `evening_air()` added, tested in
  `out/tune/air`. A background task waits for relay2's last line, then renders `film_front,master` at dusk again (`out/final-dusk2.log`) and develops.
  If it is dead: `final.py -- --light dusk --only film_front,master --again`, then `python develop.py`. Day stills running: `out/final-day3.log` (15 to do from 12:50).

- 13:40 User asked: (1) COMMIT + PUSH + DEPLOY what is there: done. Commit 53e2bfe holds only .gitignore: the rule `jungin_house/**` (not mine, set 18 Dec 23:18) keeps the studio out of the
  PUBLIC repository; do not force-add. Public page now: all 32 final panoramas, 34 stills (film_front-dusk held back until its new render), walk with DRAFT light day+dusk
  (snapshot `out/web-now` of out/web-draft). Fixed in main.js: the walk's light switch was dead (relight() promise kept for ever). New checks: `web/parts.mjs`, `web/look.mjs`.
  (2) NEW FEATURE ASKED, NOT BUILT YET: a cinematic drone flight indoors, ground floor to upper floor, along a smooth line, plus time-of-day buttons as in the user's picture
  (light pill, sun icon `낮`, moon icon `해질녘`), usable during the flight. Plan: new mode `flight` in web/src (camera spline in the real-time house, route drawn on the plan).

- 19 Dec 14:00: drone flight + time-of-day pill are merged into `web/` (src/flight.js, README updated, `web/flight-check.mjs`; the former `web-next` lies in out/web/flight/old-copy)
  and are PUBLIC (version ffa35221, draft light, live-check fine). Item (2) above is done. Not measured yet: frame rate of the flight on the real graphics card; the whole-model view there.
  Known defect of the draft light, public too: thin black boards along the rugs upstairs, light streaks at door frames. The final light must cure them before the finished version goes up.

- 19 Dec 14:10 check: everything alive (day stills, draft light of the conversion fixer). Found: the trees 4-10 m north of the house had leaves of 20-25 cm, seen through the windows of
  entrance, son, daughter, family. `house/site.py` has `near_crowns()` now (leaves of 6-10 cm, same crowns); the kept `out/web-raw/final/house.blend` got them too (script
  `out/tune/leaf/swap.py`; before: `house-oldtrees.blend`, can go at the end). `out/web-raw/draft/house.blend` still has the old ones: only the draft.
  Queued one after the other, as background tasks: (a) dusk film_front,master; (b) `final.py -- --only son_desk,son,family --again` (`out/final-day4.log`), develop;
  (c) `export.py -- --final --resume --only panos --pano-stops entry,son,family,daughter --retake --lights day,dusk` (`out/pano-trees.log`, about 70 minutes; old ones in out/tune/leaf/oldpanos).
  The final light (stage 6) must NOT run beside (c): both write out/web-raw/final/house.json. Judge the new pictures, then pack.

- 19 Dec 15:20: All day stills and film_front/master at dusk done and judged good, except son_desk, son, family (being redone with fine trees) and `landing` (new camera; still to
  render: `final.py -- --only landing --again`). vanity and vanity_basin stills were greenish: corrected in the PNG (as rendered: `out/tune/*-still-asrendered.png`); do not render again without it.
  NEW `house/tidy.py`: flat faces lying exactly in one another (wall corners of 12 cm!) shade each other, grey or black strips. `shot.build()` ends with `tidy.part()`, which draws the
  smaller one back by 0.6 mm. The kept `out/web-raw/final/house.blend` has been treated too (and has the fine trees). `house-oldtrees.blend` is the old one.
  `out/tune/leaf/see.py` lists which panoramas show such strips (`see.log`, `see.json`): look at those and retake what is visibly bad.
  The final geometry must be measured again from this house (`--again --only geometry`, planned anyway).

- 19 Dec 15:50 stills son_desk, son, family with fine trees: judged good. landing is rendering (out/final-landing.log).
- 19 Dec 15:45 THREE THINGS.
  (1) Black floorboards beside rugs were NOT cured by the new draft light: the cause was `drop_unlit()` in export.py
  (boards 60 % under a rug taken for a dark slab bed); fixed (`BEDS`), still to be verified.
  (2) Pictures on the walls flickered or were missing (landing, spare room): soup.shapely() closes edges under 0.9 mm and
  soup.overlaid() took a print 0.6 mm before its mount for the same plane. FIXED 15:57: prints 1.4 mm thick (house/upper.py and
  the kept house.blend), overlaid() never drops what lies in front. Geometry is measured once more: out/web-final4.log.
  Check of the result: out/tune/tmp/flick.py (flat faces in one plane) and out/tune/tmp/where.py.
  Then: final light; panoramas entry,son,family,daughter (trees) and kitchen,living,upper,master (grey strips) again.
  (3) USER ASKED for a PowerPoint file with a content add-in (pattern: github quirinal36/html-to-pptx,
  population-addin): every next slide flies the drone to the next room. Built: `web/slides/` (stops.json, slide.js,
  slide.css, make.mjs, deck.py, check.mjs, installer, guide) -> `out/web-slides` (site with slide.html) and
  `out/깊은마당집 파워포인트/`. Tested with a stand-in for Office (check.mjs) and opened in PowerPoint (14 content
  add-ins). NOT yet public, NOT yet registered or seen running in PowerPoint: the user is asked for both.
  After the final light: make.mjs --again, deck.py again.

- 19 Dec 16:02 geometry run started again (out/web-final4.log) because the review workflow mended drop_unlit() in export.py at 15:57:28
  (short boards count as cover, small slab pieces too: pale dashes between boards). Code used: out/tune/tmp/export-used-for-final4.py;
  if export.py differs from it when the run ends, see whether the geometry must be measured again. Landing still: out/final-landing.log.
  User reported to at 16:00 about the PowerPoint; waiting for their yes to (a) put the slide page on the public site, (b) register the add-in.

- 19 Dec 16:05 landing still judged good: ALL stills are final. Film is being made (out/film.log -> out/film.mp4).

- 19 Dec 16:11 geometry FINAL and checked (pictures there, no visible flicker). FINAL LIGHT started: out/web-light.log (light,probes,backdrop; day,dusk).
  After it: panos entry,son,family,daughter,kitchen,living,upper,master --retake. out/film.mp4 DONE and looked at: 36 pictures, 134 s, 1920x1080, 126 MB, day to dusk, title and credit; good.

- 19 Dec 16:56 ORDER CHANGED. The review workflow's fixer ended (16:36) with one more cure in export.py (flat sheets turned as a whole: niche sink
  bottom, glass-table edges) that the 16:02 geometry lacks, so the light running since 16:11 was stopped (day was done, dusk not).
  NOW: panoramas entry,son,family,daughter,kitchen,living,upper,master --retake, day and dusk: out/pano-trees.log (about 100 min).
  THEN, after the verifier's verdict: (1) node web/make.mjs final --resume --again --only geometry (2) ... --only light,probes,backdrop
  (about 80 min) (3) pack, checks, site, deploy. One at a time: all write out/web-raw/final/house.json.

- 19 Dec 18:0x REVIEW WORKFLOW ENDED: ready. Queued by itself after the panoramas: geometry (out/web-final5.log), then final light, reflections,
  backdrop, day and dusk (out/web-light2.log). Small things open: dashed light line on the street front under the long window (x 13.74, z 3.1-5.1;
  stand 14,-8,1.5 look 9,0,2.4): see it on the real card; one word for dusk (해질녘, album says 저녁); backdrop smeared in the model view;
  walking, doors, frame rate on the real card: node web/try.mjs out/web-final out/web/try-final (no --soft).
  May be deleted at the end: out/web-raw/{finday,next,flat,view,fin,check}, out/web/tmp2.

- 19 Dec 18:08 viewer: corners snapped to the common 0.25 mm grid in the vertex shader (web/src/finish.js), glass colours clamped, album says 해질녘.
  Same pictures before and after (out/web/tmp2/seamfix). The verifier's dashed line could NOT be seen again in either: look at it on the real card in the final.
  Panoramas taken again and judged good so far: upper, kitchen, living (day). Dusk and the rest to be looked at: out/pano-trees.log.

- 19 Dec 19:17 ALL 16 new panoramas done and judged good. upper-dusk corrected in the file again: linear gains 1.20/1.23/1.68, each y = gx/(1+(g-1)x)
  (as rendered: out/tune/upper-dusk-asrendered2.jpg). Geometry (out/web-final5.log) then light (out/web-light2.log) run by themselves (task b45nbq80n).

- 19 Dec 20:35 Final light (day, dusk) done 20:14; probes and backdrop follow by themselves (out/web-light2.log), then out/web-final is packed.
  POWERPOINT: user allowed both. Slide page is public (/slide), add-in registered on this PC (HKCU ...\\WEF\\Developer). Seen in the real PowerPoint show:
  flights run (about 8 s), next slide is loaded beforehand, earlier pages give their memory back, prev shows the room at once.
  PowerPoint opens the next slide's page early and reports reduced motion on this PC: web/slides/slide.js waits for its slide and flies anyway.
  THEN: check out/web-final, site.mjs -> out/web-publish, slide pictures (make.mjs --again), deck.py, deploy, live-check, package, tell the user, delete the cron checks.

- 19 Dec 21:05 FINISHED VERSION IS PUBLIC (deploy 12f2ad1d). Final light checked in 16 rooms day and dusk, 13 further cameras, model view, flight (24 pictures):
  good; 2.5-21 ms a frame at 1280x800; try.mjs "everything works" on the real card. Stray texels on 8 walls healed in the light maps by `heal.py`
  (originals: out/tune/light-before-heal). The dashed line reported earlier is not there. Pinkish fence and coloured window reflections at dusk are in Cycles too.
  Slides made anew from the final; slide 10 (아내 서재) stops at 81.6 s. look.mjs, flight-check.mjs, live-check.mjs and slides/check.mjs take --gpu (fast).
  LEFT: whole show of 14 in the real PowerPoint once more, hand-over folder, delete the cron checks.

- 19 Dec 21:15 Public files compared (web/same.mjs: 190 all the same), page opens in 1.7 s on PC and phone sizes. Hand-over folder: `python package.py` -> out/깊은마당집 전달본 (352 MB).
  Cron checks deleted. The user is running the slide show on their own: PowerPoint left alone. LEFT: stand-in check of slides 2,3,5-9,11-13 (--gpu, when their show is over).
  Sources since then in the private repository quirinal36/deep-court-house.

- 21 Dec 10:50 USER: in the free walk one could not get from the street into the house. Cause: the street gate (house/site.py gate(), y 0.45 under the
  house) was a fixed leaf, 5 cm of nav leaking through it, so the walker stuck in front of it. Now the leaf, pulls and lock are door 'gate' (swing 1:
  into the passage), set in site.py (mark_gate) and in the kept house.blend (before: out/tune/tmp/house-before-gate.blend). Geometry measured again
  (hinge: pivot 13.05,0.47, -88 deg; passage 0.47 m free). LIGHT running: out/web-light3.log (~90 min). Until it ends the walk mode of out/web-final
  does not open (no light that fits). THEN: find stray texels again (out/tune/tmp/lone.py) and give heal.py a new list (page places change),
  pack, out/tune/tmp/gatewalk.mjs and web/try.mjs (now with the gate; needs ~110 s, run it in the background), look, site.mjs, slide pictures, deck, deploy, same.mjs, package.py, commit+push the private repository.
- 21 Dec 12:20 DONE. Light ended 11:48 (54.5 min). The new maps differ from the old only near the gate (55 / 61 texels in day map6 / map7),
  so heal.py's places still hold (originals in out/tune/light-before-heal/ replaced with this bake's maps first). gatewalk: street -> gate -> court
  -> inside. try.mjs "everything works" incl. "the gate opens from the street". look day/dusk without errors. Slides 1, 7, 14 fine. Deployed
  (version a3f8eb3d), same.mjs 190 all the same (right after the deploy four slide pictures were still old for a moment), live-check no errors,
  package.py 352 MB. Note: make.mjs needs CHROMIUM_PATH set.

## Stages left
1. [x] Read the five reports, render the whole house (`--modules all`) from the film viewpoints, compare with the stills.
2. [x] Fix round: orange walls/ceilings in sun, blotchy rough render in the living room, oak too red, dark stair, problems the agents reported.
3. [x] Independent critique against the film, then a second fix round (under 10 agents).
4. [x] Final stills (high resolution).
5. [x] 16 panoramas: day 6144x3072, dusk 4096x2048 (by design, see web/README.md).
6. [x] Final light bake, web tour build, browser check from file://.
7. [x] Film; master .blend (out/web-raw/final/house.blend); README and hand-over package.
8. [x] Hand-over note: rights question (architect's design, KIRA film), estimated dimensions, which parts are conjecture.
