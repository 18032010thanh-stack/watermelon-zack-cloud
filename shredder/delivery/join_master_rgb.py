#!/usr/bin/env python3
"""Join and verify the two unmodified RGB master parts using Python 3."""
from pathlib import Path
import hashlib, json, os, sys
BASE=Path(__file__).resolve().parent

def filehash(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    manifest=json.loads((BASE/'SHREDDER_RGB_MASTER_PARTS.json').read_text(encoding='utf-8'))
    dest=BASE/manifest['master_file']
    if dest.exists():
        if dest.stat().st_size==manifest['master_bytes'] and filehash(dest)==manifest['master_sha256']:
            print('File master da ton tai va da duoc kiem tra chinh xac. Khong ghi de.');return
        raise RuntimeError('File dich da ton tai nhung khong trung khop. Khong ghi de; hay chuyen file do sang noi khac.')
    for part in manifest['parts']:
        p=BASE/part['file']
        if p.name!=part['file'] or not p.is_file() or p.stat().st_size!=part['bytes']:
            raise RuntimeError('Thieu hoac sai kich thuoc: '+part['file'])
    temp=BASE/(manifest['master_file']+'.partial')
    if temp.exists():raise RuntimeError('File .partial da ton tai. Kiem tra va doi ten file do truoc khi chay lai.')
    allhash=hashlib.sha256();written=0
    try:
        with temp.open('xb') as output:
            for part in manifest['parts']:
                h=hashlib.sha256()
                with (BASE/part['file']).open('rb') as source:
                    for block in iter(lambda:source.read(4*1024*1024),b''):
                        output.write(block);h.update(block);allhash.update(block);written+=len(block)
                if h.hexdigest()!=part['sha256']:raise RuntimeError('Part bi loi: '+part['file'])
        if written!=manifest['master_bytes'] or allhash.hexdigest()!=manifest['master_sha256']:
            raise RuntimeError('File ghep khong trung SHA-256 cua master')
        if dest.exists():raise RuntimeError('File dich vua duoc tao boi chuong trinh khac; khong ghi de')
        # Hard-link creation is atomic and never overwrites a newly created destination.
        os.link(temp,dest);temp.unlink()
    except BaseException:
        if temp.exists():temp.unlink()
        raise
    print('DA GHEP VA KIEM TRA SHA-256 THANH CONG: '+dest.name)
    print('2508 khung hinh RGB va toan bo AAC giu nguyen; khong nen lai.')
if __name__=='__main__':
    try:main()
    except Exception as e:print('LOI: '+str(e),file=sys.stderr);sys.exit(1)
