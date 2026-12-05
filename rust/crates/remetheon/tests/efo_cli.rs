use remetheon::efo::{evaluate_test, record, register_test};
use serde_json::json;
use std::{fs, process::Command, time::{SystemTime, UNIX_EPOCH}};

fn temp_dir() -> std::path::PathBuf {
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    let path = std::env::temp_dir().join(format!("remetheon-efo-cli-{}-{stamp}", std::process::id()));
    fs::create_dir_all(&path).unwrap();
    path
}

#[test]
fn efo_export_and_verify_cli_round_trip_and_reject_tampering() {
    let observed = record(
        "observation", "2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z",
        "dataset-a", "baseline observation", json!({"score": 2}), vec![],
    ).unwrap();
    let hypothesis = record(
        "hypothesis", "2025-01-02T00:00:00Z", "2025-01-02T00:00:00Z",
        "dataset-a", "score exceeds 3", json!({"prediction": 4}),
        vec![observed.digest().unwrap()],
    ).unwrap();
    let test = register_test(&hypothesis, "score", "gt", 3.0,
        "2025-01-03T00:00:00Z", "2025-01-05T00:00:00Z").unwrap();
    let outcome = evaluate_test(&test, "score", "2025-01-05T00:00:00Z",
        "2025-01-05T00:00:00Z", "dataset-a", Some(4.0)).unwrap();

    let dir = temp_dir();
    let records = dir.join("records.json");
    let tests = dir.join("tests.json");
    let outcomes = dir.join("outcomes.json");
    let export = dir.join("bundle.json");
    fs::write(&records, serde_json::to_vec(&vec![observed, hypothesis]).unwrap()).unwrap();
    fs::write(&tests, serde_json::to_vec(&vec![test]).unwrap()).unwrap();
    fs::write(&outcomes, serde_json::to_vec(&vec![outcome]).unwrap()).unwrap();

    let binary = env!("CARGO_BIN_EXE_remetheon");
    let created = Command::new(binary).args([
        "efo-export", records.to_str().unwrap(), tests.to_str().unwrap(),
        outcomes.to_str().unwrap(), export.to_str().unwrap(),
    ]).output().unwrap();
    assert!(created.status.success(), "{}", String::from_utf8_lossy(&created.stderr));

    let checked = Command::new(binary).args(["efo-verify", export.to_str().unwrap()]).output().unwrap();
    assert!(checked.status.success(), "{}", String::from_utf8_lossy(&checked.stderr));
    let report: serde_json::Value = serde_json::from_slice(&checked.stdout).unwrap();
    assert_eq!(report["status"], "verified_structural_integrity");
    assert_eq!(report["records"], 2);
    assert_eq!(report["tests"], 1);
    assert_eq!(report["outcomes"], 1);
    assert_eq!(report["mathematical_truth_verified"], false);

    let mut bundle: serde_json::Value = serde_json::from_slice(&fs::read(&export).unwrap()).unwrap();
    bundle["payload"]["outcomes"][0]["verdict"] = json!("falsified");
    fs::write(&export, serde_json::to_vec(&bundle).unwrap()).unwrap();
    let rejected = Command::new(binary).args(["efo-verify", export.to_str().unwrap()]).output().unwrap();
    assert!(!rejected.status.success());
    fs::remove_dir_all(dir).unwrap();
}
