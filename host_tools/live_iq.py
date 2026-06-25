"""
G474 I/Q live plot with sigma-based detection + ferrous classification.

Detection
---------
1. On startup, hold the baseline open for CAL_S seconds. Whatever M
   looks like in that window becomes the no-metal reference.
2. After that, baseline updates very slowly (BASELINE_TAU_S = 30 s)
   so the script does not absorb a persistent target like a coin
   sitting next to the coil. This matches how the pinpointer beeper
   behaves: latch the no-metal level once, then react to deviations.
3. Trigger when  M < baseline - max(N_SIGMA*sigma, MIN_REL_DROP*baseline).
4. Exit alarm only after EXIT_K_SAMPLES consecutive samples within
   N_SIGMA_EXIT*sigma of baseline (strict exit, no flicker).
5. Press 'R' over the plot window at any time to re-baseline.

Classification
--------------
Unwrapped dphi/dt (rad per window) is tracked with its own baseline.
While alarmed, ddphi = dphi_now - dphi_base is averaged. After the
event ends (or at any moment during) sign of ddphi labels FERROUS vs
NON-FERROUS. Sign mapping depends on circuit polarity; if your known
samples come out swapped, flip CLASS_THR sign or the two strings.

Usage:
    python live_iq.py            # 5 s window
    python live_iq.py 10         # 10 s window
"""

import os
import sys
import time
import math
import threading
from collections import deque

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Rectangle
from matplotlib.widgets import Button
import serial

PORT             = os.environ.get("G474_PORT", "COM13")
BAUD             = 2_000_000
WINDOW_S         = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0

EXPECTED_HZ      = 1000
KEEP_POINTS      = 1000

# Detection tunables
CAL_S            = 2.0          # power-on baseline capture window
BASELINE_TAU_S   = 30.0         # slow tracking after cal
SIGMA_TAU_S      = 8.0
SIGMA_CLAMP_PCT  = 0.03         # cap effective sigma at 3% of baseline
                                # (so an off-rails signal cannot blow up
                                # the trigger threshold and deafen us)

# Percentage-based hysteresis (primary, matches pinpointer behaviour)
ENTER_PCT        = 0.020        # drop below baseline by this fraction -> alarm
EXIT_PCT         = 0.005        # climb back to within this fraction  -> exit

# Sigma branch (secondary, only used when noise is very low)
N_SIGMA          = 4.0
N_SIGMA_EXIT     = 1.0

EXIT_K_SAMPLES   = 50           # 50 ms of in-band needed to exit

# Signal-lost watchdog
SIG_LOST_LOW     = 5.0          # |M| below this for SIG_LOST_S -> lost
SIG_LOST_S       = 1.0

# Classification tunables
DPHI_TAU_S       = 3.0
CLASS_THR        = 0.05         # fallback rad/window threshold when
                                # no learned signatures are available
SIG_CAL_S        = 2.0          # button-cal duration per material
SIG_MIN_SAMPLES  = 200          # need this many in-band samples to lock

REFRESH_HZ       = 30
BUF_LEN          = int(WINDOW_S * EXPECTED_HZ * 1.2)

# ------------------------------------------------------------------

class Stream:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.t   = deque(maxlen=BUF_LEN)
        self.mag = deque(maxlen=BUF_LEN)
        self.phs = deque(maxlen=BUF_LEN)
        self.stop = False
        self.t0   = time.time()
        self.hb   = 0
        self.hb_age = 0.0
        self.total = 0          # absolute sample count (does not roll)
        self.err = ""

    def reader(self) -> None:
        try:
            ser = serial.Serial()
            ser.port = PORT
            ser.baudrate = BAUD
            ser.timeout = 0.05
            ser.dtr = False
            ser.rts = False
            ser.open()
        except Exception as exc:
            self.err = f"open: {exc}"
            return

        buf = b""
        last_hb_t = time.time()
        with ser:
            ser.reset_input_buffer()
            while not self.stop:
                avail = ser.in_waiting
                chunk = ser.read(avail if avail else 1)
                if not chunk:
                    self.hb_age = time.time() - last_hb_t
                    continue
                buf += chunk
                while True:
                    nl = buf.find(b"\n")
                    if nl < 0:
                        break
                    line = buf[:nl].strip()
                    buf = buf[nl + 1:]
                    if not line:
                        continue
                    if line[:2] == b"M:":
                        comma = line.find(b",")
                        if comma < 0:
                            continue
                        try:
                            m = int(line[2:comma]) / 1000.0
                            p = int(line[comma + 3:]) / 1000.0
                        except ValueError:
                            continue
                        now = time.time() - self.t0
                        with self.lock:
                            self.t  .append(now)
                            self.mag.append(m)
                            self.phs.append(p)
                            self.total += 1
                    elif line[:3] == b"HB:":
                        try:
                            self.hb = int(line[3:])
                            last_hb_t = time.time()
                            self.hb_age = 0.0
                        except ValueError:
                            pass


