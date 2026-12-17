#!/usr/bin/python
import gi,os,json,threading,sys,engine,sensors,vault
from pathlib import Path as P
gi.require_version('Gtk','3.0')
from gi.repository import Gtk as G,Gdk,GLib
from launchplan import engine_name,R,H,state,conf,saved,exe,locate,missing,valid,detect,versions,profiles,command,diagnose
app=G.Application(application_id='io.in4.ExternalTest' if '--test' in sys.argv else 'io.in4.ExternalVI')
import cairo,math,time,ctypes,pulse
def trim():
 ctypes.CDLL(None).malloc_trim(0)
 return False
from gi.repository import GdkPixbuf,Gio
css=G.CssProvider()
css.load_from_data(b'''
#wide #hello {font-size:44px}
#wide #word {font-size:93px}
#wide #introTitle {font-size:35px}
#wide #game {font-size:82px}
#wide #choice {padding:14px 19px;min-height:32px}
#wide #choice label,#wide #intro label {font-size:18px}
#wide #intro #desc {font-size:16px}
#wide #intro #introTitle {font-size:35px}
#wide #intro button#play {padding:17px 30px}
#wide #pane label {font-size:17px}
#wide #pane #head {font-size:30px}
#wide #pane #hint {font-size:15px}
#wide #pane {padding:55px 45px}
#wide #nav button {padding:21px}
#section {font:800 16px Sans;color:#ffc49f}
#prefs {padding:28px 40px;background:#19191e}
#wide #prefs {padding:65px 80px}
#wide #prefs label {font-size:17px}
#wide #prefs #head {font-size:32px}
#wide #prefs #section {font-size:20px}
#prefs #note {font:14px Sans;color:#c5bec7}
#prefs #spec {font:bold 17px Sans;color:#fff4e8}
#pcbox {padding:22px;background:#222126;border-top:3px solid #ffab80}
#intro {padding:33px 36px;background:#19181e}
#introTitle {font:900 25px Sans;letter-spacing:-.7px;color:#fff4ea}
#hello {font:800 31px Sans;letter-spacing:-1px;color:white}
#word {font:italic 900 61px Sans;letter-spacing:-2px;color:#ffad82}
#sub {font:16px Sans;color:#fff5ee}
#poster {padding:35px}
#desc {font:13px Sans;color:#b9b6c1}
#choice {padding:11px 12px;border:1px solid #413d46;border-radius:3px}
#choice:checked {background:#302323;border-color:#ffab80}
#choice radio {padding:0;margin:0 12px 0 2px;box-shadow:none;border-radius:100%;min-width:16px;min-height:16px;background:#17161b;border:1px solid #aa9b97}
#choice radio:checked {box-shadow:none;background:#ffab80;color:#18171b;border-color:#ffab80}
#choice:checked label {color:#ffd7bf}
#intro switch {border-radius:16px;background:#47454e;min-width:44px;min-height:24px;border:0}
#intro switch:checked {background:#ffa479}
#intro switch slider {border-radius:100%;background:#fff5e9;min-height:18px;min-width:18px;margin:3px;border:0}
#intro button#play {background:#ffab80;padding:11px 19px;border-radius:3px}
#intro button#play:hover {background:#ffc298}
#intro button#play label {font:bold 15px Sans;letter-spacing:0}
#nav button {border-radius:3px;margin:3px 2px}
#nav button#selected {background:#30272a;border-radius:3px}
#hint {font:13px Sans;color:#bdb9c2}

#chrome {background:#121116;padding:0 12px}
#chrome button {background:transparent;padding:4px 11px}
#chrome button:focus {box-shadow:none}
#chrome button:hover {background:#49343b}
#logo {font:italic 900 16px Sans;letter-spacing:2px;color:#ffaf8a}
#nav {background:rgba(18,17,22,0.89)}
#nav button#selected {box-shadow:none;background:#30272a}
#pulse {color:#ffd2af;font:13px monospace}

#home {padding:30px 38px}
#brand {font:italic 900 24px Sans;letter-spacing:2px;color:white}
#pane switch {background:#494650;border-radius:16px;min-width:42px;min-height:23px}
#pane switch slider {background:#fff7ee;min-width:17px;min-height:17px;margin:3px;border-radius:50%}
#rail {padding:8px 18px 0 0;border-right:1px solid alpha(#bcb7cc,.19)}
#rail button {background:transparent;padding:6px 12px}
#rail button:hover {background:alpha(#a09dac,.09)}
#rail button#selected {background:alpha(#a09dac,.14)}
#rail button label {font:bold 14px Sans;color:#c5bdca}
#modrow {border-bottom:1px solid alpha(#bcb7cc,.17);padding:11px 6px}
#modrow:hover {background:alpha(#a09dac,.06)}
#modrow button {border-radius:3px}
#modrow #modtitle {font:bold 16px Sans}
#modrow #source {font:12px monospace;color:#c5bdca}
#modrow #star {background:transparent;padding:4px 8px}
#modrow #star label {font:21px Sans}
#modrow #star:hover {background:#433a41}
#modrow #section {font:bold 12px Sans;letter-spacing:1px}
#summary {font:bold 14px Sans;color:#fff4ea;letter-spacing:1px}
#tuning {padding:22px 26px}
#tuning #rule {padding:8px 0}
#tuning #hint {font:13px Sans}
#tuning combobox button {min-width:105px}
#tuning spinbutton entry {font:bold 15px Sans}
#tuning stackswitcher button {padding:10px 24px;box-shadow:none}
#tuning stackswitcher button:focus label {text-decoration-line:underline}
#tuning stackswitcher button:checked {background:#433a41}
#game {font:900 53px Sans;letter-spacing:-2px;color:white}
#credit {font:13px monospace;color:#f8e9ec}
#nav {background:rgba(18,17,22,.89)}
#nav button {padding:15px 20px;background:transparent}
#nav button label {font:bold 15px Sans;color:#ada9b8}
#nav button:hover {background:#24212c}
#nav button#selected {box-shadow:none;background:#30272a}
#nav button#selected label {color:#ffd4b8}
#nav button:focus {outline:0}
#nav button:focus label {color:white}
#home button#play {background:#ffab80;min-width:170px;padding:15px 20px}
#home button#play:hover {background:#ffd4ad}
#home button#play:disabled {background:#97898d}
textview text {background:#100f14;color:#e5dee6;font:13px monospace}

* {border-radius:0;box-shadow:none;text-shadow:none}
window {background:#191a1b}
label {font:15px Sans;color:#f5efdf}
#pane {padding:24px 30px 20px}
#caption {font:12px monospace;color:#c0beb5}
#head {font:900 25px Sans;letter-spacing:-1px}
#rule {border-bottom:1px solid #414140;padding:3px 0}
button,entry {background:#262728;border:0;color:#f5efdf;padding:7px 10px;min-height:20px}
button label {font:bold 13px Sans}
button:hover {background:#454442}
button#active {background:#f4ecd8}
button#active label {color:#18191a}
button#step {background:transparent;padding:0 10px}
button#step label {font:bold 19px Sans;color:#ff704b}
button#step:hover {background:#383836}
#value {font:bold 14px Sans}
entry {font:12px monospace}
button#play {background:#ff5936;padding:12px 20px}
button#play:hover {background:#ff815b}
button#play label {font:900 17px Sans;color:#161719;letter-spacing:1px}
button:focus {outline:none;box-shadow:inset 0 -3px #eb8c54}
''')
G.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,800)
def box(v=False,g=10,name=''):
 b=G.Box(orientation=int(v),spacing=g);b.set_name(name);return b
def add(b,w,expand=False):
 b.pack_start(w,expand,True,0);return w
def label(b,t,name='',expand=False):
 w=add(b,G.Label(label=t,xalign=0),expand);w.set_name(name);return w
def button(b,t,fn,expand=False):
 w=add(b,G.Button(label=t),expand);w.connect('clicked',lambda *_:fn());return w
