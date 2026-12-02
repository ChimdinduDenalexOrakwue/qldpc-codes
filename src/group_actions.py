#!/usr/bin/env python3
"""
Finite Group and Coset-Action Library for Algebraic qLDPC Code Search.

Constructs faithful left/right commuting permutation actions (L_g, R_h) on
Omega = G/H (of size m = [G:H]), where:
  - L_g acts on left cosets by xH |-> (g*x)H  for all g in G,
  - R_h acts on left cosets by xH |-> (x*h)H  for all h in N_G(H).
Because (g*x)*h = g*(x*h), EVERY L_g commutes with EVERY R_h:
  L_g R_h = R_h L_g  (as m x m permutation matrices).

Includes rich non-abelian, non-solvable, projective linear, affine, wreath,
metacyclic (Z_a rtimes_q Z_b), dihedral, dicyclic, semidihedral, Heisenberg,
and direct-product groups, plus automatic enumeration of non-normal subgroups
H <= G with rich normalizer quotients N_G(H)/H.
"""

from __future__ import annotations
import json
import math
import os
from collections import deque
from dataclasses import dataclass
from typing import Callable


@dataclass
class ActionSpace:
    name: str
    group_name: str
    subgroup_name: str
    group_order: int
    subgroup_order: int
    m: int
    normalizer_quotient_order: int
    L_perms: list[list[int]]   # list of distinct left-action permutations on 0..m-1 (index 0 = identity)
    R_perms: list[list[int]]   # list of distinct right-action permutations on 0..m-1 (index 0 = identity)
    is_abelian_L: bool
    is_abelian_R: bool


def compose(p: tuple[int, ...], q: tuple[int, ...]) -> tuple[int, ...]:
    """(p o q)(i) = p[q[i]]."""
    return tuple(p[x] for x in q)


def invert(p: tuple[int, ...]) -> tuple[int, ...]:
    inv = [0] * len(p)
    for i, v in enumerate(p):
        inv[v] = i
    return tuple(inv)


def generate_perm_group(gens: list[tuple[int, ...]], deg: int, max_size: int = 2000) -> list[tuple[int, ...]]:
    """BFS closure of permutation generators on 0..deg-1."""
    ident = tuple(range(deg))
    seen = {ident: 0}
    elems = [ident]
    q = deque([ident])
    all_gens = list(gens) + [invert(g) for g in gens]
    while q:
        cur = q.popleft()
        for g in all_gens:
            nxt = compose(g, cur)
            if nxt not in seen:
                seen[nxt] = len(elems)
                elems.append(nxt)
                if len(elems) > max_size:
                    raise ValueError(f"Group exceeds max_size={max_size}")
                q.append(nxt)
    return elems


def build_cayley_table_from_perms(elems: list[tuple[int, ...]]) -> list[list[int]]:
    idx = {e: i for i, e in enumerate(elems)}
    n = len(elems)
    table = [[0] * n for _ in range(n)]
    for i, a in enumerate(elems):
        row = table[i]
        for j, b in enumerate(elems):
            row[j] = idx[compose(a, b)]
    return table


def build_cayley_table_from_op(n: int, mul: Callable[[int, int], int]) -> list[list[int]]:
    return [[mul(i, j) for j in range(n)] for i in range(n)]


def direct_product_table(T1: list[list[int]], T2: list[list[int]]) -> list[list[int]]:
    n1, n2 = len(T1), len(T2)
    N = n1 * n2
    T = [[0] * N for _ in range(N)]
    for a1 in range(n1):
        for a2 in range(n2):
            i = a1 * n2 + a2
            row = T[i]
            t1a = T1[a1]
            t2a = T2[a2]
            for b1 in range(n1):
                c1 = t1a[b1] * n2
                for b2 in range(n2):
                    row[b1 * n2 + b2] = c1 + t2a[b2]
    return T


def cyclic_table(n: int) -> list[list[int]]:
    return [[(i + j) % n for j in range(n)] for i in range(n)]


