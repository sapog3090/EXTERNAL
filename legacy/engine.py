"""EXTERNAL Linux session management. No GTK dependencies."""
import contextlib, fcntl, json, os, re, subprocess, tempfile, time, uuid
from pathlib import Path

def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        return default

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp,path)
            fd=os.open(path.parent,os.O_DIRECTORY)
            try: os.fsync(fd)
            finally: os.close(fd)
        finally:
            tmp.unlink(missing_ok=True)

MEMORY={'arena':(-1,0,64,128,256,512),'inflate':(-1,0,64,128,192,256)}

def good(data):

    if not isinstance(data,dict):return False
    if not isinstance(data.get('game',''),str) or data.get('version','0.7.6') not in ('0.7.7','0.7.6','0.7.3','Core 0.1'):return False
    if any(type(data.get(k,False))!=bool for k in ('fullscreen','friendly','welcomed','motion','overlay','telemetry','stream','async_gpu','benchmark','auto_restore')):return False
    if any(type(data.get(k,0))!=int or data.get(k,0) not in range(33) for k in ('workers','world')):return False
    for key,choices in MEMORY.items():
        value=data.get(key,-1)
        if type(value)!=int or value not in choices:return False
    if data.get('theme','night') not in ('night','ink','plum') or data.get('accent','sun') not in ('sun','ice','mint','rose'):return False
    if 'values' not in data:return True
    v=data['values']
    density=(0,10,25,40,50,65,75,85,100)
    return (isinstance(v,list) and len(v)==5 and all(type(n)==int for n in v)
            and v[0] in range(20,101,10) and v[1] in density and v[2] in density
            and v[3] in range(4) and v[4] in (30,40,60))

def profile(path):
    for p in (path,path.with_suffix('.bak')):
        obj=read(p)
        if good(obj):return obj
    return {}

def store(path,data):
    if not good(data):raise ValueError('Некорректные параметры профиля')
    old=read(path)
    if old==data:return
    if good(old):atomic(path.with_suffix('.bak'),json.dumps(old).encode())
    atomic(path,json.dumps(data,ensure_ascii=False).encode())

