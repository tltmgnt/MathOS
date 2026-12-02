# Strict polynomial dissipation and nonlinear stability (Ω-094)

Given a rational polynomial vector field F at an origin equilibrium,
reuse a verified Ω-093 certificate for V(0)=0 and V >= ||x||^2.
A new strict-dissipation certificate proves

    -Lie_F V = beta V^k + sum_j w_j q_j^2

where beta is positive rational, k is a positive integer and the
square weights are positive rationals. Thus along real trajectories
dV/dt <= -beta V^k. The identity is independently checked using
coordinate derivatives and exact polynomial expansion.

## Mathematical comparison argument (not kernel-checked)

Polynomial vector fields are locally Lipschitz. For any real initial
condition the local forward solution has nonincreasing V, and stays
inside the compact ball of radius sqrt(V(initial)). The standard
continuation theorem for locally Lipschitz vector fields on R^n
therefore extends the solution to all forward times. By continuity of
V at the origin and V >= ||x||^2, small initial states stay small.

For k=1, differentiate exp(beta*t)V(t); it is nonincreasing, so
V(t) <= V(0)exp(-beta*t). In particular ||x(t)|| <=
sqrt(V(0)) exp(-beta*t/2). This is a pointwise exponential bound;
uniform global exponential stability in the initial norm additionally
requires an upper quadratic comparison V(x) <= C||x||^2, which this
certificate does not assert.

For k>1, put r=k-1. Wherever V(t)>0, the derivative of V(t)^(-r)
is at least r beta. Integrating and rearranging gives

    V(t)^r <= V(0)^r / (1 + r beta t V(0)^r).

If V reaches zero it remains zero by non-increase. The same formula
applies if the initial energy is zero. Both cases imply convergence
to the origin and, together with stability, global asymptotic
stability by this standard mathematical argument.

## Executable API

- certificate(field, lyapunov, rate, power, residual) validates
  the nested base certificate, canonical positive rational rate,
  integer power and residual weighted squares.
- verify(field, item, work_cap=...) checks the full identities and
  exact field binding without trusting search history.
- prove(memory, field, item, work_cap=..., check_cap=...) freshly
  replays a conjunction of three rational ring identities using
  pinned Mathlib. It does not prove the analytic comparison argument,
  continuation theorem, weight positivity or translator correctness.
- initial_energy(field,item,point,work_cap=...) evaluates V exactly
  at a supplied rational initial point.
- convergence_bound(field,item,initial_energy,time,work_cap=...)
  takes a nonnegative rational upper bound E on V(initial) and
  nonnegative time. For k=1 it returns the rational upper bound
  E/(1+beta*t), using exp(z)>=1+z. For k>1 it returns
  E^r/(1+r beta t E^r). The right side is increasing in E, so
  both are valid if E is an upper bound. Result power r identifies
  the bound on V(t)^r and ||x(t)||^(2r); no approximate integration.

## Search

StabilityResearch(memory, problem(field,lyapunov,rates,power=1))
tries caller-supplied distinct positive rational rates in decreasing
order for a fixed V and power, using the Ω-093 deterministic Gram
assignment for the residual. One rate per atomic checkpoint; a
deferred step leaves state unchanged. The first found rate is the
largest accepted within that roster and Gram strategy, not an
optimal rate across all certificates. Exhaustion is inconclusive.
Single trusted writer; cooperative work, not hard memory or time caps.

Controls include nonlinear cancellation with exponential energy,
cubic and quintic decay, exact rational initial energy and comparison
bounds, restart, zero budget, zero field, invalid rates, altered
nested certificates and optional kernel quarantine replay.
Tests registered, execution pending. Next: unified dynamical systems.
