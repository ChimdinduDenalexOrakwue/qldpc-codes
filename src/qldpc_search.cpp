// High-Throughput 16-Core C++20 Algebraic qLDPC Code Search Engine.
//
// Searches unified left/right commuting permutation-action Lifted Product and
// Coset-2BGA CSS code families:
//   H_X = [ I_{rA} (x) B  |  A (x) I_{rB} ]
//   H_Z = [ A^T (x) I_{cB} | I_{cA} (x) B^T ]
// where entries of A are sums of left-action permutations L_g (g in G) and
// entries of B are sums of right-action permutations R_h (h in N_G(H)).
// Automatically satisfies H_X H_Z^T = 0 (mod 2) by associativity (gx)h = g(xh).
//
// Templates supported:
//   0: 2BGA / Coset-2BGA      (1x1) x (1x1), n = 2m
//   1: LP(1x2, 2x1)           (1x2) x (2x1), n = 5m, k >= m guaranteed
//   2: LP(2x2, 1x1)           (2x2) x (1x1), n = 4m
//   3: LP(2x3, 1x1)           (2x3) x (1x1), n = 5m
//   4: LP(3x3, 1x1)           (3x3) x (1x1), n = 6m
//   5: LP(2x2, 2x2)           (2x2) x (2x2), n = 8m
//   6: LP(2x3, 2x1)           (2x3) x (2x1), n = 8m, k >= m guaranteed
//
// Zero external dependencies (C++20 stdlib + pthreads).

#include <algorithm>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <mutex>
#include <numeric>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <tuple>
#include <vector>

static constexpr int MAX_WORDS = 5; // supports n <= 320

struct Bits {
    uint64_t w[MAX_WORDS] = {0};
    inline void set(int i) { w[i >> 6] |= (1ULL << (i & 63)); }
    inline void flip(int i) { w[i >> 6] ^= (1ULL << (i & 63)); }
    inline bool get(int i) const { return (w[i >> 6] >> (i & 63)) & 1ULL; }
    inline void xor_with(const Bits& o, int nw) {
        for (int i = 0; i < nw; ++i) w[i] ^= o.w[i];
    }
    inline int popcount(int nw) const {
        int s = 0;
        for (int i = 0; i < nw; ++i) s += __builtin_popcountll(w[i]);
        return s;
    }
    inline bool dot(const Bits& o, int nw) const {
        uint64_t acc = 0;
        for (int i = 0; i < nw; ++i) acc ^= (w[i] & o.w[i]);
        return (__builtin_parityll(acc) != 0);
    }
    inline int first_bit(int nw) const {
        for (int i = 0; i < nw; ++i) {
            if (w[i]) return (i << 6) + __builtin_ctzll(w[i]);
        }
        return -1;
    }
};

struct ActionSpace {
    std::string name, group_name, subgroup_name;
    int group_order, subgroup_order, m, num_L, num_R;
    int is_abelian_L, is_abelian_R;
    std::vector<std::vector<uint16_t>> L; // [num_L][m]
    std::vector<std::vector<uint16_t>> R; // [num_R][m]
    std::vector<int> L_min_cycle; // shortest cycle length of L[g] on 0..m-1
    std::vector<int> R_min_cycle; // shortest cycle length of R[h] on 0..m-1
};

static int min_cycle_len(const std::vector<uint16_t>& perm) {
    int m = (int)perm.size();
    std::vector<uint8_t> vis(m, 0);
    int best = m + 1;
    for (int i = 0; i < m; ++i) {
        if (vis[i]) continue;
        int cur = i, len = 0;
        while (!vis[cur]) {
            vis[cur] = 1;
            cur = perm[cur];
            ++len;
        }
        if (len < best) best = len;
    }
    return best;
}

static std::vector<ActionSpace> load_actions(const std::string& path) {
    std::ifstream fin(path);
    if (!fin) { std::cerr << "Cannot open action file: " << path << "\n"; exit(1); }
    int count = 0;
    fin >> count;
    std::vector<ActionSpace> out;
    out.reserve(count);
    for (int i = 0; i < count; ++i) {
        ActionSpace a;
        fin >> a.name >> a.group_name >> a.subgroup_name
            >> a.group_order >> a.subgroup_order >> a.m
            >> a.num_L >> a.num_R >> a.is_abelian_L >> a.is_abelian_R;
        a.L.assign(a.num_L, std::vector<uint16_t>(a.m));
        a.R.assign(a.num_R, std::vector<uint16_t>(a.m));
        for (int g = 0; g < a.num_L; ++g)
            for (int x = 0; x < a.m; ++x) fin >> a.L[g][x];
        for (int h = 0; h < a.num_R; ++h)
            for (int x = 0; x < a.m; ++x) fin >> a.R[h][x];
        a.L_min_cycle.resize(a.num_L);
        a.R_min_cycle.resize(a.num_R);
        for (int g = 0; g < a.num_L; ++g) a.L_min_cycle[g] = min_cycle_len(a.L[g]);
        for (int h = 0; h < a.num_R; ++h) a.R_min_cycle[h] = min_cycle_len(a.R[h]);
        out.push_back(std::move(a));
    }
    return out;
}

