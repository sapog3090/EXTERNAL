import unittest,launchplan as lp,engine
from unittest.mock import patch
import tempfile
from pathlib import Path
class Core(unittest.TestCase):
 def setUp(self):
  root=self.enterContext(tempfile.TemporaryDirectory())
  Path(root,'proton').touch()
  self.enterContext(patch.dict(lp.conf,proton=root))
  self.enterContext(patch.object(lp,'valid',return_value=True))
  self.enterContext(patch.object(lp,'detect',return_value='stub.exe'))
 def test_select(self):
  self.assertTrue(engine.good(dict(version='Core 0.1')))
  args,env=lp.command(lp.detect(),[40,25,25,0,60],True,True,'Core 0.1',{})
  self.assertIn('runtime-core/',args[1])
  self.assertEqual(env['LARP_SUBMIT_AHEAD'],'1')
  self.assertEqual(env['EXTERNAL_PACING'],'adaptive')
  self.assertEqual(env['LARP_FRAME_RATE'],'60')
 def test_stock(self):
  _,env=lp.command(lp.detect(),[40,25,25,0,60],True,True,'0.7.7',{})
  self.assertNotIn('LARP_SUBMIT_AHEAD',env)
 def test_burst(self):
  for ver,n,enabled in [('Core 0.1',0,True),('Core 0.1',5,False),('0.7.7',0,False)]:
   _,e=lp.command(lp.detect(),[40,25,25,0,60],True,True,ver,dict(workers=n))
   self.assertEqual(e.get('EXTERNAL_SHADER_BURST'), '1' if enabled else None)
   self.assertEqual(e.get('LARP_PIPELINE_WORKERS'),str(n) if n else None)
 def test_report(self):
  import pulse
  r=pulse.Run({})
  r.feed('2026-12-17T09:20:42Z INFO EXTERNAL shader burst initial=6 spawn=12 steady=3')
  r.feed('2026-12-17T09:20:45Z INFO EXTERNAL shader slots workers=8 free_mb=5000')
  r.feed('2026-12-17T09:20:46Z INFO EXTERNAL shader slots workers=5 free_mb=3500')
  r.feed('2026-12-17T09:21:42Z INFO startup queue drained made=123')
  r.feed('startup cache reuse shader_hits=11 shader_misses=4582')
  self.assertEqual(r.data['shader_peak'],8)
  self.assertEqual(r.data['warm_s'],60)
  self.assertIn('11 из 4593',pulse.cache_line(r.data))
