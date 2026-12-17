import unittest,os,tempfile
from pathlib import Path
import engine,launchplan as plan
class Integration(unittest.TestCase):
 def test_policy(self):
  self.assertEqual(plan.storage(12,165),(4,12))
  self.assertEqual(plan.storage(4,8),(2,2))
  self.assertEqual(plan.storage(8,3),(2,0))
  self.assertFalse(engine.good({'workers':99}))
  self.assertFalse(engine.good({'workers':False}))
  self.assertTrue(engine.good({'version':'0.7.7'}))
 def test_memory(self):
  from unittest.mock import patch
  for bad in (False,1,4096,'64',None):
   self.assertFalse(engine.good(dict(arena=bad)))
  with tempfile.TemporaryDirectory() as td,patch.object(plan,'valid',return_value=True),patch.dict(plan.conf,proton=td):
   Path(td,'proton').touch()
   def env(ver,**opts):return plan.command('fake',[40,25,25,0,60],False,True,ver,opts)[1]
   for ver in ('0.7.6','0.7.3','0.7.7'):
    e=env(ver,arena=128,inflate=64)
    for k,v in [('LARP_ARENA_KEEP','128'),('LARP_INFLATE_CACHE_MB','64')]:
     self.assertNotIn(k,env(ver))
     self.assertEqual(e.get(k),v if ver=='0.7.7' else None)
   self.assertEqual(env('0.7.7',arena=0)['LARP_ARENA_KEEP'],'0')
 def test_env(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as td,patch.object(plan,'valid',return_value=True),patch.dict(plan.conf,proton=td):
   Path(td,'proton').touch()
   args,env=plan.command('fake',[40,25,25,0,60],True,True,'0.7.7',dict(workers=5,stream=True,async_gpu=False))
   self.assertEqual(env['LARP_PIPELINE_WORKERS'],'5')
   self.assertEqual(env['LARP_FRAME_GENERATION'],'off')
   self.assertEqual(env['LARP_ASYNC_COMPUTE'],'0')
   self.assertIn('LARP_DSTORAGE_WORKERS',env)
   self.assertEqual(env['LARP_NO_MODS'],'1')
class Catalog(unittest.TestCase):
 def test_changes(self):
  import catalog as c
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as td,patch.object(c,'ROOT',Path(td)),patch.object(engine,'game_alive',return_value=False):
   c.change('clean','install','0.7.7')
   c.change('clean','enable','0.7.7')
   self.assertEqual(c.environment('0.7.7')['LARP_VIGNETTE'],'0')
   c.change('cinema','install','0.7.7')
   with self.assertRaises(ValueError):c.change('cinema','enable','0.7.7')
   c.change('clean','remove','0.7.7')
   c.change(None,'restore','0.7.7')
   self.assertIn('LARP_VIGNETTE',c.environment('0.7.7'))
   self.assertFalse(c.environment('0.7.6'))
   with self.assertRaises(ValueError):c.verify(b'MZ',0)
class Metrics(unittest.TestCase):
 def test_frames(self):
  import pulse
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'vodka_1.csv'
   f.write_text('fps,frametime\n'+'100,10\n'*999+'10,100\n')
   r=pulse.frames(f)
   self.assertEqual(r['low01'],10)
   self.assertEqual(r['low1'],52.63)
   self.assertEqual(r['count'],1000)
 def test_timing(self):
  import pulse
  r=pulse.Run({})
  r.feed('2026-01-01T10:00:00.000Z INFO vodka: vodka build')
  r.feed('2026-01-01T10:00:05.000Z INFO host: 60.0 fps, 16.7 ms/frame')
  r.feed('pipelines: the title was held until every queued pipeline was made queued_at_its_start=4 ms=1200')
  self.assertEqual(r.data['hold_ms'],1200)
  self.assertEqual(r.data['first_sample_s'],5)
class Advanced(unittest.TestCase):
 def test_game_workers(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as td,patch.object(plan,'valid',return_value=True),patch.dict(plan.conf,proton=td):
   Path(td,'proton').touch()
   def env(ver):return plan.command('fake',[40,25,25,0,60],False,True,ver,dict(workers=0,world=2))[1]
   self.assertNotIn('LARP_PIPELINE_WORKERS',env('0.7.7'))
   self.assertEqual(env('0.7.7')['LARP_IN_WORLD_PIPELINE_WORKERS'],'2')
   self.assertNotIn('LARP_IN_WORLD_PIPELINE_WORKERS',env('0.7.6'))
 def test_updating(self):
  import catalog as c,json
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as td,patch.object(c,'ROOT',Path(td)),patch.object(engine,'game_alive',return_value=False),patch.object(c,'fetch',return_value=b'new'),patch.object(c,'verify'):
   c.mapping(0).parent.mkdir();c.mapping(0).write_bytes(b'old')
   (Path(td)/'mods.json').write_text(json.dumps({'now':{'pad':[True,0]},'previous':None}))
   c.change('pad','update','0.7.7')
   self.assertIn(c.PINS[1][0],c.environment('0.7.7')['SDL_GAMECONTROLLERCONFIG_FILE'])
   c.change(None,'restore','0.7.7')
   self.assertIn(c.PINS[0][0],c.environment('0.7.7')['SDL_GAMECONTROLLERCONFIG_FILE'])

class FrameQuality(unittest.TestCase):
 def test_peaks(self):
  import pulse
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'sample.csv'
   header='fps,frametime,ram_used,gpu_vram_used,elapsed\n'
   f.write_text(header+''.join(f'50,20,7.5,4,{i*20000000}\n' for i in range(100))+'10,100,8,6,2080000000\n')
   r=pulse.frames(f)
   self.assertEqual((r['p95'],r['p99'],r['ram_gib'],r['vram_gib'],r['stalls']),(20,20,8,6,1))
   f.write_text(header+'60,16,6,4,0\n60,16,6,4,1000000000\n')
   with self.assertRaises(ValueError):pulse.frames(f)

class ProtonProbe(unittest.TestCase):
 def test_output(self):
  valid='bound   game_scarlett_master.exe: 97 hle, 418 host, 72 title, 0 missing\nnot executing (pass --execute to start the title)'
  self.assertEqual(plan.check_bindings(valid),1)
  for bad in (valid.replace('0 missing','1 missing'),valid.splitlines()[0],''):
   with self.assertRaises(RuntimeError):plan.check_bindings(bad)

class Discovery(unittest.TestCase):
 def test_catalog(self):
  import discovery as d
  self.assertEqual(len(d.LINKS),73)
  for key in d.LINKS:self.assertRegex(key,r'^[a-z0-9-]+-[0-9a-f]{6}$')
  hidden=set(d.visible('18+','',True,()))
  self.assertEqual(len(hidden),8)
  for kind in ('Все','18+','Избранное','Заявлена VODKA'):
   self.assertFalse(hidden.intersection(d.visible(kind,'',False,hidden)))
  self.assertFalse(list(d.visible('Все','ultragore',False,())))
  self.assertEqual(len(list(d.visible('Все','ultragore',True,()))),1)
 def test_pad(self):
  import catalog
  self.assertEqual(catalog.resolve({'neon':[True,0]})['LARP_DS_LIGHTBAR'],'#FF498E')
  with self.assertRaises(ValueError):catalog.resolve({'neon':[True,0],'blackout':[True,0]})

class AutoInstall(unittest.TestCase):
 def test_native(self):
  import catalog as c,hashlib
  from unittest.mock import patch
  key=next(iter(c.NATIVE));blob=b'MZ-test';digest=hashlib.sha256(blob).hexdigest()
  with tempfile.TemporaryDirectory() as td,patch.object(c,'ROOT',Path(td)),patch.object(engine,'game_alive',return_value=False),patch.dict(c.NATIVE,{key:('https://github.com/x/y/releases/download/v1/test.dll',len(blob),digest)}),patch.object(c,'download',return_value=blob) as get:
   p=Path(td)
   with self.assertRaises(ValueError):c.change(key,'install','0.7.7')
   get.assert_not_called()
   c.set_auto(True)
   with self.assertRaises(ValueError):c.change(key,'install','0.7.6')
   c.change(key,'install','0.7.7')
   self.assertTrue(c.read()['now'][key][0])
   env={};c.stage(env,p/'session',p/'runtime')
   self.assertEqual((Path(env['LARP_MODS_DIR'])/'test.dll').read_bytes(),blob)
   (p/'runtime/mods').mkdir(parents=True);(p/'runtime/mods/other.dll').touch()
   with self.assertRaises(ValueError):c.stage({},p/'new',p/'runtime')
   (p/'runtime/mods/other.dll').unlink()
   c.set_auto(False);env={};c.stage(env,p/'off',p/'runtime')
   self.assertEqual(env['LARP_NO_MODS'],'1')
   c.set_auto(True);c.payload(key).write_bytes(b'MZ-fake')
   with self.assertRaises(ValueError):c.stage({},p/'bad',p/'runtime')
   c.change(key,'remove','0.7.7')
   self.assertNotIn(key,c.read()['now'])
