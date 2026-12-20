Run run_d4('single') from this directory. Requires MATLAB, Simulink and Simscape.
Independent build from V3_fixed. Ignores unsaved edits in any other model.
The generated library mgd4_lib and model G2_D4_Switching have separate names.
The six diode instances now use a continuous differentiable positive-part
approximation, width 0.1 mV. This is a numerical model change, not device data.
The 0.9 V knee, asymptotic 5 milliohm slope and transfer times are unchanged.
No diagnostics disabled. Gates are blocked from 140 ms. DG commanded at 180 ms.
A diagnostic validity flag is a screening check only, not a performance pass.
For step sensitivity use run_d4('compare') after the first successful run.
This repeats 1 us and 0.5 us maximum solver steps and tightens tolerance.
The digital controller still ticks every 1 us. Each call uses a new outputs folder.
MATLAB and Simscape execution pending. Do not replace V3 baseline results.
