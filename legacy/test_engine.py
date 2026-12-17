import os,sys,unittest,tempfile,json,time
from pathlib import Path
from unittest.mock import patch
import engine as e
import pulse
class Cases(unittest.TestCase):
 def setUp(self):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.base=Path(d.name)
 def test_profile(self):
  p=self.base/'profile.json'
  e.store(p,{'values':[40,25,25,0,60]});e.store(p,{'values':[60,40,40,1,60]})
  for invalid in ['{','null','{"values":true}','{"values":[0,0,0,88,0]}']:
   p.write_text(invalid);self.assertEqual(e.profile(p)['values'][0],40)
 def test_lock(self):
  with e.lease(self.base):
   with self.assertRaises(RuntimeError):
    with e.lease(self.base):pass
  with e.lease(self.base):pass
 def test_monitor(self):
  with patch('subprocess.Popen',side_effect=AssertionError):
   self.assertTrue(pulse.hardware()[1]>0)
 def test_session(self):
  fake=self.base/'runner.sh'
  fake.write_text('if [ "$1" = --print-env ]; then echo Runner=proton;exit; fi\necho launch; echo "hitch: dt_ms=90 pso_wait_ms=21 draws=2300" > "$LARP_LOG_FILE"; exit 7')
  with patch.object(pulse,'HISTORY',self.base/'history.json'),patch.object(e,'game_alive',return_value=False):
   result=e.run(self.base,['bash',str(fake),'--print-env'],dict(os.environ),dict(values=[40,25,25,0,60],version='0.7.6',overlay=False),lambda *a:None)
   self.assertEqual((result['code'],result['hitches'],result['wait']),(7,1,1))
   self.assertEqual(pulse.history()[0]['id'],result['id'])
   self.assertIn('launch',e.logfile(self.base,result['id'],1).read_text())
 def test_failed_check(self):
  with patch.object(e,'game_alive',return_value=False):
   with self.assertRaisesRegex(RuntimeError,'bad'):
    e.run(self.base,['bash','-c','echo bad >&2;exit 1','--print-env'],dict(os.environ),{},lambda *a:None)
  with e.lease(self.base):pass
 def test_cache(self):
  r=pulse.Run({})
  r.feed('startup cache reuse loaded_with_blob=3713 made_without=8 damaged=0 write_failed=0')
  self.assertIn('99,8%',pulse.cache_line(r.data))
  r.feed('startup cache reuse loaded_with_blob=0 made_without=0 damaged=4 write_failed=1')
  self.assertIn('записи',pulse.cache_line(r.data))
 def test_history_isolation(self):
  from test_ui_session import src
  self.assertEqual(pulse.HISTORY.parent,src)
 def test_malformed(self):
  r=pulse.Run({})
  r.feed('hitch: dt_ms=.. draws=... pso_wait_ms=10')
  self.assertEqual(r.data['hitches'],0)
 def test_recovery(self):
  sid='f'*32;log=e.logfile(self.base,sid,0)
  log.parent.mkdir(parents=True)
  log.write_text('startup cache reuse loaded_with_blob=120 made_without=5\nhitch: dt_ms=90 draws=1212\n')
  rec=dict(values=[40,25,25,0,60],version='0.7.6',overlay=False,id=sid,date='10.12 01:10')
  e.atomic(self.base/'pending.json',json.dumps(rec).encode())
  with patch.object(pulse,'HISTORY',self.base/'history.json'),patch.object(e,'game_alive',return_value=False):
   with e.lease(self.base):self.assertIsNone(e.recover(self.base))
   self.assertEqual(e.recover(self.base)['hitches'],1)
   self.assertIsNone(e.recover(self.base))
   self.assertEqual(len(pulse.history()),1);self.assertIsNone(pulse.history()[0]['code'])
 def test_bad_path(self):
  with self.assertRaises(ValueError):e.logfile(self.base,'../game',0)
 def test_sensor_outage(self):
  with patch.object(pulse,'hardware',side_effect=OSError('sensor unavailable')):
   self.test_session()
 def test_ui_sensor_retry(self):
  import sensors
  with patch.object(sensors,'hardware',side_effect=[OSError(),[4000,8000,0,0,0]]):
   self.assertIsNone(sensors.try_sample())
   self.assertEqual(sensors.try_sample()[1],8000)
 def test_snapshot_log(self):
  p=self.base/'test.log';r=pulse.Run({},p);r.start=0
  line=b'hitch: dt_ms=90 draws=1212'
  p.write_bytes(line)
  r.read(True);r.read(True)
  self.assertEqual(r.data['hitches'],1)
  other=self.base/'new';other.write_bytes(line+b' pso_wait_ms=30\n');other.replace(p)
  r.read(True);self.assertEqual(r.data['wait'],1)
 def test_append_during_finish(self):
  p=self.base/'test.log';r=pulse.Run({},p);r.start=0
  p.write_bytes(b'ignored\n'*16384)
  original=r.feed
  def append(line):
   if not getattr(r,'added',False):
    r.added=True
    with p.open('ab') as out:out.write(b'out of memory\n')
   original(line)
  r.feed=append;r.read(True)
  self.assertFalse(r.error);r.read(True);self.assertTrue(r.error)
 def test_proton_failure(self):
  log=self.base/'runner.log'
  log.write_bytes(b'noise'*20000+b'\xff No space left on device\n')
  for code in (1,0):
   r=pulse.Run({},self.base/'vodka.log')
   self.assertIn('место',r.finish(code,False)['report'])
 def test_proton_warning(self):
  (self.base/'runner.log').write_text('permission denied')
  r=pulse.Run({},self.base/'vodka.log');r.start=0
  r.log.write_text('startup queue drained made=1')
  self.assertNotIn('доступ',r.finish(0,False)['report'])

