% Load microgrid parameters and the Python-generated profiles into the MATLAB base workspace.
% Run from the repository root. Profiles come from results/annual_dispatch.csv (run `python run_all.py` first).
P.dt_h      = 0.25;
P.lt_v      = 415;          % V, L-L
P.trafo_kva = 315;  P.s_design_kva = 315*0.8/1.2;   % 210 kVA design limit
P.pv_kwp    = 74.8; P.pv_inv_kw = 60;
P.bess_kwh  = 200;  P.pcs_kw = 100;
P.soc_min   = 0.20; P.soc_max = 0.90; P.soc_init = 0.50; P.reserve_soc = 0.50;
P.eta_c     = 0.96; P.eta_d = 0.96;  P.aux_kw = 1.0;
P.crit_kw   = 40;

T = readtable(fullfile('results','annual_dispatch.csv'));
N = height(T);
t = (0:N-1)' * P.dt_h * 3600;              % seconds
assignin('base','P',P);
assignin('base','load_ts',   timeseries(T.load_kw, t));
assignin('base','pv_ts',     timeseries(T.pv_kw,   t));
assignin('base','price_ts',  timeseries(T.price_rs_kwh, t));
assignin('base','bess_py_ts',timeseries(T.S3_bess_kw, t));   % optimised schedule from Python (for comparison)
assignin('base','soc_py_ts', timeseries(T.S3_soc, t));
fprintf('Loaded %d intervals.\n', N);
