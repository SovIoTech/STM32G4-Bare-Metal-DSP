"""
Live capture of the I/Q demod stream from G474 over COM13 @ 2 Mbaud.
Plots magnitude and phase vs time, and prints heartbeat values.

Bring a metal target near the detector coil during the capture and
watch the magnitude trace dip.
"""

import sys
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import serial

PORT     = os.environ.get("G474_PORT", "COM13")
BAUD     = 2_000_000
HERE     = Path(__file__).parent
DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 8


def main() -> int:
    print(f"capturing {DURATION} s of I/Q stream from {PORT}...")
    mag:   list[float] = []
    phase: list[float] = []
    t:     list[float] = []
    hbs:   list[int]   = []

    t0 = time.time()
    deadline = t0 + DURATION
    ser = serial.Serial()
    ser.port = PORT
    ser.baudrate = BAUD
    ser.timeout = 0.5
    ser.dtr = False
    ser.rts = False
    ser.open()
    with ser:
        ser.reset_input_buffer()
        while time.time() < deadline:
            line = ser.readline().decode(errors="ignore").strip()
            if not line:
                continue
            if line.startswith("HB:"):
                try:
                    hbs.append(int(line[3:]))
                    print(f"  {line}")
                except ValueError:
                    pass
                continue
            if line.startswith("M:") and ",P:" in line:
                try:
                    m_str, p_str = line.split(",P:", 1)
                    m_v = int(m_str[2:]) / 1000.0
                    p_v = int(p_str)      / 1000.0
                    mag.append(m_v)
                    phase.append(p_v)
                    t.append(time.time() - t0)
                except ValueError:
                    pass

    print(f"got {len(mag)} M/P samples, {len(hbs)} heartbeats")
    if not mag:
        print("no I/Q data received", file=sys.stderr)
        return 1

    fig, (ax_m, ax_p) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True)

    ax_m.plot(t, mag, linewidth=1.2, color="#1f77b4")
    ax_m.set_title(
        f"Carrier magnitude (I/Q) - {len(mag)/DURATION:.0f} updates/s, "
        f"mean = {sum(mag)/len(mag):.1f}, "
        f"range = [{min(mag):.1f}, {max(mag):.1f}]"
    )
    ax_m.set_ylabel("|I + jQ|  (arb. units)")
    ax_m.grid(True, alpha=0.3)

    ax_p.plot(t, phase, linewidth=0.6, color="#d62728")
    ax_p.set_title("Carrier phase (rad) - drifts due to LUT freq offset")
    ax_p.set_xlabel("t (s)")
    ax_p.set_ylabel("atan2(Q, I)")
    ax_p.set_ylim(-3.3, 3.3)
    ax_p.grid(True, alpha=0.3)

    fig.tight_layout()
    out = HERE / "iq.png"
    fig.savefig(out, dpi=130)
    print(f"saved {out}")

    if hbs:
        print(f"heartbeats: min={min(hbs)} max={max(hbs)} "
              f"mean={sum(hbs)/len(hbs):.1f} (target 1000)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
