// Harici kütüphane gerektirmeyen, erişilebilir SVG grafik bileşenleri.
// Tüm veriler API'den gelir; bileşenler yalnızca çizer.
import {useState} from 'react'
import type {ReactNode} from 'react'

export const COLORS: Record<string, string> = {
  new: '#a9b6bc', analysis: '#e5bd63', development: '#8fa3d4', testing: '#6caaca', completed: '#61b59c',
  passed: '#4fae8f', failed: '#d97373', blocked: '#e0a85a', pending: '#c9d3d7', stale: '#a98bd1',
  low: '#9fb8c0', normal: '#6caaca', high: '#d97373', medium: '#e0a85a', critical: '#b94a5a',
}

export interface Slice {key: string; label: string; value: number; href?: string}

/** Halka grafik: merkezde toplam, dilime gelince değer vurgulanır. */
export function Donut({slices, centerLabel, size = 168}: {slices: Slice[]; centerLabel: string; size?: number}) {
  const [active, setActive] = useState<string>()
  const total = slices.reduce((s, x) => s + x.value, 0)
  const r = 62, c = 2 * Math.PI * r
  let offset = 0
  const shown = slices.find(s => s.key === active)
  return <div className="donut-wrap">
    <svg width={size} height={size} viewBox="0 0 160 160" role="img" aria-label={`${centerLabel}: ${total}`}>
      <circle cx="80" cy="80" r={r} fill="none" stroke="#eef2f4" strokeWidth="18"/>
      {total > 0 && slices.filter(s => s.value > 0).map(s => {
        const len = (s.value / total) * c
        const el = <circle key={s.key} cx="80" cy="80" r={r} fill="none" stroke={COLORS[s.key] || '#8aa'}
          strokeWidth={active === s.key ? 24 : 18} strokeDasharray={`${Math.max(len - 2, 0.1)} ${c}`}
          strokeDashoffset={-offset} transform="rotate(-90 80 80)" className="donut-slice"
          onMouseEnter={() => setActive(s.key)} onMouseLeave={() => setActive(undefined)}>
          <title>{`${s.label}: ${s.value}`}</title>
        </circle>
        offset += len
        return el
      })}
      <text x="80" y="78" textAnchor="middle" className="donut-value">{shown ? shown.value : total}</text>
      <text x="80" y="98" textAnchor="middle" className="donut-label">{shown ? shown.label : centerLabel}</text>
    </svg>
    <ul className="legend">
      {slices.map(s => <li key={s.key} onMouseEnter={() => setActive(s.key)} onMouseLeave={() => setActive(undefined)} className={active === s.key ? 'active' : ''}>
        <span className="legend-dot" style={{background: COLORS[s.key]}}/>
        {s.href ? <a href={s.href}>{s.label}</a> : <span>{s.label}</span>}
        <strong>{s.value}</strong>
        <small>{total ? Math.round(100 * s.value / total) : 0}%</small>
      </li>)}
    </ul>
  </div>
}

export interface Series {key: string; label: string; color: string; values: number[]; type: 'line' | 'bar'}

/** Günlük trend: çubuk + çizgi birleşik grafik, üzerine gelince gün detayı. */
export function TrendChart({labels, series, height = 210}: {labels: string[]; series: Series[]; height?: number}) {
  const [hover, setHover] = useState<number>()
  const W = 640, H = height, pad = {l: 30, r: 12, t: 14, b: 26}
  const n = labels.length
  const max = Math.max(4, ...series.flatMap(s => s.values))
  const nice = Math.ceil(max / 4) * 4
  const x = (i: number) => pad.l + (i + 0.5) * (W - pad.l - pad.r) / n
  const y = (v: number) => H - pad.b - (v / nice) * (H - pad.t - pad.b)
  const bars = series.filter(s => s.type === 'bar')
  const bw = Math.min(16, (W - pad.l - pad.r) / n / (bars.length + 1))
  return <div className="trend">
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Trend" onMouseLeave={() => setHover(undefined)}>
      <defs>{series.filter(s => s.type === 'line').map(s => <linearGradient key={s.key} id={'g-' + s.key} x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stopColor={s.color} stopOpacity=".28"/><stop offset="1" stopColor={s.color} stopOpacity="0"/></linearGradient>)}</defs>
      {[0, 1, 2, 3, 4].map(i => {const v = nice * i / 4;return <g key={i}>
        <line x1={pad.l} x2={W - pad.r} y1={y(v)} y2={y(v)} className="grid-line"/>
        <text x={pad.l - 6} y={y(v) + 3} textAnchor="end" className="axis">{v}</text></g>})}
      {hover !== undefined && <rect x={x(hover) - (W - pad.l - pad.r) / n / 2} y={pad.t} width={(W - pad.l - pad.r) / n} height={H - pad.t - pad.b} className="hover-band"/>}
      {bars.map((s, bi) => s.values.map((v, i) => v > 0 && <rect key={s.key + i} x={x(i) - bw * bars.length / 2 + bi * bw} y={y(v)} width={bw - 2} height={H - pad.b - y(v)} rx="3" fill={s.color}/>))}
      {series.filter(s => s.type === 'line').map(s => {
        const pts = s.values.map((v, i) => `${x(i)},${y(v)}`).join(' ')
        return <g key={s.key}>
          <polygon points={`${x(0)},${y(0)} ${pts} ${x(n - 1)},${y(0)}`} fill={`url(#g-${s.key})`}/>
          <polyline points={pts} fill="none" stroke={s.color} strokeWidth="2.4" strokeLinejoin="round" strokeLinecap="round"/>
          {s.values.map((v, i) => <circle key={i} cx={x(i)} cy={y(v)} r={hover === i ? 4.5 : 2.6} fill="#fff" stroke={s.color} strokeWidth="2"/>)}
        </g>})}
      {labels.map((l, i) => (i % 2 === (n - 1) % 2) && <text key={i} x={x(i)} y={H - 8} textAnchor="middle" className="axis">{l}</text>)}
      {labels.map((_, i) => <rect key={'h' + i} x={x(i) - (W - pad.l - pad.r) / n / 2} y={0} width={(W - pad.l - pad.r) / n} height={H} fill="transparent" onMouseEnter={() => setHover(i)}/>)}
    </svg>
    <div className="trend-foot">
      <ul className="legend inline">{series.map(s => <li key={s.key}><span className={'legend-dot ' + s.type} style={{background: s.color}}/>{s.label}</li>)}</ul>
      {hover !== undefined && <div className="trend-tip"><strong>{labels[hover]}</strong>{series.map(s => <span key={s.key}><i style={{background: s.color}}/>{s.label}: <b>{s.values[hover]}</b></span>)}</div>}
    </div>
  </div>
}

