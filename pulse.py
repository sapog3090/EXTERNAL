import csv
import re,subprocess,time,json,os
from pathlib import Path
LOG=Path.home()/'.cache/vodka/last-run.log'
HISTORY=Path(__file__).resolve().with_name('history.json')
from engine import atomic,read,good
from sensors import hardware
def history():
 data=read(HISTORY,[])
 if not isinstance(data,list):return []
 return [r for r in data if good(r) and all(k in r for k in ('date','values','version','overlay','hitches','temp','report'))][:12]
def summary(row):
 free,total,used,gpu,temp=row
 return f'RAM {(total-free)/1024:.1f}/{total/1024:.0f} ГБ'+(f'    VRAM {used/1024:.1f}/{gpu/1024:.0f} ГБ    {temp} °C' if gpu else '')
def recommend(row):
 free,total,used,gpu,temp=row
 return 'Больше FPS' if free<9000 or total<18000 or gpu-used<8000 or (os.cpu_count() or 1)<=12 else 'Баланс'
class Run:
 def __init__(self,data,log=LOG):
  self.log=log;self.offset=0;self.start=time.time_ns();self.queue=None;self.done=None;self.error='';self.pending=b''
  self.data=dict(data,scene_samples=0,date=time.strftime('%d.%m %H:%M'),hitches=0,wait=0,ram=None,vram=None,temp=0)
 def sample(self,row):
  free,total,used,gpu,temp=row
  d=self.data;d['ram']=min(free,d['ram'] if d['ram'] is not None else free)
  if gpu:d['vram']=min(gpu-used,d['vram'] if d['vram'] is not None else gpu-used)
  d['temp']=max(temp,d['temp'])
 def feed(self,line):
  if 'first_sample_s' not in self.data and ('vodka build' in line or 'ms/frame' in line):
   from datetime import datetime
   try:
    stamp=datetime.fromisoformat(line.split()[0]).timestamp()
    if 'vodka build' in line:self.first=stamp
    elif hasattr(self,'first'):self.data['first_sample_s']=round(stamp-self.first,2)
   except (ValueError,OverflowError,OSError):pass
  if 'held until every queued pipeline' in line:
   m=re.search(r'\bms=(\d{1,12})\b',line)
   if m:self.data['hold_ms']=int(m[1])
  if 'fps, ' in line:
   count=re.search(r'\b(\d{1,9}) draws/frame',line)
   if count and int(count[1])>=1000:self.data['scene_samples']+=1
   m=re.search(r'([0-9.]+) fps, ([0-9.]+) ms/frame',line)
   if m:self.live=m[1]+' FPS • '+m[2]+' мс'

  if 'EXTERNAL shader burst' in line or 'EXTERNAL shader slots' in line:
   fields={k:int(v) for k,v in re.findall(r'(initial|spawn|workers)=(\d{1,3})\b',line)}
   slots=fields.get('workers',fields.get('initial'))
   if slots:
    self.data['shader_peak']=max(self.data.get('shader_peak',0),slots)
    self.slots=slots
  if 'EXTERNAL shader burst' in line or 'host pipeline workers: started' in line or 'startup queue drained' in line:
   from datetime import datetime
   try:
    stamp=datetime.fromisoformat(line.split()[0]).timestamp()
    if 'startup queue drained' not in line:self.warm_start=stamp
    elif hasattr(self,'warm_start') and stamp>=self.warm_start:self.data['warm_s']=round(stamp-self.warm_start,1)
   except (ValueError,IndexError,OverflowError,OSError):pass
  if 'startup cache reuse' in line:
   self.data['cache']={k:int(n) for k,n in re.findall(r'([a-z_]+)=(\d{1,12})\b',line)}
  if 'pipeline blobs:' in line:
   folder=re.search(r'folder=(blobs-[0-9a-f]{16})',line)
   if folder:self.data['cache_folder']=folder[1]
  if 'being made)' in line:
   m=re.search(r'(\d+) being made',line)
   if m:self.queue=int(m[1])
  if 'startup queue drained' in line:
   m=re.search(r'made=(\d+)',line);self.done=int(m[1]) if m else 0;self.queue=0
  if 'hitch:' in line:
   nums=dict(re.findall(r'(\w+)=(\d+(?:\.\d+)?)',line))
   if float(nums.get('dt_ms',0))>=50 and float(nums.get('draws',0))>=1000:
    self.data['hitches']+=1
    if float(nums.get('pso_wait_ms',0))>=10:self.data['wait']+=1
  if re.search('DXGI_ERROR_DEVICE_(REMOVED|HUNG)|0x887a000[56]',line,re.I):self.error='Видеодрайвер потерял устройство'
  if re.search('out of memory|NV_ERR_NO_MEMORY|E_OUTOFMEMORY',line,re.I):self.error='Ошибка выделения памяти'
 def read(self,final=False):
  try:
   with self.log.open('rb') as f:
    st=os.fstat(f.fileno())
    if st.st_mtime_ns<self.start:return
    identity=(st.st_dev,st.st_ino)
    if getattr(self,'identity',identity)!=identity or st.st_size<self.offset:
     self.offset=0;self.pending=b''
    self.identity=identity
    f.seek(self.offset)
    end=st.st_size if final else min(st.st_size,self.offset+131072)
    while self.offset<end:
     part=f.read(min(131072,end-self.offset))
     if not part:break
     self.offset=f.tell()
     lines=(self.pending+part).split(b'\n');self.pending=lines.pop()[-65536:]
     for line in lines:self.feed(line.decode(errors='replace'))
    if final and self.pending:
     self.feed(self.pending.decode(errors='replace'));self.pending=b''
  except OSError:pass
 def progress(self):
  if self.queue:return f'В работе {self.queue} пайплайнов'+(f' · лимит потоков {self.slots}' if hasattr(self,'slots') else '')
  if self.done is not None:return f'Прогрев завершён · собрано {self.done}   '+getattr(self,'live','')
  return 'Игра запущена' if self.queue==0 else 'Ожидание данных VODKA…'
 def finish(self,code,store=True):
  self.read(True);d=self.data
  notes=[]
  if d.get('benchmark'):
   try:d['frames']=capture(self.log.parent/'frames')
   except (OSError,ValueError,IndexError,csv.Error) as err:notes.append('Замер не записан • '+str(err))
  if self.data.get('cache',{}).get('write_failed'):notes.append('VODKA не смогла записать кэш. Проверь место и права доступа')
  if not self.error and (code or not self.offset) and self.log.name=='vodka.log':
   self.error=runner_issue(self.log.with_name('runner.log'))
  if self.error:notes.append(self.error)
  elif code:notes.append(f'Код выхода {code}. Проверь вывод Proton')
  if d['ram'] is not None and d['ram']<1200:notes.append('Мало свободной RAM. Закрой тяжёлые приложения')
  if d['vram'] is not None and d['vram']<500:notes.append('Мало VRAM. Снизь детализацию текстур')
  if d['wait']:notes.append(f"Ожидание пайплайнов при {d['wait']} задержках. Дай прогреву завершиться")
  elif d['hitches'] and d['values'][0]>40:notes.append('Попробуй уменьшить дальность на один шаг')
  d.update(code=code,fault=bool(self.error),report=' · '.join(notes) or ('Данных для совета мало' if not self.offset else 'Явных причин сбоя в логе нет'))
  if store:
   atomic(HISTORY,json.dumps([d]+history()[:11],ensure_ascii=False).encode())
  return d

