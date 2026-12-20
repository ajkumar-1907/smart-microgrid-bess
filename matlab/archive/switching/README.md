> Historical instructions. Both MATLAB and Simulink subsequently ran locally. See [the journey](../../../JOURNEY.md).

# Standalone switching study | MATLAB R2026b

Open this folder as MATLAB Current Folder. Run these separately.

    M = run_bridge(false)
    S = run_bridge(true)

The second call requires Simulink and creates G2_Switching_PCS.slx on first run using a discrete MATLAB Function block. Close the model before a repeat run. If changing pcs_step.m, move the previous SLX aside before rebuilding. Each call writes MAT, CSV and a white PNG. The builder has been linted only. Python-generated metrics.csv is the comparison reference. Python regeneration needs numpy and pandas. To regenerate uncompensated metrics, call solve(1,False) and solve(.5,False) in bridge.py.

A grid-following bench, separate from the V2 grid-forming island controller. Do not insert at V2's 100 us sample time. The switching solver advances at 1 us. Six ideal gates, antiparallel diode paths during 2 us blanking, triangular PWM at 10 kHz with common-mode injection, duty limited to 2–98%. Stiff balanced 415 V 50 Hz, assumed 1 mH and 30 milliohm per phase, 5 mF link. Battery OCV 700 + 120 SOC volts, 80 milliohm, 200 kWh. DC power is positive on discharge. Grid voltage and L di/dt feedforward plus 4 ohm current-error gain. Dead-time correction adds 2% DC voltage times sign of reference with linear transition inside +/-5 A. No PLL, Q command, switching loss, semiconductor recovery, thermal, protection or hardware validation.

Neutral removed by subtracting average pole voltage. Integrate L di/dt = v_phase - v_grid - R i and C dV/dt = Ibat - sum(upper conduction states times current). Last 40 ms of each 80 ms stage used for means and phase A FFT harmonics 2–50 over two fundamental cycles. THD excludes PWM carrier and is sensitive to timestep. No compliance inference. Python checks current sum, simultaneous gates and discrete energy accounting. Use waves.csv.gz for the full 240000 samples. Columns AH..CH and AL..CL are upper and lower gates. Vab is bridge line voltage.
