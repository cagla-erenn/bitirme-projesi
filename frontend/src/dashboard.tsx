// Ana ekran (V3.1): canlı KPI'lar, durum halkası, 14 günlük trend, iş akışı hattı,
// test sağlığı göstergesi, kişi bazlı iş yükü ve bekleyen işlerin yaşı.
import {useApp, useResource} from './context'
import {newRequest} from './forms'
import {Badge, Empty, Icon, label, Panel} from './ui'
import {Columns, COLORS, Donut, Gauge, Sparkline, StackBar, TrendChart} from './charts'
import {RequestTable, Resource, Timeline} from './pages'
import type {Dashboard} from './types'

import type {ReactNode} from 'react'

const STAGES = ['new', 'analysis', 'development', 'testing', 'completed']

/** Turkish writes the percent sign first (%26), English after the number (26%). */
export function percent(value: number, language: string) {
  return language === 'tr' ? `%${value}` : `${value}%`
}

function Delta({current, previous}: {current: number; previous: number}) {
  const {t, language} = useApp()
  if (!previous && !current) return <span className="delta flat">—</span>
  const diff = previous ? Math.round(100 * (current - previous) / previous) : 100
  const cls = diff > 0 ? 'up' : diff < 0 ? 'down' : 'flat'
  return <span className={'delta ' + cls} title={t('Önceki 7 güne göre', 'Compared with the previous 7 days')}>{diff > 0 ? '▲' : diff < 0 ? '▼' : '•'} {percent(Math.abs(diff), language)}</span>
}

function Kpi({title, value, hint, icon, tone, spark, color, extra}: {title: string; value: string | number; hint: string; icon: string; tone: string; spark?: number[]; color?: string; extra?: ReactNode}) {
  return <div className={'metric kpi metric-' + tone}>
    <div className="metric-top"><span>{title}</span><span className="metric-icon"><Icon name={icon}/></span></div>
    <div className="kpi-row"><div className="metric-value">{value}</div>{spark && <Sparkline values={spark} color={color}/>}</div>
    <p>{hint}{extra}</p>
  </div>
}

