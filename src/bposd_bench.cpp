// Fast Multi-Threaded C++20 Code-Capacity BP-OSD Decoder & Monte Carlo Benchmark.
//
// Evaluates binary CSS quantum LDPC codes under independent X/Z depolarizing
// channel noise (bit-flip error rate p_eff = 2p/3 for depolarizing p, or raw
// independent X/Z channel rate p_x = p_z = p as specified by --channel).
//
// Decoder:
//   1. Normalized Min-Sum Belief Propagation (alpha = 0.625, max_iter = 50,
//      parallel flooding schedule with early syndrome-match termination).
//   2. OSD-0 + OSD-CS (Order-2 Combination Sweep, lambda = 40) post-processing
//      whenever BP fails to match the syndrome:
//        - Sort columns by posterior LLR reliability (least reliable first),
//        - Gauss-Jordan eliminate H over GF(2) into information set I + redundant R,
//        - OSD-0 sets redundant bits to 0 and solves e_I = H_I^{-1} s,
//        - OSD-CS2 sweeps all 1-bit flips and pairs of flips among the first
//          lambda redundant bits, keeping the minimum-LLR-cost valid solution!
//
// Usage:
//   ./bposd_bench <matrix_file> <shots_per_p> <threads> <channel:depol|bitflip> <p1> [p2 ...]
//
// Output: JSON report with block LER, per-logical LER p_L = 1-(1-LER)^(1/k),
// Wilson 95% CI, BP convergence rate, and runtime.

#include <algorithm>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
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
    inline bool dot(const Bits& o, int nw) const {
        uint64_t acc = 0;
        for (int i = 0; i < nw; ++i) acc ^= (w[i] & o.w[i]);
        return (__builtin_parityll(acc) != 0);
    }
    inline int first_bit(int nw) const {
        for (int i = 0; i < nw; ++i)
            if (w[i]) return (i << 6) + __builtin_ctzll(w[i]);
        return -1;
    }
};

struct RrefRes {
    std::vector<Bits> rows;
    std::vector<int> pivs;
};

static RrefRes gf2_rref(std::vector<Bits> mat, int n, int nw) {
    int m = (int)mat.size();
    std::vector<int> pivs;
    int r = 0;
    for (int c = 0; c < n && r < m; ++c) {
        int piv = -1;
        for (int i = r; i < m; ++i) if (mat[i].get(c)) { piv = i; break; }
        if (piv == -1) continue;
        if (piv != r) std::swap(mat[r], mat[piv]);
        for (int i = 0; i < m; ++i)
            if (i != r && mat[i].get(c)) mat[i].xor_with(mat[r], nw);
        pivs.push_back(c);
        ++r;
    }
    mat.resize(r);
    return {std::move(mat), std::move(pivs)};
}

static std::vector<Bits> gf2_nullspace(const RrefRes& rr, int n) {
    std::vector<uint8_t> is_piv(n, 0);
    for (int p : rr.pivs) is_piv[p] = 1;
    std::vector<Bits> basis;
    for (int fc = 0; fc < n; ++fc) {
        if (is_piv[fc]) continue;
        Bits v;
        v.set(fc);
        for (size_t i = 0; i < rr.pivs.size(); ++i)
            if (rr.rows[i].get(fc)) v.set(rr.pivs[i]);
        basis.push_back(v);
    }
    return basis;
}

struct SideCode {
    int n, m, nw;
    std::vector<Bits> H;
    std::vector<std::vector<int>> check_vars;
    std::vector<std::vector<int>> var_checks;
    std::vector<Bits> L_dual; // k logical operators anticommuting with errors on this side
};

// Normalized Min-Sum BP + OSD-CS2 decoder for a single side (e.g. X errors checked by H_Z)
struct BposdDecoder {
    const SideCode& code;
    int max_iter = 50;
    double alpha = 0.625;
    int osd_lambda = 40;

    // Pre-allocated BP buffers
    std::vector<std::vector<double>> c2v; // [m][deg_c]
    std::vector<std::vector<double>> v2c; // [m][deg_c]
    std::vector<std::vector<int>> var_pos_in_check; // parallel to var_checks
    std::vector<double> post_llr;
    std::vector<uint8_t> hard;

    // Pre-allocated OSD buffers
    std::vector<int> col_order;
    std::vector<Bits> mat;
    std::vector<uint8_t> rhs;

    explicit BposdDecoder(const SideCode& sc) : code(sc) {
        int m = sc.m, n = sc.n;
        c2v.resize(m);
        v2c.resize(m);
        for (int c = 0; c < m; ++c) {
            c2v[c].assign(sc.check_vars[c].size(), 0.0);
            v2c[c].assign(sc.check_vars[c].size(), 0.0);
        }
        var_pos_in_check.resize(n);
        for (int v = 0; v < n; ++v) {
            for (int c : sc.var_checks[v]) {
                int pos = (int)(std::find(sc.check_vars[c].begin(), sc.check_vars[c].end(), v)
                                - sc.check_vars[c].begin());
                var_pos_in_check[v].push_back(pos);
            }
        }
        post_llr.resize(n);
        hard.resize(n);
        col_order.resize(n);
        mat.resize(m);
        rhs.resize(m);
    }

