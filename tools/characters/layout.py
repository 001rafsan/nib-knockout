"""UV layout shared by the texture baker (system python) and Blender.
Source: MakeHuman base UV (v up). Atlas: v up as well. Regions are given in image space (y down), 0..1.
Each entry: name, source rect (x0,y0,x1,y1), rotate (True: source is turned 90 deg clockwise so the face is upright),
target rect in the atlas (x0,y0,x1,y1)."""
REG = [
    ("head",    (0.636, 0.172, 1.000, 0.862), True,  (0.000, 0.000, 1.000, 0.5275)),
    ("handl",   (0.355, 0.795, 0.560, 0.995), False, (0.000, 0.540, 0.290, 0.823)),
    ("handr",   (0.565, 0.795, 0.770, 0.995), False, (0.300, 0.540, 0.590, 0.823)),
    ("neck",    (0.190, 0.018, 0.572, 0.200), False, (0.000, 0.830, 0.330, 0.987)),
    ("mouth",   (0.752, 0.858, 0.930, 0.995), False, (0.600, 0.540, 0.830, 0.717)),
    ("sockets", (0.005, 0.360, 0.158, 0.458), False, (0.600, 0.730, 0.830, 0.877)),
    ("wristl",  (0.000, 0.130, 0.170, 0.255), False, (0.340, 0.830, 0.540, 0.977)),
    ("wristr",  (0.590, 0.130, 0.770, 0.255), False, (0.550, 0.880, 0.720, 0.998)),
]

def find(u, v):
    """region for a face centre, or None (that skin is never exposed)"""
    y = 1 - v
    for r in REG:
        s = r[1]
        if s[0] <= u <= s[2] and s[1] <= y <= s[3]:
            return r
    return None

def remap(r, u, v):
    y = 1 - v
    s, t = r[1], r[3]
    a = (u - s[0]) / (s[2] - s[0]); b = (y - s[1]) / (s[3] - s[1])
    if r[2]:  # 90 deg clockwise: left edge goes to the top
        a, b = 1 - b, a
    return t[0] + a * (t[2] - t[0]), 1 - (t[1] + b * (t[3] - t[1]))
