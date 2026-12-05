use remetheon::{ai_solve, audit_evidence, digest_json, solve_linear};
use serde_json::Value;
use std::{env, path::Path};

fn usage() {
    eprintln!("REMETHEON Rust\n  remetheon math '<ax+b=c>'\n  remetheon solve <domain> '<prompt>'\n  remetheon digest '<JSON>'\n  remetheon audit <evidence-directory>");
}
fn main() {
    let args: Vec<String> = env::args().collect();
    let Some(cmd) = args.get(1).map(String::as_str) else { usage(); std::process::exit(2) };
    let result: Result<String, String> = match cmd {
        "math" if args.len() >= 3 => solve_linear(&args[2]).and_then(|r| serde_json::to_string_pretty(&r).map_err(|e| e.to_string())),
        "solve" if args.len() >= 4 => ai_solve(&args[3], &args[2]).and_then(|r| serde_json::to_string_pretty(&r).map_err(|e| e.to_string())),
        "digest" if args.len() >= 3 => serde_json::from_str::<Value>(&args[2]).map_err(|e| e.to_string()).and_then(|v| digest_json(&v)),
        "audit" if args.len() >= 3 => serde_json::to_string_pretty(&audit_evidence(Path::new(&args[2]))).map_err(|e| e.to_string()),
        _ => { usage(); std::process::exit(2) }
    };
    match result { Ok(out) => println!("{out}"), Err(err) => { eprintln!("error: {err}"); std::process::exit(1); } }
}