struct BaselineEntry {
    int w, n, k, d;
    bool exact;
};

static std::vector<BaselineEntry> load_baseline(const std::string& path) {
    std::vector<BaselineEntry> out;
    std::ifstream fin(path);
    if (!fin) { std::cerr << "Cannot open baseline file: " << path << "\n"; exit(1); }
    int w, n, k, d, ex;
    while (fin >> w >> n >> k >> d >> ex) {
        out.push_back({w, n, k, d, ex != 0});
    }
    return out;
}

// Minimum distance d required so (w, n, k, d) is NOT dominated by any entry with w' <= w, n' <= n, k' >= k!
static int required_distance(const std::vector<BaselineEntry>& base, int w, int n, int k, bool exact_only) {
    int max_dom_d = 0;
    for (const auto& e : base) {
        if (exact_only && !e.exact) continue;
        if (e.w <= w && e.n <= n && e.k >= k) {
            if (e.d > max_dom_d) max_dom_d = e.d;
        }
    }
    int d_req = max_dom_d + 1;
    // Enforce nontrivial quantum distance floor (no d<=5 codes at n>=48)
    if (n >= 48 && d_req < 6) d_req = 6;
    if (n >= 120 && k < 16 && d_req < 8) d_req = 8;
    return d_req;
}

struct RrefRes {
    std::vector<Bits> rows;
    std::vector<int> pivs;
};

static RrefRes gf2_rref(std::vector<Bits> mat, int n, int nw) {
    int m = (int)mat.size();
    std::vector<int> pivs;
    pivs.reserve(std::min(m, n));
    int r = 0;
    for (int c = 0; c < n && r < m; ++c) {
        int piv = -1;
        for (int i = r; i < m; ++i) {
            if (mat[i].get(c)) { piv = i; break; }
        }
        if (piv == -1) continue;
        if (piv != r) std::swap(mat[r], mat[piv]);
        for (int i = 0; i < m; ++i) {
            if (i != r && mat[i].get(c)) mat[i].xor_with(mat[r], nw);
        }
        pivs.push_back(c);
        ++r;
    }
    mat.resize(r);
    return {std::move(mat), std::move(pivs)};
}

// Fast connectedness check of the combined CSS Tanner graph (variables connected via H_X or H_Z checks)
static bool is_tanner_connected(const std::vector<Bits>& HX, const std::vector<Bits>& HZ, int n) {
    std::vector<int> parent(n);
    std::iota(parent.begin(), parent.end(), 0);
    auto find = [&](int x) {
        while (parent[x] != x) { parent[x] = parent[parent[x]]; x = parent[x]; }
        return x;
    };
    auto unite = [&](int a, int b) {
        a = find(a); b = find(b);
        if (a != b) parent[a] = b;
    };
    auto process = [&](const std::vector<Bits>& H) {
        for (const auto& row : H) {
            int first = -1;
            for (int w = 0; w < MAX_WORDS; ++w) {
                uint64_t x = row.w[w];
                while (x) {
                    int b = (w << 6) + __builtin_ctzll(x);
                    x &= (x - 1);
                    if (b >= n) break;
                    if (first == -1) first = b;
                    else unite(first, b);
                }
            }
        }
    };
    process(HX);
    process(HZ);
    int root0 = find(0);
    for (int i = 1; i < n; ++i) if (find(i) != root0) return false;
    return true;
}

static std::vector<Bits> gf2_nullspace_from_rref(const RrefRes& rr, int n) {
    std::vector<uint8_t> is_piv(n, 0);
    for (int p : rr.pivs) is_piv[p] = 1;
    std::vector<Bits> basis;
    basis.reserve(n - rr.pivs.size());
    for (int fc = 0; fc < n; ++fc) {
        if (is_piv[fc]) continue;
        Bits v;
        v.set(fc);
        for (size_t i = 0; i < rr.pivs.size(); ++i) {
            if (rr.rows[i].get(fc)) v.set(rr.pivs[i]);
        }
        basis.push_back(v);
    }
    return basis;
}

