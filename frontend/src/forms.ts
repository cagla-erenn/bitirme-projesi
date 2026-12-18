import type {AppContextType, Field} from './context'
import {write, integer} from './api'
import {navigate} from './hooks'
import {label} from './ui'
import type {RequestDetail, WorkRequest, Requirement, TestCase, Execution, Defect} from './types'

const text=(key:string,label:string,required=true,type:Field['type']='text',maxLength=150):Field=>({key,label,required,type,maxLength})
export function newRequest(app:AppContextType) {
  const {t}=app
  app.openForm({title:t('Yeni iş talebi','New work request'),description:t('İhtiyacı ve beklenen değişikliği açıklayın. Talep Yeni durumunda oluşturulur.','Describe the need and expected change. The request starts in New.'),
    fields:[text('title',t('Talep başlığı','Title')),text('description',t('Talep açıklaması','Description'),true,'textarea',20000),
      {key:'priority',label:t('Öncelik','Priority'),type:'select',required:true,options:['low','normal','high'].map(v=>({value:v,label:label(v,app.language)}))}],initial:{priority:'normal'},
    onSubmit:async values=>{const result=await write<WorkRequest>('requests/',values);app.notify(t('Talep oluşturuldu','Request created'));navigate('/requests/'+result.id)}})
}
export function editRequest(app:AppContextType,item:RequestDetail) {
  const {t}=app;const advanced=['analyst','manager'].includes(app.user.role)
  const fields:Field[]=[text('title',t('Başlık','Title')),text('description',t('Açıklama','Description'),true,'textarea',20000),
    {key:'priority',label:t('Öncelik','Priority'),type:'select',required:true,options:['low','normal','high'].map(v=>({value:v,label:label(v,app.language)}))}]
  if(advanced) fields.push({key:'assigned_to',label:t('Atanan geliştirici','Assigned developer'),type:'select',options:app.developers.map(u=>({value:String(u.id),label:u.name}))},
    {key:'assigned_tester',label:t('Test sorumlusu','Assigned tester'),type:'select',options:app.assignees.filter(u=>['analyst','manager'].includes(u.role)).map(u=>({value:String(u.id),label:u.name}))},
    ...[['objective',t('Amaç','Objective')],['in_scope',t('Kapsam içi','In scope')],['out_of_scope',t('Kapsam dışı','Out of scope')],['business_rules',t('İş kuralları','Business rules')],['assumptions',t('Varsayımlar','Assumptions')],['dependencies',t('Bağımlılıklar','Dependencies')],['risks',t('Riskler ve önlemler','Risks and mitigations')]].map(([key,label])=>text(key,label,false,'textarea',10000)))
  app.openForm({title:t('Talep ve analiz düzenle','Edit request and analysis'),description:t('Amaç, kapsam içi ve geliştirici ataması geliştirme aşamasına geçiş için gereklidir. İçerik değişiklikleri eski test sonuçlarının güncelliğini etkiler.','Objective, in-scope and a developer are required for development. Content changes invalidate affected results.'),
    fields,initial:{...Object.fromEntries(fields.map(f=>[f.key,String((item as unknown as Record<string,unknown>)[f.key]||'')])),assigned_to:String(item.assigned_to?.id||''),assigned_tester:String(item.assigned_tester?.id||'')},
    onSubmit:async values=>{await write('requests/'+item.id+'/',{...values,...(advanced?{assigned_to:integer(values.assigned_to),assigned_tester:integer(values.assigned_tester)}:{}),revision:item.revision},'PATCH');app.notify(t('Talep güncellendi','Request updated'))}})
}
export function requirementForm(app:AppContextType,requestId:number,req?:Requirement) {
  const {t}=app
  app.openForm({title:req?t('Gereksinimi düzenle','Edit requirement'):t('Gereksinim ekle','Add requirement'),fields:[text('title',t('Başlık','Title')),text('description',t('Açıklama','Description'),true,'textarea',20000),text('acceptance_criteria',t('Kabul kriterleri','Acceptance criteria'),true,'textarea',10000)],
    initial:req?{title:req.title,description:req.description,acceptance_criteria:req.acceptance_criteria}:{},
    onSubmit:async values=>{await write(req?`requirements/${req.id}/`:`requests/${requestId}/requirements/`,{...values,...(req?{version:req.version}:{})},req?'PATCH':'POST');app.notify(t('Gereksinim kaydedildi','Requirement saved'))}})
}
export function caseForm(app:AppContextType,req:{id:number;version:number},testCase?:TestCase) {
  const {t}=app
  app.openForm({title:testCase?t('Senaryoyu düzenle','Edit test case'):t('Test senaryosu ekle','Add test case'),fields:[text('title',t('Senaryo başlığı','Title')),text('preconditions',t('Ön koşullar','Preconditions'),false,'textarea',10000),text('steps',t('Test adımları — her satıra bir adım','Test steps — one step per line'),true,'textarea',20000),text('expected_result',t('Beklenen sonuç','Expected result'),true,'textarea',10000)],
    initial:testCase?{title:testCase.title,preconditions:testCase.preconditions,steps:testCase.steps,expected_result:testCase.expected_result}:{},
    onSubmit:async values=>{const result=await write<TestCase>(testCase?`cases/${testCase.id}/`:`requirements/${req.id}/cases/`,{...values,requirement_version:req.version,...(testCase?{version:testCase.version}:{})},testCase?'PATCH':'POST');app.notify(t('Senaryo kaydedildi','Test case saved'));if(!testCase)navigate('/cases/'+result.id)}})
}
export function executionForm(app:AppContextType,testCase:TestCase,defect?:Defect) {
  const {t}=app
  app.openForm({title:defect?t(`H-${defect.id}: Yeniden test sonucu`,`H-${defect.id}: Retest result`):t('Test sonucu kaydet','Record test result'),description:t('Testi hedef uygulamada uyguladıktan sonra gerçek gözleminizi yazın. Her kayıt, test anındaki sürümleri ve içeriği korur.','Apply the test in the target application, then record your observation. Every execution preserves the tested versions and content.'),
    fields:[{key:'result',label:t('Test sonucu','Result'),type:'select',required:true,options:['passed','failed','blocked'].map(v=>({value:v,label:label(v,app.language)}))},text('environment',t('Test ortamı','Environment'),true,'text',120),text('actual_result',t('Gerçekleşen sonuç','Actual result'),true,'textarea',20000)],initial:{environment:'Yerel test'},
    onSubmit:async values=>{const result=await write<Execution>(`cases/${testCase.id}/executions/`,{...values,case_version:testCase.version,requirement_version:testCase.requirement_version,...(defect?{defect_id:defect.id,fix_attempt:defect.fix_attempt}:{})});app.notify(t('Test sonucu kaydedildi','Test result recorded'));navigate('/executions/'+result.id)}})
}
export function defectForm(app:AppContextType,run:Execution) {
  const {t}=app
  app.openForm({title:t('Hata kaydı oluştur','Create defect'),fields:[text('title',t('Hata başlığı','Title')),text('description',t('Açıklama ve tekrar adımları','Description and reproduction steps'),true,'textarea',20000),
    {key:'severity',label:t('Önem derecesi','Severity'),type:'select',required:true,options:['low','medium','high','critical'].map(v=>({value:v,label:label(v,app.language)}))},
    {key:'assigned_to',label:t('Geliştirici','Developer'),type:'select',options:app.developers.map(u=>({value:String(u.id),label:u.name}))}],initial:{severity:'medium'},
    onSubmit:async values=>{const result=await write<Defect>(`executions/${run.id}/defects/`,{...values,assigned_to:integer(values.assigned_to)});app.notify(t('Hata oluşturuldu','Defect created'));navigate('/defects/'+result.id)}})
}
