# G+2 office microgrid • Version 2 feedback study

## Run in MATLAB R2026b
Unzip in a new writable folder. Keep +g2feedback intact. In MATLAB, set Current Folder to the folder containing run_v2.m. Requires Simulink, Simscape and MATLAB Function block support. No Python, external CSV, Version 1 library or powergui required.

    results = run_v2(1);

The builder creates g2feedback_lib.slx and G2_V2_Feedback.slx locally and runs one 18-second scenario. Allow time for compilation. Once case 1 passes, use results = run_v2(0) for all four or specify 2, 3 or 4 individually. The manual Run button uses the Case constant (default 1). The function applies temporary overrides. Inspect Bus scope near 5.2–5.28 s. Use the function for automatic export. A repeated case replaces its outputs. Save edits separately before rebuilding. The builder reuses existing model and library files. For a clean rebuild after code edits, close the two V2 systems, then use a fresh extraction with your edited source. If MATLAB stops, use disp(getReport(MException.last,'extended','hyperlinks','off')) to see details where supported, or copy the first complete error.

## Test plan
1. Disconnect at 2 s. Shed office and EV demand and trip PV. Increase critical demand from 41 to 61 kW at 5 s, restore at 7 s. The returning utility at 10 s has a 25 degree offset. The supervisor trims oscillator frequency and requires 250 ms continuously within the illustrative synchronism gates before reclosing.
2. Repeat with +0.6 Hz sustained utility frequency mismatch. PCC must remain open.
3. PCS fails at 6 s. The dead bus waits 3 s for idealised generator pickup. No grid reconnection.
4. Stay grid connected, with PV reduced to 10% between 5 and 11 s. EV headroom adjusts with PV.

Outputs in outputs/ include a white-background PNG, CSV and MAT per run. The MAT contains waves (three phase-to-neutral voltages) and T. Controller samples represent the prior electrical step. The first measurement is zero by initialization. Voltage is balanced line RMS. Instantaneous angle differentiation can spike at switching events. Inspect Hz over steady windows. PCS active and reactive power are reconstructed from the voltage across virtual resistance. EV_nom and PV_nom are 415 V setpoints. Actual power scales with voltage squared. The returned cell array holds the tables. Assertions check time step, state exclusivity, PCS and battery bounds, the transformer demand limit, and the expected event. Keep outputs from failed runs for diagnosis.

## Engineering basis
Custom electrical conserving ports carry all three phases. A MATLAB Function reads measured voltage through a 100 microsecond delay. No prerecorded voltage commands are required. Separate utility, transformer, breaker, PCS, DG, office, EV, PV, solver and meter blocks are instantiated. The balanced transformer uses 11 kV / 433 V, 315 kVA, 4.5 percent LV-referred impedance and assumed X/R 5. With 415 V as the load base, the EV scheduler derates nominal apparent demand to 210*(415/433)^2 kVA. This leaves headroom for voltage-dependent demand. Both terminal powers are checked after simulation. No export mode is exercised.

The 200 kWh battery uses an assumed 700 + 120 SOC open-circuit voltage, 80 milliohm series resistance and 96 percent converter efficiency. The PCS uses frequency droop and voltage integral action. It disconnects on excessive measured power. Grid-connected charging and annual optimisation stay in Version 1. The 320 kVA standby source has simplified transfer timing. The PV inverter is an equivalent negative conductance. This is a balanced averaged model. No switching devices, physical DC-link dynamics, transformer vector shift, flux, magnetic saturation, PLL, motor startup, relay coordination or validated hardware limits. Use for simulation only.

## Evidence and limitations
The two MATLAB sources passed MISS_HIT lint. No MATLAB runtime was available to compile the Simscape sources or verify model wiring. reference.csv is from the optional independent Python check.py only. Its ideal balanced phasor solve uses 180,000 steps per case. It cannot verify Simulink sample scheduling, port order or compilation. generate.py regenerates three of the included components and is unnecessary for MATLAB. The controller source is copied into the model at build time.
