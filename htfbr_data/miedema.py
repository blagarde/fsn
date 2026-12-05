"""Miedema's semi-empirical model for binary metal systems (heuristic, evidence level E4).

Formation and mixing enthalpies follow de Boer et al., "Cohesion in Metals" (1988), as implemented in
matminer (Miedema featurizer, chemical term), with parameters from table `miedema_param`
(source `miedema_params`). Enthalpies are kJ per mole of atoms.

  dH_chem(A, B, xA, state)   state = 'liquid' or 'ss' (no ordering), 'amor' (gamma 5), 'inter' (gamma 8)
  dH_solution(A, B)          enthalpy of solution of A at infinite dilution in liquid B, kJ/mol of A
  solubility(A, B, T)        saturation mole fraction of solid A in liquid B (regular dilute solution,
                             Richards' rule for the entropy of fusion of A; APPROX)
  consolute_T(A, B)          regular-solution critical temperature of liquid A-B (immiscible below it)

The chemical term alone is used (no elastic or structural terms): it carries the sign that matters here,
whether two metals attract (compounds, dissolution) or repel (immiscibility).
"""
from __future__ import annotations

import math
import sqlite3

R = 8.314462618e-3  # kJ/mol K
DS_FUS = 9.0e-3     # kJ/mol K, Richards' rule (~R) for the entropy of fusion of a metal (APPROX)
# Non-transition (sp) elements in Miedema's sense; everything else (d-block incl. Cu, Ag, Au; lanthanides;
# actinides) is a transition metal. The hybridisation term R applies to transition / non-transition pairs.
# (matminer classifies by valence count 3-11, which wrongly makes Al, Ga, Pb, Sn, Bi transition metals and
# drops R for e.g. Ni-Al; classified here by periodic-table group as in de Boer et al.)
NON_TRANSITION = {"H", "Li", "Na", "K", "Rb", "Cs", "Be", "Mg", "Ca", "Sr", "Ba", "Zn", "Cd", "Hg", "B", "Al", "Ga",
                  "In", "Tl", "C", "Si", "Ge", "Sn", "Pb", "N", "P", "As", "Sb", "Bi"}


class Miedema:
    def __init__(self, con: sqlite3.Connection):
        self.con = con
        cur = con.execute("SELECT * FROM miedema_param")
        cols = [c[0] for c in cur.description]
        self._p = {r[0]: dict(zip(cols, r)) for r in cur.fetchall()}
        if not self._p:
            raise RuntimeError("table miedema_param is empty: run `htfbr-data miedema`")

    def p(self, el):
        if el not in self._p:
            raise KeyError(f"no Miedema parameters for {el}")
        return self._p[el]

    def elements(self):
        return list(self._p)

    def dH_chem(self, A: str, B: str, xA: float, state: str = "liquid") -> float:
        if xA <= 0.0 or xA >= 1.0:
            return 0.0
        pa, pb = self.p(A), self.p(B)
        gamma = {"liquid": 0.0, "ss": 0.0, "amor": 5.0, "inter": 8.0}[state]
        x = (xA, 1 - xA)
        V = (pa["molar_volume"], pb["molar_volume"])
        n13 = (pa["n_ws"] ** (1 / 3), pb["n_ws"] ** (1 / 3))
        phi = (pa["phi"], pb["phi"])
        a = (pa["a_const"], pb["a_const"])

        def surf(v23):
            tot = x[0] * v23[0] + x[1] * v23[1]
            cs = (x[0] * v23[0] / tot, x[1] * v23[1] / tot)
            # f_A^B: degree to which A is surrounded by B
            ordering = 1 + gamma * (cs[0] * cs[1]) ** 2
            return cs, (cs[1] * ordering, cs[0] * ordering)
        v23 = (V[0] ** (2 / 3), V[1] ** (2 / 3))
        cs, f = surf(v23)
        v23a = (v23[0] * (1 + a[0] * f[0] * (phi[0] - phi[1])), v23[1] * (1 + a[1] * f[1] * (phi[1] - phi[0])))
        cs_a, f_a = surf(v23a)
        trans = lambda el: el not in NON_TRANSITION
        ta, tb = trans(A), trans(B)
        if ta and tb:
            P, Rt = 14.1, 0.0
        elif not ta and not tb:
            P, Rt = 10.7, 0.0
        else:
            P = 12.35
            Rt = pa["r_const"] * pb["r_const"] * P
        Q = 9.4 * P
        eta = 2 * (-P * (phi[0] - phi[1]) ** 2 + Q * (n13[0] - n13[1]) ** 2 - Rt) / (1 / n13[0] + 1 / n13[1])
        return f_a[0] * x[0] * v23a[0] * eta + x[0] * pa["h_trans"] + x[1] * pb["h_trans"]

    def dH_min(self, A, B, state="inter", n=49):
        """Most negative formation enthalpy over composition, and the A fraction where it occurs."""
        best = (0.0, None)
        for i in range(1, n + 1):
            xa = i / (n + 1)
            h = self.dH_chem(A, B, xa, state)
            if h < best[0]:
                best = (h, xa)
        return best

    def dH_solution(self, A, B) -> float:
        """Partial enthalpy of A at infinite dilution in liquid B (kJ/mol of A)."""
        x = 1e-4
        return self.dH_chem(A, B, x, "liquid") / x

    def melting_point(self, el) -> float:
        r = self.con.execute("SELECT value_si FROM property WHERE material=? AND quantity='melting_point' "
                             "ORDER BY property_id DESC LIMIT 1", (el,)).fetchone()
        return r[0] if r else self.p(el)["melting_point"]

    def solubility(self, A, B, T: float) -> float:
        """Saturation mole fraction of solid A in liquid B at T (1.0 = A is liquid or fully miscible)."""
        Tm = self.melting_point(A)
        ln_x = -(DS_FUS / R) * max(Tm / T - 1, 0.0) - self.dH_solution(A, B) / (R * T)
        return min(1.0, math.exp(ln_x))

    def consolute_T(self, A, B) -> float:
        """Critical temperature of liquid immiscibility, regular solution: Tc = Omega / 2R, Omega = 4 dH(0.5)."""
        omega = 4 * self.dH_chem(A, B, 0.5, "liquid")
        return omega / (2 * R) if omega > 0 else 0.0
