import argparse
import os
from pathlib import Path
import re
import secrets

parser=argparse.ArgumentParser(description='Create private deployment configuration without overwriting an existing file.')
parser.add_argument('--domain',default='localhost');args=parser.parse_args()
if not re.fullmatch(r'[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?',args.domain):parser.error('Use a hostname without protocol, port or path.')
path=Path(__file__).resolve().parents[1]/'.env'
content=f'DOMAIN={args.domain}\nDJANGO_SECRET_KEY={secrets.token_urlsafe(48)}\nPOSTGRES_PASSWORD={secrets.token_hex(32)}\n'
with path.open('x',encoding='utf-8') as handle:handle.write(content)
try:path.chmod(0o600)
except OSError:pass
print('.env created. Keep this file private; existing files are never overwritten.')