class Rescue(unittest.TestCase):
 def setUp(self):
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
  self.p=self.root/'profile.json'
  self.current=dict(game='/game.exe',values=[40,25,25,0,60],version='0.7.7',overlay=True,theme='ink',auto_restore=True)
  e.store(self.p,self.current)
  self.ok=dict(self.current,values=[60,40,40,1,60],workers=4,code=0,scene_samples=8,duration=110,context='same',theme='night')
  self.fail=dict(self.current,code=9,context='same')
 def test_return(self):
  self.assertTrue(e.rescue(self.root,self.fail,[self.ok]))
  restored=e.profile(self.p)
  self.assertEqual(restored['workers'],4)
  self.assertEqual(restored['theme'],'ink')
  self.assertEqual(e.read(self.p.with_suffix('.bak')),self.current)
 def test_reject(self):
  for change in [dict(duration=1),dict(scene_samples=0),dict(context='different'),dict(code=6),dict(fault=True),dict(version='0.7.6')]:
   self.assertFalse(e.rescue(self.root,self.fail,[dict(self.ok,**change)]))
  for change in [dict(code=None),dict(code=0),dict(workers=8)]:
   self.assertFalse(e.rescue(self.root,dict(self.fail,**change),[self.ok]))
  e.store(self.p,dict(self.current,auto_restore=False))
  self.assertFalse(e.rescue(self.root,self.fail,[self.ok]))
 def test_count(self):
  r=pulse.Run({})
  for n in (1,90,1200,1100):r.feed(f'25.0 fps, 40.0 ms/frame (copies), {n} draws/frame;')
  self.assertEqual(r.data['scene_samples'],2)
 def test_end_to_end(self):
  fake=self.root/'runner.sh'
  fake.write_text('if [ "$1" = --print-env ]; then echo Runner=proton;exit; fi\necho DXGI_ERROR_DEVICE_HUNG > "$LARP_LOG_FILE"; exit 0')
  args=['bash',str(fake),'--print-env'];env=dict(os.environ)
  with patch.object(pulse,'HISTORY',self.root/'history.json'),patch.object(e,'game_alive',return_value=False):
   prev=dict(self.ok,context=e.context_id(args,env),hitches=0,temp=55,report='ok',date='10.12 01:10')
   pulse.HISTORY.write_text(json.dumps([prev]))
   for edit in (True,False):
    e.store(self.p,self.current)
    def event(kind,value):
     if edit and kind=='started':e.store(self.p,dict(self.current,game='/different.exe'))
    result=e.run(self.root,args,env,self.current,event)
    self.assertEqual(bool(result.get('restored')),not edit)
    self.assertEqual(e.profile(self.p)['values'][0],40 if edit else 60)
