import math
import torch
W, H = (1920, 1080)
PITCH, FOV, DIST = (math.radians(55), math.radians(33), 6500.0)
FOCAL = W / 2 / math.tan(FOV / 2)
S, C = (math.sin(PITCH), math.cos(PITCH))
LOOK_Y = 10.0

def project(p, z=0.0):
    x, y = (p[..., 0], p[..., 1] - LOOK_Y)
    depth = DIST + y * C - z * S
    return torch.stack([W / 2 + FOCAL * x / depth, H / 2 - FOCAL * (y * S + z * C) / depth], -1)

def unproject(px):
    u, v = ((px[..., 0] - W / 2) / FOCAL, (H / 2 - px[..., 1]) / FOCAL)
    y = v * DIST / (S - v * C)
    return torch.stack([u * (DIST + y * C), y + LOOK_Y], -1)
