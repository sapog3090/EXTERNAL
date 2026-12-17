use std::io::BufRead;
#[derive(Default)]
pub struct Report {
    pub hitches: usize,
    pub wait: usize,
    pub samples: usize,
    pub median: Option<f32>,
    pub peak: usize,
}
fn field(line: &str, key: &str) -> f32 {
    line.split_whitespace()
        .find_map(|s| s.strip_prefix(key)?.parse().ok())
        .unwrap_or_default()
}
fn before(line: &str, key: &str) -> Option<f32> {
    line.split_once(key)?
        .0
        .split_whitespace()
        .last()?
        .parse()
        .ok()
}
pub fn parse(input: impl BufRead) -> Report {
    let mut r = Report::default();
    let mut fps = Vec::new();
    for line in input.lines().map_while(Result::ok) {
        if line.contains("hitch:")
            && field(&line, "dt_ms=") >= 50.
            && field(&line, "draws=") >= 1000.
        {
            r.hitches += 1;
            if field(&line, "pso_wait_ms=") >= 10. {
                r.wait += 1;
            }
        }
        if line.contains("EXTERNAL shader") {
            r.peak = r
                .peak
                .max(field(&line, "initial=") as usize)
                .max(field(&line, "workers=") as usize);
        }
        if before(&line, " draws/frame").is_some_and(|x| x >= 1000.)
            && let Some(f) = before(&line, " fps,")
            && f.is_finite()
            && f > 0.
        {
            fps.push(f);
        }
    }
    fps.sort_unstable_by(f32::total_cmp);
    r.samples = fps.len();
    if r.samples > 0 {
        r.median = Some((fps[r.samples / 2] + fps[(r.samples - 1) / 2]) / 2.);
    }
    r
}
impl std::fmt::Display for Report {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        if let Some(m) = self.median {
            writeln!(f, "Медиана {m:.1} FPS  ·  Замеров {}", self.samples)?;
        } else {
            writeln!(f, "Недостаточно игровых замеров")?;
        }
        write!(
            f,
            "Задержки от 50 мс — {}   /   с ожиданием PSO — {}",
            self.hitches, self.wait
        )?;
        if self.peak > 0 {
            write!(f, "\nПик активных потоков Core по журналу — {}", self.peak)?;
        }
        Ok(())
    }
}
