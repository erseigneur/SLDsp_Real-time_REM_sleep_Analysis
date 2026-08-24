# Real-Time REM Detection from Fiber Photometry

This repository contains a custom Bonsai workflow and Python code used for real-time detection of REM sleep transitions using fiber photometry data from spinal-projecting sublaterodorsal (SLD) neurons.

## Overview

The detection script receives a live photometry signal over OSC, performs real-time polynomial detrending/filtering, compares the resulting activity pattern with a predefined reference pattern, and identifies REM transitions when correlation and activity thresholds are met.

The full-featured Python script included here (`RealTimePolyReg_Plotting_AirPuff.py`) also:

* displays the processed signal in a live plot;
* prints the time of each detection;
* saves detection times to a text file; and
* sends a digital output through an Arduino Uno Rev3 single-board microcontroller to trigger an experimental stimulus (here: opening and closing a solenoid valve to deliver an air puff).

## Script Variants
Additional script variants are included in the repository. They use the same core detection approach but differ in output/display behavior:

* **RealTimePolyReg_plotting_AirPuff.py:** performs real-time detection, displays the live processed trace, logs detection times, and sends the digital trigger used for air-puff stimulation.
* **RealTimePolyReg_Plotting_PrintTime.py:** performs real-time detection and live plotting and records detection times without sending the stimulus trigger.
* **RealTimePolyReg_PrintTime:** performs the same real-time detection without the graphical display; records detection times without sending the stimulus trigger.

## Data acquisition and real-time processing
Photometry data were acquired using the Neurophotometrics FP3002 fiber photometry system (Neurophotometrics, San Diego, CA) with Bonsai software at a sampling rate of 32 Hz, with both the 470-nm and 415-nm lasers set to 15%–20% power. The Bonsai workflow receives the photometry signal from the acquisition hardware and transmits the signal to the Python detection software using Open Sound Control (OSC). The Python software receives the photometry signal at /photometry/signal, performs real-time signal processing and REM-transition detection, and, depending on the script variant, records the detection time and/or generates a digital output used to trigger the experimental stimulus.

## Output

At launch, the Python script asks for:

* animal ID
* stimulation duration in seconds

Detection times are saved to a text file with the naming convention:

```text
<animalID>_closedLoop_<date>.txt
```

The full-featured version also opens a live plot of the processed signal.

## Hardware Configuration

The current script is configured to connect to an Arduino-compatible board using:

```text
COM6
```

and uses digital pin 2 for the stimulus-trigger output.

These settings are hardware- and computer-specific and may need to be changed before use on another system.

## Python Dependencies

The script uses the following external Python packages:

```text
numpy
pyserial
python-osc
pyfirmata2
PyQt6
pglive
```

## Notes on Reproducibility

Several parameters are currently hard-coded in the script, including the reference activity pattern, correlation thresholds, sample rate, polynomial order, analysis-window length, OSC settings, serial port, and digital output pin. These values should be reviewed before adapting the code to another acquisition system or experimental setup.

The code is provided to document and reproduce the real-time REM-detection procedure used in the associated study. It has not been developed or validated as a general-purpose software package.

## Citation

If you use this code, please cite the associated publication:

> Seigneur et al. “REM sleep readiness and duration are encoded during NREM by spinal-projecting SLD neurons.” *Nature Communications*. [Add publication year, volume, pages/article number, and DOI when available.]

## License

This software is made available under the MIT License. See the LICENSE file for details.
