/**
 * Unboxed Option A · Tanner Lattice brand mark (exact DESIGN_SPEC.md §2 engraving),
 * Bespoke Surface Code vs. Certified qLDPC Hero Diagrams (Desktop + Mobile), and UI icons.
 */

export function TannerLatticeMark() {
  return (
    <svg
      className="brand-emblem"
      width="26"
      height="26"
      viewBox="0 0 44 44"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M4 9.5V4H9.5M34.5 4H40V9.5M40 34.5V40H34.5M9.5 40H4V34.5"
        stroke="#9AA3B0"
        strokeWidth="1.2"
        strokeLinecap="square"
      />
      <rect x="11" y="11" width="22" height="22" stroke="#14181F" strokeWidth="1.5" />
      <line x1="22" y1="8" x2="22" y2="36" stroke="#14181F" strokeWidth="1.3" />
      <line x1="8" y1="22" x2="36" y2="22" stroke="#14181F" strokeWidth="1.3" />
      <line x1="16.5" y1="16.5" x2="27.5" y2="27.5" stroke="#C84B31" strokeWidth="1.45" />
      <line x1="27.5" y1="16.5" x2="16.5" y2="27.5" stroke="#2457C5" strokeWidth="1.45" />
      <polygon points="16.5,12.8 20.2,16.5 16.5,20.2 12.8,16.5" fill="#C84B31" />
      <polygon points="27.5,23.8 31.2,27.5 27.5,31.2 23.8,27.5" fill="#C84B31" />
      <rect x="24.8" y="13.8" width="5.4" height="5.4" fill="#2457C5" />
      <rect x="13.8" y="24.8" width="5.4" height="5.4" fill="#2457C5" />
      <rect x="9.1" y="9.1" width="3.8" height="3.8" fill="#14181F" />
      <rect x="31.1" y="9.1" width="3.8" height="3.8" fill="#14181F" />
      <rect x="9.1" y="31.1" width="3.8" height="3.8" fill="#14181F" />
      <rect x="31.1" y="31.1" width="3.8" height="3.8" fill="#14181F" />
      <rect x="19.8" y="19.8" width="4.4" height="4.4" fill="#F7F6F2" stroke="#14181F" strokeWidth="1.5" />
    </svg>
  );
}

export function GitHubIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M12 1.5C6.2 1.5 1.5 6.2 1.5 12c0 4.64 3.01 8.57 7.18 9.96.52.1.72-.23.72-.5 0-.25-.01-1.08-.01-1.96-2.92.64-3.54-1.24-3.54-1.24-.48-1.21-1.17-1.53-1.17-1.53-.96-.65.07-.64.07-.64 1.06.08 1.62 1.09 1.62 1.09.94 1.61 2.47 1.15 3.07.88.09-.68.37-1.15.67-1.41-2.33-.27-4.78-1.17-4.78-5.19 0-1.15.41-2.08 1.08-2.82-.11-.26-.47-1.34.1-2.79 0 0 .88-.28 2.89 1.08a10.05 10.05 0 0 1 5.26 0c2-1.36 2.88-1.08 2.88-1.08.58 1.45.22 2.53.11 2.79.67.74 1.08 1.67 1.08 2.82 0 4.03-2.46 4.92-4.8 5.18.38.33.72.97.72 1.96 0 1.42-.01 2.56-.01 2.91 0 .28.19.61.73.5A10.51 10.51 0 0 0 22.5 12c0-5.8-4.7-10.5-10.5-10.5Z" />
    </svg>
  );
}

export function XLogoIcon() {
  return (
    <svg width="13.5" height="13.5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231 5.45-6.231Zm-1.161 17.52h1.833L7.084 4.126H5.117L17.083 19.77Z" />
    </svg>
  );
}

export function InfoIcon() {
  return (
    <svg className="info-svg" width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.35" />
      <line x1="8" y1="7.2" x2="8" y2="11.2" stroke="currentColor" strokeWidth="1.35" strokeLinecap="round" />
      <circle cx="8" cy="4.8" r="0.65" fill="currentColor" />
    </svg>
  );
}

export function ClipboardIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <rect x="5.2" y="5.2" width="8.3" height="8.3" rx="1.2" stroke="currentColor" strokeWidth="1.3" />
      <path
        d="M10.8 5.2V3.6C10.8 2.94 10.26 2.4 9.6 2.4H3.6C2.94 2.4 2.4 2.94 2.4 3.6V9.6C2.4 10.26 2.94 10.8 3.6 10.8H5.2"
        stroke="currentColor"
        strokeWidth="1.3"
      />
    </svg>
  );
}

