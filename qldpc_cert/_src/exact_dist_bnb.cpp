// Exact independent CSS minimum distance certifier via parallel
// unsatisfied-check branch-and-bound with forced unit propagation,
// disjoint-check & max-degree lower bounds, and exact witness verification.
//
// Zero external dependencies (C++20 stdlib only). Completely independent of
// HiGHS MILP so every certified code has dual, independent exact proofs.
//
// Usage:
//   ./exact_dist_bnb <matrix_file.txt | certificate.json> [threads]
//   ./exact_dist_bnb --json <certificate.json> [threads]
//
// Supported input formats:
//   1. Certificate JSON: contains parity_check_matrices.{n, H_X_rows, H_Z_rows}
//      (or CSS schema {n, checks: {X, Z}}).
//   2. Plain-text sparse matrix file:
//        n m_x m_z
//        <m_x lines, each: weight c_0 c_1 ...>
//        <m_z lines, each: weight c_0 c_1 ...>
//
// Output: JSON summary on stdout with exact k, d_X, d_Z, d, witnesses, nodes, time.

#include <algorithm>
#include <atomic>
#include <cassert>
#include <cctype>
#include <chrono>
#include <cstdint>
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
#include <variant>
#include <vector>

static constexpr int MAX_WORDS = 12; // supports n <= 768
static constexpr int MAX_N = MAX_WORDS * 64;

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
    inline bool any(int nw) const {
        for (int i = 0; i < nw; ++i) if (w[i]) return true;
        return false;
    }
};

struct RrefResult {
    std::vector<Bits> rows;
    std::vector<int> pivs;
};

