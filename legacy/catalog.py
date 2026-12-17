"""Built-ins and pinned downloads. Native mods require separate consent."""
import hashlib,json,os,urllib.request
from pathlib import Path
import engine
ROOT=Path(__file__).resolve().parent
NATIVE={
 'gta-vi-achievements-a8a1d0':('https://github.com/Sumo1433/SumoNoir-Achievements/releases/download/v3.2.0/Achievements.dll', 2665472, '94c71b8af22d12e646711d6f0393858861db40ce66957f572eeabf21513e64d1'),
 'fp-drivecam-68117f':('https://github.com/reqlay/fp-drivecam/releases/download/v0.6.0/fp_drivecam.dll', 327680, 'f872ffc333ea87acfabc0f34a40b33d846a8a276cd4ad701f4e9cc9bf1ff0b6f'),
 'gta-vi-spotify-radio-f21020':('https://github.com/c4k3ss/GTA-VI-Spotify-Radio/releases/download/v0.3.2/vi_radio.asi', 1083904, '8510533289918768a911b9487e6780fde51fd7ffdfced9f2191b7fa31a23bcd6'),
}

def auto():
 return engine.read(ROOT/'native-consent.json')=={'policy':'pinned-v1'}

def set_auto(on):
 with engine.lease(ROOT):
  engine.atomic(ROOT/'native-consent.json',json.dumps({'policy':'pinned-v1'} if on else {}).encode())

def payload(key):
 return ROOT/'native-cache'/(NATIVE[key][2]+'.bin')

def verify_native(key,data):
 _,size,digest=NATIVE[key]
 if len(data)!=size or not data.startswith(b'MZ') or hashlib.sha256(data).hexdigest()!=digest:
  raise ValueError('Файл мода не совпадает с релизом. Установка отменена.')

def download(key):
 from urllib.parse import urlsplit
 url,size,_=NATIVE[key]
 with urllib.request.urlopen(url,timeout=18) as res:
  u=urlsplit(res.url)
  if u.scheme!='https' or u.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
   raise ValueError('Неизвестный источник файла')
  data=res.read(size+1)
 verify_native(key,data)
 return data

def stage(env,session,runtime):
 # Only called under the game lease, never in preview or during installation.
 env['LARP_NO_MODS']='1';env.pop('LARP_MODS_DIR',None)
 if not auto():return
 keys=sorted(k for k,(active,_) in read()['now'].items() if active and k in NATIVE)
 if not keys:return
 extra=runtime/'mods'
 if extra.is_symlink() or (extra.exists() and any(p.suffix.lower() in ('.dll','.asi') for p in extra.iterdir())):
  raise ValueError('В runtime077/mods есть сторонние файлы. Отключи автоустановку для запуска без них.')
 files={}
 for key in keys:
  path=payload(key);url,size,digest=NATIVE[key]
  if path.is_symlink() or not path.is_file() or path.stat().st_size!=size:raise ValueError('Переустанови мод '+key)
  data=path.read_bytes();verify_native(key,data)
  files[url.rsplit('/',1)[1]]=data
 folder=session/'mods';folder.mkdir(mode=0o700,parents=True,exist_ok=False)
 for name,data in files.items():engine.atomic(folder/name,data)
 env.update(LARP_NO_MODS='0',LARP_MODS_DIR=str(folder),EXTERNAL_NATIVE=','.join(NATIVE[k][2] for k in keys))

ITEMS={
 'wide':('VI-Ultrawide','Экран','Адаптация для широких экранов • outcome, встроено в VODKA',{'ULTRAWIDE':'1'}),
 'clean':('Чистый кадр','Экран','Убирает виньетку, затемнение по краям и размытие глубины.',{'VIGNETTE':'0','DARK_EDGES':'0','DEPTH_OF_FIELD':'0'}),
 'cinema':('Оптика камеры','Экран','Возвращает виньетку и глубину резкости.',{'VIGNETTE':'1','DEPTH_OF_FIELD':'1'}),
 'heat':('Без марева','Экран','Убирает дрожание воздуха над горячими поверхностями.',{'HEAT_HAZE':'0'}),
 'neon':('Vice Pink','DualSense','Розовая подсветка геймпада.',{'DS_LIGHTBAR':'#FF498E'}),
 'blackout':('Без подсветки','DualSense','Выключает световую панель контроллера.',{'DS_LIGHTBAR':'off'}),
 'soft':('Мягкие курки','DualSense','Слабое сопротивление адаптивных курков.',{'DS_TRIGGER_STRENGTH':'weak'}),
 'free':('Свободные курки','DualSense','Отключает сопротивление адаптивных курков.',{'DS_TRIGGER_STRENGTH':'off'}),
 'quiet':('Без тактильных эффектов','DualSense','Отключает тактильную отдачу от игрового аудио.',{'DS_HAPTICS':'0'}),
 'cursor':('Скрывать указатель','Ввод','Убирает курсор при переходе на геймпад.',{'HIDE_PAD_CURSOR':'1'}),
 'pad':('SDL GameControllerDB','Ввод','Раскладки геймпадов • mdqinc на GitHub, лицензия zlib.',{})}
