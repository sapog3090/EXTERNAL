"""Desktop playback via MPRIS, no account tokens or game hooks."""
import re
from gi.repository import Gio,GLib
PREFIX='org.mpris.MediaPlayer2.'
PATH='/org/mpris/MediaPlayer2'
PLAYER=PREFIX+'Player'
def matches(name):
 return bool(re.search(r'yandex[._ -]*music|яндекс[. _-]*музык',name,re.I))
def control(action='Status'):
 bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
 def call(dest,path,iface,method,args=None):
  return bus.call_sync(dest,path,iface,method,args,None,Gio.DBusCallFlags.NO_AUTO_START,1000,None).unpack()
 names=call('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','ListNames')[0]
 for name in names:
  if not name.startswith(PREFIX):continue
  try:
   if not matches(name) and not matches(call(name,PATH,'org.freedesktop.DBus.Properties','Get',GLib.Variant('(ss)',('org.mpris.MediaPlayer2','Identity')))[0]):continue
   if action in ('Previous','PlayPause','Next'):call(name,PATH,PLAYER,action)
   values=call(name,PATH,'org.freedesktop.DBus.Properties','GetAll',GLib.Variant('(s,)',(PLAYER,)))[0]
   info=values.get('Metadata',{})
   return '  ·  '.join(v for v in ['Играет' if values.get('PlaybackStatus')=='Playing' else 'Пауза',', '.join(info.get('xesam:artist',[])),info.get('xesam:title','')] if v)
  except GLib.Error:continue
 return 'Открой Яндекс Музыку и включи трек. Нужна поддержка MPRIS.'
def open_app():
 for app in Gio.AppInfo.get_all():
  if matches(app.get_id() or '') or matches(app.get_name()):
   app.launch([],None);return
 raise ValueError('Установи клиент Яндекс Музыки для Linux с поддержкой MPRIS')