export function CheckIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M3.2 8.4L6.4 11.6L12.8 4.8" stroke="#81C9A8" strokeWidth="1.6" strokeLinecap="square" />
    </svg>
  );
}

export function DocIcon({ color = 'currentColor' }: { color?: string }) {
  return (
    <svg width="14.5" height="14.5" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <rect x="2.5" y="1.75" width="11" height="12.5" rx="1" stroke={color} strokeWidth="1.2" />
      <line x1="5" y1="5.5" x2="11" y2="5.5" stroke={color} strokeWidth="1.2" />
      <line x1="5" y1="8.2" x2="11" y2="8.2" stroke={color} strokeWidth="1.2" />
      <line x1="5" y1="10.9" x2="9" y2="10.9" stroke={color} strokeWidth="1.2" />
    </svg>
  );
}

export function BookIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path
        d="M2 3.2C3.8 2.6 6 2.8 8 4C10 2.8 12.2 2.6 14 3.2V12.8C12.2 12.2 10 12.4 8 13.5C6 12.4 3.8 12.2 2 12.8V3.2Z"
        stroke="#646E7D"
        strokeWidth="1.2"
      />
      <line x1="8" y1="4" x2="8" y2="13.5" stroke="#646E7D" strokeWidth="1.2" />
    </svg>
  );
}

export function IndexGridIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <rect x="2" y="2" width="5" height="5" stroke="currentColor" strokeWidth="1.25" />
      <rect x="9" y="2" width="5" height="5" stroke="currentColor" strokeWidth="1.25" />
      <rect x="2" y="9" width="5" height="5" stroke="currentColor" strokeWidth="1.25" />
      <rect x="9" y="9" width="5" height="5" stroke="currentColor" strokeWidth="1.25" />
    </svg>
  );
}

export function DownloadIcon() {
  return (
    <svg width="13.5" height="13.5" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M8 2.5V10.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="square" />
      <path d="M4.8 7.5L8 10.7L11.2 7.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="square" />
      <path d="M2.5 13H13.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="square" />
    </svg>
  );
}

/**
 * Desktop Hero Diagram (644 x 248 viewBox):
 * 01 · SURFACE CODE [[121, 1, 11]] vs -> vs 02 · CERTIFIED qLDPC [[240, 16, 14]]
 */
