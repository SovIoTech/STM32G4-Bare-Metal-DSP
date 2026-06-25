"""
Live capture from G474 stage 3 over COM13 @ 2 Mbaud.
Produces two plots:
  1. burst.png    -> raw waveform from the most recent "# raw begin/end" snapshot
  2. vpp.png      -> Vpp time series from the "V smoothed instant min max" stream

Default capture duration is 5 s; pass an integer arg to change.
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
FS_HZ    = 240_113
VREF     = 3.3
HERE     = Path(__file__).parent
DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 5


def main() -> int:
    print(f"capturing for {DURATION} s from {PORT}...")
    raw: list[int] = []
    raw_in = False
    vpp_smoothed: list[int] = []
    vpp_instant:  list[int] = []
    vpp_min:      list[int] = []
    vpp_max:      list[int] = []
    t_vpp:        list[float] = []

    t0 = time.time()
    deadline = t0 + DURATION
    with serial.Serial(PORT, BAUD, timeout=0.5) as ser:
        ser.reset_input_buffer()
        last_raw: list[int] = []
        while time.time() < deadline:
            line = ser.readline().decode(errors="ignore").strip()
            if not line:
                continue
            if line == "# raw begin":
                raw = []
                raw_in = True
                continue
            if line == "# raw end":
                if raw:
                    last_raw = raw
                raw_in = False
                continue
            if raw_in:
                if line.isdigit():
                    raw.append(int(line))
                continue
            if line.startswith("V "):
                parts = line.split()
                if len(parts) == 5:
                    try:
                        vpp_smoothed.append(int(parts[1]))
                        vpp_instant .append(int(parts[2]))
                        vpp_min     .append(int(parts[3]))
                        vpp_max     .append(int(parts[4]))
                        t_vpp.append(time.time() - t0)
                    except ValueError:
                        pass

    print(f"got {len(vpp_smoothed)} Vpp samples, "
          f"{len(last_raw)} raw samples in latest snapshot")

    if not vpp_smoothed:
        print("no Vpp data received", file=sys.stderr)
        return 1

    cts_to_v = VREF / 4095.0

    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(t_vpp, [x * cts_to_v for x in vpp_smoothed],
            label="Vpp smoothed (102 ms)", linewidth=1.8, color="#1f77b4")
    ax.plot(t_vpp, [x * cts_to_v for x in vpp_instant],
            label="Vpp instant (8.5 ms)", linewidth=0.6,
            color="#888888", alpha=0.7)
    ax.set_title(
        f"Carrier Vpp time series, fs = {FS_HZ/1e3:.1f} kSa/s, "
        f"output rate ~{len(vpp_smoothed)/DURATION:.0f} Hz"
    )
    ax.set_xlabel("t (s)")
    ax.set_ylabel("Vpp (V)")
    ax.set_ylim(0, max(0.2, max(vpp_smoothed) * cts_to_v * 1.15))
    ax.legend(loc="upper right")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    out = HERE / "vpp.png"
    fig.savefig(out, dpi=130)
    print(f"saved {out}")

    if last_raw:
        t_us = [i / FS_HZ * 1e6 for i in range(len(last_raw))]
        v    = [x * cts_to_v for x in last_raw]
        fig2, ax2 = plt.subplots(figsize=(11, 4))
        ax2.plot(t_us, v, "-", linewidth=0.9, color="#d62728")
        ax2.set_title(
            f"Latest waveform snapshot, N = {len(last_raw)} samples "
            f"({len(last_raw)/FS_HZ*1e3:.2f} ms)"
        )
        ax2.set_xlabel("t (us)")
        ax2.set_ylabel("V")
        ax2.grid(True, alpha=0.3)
        fig2.tight_layout()
        out2 = HERE / "burst.png"
        fig2.savefig(out2, dpi=130)
        print(f"saved {out2}")

    sm_v = [x * cts_to_v for x in vpp_smoothed]
    print(f"Vpp_smoothed:  min={min(sm_v):.3f} V  "
          f"mean={sum(sm_v)/len(sm_v):.3f} V  max={max(sm_v):.3f} V")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
