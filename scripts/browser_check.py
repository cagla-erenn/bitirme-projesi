"""Isolated end-to-end browser verification; no user database is touched.

Install requirements-e2e.txt in the backend environment, then playwright install chromium.
Run: python scripts/browser_check.py [--browser /path/to/chromium] [--output docs/verification/browser]
"""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--browser');parser.add_argument('--output',default='docs/verification/browser');args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];out=(root/args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    backend_python=os.environ.get('BACKEND_PYTHON',sys.executable)
    with tempfile.TemporaryDirectory(prefix='talep-browser-') as directory:
        directory=Path(directory);credentials=directory/'accounts.txt'
        env={**os.environ,'DJANGO_DEBUG':'1','SQLITE_PATH':str(directory/'browser.sqlite3'),'DEMO_CREDENTIALS_PATH':str(credentials),'DJANGO_SECRET_KEY':'isolated-browser-verification-only-key'}
        env.pop('DATABASE_URL',None)
        for command in ('migrate','seed_demo'):
            subprocess.run([backend_python,'manage.py',command,'--noinput'] if command=='migrate' else [backend_python,'manage.py',command],cwd=root/'backend',env=env,check=True,stdout=subprocess.DEVNULL)
        # Account credentials stay in the temporary directory and are never logged.
        text=credentials.read_text(encoding='utf-8')
        def password(username):
            match=re.search(r'Kullanıcı adı = '+re.escape(username)+r' \| Parola = (\S+)',text)
            if not match:raise RuntimeError('Unable to parse generated demo account format')
            return match.group(1)
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base=f'http://127.0.0.1:{port}'
        log=(directory/'server.log').open('w')
        server=subprocess.Popen([backend_python,'manage.py','runserver',f'127.0.0.1:{port}','--noreload'],cwd=root/'backend',env=env,stdout=log,stderr=log)
        try:
            for _ in range(150):
                try:
                    with urllib.request.urlopen(base+'/health/ready/',timeout=1) as response:
                        if response.status==200:break
                except Exception:time.sleep(.1)
            else:raise RuntimeError('Backend did not become ready')
            from playwright.sync_api import sync_playwright,expect
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True,**({'executable_path':args.browser} if args.browser else {}))
                analyst=browser.new_context(viewport={'width':1440,'height':1000});page=analyst.new_page()
                errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
                def login(p,username):
                    p.goto(base+'/app/');p.get_by_label('Kullanıcı adı',exact=True).fill(username);p.get_by_label('Parola',exact=True).fill(password(username));p.get_by_role('button',name='Giriş yap',exact=True).click();expect(p.get_by_role('heading',name=re.compile('Merhaba'))).to_be_visible()
                login(page,'analist');expect(page.locator('.metric')).to_have_count(4);expect(page.locator('.metric-value').first).to_have_text('3');page.screenshot(path=str(out/'01-dashboard.png'),full_page=True,animations='disabled')
                page.get_by_role('link',name='İş talepleri',exact=True).first.click();page.get_by_role('link',name='[DEMO] Müşteri kaydında e-posta zorunluluğu',exact=True).click()
                expect(page.get_by_role('heading',name='[DEMO] Müşteri kaydında e-posta zorunluluğu',exact=True)).to_be_visible()
                page.get_by_role('link',name=re.compile('TS-1')).click();expect(page.get_by_role('heading',name='E-posta boşken kaydetme',exact=True)).to_be_visible()
                page.get_by_role('link',name='TÇ-1',exact=True).click();expect(page.get_by_text('DEĞİŞTİRİLEMEZ TEST KAYDI',exact=False)).to_be_visible()
                page.goto(base+'/app/#/defects/1');expect(page.get_by_role('heading',name='Boş e-posta ile kayıt yapılabiliyor')).to_be_visible()
                developer=browser.new_context(viewport={'width':1440,'height':1000});dev=developer.new_page();login(dev,'gelistirici');dev.goto(base+'/app/#/defects/1')
                dev.get_by_role('button',name='Düzeltme bildir',exact=True).click();dev.get_by_label('Ne değişti? Nasıl doğrulanmalı?').fill('Demo provası: boş e-posta için zorunluluk kontrolü eklendi.');dev.get_by_role('button',name='Kaydet',exact=True).click();expect(dev.get_by_text('Yeniden test bekliyor',exact=True).first).to_be_visible()
                page.reload();page.get_by_role('button',name='Yeniden test sonucu kaydet',exact=True).click();page.get_by_label('Test sonucu',exact=True).select_option('passed');page.get_by_label('Gerçekleşen sonuç',exact=True).fill('Demo provası: boş e-posta kaydı engellendi ve uyarı göründü.');page.get_by_role('button',name='Kaydet',exact=True).click();expect(page.get_by_text('DEĞİŞTİRİLEMEZ TEST KAYDI',exact=False)).to_be_visible()
                page.goto(base+'/app/#/requests/1');page.get_by_role('button',name='Tamamlandı',exact=False).first.click();page.get_by_role('button',name='Kaydet',exact=True).click();expect(page.locator('.record-badges').get_by_text('Tamamlandı',exact=True)).to_be_visible()
                page.get_by_role('button',name='Düzenle',exact=True).first.click();page.get_by_label('Kabul kriterleri',exact=True).fill('E-posta girilmeden müşteri kaydı oluşturulamaz. Boşluklardan oluşan e-posta da reddedilir.');page.get_by_role('button',name='Kaydet',exact=True).click()
                page.get_by_role('link',name='İzlenebilirlik',exact=True).click();expect(page.get_by_text('Yeniden test gerekli',exact=True).first).to_be_visible();expect(page.get_by_text('Açık',exact=True)).to_be_visible();page.screenshot(path=str(out/'02-stale-and-reopened.png'),full_page=True)
                page.goto(base+'/app/#/requests/1');page.get_by_role('button',name='Tamamlandı',exact=False).first.click();page.get_by_role('button',name='Kaydet',exact=True).click();expect(page.get_by_role('alert')).to_be_visible();page.screenshot(path=str(out/'03-completion-rejected.png'),full_page=True);page.get_by_role('button',name='Vazgeç',exact=True).click()
                # New request is entered through the same UI; no static fixtures are used for the saved content.
                page.goto(base+'/app/#/requests');page.get_by_role('button',name='Yeni talep',exact=True).click();page.get_by_label('Talep başlığı',exact=True).fill('Tarayıcıdan dinamik kayıt');page.get_by_label('Talep açıklaması',exact=True).fill('E2E sırasında oluşturulan yeni içerik.');page.get_by_role('button',name='Kaydet',exact=True).click();expect(page.get_by_role('heading',name='Tarayıcıdan dinamik kayıt',exact=True)).to_be_visible();page.get_by_role('button',name='Analizi üstlen',exact=True).click();page.get_by_role('button',name='Kaydet',exact=True).click();expect(page.locator('.record-badges').get_by_text('Analizde',exact=True)).to_be_visible()
                page.set_viewport_size({'width':390,'height':844});page.wait_for_function("document.querySelector('.sidebar').getBoundingClientRect().right <= 0");page.screenshot(path=str(out/'04-mobile-request.png'),full_page=True,animations='disabled')
                overflow=page.evaluate('document.documentElement.scrollWidth > innerWidth')
                if overflow:raise AssertionError('Mobile page overflows the viewport')
                if errors:raise AssertionError(errors)
                (out/'result.json').write_text(json.dumps({'passed':True,'browser_version':browser.version,'checks':['login','live dashboard','request-case-execution navigation','person-specific developer fix','linked passing retest','completion','requirement change invalidates result','closed defect reopens','completion rejected','dynamic request creation','analysis claim','mobile viewport without overflow','no JavaScript page errors']},ensure_ascii=False,indent=2)+'\n')
                browser.close();print('Browser end-to-end checks passed.')
        finally:server.terminate();server.wait(timeout=10);log.close()


if __name__=='__main__':main()
