"""
ENGR 225 Design Project, Part 2 -- truss solver and design sweep
Sean Balbale

What this script does
  1. Builds the line load on one truss from the Part 1 deck and a jammed-traffic load.
  2. Builds three candidate truss geometries (Pratt, Howe, Warren) for any panel
     count N and depth h.
  3. Writes the method-of-joints equations (sum Fx = 0, sum Fy = 0 at every pin)
     as a matrix system A f = b and solves it. Tension is positive.
  4. Sweeps N and h, keeps designs that meet the constraints (members <= 14 m,
     |F| <= 8000 kN, h >= 6 m clearance), and ranks them by beam cost.
  5. Checks partial traffic (influence-line envelope) so no member is worse
     with traffic on only part of the span.

Units: SI (m, kN) for the truss. Part 1 quantities are in US customary and are
converted once at the top.
"""
import numpy as np

# ---------------------------------------------------------------------------
# 1. LOADS
# ---------------------------------------------------------------------------
LBF_TO_KN = 4.44822e-3          # 1 lbf = 4.44822 N
L = 60.0                         # span, m
L_FT = 196.9                     # span used in Part 1, ft

# Part 1 quantities
V_CONC_FT3 = 10_696 + 2_100      # deck slab + barriers, ft^3
GAMMA_CONC = 145.0               # plain normal-weight concrete, lb/ft^3 (rebar added separately)
W_REBAR_LB = 84_580              # Part 1 rebar weight, lb
W_HMA_LB = 548_700               # Part 1 HMA weight, lb

W_conc_lb = V_CONC_FT3 * GAMMA_CONC
W_dead_lb = W_conc_lb + W_REBAR_LB + W_HMA_LB
W_dead_kN = W_dead_lb * LBF_TO_KN
w_dead = W_dead_kN / L           # kN/m over the whole deck

# Traffic: all 4 lanes stopped at jam density
K_JAM = 190.0                    # passenger cars per lane-mile
W_CAR_LB = 4_500.0               # design car weight, lb (EPA avg 4,354 lb rounded up)
N_LANES = 4
spacing_ft = 5280.0 / K_JAM      # front-bumper to front-bumper spacing, ft
w_lane_lbft = W_CAR_LB / spacing_ft
w_traffic = N_LANES * w_lane_lbft * LBF_TO_KN / 0.3048   # kN/m over the whole deck

N_TRUSS = 2                      # one truss on each side of the deck
w_D = w_dead / N_TRUSS           # dead load per truss, kN/m
w_T = w_traffic / N_TRUSS        # traffic load per truss, kN/m

# Beam constraints from the handout
L_MAX = 14.0                     # m
F_MAX = 8000.0                   # kN
COST_PER_M = 100.0               # $/m
H_MIN = 6.0                      # m, 4.9 m (16 ft) clearance + floor system + top bracing


# ---------------------------------------------------------------------------
# 2. GEOMETRY
#    joints: dict name -> (x, y);  members: list of (name, joint_i, joint_j)
#    Bottom chord joints L0..LN carry the deck (through truss).
# ---------------------------------------------------------------------------
def pratt_or_howe(N, h, kind):
    p = L / N
    J = {f"L{i}": (i * p, 0.0) for i in range(N + 1)}
    J.update({f"U{i}": (i * p, h) for i in range(1, N)})
    M = [(f"L{i}L{i+1}", f"L{i}", f"L{i+1}") for i in range(N)]            # bottom chord
    M += [(f"U{i}U{i+1}", f"U{i}", f"U{i+1}") for i in range(1, N - 1)]     # top chord
    M += [("L0U1", "L0", "U1"), (f"U{N-1}L{N}", f"U{N-1}", f"L{N}")]        # inclined end posts
    M += [(f"U{i}L{i}", f"U{i}", f"L{i}") for i in range(1, N)]             # verticals
    half = N // 2
    for i in range(1, N - 1):                                               # diagonals
        if kind == "Pratt":   # slope down toward midspan -> tension under gravity
            a, b = (f"U{i}", f"L{i+1}") if i < half else (f"U{i+1}", f"L{i}")
        else:                 # Howe: slope up toward midspan -> compression
            a, b = (f"L{i}", f"U{i+1}") if i < half else (f"L{i+1}", f"U{i}")
        M.append((a + b, a, b))
    return J, M


def warren(N, h):
    p = L / N
    J = {f"L{i}": (i * p, 0.0) for i in range(N + 1)}
    J.update({f"U{i}": ((i + 0.5) * p, h) for i in range(N)})              # top joints at panel midpoints
    M = [(f"L{i}L{i+1}", f"L{i}", f"L{i+1}") for i in range(N)]
    M += [(f"U{i}U{i+1}", f"U{i}", f"U{i+1}") for i in range(N - 1)]
    for i in range(N):
        M.append((f"L{i}U{i}", f"L{i}", f"U{i}"))
        M.append((f"U{i}L{i+1}", f"U{i}", f"L{i+1}"))
    return J, M


def build(kind, N, h):
    return warren(N, h) if kind == "Warren" else pratt_or_howe(N, h, kind)