def wrap_pi(x: float) -> float:
    return (x + math.pi) % (2.0 * math.pi) - math.pi


def classify(ddphi: float, st: dict) -> str:
    """
    Pick FERROUS vs NON-FERROUS using learned signatures when both are
    available (nearest-neighbour in ddphi space). Falls back to the
    fixed CLASS_THR if signatures are missing.
    """
    fe = st.get("sig_fe")
    nf = st.get("sig_nf")
    if fe is not None and nf is not None:
        return "FERROUS" if abs(ddphi - fe) < abs(ddphi - nf) else "NON-FERROUS"
    if fe is not None:
        return "FERROUS"     if abs(ddphi - fe) < CLASS_THR else "OTHER"
    if nf is not None:
        return "NON-FERROUS" if abs(ddphi - nf) < CLASS_THR else "OTHER"
    if   ddphi >  CLASS_THR: return "FERROUS"
    elif ddphi < -CLASS_THR: return "NON-FERROUS"
    return "UNCLASSIFIED"


# ------------------------------------------------------------------

def main() -> int:
    stream = Stream()
    th = threading.Thread(target=stream.reader, daemon=True)
    th.start()

    fig = plt.figure(figsize=(13.5, 6.5))
    ax = fig.add_axes([0.055, 0.13, 0.61, 0.78])

    line_mag, = ax.plot([], [], color="#1f77b4", linewidth=0.9, label="M")
    line_base, = ax.plot([], [], "--", color="#ff7f0e", linewidth=1.6,
                         label="baseline")
    line_thr,  = ax.plot([], [], ":",  color="#d62728", linewidth=1.2,
                         label="trigger level")

    ax.set_xlim(-WINDOW_S, 0)
    ax.set_ylim(0, 1)
    ax.set_xlabel("t (s, relative to now)   |   press 'R' to re-baseline")
    ax.set_ylabel("M = |I + jQ|  (arb.)")
    ax.set_title("G474 carrier magnitude - detection signal")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)

    side = fig.add_axes([0.68, 0.32, 0.31, 0.59])
    side.axis("off")

    status_rect = Rectangle((0.02, 0.80), 0.96, 0.18,
                            facecolor="#95a5a6", edgecolor="black",
                            linewidth=1.0, transform=side.transAxes)
    side.add_patch(status_rect)
    status_text = side.text(0.5, 0.89, "CAL...",
                            transform=side.transAxes,
                            ha="center", va="center",
                            color="white", fontsize=17, fontweight="bold")

    info_text = side.text(0.04, 0.74, "",
                          transform=side.transAxes,
                          ha="left", va="top",
                          family="monospace", fontsize=10)

    # ---- three buttons below the info text panel ----
    def start_cal(target: str):
        if not st["cal_done"]:
            st["cal_msg"] = "wait for baseline cal to finish"
            return
        if st["sig_lost"]:
            st["cal_msg"] = "no signal - cant calibrate"
            return
        st["cal_target"]    = target
        st["cal_start_t"]   = None      # set on first sample after click
        st["cal_collected"] = []
        st["cal_msg"]       = ""

    def reset_sigs(_evt=None):
        st["sig_fe"] = None
        st["sig_nf"] = None
        st["cal_target"] = None
        st["cal_msg"] = "signatures cleared"

    ax_btn_fe  = fig.add_axes([0.68, 0.20, 0.31, 0.08])
    ax_btn_nf  = fig.add_axes([0.68, 0.11, 0.31, 0.08])
    ax_btn_rst = fig.add_axes([0.68, 0.02, 0.31, 0.07])

    btn_fe  = Button(ax_btn_fe,  "Calibrate FERROUS  (2 s)",
                     color="#fde0c0", hovercolor="#fcc879")
    btn_nf  = Button(ax_btn_nf,  "Calibrate NON-FERROUS  (2 s)",
                     color="#cfe2fc", hovercolor="#a8c8f5")
    btn_rst = Button(ax_btn_rst, "Reset signatures",
                     color="#eeeeee", hovercolor="#cccccc")

    btn_fe .on_clicked(lambda _e: start_cal("FE"))
    btn_nf .on_clicked(lambda _e: start_cal("NF"))
    btn_rst.on_clicked(reset_sigs)

    NORMAL_BG  = "white"
    FERR_BG    = "#fff0e0"
    NONFER_BG  = "#e0f0ff"
    UNK_BG     = "#ffe5e5"
    CAL_BG     = "#f0f0f0"

    st = {
        "consumed":          0,
        "cal_samples":       [],
        "cal_done":          False,
        "cal_started_at":    None,
        "mag_base":          None,
        "mag_var":           0.25,
        "dphi_base":         0.0,
        "phase_prev":        None,
        "in_alarm":          False,
        "in_band_count":     0,
        "event_mag_min":     None,
        "event_ddphi_sum":   0.0,
        "event_ddphi_n":     0,
        "last_event_class":  "-",
        "last_event_drop":   0.0,
        "last_event_ddphi":  0.0,
        "ylim_t":            0.0,
        "rebaseline_req":    False,
        "sig_lost":          False,
        "sig_lost_since":    None,
        # learned material signatures (mean ddphi while metal present)
        "sig_fe":            None,
        "sig_nf":            None,
        # in-progress button calibration
        "cal_target":        None,        # "FE" or "NF"
        "cal_start_t":       None,
        "cal_collected":     [],
        "cal_msg":           "",
    }

    def on_key(event):
        if event.key in ("r", "R"):
            st["rebaseline_req"] = True
            st["cal_done"] = False
            st["cal_samples"] = []
            st["cal_started_at"] = None
            st["in_alarm"] = False
    fig.canvas.mpl_connect("key_press_event", on_key)

    def update(_frame):
        with stream.lock:
            total_now = stream.total
            if total_now == 0:
                return ()
            mag_all = list(stream.mag)
            phs_all = list(stream.phs)
            t_all   = list(stream.t)
            hb = stream.hb
            hb_age = stream.hb_age
            err = stream.err

        n_in_deque = len(mag_all)
        new_count  = max(0, min(total_now - st["consumed"], n_in_deque))
        st["consumed"] = total_now
        first_new = n_in_deque - new_count

        dt_w     = 1.0 / EXPECTED_HZ
        alpha_b  = dt_w / (BASELINE_TAU_S + dt_w)
        alpha_s  = dt_w / (SIGMA_TAU_S    + dt_w)
        alpha_d  = dt_w / (DPHI_TAU_S     + dt_w)

        for i in range(first_new, n_in_deque):
            m = mag_all[i]
            p = phs_all[i]

            if st["phase_prev"] is None:
                dphi = 0.0
            else:
                dphi = wrap_pi(p - st["phase_prev"])
            st["phase_prev"] = p

            # ---------- power-on calibration window ----------
            if not st["cal_done"]:
                if st["cal_started_at"] is None:
                    st["cal_started_at"] = t_all[i]
                st["cal_samples"].append(m)
                if (t_all[i] - st["cal_started_at"]) >= CAL_S:
                    # finalize baseline from the cal samples
                    cs = st["cal_samples"]
                    mean = sum(cs) / len(cs)
                    var  = sum((x - mean) ** 2 for x in cs) / max(1, len(cs))
                    st["mag_base"]  = mean
                    st["mag_var"]   = max(var, 1e-6)
                    st["dphi_base"] = dphi
                    st["cal_done"]  = True
                    st["cal_samples"] = []
                continue

            # ---------- material signature button-cal in progress ----------
            if st["cal_target"] is not None:
                if st["cal_start_t"] is None:
                    st["cal_start_t"] = t_all[i]
                elapsed = t_all[i] - st["cal_start_t"]
                # collect samples where M is meaningfully below baseline,
                # i.e. metal IS in fact loading the coil during cal
                dev_now = m - st["mag_base"]
                if -dev_now > 0.5 * ENTER_PCT * st["mag_base"]:
                    if st["phase_prev"] is not None:
                        st["cal_collected"].append(dphi - st["dphi_base"])
                if elapsed >= SIG_CAL_S:
                    if len(st["cal_collected"]) >= SIG_MIN_SAMPLES:
                        avg = sum(st["cal_collected"]) / len(st["cal_collected"])
                        if st["cal_target"] == "FE":
                            st["sig_fe"] = avg
                            st["cal_msg"] = f"FE locked ddphi={avg:+.3f}"
                        else:
                            st["sig_nf"] = avg
                            st["cal_msg"] = f"NF locked ddphi={avg:+.3f}"
                    else:
                        st["cal_msg"] = (f"cal FAIL: only "
                                         f"{len(st['cal_collected'])} samples "
                                         "below baseline - hold metal closer")
                    st["cal_target"]    = None
                    st["cal_start_t"]   = None
                    st["cal_collected"] = []

            # ---------- signal-lost detection (treat as no metal) ----------
            if abs(m) < SIG_LOST_LOW:
                if st["sig_lost_since"] is None:
                    st["sig_lost_since"] = t_all[i]
                elif (t_all[i] - st["sig_lost_since"]) >= SIG_LOST_S:
                    st["sig_lost"] = True
                    # while signal is lost, freeze EVERYTHING and drop alarm
                    st["in_alarm"] = False
                    continue
            else:
                st["sig_lost_since"] = None
                st["sig_lost"] = False

            # ---------- slow tracking outside alarm ----------
            if not st["in_alarm"]:
                dev = m - st["mag_base"]
                st["mag_base"]  = (1 - alpha_b) * st["mag_base"]  + alpha_b * m
                st["mag_var"]   = (1 - alpha_s) * st["mag_var"]   + alpha_s * dev * dev
                st["dphi_base"] = (1 - alpha_d) * st["dphi_base"] + alpha_d * dphi

            # ---------- detection: percentage hysteresis, sigma clamped ----------
            dev   = m - st["mag_base"]
            sigma = math.sqrt(max(st["mag_var"], 1e-9))
            sigma_eff = min(sigma, SIGMA_CLAMP_PCT * st["mag_base"])
            trip_drop = max(N_SIGMA * sigma_eff,
                            ENTER_PCT * st["mag_base"])
            exit_drop = max(N_SIGMA_EXIT * sigma_eff,
                            EXIT_PCT * st["mag_base"])
            below = -dev > trip_drop

            if below and not st["in_alarm"]:
                st["in_alarm"] = True
                st["in_band_count"] = 0
                st["event_mag_min"]   = m
                st["event_ddphi_sum"] = 0.0
                st["event_ddphi_n"]   = 0

            if st["in_alarm"]:
                if m < (st["event_mag_min"] or m):
                    st["event_mag_min"] = m
                ddphi = dphi - st["dphi_base"]
                st["event_ddphi_sum"] += ddphi
                st["event_ddphi_n"]   += 1

                # asymmetric exit: leave when M climbs back to within
                # exit_drop of baseline (overshoot above baseline also exits).
                if m >= (st["mag_base"] - exit_drop):
                    st["in_band_count"] += 1
                else:
                    st["in_band_count"] = 0
                if st["in_band_count"] >= EXIT_K_SAMPLES:
                    n_avg = st["event_ddphi_n"] or 1
                    ddphi_avg = st["event_ddphi_sum"] / n_avg
                    drop = (st["mag_base"]
                            - (st["event_mag_min"] or st["mag_base"])) \
                           / st["mag_base"]
                    cls = classify(ddphi_avg, st)
                    st["last_event_class"] = cls
                    st["last_event_drop"]  = drop
                    st["last_event_ddphi"] = ddphi_avg
                    st["in_alarm"] = False

        # ---------------- snapshot for display ----------------
        step = max(1, n_in_deque // KEEP_POINTS)
        ts = t_all[::step]
        ms = mag_all[::step]
        m_now = mag_all[-1]
        t_now = t_all[-1]

        if not st["cal_done"]:
            ax.set_facecolor(CAL_BG)
            status_rect.set_facecolor("#95a5a6")
            elapsed = (t_all[-1] - st["cal_started_at"]) if st["cal_started_at"] else 0.0
            status_text.set_text(f"CAL {elapsed:0.1f}/{CAL_S:0.1f}s")
            line_mag.set_data([tt - t_now for tt in ts], ms)
            line_base.set_data([], [])
            line_thr .set_data([], [])
            info_text.set_text(
                f"M now      {m_now:7.2f}\n"
                "\n"
                "Calibrating no-metal\n"
                "baseline. Keep coil\n"
                "away from metal until\n"
                "CAL completes.\n"
                "\n"
                f"HB         {hb}/s\n"
            )
            now = time.time()
            if now - st["ylim_t"] > 0.5 and ms:
                lo, hi = min(ms), max(ms)
                pad = max(0.3, (hi - lo) * 0.25)
                ax.set_ylim(lo - pad, hi + pad)
                st["ylim_t"] = now
            return (line_mag, status_rect, status_text, info_text)

        mag_base = st["mag_base"]
        sigma    = math.sqrt(max(st["mag_var"], 1e-9))
        sigma_eff = min(sigma, SIGMA_CLAMP_PCT * mag_base)
        trip     = max(N_SIGMA * sigma_eff, ENTER_PCT * mag_base)
        trigger_level = mag_base - trip
        rel_dev  = (m_now - mag_base) / mag_base if mag_base else 0.0
        sigmas_below = (mag_base - m_now) / sigma if sigma > 0 else 0.0

        line_mag .set_data([tt - t_now for tt in ts], ms)
        line_base.set_data([-WINDOW_S, 0], [mag_base, mag_base])
        line_thr .set_data([-WINDOW_S, 0], [trigger_level, trigger_level])

        now = time.time()
        if now - st["ylim_t"] > 0.5 and ms:
            lo = min(min(ms), trigger_level)
            hi = max(max(ms), mag_base)
            pad = max(0.3, (hi - lo) * 0.20)
            ax.set_ylim(lo - pad, hi + pad)
            st["ylim_t"] = now

        if st["sig_lost"]:
            status_rect.set_facecolor("#7f8c8d")
            status_text.set_text("SIGNAL LOST")
            ax.set_facecolor("#ececec")
        elif st["cal_target"] is not None:
            elapsed = (t_now - st["cal_start_t"]) if st["cal_start_t"] else 0.0
            tgt = "FERROUS" if st["cal_target"] == "FE" else "NON-FERROUS"
            status_rect.set_facecolor("#9b59b6")
            status_text.set_text(f"CAL {tgt} {elapsed:0.1f}/{SIG_CAL_S:0.1f}s")
            ax.set_facecolor("#f5ecf9")
        elif st["in_alarm"]:
            ddphi_now = (st["event_ddphi_sum"] / st["event_ddphi_n"]
                         if st["event_ddphi_n"] else 0.0)
            cls_now = classify(ddphi_now, st)
            if cls_now == "FERROUS":
                bg, sc = FERR_BG,  "#e67e22"
            elif cls_now == "NON-FERROUS":
                bg, sc = NONFER_BG,"#2980b9"
            else:
                bg, sc = UNK_BG,   "#e74c3c"
            status_rect.set_facecolor(sc)
            status_text.set_text(cls_now if cls_now != "UNCLASSIFIED" else "METAL (?)")
            ax.set_facecolor(bg)
        else:
            status_rect.set_facecolor("#2ecc71")
            status_text.set_text("NO METAL")
            ax.set_facecolor(NORMAL_BG)

        link_ok = (hb_age < 0.5) and (hb >= 950)
        link    = "OK" if link_ok else "?"

        fe_str = (f"{st['sig_fe']:+.3f} rad"
                  if st['sig_fe'] is not None else "(none)")
        nf_str = (f"{st['sig_nf']:+.3f} rad"
                  if st['sig_nf'] is not None else "(none)")

        info_text.set_text(
            f"M now      {m_now:7.2f}\n"
            f"baseline   {mag_base:7.2f}\n"
            f"sigma      {sigma:7.3f} (eff {sigma_eff:.2f})\n"
            f"rel dev    {rel_dev*100:+6.2f} %\n"
            "\n"
            f"trigger at\n"
            f"  M < baseline - {trip:.2f}\n"
            f"  ({ENTER_PCT*100:.1f}% enter | {EXIT_PCT*100:.1f}% exit)\n"
            "\n"
            f"signatures\n"
            f"  FE  {fe_str}\n"
            f"  NF  {nf_str}\n"
            f"  {st['cal_msg']}\n"
            "\n"
            f"last event\n"
            f"  class   {st['last_event_class']}\n"
            f"  drop    {st['last_event_drop']*100:6.2f} %\n"
            f"  ddphi   {st['last_event_ddphi']:+.3f} rad\n"
            "\n"
            f"HB         {hb}/s {link}\n"
            f"{err if err else ''}"
        )

        return (line_mag, line_base, line_thr,
                status_rect, status_text, info_text)

    interval_ms = int(1000 / REFRESH_HZ)
    anim = FuncAnimation(fig, update, interval=interval_ms,
                         blit=False, cache_frame_data=False)

    try:
        plt.show()
    finally:
        stream.stop = True
        th.join(timeout=0.5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
