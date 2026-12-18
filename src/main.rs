#![cfg_attr(windows, windows_subsystem = "windows")]
mod model;
mod report;
use eframe::egui::{self, Color32, RichText};
use model::*;
use std::{
    fs,
    path::PathBuf,
    process::{Child, Stdio},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
#[cfg(test)]
mod tests;
const GOLD: Color32 = Color32::from_rgb(255, 176, 112);
fn components() -> std::collections::BTreeMap<String, String> {
    serde_json::from_str(include_str!("components.json")).expect("invalid Core catalog")
}
struct App {
    names: std::collections::BTreeMap<String, String>,
    query: String,
    p: Profile,
    dir: PathBuf,
    status: String,
    tab: usize,
    child: Option<(Child, Instant, fs::File)>,
    logs: String,
    pending: Option<std::sync::mpsc::Receiver<String>>,
    smoke: bool,
    logo: egui::TextureHandle,
}
impl App {
    fn save_profile(&self) -> Result<(), String> {
        self.p.save(&self.dir.join("profile.json"))
    }
    fn start(&mut self, action: Action) -> Result<(), String> {
        self.p.validate()?;
        let guard = lease(&self.dir)?;
        self.save_profile()?;
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(err)?
            .as_millis();
        let file = self.dir.join(format!("{stamp}.log"));
        let log = fs::File::create_new(&file).map_err(err)?;
        let mut cmd = self.p.command(action);
        cmd.env("LARP_LOG_FILE", file.with_extension("core.log"));
        cmd.stdout(Stdio::from(log.try_clone().map_err(err)?))
            .stderr(Stdio::from(log));
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x08000000);
        }
        let child = cmd.spawn().map_err(err)?;
        self.child = Some((child, Instant::now(), guard));
        self.status = match action {
            Action::Play => "Запущен процесс игры",
            Action::Probe => "Проверка импорта модулей",
            Action::Prepare => "Подготовка шейдеров",
        }
        .into();
        self.logs = format!("{}\n", file.display());
        Ok(())
    }
    fn poll(&mut self, ctx: &egui::Context) {
        if let Some((child, t, _)) = &mut self.child {
            ctx.request_repaint_after(Duration::from_millis(500));
            let result = match child.try_wait() {
                Ok(None) => return,
                Ok(Some(s)) => format!("{s}"),
                Err(e) => e.to_string(),
            };
            self.status = format!("Завершено за {} с  ·  {result}", t.elapsed().as_secs());
            self.logs.push_str(&self.status);
            self.child = None;
        }
    }
    fn paths(&mut self, ui: &mut egui::Ui) {
        ui.heading("Установка");
        ui.label("Укажите абсолютные пути. Папки можно перетащить в окно по одной.");
        let p = &mut self.p;
        for (label, v) in [
            ("Игра  /  папка или game_scarlett_master.exe", &mut p.game),
            ("Движок  /  папка с vodka.exe", &mut p.runtime),
            ("GE-Proton  /  папка с proton", &mut p.proton),
        ] {
            if cfg!(windows) && label.starts_with("GE") {
                continue;
            }
            ui.add_space(10.);
            ui.label(label);
            ui.add(egui::TextEdit::singleline(v).desired_width(f32::INFINITY));
        }
        ui.add_space(14.);
        if ui.button("Проверить файлы").clicked() {
            self.status = self
                .p
                .validate()
                .map(|_| "Основные файлы доступны".into())
                .unwrap_or_else(|e| e);
        }
        ui.label("Используйте только доверенную сборку движка. Сторонние моды отключены.");
    }
    fn graphics(&mut self, ui: &mut egui::Ui) {
        let p = &mut self.p;
        ui.heading("Профиль изображения");
        ui.add_space(10.);
        ui.horizontal_wrapped(|ui| {
            for (name, fps, scale, draw, density) in [
                ("Плавность", 60, 0, 40, 25),
                ("Баланс", 30, 1, 60, 40),
                ("Детали", 30, 2, 80, 65),
            ] {
                if ui.button(name).clicked() {
                    p.fps = fps;
                    p.scale = scale;
                    p.draw = draw;
                    p.crowd = density;
                    p.traffic = density;
                }
            }
        });
        ui.add_space(12.);
        choices(ui, "Лимит FPS", &mut p.fps, &[20, 30, 40, 60]);
        ui.horizontal_wrapped(|ui| {
            ui.label("Сглаживание");
            for (i, label) in ["TAAU", "DLSS", "FSR", "XeSS"].iter().enumerate() {
                ui.selectable_value(&mut p.method, i, *label);
            }
        });
        ui.add_enabled_ui(p.method != 0, |ui| {
            ui.horizontal_wrapped(|ui| {
                ui.label("Масштаб");
                for (i, label) in ["50%", "58%", "67%", "77%", "100%"].iter().enumerate() {
                    ui.selectable_value(&mut p.scale, i, *label);
                }
            });
        });
        ui.add(
            egui::Slider::new(&mut p.sharp, 0..=100)
                .step_by(10.)
                .text("Резкость RCAS"),
        );
        ui.add(
            egui::Slider::new(&mut p.draw, 20..=100)
                .step_by(10.)
                .text("Дальность прорисовки"),
        );
        for (s, v) in [("Люди", &mut p.crowd), ("Трафик", &mut p.traffic)] {
            choices(ui, s, v, &[0, 10, 25, 40, 50, 65, 75, 85, 100]);
        }
        ui.label("Полные текстуры   /   Генерация кадров выключена");
    }
    fn engine(&mut self, ui: &mut egui::Ui) {
        ui.heading("Компиляция шейдеров");
        ui.add_space(12.);
        ui.label("При значении 0 Core регулирует нагрузку по запасу памяти и числу процессоров.");
        ui.add(egui::Slider::new(&mut self.p.workers, 0..=32).text("Потоки при загрузке"));
        ui.add(egui::Slider::new(&mut self.p.world, 0..=32).text("Потоки в игре"));
        ui.checkbox(&mut self.p.asynchronous, "Асинхронные вычисления GPU");
        ui.checkbox(
            &mut self.p.overlay,
            "Показывать показатели производительности",
        );
        ui.separator();
        if ui.button("Подготовить шейдеры  ·  Balanced").clicked()
            && let Err(e) = self.start(Action::Prepare)
        {
            self.status = e;
        }
        ui.label("Проверка загружает модули игры и завершает процесс до начала игрового сеанса.");
        if ui.button("Проверить загрузку модулей").clicked()
            && let Err(e) = self.start(Action::Probe)
        {
            self.status = e;
        }
    }
}
fn choices(ui: &mut egui::Ui, title: &str, v: &mut u8, options: &[u8]) {
    ui.horizontal_wrapped(|ui| {
        ui.label(title);
        for &n in options {
            ui.selectable_value(v, n, n.to_string());
        }
    });
}
impl eframe::App for App {
    fn update(&mut self, ctx: &egui::Context, _: &mut eframe::Frame) {
        self.poll(ctx);
        if let Some(rx) = &self.pending
            && let Ok(msg) = rx.try_recv()
        {
            self.logs = msg;
            self.pending = None;
        }
        if self.smoke && ctx.cumulative_pass_nr() > 2 {
            ctx.send_viewport_cmd(egui::ViewportCommand::Close);
        }
        if self.smoke {
            ctx.request_repaint();
        }
        let busy = self.child.is_some();
        if busy && ctx.input(|i| i.viewport().close_requested()) {
            ctx.send_viewport_cmd(egui::ViewportCommand::CancelClose);
            self.status = "Дождитесь завершения процесса".into();
        }
        if !busy {
            for f in ctx.input(|i| i.raw.dropped_files.clone()) {
                if let Some(path) = f.path {
                    let s = path.display().to_string();
                    if path.join("vodka.exe").is_file() {
                        self.p.runtime = s;
                    } else if path.join("proton").is_file() {
                        self.p.proton = s;
                    } else {
                        self.p.game = s;
                    }
                }
            }
        }
        egui::TopBottomPanel::bottom("footer").show(ctx, |ui| {
            ui.add_space(9.);
            ui.horizontal_wrapped(|ui| {
                ui.add_enabled_ui(!busy, |ui| {
                    if ui
                        .add_sized(
                            [144., 38.],
                            egui::Button::new(
                                RichText::new("ИГРАТЬ").strong().color(Color32::BLACK),
                            )
                            .fill(GOLD),
                        )
                        .clicked()
                        && let Err(e) = self.start(Action::Play)
                    {
                        self.status = e;
                    }
                    if ui.button("Сохранить").clicked() {
                        self.status = self
                            .save_profile()
                            .map(|_| "Профиль сохранён".into())
                            .unwrap_or_else(|e| e);
                    }
                });
                if busy {
                    ui.spinner();
                }
                ui.label(&self.status);
            });
            ui.add_space(8.);
        });
        egui::SidePanel::left("nav")
            .resizable(false)
            .exact_width(190.)
            .show(ctx, |ui| {
                ui.add_space(25.);
                ui.horizontal(|ui| {
                    ui.image((self.logo.id(), egui::vec2(36., 36.)));
                    ui.label(
                        RichText::new("EXTERNAL")
                            .size(19.)
                            .strong()
                            .color(egui::Color32::from_rgb(241, 235, 222)),
                    );
                });
                ui.label("1.0   /   SUPER");
                ui.add_space(34.);
                for (i, s) in ["Установка", "Графика", "Движок", "Журнал", "Компоненты"]
                    .iter()
                    .enumerate()
                {
                    ui.selectable_value(&mut self.tab, i, *s);
                    ui.add_space(9.);
                }
                ui.separator();
                ui.label(format!(
                    "{} FPS   ·   {}",
                    self.p.fps,
                    ["TAAU", "DLSS", "FSR", "XeSS"][self.p.method]
                ));
            });
        egui::CentralPanel::default().show(ctx, |ui| {
            ui.add_space(20.);
            egui::ScrollArea::vertical().show(ui, |ui| {
                if self.tab == 4 {
                    ui.heading("Core 1.0 SUPER · The Goblin FPS Circus");
                    ui.add(
                        egui::TextEdit::singleline(&mut self.query)
                            .hint_text("Поиск по названию или пути")
                            .desired_width(f32::INFINITY),
                    );
                    let needle = self.query.trim().to_lowercase();
                    let rows: Vec<_> = self
                        .names
                        .iter()
                        .filter(|(path, name)| {
                            needle.is_empty()
                                || path.to_lowercase().contains(&needle)
                                || name.to_lowercase().contains(&needle)
                        })
                        .collect();
                    ui.label(format!("Найдено {} из {}", rows.len(), self.names.len()));
                    for (path, name) in rows {
                        ui.separator();
                        ui.label(RichText::new(name).color(GOLD).strong());
                        ui.small(path);
                    }
                } else if self.tab == 3 {
                    ui.heading("Журнал запусков");
                    ui.label("Выберите .core.log для анализа FPS или .log для просмотра вывода.");
                    ui.label(&self.logs);
                    let mut paths: Vec<_> = fs::read_dir(&self.dir)
                        .into_iter()
                        .flatten()
                        .flatten()
                        .map(|e| e.path())
                        .filter(|p| p.extension().is_some_and(|s| s == "log"))
                        .collect();
                    paths.sort();
                    for p in paths.iter().rev().take(20) {
                        if ui
                            .button(p.file_name().unwrap().to_string_lossy())
                            .clicked()
                        {
                            if p.to_string_lossy().ends_with(".core.log") {
                                if let Ok(f) = fs::File::open(p) {
                                    let (tx, rx) = std::sync::mpsc::channel();
                                    self.pending = Some(rx);
                                    let ctx = ctx.clone();
                                    std::thread::spawn(move || {
                                        let _ = tx.send(
                                            report::parse(std::io::BufReader::new(f)).to_string(),
                                        );
                                        ctx.request_repaint();
                                    });
                                }
                            } else {
                                ctx.open_url(egui::OpenUrl::new_tab(format!(
                                    "file:///{}",
                                    p.display()
                                        .to_string()
                                        .replace('\\', "/")
                                        .trim_start_matches('/')
                                )));
                            }
                        }
                    }
                } else {
                    ui.add_enabled_ui(!busy, |ui| match self.tab {
                        0 => self.paths(ui),
                        1 => self.graphics(ui),
                        _ => self.engine(ui),
                    });
                }
            });
        });
    }
}
fn main() -> Result<(), String> {
    let home = PathBuf::from(
        std::env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" })
            .ok_or("Home unavailable")?,
    );
    let dir = if cfg!(windows) {
        home.join("AppData/Local/EXTERNAL")
    } else {
        home.join(".local/share/external-rust")
    };
    fs::create_dir_all(&dir).map_err(err)?;
    let file = dir.join("profile.json");
    let (p, status) = if file.exists() {
        match load(&file) {
            Ok(p) => (p, "Профиль загружен".into()),
            Err(e) => {
                fs::copy(
                    &file,
                    dir.join(format!("invalid-{}.json", std::process::id())),
                )
                .map_err(err)?;
                (
                    Profile::detect(&home),
                    format!("Копия повреждённого профиля сохранена. {e}"),
                )
            }
        }
    } else {
        (
            Profile::detect(&home),
            "Проверьте пути перед запуском".into(),
        )
    };
    let args: Vec<_> = std::env::args().collect();
    if let Some(i) = args.iter().position(|s| s == "--report") {
        let f = fs::File::open(args.get(i + 1).ok_or("Missing log")?).map_err(err)?;
        println!("{}", report::parse(std::io::BufReader::new(f)));
        return Ok(());
    }
    if args.iter().any(|s| s == "--check") {
        return p.validate();
    }
    if args.iter().any(|s| s == "--dry-run") {
        p.validate()?;
        let _guard = lease(&dir)?;
        return if p.command(Action::Probe).status().map_err(err)?.success() {
            Ok(())
        } else {
            Err("Module check failed".into())
        };
    }
    let smoke = args.iter().any(|s| s == "--smoke");
    let icon = eframe::icon_data::from_png_bytes(include_bytes!("../packaging/external.png"))
        .map_err(err)?;
    let pixels = egui::ColorImage::from_rgba_unmultiplied(
        [icon.width as usize, icon.height as usize],
        &icon.rgba,
    );
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_icon(icon)
            .with_inner_size([960., 580.])
            .with_min_inner_size([710., 460.]),
        ..Default::default()
    };
    eframe::run_native(
        "EXTERNAL 1.0 SUPER",
        options,
        Box::new(move |cc| {
            cc.egui_ctx.set_visuals(egui::Visuals::dark());
            cc.egui_ctx.style_mut(|s| {
                s.spacing.item_spacing = egui::vec2(10., 10.);
                s.spacing.button_padding = egui::vec2(12., 7.);
                s.visuals.override_text_color = Some(Color32::from_rgb(223, 225, 230));
                s.visuals.panel_fill = Color32::from_rgb(24, 25, 32);
                s.visuals.selection.bg_fill = Color32::from_rgb(124, 67, 44);
            });
            Ok(Box::new(App {
                logo: cc.egui_ctx.load_texture(
                    "external-logo",
                    pixels,
                    egui::TextureOptions::LINEAR,
                ),
                p,
                dir,
                status,
                names: components(),
                query: String::new(),
                tab: 0,
                child: None,
                logs: String::new(),
                pending: None,
                smoke,
            }))
        }),
    )
    .map_err(err)
}
