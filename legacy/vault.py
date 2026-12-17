"""Private, verified ZIP snapshots. Never write into the game's save tree."""
import hashlib, os, re, tempfile, time, zipfile
from pathlib import Path
DATA=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
SOURCE=DATA/'vodka/data/7952987A/saves'
DEST=DATA/'external-vi/backups'

def inventory(root):
    if root.is_symlink():raise ValueError('Симлинк вместо папки сохранений')
    out={}
    def fail(err):raise err
    for folder,dirs,files in os.walk(root,onerror=fail):
        for name in sorted(dirs+files):
            p=Path(folder)/name
            if p.is_symlink():raise ValueError('Симлинк в сохранениях: '+name)
            if p.is_dir():continue
            if not p.is_file():raise ValueError('Необычный тип файла: '+name)
            st=p.stat()
            out[p.relative_to(root).as_posix()]=(st.st_ino,st.st_size,st.st_mtime_ns)
    return out

def snapshot(src=SOURCE,dest=DEST):
    if not src.exists():return None
    original=inventory(src)
    if not original:return None
    dest.mkdir(parents=True,mode=0o700,exist_ok=True)
    if dest.is_symlink():raise ValueError('Папка копий не должна быть симлинком')
    digest=hashlib.sha256()
    for name in sorted(original):
        with (src/name).open('rb') as f:
            digest.update(name.encode()+b'\0'+hashlib.file_digest(f,'sha256').digest())
    identity=digest.hexdigest()
    recent=sorted((p for p in dest.glob('*.zip') if re.fullmatch(r'\d{19}-[a-f0-9]{64}\.zip',p.name) and not p.is_symlink()),reverse=True)
    if recent and recent[0].stem.endswith(identity):
        try:
            with zipfile.ZipFile(recent[0]) as z:
                if z.comment==identity.encode() and z.testzip() is None and inventory(src)==original:
                    return recent[0]
        except (OSError,zipfile.BadZipFile):pass
    output=dest/f'{time.time_ns()}-{identity}.zip'
    with tempfile.NamedTemporaryFile(dir=dest,delete=False) as temp:
        path=Path(temp.name)
        try:
            with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
                for name in sorted(original):z.write(src/name,'saves/'+name)
                z.comment=identity.encode()
            temp.flush();os.fsync(temp.fileno())
            with zipfile.ZipFile(path) as z:
                check=hashlib.sha256()
                for name in sorted(original):
                    with z.open('saves/'+name) as f:
                        check.update(name.encode()+b'\0'+hashlib.file_digest(f,'sha256').digest())
                if check.hexdigest()!=identity or inventory(src)!=original:
                    raise OSError('Сохранения изменились при копировании. Повтори запуск')
            path.replace(output)
        finally:path.unlink(missing_ok=True)
    for old in recent[11:]:
        try:
            with zipfile.ZipFile(old) as z:
                if z.comment.decode('ascii')==old.stem[20:]:old.unlink()
        except (OSError,zipfile.BadZipFile,UnicodeError):pass
    return output