// Fast randomized information-set distance upper-bound killer.
// Returns best upper bound found, early-aborting immediately if weight < d_req!
static int fast_dist_ub(
    const std::vector<Bits>& /*H_stab*/,
    const std::vector<Bits>& /*H_dual*/,
    const RrefRes& rr_stab,
    const RrefRes& rr_dual,
    int n, int nw, int k,
    int d_req, int max_rounds, bool do_pairs,
    std::mt19937_64& rng
) {
    // Basis of ker(H_dual)
    auto ker = gf2_nullspace_from_rref(rr_dual, n);
    // Find dual logicals (just k rows of ker(H_stab) independent mod H_dual) to test nontriviality!
    auto ker_other = gf2_nullspace_from_rref(rr_stab, n);
    std::vector<Bits> cur_rows = rr_dual.rows;
    std::vector<int> cur_pivs = rr_dual.pivs;
    std::vector<Bits> L_dual;
    L_dual.reserve(k);
    for (const auto& v : ker_other) {
        Bits w = v;
        for (size_t i = 0; i < cur_pivs.size(); ++i) {
            if (w.get(cur_pivs[i])) w.xor_with(cur_rows[i], nw);
        }
        int fb = w.first_bit(nw);
        if (fb >= 0) {
            L_dual.push_back(v);
            cur_rows.push_back(w);
            cur_pivs.push_back(fb);
            if ((int)L_dual.size() == k) break;
        }
    }
    if ((int)L_dual.size() != k) return 0;

    auto is_nontriv = [&](const Bits& v) {
        for (int l = 0; l < k; ++l) if (v.dot(L_dual[l], nw)) return true;
        return false;
    };

    int dim = (int)ker.size();
    int best_d = n + 1;
    // Quick check on initial ker rows
    for (const auto& v : ker) {
        int wt = v.popcount(nw);
        if (wt < best_d && is_nontriv(v)) {
            best_d = wt;
            if (best_d < d_req) return best_d;
        }
    }

    std::vector<int> perm(n);
    std::iota(perm.begin(), perm.end(), 0);
    std::vector<Bits> M;
    M.resize(dim);
    std::vector<int> idx(dim);

    for (int rd = 0; rd < max_rounds; ++rd) {
        std::shuffle(perm.begin(), perm.end(), rng);
        M = ker;
        int r = 0;
        for (int pi = 0; pi < n && r < dim; ++pi) {
            int c = perm[pi];
            int piv = -1;
            for (int i = r; i < dim; ++i) {
                if (M[i].get(c)) { piv = i; break; }
            }
            if (piv == -1) continue;
            if (piv != r) std::swap(M[r], M[piv]);
            for (int i = 0; i < dim; ++i) {
                if (i != r && M[i].get(c)) M[i].xor_with(M[r], nw);
            }
            ++r;
        }
        for (int i = 0; i < r; ++i) {
            int wt = M[i].popcount(nw);
            if (wt < best_d && is_nontriv(M[i])) {
                best_d = wt;
                if (best_d < d_req) return best_d;
            }
        }
        if (do_pairs) {
            int top = std::min(r, 20);
            std::iota(idx.begin(), idx.begin() + r, 0);
            std::partial_sort(idx.begin(), idx.begin() + top, idx.begin() + r,
                              [&](int a, int b) { return M[a].popcount(nw) < M[b].popcount(nw); });
            for (int a = 0; a < top; ++a) {
                for (int b = a + 1; b < top; ++b) {
                    Bits x = M[idx[a]];
                    x.xor_with(M[idx[b]], nw);
                    int wt = x.popcount(nw);
                    if (wt < best_d && is_nontriv(x)) {
                        best_d = wt;
                        if (best_d < d_req) return best_d;
                    }
                }
            }
        }
    }
    return best_d;
}

// Build H_X and H_Z from general lifted product (A, B) over ActionSpace:
// A: rA x cA matrix of lists of L-indices
// B: rB x cB matrix of lists of R-indices
// H_X = [ I_{rA} (x) B  |  A (x) I_{rB} ]   (rA*rB*m rows, (rA*cB + cA*rB)*m cols)
// H_Z = [ A^T (x) I_{cB} | I_{cA} (x) B^T ] (cA*cB*m rows, (rA*cB + cA*rB)*m cols)
// Note: for permutation p, matrix P has P[p[x], x] = 1 (so (Pv)_{p[x]} = v_x, P^T[x, p[x]] = 1).
// Commutativity check: L_g R_h = R_h L_g => P_{L_g} P_{R_h} = P_{R_h} P_{L_g}!
struct LPCodeSpec {
    int rA, cA, rB, cB;
    std::vector<std::vector<std::vector<int>>> A; // [rA][cA] -> vector of L indices
    std::vector<std::vector<std::vector<int>>> B; // [rB][cB] -> vector of R indices
};

