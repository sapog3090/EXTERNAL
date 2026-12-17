import unittest,sys,tempfile,os
from pathlib import Path
from unittest.mock import patch
import quick,pulse
class Quick(unittest.TestCase):
 def test_dry(self):
  with patch.object(quick.engine,'run',side_effect=AssertionError),patch.object(quick,'diagnose',return_value='OK'):
   self.assertEqual(quick.start(False),0)
 def test_full(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);script=root/'linux/run.sh';script.parent.mkdir()
   script.write_text('if [ "$1" = --print-env ];then echo Runner=proton;exit;fi\necho "startup queue drained made=101" > "$LARP_LOG_FILE"')
   with patch.object(quick,'detect',return_value='stub.exe'),patch.object(quick,'R',root),patch.object(quick,'saved',{'values':[60,40,40,1,60],'overlay':True}),patch.object(quick,'command',return_value=(['bash',str(script),'--print-env'],dict(os.environ))),patch.object(quick.vault,'snapshot',return_value=None) as backup,patch.object(quick,'notice'),patch.object(pulse,'HISTORY',root/'history.json'),patch.object(quick.engine,'game_alive',return_value=False):
    self.assertEqual(quick.start(True),0);backup.assert_called_once()
    self.assertTrue(pulse.history()[0]['overlay'])
    self.assertNotIn('gi.repository.Gtk',sys.modules)