export function DashboardPage() {
  const app = useApp()
  const {t, language, user} = app
  const r = useResource<Dashboard>('dashboard/')
  const d = r.data
  const locale = language === 'tr' ? 'tr-TR' : 'en-GB'
  const today = new Intl.DateTimeFormat(locale, {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'}).format(new Date())
  const first = user.name.split(' ')[0]

  return <Resource loading={r.loading} error={r.error} retry={r.refresh}>{d && (() => {
    const days = d.trend.map(p => new Intl.DateTimeFormat(locale, {day: '2-digit', month: 'short'}).format(new Date(p.date + 'T12:00:00')))
    const open = d.requests - d.completed
    const completion = d.requests ? Math.round(100 * d.completed / d.requests) : 0
    const tc = d.test_counts
    return <>
      <section className="hero">
        <div className="hero-text">
          <p className="hero-date">{today}</p>
          <h1>{t('Merhaba', 'Hello')}, {first}</h1>
          <p>{d.action_queue.length
            ? t(`Sizi bekleyen ${d.action_queue.length} talep ve ${d.my_defects.length} hata ataması var.`, `${d.action_queue.length} requests and ${d.my_defects.length} defects are waiting for you.`)
            : t('Şu anda sizi bekleyen bir iş yok. Ekip akışını aşağıdan izleyebilirsiniz.', 'Nothing is waiting for you right now. Follow the team flow below.')}</p>
          <div className="hero-actions">
            {user.role !== 'developer' && <button className="button hero-primary" onClick={() => newRequest(app)}><Icon name="plus"/>{t('Yeni talep', 'New request')}</button>}
            <a className="button hero-ghost" href="#/requests"><Icon name="requests"/>{t('Talepler', 'Requests')}</a>
            <a className="button hero-ghost" href="#/defects"><Icon name="defect"/>{t('Hatalar', 'Defects')}</a>
          </div>
        </div>
        <div className="hero-side">
          <div className="hero-ring">
            <svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="50" className="ring-bg"/><circle cx="60" cy="60" r="50" className="ring-fg" strokeDasharray={`${3.1416 * 100 * completion / 100} 400`} transform="rotate(-90 60 60)"/></svg>
            <div><strong>{percent(completion, language)}</strong><span>{t('tamamlanma', 'completed')}</span></div>
          </div>
          <ul className="hero-stats">
            <li><strong>{open}</strong><span>{t('açık talep', 'open requests')}</span></li>
            <li><strong>{d.activity_week.current}</strong><span>{t('işlem / 7 gün', 'actions / 7 days')}</span></li>
            <li><span className="live-pill"><span className="live-dot"/>{t('Canlı', 'Live')}</span></li>
          </ul>
        </div>
      </section>

      <div className="metrics">
        <Kpi title={t('İş talepleri', 'Work requests')} value={d.requests} hint={`${d.completed} ${t('tamamlandı', 'completed')}`} icon="requests" tone="teal" spark={d.trend.map(p => p.created)} color="#127c70"/>
        <Kpi title={t('Güncel test başarısı', 'Current pass rate')} value={percent(d.pass_rate, language)} hint={`${tc.passed} / ${tc.total} ${t('senaryo', 'cases')}`} icon="check" tone="blue" spark={d.trend.map(p => p.passed)} color={COLORS.passed}/>
        <Kpi title={t('Açık hatalar', 'Unresolved defects')} value={d.unresolved} hint={`${d.retest_waiting} ${t('yeniden test bekliyor', 'awaiting retest')}`} icon="defect" tone="orange" spark={d.trend.map(p => p.failed)} color={COLORS.failed}/>
        <Kpi title={t('Haftalık işlem', 'Weekly activity')} value={d.activity_week.current} hint={t('son 7 gün ', 'last 7 days ')} extra={<Delta {...d.activity_week}/>} icon="clock" tone="purple" spark={d.trend.map(p => p.activity)} color="#9c80c7"/>
      </div>

      <Panel title={t('İş akışı hattı', 'Workflow pipeline')} action={<span className="muted small">{t('Aşamaya tıklayarak talepleri filtreleyin', 'Click a stage to filter requests')}</span>}>
        <div className="pipeline">{STAGES.map((s, i) => <a key={s} href={'#/requests?status=' + s} className={'stage stage-' + s}>
          <span className="stage-step">{i + 1}</span>
          <span className="stage-name">{label(s, language)}</span>
          <strong>{d.status_counts[s] ?? 0}</strong>
          <span className="stage-bar"><span style={{width: `${d.requests ? 100 * (d.status_counts[s] ?? 0) / d.requests : 0}%`, background: COLORS[s]}}/></span>
        </a>)}</div>
      </Panel>

      <div className="dashboard-grid wide-left">
        <Panel title={t('Son 14 gün', 'Last 14 days')} action={<span className="muted small">{t('Günlük talep, işlem ve test sonuçları', 'Daily requests, actions and test results')}</span>}>
          <TrendChart labels={days} series={[
            {key: 'passed', label: t('Geçen test', 'Passed'), color: COLORS.passed, values: d.trend.map(p => p.passed), type: 'bar'},
            {key: 'failed', label: t('Kalan test', 'Failed'), color: COLORS.failed, values: d.trend.map(p => p.failed), type: 'bar'},
            {key: 'activity', label: t('İşlem', 'Actions'), color: '#127c70', values: d.trend.map(p => p.activity), type: 'line'},
            {key: 'created', label: t('Yeni talep', 'New requests'), color: COLORS.analysis, values: d.trend.map(p => p.created), type: 'line'},
          ]}/>
        </Panel>
        <Panel title={t('Durum dağılımı', 'Status breakdown')}>
          <Donut centerLabel={t('talep', 'requests')} slices={STAGES.map(s => ({key: s, label: label(s, language), value: d.status_counts[s] ?? 0, href: '#/requests?status=' + s}))}/>
        </Panel>
      </div>

      <div className="dashboard-grid three">
        <Panel title={t('Test sağlığı', 'Test health')}>
          <Gauge value={d.pass_rate} text={percent(d.pass_rate, language)} label={t('güncel başarı', 'current pass rate')}/>
          <StackBar parts={['passed', 'failed', 'blocked', 'pending', 'stale'].map(k => ({key: k, label: label(k, language), value: tc[k] ?? 0}))}/>
          <ul className="legend compact">{['passed', 'failed', 'blocked', 'pending', 'stale'].map(k => <li key={k}><span className="legend-dot" style={{background: COLORS[k]}}/>{label(k, language)}<strong>{tc[k] ?? 0}</strong></li>)}</ul>
        </Panel>
        <Panel title={t('Ekip iş yükü', 'Team workload')}>
          {d.workload.length ? <div className="workload">{d.workload.map(w => <div key={w.id} className="workload-row">
            <span className="avatar">{w.name.slice(0, 1).toUpperCase()}</span>
            <div><div className="workload-head"><strong>{w.name}{w.id === user.id && <small className="owner-you"> {t('Siz', 'You')}</small>}</strong><span>{w.total}</span></div>
              <StackBar total={Math.max(...d.workload.map(x => x.total))} parts={[
                {key: 'analysis', label: label('analysis', language), value: w.analysis},
                {key: 'development', label: label('development', language), value: w.development},
                {key: 'testing', label: label('testing', language), value: w.testing},
                {key: 'failed', label: t('Hata', 'Defects'), value: w.defects}]}/></div>
          </div>)}
            <ul className="legend inline small">{[['analysis', label('analysis', language)], ['development', label('development', language)], ['testing', label('testing', language)], ['failed', t('Açık hata', 'Open defect')]].map(([k, l]) => <li key={k}><span className="legend-dot" style={{background: COLORS[k]}}/>{l}</li>)}</ul>
          </div> : <Empty title={t('Açık atama yok', 'No open assignments')}/>}
        </Panel>
        <Panel title={t('Bekleme süresi', 'Request age')}>
          <Columns items={d.aging.buckets.map(b => ({label: b.label, value: b.count}))} unit={<small> {t('gün', 'd')}</small>}/>
          {d.aging.oldest ? <a className="oldest" href={'#/requests/' + d.aging.oldest.id}>
            <small>{t('En uzun bekleyen', 'Oldest open')} · {d.aging.oldest.age_days} {t('gün', 'days')}</small>
            <strong>İT-{d.aging.oldest.id} · {d.aging.oldest.title}</strong><Badge value={d.aging.oldest.status}/>
          </a> : <p className="muted small">{t('Açık talep yok.', 'No open requests.')}</p>}
          <div className="mini-split">
            <div><small>{t('Öncelik', 'Priority')}</small><StackBar parts={['high', 'normal', 'low'].map(k => ({key: k, label: label(k, language), value: d.priority_counts[k] ?? 0}))}/></div>
            <div><small>{t('Açık hata önemi', 'Open defect severity')}</small><StackBar parts={['critical', 'high', 'medium', 'low'].map(k => ({key: k, label: label(k, language), value: d.severity_counts[k] ?? 0}))}/></div>
          </div>
        </Panel>
      </div>

      <Panel title={t('İlgilenmeniz gereken talepler', 'Your action queue')} action={<a href="#/requests">{t('Tüm talepler', 'All requests')} →</a>}><RequestTable items={d.action_queue}/></Panel>
      <div className="dashboard-grid wide-left">
        <Panel title={t('Son hareketler', 'Recent activity')}>{d.recent_activities.length ? <Timeline items={d.recent_activities}/> : <Empty title={t('Henüz hareket yok', 'No activity yet')}/>}</Panel>
        <Panel title={t('Bana atanan hatalar', 'My defects')}>{d.my_defects.length ? d.my_defects.map(x => <a className="task-card" key={x.id} href={'#/defects/' + x.id}><small>H-{x.id}</small><strong>{x.title}</strong><Badge value={x.status}/></a>) : <Empty title={t('Bekleyen hata atamanız yok', 'No pending defect assignments')} description={t('Size atanan hatalar burada görünür.', 'Defects assigned to you appear here.')}/>}</Panel>
      </div>
      <p className="live-footer"><span className="live-dot"/>{t('5 saniyede bir güncellenir', 'Updates every 5 seconds')} · {t('Son veri', 'Last update')}: {r.updated?.toLocaleTimeString(locale)}</p>
    </>
  })()}</Resource>
}
