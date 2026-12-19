"""Where the visitor stands, and the rooms as the web viewer knows them. Numbers only: no Blender here.

ROOMS  box       the room's inner faces (x0, y0, z0, x1, y1, z1); reflections are corrected with it
       owns      boxes whose surfaces use this room's reflections and exposure (default: the box).
                 The first room that owns a point wins, so small rooms come before large ones.
       probe     where its reflection picture is taken from
       ev        exposure in stops, as a photographer would set it for this room by day
       wb        white balance: the colour temperature that is to look white, as in house/cameras.py
       dusk      exposure at dusk (wb_dusk: white balance then; lamps rule the rooms, so it is warm)
       outside   no box correction: the surroundings are far away
STOPS  name, floor (1, 2 or 0 for outside), at (x, y, floor height), eye height, look (a point to face
       on arrival), ev and wb (those of the room), links to the stops one can walk to from here.
"""

ROOMS = {
    # ---------------------------------------------------------------- ground floor
    'living': dict(name='거실', box=(0.25, 0.25, 0.0, 5.0, 5.51, 4.12), owns=[(0.05, 0.05, -0.3, 5.0, 5.7, 5.6)],
                   probe=(2.7, 2.9, 1.5), ev=2.1, wb=6200, dusk=4.2),
    'dining': dict(name='식당', box=(5.0, 0.25, 0.0, 11.15, 5.28, 2.62), owns=[(5.0, 0.05, -0.3, 8.1, 5.28, 2.8)],
                   probe=(6.4, 3.6, 1.45), ev=2.1, wb=6200, dusk=3.7),
    'kitchen': dict(name='주방', box=(5.0, 0.25, 0.0, 11.15, 5.28, 2.62), owns=[(8.1, 0.05, -0.3, 11.3, 5.2, 2.8)],
                    probe=(9.95, 3.9, 1.5), ev=2.5, wb=6200, dusk=3.2),
    'stair': dict(name='계단', box=(6.84, 5.28, 0.0, 8.03, 10.1, 6.1), owns=[(6.78, 5.16, -0.1, 8.1, 8.2, 6.2), (6.78, 8.1, -0.1, 8.1, 10.09, 3.6)],
                  probe=(7.43, 8.2, 2.6), ev=2.6, wb=5700, dusk=3.8),
    'hall': dict(name='복도', box=(5.29, 5.28, 0.0, 8.03, 11.17, 2.62), owns=[(5.1, 5.28, -0.3, 8.1, 10.6, 2.8)],
                 probe=(6.05, 8.1, 1.5), ev=2.6, wb=5700, dusk=3.6),
    'hall_end': dict(name='복도 끝', box=(5.29, 10.6, 0.0, 9.9, 13.95, 2.62), owns=[(5.1, 10.6, -0.3, 9.88, 14.95, 2.8)],
                     probe=(7.3, 12.5, 1.5), ev=2.6, wb=5700, dusk=3.6),
    'entry': dict(name='현관', box=(9.9, 11.17, -0.1, 12.72, 14.81, 2.62), owns=[(9.88, 11.02, -0.3, 12.74, 14.95, 2.8)],
                  probe=(11.2, 12.9, 1.4), ev=2.9, wb=5700, dusk=3.7),
    'study': dict(name='남편 서재', box=(12.84, 11.17, 0.15, 18.05, 14.81, 2.62), owns=[(12.74, 11.02, -0.3, 18.2, 14.95, 2.8)],
                  probe=(15.2, 12.9, 1.6), ev=2.6, wb=5700, dusk=4.0),
    # ---------------------------------------------------------------- upper floor
    'wife': dict(name='아내 서재', box=(6.66, 8.22, 3.875, 8.03, 10.80, 5.675), owns=[(6.6, 8.16, 3.6, 8.1, 10.86, 5.78)],
                 probe=(7.5, 9.3, 4.95), ev=2.0, wb=5500, dusk=2.5),
    'tunnel': dict(name='목재 복도', box=(9.3, 11.17, 2.975, 13.8, 12.18, 5.33), owns=[(9.18, 11.02, 2.8, 13.92, 12.24, 5.45)],
                   probe=(11.5, 11.68, 4.4), ev=2.1, wb=5600, dusk=2.3),
    'son': dict(name='아들 방', box=(9.3, 12.3, 2.975, 13.8, 14.81, 6.1), owns=[(9.24, 12.24, 2.8, 13.86, 14.95, 6.2)],
                probe=(11.7, 13.3, 4.5), ev=2.0, wb=5700, dusk=2.4),
    'daughter': dict(name='딸 방', box=(13.92, 11.17, 2.975, 18.05, 14.81, 6.1), owns=[(13.86, 11.02, 2.8, 18.2, 14.95, 6.2)],
                     probe=(15.6, 12.9, 4.5), ev=2.0, wb=5500, dusk=2.4),
    'family': dict(name='가족실', box=(5.29, 11.17, 2.975, 9.18, 14.81, 6.1), owns=[(5.1, 11.17, 2.8, 9.24, 14.95, 6.2)],
                   probe=(7.3, 12.7, 4.5), ev=2.0, wb=5500, dusk=2.6),
    'spare': dict(name='방', box=(5.18, 0.25, 2.975, 8.46, 2.76, 6.1), owns=[(5.1, 0.05, 2.8, 8.52, 2.82, 6.2)],
                  probe=(6.9, 1.5, 4.5), ev=2.0, wb=5600, dusk=2.6),
    'wc': dict(name='화장실', box=(8.58, 0.25, 2.975, 11.04, 2.76, 6.1), owns=[(8.52, 0.05, 2.8, 11.1, 2.82, 6.2)],
               probe=(9.8, 1.6, 4.5), ev=2.0, wb=5400, dusk=2.6),
    'shower': dict(name='샤워실', box=(11.16, 0.25, 2.975, 13.68, 2.76, 6.1), owns=[(11.1, 0.05, 2.8, 13.74, 2.82, 6.2)],
                   probe=(12.4, 1.6, 4.5), ev=2.0, wb=5400, dusk=2.6),
    'master': dict(name='부부 침실', box=(13.80, 0.25, 2.975, 18.95, 4.97, 6.1), owns=[(13.74, 0.05, 2.8, 19.1, 5.1, 6.2)],
                   probe=(15.4, 2.7, 4.5), ev=2.1, wb=5300, dusk=2.6),
    'vanity': dict(name='세면·드레스', box=(8.03, 2.88, 2.975, 13.68, 4.97, 6.1), owns=[(8.1, 2.82, 2.8, 13.74, 5.1, 6.2)],
                   probe=(11.2, 3.5, 4.5), ev=2.2, wb=4700, dusk=2.5, wb_dusk=4400),
    'upper': dict(name='2층 홀', box=(5.18, 2.88, 2.975, 8.03, 11.17, 6.1), owns=[(5.0, 2.82, 2.8, 8.2, 11.17, 6.2)],
                  probe=(6.1, 6.2, 4.5), ev=2.1, wb=5600, dusk=2.8),
    # ---------------------------------------------------------------- outside
    'garage': dict(name='차고', box=(11.4, 0.0, -0.12, 19.2, 5.22, 2.335), owns=[(11.38, -0.3, -0.6, 19.4, 5.24, 2.42)],
                   probe=(15.4, 2.4, 1.4), ev=1.6, wb=6500, dusk=2.6),
    'court': dict(name='진입 마당', outside=True, box=(8.28, 5.22, -0.12, 19.0, 10.92, 9.0), owns=[(8.1, 5.2, -0.6, 19.6, 11.0, 7.6)],
                  probe=(12.6, 8.1, 1.55), ev=2.3, wb=6900, dusk=4.0),
    'front': dict(name='앞마당', outside=True, box=(0.6, -3.3, -0.12, 12.0, 0.0, 9.0), owns=[(-0.5, -3.5, -0.6, 11.4, 0.12, 7.0)],
                  probe=(5.5, -1.5, 1.4), ev=1.3, wb=6600, dusk=3.0),
    'back': dict(name='뒷마당', outside=True, box=(0.9, 5.76, -0.12, 5.04, 15.0, 9.0), owns=[(-0.5, 5.7, -0.6, 5.16, 15.3, 7.0)],
                 probe=(3.0, 9.6, 1.5), ev=1.2, wb=6600, dusk=3.2),
    'street': dict(name='길', outside=True, box=(-60, -60, -0.12, 80, 80, 40), owns=[(-999, -999, -99, 999, 999, 999)],
                   probe=(11.0, -6.2, 1.7), ev=0.1, wb=6500, dusk=2.0),
}