export function HeroQldpcSvgDesktop() {
  // 5x5 alternating checkerboard for Surface Code lattice
  const surfCols = [0, 1, 2, 3, 4];
  const surfRows = [0, 1, 2, 3, 4];
  const cell = 18;
  const gx0 = 22;
  const gy0 = 76;

  // 4x4 grid of 16 pine protected logical qubits
  const logicalCells: Array<{ x: number; y: number; idx: number }> = [];
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      logicalCells.push({ x: 526 + c * 22, y: 78 + r * 22, idx: r * 4 + c + 1 });
    }
  }

  return (
    <svg
      viewBox="0 0 644 248"
      width="100%"
      style={{ display: 'block' }}
      role="img"
      aria-label="Visual comparison between a standard surface code using 121 physical qubits to protect 1 logical qubit and a certified weight-6 qLDPC code using a sparse Tanner lattice to protect 16 logical qubits with 10/10,000 vs 74/10,000 code-capacity block errors at 5 percent depolarizing noise relative to IBM Gross"
    >
      {/* Panel 01: Surface Code */}
      <rect x="0.5" y="0.5" width="298" height="247" rx="3" fill="#FAF9F6" stroke="#DFDDD5" />
      <text
        x="16"
        y="24"
        fill="#646E7D"
        fontSize="9.5"
        fontWeight="600"
        letterSpacing="0.06em"
        fontFamily="IBM Plex Mono, monospace"
      >
        01 · SURFACE CODE
      </text>
      <text
        x="282"
        y="24"
        textAnchor="end"
        fill="#646E7D"
        fontSize="9.5"
        fontWeight="500"
        fontFamily="IBM Plex Mono, monospace"
      >
        [[121, 1, 11]]
      </text>
      <text
        x="16"
        y="44"
        fill="#14181F"
        fontSize="13"
        fontWeight="600"
        fontFamily="Instrument Sans, sans-serif"
      >
        Local grid · 1 logical qubit
      </text>

      {/* Alternating X/Z nearest-neighbor square lattice */}
      {surfRows.map((r) =>
        surfCols.map((c) => {
          const isX = (r + c) % 2 === 0;
          return (
            <rect
              key={`sc-${r}-${c}`}
              x={gx0 + c * cell}
              y={gy0 + r * cell}
              width={cell}
              height={cell}
              fill={isX ? '#FAF0ED' : '#EEF3FC'}
              stroke="#D5D2C8"
              strokeWidth="0.9"
            />
          );
        }),
      )}
      {/* Data qubit nodes at vertices */}
      {[0, 1, 2, 3, 4, 5].map((r) =>
        [0, 1, 2, 3, 4, 5].map((c) => (
          <rect
            key={`sv-${r}-${c}`}
            x={gx0 + c * cell - 1.5}
            y={gy0 + r * cell - 1.5}
            width="3"
            height="3"
            fill={r === 2 ? '#C84B31' : '#47505E'}
          />
        )),
      )}
      {/* Horizontal error chain across row 2 */}
      <line
        x1={gx0}
        y1={gy0 + 2 * cell}
        x2={gx0 + 5 * cell}
        y2={gy0 + 2 * cell}
        stroke="#C84B31"
        strokeWidth="2.2"
        strokeDasharray="4 2.5"
      />
      <text
        x={gx0 + 45}
        y={gy0 + 5 * cell + 16}
        textAnchor="middle"
        fill="#A63923"
        fontSize="8.8"
        fontWeight="500"
        fontFamily="IBM Plex Mono, monospace"
      >
        error chain (d = 11)
      </text>

      {/* Arrow from grid to 1 logical qubit tile */}
      <line x1="126" y1="121" x2="180" y2="121" stroke="#9AA3B0" strokeWidth="1.2" />
      <polygon points="184,121 177,117.5 177,124.5" fill="#9AA3B0" />

      {/* 1 Logical Qubit Tile */}
      <rect x="196" y="96" width="54" height="50" rx="2" fill="#EFEDE6" stroke="#C7C4B8" strokeWidth="1.2" />
      <text
        x="223"
        y="120"
        textAnchor="middle"
        fill="#14181F"
        fontSize="16"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        1
      </text>
      <text
        x="223"
        y="135"
        textAnchor="middle"
        fill="#646E7D"
        fontSize="8.5"
        fontFamily="IBM Plex Mono, monospace"
      >
        logical
      </text>

      {/* Bottom tag Panel 01 */}
      <rect x="16" y="212" width="266" height="22" rx="2" fill="#EFEDE6" />
      <text
        x="149"
        y="226.5"
        textAnchor="middle"
        fill="#47505E"
        fontSize="9.8"
        fontWeight="500"
        fontFamily="IBM Plex Mono, monospace"
      >
        121 qubits → 1 logical qubit
      </text>

      {/* Center squared -> divider connector */}
      <rect x="308" y="109" width="28" height="28" rx="2" fill="#FFFFFF" stroke="#C7C4B8" strokeWidth="1.2" />
      <path d="M316 123H328M324.5 119L328.5 123L324.5 127" stroke="#14181F" strokeWidth="1.5" fill="none" />

      {/* Panel 02: Certified qLDPC */}
      <rect x="345.5" y="0.5" width="298" height="247" rx="3" fill="#F4FAF7" stroke="#CBE3D9" />
      <text
        x="362"
        y="24"
        fill="#16735B"
        fontSize="9.5"
        fontWeight="600"
        letterSpacing="0.06em"
        fontFamily="IBM Plex Mono, monospace"
      >
        02 · CERTIFIED qLDPC
      </text>
      <text
        x="628"
        y="24"
        textAnchor="end"
        fill="#16735B"
        fontSize="9.5"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        [[240, 16, 14]]
      </text>
      <text
        x="362"
        y="44"
        fill="#14181F"
        fontSize="13"
        fontWeight="600"
        fontFamily="Instrument Sans, sans-serif"
      >
        Sparse Tanner lattice · 16 logical qubits
      </text>

      {/* Non-local coupler arcs */}
      <path
        d="M376 92 C406 60, 444 60, 474 92"
        stroke="#C84B31"
        strokeWidth="1.25"
        strokeOpacity="0.65"
        fill="none"
      />
      <path
        d="M376 154 C406 184, 444 184, 474 154"
        stroke="#2457C5"
        strokeWidth="1.25"
        strokeOpacity="0.65"
        fill="none"
      />
      <path
        d="M376 92 C416 106, 434 140, 474 154"
        stroke="#C84B31"
        strokeWidth="1.15"
        strokeDasharray="3 2"
        fill="none"
      />
      <path
        d="M376 154 C416 140, 434 106, 474 92"
        stroke="#2457C5"
        strokeWidth="1.15"
        strokeDasharray="3 2"
        fill="none"
      />

      {/* Base sparse lattice grid */}
      <rect x="376" y="92" width="98" height="62" fill="#FFFFFF" fillOpacity="0.72" stroke="#14181F" strokeWidth="1.25" />
      <line x1="425" y1="92" x2="425" y2="154" stroke="#14181F" strokeWidth="1" strokeOpacity="0.5" />
      <line x1="376" y1="123" x2="474" y2="123" stroke="#14181F" strokeWidth="1" strokeOpacity="0.5" />

      {/* X-check terracotta diamonds */}
      {[
        [400, 107],
        [450, 139],
      ].map(([cx, cy], idx) => (
        <polygon
          key={`xd-${idx}`}
          points={`${cx},${cy - 6.5} ${cx + 6.5},${cy} ${cx},${cy + 6.5} ${cx - 6.5},${cy}`}
          fill="#C84B31"
        />
      ))}

      {/* Z-check cobalt squares */}
      {[
        [445, 102],
        [395, 134],
      ].map(([x, y], idx) => (
        <rect key={`zs-${idx}`} x={x} y={y} width="10" height="10" fill="#2457C5" />
      ))}

      {/* Corner & center data qubit nodes */}
      {[
        [376, 92],
        [425, 92],
        [474, 92],
        [376, 154],
        [425, 154],
        [474, 154],
      ].map(([x, y], idx) => (
        <rect key={`dq-${idx}`} x={x - 2.5} y={y - 2.5} width="5" height="5" fill="#14181F" />
      ))}
      <rect x="421.5" y="119.5" width="7" height="7" fill="#FFFFFF" stroke="#14181F" strokeWidth="1.4" />

      {/* Label beneath Tanner lattice */}
      <text
        x="425"
        y="185"
        textAnchor="middle"
        fill="#47505E"
        fontSize="8.8"
        fontFamily="IBM Plex Mono, monospace"
      >
        6-qubit checks · no 4-cycles
      </text>

      {/* Connector to 4x4 logical qubits */}
      <line x1="484" y1="121" x2="514" y2="121" stroke="#16735B" strokeWidth="1.3" />
      <polygon points="518,121 511,117.5 511,124.5" fill="#16735B" />

      {/* 4x4 Matrix of 16 Pine Protected Logical Qubits */}
      {logicalCells.map((c) => (
        <rect
          key={c.idx}
          x={c.x}
          y={c.y}
          width="17"
          height="17"
          rx="1.5"
          fill="#16735B"
          fillOpacity={c.idx % 3 === 0 ? 0.92 : 0.78}
        />
      ))}
      <text
        x="568"
        y="185"
        textAnchor="middle"
        fill="#16735B"
        fontSize="9"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        4×4 = 16 logical
      </text>

      {/* Bottom tag Panel 02 */}
      <rect x="362" y="212" width="266" height="22" rx="2" fill="#E2F2EC" />
      <text
        x="495"
        y="226.5"
        textAnchor="middle"
        fill="#16735B"
        fontSize="9.8"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        10/10k block errs at 5% (7.4× vs Gross)
      </text>
    </svg>
  );
}