@contextlib.contextmanager
def lease(root):
    with (root/'.session.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('EXTERNAL уже запускает игру') from None
        yield lock

def game_alive():
    for path in Path('/proc').glob('[0-9]*/comm'):
        try:
            name=path.read_text().strip().lower()
            if name=='vodka.exe' or (name=='main' and b'vodka.exe' in (path.parent/'cmdline').read_bytes().lower()):return True
        except (OSError,UnicodeError):pass
    return False

def logfile(root, sid, source):
    if not isinstance(sid,str) or not re.fullmatch('[a-f0-9]{32}',sid):
        raise ValueError('Неизвестный сеанс')
    return root/'sessions'/sid/('runner.log' if source else 'vodka.log')

def check(args,env):
    if '--print-env' not in args:raise ValueError('Требуется предварительная проверка')
    cwd=Path(args[1]).resolve().parent.parent
    if not cwd.is_dir():raise FileNotFoundError('Не найдена папка VODKA')
    test=subprocess.run(args,env=env,cwd=cwd,capture_output=True,text=True,errors='replace',timeout=10)
    if test.returncode or 'Runner=proton' not in test.stdout:
        raise RuntimeError(test.stderr.strip()[-450:] or 'Не удалось проверить запуск через Proton')
    return cwd

def prune(root,keep):
    # Only remove files we own in previously indexed sessions.
    for sid in keep:
        try:
            path=logfile(root,sid,0).parent
            if path.is_symlink() or path.parent.is_symlink():continue
            for source in (0,1):logfile(root,sid,source).unlink(missing_ok=True)
            path.rmdir()
        except (ValueError,OSError):pass

def run(root,args,env,data,notify,save=None):
    import pulse
    with lease(root) as lock:
        if game_alive():raise RuntimeError('Игра уже запущена')
        _recover_locked(root)
        sid=uuid.uuid4().hex
        log=logfile(root,sid,0)
        log.parent.mkdir(mode=0o700,parents=True)
        env=dict(env,LARP_LOG_FILE=str(log))
        try:
            if data.get('version')=='0.7.7' and root.resolve()==Path(__file__).resolve().parent:
                import catalog
                catalog.stage(env,log.parent,Path(args[1]).resolve().parent.parent)
            cwd=check(args,env)
            if data.get('benchmark'):
                folder=log.parent/'frames'
                if any(c in str(folder) for c in ',:=;'):raise ValueError('Путь несовместим с MangoHud')
                if not Path('/usr/share/vulkan/implicit_layer.d/MangoHud.x86_64.json').is_file():raise ValueError('Не найден слой MangoHud x86_64')
                folder.mkdir(mode=0o700)
                env.update(MANGOHUD='1',MANGOHUD_CONFIG=f'fps,frametime,log_interval=0,log_duration=60,permit_upload=0,output_folder={folder}')
            if save:save()
            if game_alive():raise RuntimeError('Игра уже запущена')
        except Exception:
            with contextlib.suppress(OSError):log.parent.rmdir()
            raise
        initial_profile=read(root/"profile.json")
        session=pulse.Run(dict(data,id=sid,context=context_id(args,env)),log)
        actual=list(args);actual.remove('--print-env')
        started=time.monotonic()
        old=pulse.history()
        pending=root/'pending.json'
        atomic(pending,json.dumps(session.data).encode())
        with logfile(root,sid,1).open('xb') as output:
            proc=subprocess.Popen(actual,env=env,cwd=cwd,stdout=output,stderr=subprocess.STDOUT,
                                  pass_fds=(lock.fileno(),),start_new_session=True)
        notify('started',sid)
        next_sample=0
        progress=''
        while True:
            if time.monotonic()>=next_sample:
                try:
                    row=pulse.hardware()
                except (OSError,ValueError,AttributeError):
                    row=None
                if row is not None:
                    session.sample(row);notify("sample",row)
                next_sample=time.monotonic()+8
            try:
                code=proc.wait(timeout=2)
                break
            except subprocess.TimeoutExpired:
                session.read()
                current=session.progress()
                if current!=progress:notify('progress',current);progress=current
        session.data['duration']=round(time.monotonic()-started)
        result=session.finish(code,store=False)
        try:
            if initial_profile==read(root/"profile.json") and rescue(root,result,old):
                result['restored']=True
                result['report']+=' • Возвращены настройки последнего успешного сеанса'
        except OSError:
            result['report']+=' • Не удалось записать профиль восстановления'
        atomic(pulse.HISTORY,json.dumps([result]+old[:11],ensure_ascii=False).encode())
        pending.unlink(missing_ok=True)
        prune(root,[x.get('id') for x in old[11:] if x.get('id')])
        return result

def _recover_locked(root):
    import pulse
    pending=root/'pending.json'
    data=read(pending)
    if not good(data) or not all(k in data for k in ('id','date','version','overlay','values')):
        return None
    try:log=logfile(root,data['id'],0)
    except ValueError:return None
    if log.is_symlink() or log.parent.is_symlink() or log.parent.parent.is_symlink():return None
    previous=pulse.history()
    if any(entry.get('id')==data['id'] for entry in previous):
        pending.unlink(missing_ok=True)
        return None
    run=pulse.Run(data,log)
    run.data['date']=data['date']
    run.start=0
    result=run.finish(None,store=False)
    result['report']='Сеанс восстановлен. Код выхода неизвестен · '+result['report']
    atomic(pulse.HISTORY,json.dumps([result]+previous[:11],ensure_ascii=False).encode())
    pending.unlink(missing_ok=True)
    prune(root,[x.get('id') for x in previous[11:] if x.get('id')])
    return result

def recover(root):
    if not (root/'pending.json').is_file():return None
    try:
        with lease(root):
            if not game_alive():return _recover_locked(root)
    except RuntimeError:
        return None

# Only these controls can be changed by automatic recovery.
TUNING={'arena':-1,'inflate':-1,'workers':6,'world':0,'stream':False,'async_gpu':True,'benchmark':False,'overlay':False,'values':None}

def tuning(profile):
    return {key:profile.get(key,default) for key,default in TUNING.items()}

def context_id(args,env):
    import hashlib
    keys=('PROTONPATH','WINEPREFIX','LARP_ULTRAWIDE','LARP_VIGNETTE','LARP_DEPTH_OF_FIELD',
          'LARP_HEAT_HAZE','LARP_DARK_EDGES','SDL_GAMECONTROLLERCONFIG_FILE')
    payload=[args,[env.get(key) for key in keys]]
    extra={k:v for k,v in env.items() if k.startswith('LARP_DS_') or k in ('LARP_HIDE_PAD_CURSOR','EXTERNAL_NATIVE')}
    if extra:payload.append(sorted(extra.items()))
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()

def rescue(root,failed,history):
    """Called under session lock. Never switch builds, change mods or relaunch."""
    path=root/'profile.json'
    current=read(path)
    if not good(current) or not current.get('auto_restore') or not failed.get('context'):return False
    if failed.get('code') is None or not (failed['code'] or failed.get('fault')):return False
    if current.get('version')!=failed.get('version') or tuning(current)!=tuning(failed):return False
    for previous in history:
        if not good(previous) or 'values' not in previous:continue
        if previous.get('context')!=failed['context'] or previous.get('version')!=failed['version']:continue
        if previous.get('code')!=0 or previous.get('fault'):continue
        if any(type(previous.get(k))!=int or previous[k]<n for k,n in [('duration',60),('scene_samples',6)]):continue
        if tuning(previous)==tuning(current):return False
        store(path,dict(current,**tuning(previous)))
        return True
    return False
