> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# Dynamic model extension

Run `python run_dynamics.py` from the repository root. CSV traces and four plots are written to `results/dynamics/`. Run `python -m pytest -q` for regression checks.

This is a balanced reduced-order control surrogate, not a Simscape electrical network. It uses a virtual swing equation, first-order PCS active/reactive power response, PI recovery, an assumed voltage response, phase integration, SOC integration and a supervisory PCC state. The 415 V, 50 Hz, 200 kWh, 100 kW/110 kVA PCS and 40 kW critical load plus 1 kW auxiliary are inherited. Critical load PF is assumed 0.95. Controller coefficients are illustrative, not tuned to vendor data. At 2 s the PCC opens and noncritical loads are shed; PV is assumed unavailable. The resync scenario imposes a 25 degree initial phase offset as a synthetic disturbance. Reclosure uses illustrative 5 degree, 0.1 Hz and 3% voltage gates, not approved relay settings. Grid connection is idealised. Fault scenario reports unserved load rather than assuming instantaneous DG. No black start, DG dynamics, fault currents, switching, transformer impedance or actual protection timing are validated. The virtual frequency/voltage states are not measured electrical waveforms; power imbalance represents virtual dynamics, not a physical energy buffer model.

## Subsequent work
See [MATLAB versions](../matlab/README.md) for the later physical network studies.