/**
 * Condensed Mobile Hero Diagram (348 x 146 viewBox matching DESIGN_SPEC.md §4.2)
 */
export function HeroQldpcSvgMobile() {
  const cell = 13;
  const gx0 = 14;
  const gy0 = 40;
  const logicalCells: Array<{ x: number; y: number; idx: number }> = [];
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      logicalCells.push({ x: 274 + c * 14, y: 44 + r * 14, idx: r * 4 + c + 1 });
    }
  }

  return (
    <svg
      viewBox="0 0 348 146"
      width="100%"
      style={{ display: 'block' }}
      role="img"
      aria-label="Surface code protecting 1 logical qubit versus certified qLDPC code protecting 16 logical qubits with 10/10,000 code-capacity block errors at 5 percent depolarizing noise"
    >
      {/* Left: 01 · SURFACE CODE */}
      <rect x="0.5" y="0.5" width="161" height="145" rx="3" fill="#FAF9F6" stroke="#DFDDD5" />
      <text
        x="10"
        y="18"
        fill="#646E7D"
        fontSize="8.2"
        fontWeight="600"
        letterSpacing="0.05em"
        fontFamily="IBM Plex Mono, monospace"
      >
        01 · SURFACE
      </text>
      <text
        x="152"
        y="18"
        textAnchor="end"
        fill="#646E7D"
        fontSize="8"
        fontFamily="IBM Plex Mono, monospace"
      >
        [[121,1,11]]
      </text>
      {[0, 1, 2, 3].map((r) =>
        [0, 1, 2, 3].map((c) => (
          <rect
            key={`msc-${r}-${c}`}
            x={gx0 + c * cell}
            y={gy0 + r * cell}
            width={cell}
            height={cell}
            fill={(r + c) % 2 === 0 ? '#FAF0ED' : '#EEF3FC'}
            stroke="#D5D2C8"
            strokeWidth="0.8"
          />
        )),
      )}
      <line
        x1={gx0}
        y1={gy0 + 2 * cell}
        x2={gx0 + 4 * cell}
        y2={gy0 + 2 * cell}
        stroke="#C84B31"
        strokeWidth="1.8"
        strokeDasharray="3 2"
      />
      <line x1="74" y1="66" x2="96" y2="66" stroke="#9AA3B0" strokeWidth="1.1" />
      <polygon points="100,66 94,63 94,69" fill="#9AA3B0" />
      <rect x="106" y="48" width="40" height="36" rx="2" fill="#EFEDE6" stroke="#C7C4B8" />
      <text
        x="126"
        y="68"
        textAnchor="middle"
        fill="#14181F"
        fontSize="13"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        1
      </text>
      <text
        x="126"
        y="78"
        textAnchor="middle"
        fill="#646E7D"
        fontSize="7"
        fontFamily="IBM Plex Mono, monospace"
      >
        logical
      </text>
      <rect x="10" y="118" width="141" height="19" rx="2" fill="#EFEDE6" />
      <text
        x="80.5"
        y="130.5"
        textAnchor="middle"
        fill="#47505E"
        fontSize="8"
        fontFamily="IBM Plex Mono, monospace"
      >
        121 qubits → 1 logical
      </text>

      {/* Center arrow */}
      <rect x="165" y="62" width="18" height="18" rx="2" fill="#FFFFFF" stroke="#C7C4B8" />
      <path d="M170 71H178M175.5 68.5L178.5 71L175.5 73.5" stroke="#14181F" strokeWidth="1.2" fill="none" />

      {/* Right: 02 · CERTIFIED qLDPC */}
      <rect x="186.5" y="0.5" width="161" height="145" rx="3" fill="#F4FAF7" stroke="#CBE3D9" />
      <text
        x="196"
        y="18"
        fill="#16735B"
        fontSize="8.2"
        fontWeight="600"
        letterSpacing="0.05em"
        fontFamily="IBM Plex Mono, monospace"
      >
        02 · qLDPC
      </text>
      <text
        x="339"
        y="18"
        textAnchor="end"
        fill="#16735B"
        fontSize="8"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        [[240,16,14]]
      </text>
      {/* Mini Tanner lattice */}
      <path d="M198 48 C215 30, 237 30, 254 48" stroke="#C84B31" strokeWidth="1" fill="none" />
      <path d="M198 92 C215 110, 237 110, 254 92" stroke="#2457C5" strokeWidth="1" fill="none" />
      <rect x="198" y="48" width="56" height="44" fill="#FFFFFF" stroke="#14181F" strokeWidth="1.1" />
      <polygon points="214,56 218.5,60.5 214,65 209.5,60.5" fill="#C84B31" />
      <polygon points="238,76 242.5,80.5 238,85 233.5,80.5" fill="#C84B31" />
      <rect x="234" y="57" width="7" height="7" fill="#2457C5" />
      <rect x="210" y="77" width="7" height="7" fill="#2457C5" />
      {/* Arrow */}
      <line x1="258" y1="70" x2="268" y2="70" stroke="#16735B" strokeWidth="1.1" />
      <polygon points="271,70 266,67.5 266,72.5" fill="#16735B" />
      {/* 4x4 logical qubits */}
      {logicalCells.map((c) => (
        <rect key={c.idx} x={c.x} y={c.y} width="11" height="11" rx="1" fill="#16735B" fillOpacity="0.86" />
      ))}
      <rect x="196" y="118" width="142" height="19" rx="2" fill="#E2F2EC" />
      <text
        x="267"
        y="130.5"
        textAnchor="middle"
        fill="#16735B"
        fontSize="8"
        fontWeight="600"
        fontFamily="IBM Plex Mono, monospace"
      >
        16 logical · 10/10k errs (5%)
      </text>
    </svg>
  );
}
