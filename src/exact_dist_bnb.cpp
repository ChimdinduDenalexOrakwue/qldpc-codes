// Exact independent CSS minimum distance certifier via parallel
// unsatisfied-check branch-and-bound with forced unit propagation,
// disjoint-check & max-degree lower bounds, and exact witness verification.
//
// Zero external dependencies (C++20 stdlib only). Completely independent of
// HiGHS MILP so every certified code has dual, independent exact proofs.
//
// Usage:
//   ./exact_dist_bnb <input_matrix_file> [threads] [max_target_d]
//
// Input format (plain text):
//   n m_x m_z
//   <m_x lines, each: weight c_0 c_1 ...>
//   <m_z lines, each: weight c_0 c_1 ...>
//
// Output: JSON summary on stdout with exact k, d_X, d_Z, d, witnesses, nodes, time.

#include <algorithm>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <mutex>
#include <numeric>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

static constexpr int MAX_WORDS = 6; // supports n <= 384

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

    // Symplectic Gram-Schmidt: make LX * LZ^T = I_k
    int k = k_out;
    std::vector<Bits> aug(k);
    int nw_aug = (2 * k + 63) / 64;
    for (int i = 0; i < k; ++i) {
        for (int j = 0; j < k; ++j) {
            if (LX[i].dot(LZ[j], nw)) aug[i].set(j);
        }
        aug[i].set(k + i);
    }
    auto rrM = gf2_rref(aug, 2 * k, nw_aug);
    assert((int)rrM.pivs.size() == k && rrM.pivs.back() < k);
    std::vector<Bits> LZ_new(k);
    for (int i = 0; i < k; ++i) {
        for (int j = 0; j < k; ++j) {
            if (rrM.rows[j].get(k + i)) LZ_new[i].xor_with(LZ[j], nw);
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
        int unsat[512];
        for (int c = 0; c < m; ++c) {
            if (parity[c] == 1) {
                int fc = free_cnt[c];
                if (fc == 0) return rem + 1;
                if (fc < min_fc) { min_fc = fc; best_check = c; }
                if (unsat_cnt < 512) unsat[unsat_cnt++] = c;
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
        uint16_t deg[384] = {0};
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

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <matrix_file> [threads]\n";
        return 1;
    }
    std::ifstream fin(argv[1]);
    if (!fin) { std::cerr << "Cannot open " << argv[1] << "\n"; return 1; }
    int num_threads = (argc >= 3) ? std::stoi(argv[2]) : (int)std::thread::hardware_concurrency();
    if (num_threads < 1) num_threads = 1;

    int n, mx, mz;
    fin >> n >> mx >> mz;
    assert(n <= MAX_WORDS * 64);
    int nw = (n + 63) / 64;

    std::vector<Bits> HX(mx), HZ(mz);
    for (int i = 0; i < mx; ++i) {
        int w; fin >> w;
        for (int j = 0; j < w; ++j) { int c; fin >> c; HX[i].set(c); }
    }
    for (int i = 0; i < mz; ++i) {
        int w; fin >> w;
        for (int j = 0; j < w; ++j) { int c; fin >> c; HZ[i].set(c); }
    }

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