# Rooms without a wall between them: (one, other, axis, where). Near that plane their reflections blend.
OPEN = [
    ('living', 'dining', 0, 5.0), ('dining', 'kitchen', 0, 8.1), ('dining', 'hall', 1, 5.28), ('hall', 'hall_end', 1, 10.6),
    ('hall_end', 'entry', 0, 9.88), ('entry', 'study', 0, 12.74), ('upper', 'family', 1, 11.17), ('family', 'tunnel', 0, 9.2),
    ('tunnel', 'daughter', 0, 13.89), ('upper', 'vanity', 0, 8.15), ('vanity', 'master', 0, 13.74), ('hall', 'stair', 0, 6.78),
    ('court', 'street', 0, 19.6), ('front', 'street', 1, -3.5),
]

STOPS = [
    dict(id='street', name='길에서', floor=0, at=(12.6, -7.6, -0.12), look=(9.6, 0, 3.0), ev=0.1, wb=6500, links=['front', 'court']),
    dict(id='front', name='앞마당', floor=0, at=(5.3, -1.35, 0.0), look=(9.5, -1.8, 1.2), ev=1.3, wb=6600, links=['street', 'living', 'kitchen']),
    dict(id='court', name='진입 마당', floor=0, at=(11.9, 8.0, -0.12), look=(8.3, 9.2, 1.4), ev=2.3, wb=6900, links=['street', 'entry']),
    dict(id='entry', name='현관', floor=1, at=(10.6, 12.9, -0.1), look=(15.5, 13.4, 1.3), ev=2.9, wb=5700, links=['court', 'study', 'hall']),
    dict(id='study', name='남편 서재', floor=1, at=(14.2, 13.2, 0.15), look=(17.4, 11.6, 1.3), ev=2.6, wb=5700, links=['entry']),
    dict(id='hall', name='복도와 계단', floor=1, at=(6.25, 11.1, 0.0), look=(6.1, 4.0, 1.3), ev=2.6, wb=5700, links=['entry', 'living', 'kitchen', 'upper']),
    dict(id='living', name='거실', floor=1, at=(5.1, 4.2, 0.0), look=(0.3, 2.6, 1.6), ev=2.1, wb=6200, links=['kitchen', 'hall', 'front']),
    dict(id='kitchen', name='식당과 주방', floor=1, at=(7.75, 4.2, 0.0), look=(11.1, 2.3, 1.3), ev=2.1, wb=6200, links=['living', 'hall', 'front']),
    dict(id='upper', name='2층 홀', floor=2, at=(5.95, 4.35, 2.975), look=(6.1, 12.0, 4.3), ev=2.1, wb=5600, links=['hall', 'wife', 'family', 'vanity']),
    dict(id='wife', name='아내 서재', floor=2, at=(7.62, 9.15, 3.875), eye=1.32, look=(7.9, 10.8, 4.8), ev=2.0, wb=5500, links=['upper', 'family']),
    dict(id='family', name='가족실', floor=2, at=(8.2, 12.0, 2.975), look=(5.8, 14.3, 4.2), ev=2.0, wb=5500, links=['upper', 'wife', 'tunnel']),
    dict(id='tunnel', name='목재 복도', floor=2, at=(10.95, 11.68, 2.975), look=(17.0, 11.72, 4.3), ev=2.1, wb=5600, links=['family', 'son', 'daughter']),
    dict(id='son', name='아들 방', floor=2, at=(12.3, 12.95, 2.975), look=(10.8, 15.0, 4.2), ev=2.0, wb=5700, links=['tunnel']),
    dict(id='daughter', name='딸 방', floor=2, at=(14.85, 12.6, 2.975), look=(17.6, 13.6, 4.2), ev=2.0, wb=5500, links=['tunnel']),
    dict(id='vanity', name='세면 공간', floor=2, at=(12.6, 3.45, 2.975), look=(10.2, 4.5, 4.1), ev=2.2, wb=4700, links=['upper', 'master']),
    dict(id='master', name='부부 침실', floor=2, at=(14.95, 2.35, 2.975), look=(18.5, 3.6, 4.1), ev=2.1, wb=5300, links=['vanity']),
]


for _room in ROOMS.values():
    _room.setdefault('owns', [_room['box']])
    _room.setdefault('wb_dusk', 5400 if _room.get('outside') else 4900)


def room_of(x, y, z):
    """Index of the room that owns a point."""
    for i, r in enumerate(ROOMS.values()):
        for a in r['owns']:
            if a[0] <= x < a[3] and a[1] <= y < a[4] and a[2] <= z < a[5]:
                return i
    return len(ROOMS) - 1