static bool build_lp_matrices(
    const ActionSpace& act,
    const LPCodeSpec& spec,
    std::vector<Bits>& HX,
    std::vector<Bits>& HZ,
    int& n_out,
    int& max_w_out
) {
    int m = act.m;
    int rA = spec.rA, cA = spec.cA, rB = spec.rB, cB = spec.cB;
    int left_blocks = rA * cB;
    int right_blocks = cA * rB;
    int n = (left_blocks + right_blocks) * m;
    if (n > MAX_WORDS * 64) return false;
    int mx = rA * rB * m;
    int mz = cA * cB * m;
    HX.assign(mx, Bits{});
    HZ.assign(mz, Bits{});

    // H_X rows indexed by (ia, ib, row_x) -> (ia*rB + ib)*m + row_x
    // Left cols: (ia, jb, col_x) -> (ia*cB + jb)*m + col_x, block B[ib][jb]
    // Right cols: left_blocks*m + (ja*rB + ib)*m + col_x, block A[ia][ja]
    for (int ia = 0; ia < rA; ++ia) {
        for (int ib = 0; ib < rB; ++ib) {
            int row_base = (ia * rB + ib) * m;
            // I_{rA} (x) B
            for (int jb = 0; jb < cB; ++jb) {
                int col_base = (ia * cB + jb) * m;
                for (int ridx : spec.B[ib][jb]) {
                    const auto& p = act.R[ridx];
                    for (int x = 0; x < m; ++x) {
                        HX[row_base + p[x]].flip(col_base + x);
                    }
                }
            }
            // A (x) I_{rB}
            for (int ja = 0; ja < cA; ++ja) {
                int col_base = (left_blocks + ja * rB + ib) * m;
                for (int lidx : spec.A[ia][ja]) {
                    const auto& p = act.L[lidx];
                    for (int x = 0; x < m; ++x) {
                        HX[row_base + p[x]].flip(col_base + x);
                    }
                }
            }
        }
    }

    // H_Z rows indexed by (ja, jb, row_x) -> (ja*cB + jb)*m + row_x
    // Left cols: (ia*cB + jb)*m + col_x, block (A[ia][ja])^T
    // Right cols: left_blocks*m + (ja*rB + ib)*m + col_x, block (B[ib][jb])^T
    for (int ja = 0; ja < cA; ++ja) {
        for (int jb = 0; jb < cB; ++jb) {
            int row_base = (ja * cB + jb) * m;
            // A^T (x) I_{cB}: P^T[x, p[x]] = 1
            for (int ia = 0; ia < rA; ++ia) {
                int col_base = (ia * cB + jb) * m;
                for (int lidx : spec.A[ia][ja]) {
                    const auto& p = act.L[lidx];
                    for (int x = 0; x < m; ++x) {
                        HZ[row_base + x].flip(col_base + p[x]);
                    }
                }
            }
            // I_{cA} (x) B^T
            for (int ib = 0; ib < rB; ++ib) {
                int col_base = (left_blocks + ja * rB + ib) * m;
                for (int ridx : spec.B[ib][jb]) {
                    const auto& p = act.R[ridx];
                    for (int x = 0; x < m; ++x) {
                        HZ[row_base + x].flip(col_base + p[x]);
                    }
                }
            }
        }
    }

    int nw = (n + 63) / 64;
    int mw = 0;
    for (const auto& r : HX) {
        int wt = r.popcount(nw);
        if (wt == 0) return false;
        if (wt > mw) mw = wt;
    }
    for (const auto& r : HZ) {
        int wt = r.popcount(nw);
        if (wt == 0) return false;
        if (wt > mw) mw = wt;
    }
    n_out = n;
    max_w_out = mw;
    return true;
}

static std::vector<int> sample_distinct(int pool_size, int count, bool include_zero, std::mt19937_64& rng) {
    std::vector<int> res;
    res.reserve(count);
    if (include_zero) res.push_back(0);
    while ((int)res.size() < count) {
        int v = (int)(rng() % pool_size);
        if (std::find(res.begin(), res.end(), v) == res.end()) res.push_back(v);
    }
    return res;
}

// Sample weight-2 element [0, g] biased toward high min-cycle-length elements!
static std::vector<int> sample_high_cycle_pair(
    int pool_size, const std::vector<int>& min_cyc, int min_target_cyc, std::mt19937_64& rng
) {
    std::vector<int> good;
    for (int i = 1; i < pool_size; ++i) {
        if (min_cyc[i] >= min_target_cyc) good.push_back(i);
    }
    if (good.empty()) {
        // Fallback to max cycle length elements
        int best_c = 0;
        for (int i = 1; i < pool_size; ++i) best_c = std::max(best_c, min_cyc[i]);
        for (int i = 1; i < pool_size; ++i) if (min_cyc[i] >= best_c - 1) good.push_back(i);
    }
    if (good.empty()) return sample_distinct(pool_size, 2, true, rng);
    int g = good[rng() % good.size()];
    return {0, g};
}

static std::string spec_to_string(const LPCodeSpec& s) {
    std::ostringstream oss;
    oss << "A=[";
    for (int i = 0; i < s.rA; ++i) {
        if (i) oss << ";";
        for (int j = 0; j < s.cA; ++j) {
            if (j) oss << ",";
            oss << "{";
            for (size_t t = 0; t < s.A[i][j].size(); ++t) {
                if (t) oss << "+";
                oss << s.A[i][j][t];
            }
            oss << "}";
        }
    }
    oss << "] B=[";
    for (int i = 0; i < s.rB; ++i) {
        if (i) oss << ";";
        for (int j = 0; j < s.cB; ++j) {
            if (j) oss << ",";
            oss << "{";
            for (size_t t = 0; t < s.B[i][j].size(); ++t) {
                if (t) oss << "+";
                oss << s.B[i][j][t];
            }
            oss << "}";
        }
    }
    oss << "]";
    return oss.str();
}