PINS=[('060d36025027e37b56bf84bb7d98c3cda66c1bdf','d486c62b3a502ee7ba58ab0dddde4020f9d247182883f694352c8bf93cd536cd'),
 ('62f31b6f3604c236f4f96e1925d377ab6f2da382','1eff692160061c696c63f894e0d4e8e8472278cea1bf15a639dc02005900d250')]
def verify(data,index):
 if hashlib.sha256(data).hexdigest()!=PINS[index][1]:raise ValueError('Хеш базы SDL не совпал. Установка отменена')
def fetch(index):
 url='https://raw.githubusercontent.com/mdqinc/SDL_GameControllerDB/'+PINS[index][0]+'/gamecontrollerdb.txt'
 with urllib.request.urlopen(url,timeout=12) as res:
  if res.url!=url:raise ValueError('Неожиданное перенаправление')
  data=res.read(700001)
 verify(data,index)
 return data
def read():
 path=ROOT/'mods.json'
 data=engine.read(path) if path.exists() else {'now':{},'previous':None}
 if not isinstance(data,dict) or not isinstance(data.get('now'),dict):raise ValueError('Не читается mods.json')
 for group in (data['now'],data.get('previous')):
  if group is None:continue
  if not isinstance(group,dict):raise ValueError('Ошибка копии модов')
  for key,val in group.items():
   if (key not in ITEMS and key not in NATIVE) or not isinstance(val,list) or len(val)!=2 or type(val[0])!=bool or type(val[1])!=int or val[1] not in range(len(PINS)):raise ValueError('Ошибка записи мода')
 return data
def mapping(index):return ROOT/'mappings'/(PINS[index][0]+'.txt')
def resolve(group):
 env={};owners={}
 for key,(active,i) in group.items():
  if not active or key in NATIVE:continue
  for k,v in ITEMS[key][3].items():
   name='LARP_'+k
   if name in env and env[name]!=v:raise ValueError(f'Конфликт модов «{owners[name]}» и «{ITEMS[key][0]}»')
   env[name]=v;owners[name]=ITEMS[key][0]
  if key=='pad':
   if os.getenv('SDL_GAMECONTROLLERCONFIG_FILE') or os.getenv('SDL_GAMECONTROLLERCONFIG'):raise ValueError('Уже задана внешняя раскладка SDL')
   path=mapping(i)
   if path.is_symlink() or path.stat().st_size>700000:raise ValueError('Недопустимый файл SDL')
   verify(path.read_bytes(),i)
   env['SDL_GAMECONTROLLERCONFIG_FILE']='Z:'+str(path).replace('/',chr(92))
 return env
def environment(version):
 return resolve(read()['now']) if version=='0.7.7' else {}
def change(key,action,version):
 native=key in NATIVE
 if native and action in ('install','enable','update') and (version!='0.7.7' or not auto()):
  raise ValueError('Нужны VODKA 0.7.7 и согласие на автоустановку')
 binary=download(key) if native and action in ('install','update') else None
 latest=len(PINS)-1
 data=fetch(latest) if key=='pad' and action in ('install','update') else None
 with engine.lease(ROOT):
  if engine.game_alive():raise ValueError('Сначала закрой игру')
  if native and action in ('install','enable','update') and not auto():raise ValueError('Автоустановка отключена')
  old=read()
  group=dict(old['now'])
  if action=='restore':
   group=old['previous']
   if group is None:raise ValueError('Пока нет копии')
  elif action=='remove':group.pop(key,None)
  elif action in ('enable','disable'):
   if action=='enable' and version!='0.7.7':raise ValueError('Выбери VODKA 0.7.7')
   group[key]=[action=='enable',group[key][1]]
  elif action in ('install','update'):
   if binary is not None:
    verify_native(key,binary)
    if payload(key).parent.is_symlink():raise ValueError('Недопустимый путь')
    engine.atomic(payload(key),binary)
   if data is not None:engine.atomic(mapping(latest),data)
   group[key]=[native or group.get(key,[False])[0],latest]
  else:raise ValueError('Неизвестная операция')
  resolve(group)
  if group!=old['now']:engine.atomic(ROOT/'mods.json',json.dumps(dict(now=group,previous=old['now'])).encode())
  if not (ROOT/'native-cache').is_symlink():
   for k in NATIVE:
    if k not in group and k not in old['now']:payload(k).unlink(missing_ok=True)
  for i in range(len(PINS)):
   if not any('pad' in g and g['pad'][1]==i for g in (group,old['now'])):mapping(i).unlink(missing_ok=True)
