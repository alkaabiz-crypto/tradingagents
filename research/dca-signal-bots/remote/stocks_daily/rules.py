RULES = {  # copied unchanged from /home/user/dca/portall.py: sig, (dirm,win,step,stepm,ne,am,tp,stop,exit,addm), filt
 'A %R2-80 calm': (('wr', 2, 80), ('both', 'once', .15, 1.0, 2, 1.5, .5, 3.0, 'sigoff', 0), 'calm'),
 'B %R2-80 calm 5-day': (('wr', 2, 80), ('both', 'once', .6, 1.5, 1, 2.0, .5, 3.0, '5day', 0), 'calm'),
 'U %R5-90 calm': (('wr', 5, 90), ('long', 'day', .6, 1.0, 1, 2.0, .3, 1.5, 'none', 1), 'calm'),
 'I IBS long': ('ibs', ('long', 'once', .25, 1.5, 2, 1.0, .5, 0.0, 'sigoff', 0), 'none'),
 'T IBS<0.1 all-day': ('ibs10', ('long', 'day', .4, 1.0, 1, 2.0, .5, 3.0, '5day', 0), 'none'),
 'W Turnaround Tue': ('turn_tue', ('long', 'day', .6, 1.0, 1, 2.0, .5, 3.0, '5day', 1), 'none'),
 'D 2-signal dip': ('dip2', ('long', 'once', .4, 1.5, 1, 2.0, .5, 3.0, 'sigoff', 1), 'calm'),
 'Q 3-signal quick dip': ('dip3', ('long', 'day', .15, 1.5, 0, 1.0, .15, 0.0, 'sigoff', 1), 'calm'),
 'L 5-day low': ('low5', ('both', 'once', .25, 1.0, 1, 1.5, .3, 0.0, '5day', 1), 'none'),
}
