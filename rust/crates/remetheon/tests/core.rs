use remetheon::{digest_json, solve_linear};
use serde_json::json;

#[test]
fn exact_linear_solutions() {
    assert_eq!(solve_linear("2x + 5 = 13").unwrap().answer, "4");
    assert_eq!(solve_linear("-3x + 2 = 1").unwrap().answer, "1/3");
    assert_eq!(solve_linear("x - 7 = 0").unwrap().answer, "7");
    assert_eq!(solve_linear("0x + 2 = 2").unwrap().answer, "Infinitely many solutions");
    assert_eq!(solve_linear("0x + 2 = 3").unwrap().answer, "No solution");
}
#[test]
fn rejects_unsupported_expression() { assert!(solve_linear("x^2=4").is_err()); }
#[test]
fn canonical_digest_is_stable_for_object_key_order() {
    assert_eq!(digest_json(&json!({"b":2,"a":1})).unwrap(), digest_json(&json!({"a":1,"b":2})).unwrap());
}

use remetheon::efo::{record,register_test,evaluate_test,verify_chain,export_chain,verify_export};
use serde_json::json;

const T0:&str="2025-01-01T00:00:00Z";
const T1:&str="2025-01-02T00:00:00Z";
const T2:&str="2025-01-03T00:00:00Z";
const T3:&str="2025-01-04T00:00:00Z";
fn hypothesis()->remetheon::efo::EfoRecord{
 record("hypothesis",T0,T0,"lab-1","measurement exceeds threshold",json!({"metric":"score"}),vec!["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".into()]).unwrap()
}
#[test] fn efo_rejects_unsupported_and_bad_chronology(){
 assert!(record("hypothesis",T1,T0,"s","claim",json!({}),vec!["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".into()]).is_err());
 assert!(record("unknown",T0,T1,"s","claim",json!({}),vec![]).is_err());
}
#[test] fn preregistration_and_outcome_chain_roundtrip(){
 let h=hypothesis();
 let test=register_test(&h,"score","ge",0.8,T1,T2).unwrap();
 let outcome=evaluate_test(&test,"score",T2,T3,"instrument-A",Some(0.9)).unwrap();
 assert_eq!(outcome.verdict,"supported");
 assert!(verify_chain(&[h.clone()],&[test.clone()],&[outcome.clone()]));
 let export=export_chain(&[h],&[test],&[outcome]).unwrap();
 assert!(verify_export(&export));
}
#[test] fn outcome_is_inconclusive_when_missing_and_falsifies_threshold(){
 let h=hypothesis();let t=register_test(&h,"x","gt",2.0,T1,T2).unwrap();
 assert_eq!(evaluate_test(&t,"x",T2,T3,"s",None).unwrap().verdict,"inconclusive");
 assert_eq!(evaluate_test(&t,"x",T2,T3,"s",Some(2.0)).unwrap().verdict,"falsified");
}
#[test] fn export_digest_detects_tampering(){
 let export=export_chain(&[hypothesis()],&[],&[]).unwrap();
 let mut changed=export;changed.payload["research_only"]=json!(false);
 assert!(!verify_export(&changed));
}
