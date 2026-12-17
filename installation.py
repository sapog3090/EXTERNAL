from pathlib import Path
import os
EXE='game_scarlett_master.exe'
def missing(p):
    p=Path(p)
    if p.is_dir():p=p/EXE
    if p.name.lower()!=EXE:return [EXE]
    absent=[]
    for f in [p,*(p.parent/n for n in ('common.rpf','data.rpf','levels.rpf'))]:
        try:
            if not f.is_file() or not f.stat().st_size or not os.access(f,os.R_OK):absent.append(f.name)
        except OSError:absent.append(f.name)
    return absent
def locate(p):
    p=Path(p)
    if p.is_dir():p=p/EXE
    return None if missing(p) else p
