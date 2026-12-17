#!/usr/bin/python
"""EXTERNAL quick play. Checking is the default, playing requires --play."""
import argparse,subprocess,sys
import engine,vault
from launchplan import engine_name,R,command,detect,diagnose,profiles,saved

def notice(text):
    try:
        subprocess.run(['notify-send','-a','EXTERNAL','--','EXTERNAL',text[:350]],timeout=2,check=False)
    except (OSError,subprocess.TimeoutExpired):
        print(text,file=sys.stderr)

def start(play=False):
    path=detect()
    values=saved.get('values',profiles['Больше FPS'])
    overlay=saved.get('overlay',False)
    version=saved.get('version','0.7.6')
    if not play:
        print(diagnose(path,values,overlay,version))
        return 0
    if not path:raise ValueError('Открой EXTERNAL и укажи папку GTA VI')
    args,env=command(path,values,overlay,True,version,saved)
    record={k:saved[k] for k in ('arena','inflate','workers','world','stream','async_gpu','benchmark') if k in saved}
    record.update(values=values,overlay=overlay,version=version)
    def prepare():
        backup=vault.snapshot()
        if backup:record['backup']=backup.name
    def event(kind,value):
        if kind=='started':notice('Запуск GTA VI · '+engine_name(version))
    result=engine.run(R,args,env,record,event,prepare)
    if result['code'] or result.get('fault') or not engine.logfile(R,result['id'],0).exists():
        notice(result['report'])
    return result['code']

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--play',action='store_true')
    args=parser.parse_args()
    try:sys.exit(start(args.play))
    except Exception as exc:
        if args.play:notice(str(exc))
        else:print(str(exc),file=sys.stderr)
        sys.exit(1)