static RrefResult gf2_rref(std::vector<Bits> mat, int n, int nw) {
    int m = (int)mat.size();
    std::vector<int> pivs;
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

static std::vector<Bits> gf2_nullspace(const std::vector<Bits>& mat, int n, int nw) {
    auto rr = gf2_rref(mat, n, nw);
    std::vector<uint8_t> is_piv(n, 0);
    for (int p : rr.pivs) is_piv[p] = 1;
    std::vector<Bits> basis;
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

// Compute canonical logical bases (LX, LZ) and reduce each row modulo stabilizers using
// randomized information-set sweeps to find sparse logical representatives!
static void compute_sparse_logicals(
    const std::vector<Bits>& HX,
    const std::vector<Bits>& HZ,
    int n, int nw,
    int& k_out,
    std::vector<Bits>& LX_out,
    std::vector<Bits>& LZ_out,
    int& ub_x_out, Bits& wit_x_out,
    int& ub_z_out, Bits& wit_z_out
) {
    auto rrX = gf2_rref(HX, n, nw);
    auto rrZ = gf2_rref(HZ, n, nw);
    int rankX = (int)rrX.pivs.size();
    int rankZ = (int)rrZ.pivs.size();
    k_out = n - rankX - rankZ;
    if (k_out <= 0) return;

    auto extract_quotient = [&](const std::vector<Bits>& ker, const RrefResult& stab_rr) {
        std::vector<Bits> cur_rows = stab_rr.rows;
        std::vector<int> cur_pivs = stab_rr.pivs;
        std::vector<Bits> out;
        for (const auto& v : ker) {
            Bits w = v;
            for (size_t i = 0; i < cur_pivs.size(); ++i) {
                if (w.get(cur_pivs[i])) w.xor_with(cur_rows[i], nw);
            }
            int fb = w.first_bit(nw);
            if (fb >= 0) {
                out.push_back(v);
                cur_rows.push_back(w);
                cur_pivs.push_back(fb);
                if ((int)out.size() == k_out) break;
            }
        }
        return out;
    };

    auto kerZ = gf2_nullspace(HZ, n, nw);
    auto kerX = gf2_nullspace(HX, n, nw);
    auto LX = extract_quotient(kerZ, rrX);
    auto LZ = extract_quotient(kerX, rrZ);

    // Symplectic Gram-Schmidt: make LX * LZ^T = I_k (dynamic word width for any k <= n)
    int k = k_out;
    int nw_aug = (2 * k + 63) / 64;
    std::vector<std::vector<uint64_t>> aug(k, std::vector<uint64_t>(nw_aug, 0));
    auto aug_set = [&](int row, int col) { aug[row][col >> 6] |= (1ULL << (col & 63)); };
    auto aug_get = [&](int row, int col) -> bool { return ((aug[row][col >> 6] >> (col & 63)) & 1ULL) != 0; };
    for (int i = 0; i < k; ++i) {
        for (int j = 0; j < k; ++j) {
            if (LX[i].dot(LZ[j], nw)) aug_set(i, j);
        }
        aug_set(i, k + i);
    }
    int rr = 0;
    for (int c = 0; c < k && rr < k; ++c) {
        int piv = -1;
        for (int i = rr; i < k; ++i) {
            if (aug_get(i, c)) { piv = i; break; }
        }
        assert(piv != -1);
        if (piv != rr) std::swap(aug[rr], aug[piv]);
        for (int i = 0; i < k; ++i) {
            if (i != rr && aug_get(i, c)) {
                for (int w = 0; w < nw_aug; ++w) aug[i][w] ^= aug[rr][w];
            }
        }
        ++rr;
    }
    assert(rr == k);
    std::vector<Bits> LZ_new(k);
    for (int i = 0; i < k; ++i) {
        for (int j = 0; j < k; ++j) {
            if (aug_get(j, k + i)) LZ_new[i].xor_with(LZ[j], nw);
        }
    }
    LZ = std::move(LZ_new);

    // Randomized information-set sparsification + upper-bound discovery
    auto sparsify_side = [&](const std::vector<Bits>& H_stab,
                             const std::vector<Bits>& L_same,
                             const std::vector<Bits>& L_dual,
                             std::vector<Bits>& sparse_basis_out,
                             int& best_ub, Bits& best_wit) {
        // Pool of low-weight nontrivial logicals found across random column permutations
        std::vector<Bits> pool = L_same;
        best_ub = n + 1;
        for (const auto& v : pool) {
            int wt = v.popcount(nw);
            if (wt < best_ub) { best_ub = wt; best_wit = v; }
        }
        std::vector<Bits> base;
        base.reserve(H_stab.size() + L_same.size());
        for (const auto& r : H_stab) base.push_back(r);
        for (const auto& r : L_same) base.push_back(r);
        // RREF base first to remove redundant rows
        auto base_rr = gf2_rref(base, n, nw);
        std::vector<Bits> G = base_rr.rows; // basis of ker(H_dual)
        int dim = (int)G.size();

        std::mt19937_64 rng(0xC0DE123456789ULL);
        std::vector<int> perm(n);
        std::iota(perm.begin(), perm.end(), 0);

        int n_rounds = 400;
        for (int rd = 0; rd < n_rounds; ++rd) {
            std::shuffle(perm.begin(), perm.end(), rng);
            std::vector<Bits> M = G;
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
                if (wt <= best_ub + 4) {
                    bool nontriv = false;
                    for (int l = 0; l < k; ++l) {
                        if (M[i].dot(L_dual[l], nw)) { nontriv = true; break; }
                    }
                    if (nontriv) {
                        if (wt < best_ub) { best_ub = wt; best_wit = M[i]; }
                        pool.push_back(M[i]);
                    }
                }
            }
            // Pairwise XOR of lightest 24 rows
            std::vector<int> idx(r);
            std::iota(idx.begin(), idx.end(), 0);
            int top = std::min(r, 24);
            std::partial_sort(idx.begin(), idx.begin() + top, idx.end(),
                              [&](int a, int b) { return M[a].popcount(nw) < M[b].popcount(nw); });
            for (int a = 0; a < top; ++a) {
                for (int b = a + 1; b < top; ++b) {
                    Bits x = M[idx[a]];
                    x.xor_with(M[idx[b]], nw);
                    int wt = x.popcount(nw);
                    if (wt <= best_ub + 2) {
                        bool nontriv = false;
                        for (int l = 0; l < k; ++l) {
                            if (x.dot(L_dual[l], nw)) { nontriv = true; break; }
                        }
                        if (nontriv) {
                            if (wt < best_ub) { best_ub = wt; best_wit = x; }
                            pool.push_back(x);
                        }
                    }
                }
            }
        }
        // Greedily pick k linearly independent (mod H_stab) lightest vectors from pool!
        std::sort(pool.begin(), pool.end(), [&](const Bits& a, const Bits& b) {
            return a.popcount(nw) < b.popcount(nw);
        });
        auto stab_rr = gf2_rref(H_stab, n, nw);
        std::vector<Bits> cur_rows = stab_rr.rows;
        std::vector<int> cur_pivs = stab_rr.pivs;
        sparse_basis_out.clear();
        for (const auto& v : pool) {
            Bits w = v;
            for (size_t i = 0; i < cur_pivs.size(); ++i) {
                if (w.get(cur_pivs[i])) w.xor_with(cur_rows[i], nw);
            }
            int fb = w.first_bit(nw);
            if (fb >= 0) {
                sparse_basis_out.push_back(v);
                cur_rows.push_back(w);
                cur_pivs.push_back(fb);
                if ((int)sparse_basis_out.size() == k) break;
            }
        }
        assert((int)sparse_basis_out.size() == k);
    };

    sparsify_side(HX, LX, LZ, LX_out, ub_x_out, wit_x_out);
    sparsify_side(HZ, LZ, LX, LZ_out, ub_z_out, wit_z_out);
}

// =========================================================================
// Exact Branch-and-Bound solver for a single coset:
// Does there exist v in {0,1}^n with:
//   H v = 0 (mod 2), <log_row, v> = 1 (mod 2), and |v| <= max_w?
// If yes, returns true and stores witness in `found_wit` with weight `found_w`.
// If no, returns false -> MATHEMATICALLY PROVES min weight >= max_w + 1!
// =========================================================================
struct CosetSolver {
    int n, m; // m = number of checks INCLUDING the logical row at index m-1
    int nw;
    std::vector<std::vector<int>> check_vars; // size m
    std::vector<std::vector<int>> var_checks; // size n
    std::vector<Bits> check_bits; // bitmask of vars in check c (for disjoint packing)

    // State during search
    // assign[v]: -1 = free, 0 = fixed 0, 1 = fixed 1
    std::vector<int8_t> assign;
    std::vector<uint8_t> parity;    // current parity of check c (0 or 1; target is 0 for c<m-1, 1 for c==m-1)
    std::vector<int> free_cnt;      // number of free vars in check c
    std::vector<int> trail;         // assigned vars for O(1) undo
    std::vector<int> unsat_buf;     // reusable scratch buffer for unsatisfied checks (size m)
    int cur_wt = 0;
    int budget = 0;
    uint64_t nodes = 0;
    bool found = false;
    Bits best_vec;
    int best_wt = 1e9;
    std::atomic<bool>* global_stop = nullptr;

    void init(int n_, const std::vector<Bits>& H_checks, const Bits& log_row, int nw_) {
        n = n_;
        nw = nw_;
        m = (int)H_checks.size() + 1;
        check_vars.assign(m, {});
        var_checks.assign(n, {});
        check_bits.assign(m, Bits{});
        for (int c = 0; c < (int)H_checks.size(); ++c) {
            check_bits[c] = H_checks[c];
            for (int v = 0; v < n; ++v) {
                if (H_checks[c].get(v)) {
                    check_vars[c].push_back(v);
                    var_checks[v].push_back(c);
                }
            }
        }
        int lc = m - 1;
        check_bits[lc] = log_row;
        for (int v = 0; v < n; ++v) {
            if (log_row.get(v)) {
                check_vars[lc].push_back(v);
                var_checks[v].push_back(lc);
            }
        }
        assign.assign(n, -1);
        parity.assign(m, 0);
        parity[lc] = 1; // target parity 1 -> currently unsatisfied (parity != 0)
        free_cnt.resize(m);
        for (int c = 0; c < m; ++c) free_cnt[c] = (int)check_vars[c].size();
        trail.reserve(n);
        unsat_buf.resize(m);
    }

    inline bool set_var(int v, int8_t val, std::vector<int>& prop_queue) {
        if (assign[v] != -1) return assign[v] == val;
        if (val == 1 && cur_wt + 1 > budget) return false;
        assign[v] = val;
        trail.push_back(v);
        if (val == 1) ++cur_wt;
        bool ok = true;
        for (int c : var_checks[v]) {
            --free_cnt[c];
            if (val == 1) parity[c] ^= 1;
            int fc = free_cnt[c];
            if (fc == 0) {
                if (parity[c] != 0) ok = false;
            } else if (fc == 1) {
                prop_queue.push_back(c);
            }
        }
        return ok;
    }

    inline void undo_to(size_t mark) {
        while (trail.size() > mark) {
            int v = trail.back();
            trail.pop_back();
            int8_t val = assign[v];
            assign[v] = -1;
            if (val == 1) --cur_wt;
            for (int c : var_checks[v]) {
                ++free_cnt[c];
                if (val == 1) parity[c] ^= 1;
            }
        }
    }

    bool propagate(std::vector<int>& q) {
        size_t head = 0;
        while (head < q.size()) {
            int c = q[head++];
            if (free_cnt[c] == 0) {
                if (parity[c] != 0) return false;
                continue;
            }
            if (free_cnt[c] == 1) {
                // Find the unique free variable
                int fv = -1;
                for (int v : check_vars[c]) {
                    if (assign[v] == -1) { fv = v; break; }
                }
                if (fv == -1) return false;
                int8_t forced = parity[c]; // if parity==1, must set 1 to clear; if 0, must set 0!
                if (!set_var(fv, forced, q)) return false;
            }
        }
        return true;
    }

    // Admissible exact lower bound on additional 1-bits required!
    int lower_bound_and_pick_check(int& best_check) {
        int rem = budget - cur_wt;
        best_check = -1;
        int min_fc = 1e9;
        int unsat_cnt = 0;

        // Collect unsatisfied checks (excluding logical check from disjoint bound? No, logical check IS a valid unsatisfied check too!)
        // Wait: all checks with parity[c] == 1 need at least one free var set to 1!
        // Compute:
        // (1) greedy disjoint packing of unsatisfied checks (ordered by smallest free_cnt)
        // (2) exact ratio ceil(|U| / max_deg_into_U)
        int* unsat = unsat_buf.data();
        for (int c = 0; c < m; ++c) {
            if (parity[c] == 1) {
                int fc = free_cnt[c];
                if (fc == 0) return rem + 1;
                if (fc < min_fc) { min_fc = fc; best_check = c; }
                unsat[unsat_cnt++] = c;
            }
        }
        if (unsat_cnt == 0) return 0; // ALL checks satisfied!

        // Sort small unsat list by free_cnt ascending (insertion sort - fast!)
        for (int i = 1; i < unsat_cnt; ++i) {
            int key = unsat[i];
            int kfc = free_cnt[key];
            int j = i - 1;
            while (j >= 0 && free_cnt[unsat[j]] > kfc) {
                unsat[j + 1] = unsat[j];
                --j;
            }
            unsat[j + 1] = key;
        }

        // Bound A: greedy disjoint packing on FREE variables of unsatisfied checks
        Bits used;
        int disjoint_lb = 0;
        // Also compute max free-var degree into U
        uint16_t deg[MAX_N];
        std::memset(deg, 0, static_cast<size_t>(n) * sizeof(uint16_t));
        int max_d = 0;
        for (int i = 0; i < unsat_cnt; ++i) {
            int c = unsat[i];
            bool clash = false;
            for (int v : check_vars[c]) {
                if (assign[v] == -1) {
                    int d = ++deg[v];
                    if (d > max_d) max_d = d;
                    if (!clash && used.get(v)) clash = true;
                }
            }
            if (!clash) {
                ++disjoint_lb;
                for (int v : check_vars[c]) {
                    if (assign[v] == -1) used.set(v);
                }
                if (disjoint_lb > rem) return disjoint_lb;
            }
        }
        if (max_d == 0) return rem + 1;
        int ratio_lb = (unsat_cnt + max_d - 1) / max_d;
        return std::max(disjoint_lb, ratio_lb);
    }

    void dfs() {
        ++nodes;
        if (found) return;
        if (global_stop && global_stop->load(std::memory_order_relaxed)) return;

        int c_pick = -1;
        int lb = lower_bound_and_pick_check(c_pick);
        if (cur_wt + lb > budget) return;

        if (c_pick == -1) {
            // ALL checks satisfied (parity[c] == 0 for all c including logical row!)
            // Record exact witness!
            Bits sol;
            for (int v = 0; v < n; ++v) if (assign[v] == 1) sol.set(v);
            if (cur_wt > 0 && cur_wt <= budget) {
                found = true;
                best_wt = cur_wt;
                best_vec = sol;
            }
            return;
        }

        // Order free variables of c_pick by number of currently unsatisfied checks they hit (descending!)
        // Fast stack path for check degree <= 64 with dynamic vector fallback for arbitrary row weight.
        int stack_fvars[64];
        int stack_fscore[64];
        std::vector<int> heap_fvars;
        std::vector<int> heap_fscore;
        const size_t cdeg = check_vars[c_pick].size();
        int* fvars = stack_fvars;
        int* fscore = stack_fscore;
        if (cdeg > 64) {
            heap_fvars.resize(cdeg);
            heap_fscore.resize(cdeg);
            fvars = heap_fvars.data();
            fscore = heap_fscore.data();
        }
        int nf = 0;
        for (int v : check_vars[c_pick]) {
            if (assign[v] == -1) {
                int sc = 0;
                for (int c2 : var_checks[v]) if (parity[c2] == 1) ++sc;
                fvars[nf] = v;
                fscore[nf] = sc;
                ++nf;
            }
        }
        for (int i = 1; i < nf; ++i) {
            int kv = fvars[i], ks = fscore[i], j = i - 1;
            while (j >= 0 && fscore[j] < ks) {
                fvars[j + 1] = fvars[j];
                fscore[j + 1] = fscore[j];
                --j;
            }
            fvars[j + 1] = kv;
            fscore[j + 1] = ks;
        }

        // Partition search space of c_pick:
        // Branch i sets fvars[0..i-1] = 0 and fvars[i] = 1!
        // Because c_pick is UNSATISFIED (parity == 1), AT LEAST ONE of fvars[0..nf-1] MUST be 1,
        // so these nf branches are mutually exclusive and 100% exhaustive!
        size_t base_mark = trail.size();
        std::vector<int> q;
        q.reserve(32);
        for (int i = 0; i < nf; ++i) {
            if (found) break;
            if (global_stop && global_stop->load(std::memory_order_relaxed)) break;
            size_t branch_mark = trail.size();
            q.clear();
            if (set_var(fvars[i], 1, q) && propagate(q)) {
                dfs();
            }
            undo_to(branch_mark);
            if (found) break;
            // Now permanently fix fvars[i] = 0 for remaining branches i+1..nf-1
            q.clear();
            if (!set_var(fvars[i], 0, q) || !propagate(q)) {
                break;
            }
        }
        undo_to(base_mark);
    }
};

// Parallel exact check over a single logical coset at exact budget W:
// Splits on the first variable of the logical row `log_row` (at most |log_row| root tasks)
// so all cores work in parallel with zero lock contention!
static bool prove_coset_no_weight_le(
    int n, int nw,
    const std::vector<Bits>& H_checks,
    const Bits& log_row,
    int max_w,
    int num_threads,
    Bits& witness_out,
    int& witness_wt_out,
    uint64_t& total_nodes_out
) {
    // Support of log_row
    std::vector<int> lsupp;
    for (int v = 0; v < n; ++v) if (log_row.get(v)) lsupp.push_back(v);
    int L = (int)lsupp.size();

    std::atomic<int> next_idx{0};
    std::atomic<bool> stop_flag{false};
    std::atomic<uint64_t> nodes_acc{0};
    std::mutex res_mtx;
    bool any_found = false;
    int best_w = max_w + 1;
    Bits best_v;

    auto worker = [&]() {
        CosetSolver solver;
        solver.init(n, H_checks, log_row, nw);
        solver.budget = max_w;
        solver.global_stop = &stop_flag;
        std::vector<int> q;
        while (true) {
            if (stop_flag.load(std::memory_order_relaxed)) break;
            int idx = next_idx.fetch_add(1);
            if (idx >= L) break;
            // Exact partition: lsupp[0..idx-1] = 0, lsupp[idx] = 1
            size_t mark = solver.trail.size();
            solver.found = false;
            q.clear();
            bool ok = true;
            for (int j = 0; j < idx; ++j) {
                if (!solver.set_var(lsupp[j], 0, q)) { ok = false; break; }
            }
            if (ok && !solver.set_var(lsupp[idx], 1, q)) ok = false;
            if (ok && solver.propagate(q)) {
                solver.dfs();
            }
            if (solver.found) {
                std::lock_guard<std::mutex> lk(res_mtx);
                if (solver.best_wt < best_w) {
                    any_found = true;
                    best_w = solver.best_wt;
                    best_v = solver.best_vec;
                    stop_flag.store(true, std::memory_order_relaxed);
                }
            }
            solver.undo_to(mark);
        }
        nodes_acc.fetch_add(solver.nodes, std::memory_order_relaxed);
    };

    int nt = std::min(num_threads, std::max(1, L));
    std::vector<std::thread> threads;
    for (int t = 0; t < nt; ++t) threads.emplace_back(worker);
    for (auto& th : threads) th.join();

    total_nodes_out += nodes_acc.load();
    if (any_found) {
        witness_out = best_v;
        witness_wt_out = best_w;
        return false; // found weight <= max_w!
    }
    return true; // PROVEN NO weight <= max_w exists!
}

static void print_vec_json(const Bits& b, int n) {
    std::cout << "[";
    bool first = true;
    for (int i = 0; i < n; ++i) {
        if (b.get(i)) {
            if (!first) std::cout << ",";
            std::cout << i;
            first = false;
        }
    }
    std::cout << "]";
}

// Minimal strict RFC 8259 JSON parser (C++20 stdlib only) for certificate input.
struct JsonVal {
    using Array = std::vector<JsonVal>;
    using Object = std::map<std::string, JsonVal>;
    std::variant<std::nullptr_t, bool, int64_t, double, std::string, Array, Object> v = nullptr;

    bool is_int() const { return std::holds_alternative<int64_t>(v); }
    bool is_array() const { return std::holds_alternative<Array>(v); }
    bool is_object() const { return std::holds_alternative<Object>(v); }
    int64_t as_int() const { return std::get<int64_t>(v); }
    const Array& as_array() const { return std::get<Array>(v); }
    const Object& as_object() const { return std::get<Object>(v); }
};

struct JsonParser {
    const std::string& s;
    size_t pos = 0;
    std::string err;

    void skip_ws() {
        while (pos < s.size() && (s[pos] == ' ' || s[pos] == '\t' || s[pos] == '\n' || s[pos] == '\r')) ++pos;
    }

    bool fail(const std::string& msg) {
        if (err.empty()) err = msg + " at byte " + std::to_string(pos);
        return false;
    }

    bool parse_string(std::string& out) {
        if (pos >= s.size() || s[pos] != '"') return fail("Expected '\"'");
        ++pos;
        out.clear();
        while (pos < s.size()) {
            char ch = s[pos++];
            if (ch == '"') return true;
            if ((unsigned char)ch < 0x20) return fail("Unescaped control char in JSON string");
            if (ch == '\\') {
                if (pos >= s.size()) return fail("Unterminated escape in JSON string");
                char esc = s[pos++];
                switch (esc) {
                    case '"': out.push_back('"'); break;
                    case '\\': out.push_back('\\'); break;
                    case '/': out.push_back('/'); break;
                    case 'b': out.push_back('\b'); break;
                    case 'f': out.push_back('\f'); break;
                    case 'n': out.push_back('\n'); break;
                    case 'r': out.push_back('\r'); break;
                    case 't': out.push_back('\t'); break;
                    case 'u': {
                        if (pos + 4 > s.size()) return fail("Incomplete \\u escape");
                        for (int i = 0; i < 4; ++i) {
                            if (!std::isxdigit((unsigned char)s[pos + i])) return fail("Invalid hex in \\u escape");
                        }
                        out.push_back('?');
                        pos += 4;
                        break;
                    }
                    default: return fail("Invalid escape sequence");
                }
            } else {
                out.push_back(ch);
            }
        }
        return fail("Unterminated JSON string");
    }

    bool parse_number(JsonVal& out) {
        size_t start = pos;
        if (pos < s.size() && s[pos] == '-') ++pos;
        if (pos >= s.size() || !std::isdigit((unsigned char)s[pos])) return fail("Invalid JSON number");
        if (s[pos] == '0') {
            ++pos;
        } else {
            while (pos < s.size() && std::isdigit((unsigned char)s[pos])) ++pos;
        }
        bool is_float = false;
        if (pos < s.size() && s[pos] == '.') {
            is_float = true;
            ++pos;
            if (pos >= s.size() || !std::isdigit((unsigned char)s[pos])) return fail("Invalid fraction in JSON number");
            while (pos < s.size() && std::isdigit((unsigned char)s[pos])) ++pos;
        }
        if (pos < s.size() && (s[pos] == 'e' || s[pos] == 'E')) {
            is_float = true;
            ++pos;
            if (pos < s.size() && (s[pos] == '+' || s[pos] == '-')) ++pos;
            if (pos >= s.size() || !std::isdigit((unsigned char)s[pos])) return fail("Invalid exponent in JSON number");
            while (pos < s.size() && std::isdigit((unsigned char)s[pos])) ++pos;
        }
        std::string tok = s.substr(start, pos - start);
        try {
            if (!is_float) {
                size_t idx = 0;
                int64_t val = std::stoll(tok, &idx, 10);
                if (idx == tok.size()) { out.v = val; return true; }
            }
            size_t idx = 0;
            double dval = std::stod(tok, &idx);
            if (idx != tok.size()) return fail("Malformed number token");
            out.v = dval;
            return true;
        } catch (...) {
            return fail("Out-of-range JSON number");
        }
    }

    bool parse_value(JsonVal& out, int depth = 0) {
        if (depth > 64) return fail("JSON nesting depth exceeded");
        skip_ws();
        if (pos >= s.size()) return fail("Unexpected end of JSON input");
        char ch = s[pos];
        if (ch == '"') {
            std::string str;
            if (!parse_string(str)) return false;
            out.v = std::move(str);
            return true;
        }
        if (ch == '{') {
            ++pos;
            JsonVal::Object obj;
            skip_ws();
            if (pos < s.size() && s[pos] == '}') { ++pos; out.v = std::move(obj); return true; }
            while (true) {
                skip_ws();
                std::string key;
                if (!parse_string(key)) return false;
                skip_ws();
                if (pos >= s.size() || s[pos] != ':') return fail("Expected ':' in JSON object");
                ++pos;
                JsonVal val;
                if (!parse_value(val, depth + 1)) return false;
                obj[std::move(key)] = std::move(val);
                skip_ws();
                if (pos >= s.size()) return fail("Unterminated JSON object");
                if (s[pos] == '}') { ++pos; out.v = std::move(obj); return true; }
                if (s[pos] != ',') return fail("Expected ',' or '}' in JSON object");
                ++pos;
            }
        }
        if (ch == '[') {
            ++pos;
            JsonVal::Array arr;
            skip_ws();
            if (pos < s.size() && s[pos] == ']') { ++pos; out.v = std::move(arr); return true; }
            while (true) {
                JsonVal elem;
                if (!parse_value(elem, depth + 1)) return false;
                arr.push_back(std::move(elem));
                skip_ws();
                if (pos >= s.size()) return fail("Unterminated JSON array");
                if (s[pos] == ']') { ++pos; out.v = std::move(arr); return true; }
                if (s[pos] != ',') return fail("Expected ',' or ']' in JSON array");
                ++pos;
            }
        }
        if (ch == 't' && s.compare(pos, 4, "true") == 0) { pos += 4; out.v = true; return true; }
        if (ch == 'f' && s.compare(pos, 5, "false") == 0) { pos += 5; out.v = false; return true; }
        if (ch == 'n' && s.compare(pos, 4, "null") == 0) { pos += 4; out.v = nullptr; return true; }
        if (ch == '-' || std::isdigit((unsigned char)ch)) return parse_number(out);
        return fail("Unexpected token in JSON");
    }

    bool parse_root(JsonVal& out) {
        if (!parse_value(out, 0)) return false;
        skip_ws();
        if (pos != s.size()) return fail("Trailing characters after JSON document");
        return true;
    }
};

static bool extract_sparse_rows_json(const JsonVal& arr_val, int n, const char* field_name,
                                     std::vector<Bits>& out_rows, std::string& err) {
    if (!arr_val.is_array()) {
        err = std::string("JSON field '") + field_name + "' must be an array of integer index lists";
        return false;
    }
    const auto& rows = arr_val.as_array();
    if (rows.empty()) {
        err = std::string("JSON field '") + field_name + "' must be non-empty";
        return false;
    }
    out_rows.assign(rows.size(), Bits{});
    for (size_t i = 0; i < rows.size(); ++i) {
        if (!rows[i].is_array()) {
            err = std::string("Row ") + std::to_string(i) + " of '" + field_name + "' is not an array";
            return false;
        }
        const auto& supp = rows[i].as_array();
        if (supp.empty()) {
            err = std::string("Row ") + std::to_string(i) + " of '" + field_name + "' has zero weight";
            return false;
        }
        for (const auto& elem : supp) {
            if (!elem.is_int()) {
                err = std::string("Non-integer column index in '") + field_name + "' row " + std::to_string(i);
                return false;
            }
            int64_t c = elem.as_int();
            if (c < 0 || c >= n) {
                err = std::string("Column index ") + std::to_string(c) + " out of range [0, " + std::to_string(n) + ") in '" + field_name + "'";
                return false;
            }
            out_rows[i].flip((int)c);
        }
    }
    return true;
}

static bool load_json_input(const std::string& content, int& n_out,
                            std::vector<Bits>& HX, std::vector<Bits>& HZ, std::string& err) {
    JsonParser parser{content, 0, ""};
    JsonVal root;
    if (!parser.parse_root(root)) {
        err = "Invalid JSON: " + parser.err;
        return false;
    }
    if (!root.is_object()) {
        err = "JSON root must be an object";
        return false;
    }
    const auto& robj = root.as_object();
    const JsonVal* hx_val = nullptr;
    const JsonVal* hz_val = nullptr;
    int64_t n_val = -1;

    auto it_pcm = robj.find("parity_check_matrices");
    if (it_pcm != robj.end()) {
        if (!it_pcm->second.is_object()) {
            err = "JSON field 'parity_check_matrices' must be an object";
            return false;
        }
        const auto& pcm = it_pcm->second.as_object();
        auto it_n = pcm.find("n");
        auto it_hx = pcm.find("H_X_rows");
        auto it_hz = pcm.find("H_Z_rows");
        if (it_n == pcm.end() || !it_n->second.is_int() || it_hx == pcm.end() || it_hz == pcm.end()) {
            err = "JSON 'parity_check_matrices' must contain integer 'n', array 'H_X_rows', and array 'H_Z_rows'";
            return false;
        }
        n_val = it_n->second.as_int();
        hx_val = &it_hx->second;
        hz_val = &it_hz->second;
        if (auto it_mx = pcm.find("m_X"); it_mx != pcm.end()) {
            if (!it_mx->second.is_int() || !hx_val->is_array() || (size_t)it_mx->second.as_int() != hx_val->as_array().size()) {
                err = "JSON 'parity_check_matrices.m_X' does not match H_X_rows length";
                return false;
            }
        }
        if (auto it_mz = pcm.find("m_Z"); it_mz != pcm.end()) {
            if (!it_mz->second.is_int() || !hz_val->is_array() || (size_t)it_mz->second.as_int() != hz_val->as_array().size()) {
                err = "JSON 'parity_check_matrices.m_Z' does not match H_Z_rows length";
                return false;
            }
        }
    } else if (auto it_chk = robj.find("checks"); it_chk != robj.end() && it_chk->second.is_object()) {
        auto it_n = robj.find("n");
        const auto& chk = it_chk->second.as_object();
        auto it_x = chk.find("X");
        auto it_z = chk.find("Z");
        if (it_n == robj.end() || !it_n->second.is_int() || it_x == chk.end() || it_z == chk.end()) {
            err = "JSON CSS format requires integer 'n' and 'checks.X' / 'checks.Z' arrays";
            return false;
        }
        n_val = it_n->second.as_int();
        hx_val = &it_x->second;
        hz_val = &it_z->second;
    } else {
        err = "JSON must contain 'parity_check_matrices.{n,H_X_rows,H_Z_rows}' (certificate schema) or '{n,checks:{X,Z}}'";
        return false;
    }

    if (n_val <= 0 || n_val > MAX_WORDS * 64) {
        err = "Invalid block length n=" + std::to_string(n_val) + " (must satisfy 1 <= n <= " + std::to_string(MAX_WORDS * 64) + ")";
        return false;
    }
    n_out = (int)n_val;
    if (!extract_sparse_rows_json(*hx_val, n_out, "H_X_rows", HX, err)) return false;
    if (!extract_sparse_rows_json(*hz_val, n_out, "H_Z_rows", HZ, err)) return false;
    return true;
}

static bool load_text_input(const std::string& content, int& n_out,
                            std::vector<Bits>& HX, std::vector<Bits>& HZ, std::string& err) {
    std::istringstream fin(content);
    int n = 0, mx = 0, mz = 0;
    if (!(fin >> n >> mx >> mz)) {
        err = "Malformed sparse text header: expected three integers 'n m_x m_z'";
        return false;
    }
    if (n <= 0 || n > MAX_WORDS * 64) {
        err = "Invalid block length n=" + std::to_string(n) + " (must satisfy 1 <= n <= " + std::to_string(MAX_WORDS * 64) + ")";
        return false;
    }
    if (mx <= 0 || mz <= 0 || mx > 4096 || mz > 4096) {
        err = "Invalid check counts m_x=" + std::to_string(mx) + ", m_z=" + std::to_string(mz);
        return false;
    }
    HX.assign(mx, Bits{});
    HZ.assign(mz, Bits{});
    auto read_block = [&](std::vector<Bits>& H, const char* label) -> bool {
        for (size_t i = 0; i < H.size(); ++i) {
            int w = 0;
            if (!(fin >> w) || w <= 0 || w > n) {
                err = std::string("Invalid or missing weight in ") + label + " row " + std::to_string(i);
                return false;
            }
            for (int j = 0; j < w; ++j) {
                int c = -1;
                if (!(fin >> c) || c < 0 || c >= n) {
                    err = std::string("Invalid or out-of-range column index in ") + label + " row " + std::to_string(i);
                    return false;
                }
                H[i].flip(c);
            }
        }
        return true;
    };
    if (!read_block(HX, "H_X")) return false;
    if (!read_block(HZ, "H_Z")) return false;
    std::string extra;
    if (fin >> extra) {
        err = "Unexpected trailing token '" + extra + "' after matrix rows";
        return false;
    }
    n_out = n;
    return true;
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " [--json] <matrix_file.txt | certificate.json> [threads]\n";
        return 1;
    }
    bool force_json = false;
    int arg_idx = 1;
    if (std::string(argv[arg_idx]) == "--json") {
        force_json = true;
        ++arg_idx;
        if (arg_idx >= argc) {
            std::cerr << "ERROR: --json requires a certificate JSON file path\n";
            return 1;
        }
    }
    std::string filepath = argv[arg_idx++];
    int num_threads = (int)std::thread::hardware_concurrency();
    if (arg_idx < argc) {
        try {
            size_t parsed = 0;
            std::string tstr = argv[arg_idx++];
            num_threads = std::stoi(tstr, &parsed);
            if (parsed != tstr.size() || num_threads < 1) {
                std::cerr << "ERROR: Invalid thread count '" << tstr << "' (must be a positive integer)\n";
                return 1;
            }
        } catch (...) {
            std::cerr << "ERROR: Invalid thread count argument\n";
            return 1;
        }
    }
    if (arg_idx < argc) {
        std::cerr << "ERROR: Unexpected extra argument '" << argv[arg_idx] << "'\n";
        return 1;
    }
    if (num_threads < 1) num_threads = 1;

    std::ifstream fin(filepath, std::ios::binary);
    if (!fin) {
        std::cerr << "ERROR: Cannot open input file: " << filepath << "\n";
        return 1;
    }
    std::ostringstream ss;
    ss << fin.rdbuf();
    std::string content = ss.str();
    if (content.empty()) {
        std::cerr << "ERROR: Input file is empty: " << filepath << "\n";
        return 1;
    }

    // Detect JSON via --json flag, .json suffix, or leading '{'
    size_t first_non_ws = content.find_first_not_of(" \t\r\n");
    if (first_non_ws == std::string::npos) {
        std::cerr << "ERROR: Input file contains only whitespace: " << filepath << "\n";
        return 1;
    }
    bool ends_json = filepath.size() >= 5 && filepath.compare(filepath.size() - 5, 5, ".json") == 0;
    bool is_json = force_json || ends_json || content[first_non_ws] == '{';

    int n = 0;
    std::vector<Bits> HX, HZ;
    std::string parse_err;
    bool loaded = is_json
        ? load_json_input(content, n, HX, HZ, parse_err)
        : load_text_input(content, n, HX, HZ, parse_err);
    if (!loaded) {
        std::cerr << "ERROR: Failed to parse " << (is_json ? "JSON" : "sparse text")
                  << " input '" << filepath << "': " << parse_err << "\n";
        return 1;
    }

    int mx = (int)HX.size();
    int mz = (int)HZ.size();
    int nw = (n + 63) / 64;

    // Verify commutativity H_X H_Z^T == 0 mod 2
    for (int i = 0; i < mx; ++i) {
        for (int j = 0; j < mz; ++j) {
            if (HX[i].dot(HZ[j], nw)) {
                std::cerr << "ERROR: H_X H_Z^T != 0 at (" << i << "," << j << ")\n";
                return 2;
            }
        }
    }

    auto t0 = std::chrono::steady_clock::now();
    int k = 0, ub_x = 0, ub_z = 0;
    std::vector<Bits> LX, LZ;
    Bits wit_x, wit_z;
    compute_sparse_logicals(HX, HZ, n, nw, k, LX, LZ, ub_x, wit_x, ub_z, wit_z);
    if (k <= 0) {
        std::cerr << "ERROR: Input CSS matrices encode k=0 logical qubits (no nontrivial code distance)\n";
        return 2;
    }

    auto certify_side = [&](const std::vector<Bits>& H_check,
                            const std::vector<Bits>& L_anti,
                            int& cur_d, Bits& cur_wit, uint64_t& nodes_out) {
        // Order logicals by ascending weight
        std::vector<int> ord(k);
        std::iota(ord.begin(), ord.end(), 0);
        std::sort(ord.begin(), ord.end(), [&](int a, int b) {
            return L_anti[a].popcount(nw) < L_anti[b].popcount(nw);
        });
        // Iteratively try to prove NO logical of weight <= cur_d - 1 exists across ALL k cosets.
        // If a lighter witness is discovered, tighten cur_d and re-check remaining cosets!
        // Note: any previously proven coset had no weight <= old_d - 1, hence certainly no weight <= new_d - 1!
        for (int idx = 0; idx < k; ++idx) {
            int r = ord[idx];
            while (cur_d > 1) {
                Bits found_v;
                int found_w = cur_d;
                bool proven = prove_coset_no_weight_le(
                    n, nw, H_check, L_anti[r], cur_d - 1, num_threads,
                    found_v, found_w, nodes_out
                );
                if (proven) break;
                // Strictly lighter logical found! Verify exactness and shrink cur_d
                for (const auto& h : H_check) assert(!h.dot(found_v, nw));
                assert(L_anti[r].dot(found_v, nw));
                cur_d = found_w;
                cur_wit = found_v;
            }
        }
    };

    uint64_t nodes_x = 0, nodes_z = 0;
    int d_x = ub_x, d_z = ub_z;
    certify_side(HZ, LZ, d_x, wit_x, nodes_x);
    certify_side(HX, LX, d_z, wit_z, nodes_z);

    double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();

    std::cout << "{\n";
    std::cout << "  \"n\": " << n << ",\n";
    std::cout << "  \"k\": " << k << ",\n";
    std::cout << "  \"d_X\": " << d_x << ",\n";
    std::cout << "  \"d_Z\": " << d_z << ",\n";
    std::cout << "  \"d\": " << std::min(d_x, d_z) << ",\n";
    std::cout << "  \"exact_proven\": true,\n";
    std::cout << "  \"witness_X\": "; print_vec_json(wit_x, n); std::cout << ",\n";
    std::cout << "  \"witness_Z\": "; print_vec_json(wit_z, n); std::cout << ",\n";
    std::cout << "  \"nodes_X\": " << nodes_x << ",\n";
    std::cout << "  \"nodes_Z\": " << nodes_z << ",\n";
    std::cout << "  \"elapsed_sec\": " << std::fixed << std::setprecision(4) << elapsed << ",\n";
    std::cout << "  \"solver\": \"C++20 Exact Branch-and-Bound (unit-prop + disjoint/degree bounds)\"\n";
    std::cout << "}\n";
    return 0;
}