def metacyclic_table(a: int, b: int, q: int) -> list[list[int]]:
    """
    Z_a rtimes_q Z_b: elements (x, y) -> x*b + y, with y*x = (q*x)*y.
    Requires pow(q, b, a) == 1 and gcd(q, a) == 1.
    """
    if pow(q, b, a) != 1 or math.gcd(q, a) != 1:
        raise ValueError(f"Invalid metacyclic parameters: a={a}, b={b}, q={q}")
    qpow = [pow(q, y, a) for y in range(b)]
    N = a * b
    T = [[0] * N for _ in range(N)]
    for x1 in range(a):
        for y1 in range(b):
            i = x1 * b + y1
            qp = qpow[y1]
            for x2 in range(a):
                nx = (x1 + qp * x2) % a
                for y2 in range(b):
                    T[i][x2 * b + y2] = nx * b + ((y1 + y2) % b)
    return T


def dicyclic_table(m: int) -> list[list[int]]:
    """Dic_m of order 4m: <a, b | a^{2m}=1, b^2=a^m, b^{-1}ab = a^{-1}>."""
    a2 = 2 * m
    N = 4 * m
    T = [[0] * N for _ in range(N)]
    # element (i, e) = i*2 + e, i in 0..2m-1, e in {0,1}, representing a^i b^e
    for i1 in range(a2):
        for e1 in range(2):
            u = i1 * 2 + e1
            for i2 in range(a2):
                for e2 in range(2):
                    v = i2 * 2 + e2
                    if e1 == 0:
                        ni = (i1 + i2) % a2
                        ne = e2
                    else:
                        # a^i1 b a^i2 b^e2 = a^{i1 - i2} b^{1+e2}
                        ni = (i1 - i2 + (m if e2 == 1 else 0)) % a2
                        ne = 1 - e2
                    T[u][v] = ni * 2 + ne
    return T


def semidihedral_table(k: int) -> list[list[int]]:
    """SD_{2^k} of order 2^k (k>=4): <a, b | a^{2^{k-1}}=1, b^2=1, bab = a^{2^{k-2}-1}>."""
    m = 1 << (k - 1)
    q = (1 << (k - 2)) - 1
    return metacyclic_table(m, 2, q)


def heisenberg_mod_p_table(p: int) -> list[list[int]]:
    """Heisenberg group H_3(F_p) of order p^3: upper-unitriangular 3x3 matrices over F_p."""
    # (x, y, z) -> ((x*p + y)*p + z): (x1,y1,z1)*(x2,y2,z2) = (x1+x2, y1+y2, z1+z2+x1*y2)
    N = p * p * p
    T = [[0] * N for _ in range(N)]
    for x1 in range(p):
        for y1 in range(p):
            for z1 in range(p):
                u = (x1 * p + y1) * p + z1
                for x2 in range(p):
                    nx = (x1 + x2) % p
                    for y2 in range(p):
                        ny = (y1 + y2) % p
                        xy = (x1 * y2) % p
                        for z2 in range(p):
                            v = (x2 * p + y2) * p + z2
                            T[u][v] = (nx * p + ny) * p + ((z1 + z2 + xy) % p)
    return T


def matrix_group_gl2(p: int, det_one_only: bool = False, projective: bool = False) -> list[list[int]]:
    """Generate GL(2, p), SL(2, p), PGL(2, p), or PSL(2, p)."""
    mats = []
    for a in range(p):
        for b in range(p):
            for c in range(p):
                for d in range(p):
                    det = (a * d - b * c) % p
                    if det == 0:
                        continue
                    if det_one_only and det != 1:
                        continue
                    M = (a, b, c, d)
                    if projective:
                        # normalize by first nonzero entry
                        for x in M:
                            if x != 0:
                                inv_x = pow(x, -1, p)
                                M = tuple((y * inv_x) % p for y in M)
                                break
                    mats.append(M)
    mats = sorted(set(mats))
    # Ensure identity is index 0
    ident = (1, 0, 0, 1)
    mats.remove(ident)
    mats = [ident] + mats
    idx = {m: i for i, m in enumerate(mats)}
    n = len(mats)
    T = [[0] * n for _ in range(n)]
    for i, (a1, b1, c1, d1) in enumerate(mats):
        for j, (a2, b2, c2, d2) in enumerate(mats):
            M = (
                (a1 * a2 + b1 * c2) % p,
                (a1 * b2 + b1 * d2) % p,
                (c1 * a2 + d1 * c2) % p,
                (c1 * b2 + d1 * d2) % p,
            )
            if projective:
                for x in M:
                    if x != 0:
                        inv_x = pow(x, -1, p)
                        M = tuple((y * inv_x) % p for y in M)
                        break
            T[i][j] = idx[M]
    return T


