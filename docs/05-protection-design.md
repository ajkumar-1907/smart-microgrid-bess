> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 05 Protection and interlocking

See `MG-PROT-001`, `MG-EL-SLD-001/002/003` and the `Protection` and `Cable_Schedule` sheets.

* **Fault level**: grid-only LV fault level 9.74 kA (infinite source, Z = 4.5%) plus PCS (≈1.2 × In = 0.17 kA) and PV inverter (≈1.1 × In = 0.09 kA) contributions = 10.0 kA, well inside the 25 kA MLTP rating. DG and grid are interlocked and never add. Inverter contributions are assumptions to confirm with vendor data.
* **Feeders** (Al XLPE, Havells data from Part 1; 45 °C and grouping derating 0.87 × 0.71): PCS feeder 160 A breaker, 3.5C × 120 mm², 30 m, ΔV 0.6%; PV inverter feeder 100 A, 3.5C × 70 mm², 40 m, ΔV 0.8%.
* **PCC protection**: 27/59, 81U/O, ROCOF/vector shift (anti-islanding), 32R reverse power (zero export), 50/51 and 50N/51N, 25 check-synchronism before re-closing.
* **Interlocks**: PCC ACB and DG ACB mechanically and electrically interlocked; PCS closes onto a dead bus only when the PCC is open; PV runs in island mode only if the PCS forms voltage (confirm with both vendors).
* **BESS safety**: BMS trip to DC contactor and PCS breaker; detection and suppression per IEC 62619 and the local fire code; e-stops hardwired, independent of the network.
* **Standards** listed in the blueprint (IEEE 2030.7/2030.8, 1547, IEC 62116, 62109, 62619, 62933, 62477-1, 60364, IS 732, IS 3043, CEA Regulations 2023) are references only. Compliance is not claimed.
