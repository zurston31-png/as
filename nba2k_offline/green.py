"""Offline-only shot timer for NBA 2K26 on Windows, keyboard controls.

    python green.py my_jumper      one saved timing per name
    python green.py --test         self-check, runs anywhere

Tap P to shoot: the script holds the shot key and releases it for you.
After a miss, F6 = "that was early", F7 = "that was late". Ctrl+C quits.
"""
import json
import socket
import sys
import time
from pathlib import Path

TRIGGER, EARLY, LATE = 0x50, 0x75, 0x76  # virtual-key codes: P, F6, F7
SHOT_SCAN = 0x4C  # scan code of numpad 5; change if your shot key differs
PROFILES = Path(__file__).with_name("profiles.json")


def online():
    """True if the PC has a route to the internet. UDP connect sends nothing."""
    # shortcut: checks IPv4 only, add an AF_INET6 check for IPv6-only networks
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("8.8.8.8", 53))
            return True
        except OSError:
            return False


def tune(p, direction):
    """direction +1 = was early, hold longer; -1 = was late, hold shorter."""
    if p["last"] == -direction:  # overshot the window, so take smaller steps
        p["step"] = max(p["step"] / 2, 4)
    p["last"] = direction
    p["ms"] = min(max(p["ms"] + direction * p["step"], 50), 1500)


def shoot(user32, ms):
    user32.keybd_event(0, SHOT_SCAN, 0x8, 0)  # 0x8 = scan code, 0x2 = key up
    try:
        end = time.perf_counter() + ms / 1000
        time.sleep(max(ms / 1000 - 0.02, 0))
        while time.perf_counter() < end:  # sleep alone can be 15 ms off
            pass
    finally:
        user32.keybd_event(0, SHOT_SCAN, 0x8 | 0x2, 0)


def main(name):
    import ctypes
    user32 = ctypes.windll.user32
    profiles = json.loads(PROFILES.read_text()) if PROFILES.exists() else {}
    p = profiles.setdefault(name, {"ms": 500, "step": 64, "last": 0})
    print(f"{name}: {p['ms']:.0f} ms. P = shoot, F6 = early, F7 = late")
    was_down = dict.fromkeys((TRIGGER, EARLY, LATE), False)
    while True:
        for key in was_down:
            down = bool(user32.GetAsyncKeyState(key) & 0x8000)
            pressed = down and not was_down[key]
            was_down[key] = down
            if not pressed:
                continue
            if key == TRIGGER:
                if online():
                    sys.exit("Internet is connected. Disconnect to use this.")
                shoot(user32, p["ms"])
            else:
                tune(p, 1 if key == EARLY else -1)
                PROFILES.write_text(json.dumps(profiles, indent=2))
                print(f"{name}: {p['ms']:.0f} ms")
        time.sleep(0.002)


def test():
    for target in (300, 517, 640, 900):
        p = {"ms": 500, "step": 64, "last": 0}
        for _ in range(30):
            if abs(p["ms"] - target) <= 8:
                break
            tune(p, 1 if p["ms"] < target else -1)
        assert abs(p["ms"] - target) <= 8, (target, p)

    class Keys:
        events = []

        def keybd_event(self, vk, scan, flags, extra):
            self.events.append((flags, time.perf_counter()))

    shoot(Keys(), 200)
    (down, t0), (up, t1) = Keys.events
    assert (down, up) == (0x8, 0xA) and 0.2 <= t1 - t0 < 0.21, t1 - t0
    print("ok")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        test() if sys.argv[1] == "--test" else main(sys.argv[1])
    except KeyboardInterrupt:
        pass