# ---------------------------------------------------------------------------
# 3. METHOD OF JOINTS AS A MATRIX
#    Unknowns: one axial force per member (tension +) and three reactions:
#    Ax, Ay at the pin L0 and By at the roller LN.
#    Row 2k   : sum of x-forces at joint k = 0
#    Row 2k+1 : sum of y-forces at joint k = 0
#    A member pulls on joint k along the unit vector from k toward its other end.
# ---------------------------------------------------------------------------
def solve(J, M, loads):
    names = list(J)
    idx = {n: k for k, n in enumerate(names)}
    n_unk = len(M) + 3
    A = np.zeros((2 * len(names), n_unk))
    b = np.zeros(2 * len(names))
    for c, (_, a, bb) in enumerate(M):
        (xa, ya), (xb, yb) = J[a], J[bb]
        Lm = np.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / Lm, (yb - ya) / Lm
        A[2 * idx[a], c] += ux;  A[2 * idx[a] + 1, c] += uy     # pull on joint a toward b
        A[2 * idx[bb], c] -= ux; A[2 * idx[bb] + 1, c] -= uy    # pull on joint b toward a
    last = f"L{max(int(n[1:]) for n in names if n[0] == 'L')}"
    A[2 * idx["L0"], -3] = 1.0          # Ax
    A[2 * idx["L0"] + 1, -2] = 1.0      # Ay
    A[2 * idx[last] + 1, -1] = 1.0      # By
    for n, (Fx, Fy) in loads.items():   # applied loads move to the right-hand side
        b[2 * idx[n]] -= Fx
        b[2 * idx[n] + 1] -= Fy
    assert np.linalg.matrix_rank(A) == n_unk, "truss is not statically determinate/stable"
    x = np.linalg.solve(A, b)
    return dict(zip([m[0] for m in M], x[:-3])), x[-3:]


def panel_loads(J, w, which=None):
    """Tributary-length joint loads on the bottom chord from a line load w (kN/m).
    which: set of bottom joints that receive load (None = all)."""
    xs = sorted(J[n][0] for n in J if n[0] == "L")
    p = xs[1] - xs[0]
    out = {}
    for n in J:
        if n[0] != "L" or (which is not None and n not in which):
            continue
        trib = p / 2 if J[n][0] in (0.0, L) else p
        out[n] = (0.0, -w * trib)
    return out


def member_lengths(J, M):
    return {m: float(np.hypot(J[b][0] - J[a][0], J[b][1] - J[a][1])) for m, a, b in M}


def envelope(J, M):
    """Dead load on every joint + traffic placed only where it makes each member worse."""
    F_D, _ = solve(J, M, panel_loads(J, w_D))
    bottom = [n for n in J if n[0] == "L"]
    infl = {n: solve(J, M, panel_loads(J, w_T, {n}))[0] for n in bottom}  # traffic, one joint at a time
    Fmax, Fmin, Ffull = {}, {}, {}
    for m in F_D:
        contrib = np.array([infl[n][m] for n in bottom])
        Ffull[m] = F_D[m] + contrib.sum()
        Fmax[m] = F_D[m] + contrib[contrib > 0].sum()
        Fmin[m] = F_D[m] + contrib[contrib < 0].sum()
    return F_D, Ffull, Fmax, Fmin


# ---------------------------------------------------------------------------
# 4. DESIGN SWEEP
# ---------------------------------------------------------------------------
def sweep():
    rows = []
    for kind in ("Pratt", "Howe", "Warren"):
        for N in range(4, 13):
            if kind != "Warren" and N % 2:     # Pratt/Howe need even N for symmetric diagonals
                continue
            for h in np.arange(H_MIN, 14.01, 0.25):
                J, M = build(kind, N, h)
                Ls = member_lengths(J, M)
                if max(Ls.values()) > L_MAX + 1e-9:
                    continue
                _, _, Fmax, Fmin = envelope(J, M)
                peak = max(max(abs(v) for v in Fmax.values()), max(abs(v) for v in Fmin.values()))
                if peak > F_MAX:
                    continue
                cost = N_TRUSS * COST_PER_M * sum(Ls.values())
                rows.append((cost, kind, N, round(h, 2), peak, sum(Ls.values())))
                break                          # cost only grows with h, so the first feasible h wins
    return sorted(rows)


if __name__ == "__main__":
    print(f"Concrete {W_conc_lb:,.0f} lb, dead total {W_dead_lb:,.0f} lb = {W_dead_kN:,.1f} kN")
    print(f"w_dead = {w_dead:.2f} kN/m, car spacing = {spacing_ft:.2f} ft = {spacing_ft*0.3048:.2f} m")
    print(f"w_traffic = {w_traffic:.3f} kN/m ({w_lane_lbft:.1f} lb/ft/lane)")
    print(f"per truss: w_D = {w_D:.3f}, w_T = {w_T:.3f}, total = {w_D + w_T:.3f} kN/m")
    print("\ncost      type    N   h     peak|F|  length/truss")
    for r in sweep():
        print(f"${r[0]:>8,.0f}  {r[1]:<6} {r[2]:>2}  {r[3]:<5} {r[4]:>7.0f}  {r[5]:.1f}")
