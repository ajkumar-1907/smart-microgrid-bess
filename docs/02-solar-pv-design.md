> **Historical snapshot** · This document reflects an earlier study. Use [STATUS.md](../STATUS.md) for current results and evidence limits.

# 02 Solar PV design

* 136 × 550 Wp modules = **74.8 kWp**, 353.6 m² of module area (59% of the 600 m² gross roof), 60 kW inverter, DC/AC ratio **1.25**.
* Strings: 8 × 17 modules, Voc(17) ≈ 850 V at 25 °C. Check the cold-morning Voc (Delhi minimum 3 °C in the dataset) against the inverter maximum before ordering.
* Layout (`MG-PV-LAYOUT-001`): 8 rows × 17, portrait, **15° tilt**, row pitch 2.96 m (no inter-row shading at winter-solstice noon). The array occupies about 455 m² with row spacing. Plant (9 VRF outdoor units, lift machine room, water tank) sits in the north strip so it cannot shade modules. At the blueprint's 28° tilt the 8 rows would need 27.2 m of the 30 m roof depth, leaving no room for the VRF units, which is why 15° was chosen. Structural loading, parapet height and fire-fighter access are open items.
* Model: solar geometry → Erbs diffuse split → isotropic-sky transposition → NOCT cell temperature, −0.35%/°C → 17% system losses (dust, wiring, mismatch, availability) → 98% inverter efficiency → clip at 60 kW.

## Result (synthetic weather)
| Quantity | Value |
|---|---|
| GHI (synthetic) | 1,849 kWh/m²/yr |
| Annual AC energy | **110.7 MWh** (blueprint hand estimate 98.3 MWh at 4.5 PSH, PR 0.80) |
| Specific yield | 1,480 kWh/kWp, capacity factor 16.9% |
| Peak AC output | 57.3 kW (below the 60 kW inverter limit, so no clipping at 15° tilt) |
| Curtailed (zero-export) | 0.65 MWh (0.6%) |

The simulation is 13% above the hand estimate; the gap comes from the hand estimate's assumed 4.5 peak sun hours and PR of 0.80 versus the simulated irradiance and loss chain. Treat both as preliminary until real Delhi weather is loaded. `figures/monthly_pv_and_peaks.png` shows the monthly profile (monsoon dip in July–August).
