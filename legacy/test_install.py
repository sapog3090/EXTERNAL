from pathlib import Path
from tempfile import TemporaryDirectory
from installation import locate,missing
with TemporaryDirectory() as d:
 p=Path(d);e=p/'game_scarlett_master.exe'
 assert not locate(p)
 e.write_bytes(b'MZ')
 assert 'levels.rpf' in missing(e)
 for n in ('common.rpf','data.rpf','levels.rpf'):(p/n).write_bytes(b'archive')
 assert locate(p)==e and locate(e)==e
 (p/'levels.rpf').write_bytes(b'')
 assert not locate(p)
