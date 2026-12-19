% Builds a SIMPLE averaged Simulink model (core Simulink blocks only): load - PV - battery -> grid, SOC integrator.
% STATUS: not run in the authoring environment (no MATLAB there). Check block names on your release (written for R2025b).
% This is NOT the Simscape Electrical network model (voltage/frequency response, islanding transitions T10-T12);
% that model is the remaining Level-3 task described in docs/08-limitations.md.
initialise_parameters;
mdl = 'microgrid_model';  new_system(mdl); open_system(mdl);
add_block('simulink/Sources/From Workspace',[mdl '/Load kW'],'VariableName','load_ts','Position',[30 30 110 60]);
add_block('simulink/Sources/From Workspace',[mdl '/PV kW'],  'VariableName','pv_ts',  'Position',[30 90 110 120]);
add_block('simulink/Sources/From Workspace',[mdl '/BESS kW'],'VariableName','bess_py_ts','Position',[30 150 110 180]);
add_block('simulink/Math Operations/Sum',[mdl '/Grid sum'],'Inputs','+--','Position',[200 60 230 120]);
add_block('simulink/Discontinuities/Saturation',[mdl '/No export'],'UpperLimit','inf','LowerLimit','0','Position',[270 80 310 110]);
add_block('simulink/Sinks/To Workspace',[mdl '/Grid kW'],'VariableName','grid_sim','Position',[360 80 430 110]);
add_block('simulink/Math Operations/Gain',[mdl '/Energy gain'],'Gain','-1/(3600*P.bess_kwh)','Position',[200 160 260 190]);
add_block('simulink/Continuous/Integrator',[mdl '/SOC'],'InitialCondition','P.soc_init','Position',[290 160 330 190]);
add_block('simulink/Sinks/To Workspace',[mdl '/SOC out'],'VariableName','soc_sim','Position',[360 160 430 190]);
add_line(mdl,'Load kW/1','Grid sum/1'); add_line(mdl,'PV kW/1','Grid sum/2'); add_line(mdl,'BESS kW/1','Grid sum/3');
add_line(mdl,'Grid sum/1','No export/1'); add_line(mdl,'No export/1','Grid kW/1');
add_line(mdl,'BESS kW/1','Energy gain/1'); add_line(mdl,'Energy gain/1','SOC/1'); add_line(mdl,'SOC/1','SOC out/1');
set_param(mdl,'StopTime','86400','SolverType','Fixed-step','FixedStep','900');   % one day at 15-minute steps
save_system(mdl, fullfile('matlab', [mdl '.slx']));
