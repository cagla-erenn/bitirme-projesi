import {useEffect, useRef, useState} from 'react'
import type {ReactNode} from 'react'
import {ApiError, requiredErrors} from './api'
import {useApp} from './context'
import type {FormDefinition} from './context'
import type {FormValues} from './types'

export const STATUS_TR: Record<string,string> = {new:'Yeni',analysis:'Analizde',development:'Geliştirmede',testing:'Testte',completed:'Tamamlandı',passed:'Geçti',failed:'Kaldı',blocked:'Engellendi',pending:'Çalıştırılmadı',stale:'Yeniden test gerekli',open:'Açık',retest:'Yeniden test bekliyor',closed:'Kapalı',missing:'Senaryo eksik',low:'Düşük',normal:'Normal',medium:'Orta',high:'Yüksek',critical:'Kritik',manager:'Yönetici',analyst:'Analist',developer:'Geliştirici',requester:'Talep sahibi'}
export const STATUS_EN: Record<string,string> = {new:'New',analysis:'In analysis',development:'In development',testing:'Testing',completed:'Completed',passed:'Passed',failed:'Failed',blocked:'Blocked',pending:'Not executed',stale:'Retest required',open:'Open',retest:'Awaiting retest',closed:'Closed',missing:'Case missing',low:'Low',normal:'Normal',medium:'Medium',high:'High',critical:'Critical',manager:'Manager',analyst:'Analyst',developer:'Developer',requester:'Requester'}
export function label(value: string, language='tr') {return (language==='tr'?STATUS_TR:STATUS_EN)[value] || value}
export function Badge({value}: {value: string}) {const {language}=useApp();return <span className={'badge badge-'+value}>{label(value,language)}</span>}
export function date(value: string | null | undefined, language='tr') {return value ? new Intl.DateTimeFormat(language==='tr'?'tr-TR':'en-GB',{day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'}).format(new Date(value)) : '—'}
export function Icon({name, size=20}: {name: string; size?: number}) {
  const paths: Record<string,ReactNode> = {
    dashboard:<><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></>,
    requests:<><path d="M8 3h8l4 4v14H4V3h4"/><path d="M14 3v5h6M8 12h8M8 16h5"/></>,
    defect:<><path d="M9 4l1-2h4l1 2M8 8h8v8a4 4 0 01-8 0V8zM3 9h5M16 9h5M3 15h5M16 15h5M6 21l3-3M18 21l-3-3M12 8v11"/></>,
    report:<><path d="M4 3v18h17M8 17v-5M13 17V7M18 17V4"/></>,
    users:<><circle cx="9" cy="7" r="3"/><path d="M3 21v-3a6 6 0 0112 0v3M16 4a3 3 0 010 6M17 14a5 5 0 014 5v2"/></>,
    search:<><circle cx="10" cy="10" r="6"/><path d="M15 15l6 6"/></>,
    plus:<path d="M12 4v16M4 12h16"/>,
    arrow:<path d="M4 12h16M14 6l6 6-6 6"/>,
    check:<path d="M5 12l4 4L20 5"/>,
    clock:<><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></>,
    refresh:<><path d="M20 7v5h-5M4 17v-5h5M5 7a8 8 0 0113-2l2 3M4 16l2 3a8 8 0 0013-2"/></>,
    logout:<><path d="M9 3H3v18h6M10 12h11M17 8l4 4-4 4"/></>,
    lock:<><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 018 0v4M12 14v3"/></>,
    close:<path d="M6 6l12 12M6 18L18 6"/>,
    download:<><path d="M12 3v12M7 10l5 5 5-5M4 17v4h16v-4"/></>,
    layers:<><path d="M12 3l10 5-10 5L2 8l10-5zM3 12l9 5 9-5M3 16l9 5 9-5"/></>
  }
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.requests}</svg>
}
export function Panel({title,action,children,className=''}:{title?:ReactNode;action?:ReactNode;children:ReactNode;className?:string}) {return <section className={'panel '+className}>{title&&<div className="panel-heading"><h2>{title}</h2>{action}</div>}{children}</section>}
export function Heading({eyebrow,title,description,actions}:{eyebrow?:string;title:string;description?:string;actions?:ReactNode}) {return <div className="page-heading"><div>{eyebrow&&<p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1>{description&&<p className="muted">{description}</p>}</div><div className="heading-actions">{actions}</div></div>}
export function Empty({title,description,action}:{title:string;description?:string;action?:ReactNode}) {return <div className="empty"><span className="empty-icon"><Icon name="layers" size={30}/></span><h3>{title}</h3>{description&&<p>{description}</p>}{action}</div>}
export function ErrorPanel({error,retry}:{error:Error;retry:()=>void}) {const {t}=useApp();return <div className="alert alert-error" role="alert"><strong>{t('Veri alınamadı','Unable to load data')}</strong><p>{error.message}</p><button className="button subtle" onClick={retry}>{t('Tekrar dene','Retry')}</button></div>}
export function Loading() {return <div className="loading" aria-label="Loading"><span className="spinner"/> <span>…</span></div>}
export function Metric({title,value,hint,icon,tone='teal'}:{title:string;value:ReactNode;hint:string;icon:string;tone?:string}) {return <div className={'metric metric-'+tone}><div className="metric-top"><span>{title}</span><span className="metric-icon"><Icon name={icon}/></span></div><div className="metric-value">{value}</div><p>{hint}</p></div>}
export function FormDialog({definition,onClose,onSaved}:{definition:FormDefinition;onClose:()=>void;onSaved:()=>void}) {
  const {t}=useApp();const ref=useRef<HTMLDialogElement>(null)
  const [values,setValues]=useState<FormValues>(()=>Object.fromEntries(definition.fields.map(f=>[f.key,definition.initial?.[f.key]||''])))
  const [busy,setBusy]=useState(false);const [error,setError]=useState<Error>();const [fields,setFields]=useState<Record<string,string[]>>({})
  useEffect(()=>{ref.current?.showModal();return()=>ref.current?.close()},[])
  const submit=async(e:React.FormEvent)=>{e.preventDefault();const invalid=requiredErrors(values,definition.fields);setFields(invalid);if(Object.keys(invalid).length)return;setBusy(true);setError(undefined)
    try {await definition.onSubmit(values);onSaved();onClose()} catch(e){setError(e as Error);if(e instanceof ApiError)setFields(e.fields)}finally{setBusy(false)}}
  return <dialog ref={ref} className="form-dialog" onCancel={e=>{if(busy)e.preventDefault();else onClose()}} aria-labelledby="dialog-title">
    <div className="dialog-heading"><div><p className="eyebrow">{t('KAYIT İŞLEMİ','RECORD ACTION')}</p><h2 id="dialog-title">{definition.title}</h2></div><button className="icon-button" aria-label={t('Kapat','Close')} onClick={onClose} disabled={busy}><Icon name="close"/></button></div>
    {definition.description&&<p className="dialog-description">{definition.description}</p>}
    <form onSubmit={submit} noValidate>
      {error&&<div className="alert alert-error" role="alert"><strong>{error instanceof ApiError&&error.status===409?t('Başka bir kullanıcı bu kaydı değiştirdi','This record was changed by another user'):t('Kayıt tamamlanamadı','Unable to save')}</strong><p>{error.message}</p>{error instanceof ApiError&&error.status===409&&<p>{t('Yazdığınız metin korunuyor. Formu kapatıp güncel kaydı inceleyerek yeniden deneyebilirsiniz.','Your input is preserved. Close the form, review the current record and try again.')}</p>}</div>}
      <div className="form-fields">{definition.fields.map(f=><label className={'field '+(f.type==='textarea'?'field-wide':'')} key={f.key}><span>{f.label}{f.required&&<em aria-hidden="true"> *</em>}</span>
        {f.type==='select'?<select aria-label={f.label} aria-required={f.required} name={f.key} value={values[f.key]} onChange={e=>setValues({...values,[f.key]:e.target.value})} aria-invalid={!!fields[f.key]}><option value="">{t('Seçiniz','Select')}</option>{f.options?.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select>:
         f.type==='textarea'?<textarea aria-label={f.label} aria-required={f.required} name={f.key} rows={4} maxLength={f.maxLength} value={values[f.key]} onChange={e=>setValues({...values,[f.key]:e.target.value})} aria-invalid={!!fields[f.key]}/>:
         <input aria-label={f.label} aria-required={f.required} name={f.key} type={f.type==='password'?'password':'text'} autoComplete={f.type==='password'?'new-password':undefined} maxLength={f.maxLength} value={values[f.key]} onChange={e=>setValues({...values,[f.key]:e.target.value})} aria-invalid={!!fields[f.key]}/>}
        {f.hint&&<small>{f.hint}</small>}{fields[f.key]&&<small className="field-error">{fields[f.key].join(' ')}</small>}
      </label>)}</div>
      <div className="dialog-footer"><span className="muted">{t('* Zorunlu alanlar','* Required fields')}</span><button type="button" className="button secondary" onClick={onClose} disabled={busy}>{t('Vazgeç','Cancel')}</button><button className="button primary" disabled={busy}>{busy?<span className="spinner"/>:<Icon name="check" size={17}/>} {t('Kaydet','Save')}</button></div>
    </form>
  </dialog>
}