def cache_line(data):
    c=data.get('cache')
    if not isinstance(c,dict):return ''
    hits=c.get('loaded_with_blob',0)
    misses=c.get('made_without',0)
    total=hits+misses
    notes=[]
    if total:
        pct=f'{100*hits/total:.1f}'.replace('.',',')
        notes.append(f'Кэш при старте: {hits} из {total} ({pct}%) · Без кэша: {misses}')
    sh=c.get('shader_hits',0)
    count=sh+c.get('shader_misses',0)
    if count:notes.append(f'Шейдеры из кэша {sh} из {count} ({100*sh/count:.1f}%)')
    for k,title in [('damaged','Повреждено'),('refused','Отклонено'),('write_failed','Ошибки записи'),('shader_store_failures','Ошибки записи шейдеров')]:
        if c.get(k):notes.append(f'{title}: {c[k]}')
    return ' · '.join(notes)

def previous_cache(log=LOG):
    # Limit legacy imports to a fixed window; never read pipeline blobs.
    try:
        with log.open('rb') as f:
            for line in f.read(2*1024*1024).splitlines():
                if b'startup cache reuse' in line:
                    run=Run({})
                    run.feed(line.decode(errors='replace'))
                    return cache_line(run.data)
    except OSError:pass
    return ''

def runner_issue(path):
    try:
        with path.open('rb') as f:
            f.seek(max(0,f.seek(0,2)-65536))
            text=f.read(65536).decode(errors='replace').lower()
    except OSError:
        return ''
    for phrase,advice in (
        ('no space left on device','Proton сообщает, что закончилось место. Проверь свободное место и количество файлов на диске'),
        ('read-only file system','Proton не может записать данные. Раздел доступен только для чтения'),
        ('error while loading shared libraries','Не загрузилась системная библиотека. Её имя указано в выводе Proton'),
        ('failed to create vulkan instance','Не удалось запустить Vulkan. Проверь драйвер и доступность видеокарты'),
        ('could not load kernel32.dll','Proton не смог загрузить kernel32.dll. Проверь выбранный префикс'),
        ('permission denied','Proton получил отказ в доступе. Проверь права по пути из журнала'),
        ('out of memory','Proton сообщил об ошибке выделения памяти')):
        if phrase in text:return advice
    return ''

