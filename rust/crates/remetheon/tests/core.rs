
use remetheon::efo::{record,register_test,evaluate_test,verify_chain,export_chain,verify_export};
use serde_json::json;

const T0:&str="2025-01-01T00:00:00Z";
const T1:&str="2025-01-02T00:00:00Z";
const T2:&str="2025-01-03T00:00:00Z";
const T3:&str="2025-01-04T00:00:00Z";
fn chain()->(remetheon::efo::EfoRecord,remetheon::efo::EfoRecord){
 let source=record("observation",T0,T0,"sensor-1","baseline recorded",json!({"baseline":1}),vec![]).unwrap();
 let hypothesis=record("hypothesis",T0,T0,"lab-1","measurement exceeds threshold",json!({"metric":"score"}),vec![source.digest().unwrap()]).unwrap();
 (source,hypothesis)
}
#[test] fn efo_rejects_unsupported_and_bad_chronology(){
 assert!(record("hypothesis",T1,T0,"s","claim",json!({}),vec!["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa".into()]).is_err());
 assert!(record("unknown",T0,T1,"s","claim",json!({}),vec![]).is_err());
}
#[test] fn preregistration_and_outcome_chain_roundtrip(){
 let (s,h)=chain();let test=register_test(&h,"score","ge",0.8,T1,T2).unwrap();
 let outcome=evaluate_test(&test,"score",T2,T3,"instrument-A",Some(0.9)).unwrap();
 assert_eq!(outcome.verdict,"supported");
 assert!(verify_chain(&[s.clone(),h.clone()],&[test.clone()],&[outcome.clone()]));
 let export=export_chain(&[s,h],&[test],&[outcome]).unwrap();assert!(verify_export(&export));
}
#[test] fn outcome_is_inconclusive_when_missing_and_falsifies_threshold(){
 let (_,h)=chain();let t=register_test(&h,"x","gt",2.0,T1,T2).unwrap();
 assert_eq!(evaluate_test(&t,"x",T2,T3,"s",None).unwrap().verdict,"inconclusive");
 assert_eq!(evaluate_test(&t,"x",T2,T3,"s",Some(2.0)).unwrap().verdict,"falsified");
}
#[test] fn export_digest_detects_tampering(){
 let (s,h)=chain();let export=export_chain(&[s,h],&[],&[]).unwrap();
 let mut changed=export;changed.payload["research_only"]=json!(false);assert!(!verify_export(&changed));
}