static void save_candidate_matrix(
    const std::string& path,
    const std::vector<Bits>& HX,
    const std::vector<Bits>& HZ,
    int n
) {
    std::ofstream fout(path);
    fout << n << " " << HX.size() << " " << HZ.size() << "\n";
    auto dump = [&](const std::vector<Bits>& H) {
        for (const auto& row : H) {
            std::vector<int> supp;
            for (int c = 0; c < n; ++c) if (row.get(c)) supp.push_back(c);
            fout << supp.size();
            for (int c : supp) fout << " " << c;
            fout << "\n";
        }
    };
    dump(HX);
    dump(HZ);
}

// Template definitions
struct TemplateConfig {
    std::string label;
    int id; // 0=2BGA, 1=LP12_21, 2=LP22_11, 3=LP23_11, 4=LP33_11, 5=LP22_22, 6=LP23_21
    int target_w;
    int rA, cA, rB, cB;
    int mult; // n = mult * m
    std::vector<std::vector<int>> wA;
    std::vector<std::vector<int>> wB;
    bool require_nonabelian_R;
};

static std::vector<TemplateConfig> build_templates(const std::string& mode) {
    std::vector<TemplateConfig> T;
    auto add = [&](const std::string& lab, int id, int tw, int rA, int cA, int rB, int cB,
                   std::vector<std::vector<int>> wA, std::vector<std::vector<int>> wB, bool nabR = false) {
        T.push_back({lab, id, tw, rA, cA, rB, cB, rA * cB + cA * rB, std::move(wA), std::move(wB), nabR});
    };

    if (mode == "all" || mode == "2bga") {
        add("2BGA_w6_33", 0, 6, 1, 1, 1, 1, {{3}}, {{3}});
        add("2BGA_w6_24", 0, 6, 1, 1, 1, 1, {{2}}, {{4}});
        add("2BGA_w6_42", 0, 6, 1, 1, 1, 1, {{4}}, {{2}});
        add("2BGA_w7_34", 0, 7, 1, 1, 1, 1, {{3}}, {{4}});
        add("2BGA_w7_43", 0, 7, 1, 1, 1, 1, {{4}}, {{3}});
        add("2BGA_w7_25", 0, 7, 1, 1, 1, 1, {{2}}, {{5}});
        add("2BGA_w8_44", 0, 8, 1, 1, 1, 1, {{4}}, {{4}});
        add("2BGA_w8_35", 0, 8, 1, 1, 1, 1, {{3}}, {{5}});
        add("2BGA_w8_53", 0, 8, 1, 1, 1, 1, {{5}}, {{3}});
        add("2BGA_w8_26", 0, 8, 1, 1, 1, 1, {{2}}, {{6}});
    }
    if (mode == "all" || mode == "lp12") {
        // HIGH-RATE SECRET WEAPON: n = 5m, k >= m!
        add("LP12x21_w6_22_22", 1, 6, 1, 2, 2, 1, {{2, 2}}, {{2}, {2}}, true);
        add("LP12x21_w7_32_22", 1, 7, 1, 2, 2, 1, {{3, 2}}, {{2}, {2}}, true);
        add("LP12x21_w7_22_32", 1, 7, 1, 2, 2, 1, {{2, 2}}, {{3}, {2}}, true);
        add("LP12x21_w8_32_32", 1, 8, 1, 2, 2, 1, {{3, 2}}, {{3}, {2}}, true);
        add("LP12x21_w8_33_22", 1, 8, 1, 2, 2, 1, {{3, 3}}, {{2}, {2}}, true);
        add("LP12x21_w8_22_33", 1, 8, 1, 2, 2, 1, {{2, 2}}, {{3}, {3}}, true);
        // Ultra-high-rate LP(1x2, 3x1): n = 7m, k >= 2m (rate >= 28.6%)!
        add("LP12x31_w8_22_222", 1, 8, 1, 2, 3, 1, {{2, 2}}, {{2}, {2}, {2}}, true);
    }
    if (mode == "all" || mode == "lp22") {
        // n = 4m (extends Rajpurohit 2026 to w=8 and non-solvable groups!)
        add("LP22x11_w6_21_3", 2, 6, 2, 2, 1, 1, {{2, 1}, {1, 2}}, {{3}});
        add("LP22x11_w6_12_3", 2, 6, 2, 2, 1, 1, {{1, 2}, {2, 1}}, {{3}});
        add("LP22x11_w7_22_3", 2, 7, 2, 2, 1, 1, {{2, 2}, {2, 2}}, {{3}});
        add("LP22x11_w7_21_4", 2, 7, 2, 2, 1, 1, {{2, 1}, {1, 2}}, {{4}});
        add("LP22x11_w8_22_4", 2, 8, 2, 2, 1, 1, {{2, 2}, {2, 2}}, {{4}});
        add("LP22x11_w8_32_3", 2, 8, 2, 2, 1, 1, {{3, 2}, {2, 3}}, {{3}});
        add("LP22x11_w8_31_4", 2, 8, 2, 2, 1, 1, {{3, 1}, {1, 3}}, {{4}});
    }
    if (mode == "all" || mode == "lp23") {
        // n = 5m
        add("LP23x11_w6_111_3", 3, 6, 2, 3, 1, 1, {{1, 1, 1}, {1, 1, 1}}, {{3}});
        add("LP23x11_w7_111_4", 3, 7, 2, 3, 1, 1, {{1, 1, 1}, {1, 1, 1}}, {{4}});
        add("LP23x11_w7_211_3", 3, 7, 2, 3, 1, 1, {{2, 1, 1}, {1, 2, 1}}, {{3}});
        add("LP23x11_w8_211_4", 3, 8, 2, 3, 1, 1, {{2, 1, 1}, {1, 2, 1}}, {{4}});
        // n = 6m
        add("LP33x11_w6_111_3", 4, 6, 3, 3, 1, 1, {{1, 1, 1}, {1, 1, 1}, {1, 1, 1}}, {{3}});
        add("LP33x11_w7_111_4", 4, 7, 3, 3, 1, 1, {{1, 1, 1}, {1, 1, 1}, {1, 1, 1}}, {{4}});
        // n = 8m
        add("LP22x22_w6_21_21", 5, 6, 2, 2, 2, 2, {{2, 1}, {1, 2}}, {{2, 1}, {1, 2}});
        add("LP22x22_w7_22_21", 5, 7, 2, 2, 2, 2, {{2, 2}, {2, 2}}, {{2, 1}, {1, 2}});
        add("LP22x22_w8_22_22", 5, 8, 2, 2, 2, 2, {{2, 2}, {2, 2}}, {{2, 2}, {2, 2}});
        add("LP23x21_w6_111_22", 6, 6, 2, 3, 2, 1, {{1, 1, 1}, {1, 1, 1}}, {{2}, {2}}, true);
        add("LP23x21_w7_111_32", 6, 7, 2, 3, 2, 1, {{1, 1, 1}, {1, 1, 1}}, {{3}, {2}}, true);
        add("LP23x21_w8_111_33", 6, 8, 2, 3, 2, 1, {{1, 1, 1}, {1, 1, 1}}, {{3}, {3}}, true);
    }
    return T;
}

