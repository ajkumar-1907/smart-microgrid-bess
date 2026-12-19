"""EV charging with dynamic load management (DLM), following Part 2 (ev-charging-design).

DLM cap(t) = largest EV kW that keeps building+EV apparent power within the design limit
(transformer x 0.8 / 1.2 = 210 kVA), capped at the connected load. Sessions are assigned to free bays
(AC first for AC sessions, DC bay as fallback, DC only for DC sessions) and served by least-laxity-first.
"""
import numpy as np

def dlm_cap_kw(b_kw, b_kvar, s_limit_kva, connected_kw, ev_pf=0.99, iters=40):
    tanphi = np.tan(np.arccos(ev_pf))
    lo = np.zeros_like(b_kw); hi = np.full_like(b_kw, connected_kw)
    for _ in range(iters):
        mid = (lo + hi) / 2
        s = np.hypot(b_kw + mid, b_kvar + mid * tanphi)
        ok = s <= s_limit_kva
        lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
    return lo

def assign_bays(sessions, n_ac, n_dc, n_steps):
    """Return accepted sessions (with bay) and the rejected ones (no free bay)."""
    busy = {("AC", i): -1 for i in range(n_ac)}; busy.update({("DC", i): -1 for i in range(n_dc)})
    acc, rej = [], []
    for s in sorted(sessions, key=lambda x: x["start"]):
        order = [("AC", i) for i in range(n_ac)] + [("DC", i) for i in range(n_dc)] if s["kind"] == "AC" \
            else [("DC", i) for i in range(n_dc)]
        bay = next((b for b in order if busy[b] < s["start"]), None)
        if bay is None:
            rej.append(s); continue
        s = dict(s); s["bay"] = bay
        # a DC session on an AC bay is not possible; an AC session on a DC bay charges at AC rate cap
        s["rate_kw"] = s["rate_kw"] if bay[0] == s["kind"] else min(s["rate_kw"], 7.551)
        s["end"] = s["start"] + s["dwell"]
        busy[bay] = s["end"]; acc.append(s)
    return acc, rej

def run_dlm(sessions, cap_kw, ev_cfg, dt_h=0.25, enforce_cap=True):
    """Allocate power each interval. Returns (ev_kw array, summary dict, delivered per session)."""
    n = len(cap_kw)
    acc, rej = assign_bays(sessions, ev_cfg["ac_chargers"], ev_cfg["dc_chargers"], n)
    by_start = {}
    for s in acc: by_start.setdefault(s["start"], []).append(s)
    active, ev = [], np.zeros(n)
    for s in acc: s["remaining"] = s["energy_in_kwh"]; s["delivered"] = 0.0
    for t in range(n):
        active += by_start.get(t, [])
        active = [s for s in active if s["end"] > t and s["remaining"] > 1e-9]
        if not active: continue
        budget = cap_kw[t] if enforce_cap else 1e9
        # least laxity first: steps left minus steps needed at full rate
        def laxity(s): return (s["end"] - t) - s["remaining"] / (s["rate_kw"] * dt_h)
        for s in sorted(active, key=laxity):
            p = min(s["rate_kw"], s["remaining"] / dt_h, budget)
            if p <= 0: continue
            s["remaining"] -= p * dt_h; s["delivered"] += p * dt_h; budget -= p; ev[t] += p
    need = sum(s["energy_in_kwh"] for s in acc)
    served = sum(s["delivered"] for s in acc)
    summary = dict(sessions_total=len(sessions), sessions_accepted=len(acc), sessions_rejected_no_bay=len(rej),
                   energy_requested_kwh=need, energy_delivered_kwh=served,
                   fulfilment=served / need if need else 1.0,
                   sessions_fully_served=sum(1 for s in acc if s["remaining"] < 0.05),
                   peak_ev_kw=float(ev.max()))
    return ev, summary
