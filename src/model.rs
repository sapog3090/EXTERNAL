use serde::{Deserialize, Serialize};
use std::{
    fs,
    io::Write,
    path::{Path, PathBuf},
    process::Command,
};
#[derive(Clone, Copy, PartialEq)]
pub enum Action {
    Play,
    Probe,
    Prepare,
}
pub fn lease(dir: &Path) -> Result<fs::File, String> {
    let f = fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .read(true)
        .write(true)
        .open(dir.join("session.lock"))
        .map_err(err)?;
    f.try_lock()
        .map_err(|_| "Другой экземпляр EXTERNAL уже использует движок".to_string())?;
    Ok(f)
}
pub const GAME: &str = "game_scarlett_master.exe";
pub const SCALES: [&str; 5] = ["0.5", "0.58", "0.666667", "0.77", "1.0"];
pub const METHODS: [&str; 4] = ["off", "dlss", "fsr", "xess"];
#[derive(Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct Profile {
    pub game: String,
    pub runtime: String,
    pub proton: String,
    pub fps: u8,
    pub scale: usize,
    pub method: usize,
    pub workers: u8,
    pub world: u8,
    pub draw: u8,
    pub crowd: u8,
    pub traffic: u8,
    pub overlay: bool,
    pub asynchronous: bool,
    pub sharp: u8,
}
impl Default for Profile {
    fn default() -> Self {
        Self {
            game: String::new(),
            runtime: String::new(),
            proton: String::new(),
            fps: 30,
            scale: 1,
            method: 0,
            workers: 0,
            world: 0,
            draw: 40,
            crowd: 25,
            traffic: 25,
            overlay: false,
            asynchronous: true,
            sharp: 20,
        }
    }
}
pub fn load(f: &Path) -> Result<Profile, String> {
    let p: Profile = serde_json::from_slice(&fs::read(f).map_err(err)?).map_err(err)?;
    p.limits()?;
    Ok(p)
}
pub fn err(e: impl ToString) -> String {
    e.to_string()
}
impl Profile {
    pub fn detect(home: &Path) -> Self {
        let mut p = Self::default();
        let config = home.join(".config/vodka/launcher-config.json");
        if let Ok(data) = fs::read(config)
            && let Ok(v) = serde_json::from_slice::<serde_json::Value>(&data)
        {
            let l = &v["linux"];
            p.game = l["gameFile"].as_str().unwrap_or_default().into();
            p.proton = l["proton"].as_str().unwrap_or_default().into();
        }
        for root in [
            home.join("Games/EXTERNAL"),
            home.join(".local/share/EXTERNAL-0.1"),
            std::env::current_exe()
                .unwrap_or_default()
                .parent()
                .unwrap_or(home)
                .to_owned(),
        ] {
            for folder in ["runtime-core", "runtime077", ""] {
                let dir = root.join(folder);
                if dir.join("vodka.exe").is_file() {
                    p.runtime = dir.display().to_string();
                    return p;
                }
            }
        }
        p
    }
    pub fn save(&self, f: &Path) -> Result<(), String> {
        self.limits()?;
        let mut tmp = tempfile::NamedTempFile::new_in(f.parent().unwrap()).map_err(err)?;
        tmp.write_all(&serde_json::to_vec_pretty(self).map_err(err)?)
            .map_err(err)?;
        tmp.as_file().sync_all().map_err(err)?;
        tmp.persist(f).map_err(err)?;
        Ok(())
    }
    pub fn limits(&self) -> Result<(), String> {
        if self.draw < 20
            || !self.draw.is_multiple_of(10)
            || !self.sharp.is_multiple_of(10)
            || [self.crowd, self.traffic]
                .iter()
                .any(|v| ![0, 10, 25, 40, 50, 65, 75, 85, 100].contains(v))
            || !matches!(self.fps, 20 | 30 | 40 | 60)
            || self.scale >= SCALES.len()
            || self.method >= METHODS.len()
            || self.workers > 32
            || self.world > 32
            || [self.draw, self.crowd, self.traffic, self.sharp]
                .into_iter()
                .any(|v| v > 100)
        {
            return Err("Параметры профиля вне диапазона".into());
        }
        Ok(())
    }
    pub fn title(&self) -> PathBuf {
        let g = PathBuf::from(&self.game);
        if g.is_dir() { g.join(GAME) } else { g }
    }
    pub fn validate(&self) -> Result<(), String> {
        self.limits()?;
        let g = self.title();
        if !g.is_absolute() || !g.file_name().is_some_and(|s| s.eq_ignore_ascii_case(GAME)) {
            return Err(format!("Выберите {GAME} или его папку"));
        }
        let r = Path::new(&self.runtime);
        #[cfg_attr(windows, allow(unused_mut))]
        let mut files = vec![
            g.clone(),
            g.with_file_name("common.rpf"),
            g.with_file_name("levels.rpf"),
            g.with_file_name("data.rpf"),
            r.join("vodka.exe"),
            r.join("SDL3.dll"),
        ];
        #[cfg(unix)]
        files.extend([
            r.join("linux/run.sh"),
            r.join("linux/common.sh"),
            Path::new(&self.proton).join("proton"),
        ]);
        for file in files {
            if !file.is_absolute()
                || !fs::File::open(&file)
                    .and_then(|f| f.metadata())
                    .is_ok_and(|m| m.is_file() && m.len() > 0)
            {
                return Err(format!("Недоступен файл {}", file.display()));
            }
        }
        Ok(())
    }
    pub fn command(&self, action: Action) -> Command {
        let r = Path::new(&self.runtime);
        #[cfg(unix)]
        let mut c = Command::new("bash");
        #[cfg(windows)]
        let mut c = Command::new(r.join("vodka.exe"));
        c.current_dir(r);
        for (k, _) in std::env::vars_os() {
            if k.to_string_lossy()
                .to_ascii_uppercase()
                .starts_with("LARP_")
            {
                c.env_remove(k);
            }
        }
        #[cfg(unix)]
        {
            c.arg(r.join("linux/run.sh"));
            if action == Action::Probe {
                c.arg("--dry-run");
            }
            if action == Action::Prepare {
                c.args(["--prepare", "balanced"]).arg(self.title());
            } else {
                c.arg(self.title()).arg("--");
            }
            c.env("VODKA_RUNNER", "proton")
                .env("PROTONPATH", &self.proton)
                .env("PROTON_ENABLE_NVAPI", "1");
            if let Some(home) = std::env::var_os("HOME") {
                let h = PathBuf::from(home);
                c.env("WINEPREFIX", h.join(".local/share/vodka/proton"))
                    .env("LARP_MNK_BINDINGS", h.join(".config/vodka/bindings.ini"));
            }
        }
        #[cfg(windows)]
        {
            if action == Action::Prepare {
                c.arg("prepare-shaders")
                    .arg(self.title().parent().unwrap())
                    .args(["--prepare-mode", "balanced"]);
            } else {
                c.arg("run").arg(self.title());
            }
            if action == Action::Play {
                c.arg("--execute");
            }
        }
        if action != Action::Prepare {
            c.args(["--console", "series-s"]);
        }
        c.env("EXTERNAL_PACING", "adaptive").env(
            "EXTERNAL_SHADER_BURST",
            if self.workers == 0 { "1" } else { "0" },
        );
        for (key, value) in [
            ("NO_MODS", "1"),
            ("SUBMIT_AHEAD", "1"),
            ("DEFER_LISTS", "auto"),
            ("TEXTURE_DETAIL", "full"),
            ("FRAME_GENERATION", "off"),
            ("LAZY_PIPELINES", "1"),
            ("LAZY_DRAWN_REPLAY", "1"),
            ("NO_PRELOAD_DEPTH", "auto"),
            ("WARM_SIBLINGS", "1"),
            ("CUT_PSO_PRELOAD", "1"),
            ("UPSCALER", METHODS[self.method]),
            ("UPSCALER_SCALE", SCALES[self.scale]),
            ("DEPTH_OF_FIELD", "off"),
            ("SHARPENER", "rcas"),
            ("LOG", "info"),
        ] {
            c.env(format!("LARP_{key}"), value);
        }
        for (k, v) in [
            ("DRAW_SCALE", self.draw),
            ("CROWD_DENSITY", self.crowd),
            ("TRAFFIC_DENSITY", self.traffic),
        ] {
            c.env(format!("LARP_{k}"), format!("{v}%"));
        }
        for (k, v) in [
            ("PIPELINE_WORKERS", self.workers),
            ("IN_WORLD_PIPELINE_WORKERS", self.world),
        ] {
            if v > 0 {
                c.env(format!("LARP_{k}"), v.to_string());
            }
        }
        c.env(
            "LARP_SHARPENING",
            format!("{:.1}", self.sharp as f32 / 100.),
        )
        .env("LARP_FRAME_RATE", self.fps.to_string())
        .env(
            "LARP_ASYNC_COMPUTE",
            u8::from(self.asynchronous).to_string(),
        )
        .env("LARP_PERF_OVERLAY", u8::from(self.overlay).to_string())
        .env("LARP_DLSS_PATH", r.join("dlss"))
        .env("LARP_STREAMLINE_DIR", r.join("streamline"));
        c
    }
}