int main(int argc, char** argv) {
    if (argc < 5) {
        std::cerr << "Usage: " << argv[0]
                  << " <actions_file> <baseline_file> <out_dir> <mode:all|2bga|lp12|lp22|lp23>"
                  << " [seconds=90] [threads=16] [seed=42] [w_filter=0]\n";
        return 1;
    }
    std::string actions_path = argv[1];
    std::string baseline_path = argv[2];
    std::string out_dir = argv[3];
    std::string mode = argv[4];
    double max_seconds = (argc >= 6) ? std::stod(argv[5]) : 90.0;
    int num_threads = (argc >= 7) ? std::stoi(argv[6]) : (int)std::thread::hardware_concurrency();
    uint64_t base_seed = (argc >= 8) ? std::stoull(argv[7]) : 42ULL;
    int w_filter = (argc >= 9) ? std::stoi(argv[8]) : 0; // 0 = all of 6,7,8
    int min_d_override = (argc >= 10) ? std::stoi(argv[9]) : 0;
    int min_k_override = (argc >= 11) ? std::stoi(argv[10]) : 4;
    int max_n_override = (argc >= 12) ? std::stoi(argv[11]) : 288;

    auto actions = load_actions(actions_path);
    auto baseline = load_baseline(baseline_path);
    auto all_templates = build_templates(mode);
    std::vector<TemplateConfig> templates;
    for (const auto& t : all_templates) {
        if (w_filter == 0 || t.target_w == w_filter) templates.push_back(t);
    }

    // Build list of valid (action_idx, template_idx) tasks with 48 <= n <= max_n_override
    struct Task { int act_idx; int tmpl_idx; int n; };
    std::vector<Task> tasks;
    for (size_t ai = 0; ai < actions.size(); ++ai) {
        const auto& a = actions[ai];
        for (size_t ti = 0; ti < templates.size(); ++ti) {
            const auto& tmpl = templates[ti];
            int n = tmpl.mult * a.m;
            if (n < 48 || n > max_n_override) continue;
            if (tmpl.require_nonabelian_R && a.is_abelian_R) continue;
            // Check enough L / R elements for weights
            int max_wA = 0, max_wB = 0;
            for (const auto& row : tmpl.wA) for (int v : row) max_wA = std::max(max_wA, v);
            for (const auto& row : tmpl.wB) for (int v : row) max_wB = std::max(max_wB, v);
            if (a.num_L < max_wA + 1 || a.num_R < max_wB + 1) continue;
            // Skip if 2BGA and both L and R abelian (already exhaustively covered by BB/GB papers!)
            if (tmpl.id == 0 && a.is_abelian_L && a.is_abelian_R) continue;
            tasks.push_back({(int)ai, (int)ti, n});
        }
    }

    std::cerr << "[qldpc_search] Loaded " << actions.size() << " actions, "
              << templates.size() << " templates -> " << tasks.size()
              << " valid (action, template) tasks. Running " << max_seconds
              << "s on " << num_threads << " threads (mode=" << mode
              << ", w_filter=" << w_filter << ").\n";
    if (tasks.empty()) { std::cerr << "No valid tasks!\n"; return 1; }

    std::atomic<uint64_t> total_tested{0};
    std::atomic<uint64_t> total_k_pass{0};
    std::atomic<uint64_t> total_hits{0};
    std::mutex hit_mtx;
    // Deduplicate best hit per (w, n, k) -> best d_ub
    std::map<std::tuple<int, int, int>, int> best_found;
    std::ofstream log_out(out_dir + "/hits_" + mode + "_w" + std::to_string(w_filter) + ".jsonl", std::ios::app);

    auto t_start = std::chrono::steady_clock::now();

    auto worker = [&](int tid) {
        std::mt19937_64 rng(base_seed + 0x9E3779B97F4A7C15ULL * (uint64_t)(tid + 1));
        std::vector<Bits> HX, HZ;

        while (true) {
            double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
            if (elapsed >= max_seconds) break;

            const auto& task = tasks[rng() % tasks.size()];
            const auto& act = actions[task.act_idx];
            const auto& tmpl = templates[task.tmpl_idx];

            LPCodeSpec spec;
            spec.rA = tmpl.rA; spec.cA = tmpl.cA;
            spec.rB = tmpl.rB; spec.cB = tmpl.cB;
            spec.A.assign(spec.rA, std::vector<std::vector<int>>(spec.cA));
            spec.B.assign(spec.rB, std::vector<std::vector<int>>(spec.cB));

            int min_cyc_target = (task.n >= 140) ? 8 : 6;
            for (int i = 0; i < spec.rA; ++i) {
                for (int j = 0; j < spec.cA; ++j) {
                    int w = tmpl.wA[i][j];
                    bool inc0 = (i == 0 && j == 0) || (spec.rA == 1 && spec.cA == 2);
                    if (w == 0) spec.A[i][j] = {};
                    else if (w == 2 && (tmpl.id == 1 || (rng() & 1)))
                        spec.A[i][j] = sample_high_cycle_pair(act.num_L, act.L_min_cycle, min_cyc_target, rng);
                    else
                        spec.A[i][j] = sample_distinct(act.num_L, w, inc0, rng);
                }
            }
            for (int i = 0; i < spec.rB; ++i) {
                for (int j = 0; j < spec.cB; ++j) {
                    int w = tmpl.wB[i][j];
                    bool inc0 = (i == 0 && j == 0) || (spec.rB == 2 && spec.cB == 1);
                    if (w == 0) spec.B[i][j] = {};
                    else if (w == 2 && (tmpl.id == 1 || tmpl.id == 6 || (rng() & 1)))
                        spec.B[i][j] = sample_high_cycle_pair(act.num_R, act.R_min_cycle, min_cyc_target, rng);
                    else
                        spec.B[i][j] = sample_distinct(act.num_R, w, inc0, rng);
                }
            }

            int n = 0, max_w = 0;
            if (!build_lp_matrices(act, spec, HX, HZ, n, max_w)) continue;
            if (max_w > tmpl.target_w) continue;
            total_tested.fetch_add(1, std::memory_order_relaxed);

            int nw = (n + 63) / 64;
            // Exact GF(2) ranks
            auto rrX = gf2_rref(HX, n, nw);
            auto rrZ = gf2_rref(HZ, n, nw);
            int k = n - (int)rrX.pivs.size() - (int)rrZ.pivs.size();
            if (k < min_k_override) continue;
            // Skip tiny k for large n
            if (n >= 120 && k < 6) continue;
            total_k_pass.fetch_add(1, std::memory_order_relaxed);

            // Compute exact Pareto thresholds against 2026 baseline!
            int d_req_exact = required_distance(baseline, max_w, n, k, true);
            int d_req_all = required_distance(baseline, max_w, n, k, false);
            // Only pursue codes that beat or extend the exact frontier (and pass min_d_override)!
            int d_gate = std::max(d_req_exact, min_d_override);
            if (d_gate > n / 2) continue;

            // Quick connectedness check (rejects direct sums!)
            if (!is_tanner_connected(HX, HZ, n)) continue;

            // Stage 2a: Ultra-fast killer (20 rounds, no pairs) on BOTH X and Z
            int dx1 = fast_dist_ub(HX, HZ, rrX, rrZ, n, nw, k, d_gate, 20, false, rng);
            if (dx1 < d_gate) continue;
            int dz1 = fast_dist_ub(HZ, HX, rrZ, rrX, n, nw, k, d_gate, 20, false, rng);
            if (dz1 < d_gate) continue;

            // Stage 2b: Medium killer (150 rounds + pairs)
            int dx2 = fast_dist_ub(HX, HZ, rrX, rrZ, n, nw, k, d_gate, 150, true, rng);
            int dx = std::min(dx1, dx2);
            if (dx < d_gate) continue;
            int dz2 = fast_dist_ub(HZ, HX, rrZ, rrX, n, nw, k, d_gate, 150, true, rng);
            int dz = std::min(dz1, dz2);
            if (dz < d_gate) continue;

            // Stage 2c: Deep killer (600 rounds + pairs) before logging candidate!
            int dx3 = fast_dist_ub(HX, HZ, rrX, rrZ, n, nw, k, d_gate, 600, true, rng);
            dx = std::min(dx, dx3);
            if (dx < d_gate) continue;
            int dz3 = fast_dist_ub(HZ, HX, rrZ, rrX, n, nw, k, d_gate, 600, true, rng);
            dz = std::min(dz, dz3);
            if (dz < d_gate) continue;

            int d_ub = std::min(dx, dz);
            // Verify H_X H_Z^T == 0 strictly before saving!
            bool comm_ok = true;
            for (const auto& rx : HX) {
                for (const auto& rz : HZ) {
                    if (rx.dot(rz, nw)) { comm_ok = false; break; }
                }
                if (!comm_ok) break;
            }
            if (!comm_ok) continue;

            bool beats_all = (d_ub >= d_req_all);
            double Q = (double)k * (double)d_ub * (double)d_ub / (double)n;

            std::lock_guard<std::mutex> lk(hit_mtx);
            auto key = std::make_tuple(max_w, n, k);
            if (best_found.count(key) && best_found[key] >= d_ub) continue;
            best_found[key] = d_ub;
            uint64_t hid = total_hits.fetch_add(1) + 1;

            std::string mat_file = out_dir + "/cand_" + mode + "_s" + std::to_string(base_seed)
                                 + "_w" + std::to_string(max_w)
                                 + "_n" + std::to_string(n) + "_k" + std::to_string(k)
                                 + "_dub" + std::to_string(d_ub) + "_" + std::to_string(hid) + ".txt";
            save_candidate_matrix(mat_file, HX, HZ, n);

            std::string spec_str = spec_to_string(spec);
            std::ostringstream line;
            line << "{\"id\":" << hid
                 << ",\"w\":" << max_w
                 << ",\"n\":" << n
                 << ",\"k\":" << k
                 << ",\"d_ub\":" << d_ub
                 << ",\"dx_ub\":" << dx
                 << ",\"dz_ub\":" << dz
                 << ",\"d_req_exact\":" << d_req_exact
                 << ",\"d_req_all\":" << d_req_all
                 << ",\"beats_all_published\":" << (beats_all ? "true" : "false")
                 << ",\"Q_ub\":" << std::fixed << std::setprecision(3) << Q
                 << ",\"template\":\"" << tmpl.label << "\""
                 << ",\"action\":\"" << act.name << "\""
                 << ",\"group\":\"" << act.group_name << "\""
                 << ",\"subgroup\":\"" << act.subgroup_name << "\""
                 << ",\"spec\":\"" << spec_str << "\""
                 << ",\"matrix_file\":\"" << mat_file << "\"}";
            log_out << line.str() << "\n" << std::flush;
            std::cout << (beats_all ? "[PARETO-ALL!!] " : "[PARETO-EXACT] ")
                      << "w=" << max_w << " [[" << n << "," << k << ",<=" << d_ub << "]]"
                      << " (dx<=" << dx << ",dz<=" << dz << ", req_ex=" << d_req_exact
                      << ", req_all=" << d_req_all << ") Q<=" << std::fixed << std::setprecision(2) << Q
                      << " " << tmpl.label << " " << act.name << "\n" << std::flush;
        }
    };

    std::vector<std::thread> threads;
    for (int t = 0; t < num_threads; ++t) threads.emplace_back(worker, t);
    for (auto& th : threads) th.join();

    double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - t_start).count();
    std::cerr << "[qldpc_search] DONE in " << std::fixed << std::setprecision(1) << elapsed
              << "s: tested=" << total_tested.load()
              << " (" << (uint64_t)(total_tested.load() / std::max(elapsed, 0.001)) << " codes/s)"
              << ", k>=4=" << total_k_pass.load()
              << ", Pareto candidates saved=" << total_hits.load() << "\n";
    return 0;
}
