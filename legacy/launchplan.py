"""Shared launch plan for the GUI and headless checks."""
import os,json,shutil,engine
from pathlib import Path as P
R=P(__file__).resolve().parent
H=P.home()
B=R/'runtime'
state=R/'profile.json'
def read(p):
 try:return json.loads(p.read_text())
 except (ValueError,OSError):return {}
settings=read(H/'.config/vodka/launcher-config.json')
conf=settings.get('linux') if isinstance(settings,dict) else {}
if not isinstance(conf,dict):conf={}
if not isinstance(conf.get('proton'),str) or not (P(conf['proton'])/'proton').is_file():
 candidates=sorted((H/'.local/share/Steam/compatibilitytools.d').glob('GE-Proton*/proton'),key=lambda f:f.stat().st_mtime,reverse=True)
 conf['proton']=str(candidates[0].parent) if candidates else ''
saved=engine.profile(state)
exe='game_scarlett_master.exe'
from installation import locate,missing
def valid(p):
 return p.name.lower()==exe and locate(p) is not None
def detect():
 for s in [saved.get('game',''),conf.get('gameFile','')]:
  if isinstance(s,str) and valid(P(s)):return s
 return ''
def engine_name(v):
 return 'EXTERNAL '+v if v=='Core 0.1' else 'VODKA '+v
