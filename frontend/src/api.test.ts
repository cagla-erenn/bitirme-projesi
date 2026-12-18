import {beforeAll,afterEach,describe,expect,it,vi} from 'vitest'

vi.stubGlobal('localStorage',{getItem:()=>null})
const {api,write,ApiError,requiredErrors}=await import('./api')
afterEach(()=>vi.unstubAllGlobals())

describe('API safety at the UI boundary',()=>{
  it('rejects whitespace in required fields without rejecting optional empty text',()=>{
    expect(requiredErrors({title:'   ',note:''},[{key:'title',required:true},{key:'note'}])).toEqual({title:['Bu alan zorunludur.']})
  })
  it('sends the rotated CSRF token with session cookies',async()=>{
    const fetcher=vi.fn().mockResolvedValueOnce(new Response(JSON.stringify({csrf_token:'rotated-token'}))).mockResolvedValueOnce(new Response(JSON.stringify({ok:true})))
    vi.stubGlobal('fetch',fetcher)
    await api('auth/csrf/');await api('requests/',{method:'POST',body:'{}'})
    expect(fetcher.mock.calls[1][1].credentials).toBe('include')
    expect(fetcher.mock.calls[1][1].headers.get('X-CSRFToken')).toBe('rotated-token')
  })
  it('preserves conflict status and field errors for the form',async()=>{
    vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(JSON.stringify({error:{code:'conflict',message:'Record changed',fields:{revision:['Stale']}}}),{status:409})))
    await expect(api('requests/1/')).rejects.toMatchObject({status:409,code:'conflict',fields:{revision:['Stale']}})
  })
  it('reuses the idempotency key when the response is lost',async()=>{
    const fetcher=vi.fn().mockRejectedValueOnce(new TypeError('Connection lost')).mockResolvedValueOnce(new Response(JSON.stringify({id:1})))
    vi.stubGlobal('fetch',fetcher)
    await expect(write('requests/',{title:'Test'})).rejects.toThrow('Connection lost')
    await write('requests/',{title:'Test'})
    expect(fetcher.mock.calls[0][1].headers.get('Idempotency-Key')).toBe(fetcher.mock.calls[1][1].headers.get('Idempotency-Key'))
  })
})
