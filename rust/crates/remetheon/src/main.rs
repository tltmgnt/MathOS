use remetheon::{ai_solve, audit_evidence, digest_json, solve_linear};
use remetheon::memory::{append_memory, verify_ledger, ResearchMemory};
use serde_json::Value;
use std::{env, fs, path::Path};

fn usage() {
    eprintln!("REMETHEON Rust
  remetheon math '<ax+b=c>'
  remetheon solve <domain> '<prompt>'
  remetheon digest '<JSON>'
  remetheon audit <evidence-directory>
  remetheon memory-add <ledger.jsonl> <RFC3339> '<memory JSON>'
  remetheon memory-list <ledger.jsonl>");
}
fn main() {
    let args: Vec<String> = env::args().collect();
    let Some(cmd) = args.get(1).map(String::as_str) else { usage(); std::process::exit(2) };
    let result: Result<String, String> = match cmd {
        "math" if args.len() >= 3 => solve_linear(&args[2]).and_then(|r| serde_json::to_string_pretty(&r).map_err(|e| e.to_string())),
        "solve" if args.len() >= 4 => ai_solve(&args[3], &args[2]).and_then(|r| serde_json::to_string_pretty(&r).map_err(|e| e.to_string())),
        "digest" if args.len() >= 3 => serde_json::from_str::<Value>(&args[2]).map_err(|e| e.to_string()).and_then(|v| digest_json(&v)),
        "audit" if args.len() >= 3 => serde_json::to_string_pretty(&audit_evidence(Path::new(&args[2]))).map_err(|e| e.to_string()),
        "memory-add" if args.len() >= 5 => {
            let path=Path::new(&args[2]);
            let memory:ResearchMemory=serde_json::from_str(&args[4]).map_err(|e|e.to_string())?;
            append_memory(path,memory,&args[3]).and_then(|e|serde_json::to_string_pretty(&e).map_err(|e|e.to_string()))
        },
        "memory-list" if args.len() >= 3 => {
            let entries=verify_ledger(Path::new(&args[2]))?;
            serde_json::to_string_pretty(&entries).map_err(|e|e.to_string())
        },
        _ => { usage(); std::process::exit(2) }
    };
    match result { Ok(out) => println!("{out}"), Err(err) => { eprintln!("error: {err}"); std::process::exit(1); } }
}