def sym_group_table(deg: int, even_only: bool = False) -> list[list[int]]:
    """S_deg or A_deg."""
    if deg == 3:
        gens = [(1, 0, 2), (1, 2, 0)]
    elif deg == 4:
        gens = [(1, 2, 0, 3), (1, 0, 3, 2)] if even_only else [(1, 0, 2, 3), (1, 2, 3, 0)]
    elif deg == 5:
        gens = [(1, 2, 0, 3, 4), (0, 1, 3, 4, 2)] if even_only else [(1, 0, 2, 3, 4), (1, 2, 3, 4, 0)]
    elif deg == 6:
        gens = [(1, 2, 0, 3, 4, 5), (0, 1, 2, 4, 5, 3), (1, 0, 3, 2, 4, 5)] if even_only else [(1, 0, 2, 3, 4, 5), (1, 2, 3, 4, 5, 0)]
    else:
        raise ValueError(deg)
    elems = generate_perm_group(gens, deg, max_size=1000)
    return build_cayley_table_from_perms(elems)


def agl1_f8_table() -> list[list[int]]:
    """AGL(1, 8) = F_8 rtimes F_8^* of order 56 (irreducible poly x^3 + x + 1)."""
    def mul8(a: int, b: int) -> int:
        res = 0
        for _ in range(3):
            if b & 1:
                res ^= a
            a <<= 1
            if a & 8:
                a ^= 0b1011
            b >>= 1
        return res
    elems = [(a, b) for a in range(1, 8) for b in range(8)]
    ident = (1, 0)
    elems.remove(ident)
    elems = [ident] + elems
    idx = {e: i for i, e in enumerate(elems)}
    n = len(elems)
    T = [[0] * n for _ in range(n)]
    for i, (a1, b1) in enumerate(elems):
        for j, (a2, b2) in enumerate(elems):
            T[i][j] = idx[(mul8(a1, a2), mul8(a1, b2) ^ b1)]
    return T


def agl1_f9_table() -> list[list[int]]:
    """AGL(1, 9) = F_9 rtimes F_9^* of order 72 (F_9 = F_3[i], i^2 = -1)."""
    def mul9(x, y):
        a, b = x
        c, d = y
        return ((a * c - b * d) % 3, (a * d + b * c) % 3)
    def add9(x, y):
        return ((x[0] + y[0]) % 3, (x[1] + y[1]) % 3)
    f9 = [(a, b) for a in range(3) for b in range(3)]
    elems = [(a, b) for a in f9 if a != (0, 0) for b in f9]
    ident = ((1, 0), (0, 0))
    elems.remove(ident)
    elems = [ident] + elems
    idx = {e: i for i, e in enumerate(elems)}
    n = len(elems)
    T = [[0] * n for _ in range(n)]
    for i, (a1, b1) in enumerate(elems):
        for j, (a2, b2) in enumerate(elems):
            T[i][j] = idx[(mul9(a1, a2), add9(mul9(a1, b2), b1))]
    return T


