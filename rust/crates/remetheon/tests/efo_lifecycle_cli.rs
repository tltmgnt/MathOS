use remetheon::efo::record;
use serde_json::json;
use std::{fs, process::Command, time::{SystemTime, UNIX_EPOCH}};

#[test]
fn cli_registers_preregistered_test_and_emits_supported_falsified_and_unknown_outcomes() {
    let stamp=SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    let dir=std::env::temp_dir().join(format!("remetheon-efo-lifecycle-{}-{stamp}",std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    let binary=env!("CARGO_BIN_EXE_remetheon");
    let hypothesis=record("hypothesis","2025-01-01T00:00:00Z","2025-01-01T00:00:00Z",
        "source-1","measurement is above threshold",json!({"expected":5}),vec![]).unwrap();
    let hyp_path=dir.join("hypothesis.json");
    fs::write(&hyp_path,serde_json::to_vec(&hypothesis).unwrap()).unwrap();
    let test_path=dir.join("registered.json");
    let registered=Command::new(binary).args([
        "efo-register",hyp_path.to_str().unwrap(),"measurement","gt","3",
        "2025-01-02T00:00:00Z","2025-01-03T00:00:00Z",test_path.to_str().unwrap()
    ]).output().unwrap();
    assert!(registered.status.success(),"{}",String::from_utf8_lossy(&registered.stderr));

    for (value,expected) in [("4","supported"),("2","falsified"),("unknown","inconclusive")] {
        let out_path=dir.join(format!("{expected}.json"));
        let evaluated=Command::new(binary).args([
            "efo-evaluate",test_path.to_str().unwrap(),"measurement",
            "2025-01-03T00:00:00Z","2025-01-03T00:00:00Z","source-2",
            value,out_path.to_str().unwrap()
        ]).output().unwrap();
        assert!(evaluated.status.success(),"{}",String::from_utf8_lossy(&evaluated.stderr));
        let outcome:serde_json::Value=serde_json::from_slice(&fs::read(out_path).unwrap()).unwrap();
        assert_eq!(outcome["verdict"],expected);
        assert_eq!(outcome["research_only"],true);
    }
    fs::remove_dir_all(dir).unwrap();
}