    // Returns true if BP converged without needing OSD
    bool decode(const std::vector<uint8_t>& synd, double channel_llr, Bits& est_out) {
        int n = code.n, m = code.m, nw = code.nw;

        // Trivial zero syndrome -> zero error!
        bool any_s = false;
        for (int c = 0; c < m; ++c) if (synd[c]) { any_s = true; break; }
        if (!any_s) {
            est_out = Bits{};
            return true;
        }

        // Initialize v2c = channel_llr
        for (int c = 0; c < m; ++c) {
            std::fill(c2v[c].begin(), c2v[c].end(), 0.0);
            std::fill(v2c[c].begin(), v2c[c].end(), channel_llr);
        }

        for (int it = 0; it < max_iter; ++it) {
            // Check-to-variable (Normalized Min-Sum)
            for (int c = 0; c < m; ++c) {
                int deg = (int)code.check_vars[c].size();
                int total_sign = synd[c] ? -1 : 1;
                double min1 = 1e30, min2 = 1e30;
                int min1_idx = -1;
                for (int k = 0; k < deg; ++k) {
                    double val = v2c[c][k];
                    if (val < 0.0) total_sign = -total_sign;
                    double a = std::fabs(val);
                    if (a < min1) { min2 = min1; min1 = a; min1_idx = k; }
                    else if (a < min2) { min2 = a; }
                }
                for (int k = 0; k < deg; ++k) {
                    int s = (v2c[c][k] < 0.0) ? -total_sign : total_sign;
                    double mag = (k == min1_idx) ? min2 : min1;
                    c2v[c][k] = s * alpha * mag;
                }
            }

            // Variable-to-check + hard decision
            for (int v = 0; v < n; ++v) {
                double sum = channel_llr;
                const auto& vcs = code.var_checks[v];
                const auto& pos = var_pos_in_check[v];
                for (size_t j = 0; j < vcs.size(); ++j) sum += c2v[vcs[j]][pos[j]];
                post_llr[v] = sum;
                hard[v] = (sum < 0.0) ? 1 : 0;
                for (size_t j = 0; j < vcs.size(); ++j) {
                    double msg = sum - c2v[vcs[j]][pos[j]];
                    if (msg > 30.0) msg = 30.0;
                    else if (msg < -30.0) msg = -30.0;
                    v2c[vcs[j]][pos[j]] = msg;
                }
            }

            // Check syndrome match
            bool ok = true;
            for (int c = 0; c < m; ++c) {
                uint8_t p = 0;
                for (int v : code.check_vars[c]) p ^= hard[v];
                if (p != synd[c]) { ok = false; break; }
            }
            if (ok) {
                est_out = Bits{};
                for (int v = 0; v < n; ++v) if (hard[v]) est_out.set(v);
                return true;
            }
        }

        // OSD-0 + OSD-CS2 post-processing!
        // Sort columns by ascending posterior LLR (most likely error = smallest/most negative LLR FIRST -> pivot set!)
        std::iota(col_order.begin(), col_order.end(), 0);
        std::sort(col_order.begin(), col_order.end(), [&](int a, int b) {
            return post_llr[a] < post_llr[b];
        });

        // Copy H and rhs
        for (int c = 0; c < m; ++c) {
            mat[c] = code.H[c];
            rhs[c] = synd[c];
        }

        // Gauss-Jordan elimination in col_order
        std::vector<int> piv_cols;
        std::vector<int> piv_rows;
        std::vector<int> red_cols;
        piv_cols.reserve(m);
        piv_rows.reserve(m);
        red_cols.reserve(n);

        int r = 0;
        for (int ci = 0; ci < n; ++ci) {
            int col = col_order[ci];
            int piv = -1;
            for (int i = r; i < m; ++i) {
                if (mat[i].get(col)) { piv = i; break; }
            }
            if (piv == -1) {
                red_cols.push_back(col);
                continue;
            }
            if (piv != r) {
                std::swap(mat[r], mat[piv]);
                std::swap(rhs[r], rhs[piv]);
            }
            for (int i = 0; i < m; ++i) {
                if (i != r && mat[i].get(col)) {
                    mat[i].xor_with(mat[r], nw);
                    rhs[i] ^= rhs[r];
                }
            }
            piv_cols.push_back(col);
            piv_rows.push_back(r);
            ++r;
        }
        int rank = r;

        // Cost function: soft LLR cost of error vector e = sum_{v: e_v=1} post_llr[v] (lower is more likely!)
        // Wait: P(e) proportional to prod (p_v / (1-p_v))^{e_v} = exp(-sum_{e_v=1} LLR_v) -> MINIMIZE sum_{e_v=1} LLR_v!
        auto eval_osd = [&](int flip1, int flip2, double& cost_out, Bits& e_out) {
            double cost = 0.0;
            e_out = Bits{};
            if (flip1 >= 0) {
                int c1 = red_cols[flip1];
                e_out.set(c1);
                cost += post_llr[c1];
            }
            if (flip2 >= 0) {
                int c2 = red_cols[flip2];
                e_out.set(c2);
                cost += post_llr[c2];
            }
            int c1 = (flip1 >= 0) ? red_cols[flip1] : -1;
            int c2 = (flip2 >= 0) ? red_cols[flip2] : -1;
            for (int i = 0; i < rank; ++i) {
                uint8_t val = rhs[i];
                if (c1 >= 0 && mat[i].get(c1)) val ^= 1;
                if (c2 >= 0 && mat[i].get(c2)) val ^= 1;
                if (val) {
                    int pc = piv_cols[i];
                    e_out.set(pc);
                    cost += post_llr[pc];
                }
            }
            cost_out = cost;
        };

        double best_cost = 1e30;
        Bits best_e, cur_e;
        double cur_cost;

        // OSD-0
        eval_osd(-1, -1, best_cost, best_e);

        // OSD-CS order 1 + order 2 over first osd_lambda redundant columns
        int L = std::min((int)red_cols.size(), osd_lambda);
        for (int a = 0; a < L; ++a) {
            eval_osd(a, -1, cur_cost, cur_e);
            if (cur_cost < best_cost) { best_cost = cur_cost; best_e = cur_e; }
        }
        int L2 = std::min(L, 25);
        for (int a = 0; a < L2; ++a) {
            for (int b = a + 1; b < L2; ++b) {
                eval_osd(a, b, cur_cost, cur_e);
                if (cur_cost < best_cost) { best_cost = cur_cost; best_e = cur_e; }
            }
        }
        est_out = best_e;
        return false;
    }
};

