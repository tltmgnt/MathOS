use remetheon::efo::record;
use serde_json::json;
use std::{fs, process::Command, time::{SystemTime, UNIX_EPOCH}};

fn temp_dir() -> std::path::PathBuf {
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    let path = std::env::temp_dir().join(format!("remetheon-efo-lifecycle-{}-{stamp}", std::process::id()));
    fs::create_dir_all(&path).unwrap();
    path
}

#[test]
fn cli_registers_and_evaluates_preregistered_hypothesis() {
    let prior = record("observation", "2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z",
        "fixture", "baseline", json!({"n":1}), vec![]).unwrap();
    let hypothesis = record("hypothesis", "2025-01-02T00:00:00Z", "2025-01-02T00:00:00Z",
        "fixture", "score rises above 2", json!({"prediction":3}),
        vec![prior.digest().unwrap()]).unwrap();
    let dir = temp_dir();
    let hypothesis_path = dir.join("hypothesis.json");
    let test_path = dir.join("test.json");
    fs::write(&hypothesis_path, serde_json::to_vec_pretty(&hypothesis).unwrap()).unwrap();
    let binary = env!("CARGO_BIN_EXE_remetheon");
    let registered = Command::new(binary).args([
        "efo-register", hypothesis_path.to_str().unwrap(), "score", "gt", "2",
        "2025-01-03T00:00:00Z", "2025-01-05T00:00:00Z", test_path.to_str().unwrap(),
    ]).output().unwrap();
    assert!(registered.status.success(), "{}", String::from_utf8_lossy(&registered.stderr));
    let metadata: serde_json::Value = serde_json::from_slice(&registered.stdout).unwrap();
    assert_eq!(metadata["status"], "registered");
    assert_eq!(metadata["research_only"], true);

    for (value, expected) in [("3", "supported"), ("1", "falsified"), ("unknown", "inconclusive")] {
        let outcome_path = dir.join(format!("{expected}.json"));
        let evaluated = Command::new(binary).args([
            "efo-evaluate", test_path.to_str().unwrap(), "score",
            "2025-01-05T00:00:00Z", "2025-01-05T00:01:00Z", "fixture",
            value, outcome_path.to_str().unwrap(),
        ]).output().unwrap();
        assert!(evaluated.status.success(), "{}", String::from_utf8_lossy(&evaluated.stderr));
        let result: serde_json::Value = serde_json::from_slice(&evaluated.stdout).unwrap();
        assert_eq!(result["status"], expected);
        assert_eq!(result["research_only"], true);
        let stored: serde_json::Value = serde_json::from_slice(&fs::read(outcome_path).unwrap()).unwrap();
        assert_eq!(stored["verdict"], expected);
    }
    fs::remove_dir_all(dir).unwrap();
}
