import { useEffect, useMemo, useState } from 'react';
import {
  type CertifiedCode,
  computeLocalTannerNeighborhood,
  formatFamilyLabel,
  formatFamilyTooltip,
  formatParams,
  verifyCssOrthogonality,
} from '../engine/qldpc.ts';
import { DownloadIcon } from './Icons.tsx';
import { InfoTooltip } from './InfoTooltip.tsx';

interface TannerInspectorProps {
  code: CertifiedCode;
}

export function TannerInspector({ code }: TannerInspectorProps) {
  const [focusQubit, setFocusQubit] = useState(0);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    setFocusQubit(0);
  }, [code.code_id]);

  // Live client-side GF(2) CSS orthogonality check: H_X · H_Z^T = 0 (mod 2)
  const cssCheck = useMemo(
    () => verifyCssOrthogonality(code.H_X_rows, code.H_Z_rows),
    [code.H_X_rows, code.H_Z_rows],
  );

  // Authentic local bipartite Tanner neighborhood around focusQubit
  const neighborhood = useMemo(
    () => computeLocalTannerNeighborhood(code, focusQubit),
    [code, focusQubit],
  );

  // Shared overlap qubits between H_X[0] and H_Z[0] for spy-plot vertical guides
  const row0Overlap = useMemo(() => {
    const z0 = new Set(code.H_Z_rows[0] ?? []);
    return (code.H_X_rows[0] ?? []).filter((q) => z0.has(q));
  }, [code.H_X_rows, code.H_Z_rows]);

  // Build crisp SVG path strings for H_X and H_Z sparsity spy plots (only 2 SVG paths!)
  const spyGeometry = useMemo(() => {
    const W = 544;
    const padL = 32;
    const padR = 14;
    const plotW = W - padL - padR;
    const hxTop = 26;
    const hxH = 92;
    const gapY = 26;
    const hzTop = hxTop + hxH + gapY;
    const hzH = 92;
    const H = hzTop + hzH + 28;

    const colW = plotW / code.n;
    const cellW = Math.max(1.5, colW * 0.92);
    const hxRowH = hxH / code.m_X;
    const hzRowH = hzH / code.m_Z;
    const cellHxH = Math.max(1.1, hxRowH * 0.95);
    const cellHzH = Math.max(1.1, hzRowH * 0.95);

    const hxParts: string[] = [];
    for (let r = 0; r < code.H_X_rows.length; r++) {
      const y = (hxTop + r * hxRowH).toFixed(1);
      for (const c of code.H_X_rows[r]) {
        const x = (padL + c * colW).toFixed(1);
        hxParts.push(`M${x} ${y}h${cellW.toFixed(1)}v${cellHxH.toFixed(1)}h-${cellW.toFixed(1)}Z`);
      }
    }

    const hzParts: string[] = [];
    for (let r = 0; r < code.H_Z_rows.length; r++) {
      const y = (hzTop + r * hzRowH).toFixed(1);
      for (const c of code.H_Z_rows[r]) {
        const x = (padL + c * colW).toFixed(1);
        hzParts.push(`M${x} ${y}h${cellW.toFixed(1)}v${cellHzH.toFixed(1)}h-${cellW.toFixed(1)}Z`);
      }
    }

    return {
      W,
      H,
      padL,
      plotW,
      hxTop,
      hxH,
      hzTop,
      hzH,
      colW,
      hxPath: hxParts.join(''),
      hzPath: hzParts.join(''),
    };
  }, [code]);

  const handleDownloadCertificate = async () => {
    setDownloading(true);
    const filename = `${code.code_id}.json`;
    try {
      const res = await fetch(`/certificates/${filename}`);
      if (!res.ok) throw new Error('Certificate fetch failed');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      const fallback = new Blob([JSON.stringify(code, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(fallback);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } finally {
      window.setTimeout(() => setDownloading(false), 300);
    }
  };

  // Layout coordinates for the local bipartite Tanner neighborhood SVG
  const renderTannerGraphSvg = () => {
    const W = 532;
    const H = 278;
    const xRowY = 72;
    const qRowY = 150;
    const zRowY = 226;

    const distributeRange = (count: number, xStart: number, xEnd: number) => {
      if (count <= 1) return [(xStart + xEnd) / 2];
      const span = xEnd - xStart;
      return Array.from({ length: count }, (_, i) => xStart + (i / (count - 1)) * span);
    };

    const xCoords = distributeRange(neighborhood.xChecks.length, 128, W - 56);
    const qCoords = distributeRange(neighborhood.displayedQubits.length, 92, W - 34);
    const zCoords = distributeRange(neighborhood.zChecks.length, 128, W - 56);

    const xPosMap = new Map(neighborhood.xChecks.map((id, i) => [id, xCoords[i]]));
    const qPosMap = new Map(neighborhood.displayedQubits.map((q, i) => [q, qCoords[i]]));
    const zPosMap = new Map(neighborhood.zChecks.map((id, i) => [id, zCoords[i]]));

    const pair = neighborhood.primaryPair;

    return (
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        style={{ display: 'block' }}
        role="img"
        aria-label={`Local bipartite Tanner graph around qubit q${neighborhood.focusQubit} showing incident X and Z stabilizer checks and even overlap commutation`}
      >
        <rect x="0.5" y="0.5" width={W - 1} height={H - 1} rx="2" fill="#FAF9F6" stroke="#EAE8E0" />

        {/* Subtle horizontal tier guides */}
        <line x1="74" y1={xRowY} x2={W - 16} y2={xRowY} stroke="#EAE8E0" strokeWidth="1" strokeDasharray="2 3" />
        <line x1="74" y1={qRowY} x2={W - 16} y2={qRowY} stroke="#EAE8E0" strokeWidth="1" strokeDasharray="2 3" />
        <line x1="74" y1={zRowY} x2={W - 16} y2={zRowY} stroke="#EAE8E0" strokeWidth="1" strokeDasharray="2 3" />

        {/* Tier labels (clean left rail x=12..66) */}
        <text x="12" y={xRowY + 3.5} fill="#C84B31" fontSize="9.2" fontWeight="600" fontFamily="IBM Plex Mono, monospace">
          X-CHECKS
        </text>
        <text x="12" y={qRowY + 3.5} fill="#47505E" fontSize="9.2" fontWeight="600" fontFamily="IBM Plex Mono, monospace">
          QUBITS
        </text>
        <text x="12" y={zRowY + 3.5} fill="#2457C5" fontSize="9.2" fontWeight="600" fontFamily="IBM Plex Mono, monospace">
          Z-CHECKS
        </text>

        {/* Commutation callout top-right (dedicated header band y=10..32, clear of xRowY=72) */}
        <rect x={W - 156} y="10" width="144" height="22" rx="2" fill="#EBF6F2" stroke="#CBE3D9" />
        <text
          x={W - 84}
          y="24.5"
          textAnchor="middle"
          fill="#16735B"
          fontSize="10"
          fontWeight="600"
          fontFamily="IBM Plex Mono, monospace"
        >
          |X{pair.xIdx} ∩ Z{pair.zIdx}| = {pair.sharedQubits.length} {pair.even ? '✓' : '✗'}
        </text>

        {/* Edges */}
        {neighborhood.edges.map((edge, idx) => {
          const qx = qPosMap.get(edge.qubit);
          const cx = edge.kind === 'X' ? xPosMap.get(edge.checkIdx) : zPosMap.get(edge.checkIdx);
          if (qx === undefined || cx === undefined) return null;
          const cy = edge.kind === 'X' ? xRowY : zRowY;
          const stroke = edge.kind === 'X' ? '#C84B31' : '#2457C5';
          return (
            <line
              key={`e-${idx}`}
              x1={cx}
              y1={cy}
              x2={qx}
              y2={qRowY}
              stroke={stroke}
              strokeWidth={edge.highlighted ? 1.85 : 1}
              strokeOpacity={edge.highlighted ? 0.92 : 0.28}
            />
          );
        })}

        {/* X-Check Diamonds */}
        {neighborhood.xChecks.map((xi) => {
          const cx = xPosMap.get(xi)!;
          const isPrimary = xi === pair.xIdx;
          return (
            <g key={`x-${xi}`}>
              <polygon
                points={`${cx},${xRowY - 12} ${cx + 12},${xRowY} ${cx},${xRowY + 12} ${cx - 12},${xRowY}`}
                fill={isPrimary ? '#C84B31' : '#FAF0ED'}
                stroke="#C84B31"
                strokeWidth="1.5"
              />
              <text
                x={cx}
                y={xRowY - 17}
                textAnchor="middle"
                fill="#A63923"
                fontSize="10"
                fontWeight="600"
                fontFamily="IBM Plex Mono, monospace"
              >
                X{xi}
              </text>
            </g>
          );
        })}

        {/* Z-Check Squares */}
        {neighborhood.zChecks.map((zj) => {
          const cx = zPosMap.get(zj)!;
          const isPrimary = zj === pair.zIdx;
          return (
            <g key={`z-${zj}`}>
              <rect
                x={cx - 10}
                y={zRowY - 10}
                width="20"
                height="20"
                fill={isPrimary ? '#2457C5' : '#EEF3FC'}
                stroke="#2457C5"
                strokeWidth="1.5"
              />
              <text
                x={cx}
                y={zRowY + 24}
                textAnchor="middle"
                fill="#2457C5"
                fontSize="10"
                fontWeight="600"
                fontFamily="IBM Plex Mono, monospace"
              >
                Z{zj}
              </text>
            </g>
          );
        })}

        {/* Data Qubit Nodes (clickable to re-center neighborhood!) */}
        {neighborhood.displayedQubits.map((q) => {
          const qx = qPosMap.get(q)!;
          const isFocus = q === neighborhood.focusQubit;
          const isSharedPrimary = pair.sharedQubits.includes(q);
          return (
            <g
              key={`q-${q}`}
              role="button"
              tabIndex={0}
              aria-label={`Inspect Tanner neighborhood of data qubit q${q}`}
              onClick={() => setFocusQubit(q)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  setFocusQubit(q);
                }
              }}
              style={{ cursor: 'pointer' }}
            >
              <rect
                x={qx - 20}
                y={qRowY - 12}
                width="40"
                height="24"
                rx="2"
                fill={isFocus ? '#14181F' : isSharedPrimary ? '#FFFFFF' : '#F7F6F2'}
                stroke={isFocus ? '#14181F' : isSharedPrimary ? '#16735B' : '#C7C4B8'}
                strokeWidth={isSharedPrimary ? 1.6 : 1.1}
              />
              <text
                x={qx}
                y={qRowY + 3.5}
                textAnchor="middle"
                fill={isFocus ? '#F7F6F2' : '#14181F'}
                fontSize="9.6"
                fontWeight="600"
                fontFamily="IBM Plex Mono, monospace"
              >
                q{q}
              </text>
            </g>
          );
        })}
      </svg>
    );
  };

  const hx0Text = `[${(code.H_X_rows[0] ?? []).join(', ')}]`;
  const hz0Text = `[${(code.H_Z_rows[0] ?? []).join(', ')}]`;

  return (
    <section id="inspector" className="inspector-section">
      <div className="container">
        <div className="inspector-header-row">
          <div className="workbench-heading-block">
            <h2 className="section-title inspector-title heading-inline-tip">
              <span>Check matrix &amp; graph — {formatParams(code)}</span>
              <InfoTooltip
                ariaLabel="About the Check Matrix and Graph Inspector"
                content="Shows the real sparse X and Z parity-check tables from the certificate JSON. Your browser checks right now that every X check and Z check share an even number of qubits (mod 2)."
              />
            </h2>
            <p className="section-intro">
              Each code uses two sparse binary checklists: X checks detect Z (phase-flip) errors, and Z checks detect X
              (bit-flip) errors. Click any qubit node on the right to inspect its local checks.
            </p>
          </div>

          <button
            type="button"
            className="secondary-btn cert-download-btn"
            onClick={handleDownloadCertificate}
            disabled={downloading}
          >
            <DownloadIcon />
            <span>{downloading ? 'Preparing .json…' : 'Download .json certificate'}</span>
          </button>
        </div>

        <div className="plate inspector-plate">
          {/* Top Metadata Strip */}
          <div className="inspector-meta-strip mono">
            <div className="inspector-meta-item">
              <span>{formatFamilyLabel(code)}</span>{' '}
              <InfoTooltip
                ariaLabel={`Algebraic construction details for ${formatParams(code)}`}
                content={formatFamilyTooltip(code)}
              />
            </div>
            <div className="inspector-meta-item">
              {code.m_X} X-checks · {code.m_Z} Z-checks
            </div>
            <div className="inspector-meta-item">
              Weight {code.max_X_check_weight} / {code.max_Z_check_weight}
            </div>
            <div className="inspector-meta-item">
              Shortest cycle (girth): ({code.girth_X}, {code.girth_Z})
            </div>
            <div className="inspector-meta-item">
              {code.verified_automorphisms_count} symmetries
            </div>
            <div className="inspector-meta-item status-cell">
              <span className="dual-exact-tag">PROVEN EXACT · 2 SOLVERS</span>
            </div>
          </div>

          {/* 2-Column Visual Panels: Sparsity Spy Plot + Local Bipartite Tanner Graph */}
          <div className="inspector-panels-grid">
            {/* Left: Authentic H_X / H_Z Sparsity Plot */}
            <div className="inspector-panel">
              <div className="inspector-panel-head">
                <span className="plate-title-with-tip">
                  <span className="plate-title">
                    Parity-check sparsity (H<sub>X</sub> / H<sub>Z</sub>)
                  </span>
                  <InfoTooltip
                    ariaLabel="About X and Z parity-check grid"
                    content={`Each colored dot is a 1 in the check table (${code.m_X}×${code.n} terracotta for X, ${code.m_Z}×${code.n} cobalt for Z). Every row touches at most ${code.w} qubits. Green dashed lines mark qubits shared by X0 and Z0.`}
                  />
                </span>
                <span className="gf2-live-badge mono">
                  H<sub>X</sub> · H<sub>Z</sub>ᵀ = 0 (mod 2) {cssCheck.valid ? '✓' : '✗'}
                </span>
              </div>

              <div className="spy-svg-wrap">
                <svg
                  viewBox={`0 0 ${spyGeometry.W} ${spyGeometry.H}`}
                  width="100%"
                  style={{ display: 'block' }}
                  role="img"
                  aria-label={`Sparsity plot of H_X (${code.m_X} by ${code.n}) and H_Z (${code.m_Z} by ${code.n}) check matrices for ${formatParams(code)}`}
                >
                  {/* Vertical overlap guides for H_X[0] ∩ H_Z[0] */}
                  {row0Overlap.map((q) => {
                    const gx = spyGeometry.padL + q * spyGeometry.colW;
                    return (
                      <g key={`ov-${q}`}>
                        <line
                          x1={gx}
                          y1={spyGeometry.hxTop - 6}
                          x2={gx}
                          y2={spyGeometry.hzTop + spyGeometry.hzH + 8}
                          stroke="#16735B"
                          strokeWidth="1"
                          strokeDasharray="2.5 2.5"
                          strokeOpacity="0.65"
                        />
                        <text
                          x={gx + 3}
                          y={spyGeometry.hzTop + spyGeometry.hzH + 20}
                          fill="#16735B"
                          fontSize="9"
                          fontWeight="600"
                          fontFamily="IBM Plex Mono, monospace"
                        >
                          q{q}
                        </text>
                      </g>
                    );
                  })}

                  {/* H_X Frame + Nonzero Path */}
                  <text
                    x={spyGeometry.padL}
                    y={spyGeometry.hxTop - 8}
                    fill="#C84B31"
                    fontSize="9.5"
                    fontWeight="600"
                    fontFamily="IBM Plex Mono, monospace"
                  >
                    H<tspan baselineShift="sub" fontSize="7.2">X</tspan> ({code.m_X} × {code.n})
                  </text>
                  <rect
                    x={spyGeometry.padL}
                    y={spyGeometry.hxTop}
                    width={spyGeometry.plotW}
                    height={spyGeometry.hxH}
                    fill="#FAF9F6"
                    stroke="#DFDDD5"
                  />
                  <path d={spyGeometry.hxPath} fill="#C84B31" />

                  {/* H_Z Frame + Nonzero Path */}
                  <text
                    x={spyGeometry.padL}
                    y={spyGeometry.hzTop - 8}
                    fill="#2457C5"
                    fontSize="9.5"
                    fontWeight="600"
                    fontFamily="IBM Plex Mono, monospace"
                  >
                    H<tspan baselineShift="sub" fontSize="7.2">Z</tspan> ({code.m_Z} × {code.n})
                  </text>
                  <rect
                    x={spyGeometry.padL}
                    y={spyGeometry.hzTop}
                    width={spyGeometry.plotW}
                    height={spyGeometry.hzH}
                    fill="#FAF9F6"
                    stroke="#DFDDD5"
                  />
                  <path d={spyGeometry.hzPath} fill="#2457C5" />

                  {/* Column axis end marker */}
                  <text
                    x={spyGeometry.padL + spyGeometry.plotW}
                    y={spyGeometry.hzTop + spyGeometry.hzH + 20}
                    textAnchor="end"
                    fill="#646E7D"
                    fontSize="9"
                    fontFamily="IBM Plex Mono, monospace"
                  >
                    q{code.n - 1}
                  </text>
                </svg>
              </div>
            </div>

            {/* Right: Authentic Local Bipartite Tanner Neighborhood */}
            <div className="inspector-panel">
              <div className="inspector-panel-head">
                <span className="plate-title-with-tip">
                  <span className="plate-title">
                    Local Tanner neighborhood (q{neighborhood.focusQubit})
                  </span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About local Tanner graph neighborhood"
                    content={`Shows every X-check and Z-check linked to qubit q${neighborhood.focusQubit} (${neighborhood.xChecks.length} X and ${neighborhood.zChecks.length} Z checks). Every X/Z pair shares an even number of qubits so checks never disrupt each other. Click any qubit box to recenter.`}
                  />
                </span>

                <div className="qubit-quick-btns mono">
                  {[0, code.witness_X[0], code.witness_Z[0]]
                    .filter((q, idx, arr) => q !== undefined && arr.indexOf(q) === idx)
                    .map((q) => (
                      <button
                        key={q}
                        type="button"
                        className={`qubit-chip-btn${focusQubit === q ? ' active' : ''}`}
                        onClick={() => setFocusQubit(q)}
                      >
                        q{q}
                      </button>
                    ))}
                </div>
              </div>

              <div className="tanner-svg-wrap">{renderTannerGraphSvg()}</div>
            </div>
          </div>

          {/* Structured Footer Strip */}
          <div className="inspector-footer-strip mono">
            <div className="inspector-foot-cell">
              <span className="foot-key">
                H<sub>X</sub>[0]:
              </span>{' '}
              {hx0Text}
            </div>
            <div className="inspector-foot-cell">
              <span className="foot-key">
                H<sub>Z</sub>[0]:
              </span>{' '}
              {hz0Text}
            </div>
            <div className="inspector-foot-cell">
              <span className="foot-key">Min logical weight:</span> {code.witness_X.length}
            </div>
            <div className="inspector-foot-cell">
              <span className="foot-key">2-layer planar routing:</span>{' '}
              {(code.planar_2layer_coverage * 100).toFixed(1)}%
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
