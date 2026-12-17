"""Simulate a delayed runner inside a disposable EXTERNAL install and Xvfb."""
import json,shutil,tempfile,subprocess,os,sys
from pathlib import Path
src=Path(__file__).resolve().parent
def exercise():
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)
  for n in ('catalog.py','discovery.py','launchplan.py','vault.py','pulse.py','engine.py','sensors.py','installation.py','music.py'):
   shutil.copyfile(src/n,t/n)
  script=t/'runtime/linux/run.sh';script.parent.mkdir(parents=True)
  script.write_text('''set -eu
if [ "$1" = --print-env ]; then
 sleep .55
 if test -f ../bad; then echo broken >&2;exit 3;fi
 echo Runner=proton;exit
fi
echo called >>../calls
echo "startup queue drained made=901" >"$LARP_LOG_FILE"
sleep .35
echo "hitch: dt_ms=72.1 pso_wait_ms=24.0 draws=1712" >>"$LARP_LOG_FILE"
echo DXGI_ERROR_DEVICE_HUNG >>"$LARP_LOG_FILE"
exit 7
'''.replace('../calls','calls').replace('../bad','bad'))
  fake=t/'fake';fake.mkdir()
  for name in ['game_scarlett_master.exe','data.rpf','common.rpf','levels.rpf','proton']:
   (fake/name).write_bytes(b'stub')
  (t/'profile.json').write_text(json.dumps(dict(game=str(fake/'game_scarlett_master.exe'),welcomed=True,fullscreen=False,motion=False,version='0.7.6')))
  plan=t/'launchplan.py'
  plan.write_text(plan.read_text().replace('saved=engine.profile(state)',"conf={'proton':str(R/'fake')};saved=engine.profile(state)"))
  code=(src/'external.py').read_text().replace("io.in4.ExternalVI","io.in4.MockSession").replace("saved=engine.profile(state)","conf={'proton':str(R/'fake')};saved=engine.profile(state)")
  code=code.replace(" if '--test' in sys.argv:\n  for k", """ ticks=[];phase=[0]
 def tick():
  ticks.append(1)
  if phase[0]==0:
   win.hide()
   assert not timers
   win.show();select('logs');phase[0]=-1
  elif phase[0]==-1:
   if win.is_active():assert poll in timers
   select('game');assert poll not in timers
   telemetry.set_active(False);assert measure not in timers
   play.clicked();play.clicked();phase[0]=1
  elif phase[0]==1 and not running:
   assert len(ticks)>12,(len(ticks),status.get_text())
   assert entries[0]['wait']==1 and entries[0]['code']==7 and 'Видеодрайвер' in status.get_text(),status.get_text()
   assert (R/'runtime/calls').read_text()=='called\\n'
   (R/'runtime/bad').touch();play.clicked();phase[0]=2
  elif phase[0]==2 and not running:
   assert play.get_sensitive() and 'broken' in status.get_text(),status.get_text()
   assert (R/'runtime/calls').read_text()=='called\\n'
   engine.atomic(pulse.HISTORY,json.dumps([dict(entries[0],report='quick test',id='e'*32)]).encode())
   phase[0]=3
  elif phase[0]==3:
   if entries[0]['report']=='quick test':
    print('UI SESSION OK',len(ticks),flush=True);a.quit();return False
   if len(ticks)>70:a.quit();return False
  return True
 GLib.timeout_add(40,tick)
 if '--test' in sys.argv:
  for k""")
  (t/'mock.py').write_text(code)
  assert str(t/'runtime/linux/run.sh')==str(script) and 'engine.run(' in code
  result=subprocess.run(['xvfb-run','-a',sys.executable,'-u',str(t/'mock.py')],capture_output=True,timeout=12,text=True,env=dict(os.environ,NO_AT_BRIDGE='1',XDG_DATA_HOME=str(t/'data')))
  assert 'UI SESSION OK' in result.stdout,(result.stdout,result.stderr)
  print(result.stdout.strip())
if __name__=='__main__':exercise()
