# Start with V3.1

[Current switching study](current/v31/README.md) contains the model builder. Use a fresh working copy for new runs. Existing SLX files cache the embedded controller. The revised source separates scheduled test inputs into experiment() and has yet to be rerun in MATLAB. The original results predate this refactor.

## Verify the four islanding comparisons

Run `python matlab/current/v31/verify_evidence.py` from the root with the Python dependencies installed. The default input is [the exported snapshot](evidence/v31). The archived model embeds the original controller. Keep it separate from current/v31. To rerun the archived comparison, copy that snapshot to an independent work directory, set it as the MATLAB current folder and run `compare_v31([12 2 22 32])`. Use a clean MATLAB session to avoid model-name conflicts.

## Export a new comparison

From the directory containing your original run_v31.m and outputs, run `dest = export_evidence` with the helper on your MATLAB path. It selects the latest complete comparison by Case 32 modification time. To select one explicitly, use `dest = export_evidence('path/to/comparison')`. Inspect the printed source and companion model metadata before sharing. The exporter copies files from disk and cannot prove which revision produced old logs. It writes a new folder and ZIP without changing the original logs.

From the repository root run `python matlab/current/v31/verify_evidence.py "path/to/extracted/folder"`. The verifier recomputes all 12 event rows at 1 µs resolution including trailing three-phase line RMS, using 0.01 V/A display tolerance and exact sample counts. This checks the logged measurements independently of the report. It does not rerun the plant. Cases 1, 3, 4 and solver refinement need separate raw evidence.

## Earlier studies

[Network](archive/v1) · [V2 feedback](archive/v2) · [Standalone bridge](archive/switching) · [V3 switching](archive/v3). The historical V2 controller uses scripted events. For the original V2 audit extract V2_Logs.zip into matlab/archive/v2 so outputs/case_1.csv is directly underneath it. Then run `python matlab/archive/v2/verify_v2.py` from the repository root. Keep the audit logs separate from reruns.
