"""V2 optimisation EMS: monthly-horizon LP (HiGHS via scipy) with perfect-foresight load, PV and tariff.

Minimise  sum(price * grid * dt) + demand_rate * S_peak + c_deg * discharge * dt
subject to power balance, SOC dynamics, PCS limit, SOC window (incl. backup reserve), zero export,
apparent-power cuts S_t >= cos(th) P_t + sin(th) Q_t (outer linearisation of sqrt(P^2+Q^2)) and S_peak >= S_t.
No simultaneous charge/discharge is imposed explicitly: with efficiency < 1 and a positive degradation cost the
LP never benefits from it (verified by a post-solve check in the tests).
Perfect foresight gives an upper bound on achievable savings; a forecast-error study is listed as future work.
"""
import numpy as np, pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, csr_matrix, hstack, vstack, identity, diags

N_CUTS = 6

def solve_month(load, q, pv, price, bcfg, demand_rs_per_kva, c_deg_rs_per_kwh, reserve_soc, s_soft_kva,
                dt_h=0.25, aux_kw=1.0, soc0=0.5, cyclic=True):
    N = len(load); E = bcfg["capacity_kwh"]
    lo = max(bcfg["soc_min"], reserve_soc); hi = bcfg["soc_max"]
    soc0 = max(soc0, lo) if E > 0 else soc0     # start the horizon inside the allowed window
    ec, ed = bcfg["eta_charge"], bcfg["eta_discharge"]; pcs = bcfg["pcs_kw"]
    L = load + (aux_kw if E > 0 else 0.0)
    # variable layout: [ch(N), dis(N), grid(N), curt(N), soc(N+1), Speak, slack(N)]
    nv = 4 * N + (N + 1) + 1 + N
    ich, idis, igr, icu, isoc = 0, N, 2 * N, 3 * N, 4 * N
    ipk = isoc + N + 1; isl = ipk + 1
    c = np.zeros(nv)
    c[igr:igr + N] = price * dt_h
    c[idis:idis + N] = c_deg_rs_per_kwh * dt_h
    c[ipk] = demand_rs_per_kva
    c[isl:isl + N] = 50.0        # heavy penalty for exceeding the soft design limit
    # equality: power balance   grid + (pv - curt) + dis - ch = L   ->  grid - curt + dis - ch = L - pv
    Aeq1 = lil_matrix((N, nv)); beq1 = L - pv
    for t in range(N):
        Aeq1[t, igr + t] = 1; Aeq1[t, icu + t] = -1; Aeq1[t, idis + t] = 1; Aeq1[t, ich + t] = -1
    # SOC dynamics: soc[t+1] - soc[t] - ec*dt/E*ch + dt/(ed*E)*dis = 0
    Aeq2 = lil_matrix((N, nv)); beq2 = np.zeros(N)
    for t in range(N):
        Aeq2[t, isoc + t + 1] = 1; Aeq2[t, isoc + t] = -1
        if E > 0:
            Aeq2[t, ich + t] = -ec * dt_h / E; Aeq2[t, idis + t] = dt_h / (ed * E)
    Aeq3 = lil_matrix((1, nv)); Aeq3[0, isoc] = 1; beq3 = [soc0]
    Aeq = vstack([Aeq1, Aeq2, Aeq3]).tocsr(); beq = np.concatenate([beq1, beq2, beq3])
    # inequalities: apparent power cuts   cos*grid + sin*q - Speak - slack_over <= 0 handled as:
    #   cos(th)*grid_t + sin(th)*q_t <= Speak           (billing demand)
    #   cos(th)*grid_t + sin(th)*q_t <= s_soft + slack_t (soft design limit)
    th = np.linspace(0.0, 0.9, N_CUTS)
    rows = []; rhs = []
    blocks = []; r = []
    for a in th:
        A = lil_matrix((N, nv)); b = np.zeros(N)
        for t in range(N):
            A[t, igr + t] = np.cos(a); A[t, ipk] = -1; b[t] = -np.sin(a) * q[t]
        blocks.append(A); r.append(b)
        A2 = lil_matrix((N, nv)); b2 = np.zeros(N)
        for t in range(N):
            A2[t, igr + t] = np.cos(a); A2[t, isl + t] = -1; b2[t] = s_soft_kva - np.sin(a) * q[t]
        blocks.append(A2); r.append(b2)
    Aub = vstack(blocks).tocsr(); bub = np.concatenate(r)
    bounds = ([(0, pcs if E > 0 else 0)] * N + [(0, pcs if E > 0 else 0)] * N + [(0, None)] * N + [(0, None)] * N
              + [(lo if i > 0 else soc0, hi if i > 0 else soc0) for i in range(N + 1)] + [(0, None)] + [(0, None)] * N)
    if cyclic and E > 0:
        # end SOC >= start SOC (prevents artificial savings from draining the pack)
        bounds[isoc + N] = (max(soc0, lo), hi)
    res = linprog(c, A_ub=Aub, b_ub=bub, A_eq=Aeq, b_eq=beq, bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP failed: {res.message}")
    x = res.x
    return dict(ch=x[ich:ich + N], dis=x[idis:idis + N], grid=x[igr:igr + N], curt=x[icu:icu + N],
                soc=x[isoc:isoc + N + 1], speak=x[ipk], slack=x[isl:isl + N], obj=res.fun)

def run_optimised(idx, load_kw, load_kvar, pv_kw, price, bcfg, tar, s_soft_kva, reserve_soc, dt_h=0.25, aux_kw=1.0):
    n = len(idx); grid = np.zeros(n); bess = np.zeros(n); curt = np.zeros(n); soc = np.zeros(n + 1)
    soc[0] = bcfg["soc_init"]; cur = bcfg["soc_init"]
    c_deg = degradation_cost_rs_per_kwh(bcfg, tar)
    months = idx.month.values
    for m in range(1, 13):
        sel = np.where(months == m)[0]
        r = solve_month(load_kw[sel], load_kvar[sel], pv_kw[sel], price[sel], bcfg,
                        tar["tariff"]["demand_rs_per_kva_month"], c_deg, reserve_soc, s_soft_kva, dt_h, aux_kw, cur)
        grid[sel] = r["grid"]; bess[sel] = r["dis"] - r["ch"]; curt[sel] = r["curt"]
        soc[sel[0]:sel[-1] + 2] = r["soc"]; cur = r["soc"][-1]
    thr = float(np.sum(np.maximum(bess, 0) * dt_h / bcfg["eta_discharge"]))
    return dict(grid_kw=grid, bess_kw=bess, pv_curtailed_kw=curt, soc=soc, throughput_kwh=thr)

def degradation_cost_rs_per_kwh(bcfg, tar):
    """Wear cost per kWh of DC-side throughput: pack cost / lifetime throughput at the usable window."""
    price_pack = tar["costs"]["bess_rs_per_kwh"] * bcfg["capacity_kwh"]
    life_kwh = bcfg["cycle_life_80pct"] * bcfg["capacity_kwh"] * (bcfg["soc_max"] - bcfg["soc_min"])
    return price_pack / life_kwh if life_kwh > 0 else 0.0
