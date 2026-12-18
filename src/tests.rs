use super::*;
#[test]
fn rejects_partial_install() {
    let t = tempfile::tempdir().unwrap();
    let p = Profile {
        game: t.path().display().to_string(),
        ..Default::default()
    };
    assert!(p.validate().unwrap_err().contains(GAME));
}
#[test]
fn invalid_limits() {
    for s in [r#"{"fps":0}"#, r#"{"workers":99}"#, r#"{"scale":7}"#] {
        let p: Profile = serde_json::from_str(s).unwrap();
        assert!(p.limits().is_err());
    }
}
#[test]
fn save_roundtrip() {
    let t = tempfile::tempdir().unwrap();
    let f = t.path().join("profile.json");
    let mut p = Profile::default();
    p.save(&f).unwrap();
    p.fps = 60;
    p.save(&f).unwrap();
    assert_eq!(load(&f).unwrap().fps, 60);
    fs::write(&f, "{").unwrap();
    assert!(load(&f).is_err());
}
#[test]
fn launch_contract() {
    let p = Profile {
        game: "/game folder".into(),
        runtime: "/engine".into(),
        ..Default::default()
    };
    for play in [true, false] {
        let cmd = p.command(if play { Action::Play } else { Action::Probe });
        let args: Vec<_> = cmd.get_args().collect();
        assert_eq!(args.iter().any(|a| *a == "--dry-run"), !play && cfg!(unix));
        assert_eq!(
            args.iter().any(|a| *a == "--execute"),
            play && cfg!(windows)
        );
        assert!(
            cmd.get_envs()
                .any(|(k, v)| k == "EXTERNAL_SHADER_BURST" && v.unwrap() == "1")
        );
        assert!(
            !cmd.get_envs()
                .any(|(k, v)| k == "LARP_PIPELINE_WORKERS" && v.is_some())
        );
    }
}
#[test]
fn preparation_never_executes() {
    let p = Profile {
        game: "/game/game_scarlett_master.exe".into(),
        workers: 5,
        ..Default::default()
    };
    let cmd = p.command(Action::Prepare);
    let args: Vec<_> = cmd.get_args().collect();
    assert!(args.iter().any(|a| *a == "balanced"));
    assert!(!args.iter().any(|a| *a == "--execute" || *a == "--console"));
    assert!(
        cmd.get_envs()
            .any(|(k, v)| k == "LARP_PIPELINE_WORKERS" && v.unwrap() == "5")
    );
}
#[test]
fn report_filters_menus() {
    let input=b"90 fps, 11 ms/frame, 3 draws/frame\n29.7 fps, 33 ms/frame, 1200 draws/frame\nhitch: dt_ms=55 draws=2000 pso_wait_ms=12\nhitch: dt_ms=120 draws=10\n";
    let result = report::parse(&input[..]);
    assert_eq!((result.hitches, result.wait, result.samples), (1, 1, 1));
    assert_eq!(result.median, Some(29.7));
}
#[test]
fn exclusive_session() {
    let dir = tempfile::tempdir().unwrap();
    let lock = lease(dir.path()).unwrap();
    assert!(lease(dir.path()).is_err());
    drop(lock);
    assert!(lease(dir.path()).is_ok());
}
#[test]
fn game_and_dependencies_are_checked() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path();
    fs::create_dir(path.join("linux")).unwrap();
    let p = Profile {
        game: path.display().to_string(),
        runtime: path.display().to_string(),
        proton: path.display().to_string(),
        ..Default::default()
    };
    for name in [
        GAME,
        "common.rpf",
        "levels.rpf",
        "data.rpf",
        "vodka.exe",
        "SDL3.dll",
        "proton",
        "linux/run.sh",
        "linux/common.sh",
    ] {
        fs::write(path.join(name), b"sample").unwrap();
    }
    p.validate().unwrap();
    fs::write(path.join("levels.rpf"), b"").unwrap();
    assert!(p.validate().unwrap_err().contains("levels.rpf"));
}
#[test]
fn balanced_settings_reach_engine() {
    let p = Profile {
        method: 1,
        scale: 1,
        draw: 60,
        traffic: 40,
        crowd: 40,
        world: 3,
        ..Default::default()
    };
    let cmd = p.command(Action::Play);
    for (k, v) in [
        ("LARP_UPSCALER", "dlss"),
        ("LARP_UPSCALER_SCALE", "0.58"),
        ("LARP_DRAW_SCALE", "60%"),
        ("LARP_CROWD_DENSITY", "40%"),
        ("LARP_TRAFFIC_DENSITY", "40%"),
        ("LARP_IN_WORLD_PIPELINE_WORKERS", "3"),
        ("LARP_NO_MODS", "1"),
        ("LARP_DEFER_LISTS", "auto"),
    ] {
        assert!(
            cmd.get_envs()
                .any(|(key, val)| key == k && val.unwrap() == v)
        );
    }
}

#[test]
fn core_catalog_is_complete_and_searchable() {
    let names = components();
    assert_eq!(names.len(), 411);
    assert_eq!(
        names
            .values()
            .collect::<std::collections::BTreeSet<_>>()
            .len(),
        names.len()
    );
    assert_eq!(
        names["crates/larp-gpu/src/list/thin.rs"],
        "OO FUCK IT A SO FAT DOG"
    );
}

#[test]
fn super_catalog_keeps_the_fat_dog_and_names_performance_components() {
    let names = components();
    assert_eq!(
        names["crates/larp-gpu/src/list/thin.rs"],
        "OO FUCK IT A SO FAT DOG"
    );
    assert_eq!(
        names["crates/larp-gpu/src/frame/adaptive.rs"],
        "The Turbo Goose Fights a Sleepy Stopwatch"
    );
    assert_eq!(
        names["crates/larp-gpu/src/list/thin/order.rs"],
        "Grandma Drift-Sorts the Apocalypse"
    );
    assert_eq!(
        names["crates/larp-gpu/src/pipeline/make/burst.rs"],
        "Nuclear Noodles Summon the Shader Goblins"
    );
}

#[test]
fn super_catalog_covers_the_new_frame_timer() {
    let names = components();
    assert_eq!(
        names["crates/larp-gpu/src/frame/tick_division.rs"],
        "A Furious Stopwatch Divides by a Turbo Potato"
    );
}
