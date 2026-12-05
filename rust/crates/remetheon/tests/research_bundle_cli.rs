use remetheon::efo::{evaluate_test, export_chain, record, register_test};
use remetheon::sha256_bytes;
use serde_json::{json, Value};
use std::{fs, process::Command, time::{SystemTime, UNIX_EPOCH}};

fn temp_dir() -> std::path::PathBuf {
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
    let path = std::env::temp_dir().join(format!("remetheon-research-verify-{}-{stamp}", std::process::id()));
    fs::create_dir_all(&path).unwrap();
    path
}

fn manifest(root: &std::path::Path, tamper: bool) {
    let roles = ["source", "analysis", "verification", "review", "export"];
    let mut rows = Vec::new();
    for (i, role) in roles.iter().enumerate() {
        let name = format!("{role}.txt");
        let bytes = format!("fixture artifact for {role}");
        fs::write(root.join(&name), &bytes).unwrap();
        let mut hash = sha256_bytes(bytes.as_bytes());
        if tamper && i == 0 { hash = "0".repeat(64); }
        let depends: Vec<&str> = if i == 0 { vec![] } else { vec![roles[i-1]] };
        rows.push(json!({"kind":role,"state":"recorded","path":name,"sha256":hash,"depends_on":depends}));
    }
    fs::write(root.join("manifest.json"), serde_json::to_vec_pretty(&json!({
        "schema_version":"research_evidence_manifest/1",
        "claim_id":"rust-bundle-check",
        "source_commit":"a".repeat(40),
        "scope":"offline integration fixture",
        "records":rows
    })).unwrap()).unwrap();
}

#[test]
fn combined_research_verifier_reports_efo_and_evidence_integrity_separately() {
    let prior = record("observation","2025-01-01T00:00:00Z","2025-01-01T00:00:00Z",
        "fixture","baseline",json!({"x":1}),vec![]).unwrap();
    let hypothesis = record("hypothesis","2025-01-02T00:00:00Z","2025-01-02T00:00:00Z",
        "fixture","x above 1",json!({"prediction":2}),vec![prior.digest().unwrap()]).unwrap();
    let test = register_test(&hypothesis,"x","gt",1.0,"2025-01-03T00:00:00Z","2025-01-04T00:00:00Z").unwrap();
    let outcome = evaluate_test(&test,"x","2025-01-04T00:00:00Z","2025-01-04T00:01:00Z","fixture",Some(2.0)).unwrap();
    let bundle = export_chain(&[prior,hypothesis],&[test],&[outcome]).unwrap();
    let dir = temp_dir();
    let export_path = dir.join("bundle.json");
    fs::write(&export_path,serde_json::to_vec_pretty(&bundle).unwrap()).unwrap();
    let evidence = dir.join("evidence");
    fs::create_dir_all(&evidence).unwrap();
    manifest(&evidence,false);

    let binary = env!("CARGO_BIN_EXE_remetheon");
    let run = |root: &std::path::Path| Command::new(binary).args([
        "research-verify",export_path.to_str().unwrap(),root.to_str().unwrap()
    ]).output().unwrap();
    let good = run(&evidence);
    assert!(good.status.success(), "{}",String::from_utf8_lossy(&good.stderr));
    let report: Value = serde_json::from_slice(&good.stdout).unwrap();
    assert_eq!(report["status"],"structurally_verified");
    assert_eq!(report["efo_export_integrity_verified"],true);
    assert_eq!(report["evidence_manifest"]["structural_lineage_complete"],true);
    assert_eq!(report["mathematical_truth_verified"],false);

    let bad = dir.join("bad-evidence");
    fs::create_dir_all(&bad).unwrap();
    manifest(&bad,true);
    let failed = run(&bad);
    assert!(!failed.status.success(), "invalid evidence bundle must fail the CLI exit status");
    let report: Value = serde_json::from_slice(&failed.stdout).unwrap();
    assert_eq!(report["status"],"incomplete_or_invalid");
    assert_eq!(report["efo_export_integrity_verified"],true);
    assert_eq!(report["evidence_manifest"]["structural_lineage_complete"],false);
    fs::remove_dir_all(dir).unwrap();
}
