import {useState} from 'react'
import type {ReactNode} from 'react'
import {useApp, useResource} from './context'
import {API_BASE, write} from './api'
import {Badge, date, Empty, ErrorPanel, Heading, Icon, label, Loading, Metric, Panel} from './ui'
import {newRequest} from './forms'
import type {Activity, Dashboard, Page, Person, WorkRequest} from './types'

export function Resource({loading,error,retry,children}:{loading:boolean;error?:Error;retry:()=>void;children:ReactNode}) {
  if(error)return <ErrorPanel error={error} retry={retry}/>
  if(loading)return <Loading/>
  return <>{children}</>
}
export function RequestTable({items}:{items:WorkRequest[]}) {
  const {t,language,user}=useApp()
  if(!items.length)return <Empty title={t('Henüz bir talep yok','No requests yet')} description={t('Yeni bir talep oluşturarak iş akışını başlatın.','Create a request to begin the workflow.')}/>
  return <div className="table-scroll"><table><thead><tr><th>{t('İş talebi','Work request')}</th><th>{t('Durum','Status')}</th><th>{t('Öncelik','Priority')}</th><th>{t('Sorumlu','Owner')}</th><th>{t('Son güncelleme','Updated')}</th></tr></thead><tbody>{items.map(x=>{
    const owner=[x.analyst,x.assigned_to,x.assigned_tester,x.created_by].find(u=>u?.id===x.owner_id)
    return <tr key={x.id}><td><small className="record-id">İT-{x.id}</small><a className="record-title" href={'#/requests/'+x.id}>{x.title}</a></td><td><Badge value={x.status}/>{x.status==='development'&&x.development_started_at&&<small className="progress-note">{t('Çalışma sürüyor','In progress')}</small>}</td><td><Badge value={x.priority}/></td><td>{owner?.name||'—'}{x.owner_id===user.id&&<small className="owner-you">{t('Sizde','Assigned to you')}</small>}</td><td className="nowrap muted">{date(x.updated_at,language)}</td></tr>
  })}</tbody></table></div>
}
export function Pager({data,onPage}:{data:Page<unknown>;onPage:(page:number)=>void}) {const {t}=useApp();return <div className="pager"><span>{data.count} {t('kayıt','records')} · {t('Sayfa','Page')} {data.page}/{data.pages}</span><div><button className="button secondary small" disabled={data.page<=1} onClick={()=>onPage(data.page-1)}>←</button><button className="button secondary small" disabled={data.page>=data.pages} onClick={()=>onPage(data.page+1)}>→</button></div></div>}
export function Timeline({items}:{items:Activity[]}) {const {language}=useApp();return <ol className="timeline">{items.map(x=><li key={x.id}><span className="timeline-dot"/><div><div className="timeline-meta"><strong>{x.actor.name}</strong><time>{date(x.created_at,language)}</time></div>{x.request_id&&<a className="small-link" href={'#/requests/'+x.request_id}>İT-{x.request_id} · {x.request_title}</a>}<p>{x.message}</p></div></li>)}</ol>}