/** Küçük çizgi grafik (KPI kartları için). */
export function Sparkline({values, color = '#127c70'}: {values: number[]; color?: string}) {
  const W = 110, H = 34, max = Math.max(1, ...values)
  const pts = values.map((v, i) => `${(i / Math.max(values.length - 1, 1)) * W},${H - 3 - (v / max) * (H - 6)}`).join(' ')
  return <svg className="sparkline" width={W} height={H} viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
    <polyline points={`0,${H} ${pts} ${W},${H}`} fill={color} opacity=".1"/>
    <polyline points={pts} fill="none" stroke={color} strokeWidth="1.8" strokeLinejoin="round"/>
  </svg>
}

/** Yarım daire gösterge (ör. test başarı oranı). */
export function Gauge({value, label, text}: {value: number; label: string; text?: string}) {
  const r = 70, c = Math.PI * r, v = Math.max(0, Math.min(100, value))
  const color = v >= 80 ? COLORS.passed : v >= 50 ? COLORS.blocked : COLORS.failed
  return <svg className="gauge" viewBox="0 0 180 104" role="img" aria-label={`${label}: ${text ?? `%${v}`}`}>
    <path d="M20 94 A70 70 0 0 1 160 94" fill="none" stroke="#eef2f4" strokeWidth="16" strokeLinecap="round"/>
    <path d="M20 94 A70 70 0 0 1 160 94" fill="none" stroke={color} strokeWidth="16" strokeLinecap="round" strokeDasharray={`${c * v / 100} ${c}`} className="gauge-arc"/>
    <text x="90" y="82" textAnchor="middle" className="gauge-value">{text ?? `%${v}`}</text>
    <text x="90" y="100" textAnchor="middle" className="donut-label">{label}</text>
  </svg>
}

/** Yığılmış yatay çubuk (bir satır, birden çok parça). */
export function StackBar({parts, total}: {parts: {key: string; label: string; value: number}[]; total?: number}) {
  const sum = total ?? parts.reduce((s, p) => s + p.value, 0)
  return <div className="stackbar" role="img" aria-label={parts.map(p => `${p.label} ${p.value}`).join(', ')}>
    {sum > 0 ? parts.filter(p => p.value > 0).map(p => <span key={p.key} style={{width: `${100 * p.value / sum}%`, background: COLORS[p.key]}} title={`${p.label}: ${p.value}`}/>) : <span className="empty"/>}
  </div>
}

/** Dikey sütun grafik (yaşlanma dağılımı gibi). */
export function Columns({items, color = '#6caaca', unit}: {items: {label: string; value: number}[]; color?: string; unit?: ReactNode}) {
  const max = Math.max(1, ...items.map(i => i.value))
  return <div className="columns">{items.map((i, idx) => <div key={i.label} className="column">
    <strong>{i.value}</strong>
    <div className="column-track"><div style={{height: `${100 * i.value / max}%`, background: color, opacity: .55 + .45 * idx / Math.max(items.length - 1, 1)}}/></div>
    <span>{i.label}{unit}</span>
  </div>)}</div>
}