def frames(path):
 """MangoHud log_interval=0. Lows use the mean of the slowest frame times."""
 import csv,math,statistics
 if path.is_symlink() or path.stat().st_size>64*1024*1024:raise ValueError('Недопустимый размер CSV')
 with path.open(encoding='utf-8-sig',errors='replace') as f:
  rows=csv.reader(f)
  for header in rows:
   if 'frametime' in header:break
  else:raise ValueError('Нет покадровых данных')
  idx=header.index('frametime')
  times=[];start=last=None
  peaks={k:0.0 for k in ('ram_used','gpu_vram_used')}
  columns={k:header.index(k) for k in (*peaks,'elapsed') if k in header}
  for row in rows:
   if not row:continue
   if len(row)!=len(header):raise ValueError('Неполная строка MangoHud')
   if 'elapsed' in columns:
    stamp=int(row[columns['elapsed']])
    if start is None:start=stamp
    if last is not None and stamp<=last:raise ValueError('Нарушен порядок кадров')
    last=stamp
   for k in peaks:
    if k in columns:
     value=float(row[columns[k]])
     if math.isfinite(value):peaks[k]=max(peaks[k],value)
   n=float(row[idx])
   if not math.isfinite(n) or n<=0:raise ValueError('Недопустимое время кадра')
   times.append(n)
 if not times:raise ValueError('Нет кадров')
 if start is not None and len(times)>1:
  expected=math.fsum(times[1:])
  if abs((last-start)/1e6-expected)>max(50,expected*.05):raise ValueError('Нужна покадровая запись MangoHud с log_interval=0')
 times.sort(reverse=True)
 size=len(times)
 def low(div):
  if size>=div:return round(1000/statistics.fmean(times[:math.ceil(size/div)]),2)
 avg=statistics.fmean(times)
 def percentile(pc):return round(times[size-math.ceil(size*pc/100)],3)
 return dict(p95=percentile(95),p99=percentile(99),stalls=sum(t>=50 for t in times),
             seconds=round(sum(times)/1000,3),ram_gib=round(peaks['ram_used'],2) or None,
             vram_gib=round(peaks['gpu_vram_used'],2) or None,count=size,fps=round(1000/avg,2),ms=round(avg,3),low1=low(100),low01=low(1000))

def capture(folder):
 files=[p for p in folder.glob('*.csv') if not p.name.endswith('_summary.csv')]
 if len(files)!=1:raise ValueError('Для отчёта нужна одна запись MangoHud за сеанс')
 return frames(files[0])

def details(d):
 parts=[]
 if 'warm_s' in d:parts.append(f"Прогрев {d['warm_s']} с")
 if 'shader_peak' in d:parts.append(f"Максимальный лимит потоков {d['shader_peak']}")
 if 'hold_ms' in d:parts.append(f"Ожидание пайплайнов {d['hold_ms']/1000:.1f} с")
 if 'first_sample_s' in d:parts.append(f"Первый замер FPS через {d['first_sample_s']} с")
 if 'frames' in d:
  f=d['frames']
  parts.append(f"{f['fps']} FPS • {f['ms']} мс • 1% / 0,1% low  {f['low1'] or '—'} / {f['low01'] or '—'}")
  if 'p99' in f:
   parts.append(f"P95 / P99 {f['p95']} / {f['p99']} мс • ≥50 мс {f['stalls']} • RAM / VRAM {f['ram_gib'] or '—'} / {f['vram_gib'] or '—'} ГиБ")
 return '   ·   '.join(parts)
if __name__=='__main__':
 import sys
 for p in sys.argv[1:]:print(Path(p).name,frames(Path(p)))
