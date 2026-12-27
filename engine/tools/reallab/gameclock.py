import os
import time as _t
WANT = SPEED = min(max(float(os.environ.get('OSBOT_SPEED', '1')), 0.25), 1.0)
_T0 = _R0 = _t.time()
wall = _t.time

def time():
    return _t.time() if WANT == 1.0 else _T0 + (_t.time() - _R0) * SPEED

def follow(speed):
    global SPEED, _T0, _R0
    if WANT != 1.0:
        now = _t.time()
        _T0, _R0, SPEED = (_T0 + (now - _R0) * SPEED, now, float(speed))

def time_ns():
    return _t.time_ns()

def sleep(s):
    _t.sleep(s / SPEED)

def __getattr__(name):
    return getattr(_t, name)
