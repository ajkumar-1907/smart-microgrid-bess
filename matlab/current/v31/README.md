# Delhi G+2 microgrid — V3.1 | Island transfer experiments

Extract to a new writable folder. In MATLAB R2026b with Simulink and Simscape, make the directory containing run_v31.m current. Type:

    S = run_v31(9)
    E = compare_v31([12 2 22 32])

The first command builds G2_V31_Switching.slx and g2v31_lib.slx and runs a 5 ms smoke test. The second makes four 240 ms runs. Simulation can take time. Keep zero-crossing warnings visible. Each invocation prints a new output directory. No existing V3 data or SLX is required. The model embeds the controller at build time. If editing the source later, close and move both generated V31 SLX files aside before rebuilding.

## Read the four cases in order

| ID | Before PCC opens | After opening | Load addition and removal |
|---|---|---|---|
|12|V3 idle|Original V3 controller|Abrupt|
|2|Idle|V3.1 voltage PI, virtual resistance, active damping|Abrupt|
|22|PCS continuously shares critical demand after 20 ms startup ramp|V3.1 with 0.8 ms rotating voltage command blend|Abrupt|
|32|Same as 22|Same as 22|5 ms linear ramps on the flexible 20 kW only|

All events begin at 80, 120 and 180 ms. No controller changes those times. No artificial ramp on utility loss. Model uses constant admittance loads. Nominal 41 kW plus 20 kW means actual demand varies with squared bus voltage. Removing 20 kW instantly makes the load impedance rise by 61/41, while L2 current cannot jump. An instantaneous peak near 415 x 61/41 = 617 V is therefore plausible in this idealized circuit. Similarly a near-idle PCS cannot instantaneously supply the critical-load current on islanding. Check load physics before attributing spikes only to control gains.

Compare 12 vs 2 for controller changes alone. Mode 22 also changes initial dispatch, including extra battery discharge, so it needs an energy budget. It assumes the battery is already supporting the critical share of the bus. Mode 32 additionally assumes a controllable flexible load. Do not label it abrupt load rejection or use it to claim ride-through of an unexpected step. No automatic grid reconnection. The model is a simulation study.

## Controller and solver
Same ten SSC files as V3_fixed, original diode law. Uses ode15s, adaptive zero crossings, maximum 1 us, relative tolerance 1e-4, unchanged 1 us sampling. Reference case 12 is a fresh simulation under the common solver, not the archived ode14x run. The V3 Case 4 comparison motivated this choice. Review adaptive warnings and check refinement for any final published V3.1 results.

The phase evolves from PLL angle. A filtered voltage target returns to 415 V over 8 ms, PI gain 0.34 and 85/s with bounded integral, back-calculation and integral freeze above 205 A phase peak. Virtual resistance increases above 205 A and damping uses 1 ohm capacitor-current feedback in island. Grid dq reference magnitude limited to 190 A peak. These are provisional simulation gains. Foldback is soft, not a guaranteed instantaneous current bound. The inherited 300 A supervisory latch is enabled after 10 ms. The 5 ms smoke test cannot prove protection works.

## Results
Each case saves raw MAT, harmonic CSV, window metrics CSV, white PNG, PDF and editable FIG. Island cases also save event metrics and full trailing one-cycle RMS traces for AB, BC, CA. comparison.csv and comparison.png summarize the runs. Each row covers 40 ms from the event. minMag and maxMag use the instantaneous abc norm. low/high durations count samples outside 373.5–456.5 V. RMSoutside counts time any of the three trailing 20 ms RMS traces is outside that band. The RMS windows include preceding history. settle5 measures time after the last magnitude departure from ±5%, requiring at least 5 ms inside the band to the end of the window. NaN means insufficient settling evidence. trip is the full-run latch. Examine trips before relying on metrics. THD uses harmonics 2–50 only.

Other commands: run_v31(1) grid P/Q, run_v31(3) cloud, run_v31(4) gate block and DG, run_v31(0) cases 1–4. check_v31 exercises controller logic without Simscape. baseline_v3.m is the original controller renamed for comparison. See [recorded MATLAB measurements](../../../docs/evidence/README.md) for the subsequent local runs.

## Independent preliminary calculation
python verify31.py checks dimensions, P/Q and DLM. python envelope.py recreates averaged_check.csv with a balanced complex rotating-frame LCL approximation initialized at 425 V. It omits PWM, PLL, grid dynamics, battery and device behavior. Its estimates are independent engineering checks only. Never merge them with Simscape measurements.