def activate(a):
 if a.get_windows():return a.get_windows()[0].present()
 win=G.ApplicationWindow(application=a,title='EXTERNAL  /  GTA VI')
 win.set_position(G.WindowPosition.CENTER);win.set_resizable(True);win.set_default_size(940,630)
 running=None;stats=None;busy=False
 win.set_decorated(False)
 root=box(True,0);win.add(root)
 handle=add(root,G.EventBox());bar=box(False,6,'chrome');handle.add(bar)
 def drag(w,e):
  if e.button==1 and e.type==Gdk.EventType.DOUBLE_BUTTON_PRESS:toggle_full();return True
  if e.button==1 and not win.get_window().get_state() & Gdk.WindowState.FULLSCREEN:win.begin_move_drag(1,int(e.x_root),int(e.y_root),e.time)
 handle.connect('button-press-event',drag)
 logo=add(bar,G.DrawingArea());logo.set_size_request(31,32)
 def mark(w,c):
  c.set_source_rgb(1,.66,.48)
  for x in [0,8,16]:
   c.move_to(x,24);c.rel_line_to(7,-16);c.rel_line_to(5,0);c.rel_line_to(-7,16);c.fill()
 logo.connect('draw',mark)
 label(bar,'EXTERNAL','logo',True);meter=label(bar,'','caption')
 full_target=bool(saved.get('fullscreen',True))
 previous_size=(940,630) if full_target else None
 def apply_full(on):
  nonlocal full_target,previous_size
  if on==full_target:return
  full_target=on
  if on:
   if not win.get_window().get_state() & (Gdk.WindowState.FULLSCREEN|Gdk.WindowState.MAXIMIZED):
    previous_size=win.get_size()
   win.fullscreen()
  else:
   # Drop large-screen minimum sizes before Openbox reads WM_NORMAL_HINTS.
   responsive(win,Gdk.Rectangle())
   railview.hide();category.show()
   win.unfullscreen()
 def toggle_full():apply_full(not full_target)
 def window_state(w,e):
  nonlocal full_target,previous_size
  if e.changed_mask & Gdk.WindowState.FULLSCREEN:
   full_target=bool(e.new_window_state & Gdk.WindowState.FULLSCREEN)
   if not full_target and previous_size and not e.new_window_state & Gdk.WindowState.MAXIMIZED:
    size=previous_size;previous_size=None
    def restore_window():
     if not full_target:w.resize(*size)
     return False
    GLib.idle_add(restore_window,priority=GLib.PRIORITY_LOW)
   full_button.set_label('⤢' if full_target else '⛶')
   full_button.set_tooltip_text(('Выйти из полного экрана' if full_target else 'Полный экран')+'  ·  F11')
  return False
 button(bar,'—',win.iconify);full_button=button(bar,'⛶',toggle_full)
 full_button.set_tooltip_text('Полный экран  ·  F11');button(bar,'×',win.close)
 win.connect('window-state-event',window_state)
 def closing(*_):
  if running:win.iconify();return True
  return False
 win.connect('delete-event',closing)
 pages=add(root,G.Stack(),True);pages.set_transition_type(G.StackTransitionType.CROSSFADE);pages.set_transition_duration(280)
 main=box(True,0);pages.add_named(main,'main')
 friendly=bool(saved.get('friendly',True))
 stack=add(main,G.Stack(),True);stack.set_size_request(940,536)
 stack.set_transition_type(G.StackTransitionType.SLIDE_LEFT_RIGHT);stack.set_transition_duration(265)
 home=G.Overlay();stack.add_named(home,'game')
 photos=['city.jpg','vice.jpg','duo.jpg'];cache={};elapsed=0.;last=0.
 def paint(c,i,x,y,zoom,alpha):
  name=photos[i%len(photos)]
  if not (R/name).is_file():
   sunset=cairo.LinearGradient(0,0,x*.55,y)
   for stop,r,g,b in [(0,.08,.07,.17),(.5,.53,.2,.4),(.86,1,.48,.29),(1,.19,.09,.19)]:sunset.add_color_stop_rgb(stop,r,g,b)
   c.save();c.set_source(sunset);c.paint_with_alpha(alpha)
   c.set_source_rgba(1,.79,.53,.9*alpha);c.arc(x*.73,y*.43,y*.21,0,math.tau);c.fill()
   for layer in range(3):
    c.set_source_rgba(.12-layer*.035,.07,.2-layer*.04,alpha)
    for k in range(45):
     height=y*(.18+.13*math.sin(13*k+layer)**8+.16*math.cos(k*11+layer)**12+.07*(2-layer))
     c.rectangle(x*k/44,y-height,x/43,height)
    c.fill()
   c.restore();return
  if name not in cache:
   pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(R/name),1000,-1,True)
   cache[name]=Gdk.cairo_surface_create_from_pixbuf(pix,1,None)
   if len(cache)>2:cache.pop(next(iter(cache)))
  surf=cache[name];k=max(x/surf.get_width(),y/surf.get_height())*zoom
  c.save();c.translate(x/2,y/2);c.scale(k,k);c.set_source_surface(surf,-surf.get_width()/2,-surf.get_height()/2);c.paint_with_alpha(alpha);c.restore()
 def background(w,c):
  x,y=w.get_allocated_width(),w.get_allocated_height()
  i=int(elapsed//30);t=elapsed%30
  paint(c,i,x,y,1+.045*(1-math.cos(math.pi*t/30))/2,1)
  if t>28.5:paint(c,i+1,x,y,1,(1-math.cos(math.pi*(t-28.5)/1.5))/2)
  g=cairo.LinearGradient(0,0,0,y)
  for t,o in [(0,.46),(.27,.01),(.49,.12),(.78,.8),(1,.99)]:g.add_color_stop_rgba(t,.052,.04,.074,o)
  c.set_source(g);c.paint()
 art=G.DrawingArea();home.add(art);art.connect('draw',background)
 cover=box(True,12,'home');home.add_overlay(cover)
 add(cover,box(),True)
 def frame(w,clock):
  nonlocal elapsed,last
  now=clock.get_frame_time()/1e6
  if running or not motion.get_active() or not win.is_active() or stack.get_visible_child_name()!='game' or pages.get_visible_child_name()!='main':
   last=0.;return False
  if not last:last=now
  if now-last>=.031:
   elapsed+=min(now-last,.09);last=now;w.queue_draw()
  return True
 def resume(*args):
  nonlocal last
  if not last and not running and motion.get_active() and win.is_active() and stack.get_visible_child_name()=='game' and pages.get_visible_child_name()=='main':
   last=time.monotonic();art.add_tick_callback(frame)
 win.connect('notify::is-active',resume)
 label(cover,'Grand Theft Auto VI','game')
 homeProfile=label(cover,'','summary')
 homeStatus=label(cover,'','credit');homeStatus.set_max_width_chars(79);homeStatus.set_ellipsize(3)
 foot=add(cover,box(False,12));credits=add(foot,box(True,4),True);credits.set_valign(G.Align.CENTER)
 label(credits,'made IN4 with codex','credit');credit=label(credits,'based on VODKA v0.7.6','credit')
 panel=box(True,10,'pane');stack.add_named(panel,'settings')
 tools=add(panel,box());label(tools,'Настройки игры','head',True)
 prefs=box(True,9,'prefs');pages.add_named(prefs,'prefs')
 prefhead=add(prefs,box());button(prefhead,'‹   Назад',lambda:back());label(prefhead,'Настройки лаунчера','head',True)
 button(prefhead,'Посмотреть мой ПК   ↗',lambda:showpc('prefs'))
 label(prefs,'Запуск и файлы','section')
 engine_row=add(prefs,box());label(engine_row,'Версия VODKA','',True)
 version=add(engine_row,G.ComboBoxText())
 for v in versions:version.append(v,engine_name(v))
 version.connect('changed',lambda w:credit.set_text(engine_name(w.get_active_id())))
 version.set_active_id(saved.get('version') if saved.get('version') in versions else '0.7.7')
 location=add(prefs,box(False,6))
 label(prefs,'Интерфейс','section')
 optionsrow=add(prefs,box(False,16));easy=add(optionsrow,G.CheckButton(label='Простой режим'))
 easy.set_active(friendly)
 motion=add(optionsrow,G.CheckButton(label='Живой фон'));motion.set_active(saved.get('motion',True));motion.connect('toggled',resume)
 fullscreen=add(optionsrow,G.CheckButton(label='Запуск на весь экран'));fullscreen.set_active(saved.get('fullscreen',True))
 telemetry=add(optionsrow,G.CheckButton(label='Датчики в шапке'));telemetry.set_active(saved.get('telemetry',True))
 def combo(parent,pairs,current):
  widget=add(parent,G.ComboBoxText())
  for k,v in pairs:widget.append(k,v)
  widget.set_active_id(current)
  return widget
 style=add(prefs,box(False,10))
 rescue_mode=add(style,G.CheckButton(label='Откат после сбоя'))
 rescue_mode.set_active(saved.get('auto_restore',False))
 rescue_mode.set_tooltip_text('После ошибки вернуть игровые настройки из успешного сеанса той же версии с теми же модами. Без перезапуска.')
 label(style,'Тема')
 theme=combo(style,[('night','Ночь'),('ink','Графит'),('plum','Слива')],saved.get('theme','night'))
 label(style,'Акцент')
 accent=combo(style,[('sun','Закат'),('ice','Лёд'),('mint','Мята'),('rose','Неон')],saved.get('accent','sun'))
 tint=G.CssProvider();G.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),tint,810)
 def recolor(*_):
  nonlocal rgb
  bg={'night':'#191a1b','ink':'#0e1219','plum':'#271d2d'}[theme.get_active_id()]
  cc={'sun':'#ffab80','ice':'#8fcaff','mint':'#79e5c4','rose':'#ff92bd'}[accent.get_active_id()]
  rgb=tuple(int(cc[i:i+2],16)/255 for i in (1,3,5))
  tint.load_from_data(('window,#pane,#prefs,#intro,#pcbox {background:'+bg+'} #tuning stackswitcher button:checked label,#rail button#selected label,#modrow #star label,#logo,#pulse,#word,#nav button#selected label,#section {color:'+cc+'} #home button#play:not(:disabled),#intro button#play,button#play:not(:disabled),#choice radio:checked,#pane switch:checked {background:'+cc+'} #home button#play:hover,button#play:hover {background:shade('+cc+',1.12)} #nav button#selected {background:mix('+bg+','+cc+',0.13)}').encode())
  win.queue_draw()
 rgb=()
 for widget in (theme,accent):widget.connect('changed',recolor)
 recolor()
 world=G.SpinButton.new_with_range(0,32,1)
 workers=G.SpinButton.new_with_range(0,32,1);workers.set_value(saved.get('workers',6))
 stream=G.CheckButton(label='Загрузка ресурсов по схеме AMER')
 async_gpu=G.CheckButton(label='Асинхронные вычисления GPU')
 benchmark=G.CheckButton(label='Замер MangoHud • правый Shift + F2 в игре, 60 секунд')
 memory={}
 for key,choices in engine.MEMORY.items():
  w=G.ComboBoxText()
  for v in choices:w.append(str(v),'Авто' if v<0 else 'Отключено' if v==0 else f'{v} МиБ')
  memory[key]=w
 def restore_extra(d):
  for key,w in memory.items():w.set_active_id(str(d.get(key,-1)))
  benchmark.set_active(d.get('benchmark',False))
  world.set_value(d.get('world',0))
  workers.set_value(d.get('workers',6));stream.set_active(d.get('stream',False));async_gpu.set_active(d.get('async_gpu',True))
 restore_extra(saved)
 def tuning():
  dialog=G.Dialog(title='Производительность',transient_for=win,modal=True)
  previous=snapshot()
  dialog.set_default_size(620,395)
  body=box(True,15,'tuning');dialog.get_content_area().add(body)
  heading=add(body,box());label(heading,'Производительность','head',True)
  modern=version.get_active_id() in ('0.7.7','Core 0.1')
  label(heading,engine_name(version.get_active_id()),'section')
  sections=G.Stack();sections.set_transition_type(G.StackTransitionType.CROSSFADE)
  sections.set_transition_duration(145 if motion.get_active() else 0)
  switch=add(body,G.StackSwitcher());switch.set_stack(sections);switch.set_homogeneous(True)
  add(body,sections,True)
  cpu,ram,gpu=[box(True,10) for _ in range(3)]
  for name,title,part in [('cpu','Процессор',cpu),('ram','Память',ram),('gpu','Графика',gpu)]:
   sections.add_titled(part,name,title)
  def setting(parent,title,helptext,control):
   line=add(parent,box(False,18,'rule'));texts=add(line,box(True,4),True)
   label(texts,title);hint=label(texts,helptext,'hint');hint.set_line_wrap(True);hint.set_max_width_chars(48)
   add(line,control);control.set_valign(G.Align.CENTER);control.get_accessible().set_name(title)
  setting(cpu,'Потоки при запуске','0 — авто. В Core при прогреве доступны все потоки с учётом свободной ОЗУ. Число выше нуля задаёт ручной лимит.',workers)
  setting(cpu,'Потоки в игре','0 — авто. Меньше потоков оставляет больше ресурсов для игры.',world)
  world.set_sensitive(modern);stream.set_sensitive(modern)
  add(cpu,stream);label(cpu,'2–4 потока чтения и до 12 ГиБ дискового кэша. Только 0.7.7.','hint')
  setting(ram,'Резерв свободных страниц','Сколько памяти игра может оставить для повторного использования.',memory['arena'])
  setting(ram,'Кэш распаковки','Хранит распакованные ресурсы в ОЗУ. Малый кэш повышает нагрузку на процессор.',memory['inflate'])
  for w in memory.values():w.set_sensitive(modern)
  info=label(ram,'Оба лимита действуют только на ОЗУ. Кэш шейдеров останется на диске.' if modern else 'Для этих параметров выбери VODKA 0.7.7 в настройках лаунчера.','hint')
  info.set_line_wrap(True);info.set_max_width_chars(62)
  def set_ram(a,b):
   memory['arena'].set_active_id(str(a));memory['inflate'].set_active_id(str(b))
  actions=add(ram,box());actions.set_sensitive(modern)
  button(actions,'Экономия ОЗУ',lambda:set_ram(128,64));button(actions,'Авто',lambda:set_ram(-1,-1))
  add(gpu,async_gpu);label(gpu,'Разрешить параллельную обработку задач на видеокарте.','hint')
  add(gpu,benchmark);label(gpu,'Запись начинается по сочетанию клавиш после запуска игры.','hint')
  bottom=add(body,box());label(bottom,'Сохрани профиль перед следующим запуском.','hint',True)
  button(bottom,'Отмена',lambda:dialog.response(G.ResponseType.CANCEL))
  button(bottom,'Применить',lambda:dialog.response(G.ResponseType.OK)).set_name('active')
  dialog.show_all();response=dialog.run()
  if response!=G.ResponseType.OK:restore_extra(previous)
  elif snapshot()!=previous:status.set_text('Параметры изменены. Нажми «Сохранить»')
  for w in (workers,world,stream,async_gpu,benchmark,*memory.values()):w.get_parent().remove(w)
  dialog.destroy()
 button(tools,'Производительность',tuning)

 proton=add(prefs,box());label(proton,'Компоненты','section',True)
 def open_backups():
  vault.DEST.mkdir(mode=0o700,parents=True,exist_ok=True)
  G.show_uri_on_window(win,vault.DEST.as_uri(),Gdk.CURRENT_TIME)
 button(proton,'Копии сохранений',open_backups).set_tooltip_text('До 12 последних изменений. Копия создаётся перед запуском.')
 def full_check(deep=False):
  ticket=(path.get_text(),version.get_active_id())
  vals=values();hud=overlay.get_active();options=snapshot()
  probe_button.set_sensitive(False)
  inspect_button.set_sensitive(False);prefstatus.set_text('Проверяю файлы и команду запуска…')
  def done(text):
   inspect_button.set_sensitive(True);probe_button.set_sensitive(version.get_active_id() in ('0.7.7','Core 0.1'))
   if ticket==(path.get_text(),version.get_active_id()):prefstatus.set_text(text)
  def worker():
   try:
    if deep:
     from launchplan import probe
     text=probe(ticket[0],options)
    else:text=diagnose(ticket[0],vals,hud,ticket[1])
   except Exception as exc:text=str(exc)[-300:]
   GLib.idle_add(done,text)
  threading.Thread(target=worker,daemon=not deep).start()
 probe_button=button(proton,'Проверить EXE',lambda:full_check(True))
 probe_button.set_tooltip_text('0.7.7 • Загрузить EXE и проверить библиотеки через Proton без запуска игры')
 def probe_enabled(*_):probe_button.set_sensitive(inspect_button.get_sensitive() and version.get_active_id() in ('0.7.7','Core 0.1'))
 inspect_button=button(proton,'Проверить запуск',full_check)
 version.connect('changed',probe_enabled);probe_enabled()
 components=label(prefs,'','note');components.set_ellipsize(3);components.set_max_width_chars(80)
 prefstatus=label(prefs,'','pulse',True);prefstatus.set_line_wrap(True);prefstatus.set_max_width_chars(74)
 bottom=add(prefs,box());button(bottom,'Приветственный экран',lambda:(back(),welcome(True)));add(bottom,box(),True)
 button(bottom,'Сохранить и вернуться',lambda:commit()).set_name('play')
 presets_title=add(panel,box());label(presets_title,'Готовые пресеты','section',True)
 current_profile=label(presets_title,'','caption')
 line=add(panel,box(False,3));line.set_valign(G.Align.CENTER)
 fields=[];buttons={};help_rows=[]
 tips=[
 ('Как далеко видны детали','Меньше дальность — меньше нагрузка на процессор.'),
 ('Люди на улицах','Меньше прохожих — легче в оживлённых районах.'),
 ('Машины на дорогах','Уменьши, если игра дёргается в пробках.'),
 ('Чёткость картинки','«Скорость» снижает нагрузку на видеокарту. «Качество» даёт больше деталей.'),
 ('Максимум кадров в секунду','Это верхняя граница. Если частота скачет, попробуй 40 FPS.')]
 def show_mode():
  for i,(name,hint,original) in enumerate(help_rows):
   name.set_text(tips[i][0] if friendly else original);hint.set_visible(friendly)
  easy.set_active(friendly)
 def values():return [v[i] for v,i,w,n in fields]
 def refresh():
  for v,i,w,n in fields:w.set_text(n[i])
  title=next((k for k,v in profiles.items() if values()==v),'Свой профиль')
  current_profile.set_text(title)
  homeProfile.set_text(f'{title}    /    DLSS  {fields[3][2].get_text()}    /    Лимит  {values()[4]} FPS')
  for k,w in buttons.items():w.set_name('active' if values()==profiles[k] else 'preset')
 def apply(v):
  for f,x in zip(fields,v):f[1]=f[0].index(x) if x in f[0] else 0
  refresh()
 for k,v in profiles.items():buttons[k]=button(line,k,lambda v=v:apply(v),True)
 button(line,'Подобрать по ПК',lambda:showpc('main'))
 grid=add(panel,box(True,0),True)
 def field(t,opts,names=None):
  l=add(grid,box(False,1,'rule'),True);text=add(l,box(True,1),True);text.set_valign(G.Align.CENTER)
  name=label(text,t);hint=label(text,tips[len(fields)][1],'hint');help_rows.append((name,hint,t))
  def step(d):
   f[1]=(f[1]+d)%len(opts);refresh()
  for d,sign in [(-1,'‹'),(1,'›')]:
   b=button(l,sign,lambda d=d:step(d));b.set_name('step');b.get_accessible().set_name(t+(' меньше' if d<0 else ' больше'))
   if d<0:
    val=label(l,'','value');val.set_size_request(118,-1);val.set_xalign(.5)
  f=[opts,0,val,names or [str(i)+'%' for i in opts]];fields.append(f)
 field('Дальность прорисовки',list(range(20,101,10)))
 density=[0,10,25,40,50,65,75,85,100]
 field('Пешеходы',density);field('Трафик',density)
 field('Режим DLSS',list(range(4)),['Ультра FPS','Скорость','Баланс','Качество'])
 field('Лимит кадров',[30,40,60],['30 FPS','40 FPS','60 FPS'])
 overlay=add(panel,G.CheckButton(label='Показывать FPS в игре'));overlay.set_active(saved.get('overlay',False))
 apply(saved.get('values',profiles['Больше FPS']))
 row=location;path=add(row,G.Entry(text=detect(),editable=False),True);path.set_position(-1)
 path.set_placeholder_text('Путь к игре');path.set_tooltip_text(path.get_text())
 status=label(panel,'Игра найдена' if path.get_text() else 'Выбери файл игры','caption')
 status.set_max_width_chars(49);status.set_line_wrap(True)
 scanning=False;generation=0
 def verify():
  base=versions[version.get_active_id()]
  proton_dir=P(conf.get('proton',''))
  items=[('VODKA',base/'vodka.exe'),('run.sh',base/'linux/run.sh'),('DLSS',base/'dlss/nvngx_dlss.dll'),(proton_dir.name or 'Proton',proton_dir/'proton')]
  components.set_text('    ·    '.join(('✓ ' if f.is_file() else '× ')+n for n,f in items))
  absent=missing(P(path.get_text())) if path.get_text() else [exe]
  prefstatus.set_text('Не найдены или не читаются: '+', '.join(absent) if absent else 'EXE и три основных архива доступны')
  if pages.get_visible_child_name()=='main':update_status()
  return not absent
 version.connect('changed',lambda *_:verify())
 def choose(file):
  nonlocal generation,scanning
  generation+=1;scanning=False
  path.set_text(str(file));path.set_tooltip_text(str(file));path.set_position(-1)
  verify()
  if pages.get_visible_child_name()!='prefs':
   status.set_text('Игра найдена')
   try:persist_path()
   except OSError as err:status.set_text(str(err))
  update_status()
 def persist_path():
  if not valid(P(path.get_text())):return
  data=engine.profile(state);data['game']=path.get_text()
  engine.store(state,data);baseline['game']=data['game']
 def browse():
  d=G.FileChooserDialog(title='Выбери папку с '+exe,transient_for=win,action=G.FileChooserAction.SELECT_FOLDER)
  d.add_buttons('Отмена',-6,'Выбрать папку',-3)
  if path.get_text():d.set_current_folder(str(P(path.get_text()).parent))
  if d.run()==-3:
   folder=P(d.get_filename());f=locate(folder)
   if f:choose(f)
   else:
    err='Проверь папку. Нет файлов: '+', '.join(missing(folder))
    prefstatus.set_text(err);status.set_text(err)
  d.destroy()
 def scan():
  nonlocal generation,scanning
  generation+=1;ticket=generation;scanning=True
  prefstatus.set_text('Ищу игру на дисках…');update_status()
  def done(found):
   nonlocal scanning
   if generation!=ticket:return
   scanning=False
   if found:choose(found)
   else:prefstatus.set_text('Игра не найдена. Выбери папку вручную');update_status()
  def worker():
   for base in map(P,[H/'Games','/mnt','/run/media','/media']):
    for d,dirs,files in os.walk(base):
     if generation!=ticket:return
     dirs[:]=[s for s in dirs if not s.startswith('.') and s not in ('node_modules','drive_c','target') and len(P(d).relative_to(base).parts)<5]
     for f in files:
      if f.lower()==exe and valid(P(d)/f):
       GLib.idle_add(done,P(d)/f);return
   GLib.idle_add(done,None)
  threading.Thread(target=worker,daemon=True).start()
 button(row,'Автопоиск',scan);button(row,'Обзор',browse)
 def snapshot():
  return dict(arena=int(memory['arena'].get_active_id()),inflate=int(memory['inflate'].get_active_id()),auto_restore=rescue_mode.get_active(),world=world.get_value_as_int(),benchmark=benchmark.get_active(),theme=theme.get_active_id(),accent=accent.get_active_id(),workers=workers.get_value_as_int(),stream=stream.get_active(),async_gpu=async_gpu.get_active(),welcomed=True,fullscreen=fullscreen.get_active(),telemetry=telemetry.get_active(),friendly=friendly,version=version.get_active_id(),motion=motion.get_active(),game=path.get_text(),values=values(),overlay=overlay.get_active())
 baseline=snapshot()
 def undo():
  d=baseline;restore_extra(d)
  apply(d['values']);version.set_active_id(d['version']);motion.set_active(d['motion']);overlay.set_active(d['overlay']);path.set_text(d['game'])
  status.set_text('Изменения отменены')
 def save():
  nonlocal baseline
  data=snapshot()
  engine.store(state,data);baseline=data;status.set_text('Профиль сохранён')
 def update_status(*_):
  ok=valid(P(path.get_text()))
  text=status.get_text()
  if not ok:
   text='Проверяю папки с играми…' if scanning else 'Кажется, у вас не установлена GTA VI. Если это не так, нажмите «Обзор» и выберите папку игры.'
   if not scanning and status.get_text().startswith('Проверь папку'):text+='\n'+status.get_text()
  homeStatus.set_ellipsize(3 if ok else 0);homeStatus.set_line_wrap(True)

  homeStatus.set_text(text);homeStatus.set_tooltip_text(text)
  play.set_visible(ok);findgame.set_visible(not ok);retry.set_visible(not ok and not scanning)
 status.connect('notify::label',update_status)
 def launch():
  nonlocal running
  if running:return
  if not valid(P(path.get_text())):update_status();return
  data=snapshot()
  try:args,env=command(data['game'],data['values'],data['overlay'],True,data['version'],data)
  except (ValueError,OSError,RuntimeError) as exc:status.set_text(str(exc));return
  running='checking';play.set_sensitive(False);panel.set_sensitive(False);restore.set_sensitive(False)
  play.set_label('ПРОВЕРКА…');status.set_text('Проверяю окружение Proton…')
  def event(kind,payload):
   nonlocal running,baseline
   if kind=='started':
    running=payload;baseline=data;reload_history();win.iconify();cache.clear();trim()
    play.set_label('В ИГРЕ');status.set_text('Запуск через Proton…')
   elif kind=='progress':status.set_text(payload);report.set_text(payload)
   elif kind=='sample':meter.set_text(pulse.summary(payload))
   else:
    running=None;panel.set_sensitive(True);play.set_sensitive(True);play.set_label('ИГРАТЬ     ↗')
    if kind=='restored':
     baseline=engine.profile(state);restore_extra(baseline);apply(baseline['values']);overlay.set_active(baseline['overlay'])
    status.set_text(payload);reload_history();win.deiconify();resume()
  def notify(kind,payload):GLib.idle_add(event,kind,payload)
  def worker():
   try:
    record={k:data[k] for k in ('version','values','overlay','arena','inflate','workers','world','stream','async_gpu','benchmark')}
    def prepare():
     engine.store(state,data)
     notify('progress','Проверяю сохранения…')
     backup=vault.snapshot()
     if backup:record['backup']=backup.name
    result=engine.run(R,args,env,record,notify,prepare)
    notify('restored' if result.get('restored') else 'finished',result['report'])
   except Exception as exc:notify('error',str(exc))
  threading.Thread(target=worker,name='external-session').start()
 footer=add(panel,box(False,8));button(footer,'Сохранить',save).set_name('active');button(footer,'Отменить изменения',undo)
 mode=button(tools,'Настройки лаунчера   ↗',lambda:preferences())
 retry=button(foot,'Искать снова',scan);findgame=button(foot,'Обзор    ↗',browse);findgame.set_name('play')
 play=button(foot,'ИГРАТЬ     ↗',launch);play.set_name('play')
 logs=box(True,14,'pane');stack.add_named(logs,'logs')
 bar=add(logs,box());label(bar,'Вывод','head',True)
 source=add(bar,G.ComboBoxText());source.append_text('VODKA');source.append_text('Proton / umu');source.set_active(0)
 historybar=add(logs,box());label(historybar,'PULSE','pulse')
 runs=add(historybar,G.ComboBoxText(),True)
 report=label(logs,'','caption');report.set_line_wrap(True);report.set_max_width_chars(94)
 reuse=label(logs,'','pulse');reuse.set_line_wrap(True);reuse.set_max_width_chars(94)
 entries=[];legacy=['']
 def legacy_read():
  text=pulse.previous_cache()
  def show():
   legacy[0]=text
   if not entries and not running:describe()
  GLib.idle_add(show)
 def describe(*_):
  i=runs.get_active()
  info=pulse.cache_line(entries[i]) if entries and i>=0 else ('Предыдущая VODKA · '+legacy[0] if legacy[0] else '')
  reuse.set_text('' if running else info);reuse.set_visible(bool(info) and not running)
  if running:report.set_text('Показываю текущий сеанс');return
  if i<0 or not entries:report.set_text('Идёт запись первого сеанса' if running else 'Пульс не прощупывается. Пациент… ещё ни разу не запускал игру.');return
  d=entries[i];report.set_text(f"Задержки от 50 мс: {d['hitches']}   ·   Пик GPU: {d['temp'] or '—'} °C   ·   "+d['report']+'\n'+pulse.details(d))
 def rollback():
  if not entries or runs.get_active()<0 or running:return
  d=entries[runs.get_active()];restore_extra(d);apply(d['values']);version.set_active_id(d['version']);overlay.set_active(d['overlay']);select('settings');status.set_text('Параметры восстановлены. Нажми «Сохранить» для записи')
 restore=button(historybar,'Вернуть настройки',rollback);runs.connect('changed',describe)
 def reload_history():
  entries[:]=pulse.history();runs.remove_all();runs.set_sensitive(not running)
  if running:runs.append_text('Сейчас в игре')
  for d in entries:runs.append_text(d['date']+'    /    '+engine_name(d['version'])+'    /    '+str(d['values'][0])+'% дальность')
  if not entries and not running:runs.append_text('Ожидание первого запуска' if not running else 'Игра запущена')
  restore.set_sensitive(bool(entries) and not running);runs.set_active(0);describe()
 reload_history()
 def sync_history(*args):
  nonlocal baseline
  if not running and pulse.history()!=entries:
   reload_history()
   if entries and entries[0].get('restored') and snapshot()==baseline:
    updated=engine.profile(state)
    if 'values' in updated and updated.get('version')==baseline['version']:
     baseline=updated;restore_extra(updated);apply(updated['values']);overlay.set_active(updated.get('overlay',False))
     status.set_text(entries[0]['report'])
  return False
 def changed(monitor,source_file,dest_file,event):
  if any(f and f.get_basename()=='history.json' for f in (source_file,dest_file)):
   GLib.idle_add(sync_history)
 try:
  win.history_watch=Gio.File.new_for_path(str(R)).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES,None)
  win.history_watch.connect('changed',changed)
  win.connect('destroy',lambda *_:win.history_watch.cancel())
 except GLib.Error:
  win.connect('notify::is-active',sync_history)
 def measure():
  nonlocal busy
  if busy or running or not telemetry.get_active() or not win.is_active() or not meter.get_visible():return True
  busy=True
  def deliver(row):
   nonlocal stats,busy
   busy=False;stats=row;meter.set_text(pulse.summary(row) if row else 'Датчики недоступны')

  def worker():GLib.idle_add(deliver,sensors.try_sample())
  threading.Thread(target=worker,daemon=True).start();return True

 scroll=add(logs,G.ScrolledWindow(),True)
 view=G.TextView(editable=False,cursor_visible=False,wrap_mode=G.WrapMode.CHAR,left_margin=12,right_margin=12,top_margin=12)
 scroll.add(view);buf=view.get_buffer();stamp=None
 def poll(*_):
  nonlocal stamp
  if stack.get_visible_child_name()!='logs' or pages.get_visible_child_name()!='main' or not win.get_mapped() or (win.get_window().get_state() & Gdk.WindowState.ICONIFIED):return True
  f=[H/'.cache/vodka/last-run.log',R/'runner.log'][source.get_active()]
  try:
   sid=running if running and running!='checking' else (entries[runs.get_active()].get('id') if entries and runs.get_active()>=0 else None)
   if sid:f=engine.logfile(R,sid,source.get_active())
   key=(f,f.stat().st_mtime_ns)
   if key==stamp:return True
   with f.open('rb') as stream:
    stream.seek(max(0,stream.seek(0,2)-65536));content=stream.read().decode(errors='replace').replace(chr(0),'')
   stamp=key
  except (ValueError,OSError):
   content='Журнал пока не создан. Он появится после запуска игры.';stamp=None
  adj=scroll.get_vadjustment();follow=adj.get_value()+adj.get_page_size()>=adj.get_upper()-15
  pos=adj.get_value();buf.set_text(content or 'Ожидание вывода…')
  def adjust():
   adj.set_value(adj.get_upper() if follow else pos)
  GLib.idle_add(adjust);return True
 runs.connect('changed',poll);source.connect('changed',poll)
 rail=add(main,box(True,0));nav=box(False,0,'nav');
 strip=add(rail,G.DrawingArea());strip.set_size_request(-1,3);add(rail,nav)
 pos=origin=target=0.;started=0.;moving=False
 import catalog,discovery
 mods=box(True,10,'pane');stack.add_named(mods,'mods')
 heading=add(mods,box());label(heading,'Моды','head');count=label(heading,'','section',True)
 adult=False
 favfile=R/'favorites.json';raw_fav=engine.read(favfile)
 favorites={k for k in raw_fav if isinstance(k,str)} if isinstance(raw_fav,list) else set()
 def gate():
  nonlocal adult
  if adult:adult=False
  else:
   dialog=G.MessageDialog(transient_for=win,modal=True,message_type=G.MessageType.WARNING,text='Материалы для взрослых · 18+')
   dialog.format_secondary_text('В этом разделе есть нагота, интимные сцены и жестокое насилие. Открыть до закрытия EXTERNAL?')
   dialog.add_button('Отмена',G.ResponseType.CANCEL);dialog.add_button('Мне есть 18 лет',G.ResponseType.OK)
   dialog.set_default_response(G.ResponseType.CANCEL)
   adult=dialog.run()==G.ResponseType.OK;dialog.destroy()
  age.set_label('Скрыть 18+' if adult else '18+')
  if adult:category.append('18+','18+')
  elif category.get_model()[-1][0]=='18+':
   category.set_active_id('Все');category.remove(len(category.get_model())-1)
  search.set_text('');category.set_active_id('18+' if adult else 'Все');render_mods()
 age=button(heading,'18+',gate)
 search=add(heading,G.SearchEntry());search.set_placeholder_text('Найти мод');search.set_width_chars(21)
 categories=['Все','Автоустановка','Избранное','Установлены','Встроенные','Заявлена VODKA','Экран','Ввод','DualSense']
 categories+=sorted({item[1] for item in discovery.LINKS.values()}-{'18+'})
 category=combo(heading,[(i,i) for i in categories],'Все')
 modinfo=label(mods,'','pulse');modinfo.set_ellipsize(3);modinfo.set_max_width_chars(85)
 riskbar=add(mods,box(False,10))
 auto_switch=add(riskbar,G.Switch());auto_switch.set_valign(G.Align.CENTER)
 auto_switch.set_active(catalog.auto());auto_switch.get_accessible().set_name('Автоустановка модов')
 label(riskbar,'Автоустановка','value')
 risk=label(riskbar,'Сторонний код · риск потери данных и вылетов','hint',True)
 def auto_changed(w,_):
  requested=w.get_active()
  if requested==catalog.auto():return
  if requested:
   dialog=G.MessageDialog(transient_for=win,modal=True,message_type=G.MessageType.WARNING,text='Разрешить сторонние моды?')
   dialog.format_secondary_text('Кнопка «Установить» скачает и включит выбранный мод. При следующем запуске VODKA 0.7.7 загрузит его код с твоими правами. Возможны кража данных, повреждение сохранений и вылеты. SHA-256 проверяет совпадение файла с релизом, но не безопасность.\n\nВыключи тумблер, чтобы при следующем запуске отключить все такие моды. Повторное включение вернёт активные моды.')
   dialog.add_button('Отмена',G.ResponseType.CANCEL);dialog.add_button('Принимаю риск',G.ResponseType.OK)
   dialog.set_default_response(G.ResponseType.CANCEL)
   ok=dialog.run()==G.ResponseType.OK;dialog.destroy()
   if not ok:w.set_active(False);return
  try:catalog.set_auto(requested)
  except (RuntimeError,OSError) as err:
   w.set_active(catalog.auto());modinfo.set_text(str(err));return
  render_mods()
  modinfo.set_text('Выбери мод в категории «Автоустановка»' if requested else 'Внешние моды отключены до повторного согласия')
 auto_switch.connect('notify::active',auto_changed)
 button(riskbar,'Показать доступные',lambda:category.set_active_id('Автоустановка'))
 library=add(mods,box(False,20),True)
 railview=add(library,G.ScrolledWindow());railview.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC)
 rail=box(True,2,'rail');railview.add(rail);railview.set_size_request(200,-1)
 railbuttons={}
 for group_name in categories+['18+']:
  b=button(rail,group_name,lambda n=group_name:category.set_active_id(n))
  b.get_child().set_xalign(0);railbuttons[group_name]=b
 railbuttons['18+'].set_no_show_all(True)
 railview.set_no_show_all(True);rail.show_all()
 def layout_mods(w,allocation):
  side=allocation.width>=1190
  railview.set_visible(side);category.set_visible(not side)
  if side:railview.get_child().show()
 library.connect('size-allocate',layout_mods)
 modscroll=add(library,G.ScrolledWindow(),True);modscroll.set_policy(G.PolicyType.NEVER,G.PolicyType.AUTOMATIC)
 listing=box(True,0);modscroll.add(listing)
 modfoot=add(mods,box());label(modfoot,'Совместимость с игрой не гарантирована','hint',True)
 modbusy=False
 def favorite(k,b):
  updated=favorites^{k}
  try:engine.atomic(favfile,json.dumps(sorted(updated)).encode())
  except OSError as err:modinfo.set_text(str(err));return
  favorites.clear();favorites.update(updated)
  if category.get_active_id()=='Избранное':render_mods()
  else:b.set_label('★' if k in favorites else '☆')
 def radio_panel():
  import music
  dlg=G.Dialog(title='Яндекс Музыка',transient_for=win,modal=True)
  body=box(True,14,'pane');dlg.get_content_area().add(body)
  label(body,'Яндекс Музыка','head')
  label(body,'Linux  /  системный плеер MPRIS','section')
  now=label(body,'Подключение…','hint');now.set_max_width_chars(55);now.set_line_wrap(True)
  controls=add(body,box())
  def refresh_music(action='Status'):
   def work():
    try:msg=music.control(action)
    except Exception as e:msg=str(e)
    GLib.idle_add(now.set_text,msg)
   threading.Thread(target=work,daemon=True).start()
  def start_music():
   try:music.open_app();GLib.timeout_add(2600,refresh_music)
   except Exception as e:now.set_text(str(e))
  button(controls,'Открыть плеер',start_music)
  for title,action in [('Назад','Previous'),('Пуск / пауза','PlayPause'),('Далее','Next'),('Обновить','Status')]:
   button(controls,title,lambda a=action:refresh_music(a))
  label(body,'Музыка играет отдельно от игры. Для колеса радио нужны Windows 11, VISE и мод Marik.','hint').set_line_wrap(True)
  button(body,'Страница мода Marik  ↗',lambda:Gio.AppInfo.launch_default_for_uri('https://gta6-mods.fr/vi-radio-yandex-music-edition/',None))
  dlg.add_button('Закрыть',G.ResponseType.CLOSE);dlg.show_all();refresh_music();dlg.run();dlg.destroy()
 def visit(k):
  if discovery.LINKS[k][1]=='18+' and not adult:return
  try:Gio.AppInfo.launch_default_for_uri('https://gtavimods.org/en/mods/'+k,None)
  except GLib.Error:modinfo.set_text('Не удалось открыть браузер')
 def modrow(k,title,tag,desc,source):
  row=add(listing,box(False,10,'modrow'))
  star=add(row,G.Button(label='★' if k in favorites else '☆'));star.set_name('star')
  star.set_valign(G.Align.CENTER);star.set_tooltip_text('Избранное');star.connect('clicked',lambda b:favorite(k,b))
  col=add(row,box(True,4),True);meta=add(col,box(False,12))
  label(meta,tag.upper(),'section');label(meta,source,'source')
  name=label(col,title,'modtitle');name.set_ellipsize(3);name.set_max_width_chars(34);name.set_tooltip_text(title)
  note=label(col,desc,'hint');note.set_line_wrap(True);note.set_max_width_chars(52)
  actions=add(row,box(False,5));actions.set_valign(G.Align.CENTER)
  return actions
 def render_mods(*_):
  for child in listing.get_children():child.destroy()
  try:state_mod=catalog.read()
  except ValueError as err:modinfo.set_text(str(err));return
  group=state_mod['now'];kind=category.get_active_id();q=search.get_text().strip().casefold()
  railbuttons['18+'].set_visible(adult)
  for n,b in railbuttons.items():b.set_name('selected' if kind==n else '')
  revert.set_sensitive(state_mod.get('previous') is not None)
  for key,(title,tag,desc,flags) in catalog.ITEMS.items():
   if kind not in ('Все',tag) and not (kind=='Встроенные' and flags) and not (kind=='Избранное' and key in favorites) and not (kind=='Установлены' and key in group):continue
   if q not in (title+' '+tag+' '+desc).casefold():continue
   active,rev=group.get(key,[False,0])
   row=modrow(key,title,tag,desc,('Встроено' if flags else 'GitHub · SHA-256')+('  /  Включено' if active else ''))
   def action(text,op,k=key):button(row,text,lambda:modify(k,op))
   if key not in group:action('Добавить' if flags else 'Установить','install')
   else:
    if key=='pad' and rev<len(catalog.PINS)-1:action('Обновить','update')
    action('Выключить' if active else 'Включить','disable' if active else 'enable')
    action('Удалить','remove')
  enabled=auto_switch.get_active() and version.get_active_id()=='0.7.7'
  keys=discovery.visible('Все' if kind in ('Автоустановка','Установлены') else kind,q,adult,favorites)
  for key in keys:
   if kind=='Автоустановка' and key not in catalog.NATIVE:continue
   if kind=='Установлены' and key not in group:continue
   title,tag,desc,vodka=discovery.LINKS[key]
   source='gtavimods.org'+('  /  Заявлена VODKA' if vodka else '')
   if key in catalog.NATIVE:
    source='GitHub · '+catalog.NATIVE[key][0].split('/')[-2]+' · SHA-256'
    if key in group:source+=' · '+('Включён' if enabled and group[key][0] else 'Отключён')
   row=modrow(key,title,tag,desc,source)
   if key in catalog.NATIVE:
    if key not in group:
     install=button(row,'Установить',lambda k=key:modify(k,'install'))
     install.set_sensitive(enabled);install.set_tooltip_text('Скачать и включить при запуске' if enabled else 'Включи автоустановку и выбери VODKA 0.7.7')
    else:
     active=group[key][0]
     toggle=button(row,'Выключить' if active else 'Включить',lambda k=key,op='disable' if active else 'enable':modify(k,op))
     toggle.set_sensitive(enabled)
     button(row,'Удалить',lambda k=key:modify(k,'remove'))
   if key=='vi-radio-yandex-music-edition-643d4f':button(row,'Плеер Linux',radio_panel)
   button(row,'Страница  ↗',lambda k=key:visit(k))
  n=len(listing.get_children());count.set_text(str(n))
  if not n:label(listing,'Ничего не найдено. Измени запрос или категорию.','note')
  listing.show_all()
  if _ and _[0] in (search,category):modscroll.get_vadjustment().set_value(0)
 def modify(key,op):
  nonlocal modbusy
  if modbusy or running:modinfo.set_text('Дождись завершения текущей операции');return
  modbusy=True;mods.set_sensitive(False);play.set_sensitive(False)
  v=version.get_active_id();modinfo.set_text('Проверяю файлы…')
  def done(msg):
   nonlocal modbusy
   modbusy=False;mods.set_sensitive(True);play.set_sensitive(not running);render_mods();modinfo.set_text(msg);modinfo.set_tooltip_text(msg)
  def task():
   try:catalog.change(key,op,v);msg='Сохранено • изменения применятся при следующем запуске 0.7.7'
   except Exception as err:msg=str(err)
   GLib.idle_add(done,msg)
  threading.Thread(target=task,daemon=True).start()
 revert=button(modfoot,'Отменить последнее действие',lambda:modify(None,'restore'))
 search.connect('search-changed',render_mods);category.connect('changed',render_mods)
 def indicator(w,c):
  width=w.get_allocated_width()/max(1,len(tabs));c.set_source_rgb(*rgb);c.rectangle(width*pos+2,0,width-4,3);c.fill()
 def slide(w,clock):
  nonlocal pos,moving
  t=min(1.,(time.monotonic()-started)/.28);pos=origin+(target-origin)*(1-(1-t)**3);w.queue_draw();moving=t<1;return moving
 strip.connect('draw',indicator);nav.set_homogeneous(True);tabs={}
 def select(key):
  nonlocal origin,target,started,moving
  origin=pos;target=list(tabs).index(key);started=time.monotonic()
  if not moving:moving=True;strip.add_tick_callback(slide)
  stack.set_visible_child_name(key);resume()
  for k,b in tabs.items():b.set_name('selected' if k==key else 'tab');b.queue_draw()
  if key=='game':update_status()
  if key=='mods':
   render_mods()
   if not modbusy:modinfo.set_text('VODKA 0.7.7   /   Встроенные эффекты применяются при запуске' if version.get_active_id()=='0.7.7' else 'Моды приостановлены • выбери VODKA 0.7.7 в настройках лаунчера')
  if key=='logs':sync_history()
  poll()
 def icon(w,c,k):
  c.translate(12,12);c.set_line_width(1.9);c.set_line_join(1);c.set_line_cap(1)
  c.set_source_rgb(*(rgb if stack.get_visible_child_name()==k else (.72,.7,.76)))
  if k=='game':
   c.move_to(-6,-9);c.line_to(9,0);c.line_to(-6,9);c.close_path();c.fill()
  elif k=='mods':
   for x,y in [(-9,-9),(2,-9),(-9,2),(2,2)]:c.rectangle(x,y,7,7);c.stroke()
  elif k=='settings':
   for i in range(32):
    a=math.pi*(i-.5)/16;r=10 if i%4<2 else 7.5
    c.line_to(math.cos(a)*r,math.sin(a)*r)
   c.close_path();c.stroke();c.arc(0,0,3,0,math.tau);c.stroke()
  else:
   c.rectangle(-10,-8,20,16);c.stroke();c.move_to(-6,-3);c.line_to(-3,0);c.line_to(-6,3);c.move_to(0,3);c.line_to(5,3);c.stroke()
 for k,t in [('game','Игра'),('settings','Настройки'),('logs','Вывод'),('mods','Моды')]:
  b=add(nav,G.Button(),True);tabs[k]=b;b.connect('clicked',lambda _,k=k:select(k))
  inner=box(False,9);inner.set_halign(G.Align.CENTER);b.add(inner)
  glyph=add(inner,G.DrawingArea());glyph.set_size_request(24,24);glyph.set_valign(G.Align.CENTER);glyph.connect('draw',icon,k)
  label(inner,t);b.get_accessible().set_name(t);b.set_tooltip_text('Ctrl + '+str(len(tabs)))
 def hotkeys(w,e):
  if e.keyval==Gdk.KEY_Escape and pages.get_visible_child_name() in ('prefs','pc'):
   if pages.get_visible_child_name()=='pc':closepc()
   else:back()
   return True
  if e.keyval==Gdk.KEY_F11:toggle_full();return True
  if e.keyval==Gdk.KEY_Escape and full_target:apply_full(False);return True
  if pages.get_visible_child_name()=='main' and e.state & Gdk.ModifierType.CONTROL_MASK and Gdk.KEY_1<=e.keyval<=Gdk.KEY_4:
   select(list(tabs)[e.keyval-Gdk.KEY_1]);return True
  return False
 win.connect('key-press-event',hotkeys)
 intro=box(False,0);intro.set_homogeneous(True);pages.add_named(intro,'intro')
 scene=add(intro,G.Overlay(),True)
 backdrop=G.DrawingArea();scene.add(backdrop)
 def sunset(w,c):
  x,y=w.get_allocated_width(),w.get_allocated_height()
  paint(c,1,x,y,1,1)
  g=cairo.LinearGradient(0,0,0,y)
  for t,o in [(0,.12),(.28,.03),(.58,.42),(.82,.92),(1,1)]:g.add_color_stop_rgba(t,.055,.034,.09,o)
  c.set_source(g);c.paint()
 backdrop.connect('draw',sunset)
 poster=box(True,0,'poster');scene.add_overlay(poster);add(poster,box(),True)
 label(poster,'Добро пожаловать в','hello');label(poster,'EXTERNAL','word')
 label(poster,'Лаунчер для запуска Grand Theft Auto VI','sub')
 label(poster,'made IN4 with codex','credit').set_margin_top(32)
 right=add(intro,box(True,0,'intro'),True)
 options=add(right,box(True,13),True);options.set_valign(G.Align.CENTER)
 def responsive(w,r):
  big=r.width>=1450 and r.height>=850
  if big==getattr(w,'wide',None):return
  w.wide=big
  for item in [right,poster]:
   item.set_margin_start(45 if big else 0);item.set_margin_end(45 if big else 0)
  options.set_spacing(23 if big else 13)
  for item in [panel,logs,prefs,pc,mods]:
   item.set_margin_start(140 if big else 0);item.set_margin_end(140 if big else 0)
  cover.set_margin_start(42 if big else 0);cover.set_margin_end(42 if big else 0)
  cover.set_margin_bottom(42 if big else 0)
  poster.set_margin_bottom(46 if big else 0)
  win.set_name('wide' if big else 'normal')
 win.connect('size-allocate',responsive)
 label(options,'Включить простой режим?','introTitle')
 yes=add(options,G.RadioButton.new_with_label_from_widget(None,'Да, с подсказками'))
 no=add(options,G.RadioButton.new_with_label_from_widget(yes,'Нет, я опытный пользователь'))
 for radio in [yes,no]:radio.set_name('choice')
 explanation=label(options,'','desc');explanation.set_line_wrap(True);explanation.set_max_width_chars(47);explanation.set_size_request(-1,42)
 def explain(*_):
  explanation.set_text('Объясним, как каждая настройка влияет на картинку и плавность игры.' if yes.get_active() else 'Покажем технические названия и выбор версии VODKA без лишних пояснений.')
 yes.connect('toggled',explain)
 def toggle(title,subtitle):
  row=add(options,box(False,8,'rule'));row.set_margin_top(5);row.set_margin_bottom(4)
  words=add(row,box(True,4),True);label(words,title);label(words,subtitle,'desc')
  switch=add(row,G.Switch());switch.set_valign(G.Align.CENTER);switch.get_accessible().set_name(title);return switch
 animate=toggle('Живой фон','Плавная смена кадров в лаунчере')
 fps=toggle('Счётчик FPS','Частота кадров поверх игры')
 msg=label(options,'','desc',True);msg.set_line_wrap(True);msg.set_max_width_chars(43)
 end=add(right,box());end.set_margin_top(12);cancel=button(end,'Назад',lambda:leave(False));add(end,box(),True)
 def leave(commit):
  nonlocal friendly
  if commit:
   friendly=yes.get_active();motion.set_active(animate.get_active());overlay.set_active(fps.get_active())
   try:save()
   except OSError as e:msg.set_text(str(e));return
   status.set_text('Игра найдена' if valid(P(path.get_text())) else 'Укажи путь к игре в настройках')
  show_mode();pages.set_visible_child_name('main');meter.set_visible(telemetry.get_active());update_status();resume()
 finish=button(end,'Завершить    →',lambda:leave(True));finish.set_name('play')
 def welcome(edit):
  cancel.set_visible(edit);meter.hide();msg.set_text('')
  (yes if friendly else no).set_active(True);explain()
  animate.set_active(motion.get_active());fps.set_active(overlay.get_active())
  pages.set_visible_child_name('intro');(yes if friendly else no).grab_focus()
 pc=box(True,18,'prefs');pages.add_named(pc,'pc')
 pchead=add(pc,box());button(pchead,'‹   Назад',lambda:closepc());label(pchead,'Мой ПК','head',True)
 button(pchead,'Обновить',lambda:showpc(pcfrom))
 cols=add(pc,box(False,22),True);cols.set_homogeneous(True)
 specs=add(cols,box(True,10,'pcbox'),True);rec=add(cols,box(True,10,'pcbox'),True)
 label(specs,'Компьютер','section')
 parts=[]
 for name in ['Процессор','Видеокарта','Оперативная память','Экран']:
  section=add(specs,box(True,6),True);section.set_valign(G.Align.CENTER);label(section,name,'note');v=label(section,'—','spec');v.set_line_wrap(True);v.set_max_width_chars(32);parts.append(v)
 label(rec,'Рекомендуемый пресет','section')
 prof=label(rec,'Проверяю…','head')
 details=label(rec,'','spec',True);details.set_line_wrap(True);details.set_max_width_chars(38)
 why=label(rec,'','note');why.set_line_wrap(True);why.set_max_width_chars(40)
 pcfoot=add(pc,box());label(pcfoot,'Оценка по железу, без запуска игры','note',True)
 applypc=button(pcfoot,'Применить пресет',lambda:usepc());applypc.set_name('play')
 pcfrom='main';choice=None;before={};request=0
 def preferences():
  nonlocal before
  before=snapshot();easy.set_active(friendly);pages.set_visible_child_name('prefs');verify()
 def back():
  nonlocal generation,scanning
  generation+=1;scanning=False
  if before:
   rescue_mode.set_active(before['auto_restore']);theme.set_active_id(before['theme']);accent.set_active_id(before['accent']);version.set_active_id(before['version']);path.set_text(before['game']);path.set_tooltip_text(before['game'])
   motion.set_active(before['motion']);fullscreen.set_active(before['fullscreen']);telemetry.set_active(before['telemetry'])
  pages.set_visible_child_name('main');show_mode();update_status();resume()
 def commit():
  nonlocal friendly,generation,scanning,baseline
  generation+=1;scanning=False
  old=friendly;friendly=easy.get_active()
  data=snapshot()
  for k in ('values','overlay','async_gpu','stream','workers','world','benchmark','arena','inflate'):data[k]=baseline[k]
  try:
   engine.store(state,data)
  except OSError as err:
   friendly=old;prefstatus.set_text(str(err));return
  if before['fullscreen']!=data['fullscreen']:apply_full(data['fullscreen'])
  baseline=data;meter.set_visible(telemetry.get_active());pages.set_visible_child_name('main');show_mode();status.set_text('Настройки лаунчера сохранены');update_status();resume()
 def closepc():
  pages.set_visible_child_name(pcfrom);resume()
 def usepc():
  if not choice:return
  apply(profiles[choice]);closepc()
  text='Выбран пресет «'+choice+'». Сохрани его в настройках игры'
  prefstatus.set_text(text);status.set_text(text)
 def showpc(origin):
  nonlocal pcfrom,choice,request
  request+=1;ticket=request;pcfrom=origin;choice=None
  pages.set_visible_child_name('pc');applypc.set_sensitive(False)
  prof.set_text('Проверяю…');details.set_text('');why.set_text('')
  monitor=Gdk.Display.get_default().get_monitor_at_window(win.get_window()).get_geometry()
  def displaypc(cpu,gpu,row):
   nonlocal choice
   if request!=ticket:return
   if row is None:
    for part in parts:part.set_text('—')
    prof.set_text('Нет данных')
    why.set_text('Датчики недоступны. Нажми «Обновить», чтобы попробовать снова.')
    return
   free,total,used,vram,temp=row
   threads=os.cpu_count() or 1
   parts[0].set_text(cpu+' · '+str(threads)+' потоков')
   parts[1].set_text(gpu+(f' · {vram/1024:.0f} ГБ' if vram else ''))
   parts[2].set_text(f'{total/1024:.1f} ГБ · доступно {free/1024:.1f} ГБ')
   parts[3].set_text(f'{monitor.width} × {monitor.height}')
   choice=pulse.recommend(row);prof.set_text(choice)
   draw,crowd,cars,scale,cap=profiles[choice]
   details.set_text(f'Дальность   {draw}%\nПешеходы   {crowd}%\nТрафик   {cars}%\nDLSS   '+['Ультра FPS','Скорость','Баланс','Качество'][scale]+f'\nЛимит   {cap} FPS')
   if not vram:reason='Нет данных NVIDIA. Выбран щадящий профиль. Проверь поддержку DLSS.'
   elif free<9000:reason='Сейчас мало свободной памяти. Снижаем нагрузку в городе.'
   elif vram-used<8000:reason='Мало свободной видеопамяти. Приоритет у скорости рендера.'
   elif choice=='Больше FPS':reason='При таком объёме RAM или числе потоков лучше уменьшить дальность и плотность города. Картинка будет мягче.'
   else:reason='Есть запас памяти и потоков CPU для более плотного города.'
   why.set_text(reason);applypc.set_sensitive(True)
  def inspect():
   cpu='CPU';gpu='Не определена'
   try:
    cpu=next(l.split(':',1)[1].strip().split(' with ')[0] for l in P('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name'))
   except (OSError,StopIteration):pass
   if sensors.gpu():gpu=sensors.gpu().name
   GLib.idle_add(displaypc,cpu,gpu,sensors.try_sample())
  threading.Thread(target=inspect,daemon=True).start()
 select('game')
 display=Gdk.Display.get_default()
 monitors=[display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())]
 if monitors:
  screen=max(monitors,key=lambda m:m.width*m.height)
  win.set_position(G.WindowPosition.NONE);win.move(screen.x+(screen.width-940)//2,screen.y+(screen.height-630)//2)
 if fullscreen.get_active():
  if monitors:win.fullscreen_on_monitor(win.get_screen(),monitors.index(screen))
  else:win.fullscreen()
 win.show_all();show_mode();meter.set_visible(telemetry.get_active());update_status();describe()
 def startup_logs():
  try:
   if engine.recover(R):
    GLib.idle_add(reload_history)
    return
  except (OSError,ValueError) as err:
   GLib.idle_add(status.set_text,'История недоступна: '+str(err))
  if not entries:legacy_read()
 threading.Thread(target=startup_logs,daemon=True).start()
 if not saved.get('welcomed'):welcome(False)
 timers={}
 def sync_timers(*_):
  visible=win.is_active() and win.get_mapped()
  for fn,delay,enabled in [(measure,8,meter.get_mapped() and telemetry.get_active() and not running),(poll,2,logs.get_mapped() and stack.get_visible_child_name()=='logs')]:
   if visible and enabled:
    if fn not in timers:
     timers[fn]=GLib.timeout_add_seconds(delay,fn)
     fn()
   elif fn in timers:GLib.source_remove(timers.pop(fn))
 for widget in (meter,logs,win):
  for signal in ('map','unmap'):widget.connect(signal,sync_timers)
 win.connect('notify::is-active',sync_timers)
 stack.connect('notify::visible-child-name',sync_timers)
 telemetry.connect('toggled',sync_timers)
 sync_timers();GLib.timeout_add(1100,trim)
 if not path.get_text() and '--test' not in sys.argv:scan()
 if '--test' in sys.argv:
  for k in tabs:
   select(k);assert stack.get_visible_child_name()==k
  preferences()
  initial=snapshot()
  for t in ('ink','plum','night'):theme.set_active_id(t)
  for color in ('mint','ice','rose','sun'):accent.set_active_id(color)
  back();assert initial==snapshot()
  def close_tuning():
   for d in G.Window.list_toplevels():
    if isinstance(d,G.Dialog) and d.get_title()=='Производительность':d.response(G.ResponseType.OK)
   return False
  for _ in range(2):GLib.idle_add(close_tuning);tuning()
  assert initial==snapshot()
  search.set_text('ultrawide');render_mods();assert len(listing.get_children())==1
  search.set_text('');render_mods();assert len(listing.get_children())==len(catalog.ITEMS)+len(list(discovery.visible('Все','',False,())))
  for v in profiles.values():
   apply(v);assert values()==v
   for ver in versions:
    args,env=command(path.get_text(),values(),False,True,ver);engine.check(args,env);print(ver,v,'OK')
  print('UI OK',flush=True);a.quit()
app.connect('activate',activate)
sys.exit(app.run(sys.argv[:1]))