versions={'Core 0.1':R/'runtime-core','0.7.7':R/'runtime077','0.7.6':B,'0.7.3':H/'Games/VODKA-0.7.3/vodka'}
profiles={'Больше FPS':[40,25,25,0,60],'Баланс':[60,40,40,1,60],'Детали':[80,65,65,3,60]}
keys=['DRAW_SCALE','CROWD_DENSITY','TRAFFIC_DENSITY','UPSCALER_SCALE','FRAME_RATE']
scales=['0.333333','0.5','0.58','0.666667']
def storage(cpus,free_gib):
 # Adapted from AMER 5.2.7 (GPLv3), see NOTICES.txt.
 return min(4,max(2,cpus//3)),next(size for threshold,size in [(22,12),(14,6),(10,4),(6,2),(0,0)] if free_gib>=threshold)
def command(path,vals,overlay,preview,version="0.7.6",options=None):
 options=saved if options is None else options
 if not engine.good(options):raise ValueError('Проверь настройки запуска')
 if not engine.good({'values':vals,'version':version,'overlay':overlay}):raise ValueError('Некорректный профиль запуска')
 B=versions[version]
 if not valid(P(path)):raise ValueError('Выбери файл '+exe)
 proton=conf.get('proton','')
 if not (P(proton)/'proton').is_file():raise ValueError('GE-Proton не найден')
 env={k:v for k,v in os.environ.items() if not k.startswith('LARP_')}
 env.update(PROTONPATH=proton,VODKA_RUNNER='proton',WINEPREFIX=str(H/'.local/share/vodka/proton'),PROTON_ENABLE_NVAPI='1')
 opts=dict(LOG='info',DLSS_PATH=B/'dlss',STREAMLINE_DIR=B/'streamline',MNK_BINDINGS=H/'.config/vodka/bindings.ini',UPSCALER='dlss',DLSS_PRESET='K',FRAME_GENERATION='off',ASYNC_COMPUTE=1,LAZY_PIPELINES=1,PIPELINE_WORKERS=6,SUBRENDER_WORKERS=8,LAZY_DRAWN_REPLAY=1,PRELOAD_NO_DEPTH='auto',WARM_SIBLINGS=1,CUT_PSO_PRELOAD=1,PERF_OVERLAY=int(overlay))
 opts['ASYNC_COMPUTE']=int(options.get('async_gpu',True))
 opts['NO_MODS']=1
 env.pop('EXTERNAL_SHADER_BURST',None)
 if version=='Core 0.1':
  if options.get('workers',6)==0:env['EXTERNAL_SHADER_BURST']='1'
  env['EXTERNAL_PACING']='adaptive'
  opts.update(SUBMIT_AHEAD=1,TEXTURE_DETAIL='full')
 if options.get('workers',6):opts['PIPELINE_WORKERS']=options.get('workers',6)
 else:opts.pop('PIPELINE_WORKERS')
 if version in ('0.7.7','Core 0.1') and options.get('world'):opts['IN_WORLD_PIPELINE_WORKERS']=options['world']
 if version in ('0.7.7','Core 0.1'):
  for key,setting in [('arena','ARENA_KEEP'),('inflate','INFLATE_CACHE_MB')]:
   if options.get(key,-1)>=0:opts[setting]=options[key]
 if version in ('0.7.7','Core 0.1') and options.get('stream'):
  cache=P(env.get('XDG_CACHE_HOME',''))
  if not cache.is_absolute():cache=H/'.cache'
  cache=cache/'vodka'/'dstorage'
  while not cache.exists():cache=cache.parent
  opts['DSTORAGE_WORKERS'],opts['DSTORAGE_CACHE_GB']=storage(len(os.sched_getaffinity(0)),shutil.disk_usage(cache).free>>30)
 opts.update(zip(keys,[str(n)+'%' for n in vals[:3]]+[scales[vals[3]],vals[4]]))
 env.update({'LARP_'+k:str(v) for k,v in opts.items()})
 import catalog
 env.update(catalog.environment(version))
 return ['bash',str(B/'linux/run.sh')]+(['--print-env'] if preview else [])+[path,'--','--console','series-s'],env

def diagnose(path,vals,overlay,version):
    base=versions[version]
    required=['vodka.exe','linux/run.sh','linux/common.sh','dlss/nvngx_dlss.dll',
              'streamline/sl.reflex.dll','d3dcompiler_47.dll','SDL3.dll']
    problems=[n for n in required if not (base/n).is_file()]
    if not shutil.which('umu-run'):problems.append('umu-run')
    if not (H/'.config/vodka/bindings.ini').is_file():problems.append('bindings.ini')
    if not valid(P(path)):problems.extend(missing(P(path)) if path else [exe])
    if problems:raise RuntimeError('Не найдены компоненты: '+', '.join(problems))
    args,env=command(path,vals,overlay,True,version)
    engine.check(args,env)
    return engine_name(version)+' · Proton, DLSS, Steam/umu и основные файлы игры доступны'

def check_bindings(output):
 import re
 bound=re.findall(r'^bound\s+([^:\r\n]+):[^\r\n]*? (\d+) missing',output,re.M)
 if 'not executing (pass --execute to start the title)' not in output or not any(name==exe for name,_ in bound):
  raise RuntimeError('Proton не подтвердил загрузку EXE и остановку до старта игры')
 missing=[name for name,count in bound if int(count)]
 if missing:raise RuntimeError('Не все импорты разрешены в '+', '.join(missing))
 return len(bound)

def probe(path,options):
 """Run VODKA 0.7.7 import binding without entering the title."""
 import subprocess,time,tempfile
 if options['version'] not in ('0.7.7','Core 0.1'):raise ValueError('Проверка импортов доступна в 0.7.7')
 with engine.lease(R),tempfile.TemporaryDirectory(dir=R,prefix='.probe-') as name:
  if engine.game_alive():raise RuntimeError('Сначала закрой игру')
  args,env=command(path,options['values'],False,True,options['version'],options)
  root=P(name)
  shutil.copytree(env['WINEPREFIX'],root/'prefix',symlinks=True)
  env.update(WINEPREFIX=str(root/'prefix'),LARP_LINUX_DATA=str(root/'data'),LARP_LINUX_CACHE=str(root/'cache'),LARP_LOG_FILE=str(root/'probe.log'),UMU_RUNTIME_UPDATE='0')
  args.insert(2,'--dry-run')
  cwd=engine.check(args,env)
  args.remove('--print-env')
  start=time.monotonic()
  result=subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90,text=True,errors='replace')
  if result.returncode:raise RuntimeError('Proton: '+result.stdout[-220:])
  count=check_bindings(result.stdout)
  return f'Proton • {count} модулей за {time.monotonic()-start:.2f} с • все импорты найдены. Игра не запускалась'

if __name__=='__main__':
    import sys,pulse
    failed=False
    for v in versions:
        try:
            print(diagnose(detect(),saved.get('values',profiles['Больше FPS']),saved.get('overlay',False),v))
        except Exception as exc:
            failed=True;print(v,str(exc),file=sys.stderr)
    print(pulse.previous_cache() or 'В предыдущем журнале нет данных о кэше')
    sys.exit(int(failed))