def wreath_table(base_T: list[list[int]], top_n: int) -> list[list[int]]:
    """Wreath product base wr C_{top_n} of order |base|^{top_n} * top_n."""
    b = len(base_T)
    elems = []
    from itertools import product
    for vec in product(range(b), repeat=top_n):
        for s in range(top_n):
            elems.append((vec, s))
    ident = ((0,) * top_n, 0)
    elems.remove(ident)
    elems = [ident] + elems
    idx = {e: i for i, e in enumerate(elems)}
    n = len(elems)
    T = [[0] * n for _ in range(n)]
    for i, (v1, s1) in enumerate(elems):
        for j, (v2, s2) in enumerate(elems):
            # (v1, s1)*(v2, s2) = (v1 * shift_{s1}(v2), (s1+s2)%top_n)
            nv = tuple(base_T[v1[k]][v2[(k - s1) % top_n]] for k in range(top_n))
            T[i][j] = idx[(nv, (s1 + s2) % top_n)]
    return T


def inverses_from_table(T: list[list[int]]) -> list[int]:
    n = len(T)
    inv = [0] * n
    for i in range(n):
        for j in range(n):
            if T[i][j] == 0:
                inv[i] = j
                break
    return inv


def subgroup_closure(T: list[list[int]], gens: list[int]) -> frozenset[int]:
    sub = {0}
    q = deque([0])
    for g in gens:
        if g not in sub:
            sub.add(g)
            q.append(g)
    while q:
        x = q.popleft()
        for g in gens:
            for y in (T[x][g], T[g][x]):
                if y not in sub:
                    sub.add(y)
                    q.append(y)
    return frozenset(sub)


def is_abelian_perms(perms: list[list[int]]) -> bool:
    # Quick check on generators/sample
    m = len(perms[0])
    lim = min(len(perms), 32)
    for i in range(1, lim):
        p = perms[i]
        for j in range(i + 1, lim):
            q = perms[j]
            for x in range(m):
                if p[q[x]] != q[p[x]]:
                    return False
    return True


def build_regular_action(name: str, T: list[list[int]]) -> ActionSpace:
    n = len(T)
    L_perms = [list(T[g]) for g in range(n)]
    R_perms = [[T[x][h] for x in range(n)] for h in range(n)]
    ab = is_abelian_perms(L_perms)
    return ActionSpace(
        name=f"{name}_reg",
        group_name=name,
        subgroup_name="1",
        group_order=n,
        subgroup_order=1,
        m=n,
        normalizer_quotient_order=n,
        L_perms=L_perms,
        R_perms=R_perms,
        is_abelian_L=ab,
        is_abelian_R=ab,
    )


def build_coset_action(
    group_name: str,
    T: list[list[int]],
    inv: list[int],
    H: frozenset[int],
    sub_label: str,
) -> ActionSpace | None:
    """Build exact commuting left-G and right-N_G(H) actions on left cosets G/H."""
    n = len(T)
    h_ord = len(H)
    if n % h_ord != 0:
        return None
    m = n // h_ord

    # Build left cosets xH
    elem_to_coset = [-1] * n
    coset_reps: list[int] = []
    for x in range(n):
        if elem_to_coset[x] != -1:
            continue
        cid = len(coset_reps)
        coset_reps.append(x)
        for h in H:
            elem_to_coset[T[x][h]] = cid
    if len(coset_reps) != m:
        raise RuntimeError(f"Coset count mismatch: {len(coset_reps)} != {m}")

    # Compute normalizer N_G(H) = {g in G : g H g^{-1} = H}
    norm_elems = []
    for g in range(n):
        gi = inv[g]
        ok = True
        for h in H:
            if T[T[g][h]][gi] not in H:
                ok = False
                break
        if ok:
            norm_elems.append(g)

    q_ord = len(norm_elems) // h_ord
    if q_ord < 4:
        return None  # need enough right-action elements for wt 3 or 4

    # Left action permutations (deduplicated, identity first)
    ident = tuple(range(m))
    L_seen = {ident}
    L_perms = [list(ident)]
    for g in range(n):
        p = tuple(elem_to_coset[T[g][rep]] for rep in coset_reps)
        if p not in L_seen:
            L_seen.add(p)
            L_perms.append(list(p))

    # Right action permutations from N_G(H) (deduplicated, identity first)
    R_seen = {ident}
    R_perms = [list(ident)]
    for g in norm_elems:
        p = tuple(elem_to_coset[T[rep][g]] for rep in coset_reps)
        if p not in R_seen:
            R_seen.add(p)
            R_perms.append(list(p))

    if len(R_perms) != q_ord:
        raise RuntimeError(f"Right-action permutation count mismatch: {len(R_perms)} != {q_ord}")
    # Verify exact commutation on sample!
    for lp in L_perms[:min(16, len(L_perms))]:
        for rp in R_perms:
            for x in range(m):
                if lp[rp[x]] != rp[lp[x]]:
                    raise RuntimeError("Coset commutation failed!")

    return ActionSpace(
        name=f"{group_name}_mod_{sub_label}_m{m}_q{q_ord}",
        group_name=group_name,
        subgroup_name=sub_label,
        group_order=n,
        subgroup_order=h_ord,
        m=m,
        normalizer_quotient_order=q_ord,
        L_perms=L_perms,
        R_perms=R_perms,
        is_abelian_L=is_abelian_perms(L_perms),
        is_abelian_R=is_abelian_perms(R_perms),
    )


