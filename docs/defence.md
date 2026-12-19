# Interview and viva notes

**Why can a 315 kVA transformer have a 210 kVA operating limit?** The building study applies an 80% loading target and allows 20% growth. Dividing 315 × 0.8 by 1.2 gives 210. This planning limit is separate from the assumed billing contract of 200 kVA.

**Why did you remove F09?** It represented a future charger allowance. Retaining it alongside the dedicated EV board would count part of the EV provision twice.

**Why is BESS peak reduction different from financial savings?** The planning objective concerns the highest kVA. The tariff bills at least the assumed contract demand. Discharging below that floor brings little demand-charge benefit. The 1 kW auxiliary load alone adds 8.76 MWh per year.

**How did you diagnose the transfer failure?** I located the first impossible current two microseconds after DG pickup. I compared solver types, recorded the repeated diode crossings and kept the original component law after the smoothed alternative failed. Adaptive detection completed the simulation. Two solver settings agreed closely on selected metrics.

**Why was the PLL frequency noisy?** A sudden bus phase change can create a large one-step angle derivative. I retained instantaneous and 20 ms measurements in the V2 audit. Frequency during an unenergised interval is undefined.

**How much did the new controller alone help?** The 80 ms event settled within ±5% in 0.621 ms versus 4.569 ms. The minimum magnitude remained 3.39 V. Delivering current before the outage changed that minimum. Load ramping changed the later peaks.

**Can the system claim uninterrupted backup?** No. Case 4 includes a 40 ms commanded gap and the engine is represented by an available source. The gap would need a separate ride-through design and testing.

**What does the THD number mean?** It is phase A RMS harmonics 2 through 50 divided by fundamental RMS over two nominal cycles. It excludes the carrier. It cannot establish utility compliance or switching losses.
