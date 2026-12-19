"""Where the photographs are taken from. eye/look in metres, fov horizontal degrees, ev in stops."""
CAMERAS = {
    'swatch': dict(eye=(0, -5.2, 2.2), look=(0, 0, 1.0), fov=62, ev=0.0),
}
CAMERAS.update({
    # The film's own viewpoints, to lay beside its frames
    'film_front': dict(eye=(9.9, -29.77, 16.58), look=(9.45, -8.9, 8.53), fov=56, ev=0.0),
    'film_road': dict(eye=(32.0, -19.0, 16.5), look=(18.6, -4.5, 8.0), fov=52, ev=0.0),
    # Photographs
    'front': dict(eye=(13.6, -13.5, 1.65), look=(9.3, 0, 3.1), fov=74, ev=0.1, level=True),
    'corner': dict(eye=(23.5, -11.5, 1.7), look=(11.0, 2.0, 3.0), fov=66, ev=0.1, level=True),
    'living': dict(eye=(7.7, 0.75, 1.35), look=(0.3, 4.3, 1.75), fov=78, ev=2.1, wb=6200, level=True),
    'living_back': dict(eye=(0.75, 0.7, 1.35), look=(5.0, 5.6, 1.5), fov=84, ev=2.3, wb=6100, level=True),
    'kitchen': dict(eye=(5.6, 3.0, 1.5), look=(11.2, 2.6, 1.42), fov=62, ev=2.8, wb=6100, level=True),
    'dining': dict(eye=(6.0, 5.15, 1.45), look=(7.5, 0.2, 1.3), fov=80, ev=2.1, wb=6200, level=True),
    'hall': dict(eye=(5.75, 12.3, 1.5), look=(6.1, 4.0, 1.35), fov=66, ev=2.4, wb=5700, level=True),
    'hall_end': dict(eye=(8.4, 12.0, 1.5), look=(5.2, 12.4, 1.35), fov=74, ev=2.5, wb=5700, level=True),
    'stair_up': dict(eye=(7.30, 12.1, 1.95), look=(7.52, 7.5, 1.90), fov=50, ev=2.8, wb=5700, level=True),
    'entrance': dict(eye=(9.3, 12.95, 1.45), look=(17.5, 13.2, 1.3), fov=72, ev=2.8, wb=6000, level=True),
    'study': dict(eye=(13.1, 14.4, 1.65), look=(17.2, 11.4, 1.35), fov=80, ev=2.7, wb=5700, level=True),
    'court': dict(eye=(9.3, 8.0, 1.5), look=(18.5, 9.0, 1.3), fov=80, ev=2.6, wb=6900, level=True),
    'court_door': dict(eye=(16.0, 9.2, 1.55), look=(10.4, 9.7, 1.3), fov=74, ev=2.7, wb=6900, level=True),
    'deck': dict(eye=(1.6, -1.4, 1.35), look=(9.5, -1.6, 1.2), fov=78, ev=1.5, wb=6600, level=True),
    'family': dict(eye=(8.9, 11.5, 4.5), look=(5.6, 14.3, 4.3), fov=82, ev=2.2, wb=5500, level=True),
    'tunnel': dict(eye=(9.35, 11.72, 4.45), look=(17.0, 11.72, 4.35), fov=74, ev=2.0, wb=5600, level=True),
    'son': dict(eye=(13.5, 12.6, 4.5), look=(10.2, 14.8, 4.3), fov=80, ev=2.1, wb=5700, level=True),
    'daughter': dict(eye=(14.2, 14.4, 4.5), look=(17.6, 12.0, 4.2), fov=82, ev=2.2, wb=5500, level=True),
    'wife': dict(eye=(6.8, 9.0, 5.1), look=(8.0, 10.2, 4.7), fov=88, ev=2.0, wb=5500),
    'vanity': dict(eye=(13.3, 3.4, 4.5), look=(10.4, 4.4, 4.1), fov=72, ev=2.2, wb=4700, level=True),
    'master': dict(eye=(14.2, 0.8, 4.5), look=(18.5, 4.6, 4.2), fov=82, ev=2.3, wb=5300, level=True),
})

# At dusk the lamps are to glow against a blue evening: out of doors darker and cooler than by day.
for _name, (_ev, _wb) in {
    'front': (2.0, 5400), 'film_front': (2.0, 5400), 'court_door': (3.7, 5200), 'deck': (3.0, 5200),
    'living': (4.2, 5000), 'hall': (3.6, 5000), 'dining': (3.7, 5000), 'family': (2.7, 4900), 'master': (2.7, 4900), 'daughter': (2.7, 4900),
}.items():
    if _name in CAMERAS:
        CAMERAS[_name].update(ev_dusk=_ev, wb_dusk=_wb)
