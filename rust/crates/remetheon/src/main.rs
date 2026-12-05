use remetheon::{ai_solve, audit_evidence, digest_json, solve_linear};
use remetheon::efo::{evaluate_test, export_chain, register_test, verify_export, EfoExport, EfoRecord, FalsificationTest, TestOutcome};
use remetheon::memory::{append_memory, verify_ledger, ResearchMemory};
use serde_json::{json, Value};
use std::{env, fs, path::Path};

fn usage() {
    eprintln!("REMETHEON Rust
  remetheon math '<ax+b=c>'
  remetheon solve <domain> '<prompt>'
  remetheon digest '<JSON>'
  remetheon audit <evidence-directory>
  remetheon memory-add <ledger.jsonl> <RFC3339> '<memory JSON>'
  remetheon memory-list <ledger.jsonl>
  remetheon efo-register <hypothesis.json> <criterion> <operator> <threshold> <registered-at> <horizon-end> <test.json>\n  remetheon efo-evaluate <test.json> <criterion> <observed-at> <recorded-at> <source-id> <value|unknown> <outcome.json>\n  remetheon efo-export <records.json> <tests.json> <outcomes.json> <export.json>
  remetheon efo-verify <export.json>\n  remetheon research-verify <export.json> <evidence-directory>");
}

fn read_json<T: serde::de::DeserializeOwned>(path: &str) -> Result<T, String> {
    let bytes = fs::read(path).map_err(|e| format!("read {path}: {e}"))?;
    serde_json::from_slice(&bytes).map_err(|e| format!("parse {path}: {e}"))
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let Some(cmd) = args.get(1).map(String::as_str) else { usage(); std::process::exit(2) };
    let result: Result<String, String> = match cmd {
        "math" if args.len() >= 3 => solve_linear(&args[2]).and_then(|r| serde_json::to_string_pretty(&r).map_err(|e| e.to_string())),
        "solve" if args.len() >= 4 => ai_solve(&args[3], &args[2]).and_then(|r| serde_json::to_string_pretty(&r).map_err(|e| e.to_string())),
        "digest" if args.len() >= 3 => serde_json::from_str::<Value>(&args[2]).map_err(|e| e.to_string()).and_then(|v| digest_json(&v)),
        "audit" if args.len() >= 3 => serde_json::to_string_pretty(&audit_evidence(Path::new(&args[2]))).map_err(|e| e.to_string()),
        "memory-add" if args.len() >= 5 => serde_json::from_str::<ResearchMemory>(&args[4]).map_err(|e|e.to_string())
            .and_then(|memory| append_memory(Path::new(&args[2]),memory,&args[3]))
            .and_then(|entry|serde_json::to_string_pretty(&entry).map_err(|e|e.to_string())),
        "memory-list" if args.len() >= 3 => verify_ledger(Path::new(&args[2]))
            .and_then(|entries|serde_json::to_string_pretty(&entries).map_err(|e|e.to_string())),
        "efo-register" if args.len() == 9 => {
            read_json::<EfoRecord>(&args[2]).and_then(|hypothesis| {
                let threshold = args[5].parse::<f64>().map_err(|_| "threshold must be numeric".to_string())?;
                if !threshold.is_finite() { return Err("threshold must be finite".into()); }
                register_test(&hypothesis, &args[3], &args[4], threshold, &args[6], &args[7])
            }).and_then(|test| {
                let bytes = serde_json::to_vec_pretty(&test).map_err(|e| e.to_string())?;
                fs::write(&args[8], bytes).map_err(|e| format!("write {}: {e}", args[8]))?;
                serde_json::to_string_pretty(&json!({"status":"registered","test_digest":test.digest()?,"path":args[8],"research_only":true})).map_err(|e|e.to_string())
            })
        },
        "efo-evaluate" if args.len() == 9 => {
            read_json::<FalsificationTest>(&args[2]).and_then(|test| {
                let value = if args[7] == "unknown" { None } else { Some(args[7].parse::<f64>().map_err(|_| "value must be numeric or 'unknown'".to_string())?) };
                evaluate_test(&test, &args[3], &args[4], &args[5], &args[6], value)
            }).and_then(|outcome| {
                let bytes = serde_json::to_vec_pretty(&outcome).map_err(|e| e.to_string())?;
                fs::write(&args[8], bytes).map_err(|e| format!("write {}: {e}", args[8]))?;
                serde_json::to_string_pretty(&json!({"status":outcome.verdict,"outcome_digest":outcome.digest()?,"path":args[8],"research_only":true})).map_err(|e|e.to_string())
            })
        },
        "efo-export" if args.len() == 6 => {
            let records: Result<Vec<EfoRecord>, String> = read_json(&args[2]);
            let tests: Result<Vec<FalsificationTest>, String> = read_json(&args[3]);
            let outcomes: Result<Vec<TestOutcome>, String> = read_json(&args[4]);
            records.and_then(|r| tests.and_then(|t| outcomes.and_then(|o| export_chain(&r, &t, &o))))
                .and_then(|bundle| {
                    let bytes = serde_json::to_vec_pretty(&bundle).map_err(|e| e.to_string())?;
                    fs::write(&args[5], bytes).map_err(|e| format!("write {}: {e}", args[5]))?;
                    serde_json::to_string_pretty(&json!({"status":"exported","digest":bundle.digest,"path":args[5]})).map_err(|e|e.to_string())
                })
        },
        "research-verify" if args.len() == 4 => {
            read_json::<EfoExport>(&args[2]).and_then(|bundle| {
                let efo_integrity = verify_export(&bundle);
                let evidence = audit_evidence(Path::new(&args[3]));
                let evidence_complete = evidence.structural_lineage_complete;
                let overall = efo_integrity && evidence_complete;
                serde_json::to_string_pretty(&json!({
                    "schema_version":"remetheon-research-bundle-verification/1",
                    "status":if overall {"structurally_verified"} else {"incomplete_or_invalid"},
                    "efo_export_integrity_verified":efo_integrity,
                    "evidence_manifest":evidence,
                    "research_only":true,
                    "mathematical_truth_verified":false,
                    "external_validation_established":false
                })).map_err(|e|e.to_string())
            })
        },
        "efo-verify" if args.len() == 3 => read_json::<EfoExport>(&args[2]).and_then(|bundle| {
            if !verify_export(&bundle) { return Err("EFO export failed integrity or chain verification".into()); }
            let payload = &bundle.payload;
            serde_json::to_string_pretty(&json!({
                "status":"verified_structural_integrity",
                "digest":bundle.digest,
                "records":payload["records"].as_array().map_or(0, Vec::len),
                "tests":payload["tests"].as_array().map_or(0, Vec::len),
                "outcomes":payload["outcomes"].as_array().map_or(0, Vec::len),
                "research_only":true,
                "mathematical_truth_verified":false
            })).map_err(|e|e.to_string())
        }),
        _ => { usage(); std::process::exit(2) }
    };
    match result {
        Ok(out) => {
            println!("{out}");
            if cmd == "research-verify" {
                let failed = serde_json::from_str::<Value>(&out).ok()
                    .and_then(|report| report["status"].as_str().map(|status| status != "structurally_verified"))
                    .unwrap_or(false);
                if failed { std::process::exit(1); }
            }
        },
        Err(err) => { eprintln!("error: {err}"); std::process::exit(1); }
    }
}
