# STM32G4 Bare Metal DSP

Bare metal STM32G474RE firmware that drives the ADC at 2 MSa/s, demodulates a 29 kHz CW carrier into I and Q on the chip in real time, and streams the magnitude, phase and a heartbeat to a USB virtual COM port. Three Python host tools plot the stream live or capture it for offline review.

Read `CASE_STUDY.pdf` first for the engineering write up.

## What it solves

The project sits in low cost signal processing and instrumentation. A metal detector front end, the CW Detector project this firmware is the phase two of, drives a 29 kHz coil and needs the receive side demodulated into I and Q to read magnitude and phase changes when a target passes the coil. A typical build reaches for a Cortex M7 with the DSP library and a vendor IDE. The cheaper build uses a Nucleo G474RE, ADC1 at 2 MSa/s clocked by TIM6, a DMA1 ring buffer in two halves, and a length 69 cosine and sine lookup table that demodulates the carrier on the chip without any vendor middleware. The result is a sub two dollar MCU producing I and Q at the same rate the front end runs, and a USB stream the bench host can plot live.

The hardware is a Nucleo G474RE board with the CW detector module op amp output wired to PA0 on CN8 pin 1 and the detector ground tied to CN6 pin 6 or 7. Absolute max on PA0 is 3.6 V and the op amp swings about 1.5 Vpp around 1.0 V DC, well inside.

## Folders

| Folder | What it is |
|---|---|
| `firmware/` | The bare metal firmware. `main.c` is clock, ADC, DMA, TIM6 and the IQ demod. `startup.c` is the vector table and the FPU enable. `linker.ld` maps 512K flash and 128K RAM. `Makefile` builds, flashes and erases. |
| `host_tools/` | Python tools for the bench. `live_iq.py` is the live dashboard with calibration buttons, `plot_iq.py` is the offline magnitude and phase capture, `plot_burst.py` is the raw waveform snapshot. |
| `reference_outputs/` | Example plots from the bench so a new operator can confirm the firmware is doing what it should before wiring the detector module. |
| `bench/`, `figures/` | Bench photos and figures used in the case study. |

## Stack

STM32G474RE Cortex M4 with the FPU enabled, bare metal (no HAL, no RTOS), TIM6 triggered ADC1 at 2 MSa/s, DMA1 circular ring buffer, length 69 cos and sin LUT for the IQ demod, USB CDC at 2 Mbaud, Python with numpy and matplotlib on the host.

## Build sketch

From `firmware/` run `make` and `make flash`. The ST Link on the Nucleo handles the flash. From `host_tools/` run `python live_iq.py` after `pip install -r ../requirements.txt`. Wire the detector module output to PA0 on CN8 pin 1 and the ground to CN6 pin 6 or 7.
