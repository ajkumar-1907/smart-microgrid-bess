% Untested in MATLAB. Core Simulink trace replay, NOT a Simscape model.
% Run python run_dynamics.py first, then run from repository root.
T = readtable(fullfile('results','dynamics','resync.csv'));
trace = timeseries([T.frequency_hz T.voltage_ll_v T.pcs_kw T.grid_kw T.phase_error_deg],T.time_s);
assignin('base','dynamic_trace',trace);
mdl='microgrid_dynamic_replay';
if bdIsLoaded(mdl), close_system(mdl,0); end
new_system(mdl);
add_block('simulink/Sources/From Workspace',[mdl '/Python trace'],'VariableName','dynamic_trace','Position',[40 50 170 90]);
add_block('simulink/Sinks/Scope',[mdl '/Dynamic traces'],'Position',[260 50 310 90]);
add_line(mdl,'Python trace/1','Dynamic traces/1');
set_param(mdl,'StopTime','18','SolverType','Fixed-step','FixedStep','0.002');
save_system(mdl,fullfile('matlab',[mdl '.slx']));
open_system(mdl);
