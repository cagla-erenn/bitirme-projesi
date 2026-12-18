"""Compile the project's JSON translation source to standard Django PO/MO catalogs.

Uses only the Python standard library; GNU gettext is not needed on Windows.
"""
import gettext
import io
import json
from pathlib import Path
import string
import struct

ROOT = Path(__file__).resolve().parent.parent
HEADER = 'Project-Id-Version: Requests and Tests V2\nLanguage: en\nContent-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\nPlural-Forms: nplurals=2; plural=(n != 1);\n'


def compile_catalog(messages):
    messages = {'': HEADER, **messages}
    keys = sorted(messages)
    ids = b''
    strings = b''
    id_table, string_table = [], []
    pool_start = 28 + 16 * len(keys)
    for key in keys:
        encoded = key.encode('utf-8')
        id_table.append((len(encoded), pool_start + len(ids)))
        ids += encoded + b'\0'
    for key in keys:
        encoded = messages[key].encode('utf-8')
        string_table.append((len(encoded), pool_start + len(ids) + len(strings)))
        strings += encoded + b'\0'
    header = struct.pack('<7I', 0x950412de, 0, len(keys), 28, 28 + 8 * len(keys), 0, 0)
    data = header + b''.join(struct.pack('<2I', *pair) for pair in id_table + string_table) + ids + strings
    parsed = gettext.GNUTranslations(io.BytesIO(data))
    for key in keys:
        assert parsed.gettext(key) == messages[key], key
    return data


def main():
    messages = json.loads((ROOT/'locale/en_messages.json').read_text(encoding='utf-8'))
    formatter = string.Formatter()
    for source, target in messages.items():
        assert target, source
        a = {field for _, field, _, _ in formatter.parse(source) if field is not None}
        b = {field for _, field, _, _ in formatter.parse(target) if field is not None}
        assert a == b, f'Translation placeholders differ: {source}'
    destination = ROOT/'locale/en/LC_MESSAGES'
    destination.mkdir(parents=True, exist_ok=True)
    po = '# Generated from locale/en_messages.json by tools/compile_languages.py\n'
    for source, target in {'': HEADER, **messages}.items():
        po += 'msgid '+json.dumps(source, ensure_ascii=False)+'\nmsgstr '+json.dumps(target, ensure_ascii=False)+'\n\n'
    (destination/'django.po').write_text(po, encoding='utf-8')
    (destination/'django.mo').write_bytes(compile_catalog(messages))
    print(f'Compiled {len(messages)} English translations.')


if __name__ == '__main__':
    main()