export function RequestsPage({query=''}:{query?:string}) {
  const app=useApp();const {t,language}=app;const initial=new URLSearchParams(query)
  const [search,setSearch]=useState(initial.get('search')||'');const [status,setStatus]=useState(initial.get('status')||'');const [priority,setPriority]=useState('');const [page,setPage]=useState(1)
  const params=new URLSearchParams({search,status,priority,page:String(page)});const r=useResource<Page<WorkRequest>>('requests/?'+params)
  return <><Heading eyebrow={t('TALEP YÖNETİMİ','REQUEST MANAGEMENT')} title={t('İş talepleri','Work requests')} description={t('İhtiyaçtan doğrulamaya kadar tüm işleri takip edin.','Follow each request from need to verification.')} actions={<><a className="button secondary" href={API_BASE+'requests/export/?'+params}><Icon name="download"/>{t('CSV indir','Export CSV')}</a>{app.user.role!=='developer'&&<button className="button primary" onClick={()=>newRequest(app)}><Icon name="plus"/>{t('Yeni talep','New request')}</button>}</>}/>
    <Panel><form className="filters" onSubmit={e=>e.preventDefault()}><label className="search-field"><Icon name="search"/><input aria-label={t('Talep ara','Search requests')} placeholder={t('Başlık, açıklama veya talep numarası…','Title, description or request number…')} value={search} onChange={e=>{setSearch(e.target.value);setPage(1)}}/></label><select aria-label={t('Durum filtresi','Status filter')} value={status} onChange={e=>{setStatus(e.target.value);setPage(1)}}><option value="">{t('Tüm durumlar','All statuses')}</option>{['new','analysis','development','testing','completed'].map(v=><option key={v} value={v}>{label(v,language)}</option>)}</select><select aria-label={t('Öncelik filtresi','Priority filter')} value={priority} onChange={e=>{setPriority(e.target.value);setPage(1)}}><option value="">{t('Tüm öncelikler','All priorities')}</option>{['high','normal','low'].map(v=><option key={v} value={v}>{label(v,language)}</option>)}</select></form>
    <Resource loading={r.loading} error={r.error} retry={r.refresh}>{r.data&&<><RequestTable items={r.data.results}/><Pager data={r.data} onPage={setPage}/></>}</Resource></Panel></>
}

export function UsersPage() {
  const app=useApp();const {t,language}=app;const [page,setPage]=useState(1);const r=useResource<Page<Person>>('users/?page='+page)
  const form=(person?:Person)=>app.openForm({title:person?t('Kullanıcıyı düzenle','Edit user'):t('Kullanıcı oluştur','Create user'),description:t('Rolü ve aktifliği değiştirmeden önce mevcut görev atamalarını kontrol edin.','Review current task assignments before changing a role or active status.'),fields:[{key:'username',label:t('Kullanıcı adı','Username'),required:true,maxLength:150},{key:'first_name',label:t('Ad','First name'),maxLength:150},{key:'last_name',label:t('Soyad','Last name'),maxLength:150},{key:'role',label:t('Rol','Role'),required:true,type:'select',options:['requester','analyst','developer','manager'].map(v=>({value:v,label:label(v,language)}))},{key:'is_active',label:t('Hesap durumu','Account status'),type:'select',required:true,options:[{value:'true',label:t('Aktif','Active')},{value:'false',label:t('Pasif','Inactive')}]},{key:'password',label:person?t('Yeni parola (boşsa değişmez)','New password (blank to keep)'):t('Parola','Password'),type:'password',required:!person,maxLength:128}],initial:person?{username:person.username,first_name:person.first_name,last_name:person.last_name,role:person.role,is_active:String(person.is_active)}:{role:'requester',is_active:'true'},onSubmit:async v=>{await write(person?`users/${person.id}/`:'users/',{...v,is_active:v.is_active==='true'},person?'PATCH':'POST');app.notify(t('Kullanıcı kaydedildi','User saved'))}})
  return <><Heading eyebrow={t('YÖNETİM','ADMINISTRATION')} title={t('Kullanıcılar ve roller','Users and roles')} actions={<button className="button primary" onClick={()=>form()}><Icon name="plus"/>{t('Yeni kullanıcı','New user')}</button>}/><Panel><Resource loading={r.loading} error={r.error} retry={r.refresh}>{r.data&&<><div className="table-scroll"><table><thead><tr><th>{t('Kullanıcı','User')}</th><th>{t('Rol','Role')}</th><th>{t('Durum','Status')}</th><th/></tr></thead><tbody>{r.data.results.map(x=><tr key={x.id}><td><strong>{x.name}</strong><small className="record-id">@{x.username}</small></td><td><Badge value={x.role}/></td><td>{x.is_active?t('Aktif','Active'):t('Pasif','Inactive')}</td><td><button className="button secondary small" onClick={()=>form(x)}>{t('Düzenle','Edit')}</button></td></tr>)}</tbody></table></div><Pager data={r.data} onPage={setPage}/></>}</Resource></Panel></>
}
