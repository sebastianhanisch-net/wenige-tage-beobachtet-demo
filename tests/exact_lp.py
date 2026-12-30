"""Orakel-Hilfe: Simplex in Brüchen (Zwei-Phasen, Blandsche Regel) und das SSE-Programm damit. Liegt in tests/, nicht in der Laufzeit.

Ein ganz anderer Rechenweg als der der Demo (HiGHS über scipy): keine Gleitkommazahlen, kein Solver; Entartung bleibt wegen der Blandschen Regel ohne Zyklus."""

from fractions import Fraction as Fr


def lp_max_exact(c, A_ub, b_ub, A_eq, b_eq):
    """max c.x unter A_ub x <= b_ub, A_eq x = b_eq, x >= 0; alles Brüche. Rückgabe (Wert, x) oder None (unzulässig). Ist das Programm unbeschränkt, wird ein ValueError geworfen."""
    n = len(c)
    rows, rhs, kind = [], [], []
    for a, b in zip(A_ub, b_ub):
        rows.append(list(a)); rhs.append(b); kind.append("ub")
    for a, b in zip(A_eq, b_eq):
        rows.append(list(a)); rhs.append(b); kind.append("eq")
    mrows = len(rows)
    nslack = sum(1 for kd in kind if kd == "ub")
    ncol = n + nslack + mrows
    T = []
    si = 0
    for i in range(mrows):
        row = [Fr(0)] * (ncol + 1)
        for j in range(n):
            row[j] = Fr(rows[i][j])
        if kind[i] == "ub":
            row[n + si] = Fr(1)
            si += 1
        row[-1] = Fr(rhs[i])
        if row[-1] < 0:
            row = [-v for v in row]
        row[n + nslack + i] = Fr(1)
        T.append(row)
    basis = [n + nslack + i for i in range(mrows)]

    def pivot(r, cidx):
        pv = T[r][cidx]
        T[r] = [v / pv for v in T[r]]
        for i in range(len(T)):
            if i != r and T[i][cidx] != 0:
                f = T[i][cidx]
                T[i] = [a - f * b for a, b in zip(T[i], T[r])]
        basis[r] = cidx

    def run(cost, allowed):
        while True:
            z = [cost[j] - sum(cost[basis[i]] * T[i][j] for i in range(mrows)) for j in range(ncol)]
            ent = next((j for j in allowed if z[j] < 0), None)
            if ent is None:
                return True
            cand = [(T[i][-1] / T[i][ent], basis[i], i) for i in range(mrows) if T[i][ent] > 0]
            if not cand:
                raise ValueError("unbeschränkt")
            _, _, r = min(cand)
            pivot(r, ent)

    run([Fr(0)] * (n + nslack) + [Fr(1)] * mrows, list(range(ncol)))
    if sum(T[i][-1] for i in range(mrows) if basis[i] >= n + nslack) != 0:
        return None
    for i in range(mrows):
        if basis[i] >= n + nslack:
            ent = next((j for j in range(n + nslack) if T[i][j] != 0), None)
            if ent is not None:
                pivot(i, ent)
    run([-Fr(v) for v in c] + [Fr(0)] * (nslack + mrows), list(range(n + nslack)))
    x = [Fr(0)] * n
    for i in range(mrows):
        if basis[i] < n:
            x[basis[i]] = T[i][-1]
    return sum(Fr(ci) * xi for ci, xi in zip(c, x)), x


def sse_exact(Ud_c, Ud_u, Ua_c, Ua_u, k, abstain=False):
    """SSE über die Kontrolldichten in Brüchen. Rückgabe (Wert, c, Antwort) mit Fractions."""
    n = len(Ud_c)
    N = n + (1 if abstain else 0)
    Uau = list(map(Fr, Ua_u)) + ([Fr(0)] if abstain else [])
    dau = [Fr(a) - Fr(b) for a, b in zip(Ua_c, Ua_u)] + ([Fr(0)] if abstain else [])
    best = None
    for ts in range(N):
        A_ub, b_ub = [], []
        for t in range(N):
            if t == ts:
                continue
            r = [Fr(0)] * n
            if t < n:
                r[t] += dau[t]
            if ts < n:
                r[ts] -= dau[ts]
            A_ub.append(r)
            b_ub.append(Uau[ts] - Uau[t])
        for t in range(n):
            r = [Fr(0)] * n
            r[t] = Fr(1)
            A_ub.append(r)
            b_ub.append(Fr(1))
        obj, const = [Fr(0)] * n, Fr(0)
        if ts < n:
            obj[ts] = Fr(Ud_c[ts]) - Fr(Ud_u[ts])
            const = Fr(Ud_u[ts])
        res = lp_max_exact(obj, A_ub, b_ub, [[Fr(1)] * n], [Fr(k)])
        if res is not None and (best is None or const + res[0] > best[0]):
            best = (const + res[0], res[1], ts)
    return best
