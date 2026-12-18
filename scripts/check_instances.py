"""Verify HTTPS, shared sessions and conflicts through two application processes.

Called only with an isolated empty DATABASE_URL by verify_postgres.py.
Requires a Caddy executable through CADDY_BIN. Never point it at user data.
"""
from concurrent.futures import ThreadPoolExecutor
import http.cookiejar
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPSHandler, HTTPCookieProcessor


ROOT=Path(__file__).resolve().parents[1]
PASSWORD='Ephemeral-instance-check-7nQ2!'


def main():
    if not os.environ.get('VERIFY_ISOLATED_DATABASE') or not os.environ.get('CADDY_BIN'):
        raise SystemExit('Run via verify_postgres.py with CADDY_BIN; only an isolated verification database is supported.')
    def port():
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));return sock.getsockname()[1]
    ports=[port(),port()];tls_port=port();base=f'https://localhost:{tls_port}'
    with tempfile.TemporaryDirectory(prefix='talep-instances-') as directory:
        temp=Path(directory);env={**os.environ,'DJANGO_DEBUG':'0','DJANGO_SECRET_KEY':'ephemeral-instance-verification-key-not-for-production','DJANGO_ALLOWED_HOSTS':'localhost,127.0.0.1','CSRF_TRUSTED_ORIGINS':base,'TRUST_PROXY':'1'}
        subprocess.run([sys.executable,'manage.py','migrate','--noinput'],cwd=ROOT/'backend',env=env,check=True,stdout=subprocess.DEVNULL)
        setup="from django.contrib.auth import get_user_model; from django.contrib.auth.models import Group; U=get_user_model(); g=Group.objects.get(name='analyst'); a=U.objects.create_user('instance_a',password='"+PASSWORD+"');a.groups.add(g);b=U.objects.create_user('instance_b',password='"+PASSWORD+"');b.groups.add(g)"
        subprocess.run([sys.executable,'manage.py','shell','-c',setup],cwd=ROOT/'backend',env=env,check=True,stdout=subprocess.DEVNULL)
        handles=[];servers=[]
        try:
            for index,p in enumerate(ports):
                log=(temp/f'backend-{index}.log').open('w');handles.append(log)
                servers.append(subprocess.Popen([sys.executable,'-m','gunicorn','config.wsgi:application','--bind',f'127.0.0.1:{p}','--workers','1','--threads','2','--access-logfile','-'],cwd=ROOT/'backend',env={**env,'INSTANCE_ID':f'verified-backend-{index+1}'},stdout=log,stderr=log))
            config=(ROOT/'deploy/Caddyfile').read_text().replace('{$DOMAIN:localhost}',base).replace('backend1:8000',f'127.0.0.1:{ports[0]}').replace('backend2:8000',f'127.0.0.1:{ports[1]}').replace('/srv',str(ROOT/'frontend/dist'))
            config='{\n admin off\n auto_https disable_redirects\n skip_install_trust\n}\n'+config
            config_path=temp/'Caddyfile';config_path.write_text(config)
            caddylog=(temp/'caddy.log').open('w');handles.append(caddylog)
            servers.append(subprocess.Popen([os.environ['CADDY_BIN'],'run','--config',str(config_path),'--adapter','caddyfile'],env={**env,'XDG_DATA_HOME':str(temp/'data'),'XDG_CONFIG_HOME':str(temp/'config')},stdout=caddylog,stderr=caddylog))
            cert=temp/'data/caddy/pki/authorities/local/root.crt'
            for _ in range(200):
                if cert.is_file():break
                if servers[-1].poll() is not None:raise RuntimeError('Caddy startup failed: '+(temp/'caddy.log').read_text()[-3000:])
                time.sleep(.1)
            context=ssl.create_default_context(cafile=str(cert));context.check_hostname=True
            def client():return build_opener(HTTPSHandler(context=context),HTTPCookieProcessor(http.cookiejar.CookieJar()))
            def send(opener,path,data=None,method=None,token=None,key=None):
                headers={'Accept':'application/json','Origin':base}
                if data is not None:headers['Content-Type']='application/json'
                if token:headers['X-CSRFToken']=token
                if key:headers['Idempotency-Key']=key
                request=Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
                try:
                    with opener.open(request,timeout=15) as response:return response.status,json.loads(response.read()),response.headers
                except HTTPError as error:return error.code,json.loads(error.read()),error.headers
            observed=set();opener=client()
            for _ in range(200):
                try:
                    status,body,_=send(opener,'/health/ready/')
                    if status==200:observed.add(body['instance'])
                    if len(observed)==2:break
                except Exception:time.sleep(.1)
            if len(observed)!=2:raise AssertionError('Both application instances must respond through TLS')
            def login(username):
                op=client();_,csrf,_=send(op,'/api/v1/auth/csrf/')
                status,data,_=send(op,'/api/v1/auth/login/',{'username':username,'password':PASSWORD},token=csrf['csrf_token'])
                assert status==200,(status,data)
                return op,data['csrf_token']
            a,at=login('instance_a');b,bt=login('instance_b')
            session_instances=set()
            for _ in range(6):
                status,data,_=send(a,'/api/v1/auth/me/');assert status==200;assert data['user']['username']=='instance_a';session_instances.add(data['instance'])
            assert len(session_instances)==2
            status,item,_=send(a,'/api/v1/requests/',{'title':'Two-server claim','description':'One person owns the stage','priority':'high'},token=at)
            assert status==201
            barrier=threading.Barrier(2)
            def claim(args):
                op,token=args;barrier.wait(timeout=10)
                return send(op,f"/api/v1/requests/{item['id']}/status/",{'status':'analysis','revision':item['revision']},token=token)[0]
            with ThreadPoolExecutor(max_workers=2) as pool:claims=list(pool.map(claim,[(a,at),(b,bt)]))
            assert sorted(claims)==[200,409],claims
            other,other_token=login('instance_a');barrier=threading.Barrier(2)
            def create(args):
                op,token=args;barrier.wait(timeout=10)
                response=send(op,'/api/v1/requests/',{'title':'One record','description':'Repeated from two instances','priority':'normal'},token=token,key='two-instance-create-key-12345')
                assert response[0]==201,response[:2]
                return response[1]['id']
            with ThreadPoolExecutor(max_workers=2) as pool:ids=list(pool.map(create,[(a,at),(other,other_token)]))
            assert ids[0]==ids[1]
            _,current,_=send(a,f'/api/v1/requests/{ids[0]}/')
            initial_revision=current['revision']
            barrier=threading.Barrier(2)
            def edit(args):
                op,token,title=args;barrier.wait(timeout=10)
                return send(op,f'/api/v1/requests/{ids[0]}/',{'title':title,'description':'Revision conflict','priority':'normal','revision':initial_revision},method='PATCH',token=token)[0]
            with ThreadPoolExecutor(max_workers=2) as pool:edits=list(pool.map(edit,[(a,at,'First tab'),(other,other_token,'Second tab')]))
            assert sorted(edits)==[200,409],edits
            out=ROOT/'docs/verification/instances';out.mkdir(parents=True,exist_ok=True)
            result={'passed':True,'tls_certificate_verified':True,'hostname_verified':True,'tls_scope':'localhost, Caddy internal CA trusted explicitly by test client; not a public certificate','instances':sorted(observed),'shared_session_on_both_instances':True,'simultaneous_claim_http_statuses':sorted(claims),'idempotent_create_same_id':True,'simultaneous_edit_http_statuses':sorted(edits)}
            (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('Two-instance HTTPS, shared-session and concurrency checks passed.')
        finally:
            for server in reversed(servers):server.terminate()
            for server in servers:
                try:server.wait(timeout=15)
                except subprocess.TimeoutExpired:server.kill();server.wait()
            for handle in handles:handle.close()


if __name__=='__main__':main()
