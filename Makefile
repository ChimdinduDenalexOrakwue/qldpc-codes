CXX ?= c++
PYTHON ?= python3
CXXFLAGS ?= -std=c++20 -O3 -march=native -pthread -Wall -Wextra -Wno-unused-function -ffile-prefix-map=$(CURDIR)=.

BINARIES := src/exact_dist_bnb src/qldpc_search src/bposd_bench

.PHONY: all clean test verify verify-all verify-fast verify-iso

all: $(BINARIES)

src/exact_dist_bnb: src/exact_dist_bnb.cpp
	$(CXX) $(CXXFLAGS) $< -o $@

src/qldpc_search: src/qldpc_search.cpp
	$(CXX) $(CXXFLAGS) $< -o $@

src/bposd_bench: src/bposd_bench.cpp
	$(CXX) $(CXXFLAGS) $< -o $@

test: all
	$(PYTHON) -m pytest -v tests/test_qldpc.py

verify: all
	$(PYTHON) verify_qldpc_certificates.py --workers 4

verify-all: verify

verify-fast: all
	$(PYTHON) verify_qldpc_certificates.py --skip-milp --workers 4

verify-iso:
	$(PYTHON) src/tanner_isomorphism.py

clean:
	rm -f $(BINARIES)
	rm -rf src/__pycache__ tests/__pycache__ .pytest_cache __pycache__
