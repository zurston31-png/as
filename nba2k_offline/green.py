"""Offline-only shot timer for NBA 2K26 on Windows, Xbox-style controllers.

    pip install vgamepad          once; also installs the ViGEmBus driver
    python green.py my_jumper     one saved timing per name
    python green.py --test        self-check, runs anywhere

Hold X to shoot and keep holding: the script lets go for you. Quick taps
(steals, pump fakes) and every other button pass through unchanged.
After a miss, F6 = "that was early", F7 = "that was late". Ctrl+C quits.
"""
import json
import socket
import sys
import time
from pathlib import Path

X = 0x4000  # XInput bit for the X button
EARLY, LATE = 0x75, 0x76  # virtual-key codes: F6, F7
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


def release_x(buttons, held_ms, ms):
    """Buttons to send to the game: X is dropped once held for ms."""
    return buttons & ~X if held_ms >= ms else buttons


def main(name):
    import ctypes
    from vgamepad import VX360Gamepad
    from vgamepad.api import XUSB_REPORT

    class State(ctypes.Structure):  # XINPUT_STATE
        _fields_ = [("packet", ctypes.c_uint32), ("pad", XUSB_REPORT)]

    user32, xinput = ctypes.windll.user32, ctypes.windll.xinput1_4
    state = State()

    def read(slot):
        return xinput.XInputGetState(slot, ctypes.byref(state)) == 0

    # Find the real pad before creating the virtual one, which also takes a slot.
    slot = next((i for i in range(4) if read(i)), None)
    if slot is None:
        sys.exit("No Xbox-style controller found.")
    virtual = VX360Gamepad()

    profiles = json.loads(PROFILES.read_text()) if PROFILES.exists() else {}
    p = profiles.setdefault(name, {"ms": 500, "step": 64, "last": 0})
    print(f"{name}: {p['ms']:.0f} ms. Hold X = shoot, F6 = early, F7 = late")
    was_down = {EARLY: False, LATE: False}
    x_since = None
    while read(slot):
        now = time.perf_counter()
        if not state.pad.wButtons & X:
            x_since = None
        elif x_since is None:
            if online():
                sys.exit("Internet is connected. Disconnect to use this.")
            x_since = now
        if x_since is not None:
            state.pad.wButtons = release_x(
                state.pad.wButtons, (now - x_since) * 1000, p["ms"])
        virtual.report = state.pad
        virtual.update()

        for key in was_down:
            down = bool(user32.GetAsyncKeyState(key) & 0x8000)
            if down and not was_down[key]:
                tune(p, 1 if key == EARLY else -1)
                PROFILES.write_text(json.dumps(profiles, indent=2))
                print(f"{name}: {p['ms']:.0f} ms")
            was_down[key] = down
        time.sleep(0.001)
    sys.exit("Controller disconnected.")


def test():
    for target in (300, 517, 640, 900):
        p = {"ms": 500, "step": 64, "last": 0}
        for _ in range(30):
            if abs(p["ms"] - target) <= 8:
                break
            tune(p, 1 if p["ms"] < target else -1)
        assert abs(p["ms"] - target) <= 8, (target, p)
    other = 0x0100  # LB
    assert release_x(X | other, 499, 500) == X | other
    assert release_x(X | other, 500, 500) == other
    print("ok")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        test() if sys.argv[1] == "--test" else main(sys.argv[1])
    except KeyboardInterrupt:
        pass
