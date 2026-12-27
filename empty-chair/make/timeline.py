"""The plan of the film: when each shot plays, how its camera moves and what the captions say."""

FPS = 24

# keys: how many views are rendered along the camera path. groups: lights that can change on their own.
SHOTS = {
    'home': dict(start=0, end=9.0, keys=5, lens=27, groups=['lamp', 'dusk', 'radio'],
                 path=[((1.25, -2.95, 1.62), (.05, 1.0, .98)), ((.62, -1.75, 1.42), (.12, 1.05, .98))]),
    'platform': dict(start=8.2, end=16.6, keys=6, lens=30, groups=['sun', 'sky', 'train'],
                     path=[((-3.1, -2.6, .82), (-1.7, 1.6, .85)), ((-.25, -2.0, .74), (-.35, 1.6, .8))]),
    'blitz': dict(start=16.6, end=25.2, keys=6, lens=25, groups=['fire', 'fire2', 'moon', 'sky'],
                  path=[((-.2, -1.5, .8), (.75, 10, 1.25)), ((-.6, -.35, 1.3), (.35, 13, 3.0))]),
    'winter': dict(start=25.2, end=33.2, keys=5, lens=28, groups=['sun', 'sky', 'window'],
                   path=[((-.6, -1.1, 1.5), (-.15, 6, .85)), ((-.1, -.35, 1.78), (-1.05, 7, .72))]),
    'candles': dict(start=33.2, end=42.6, keys=15, lens=28, groups=['flames', 'night'],
                    path=[((.1, -.9, .3), (.1, 3, .1)), ((.1, .2, .85), (.1, 6, .1))]),
    'ruin': dict(start=42.6, end=52.0, keys=5, lens=27, groups=['sun', 'sky'],
                 path=[((.62, -1.75, 1.42), (.12, 1.05, .98)), ((1.05, -2.5, 1.5), (.25, 1.0, 1.0))]),
    'field': dict(start=51.0, end=62.5, keys=13, lens=30, groups=['sun', 'sky'],
                  path=[((.42, .35, .55), (-.05, 2.3, .45)), ((.55, -1.5, 2.1), (.1, 9, .75))]),
}
SECONDS = 62.5
TOTAL = round(SECONDS * FPS)
RETURN = 2.6  # the 1939 kitchen is held this long before it falls to ruin

CAPTIONS = [
    dict(at=1.0, to=4.4, text='1 September 1939', size=66),
    dict(at=4.7, to=8.2, text='The war that began that day would last six years.'),
    dict(at=9.4, to=12.8, text='In three days, nearly 1.5 million people\nwere evacuated across Britain.', y=880),
    dict(at=13.1, to=16.2, text='Most were children.'),
    dict(at=17.6, to=20.9, text='London was bombed for 57 nights in a row.'),
    dict(at=21.2, to=24.9, text='The Blitz killed more than 40,000 civilians.'),
    dict(at=26.4, to=29.4, text='Leningrad. 872 days under siege.', x=720),
    dict(at=29.7, to=32.8, text='Hundreds of thousands starved.', x=720),
    dict(at=34.4, to=38.2, text='Six million Jews were murdered in the Holocaust.', y=250),
    dict(at=38.5, to=42.0, text='Around 1.5 million of them were children.', y=250),
    dict(at=45.6, to=48.4, text='More than 55 million people died.'),
    dict(at=48.7, to=51.2, text='Most of them were civilians.'),
    dict(at=52.6, to=55.6, text='2 September 1945', size=66, y=230),
    dict(at=57.0, to=61.6, text='Remember them.', size=84, y=250),
]


def smooth(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def progress(shot, t):
    """How far along its path a shot's camera is, 0 to 1. Slow at both ends, never quite still."""
    s = SHOTS[shot]
    a, b = s['start'], s['end']
    if shot == 'ruin':  # hold the matching view while the past fades
        a += RETURN
    x = min(max((t - a) / (b - a), 0), 1)
    return .55 * x + .45 * smooth(x) if shot != 'ruin' else x * x * (2 - x)
