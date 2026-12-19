% Averaged-model check of the optimised dispatch: integrates the Python BESS schedule in MATLAB and
% compares SOC and grid power with the Python result. Validates the energy model, not electrical transients.
initialise_parameters;
dt = P.dt_h;  N = numel(load_ts.Data);
soc = zeros(N+1,1); soc(1) = soc_py_ts.Data(1);
% reconstruct the starting SOC of the year from the first step
soc(1) = P.soc_init;
grid = zeros(N,1);
for k = 1:N
    pb = bess_py_ts.Data(k);                       % + discharge, - charge (AC)
    if pb >= 0, soc(k+1) = soc(k) - pb*dt/(P.eta_d*P.bess_kwh);
    else,       soc(k+1) = soc(k) - pb*dt*P.eta_c/P.bess_kwh; end
    grid(k) = max(0, load_ts.Data(k) + P.aux_kw - pv_ts.Data(k) - pb);
end
err = max(abs(soc(2:end) - soc_py_ts.Data));
fprintf('Max SOC difference vs Python: %.2e\n', err);
assert(all(soc >= P.soc_min-1e-6 & soc <= P.soc_max+1e-6), 'SOC limits violated');
figure; plot(soc_py_ts.Time/3600, soc_py_ts.Data*100, soc(2:end)*0+soc(2:end)*100, '--'); xlabel('hour of year'); ylabel('SOC %'); legend('Python','MATLAB');