def find_nonnormal_coset_actions(
    group_name: str,
    T: list[list[int]],
    min_m: int = 12,
    max_m: int = 144,
    min_q: int = 4,
) -> list[ActionSpace]:
    """
    Find conjugacy-distinct NON-NORMAL subgroups H <= G (cyclic and 2-generated)
    with min_m <= [G:H] <= max_m and |N_G(H)/H| >= min_q.
    """
    n = len(T)
    inv = inverses_from_table(T)

    # Conjugacy classes of elements first
    elem_cc_reps = []
    seen_e = set()
    for g in range(1, n):
        if g in seen_e:
            continue
        elem_cc_reps.append(g)
        for x in range(n):
            seen_e.add(T[T[x][g]][inv[x]])

    # Candidate subgroups: all cyclic <g> and 2-gen <g, h> of order dividing n with n/|H| in [min_m, max_m]
    max_h = n // min_m
    min_h = max(2, (n + max_m - 1) // max_m)
    if max_h < 2:
        return []

    subgroups_by_conj: list[frozenset[int]] = []
    seen_subs: set[frozenset[int]] = set()

    def try_add(H: frozenset[int]):
        h_ord = len(H)
        if not (min_h <= h_ord <= max_h):
            return
        if H in seen_subs:
            return
        # Check normality & mark entire conjugacy class
        conj_class = set()
        for x in range(n):
            xi = inv[x]
            cH = frozenset(T[T[x][h]][xi] for h in H)
            conj_class.add(cH)
        seen_subs.update(conj_class)
        if len(conj_class) == 1:
            return  # normal subgroup -> just a quotient group!
        subgroups_by_conj.append(H)

    # 1) Cyclic subgroups from conjugacy reps
    small_elems = []
    for g in elem_cc_reps:
        H = subgroup_closure(T, [g])
        if len(H) <= max_h:
            small_elems.append(g)
            try_add(H)

    # 2) 2-generated subgroups (for orders up to 720, fast if restricted to small-order elements)
    if n <= 720:
        cand_h_elems = [x for x in range(1, n) if len(subgroup_closure(T, [x])) <= max_h]
        # Limit pairs if huge
        if len(cand_h_elems) > 120:
            cand_h_elems = cand_h_elems[:120]
        for g in small_elems:
            for h in cand_h_elems:
                if g == h:
                    continue
                H = subgroup_closure(T, [g, h])
                if min_h <= len(H) <= max_h:
                    try_add(H)

    actions: list[ActionSpace] = []
    for idx, H in enumerate(subgroups_by_conj):
        act = build_coset_action(group_name, T, inv, H, f"H{len(H)}_{idx}")
        if act is not None and act.normalizer_quotient_order >= min_q:
            # Skip duplicate action sizes with identical |L|, |R|, abelian flags? Keep distinct!
            actions.append(act)
    return actions


def export_action_file(actions: list[ActionSpace], path: str) -> None:
    """Export actions in a super-fast plain text format for the C++20 search engine."""
    with open(path, "w") as f:
        f.write(f"{len(actions)}\n")
        for a in actions:
            f.write(
                f"{a.name} {a.group_name} {a.subgroup_name} {a.group_order} "
                f"{a.subgroup_order} {a.m} {len(a.L_perms)} {len(a.R_perms)} "
                f"{int(a.is_abelian_L)} {int(a.is_abelian_R)}\n"
            )
            for p in a.L_perms:
                f.write(" ".join(map(str, p)) + "\n")
            for p in a.R_perms:
                f.write(" ".join(map(str, p)) + "\n")


def build_default_action_library() -> list[ActionSpace]:
    """
    Build a comprehensive catalog of non-abelian regular actions AND non-normal
    coset actions spanning m in [12, 144] (covering n in [48, 288] across
    2BGA, Coset-2BGA, LP(1x2,2x1), LP(2x2,1x1), LP(2x3,1x1), LP(3x3,1x1), LP(2x2,2x2)).
    """
    actions: list[ActionSpace] = []
    groups: list[tuple[str, list[list[int]]]] = []

    # 1) Non-solvable / Simple / Matrix groups (COMPLETELY UNEXPLORED in Coset-2BGA & LP!)
    T_A5 = sym_group_table(5, even_only=True)         # 60
    T_S5 = sym_group_table(5, even_only=False)        # 120
    T_SL23 = matrix_group_gl2(3, det_one_only=True)   # 24
    T_GL23 = matrix_group_gl2(3, det_one_only=False)  # 48
    T_SL25 = matrix_group_gl2(5, det_one_only=True)   # 120
    T_PSL27 = matrix_group_gl2(7, det_one_only=True, projective=True)  # 168
    T_PGL27 = matrix_group_gl2(7, det_one_only=False, projective=True) # 336
    T_SL27 = matrix_group_gl2(7, det_one_only=True, projective=False)  # 336
    T_A6 = sym_group_table(6, even_only=True)         # 360
    T_S6 = sym_group_table(6, even_only=False)        # 720
    T_A4 = sym_group_table(4, even_only=True)         # 12
    T_S4 = sym_group_table(4, even_only=False)        # 24
    T_S3 = sym_group_table(3, even_only=False)        # 6
    T_GL25 = matrix_group_gl2(5, det_one_only=False)  # 480
    T_PSL211 = matrix_group_gl2(11, det_one_only=True, projective=True) # 660

    groups += [
        ("A5", T_A5),
        ("S5", T_S5),
        ("SL2_3", T_SL23),
        ("GL2_3", T_GL23),
        ("SL2_5", T_SL25),
        ("PSL2_7", T_PSL27),
        ("PGL2_7", T_PGL27),
        ("SL2_7", T_SL27),
        ("A6", T_A6),
        ("S6", T_S6),
        ("GL2_5", T_GL25),
        ("PSL2_11", T_PSL211),
        ("A4", T_A4),
        ("S4", T_S4),
    ]

    # Direct products of non-solvable & matrix groups with C_r (giving huge normalizer quotients!)
    for r in [2, 3, 4, 5, 6]:
        Cr = cyclic_table(r)
        if 60 * r <= 360:
            groups.append((f"A5xC{r}", direct_product_table(T_A5, Cr)))
        if 120 * r <= 360:
            groups.append((f"S5xC{r}", direct_product_table(T_S5, Cr)))
            groups.append((f"SL2_5xC{r}", direct_product_table(T_SL25, Cr)))
        if 168 * r <= 504:
            groups.append((f"PSL2_7xC{r}", direct_product_table(T_PSL27, Cr)))
        if 48 * r <= 288:
            groups.append((f"GL2_3xC{r}", direct_product_table(T_GL23, Cr)))
        if 24 * r <= 288:
            groups.append((f"SL2_3xC{r}", direct_product_table(T_SL23, Cr)))
            groups.append((f"S4xC{r}", direct_product_table(T_S4, Cr)))
        if 12 * r <= 144:
            groups.append((f"A4xC{r}", direct_product_table(T_A4, Cr)))
    groups.append(("A4xC7", direct_product_table(T_A4, cyclic_table(7))))
    groups.append(("A4xC8", direct_product_table(T_A4, cyclic_table(8))))
    groups.append(("A4xC9", direct_product_table(T_A4, cyclic_table(9))))
    groups.append(("A4xC10", direct_product_table(T_A4, cyclic_table(10))))
    groups.append(("S4xC7", direct_product_table(T_S4, cyclic_table(7))))
    groups.append(("S4xS3", direct_product_table(T_S4, T_S3)))
    groups.append(("S4xD4", direct_product_table(T_S4, metacyclic_table(4, 2, 3))))
    groups.append(("A4xA4", direct_product_table(T_A4, T_A4)))
    groups.append(("SL2_3xS3", direct_product_table(T_SL23, T_S3)))

    # 2) Affine / Frobenius / Heisenberg / Wreath groups
    T_AGL1_8 = agl1_f8_table()  # 56
    T_AGL1_9 = agl1_f9_table()  # 72
    T_H3_3 = heisenberg_mod_p_table(3)  # 27
    T_H3_5 = heisenberg_mod_p_table(5)  # 125
    T_S3wrC2 = wreath_table(T_S3, 2)    # 72
    T_C3wrC3 = wreath_table(cyclic_table(3), 3) # 81
    T_C4wrC2 = wreath_table(cyclic_table(4), 2) # 32
    T_C5wrC2 = wreath_table(cyclic_table(5), 2) # 50
    T_C6wrC2 = wreath_table(cyclic_table(6), 2) # 72
    T_C7wrC2 = wreath_table(cyclic_table(7), 2) # 98
    T_C8wrC2 = wreath_table(cyclic_table(8), 2) # 128
    groups += [
        ("AGL1_8", T_AGL1_8),
        ("AGL1_8xC2", direct_product_table(T_AGL1_8, cyclic_table(2))),
        ("AGL1_8xC3", direct_product_table(T_AGL1_8, cyclic_table(3))),
        ("AGL1_9", T_AGL1_9),
        ("AGL1_9xC2", direct_product_table(T_AGL1_9, cyclic_table(2))),
        ("H3_3", T_H3_3),
        ("H3_3xC2", direct_product_table(T_H3_3, cyclic_table(2))),
        ("H3_3xC3", direct_product_table(T_H3_3, cyclic_table(3))),
        ("H3_3xC4", direct_product_table(T_H3_3, cyclic_table(4))),
        ("H3_3xC5", direct_product_table(T_H3_3, cyclic_table(5))),
        ("H3_5", T_H3_5),
        ("S3wrC2", T_S3wrC2),
        ("S3wrC2xC2", direct_product_table(T_S3wrC2, cyclic_table(2))),
        ("S3wrC2xC3", direct_product_table(T_S3wrC2, cyclic_table(3))),
        ("C3wrC3", T_C3wrC3),
        ("C3wrC3xC2", direct_product_table(T_C3wrC3, cyclic_table(2))),
        ("C4wrC2", T_C4wrC2),
        ("C5wrC2", T_C5wrC2),
        ("C6wrC2", T_C6wrC2),
        ("C7wrC2", T_C7wrC2),
        ("C8wrC2", T_C8wrC2),
    ]

    # 3) Rich Metacyclic Z_a rtimes_q Z_b, Dicyclic Dic_m, Semidihedral SD_{2^k}
    meta_specs = [
        # (a, b, q) covering rich non-abelian orders 16..144
        (7, 3, 2), (9, 3, 4), (13, 3, 3), (13, 4, 5), (13, 6, 2), (19, 3, 7), (21, 3, 4),
        (5, 4, 2), (5, 4, 4), (7, 6, 3), (11, 5, 3), (11, 10, 2), (17, 4, 4), (17, 8, 2),
        (8, 2, 5), (8, 4, 3), (8, 4, 5), (9, 6, 2), (9, 6, 4), (12, 2, 5), (12, 2, 7),
        (12, 4, 5), (12, 4, 7), (15, 4, 2), (15, 4, 4), (16, 2, 7), (16, 2, 9), (16, 4, 3), (16, 4, 5),
        (16, 4, 7), (16, 4, 9), (18, 3, 7), (20, 2, 9), (20, 4, 3), (20, 4, 9),
        (21, 2, 8), (21, 6, 2), (24, 2, 5), (24, 2, 7), (24, 2, 11), (24, 2, 13), (24, 4, 5), (24, 4, 7),
        (25, 4, 7), (25, 5, 6), (27, 3, 10), (28, 2, 13), (28, 3, 9), (32, 2, 15), (32, 2, 17),
        (32, 4, 7), (32, 4, 9), (36, 2, 17), (36, 3, 13), (36, 4, 7), (40, 2, 9), (40, 2, 11),
        (42, 2, 13), (45, 2, 19), (48, 2, 7), (48, 2, 17), (48, 2, 23), (56, 2, 15), (60, 2, 11),
        (60, 2, 19), (64, 2, 31), (72, 2, 17),
    ]
    for a, b, q in meta_specs:
        if pow(q, b, a) == 1 and math.gcd(q, a) == 1 and q != 1:
            groups.append((f"Z{a}x{q}Z{b}", metacyclic_table(a, b, q)))

    # Dicyclic Dic_m (order 4m) and Dihedral D_m (order 2m)
    for m in [4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 24, 28, 30, 32, 36]:
        if 4 * m <= 144:
            groups.append((f"Dic{m}", dicyclic_table(m)))
    for m in [8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 24, 27, 28, 30, 32, 36, 40, 42, 45, 48, 54, 60, 64, 72]:
        groups.append((f"D{m}", metacyclic_table(m, 2, m - 1)))

    # Key direct products of small non-abelian groups with cyclic groups
    T_D4 = metacyclic_table(4, 2, 3)
    T_Q8 = dicyclic_table(2)
    for r in [3, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 18]:
        if 8 * r <= 144:
            groups.append((f"Q8xC{r}", direct_product_table(T_Q8, cyclic_table(r))))
            groups.append((f"D4xC{r}", direct_product_table(T_D4, cyclic_table(r))))
        if 6 * r <= 144:
            groups.append((f"S3xC{r}", direct_product_table(T_S3, cyclic_table(r))))

    # Build regular actions (for 12 <= |G| <= 144) and coset actions (for |G| <= 720, 12 <= m <= 144)
    seen_names = set()
    for gname, T in groups:
        if gname in seen_names:
            continue
        seen_names.add(gname)
        ord_g = len(T)
        if 12 <= ord_g <= 144:
            actions.append(build_regular_action(gname, T))
        # Coset actions on non-normal subgroups
        if ord_g >= 24 and ord_g <= 720:
            c_acts = find_nonnormal_coset_actions(gname, T, min_m=12, max_m=144, min_q=4)
            actions.extend(c_acts)

    return actions


if __name__ == "__main__":
    import sys, time
    t0 = time.perf_counter()
    acts = build_default_action_library()
    dt = time.perf_counter() - t0
    reg = [a for a in acts if a.subgroup_order == 1]
    cos = [a for a in acts if a.subgroup_order > 1]
    nonab_R_cos = [a for a in cos if not a.is_abelian_R]
    print(f"Built {len(acts)} action spaces ({len(reg)} regular, {len(cos)} non-normal coset, {len(nonab_R_cos)} with NON-ABELIAN N(H)/H!) in {dt:.2f}s")
    out = sys.argv[1] if len(sys.argv) >= 2 else "actions_lib.txt"
    export_action_file(acts, out)
    print(f"Exported to {out} ({os.path.getsize(out)/1e6:.2f} MB)")