int main(int argc, char** argv) {
    if (argc < 6) {
        std::cerr << "Usage: " << argv[0] << " <matrix_file> <shots> <threads> <depol|bitflip> <p1> [p2 ...]\n";
        return 1;
    }
    std::ifstream fin(argv[1]);
    if (!fin) { std::cerr << "Cannot open " << argv[1] << "\n"; return 1; }
    uint64_t total_shots = std::stoull(argv[2]);
    int num_threads = std::stoi(argv[3]);
    std::string channel = argv[4];
    std::vector<double> ps;
    for (int i = 5; i < argc; ++i) ps.push_back(std::stod(argv[i]));

    int n, mx, mz;
    fin >> n >> mx >> mz;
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

    auto rrX = gf2_rref(HX, n, nw);
    auto rrZ = gf2_rref(HZ, n, nw);
    int k = n - (int)rrX.pivs.size() - (int)rrZ.pivs.size();

    auto extract_quot = [&](const std::vector<Bits>& ker, const RrefRes& rr_stab) {
        std::vector<Bits> cr = rr_stab.rows;
        std::vector<int> cp = rr_stab.pivs;
        std::vector<Bits> out;
        for (const auto& v : ker) {
            Bits w = v;
            for (size_t i = 0; i < cp.size(); ++i) if (w.get(cp[i])) w.xor_with(cr[i], nw);
            int fb = w.first_bit(nw);
            if (fb >= 0) {
                out.push_back(v);
                cr.push_back(w);
                cp.push_back(fb);
                if ((int)out.size() == k) break;
            }
        }
        return out;
    };
    auto LX = extract_quot(gf2_nullspace(rrZ, n), rrX);
    auto LZ = extract_quot(gf2_nullspace(rrX, n), rrZ);

    auto make_side = [&](const std::vector<Bits>& H, const std::vector<Bits>& L_dual) {
        SideCode sc;
        sc.n = n; sc.m = (int)H.size(); sc.nw = nw; sc.H = H; sc.L_dual = L_dual;
        sc.check_vars.resize(sc.m);
        sc.var_checks.resize(n);
        for (int c = 0; c < sc.m; ++c) {
            for (int v = 0; v < n; ++v) {
                if (H[c].get(v)) { sc.check_vars[c].push_back(v); sc.var_checks[v].push_back(c); }
            }
        }
        return sc;
    };

    // X errors are detected by H_Z and cause logical failure iff residual anticommutes with L_Z
    // Z errors are detected by H_X and cause logical failure iff residual anticommutes with L_X
    SideCode side_X = make_side(HZ, LZ);
    SideCode side_Z = make_side(HX, LX);

    std::cout << "{\n  \"n\": " << n << ", \"k\": " << k << ", \"channel\": \"" << channel
              << "\", \"shots_per_p\": " << total_shots << ",\n  \"points\": [\n";

    for (size_t pi = 0; pi < ps.size(); ++pi) {
        double p = ps[pi];
        double p_bit = (channel == "depol") ? (2.0 * p / 3.0) : p;
        double ch_llr = std::log((1.0 - p_bit) / std::max(p_bit, 1e-12));

        std::atomic<uint64_t> block_fails{0};
        std::atomic<uint64_t> x_fails{0};
        std::atomic<uint64_t> z_fails{0};
        std::atomic<uint64_t> bp_conv{0};

        auto t0 = std::chrono::steady_clock::now();
        auto worker = [&](int tid) {
            uint64_t my_shots = total_shots / num_threads + (tid < (int)(total_shots % num_threads) ? 1 : 0);
            std::mt19937_64 rng(0xB05D1234ULL + 1000003ULL * pi + 7919ULL * tid);
            std::uniform_real_distribution<double> uni(0.0, 1.0);
            BposdDecoder decX(side_X), decZ(side_Z);
            std::vector<uint8_t> syndZ(side_X.m), syndX(side_Z.m);

            uint64_t bf = 0, xf = 0, zf = 0, bc = 0;
            for (uint64_t s = 0; s < my_shots; ++s) {
                Bits errX{}, errZ{};
                if (channel == "depol") {
                    for (int q = 0; q < n; ++q) {
                        double u = uni(rng);
                        if (u < p) {
                            double t = u / p;
                            if (t < 1.0 / 3.0) errX.set(q);
                            else if (t < 2.0 / 3.0) errZ.set(q);
                            else { errX.set(q); errZ.set(q); } // Y = XZ
                        }
                    }
                } else {
                    for (int q = 0; q < n; ++q) {
                        if (uni(rng) < p) errX.set(q);
                        if (uni(rng) < p) errZ.set(q);
                    }
                }
                for (int c = 0; c < side_X.m; ++c) syndZ[c] = side_X.H[c].dot(errX, nw) ? 1 : 0;
                for (int c = 0; c < side_Z.m; ++c) syndX[c] = side_Z.H[c].dot(errZ, nw) ? 1 : 0;

                Bits estX{}, estZ{};
                bool cx = decX.decode(syndZ, ch_llr, estX);
                bool cz = decZ.decode(syndX, ch_llr, estZ);
                if (cx && cz) ++bc;

                Bits resX = errX; resX.xor_with(estX, nw);
                Bits resZ = errZ; resZ.xor_with(estZ, nw);

                bool failX = false, failZ = false;
                for (int l = 0; l < k; ++l) if (resX.dot(side_X.L_dual[l], nw)) { failX = true; break; }
                for (int l = 0; l < k; ++l) if (resZ.dot(side_Z.L_dual[l], nw)) { failZ = true; break; }
                if (failX) ++xf;
                if (failZ) ++zf;
                if (failX || failZ) ++bf;
            }
            block_fails.fetch_add(bf);
            x_fails.fetch_add(xf);
            z_fails.fetch_add(zf);
            bp_conv.fetch_add(bc);
        };

        std::vector<std::thread> ths;
        for (int t = 0; t < num_threads; ++t) ths.emplace_back(worker, t);
        for (auto& th : ths) th.join();

        double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        double ler = (double)block_fails.load() / (double)total_shots;
        double per_q = (ler < 1.0) ? (1.0 - std::pow(1.0 - ler, 1.0 / (double)k)) : 1.0;
        // Wilson 95% CI on block LER
        double z = 1.96, N = (double)total_shots;
        double denom = 1.0 + z * z / N;
        double center = (ler + z * z / (2.0 * N)) / denom;
        double half = z * std::sqrt((ler * (1.0 - ler) + z * z / (4.0 * N)) / N) / denom;
        double ci_lo = std::max(0.0, center - half);
        double ci_hi = std::min(1.0, center + half);

        std::cout << "    {\"p\": " << std::setprecision(6) << p
                  << ", \"block_fails\": " << block_fails.load()
                  << ", \"x_fails\": " << x_fails.load()
                  << ", \"z_fails\": " << z_fails.load()
                  << ", \"block_ler\": " << std::scientific << std::setprecision(5) << ler
                  << ", \"block_ler_ci95\": [" << ci_lo << ", " << ci_hi << "]"
                  << ", \"per_logical_ler\": " << per_q
                  << ", \"bp_conv_rate\": " << std::fixed << std::setprecision(4) << ((double)bp_conv.load() / N)
                  << ", \"elapsed_sec\": " << std::setprecision(3) << dt << "}"
                  << (pi + 1 < ps.size() ? "," : "") << "\n";
    }
    std::cout << "  ]\n}\n";
    return 0;
}
