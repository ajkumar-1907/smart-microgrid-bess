> Archived V3 instructions. The fixed-step Case 4 run diverged. Use [V3.1](../../current/v31/README.md) for the adaptive solver and see [diagnostics](diagnostics/README.md).

# G+2 Delhi microgrid | V3 switching study
Anuj Kumar • Electrical Engineering • DTU

## First run
Extract the ZIP fully. Open the folder containing run_v3.m as the Current Folder in MATLAB R2026b with Simulink and Simscape. The folder must be writable. No older project or Specialized Power Systems library required.

    R = run_v3(9)

This compiles +g2v3 into g2v3_lib.slx, creates G2_V3_Switching.slx and simulates 5 ms. The first call may take a while. Inspect the Command Window. The short smoke test cannot establish steady state. The saved model defaults to the full 240 ms case 1. Run each case with the wrapper to apply its overrides and save plots.

    R1 = run_v3(1)
    R2 = run_v3(2)
    R3 = run_v3(3)
    R4 = run_v3(4)

Alternatively run R = run_v3(0) for all four. check_v3 runs the controller alone on prescribed three-phase measurements, without Simscape. For a build error use dbstop if error or send the full diagnostic including the first Caused by section. If changing SSC or controller source, close the V3 model and library, move both generated SLX files to a backup directory and run again. Existing SLX files are reused. Results for the same case are replaced on rerun.

## Design
The original V2 Utility, Transformer, PCC, Meter and Branch component files are reused directly. V3 replaces the PCS with six separate Simscape IGBT components and six reverse parallel diodes. The DC rails share a 200 kWh Thevenin battery at 50% SOC and a precharged 5 mF capacitor. The battery uses 700 + 120 SOC volts and 80 milliohm. IGBT forward model 1 V + 5 milliohm, diode 0.9 V + 5 milliohm. The assumed 1 megohm leakage paths regularize floating nodes. A three-phase LCL component includes both current probes, per-phase 0.7/0.3 mH, 20/10 milliohm windings and 20 uF with 2 ohm series damping. Filter capacitors start near the initial grid voltages. No cold-start precharge study.

The 11 kV source feeds the 315 kVA 433 V secondary through the transformer equivalent. Office, private EV, PV and diesel branches retain V2's instantaneous balanced admittance approximation at the 415 V design bus. PV and EV are commanded nominal powers. Actual power varies with voltage. Transformer impedance and reactive branches are fundamental-frequency approximations. Harmonic propagation through this network is exploratory.

The controller samples delayed abc measurements every microsecond. An SRF PLL supplies the grid angle for decoupled dq current PI control. Positive P and Q represent injected active and lagging reactive power. The island uses a separate 50 Hz internal oscillator initialized from the PLL, voltage magnitude restoration and virtual resistance. Min/max injected PWM at 10 kHz includes two ticks of blanking, dead-time compensation and capacitor-current damping. The latched trip checks converter current, DC voltage and SOC after 10 ms startup. Gate blocking leaves diode conduction possible. This is a simulation exercise, with no hardware protection or semiconductor thermal validation.

## Experiments
1. Grid P/Q schedule. Ramp to 41 kW, step to 61 kW and 12 kvar at 80 ms, charge at 30 kW from 160 ms. V3 has different losses, filter and Q targets from the earlier bridge.
2. PCC opens at 80 ms. Shed EV, PV and general office. Hold 41 kW nominal, add 20 kW from 120 to 180 ms. Inspect the full transfer transient and settled voltage.
3. Grid cloud. PV nominal falls from 55.352 to 5.5352 kW at 80 ms and recovers at 160 ms. DLM adjusts EV nominal demand. PCS targets zero power.
4. Island at 80 ms, block gates at 140 ms, apply diesel source at 180 ms. This models a commanded PCS outage and simplified standby transfer. It does not simulate a semiconductor short or engine startup.

These short windows use a new supervisor. V2 retains its original 18 s synchronisation, slip rejection, dwell and reclosing studies. V3 does not reclose. The V2 annual model and historic studies are unaffected.

## Outputs and evidence
outputs/case_N.mat contains table T. I1a/b/c are converter currents and Ia/b/c are filter output currents. VLL is instantaneous three-phase magnitude, equivalent to line RMS only for balanced sinusoids. Hz is a PLL estimate, unreliable during outages. The metrics CSV separately calculates actual A–B RMS in 40 ms windows. The harmonic CSV lists harmonic order then three RMS spectra. Phase A THD uses bins 2–50 relative to fundamental, undefined below 1 A fundamental. It excludes carrier harmonics. Gate plots display phase A. Full runs write white PNG, PDF and editable FIG.

Review trip flags, gate timing, raw extrema and the provisional performance warnings. Metrics alone do not validate the controller. No V3 results are prefilled. Fixed-step ode14x at 1 us is a starting point. Compare a finer electrical solver step with controller period held fixed before trusting switching spikes. No hardware or compliance claims.

Offline checks performed during packaging: MISS_HIT MATLAB lint, Python verify.py (component inventory, signal sizes, analytical P/Q and nominal EV calculation). MATLAB, sscbuild, generated wiring, numerical stability and closed-loop results require local testing. The ZIP contains builder source, not precompiled SLX files.
