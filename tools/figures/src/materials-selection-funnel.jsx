// How materials are narrowed down: steps S1-S6, fidelity ladder E5-E1 (P7), rules R1-R10, principles P1-P7
// (docs/framework/materials-selection.md). Counts from the compatibility screens (docs/data/*-compatibility*.md).
export default () => {
  const ink = 'var(--cds-text-primary)', quiet = 'var(--cds-text-secondary)', grid = 'var(--cds-chart-grid)';
  const muted = 'var(--cds-chart-muted)', tint = 'var(--cds-chart-reference-tint)', blue = 'var(--cds-chart-categorical-1)', axis = 'var(--cds-chart-axis)';
  const steps = [
    {id: 'S1', name: 'Component profile', q: 'What must it survive, and what does it touch?', out: 'temperatures, partners, loads'},
    {id: 'S2', name: 'Element pre-screen', q: 'Absorption, moderation, melting, volatility, activation (exact: P4)', out: '~90 → ~28 elements'},
    {id: 'S3', name: 'Candidate generation', q: 'Metals, alloys, oxides, nitrides, diborides (B-11), carbides, salts (best case: P3)', out: '14 metals + 31 ceramics'},
    {id: 'S4', name: 'Chemistry rules R1–R10', q: 'Does it survive each partner it touches? Pair by pair (P1)', out: '880 pair verdicts'},
    {id: 'S5', name: 'Physical gates, scoring', q: 'Melting margin, creep, thermal stress, absorption', out: 'ranked survivors'},
    {id: 'S6', name: 'Stacks, robustness', q: 'Do fuel, wall, coolant and structure work together?', out: 'shortlisted stacks'},
  ];
  const x0 = 24, top = 92, h = 62, gap = 10, w0 = 640, shrink = 34;
  const rungs = [
    {e: 'E1', t: 'Test in the real environment', who: 'decides', col: ink},
    {e: 'E2', t: 'Experiment without irradiation, or close analogue', who: 'may reject', col: ink},
    {e: 'E3', t: 'Assessed data: NIST-JANAF, SGTE, CALPHAD', who: 'may reject', col: ink},
    {e: 'E4', t: 'Estimates: Miedema model, Materials Project (DFT)', who: 'flags only', col: blue},
    {e: 'E5', t: 'Judgement or memory', who: 'flags only', col: quiet},
  ];
  const lx = 760, ly = 92, lw = 420, lh = 46;
  return <svg viewBox='0 0 1210 820' role='img' aria-label='Materials selection funnel: six steps narrow about 90 elements to a few material stacks; pairwise chemistry is judged on a ladder of evidence where only assessed data or experiments may reject' fontSize='12'>
    <defs>
      <marker id='a' viewBox='0 0 10 10' refX='8' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'><path d='M0 0L10 5L0 10z' fill={quiet}/></marker>
    </defs>
    <text x='24' y='30' fontSize='16' fontWeight='600' fill={ink}>How we narrow down materials: a funnel of cheap exact cuts, then pairwise chemistry on a ladder of evidence</text>
    <text x='24' y='52' fontSize='11.5' fill={quiet}>Method: docs/framework/materials-selection.md (steps S1–S6, rules R1–R10, principles P1–P7). Counts from the liquid-metal and ceramic screens (2026-12).</text>

    {/* ---------- funnel ---------- */}
    <text x={x0} y='80' fontSize='13' fontWeight='600' fill={ink}>Steps</text>
    {steps.map((s, i) => {
      const y = top + i * (h + gap), w = w0 - i * shrink * 2, x = x0 + i * shrink;
      const hl = s.id === 'S4';
      return <g key={s.id}>
        <rect x={x} y={y} width={w} height={h} rx='6' fill={hl ? tint : '#ffffff'} stroke={hl ? blue : axis} strokeWidth={hl ? 2 : 1}/>
        <text x={x + 14} y={y + 24} fontSize='13' fontWeight='600' fill={ink}>{`${s.id}  ${s.name}`}</text>
        <text x={x + 14} y={y + 44} fontSize='11.5' fill={quiet}>{s.q}</text>
        <text x={x + w - 12} y={y + 24} fontSize='11.5' textAnchor='end' fill={blue} fontWeight='600'>{s.out}</text>
      </g>;
    })}
    {/* S4 to ladder connector */}
    <line x1={x0 + 3 * shrink + (w0 - 6 * shrink)} y1={top + 3 * (h + gap) + h / 2} x2={lx - 8} y2={ly + 2.5 * lh} stroke={blue} strokeWidth='1.5' markerEnd='url(#a)'/>

    {/* ---------- fidelity ladder ---------- */}
    <text x={lx} y='80' fontSize='13' fontWeight='600' fill={ink}>S4 runs on a ladder of evidence (P7: cheap checks first)</text>
    {rungs.map((r, i) => {
      const y = ly + i * lh;
      return <g key={r.e}>
        <rect x={lx} y={y} width={lw} height={lh - 6} rx='4' fill={r.e === 'E4' ? tint : '#ffffff'} stroke={axis}/>
        <text x={lx + 12} y={y + 25} fontSize='13' fontWeight='600' fill={r.col}>{r.e}</text>
        <text x={lx + 46} y={y + 25} fontSize='11.5' fill={ink}>{r.t}</text>
        <text x={lx + lw - 10} y={y + 25} fontSize='11.5' textAnchor='end' fontWeight='600' fill={r.who === 'flags only' ? quiet : ink}>{r.who}</text>
      </g>;
    })}
    <line x1={lx - 14} y1={ly + 5 * lh - 10} x2={lx - 14} y2={ly + 6} stroke={quiet} strokeWidth='1.5' markerEnd='url(#a)'/>
    <text x={lx} y={ly + 5 * lh + 12} fontSize='11.5' fill={quiet}>Survivors climb: cost and certainty rise upward. P6: only E1–E3 may reject;</text>
    <text x={lx} y={ly + 5 * lh + 27} fontSize='11.5' fill={quiet}>E4–E5 mark a pair conditional. Every rule must pass the calibration cases</text>
    <text x={lx} y={ly + 5 * lh + 42} fontSize='11.5' fill={quiet}>(known-good pairs such as steel in sodium, U under CaF2, TiB2 in Al).</text>

    {/* ---------- rules ---------- */}
    <rect x={lx} y='420' width={lw} height='180' rx='6' fill='#ffffff' stroke={axis}/>
    <text x={lx + 12} y='442' fontSize='13' fontWeight='600' fill={ink}>Rules applied to each touching pair</text>
    {[['R1', 'Exchange (anion theft)'], ['R2', 'Liquid-metal attack'],
      ['R3', 'Low-melting phases'], ['R4', 'Volatility'], ['R5', 'Gas–solid'],
      ['R6', 'Selective leaching'], ['R7', 'Protective layers'],
      ['R8', 'Transmutation'], ['R9', 'Salt chemistry'], ['R10', 'Alloy phase stability']].map(([r, t], i) =>
      <text key={r} x={lx + 12 + (i % 2) * 206} y={466 + Math.floor(i / 2) * 26} fontSize='11.5' fill={ink}>
        <tspan fontWeight='600'>{r}</tspan><tspan fill={quiet}>{` ${t}`}</tspan></text>)}

    {/* ---------- principles ---------- */}
    <rect x={x0} y='536' width={w0} height='72' rx='6' fill='#ffffff' stroke={axis}/>
    <text x={x0 + 12} y='558' fontSize='13' fontWeight='600' fill={ink}>Why it does not explode combinatorially</text>
    <text x={x0 + 12} y='580' fontSize='11.5' fill={quiet}>P1 most failures are pairwise · P2 temperatures as intervals · P4 prune elements only where exact ·</text>
    <text x={x0 + 12} y='597' fontSize='11.5' fill={quiet}>P5 propagate constraints instead of enumerating · P6 reject only on evidence · P7 cheap first, several survivors</text>

    {/* ---------- worked example ---------- */}
    <text x={x0} y='640' fontSize='13' fontWeight='600' fill={ink}>Worked example: a wall with liquid U–Pu on one side and liquid Al on the other, 2,000 K</text>
    {[
      {t: '~90 elements', s: 'periodic table'},
      {t: '~28 elements', s: 'S2: absorption, melting…'},
      {t: '14 metals: 0 survive', s: 'U, Pu, Al attack all (E4)'},
      {t: '31 ceramics: 6 resist', s: 'U, Pu and Al (E3–E4)'},
      {t: 'TiB2, ZrB2, TiC', s: 'S5: melting margin, absorption'},
      {t: 'Dissolution-rate test', s: 'E1–E2 decides'},
    ].map((b, i) => {
      const bw = 182, bx = x0 + i * (bw + 15), by = 656;
      return <g key={i}>
        <rect x={bx} y={by} width={bw} height='62' rx='6' fill={i === 4 ? tint : '#ffffff'} stroke={i === 4 ? blue : axis} strokeWidth={i === 4 ? 2 : 1}/>
        <text x={bx + 10} y={by + 26} fontSize='12.5' fontWeight='600' fill={ink}>{b.t}</text>
        <text x={bx + 10} y={by + 46} fontSize='11' fill={quiet}>{b.s}</text>
        {i < 5 && <line x1={bx + bw + 2} y1={by + 31} x2={bx + bw + 13} y2={by + 31} stroke={quiet} strokeWidth='1.5' markerEnd='url(#a)'/>}
      </g>;
    })}
    <text x={x0} y='748' fontSize='11.5' fill={quiet}>Same logic, other partners: refractory metals (W, Mo, Re) survive liquid Pb but not U–Pu; Ca, Mg, Na and Li are immiscible with U–Pu;</text>
    <text x={x0} y='764' fontSize='11.5' fill={quiet}>ZrN, TiN, HfN resist the fuel but not Al; AlN resists Al but not the fuel. Thermodynamics says whether a reaction can happen, not how fast:</text>
    <text x={x0} y='780' fontSize='11.5' fill={quiet}>survivors still need kinetics (dissolution, mass transfer) and irradiation evidence before they become a design choice.</text>
  </svg>;
};
