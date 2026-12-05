//! EFO v1: offline, reproducible empirical observations and falsification.
//! Integrity digests are not evidence of authorship or empirical truth.

use chrono::{DateTime, FixedOffset};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{HashMap, HashSet};

pub const VERSION: &str = "mathos-efo-v1";
/// Constructor matching the upstream EFO helper API.
pub fn record(kind:&str, observed_at:&str, recorded_at:&str, source_id:&str, claim:&str, measurements:Value, evidence_digests:Vec<String>)->Result<EfoRecord,String>{
    EfoRecord::new(kind,observed_at,recorded_at,source_id,claim,measurements,evidence_digests)
}

const KINDS: &[&str] = &["experience", "observation", "fact", "hypothesis"];

fn timestamp(s: &str) -> Result<DateTime<FixedOffset>, String> {
    DateTime::parse_from_rfc3339(s).map_err(|_| "ISO-8601 timestamp with timezone required".into())
}
fn label(s: &str) -> Result<(), String> {
    if s.trim().is_empty() { Err("nonempty label required".into()) } else { Ok(()) }
}
fn sha_ref(s: &str) -> Result<(), String> {
    if s.len() != 64 || !s.bytes().all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase()) {
        Err("lowercase SHA-256 reference required".into())
    } else { Ok(()) }
}
fn canonical(value: &Value) -> Result<String, String> {
    fn validate(v: &Value) -> Result<(), String> {
        match v {
            Value::Null | Value::Bool(_) | Value::String(_) => Ok(()),
            Value::Number(n) if n.is_f64() && n.as_f64().is_some_and(f64::is_finite) => Ok(()),
            Value::Number(_) => Ok(()),
            Value::Array(a) => a.iter().try_for_each(validate),
            Value::Object(m) => m.values().try_for_each(validate),
        }
    }
    validate(value)?;
    serde_json::to_string(value).map_err(|e| e.to_string())
}
fn hash<T: Serialize>(v: &T) -> Result<String, String> {
    let value = serde_json::to_value(v).map_err(|e| e.to_string())?;
    crate::digest_json(&value)
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct EfoRecord {
    pub kind: String, pub observed_at: String, pub recorded_at: String,
    pub source_id: String, pub claim: String, pub measurements_json: String,
    pub evidence_digests: Vec<String>,
    pub schema_version: String, pub research_only: bool,
}
impl EfoRecord {
    pub fn new(kind: &str, observed_at: &str, recorded_at: &str, source_id: &str,
        claim: &str, measurements: Value, evidence_digests: Vec<String>) -> Result<Self,String> {
        let r = Self { kind:kind.into(), observed_at:observed_at.into(), recorded_at:recorded_at.into(),
            source_id:source_id.into(), claim:claim.into(), measurements_json:canonical(&measurements)?,
            evidence_digests, schema_version:VERSION.into(), research_only:true };
        r.validate()?; Ok(r)
    }
    pub fn validate(&self) -> Result<(),String> {
        if !KINDS.contains(&self.kind.as_str()) || self.schema_version != VERSION || !self.research_only {
            return Err("invalid EFO record or schema".into());
        }
        if timestamp(&self.observed_at)? > timestamp(&self.recorded_at)? { return Err("observation postdates recording".into()); }
        label(&self.source_id)?; label(&self.claim)?;
        let m: Value = serde_json::from_str(&self.measurements_json).map_err(|_| "invalid measurements JSON")?;
        if !m.is_object() || canonical(&m)? != self.measurements_json { return Err("measurements must be canonical JSON object".into()); }
        let mut seen=HashSet::new();
        for d in &self.evidence_digests { sha_ref(d)?; if !seen.insert(d) { return Err("duplicate evidence digest".into()); } }
        if ["fact","hypothesis"].contains(&self.kind.as_str()) && self.evidence_digests.is_empty() { return Err("fact/hypothesis requires evidence".into()); }
        Ok(())
    }
    pub fn digest(&self) -> Result<String,String> { self.validate()?; hash(self) }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct FalsificationTest {
    pub hypothesis_digest:String, pub criterion:String, pub operator:String, pub threshold:f64,
    pub registered_at:String, pub horizon_end:String, pub schema_version:String, pub research_only:bool,
}
impl FalsificationTest {
    pub fn validate(&self)->Result<(),String>{
        if self.schema_version!=VERSION || !self.research_only || !["gt","ge","lt","le"].contains(&self.operator.as_str()) || !self.threshold.is_finite(){return Err("invalid falsification test".into());}
        sha_ref(&self.hypothesis_digest)?; label(&self.criterion)?;
        if timestamp(&self.registered_at)? >= timestamp(&self.horizon_end)? {return Err("registration must precede horizon".into());}
        Ok(())
    }
    pub fn digest(&self)->Result<String,String>{self.validate()?;hash(self)}
}
#[derive(Debug,Clone,Serialize,Deserialize,PartialEq)]
pub struct TestOutcome {
    pub test_digest:String,pub criterion:String,pub observed_at:String,pub recorded_at:String,
    pub source_id:String,pub value:Option<f64>,pub verdict:String,pub schema_version:String,pub research_only:bool,
}
impl TestOutcome {
    pub fn validate(&self)->Result<(),String>{
        if self.schema_version!=VERSION || !self.research_only {return Err("invalid outcome schema".into());}
        sha_ref(&self.test_digest)?;label(&self.criterion)?;label(&self.source_id)?;
        if timestamp(&self.observed_at)? > timestamp(&self.recorded_at)? {return Err("outcome postdates recording".into());}
        if self.value.is_some_and(|v|!v.is_finite()) {return Err("finite outcome required".into());}
        if !["supported","falsified","inconclusive"].contains(&self.verdict.as_str()) || self.value.is_none() != (self.verdict=="inconclusive") {return Err("invalid verdict/value combination".into());}
        Ok(())
    }
    pub fn digest(&self)->Result<String,String>{self.validate()?;hash(self)}
}

pub fn register_test(h:&EfoRecord,criterion:&str,operator:&str,threshold:f64,registered_at:&str,horizon_end:&str)->Result<FalsificationTest,String>{
    h.validate()?; if h.kind!="hypothesis"{return Err("hypothesis record required".into());}
    if timestamp(&h.recorded_at)? > timestamp(registered_at)? {return Err("hypothesis recorded after registration".into());}
    let t=FalsificationTest{hypothesis_digest:h.digest()?,criterion:criterion.into(),operator:operator.into(),threshold,registered_at:registered_at.into(),horizon_end:horizon_end.into(),schema_version:VERSION.into(),research_only:true};
    t.validate()?;Ok(t)
}
pub fn evaluate_test(t:&FalsificationTest,criterion:&str,observed_at:&str,recorded_at:&str,source_id:&str,value:Option<f64>)->Result<TestOutcome,String>{
    t.validate()?;if criterion!=t.criterion{return Err("criterion differs from preregistered criterion".into());}
    if timestamp(observed_at)? < timestamp(&t.horizon_end)? {return Err("outcome before horizon".into());}
    label(source_id)?;if value.is_some_and(|v|!v.is_finite()){return Err("finite outcome required".into());}
    let verdict=match value {None=>"inconclusive",Some(v)=>{let pass=match t.operator.as_str(){"gt"=>v>t.threshold,"ge"=>v>=t.threshold,"lt"=>v<t.threshold,"le"=>v<=t.threshold,_=>false};if pass{"supported"}else{"falsified"}}};
    let o=TestOutcome{test_digest:t.digest()?,criterion:criterion.into(),observed_at:observed_at.into(),recorded_at:recorded_at.into(),source_id:source_id.into(),value,verdict:verdict.into(),schema_version:VERSION.into(),research_only:true};o.validate()?;Ok(o)
}

pub fn verify_chain(records:&[EfoRecord],tests:&[FalsificationTest],outcomes:&[TestOutcome])->bool{
    let result=(||->Result<bool,String>{
        let mut rmap=HashMap::new();for r in records{r.validate()?;if rmap.insert(r.digest()?,r).is_some(){return Ok(false);}}
        let mut tmap=HashMap::new();for t in tests{t.validate()?;if tmap.insert(t.digest()?,t).is_some(){return Ok(false);}}
        let mut od=HashSet::new();
        for o in outcomes{o.validate()?;if !od.insert(o.digest()?){return Ok(false);}}
        for r in records{for d in &r.evidence_digests{let Some(p)=rmap.get(d)else{return Ok(false)};if timestamp(&p.recorded_at)?>timestamp(&r.recorded_at)?{return Ok(false);}if r.kind=="fact"&&!["experience","observation"].contains(&p.kind.as_str()){return Ok(false);}}}
        for t in tests{let Some(h)=rmap.get(&t.hypothesis_digest)else{return Ok(false)};if h.kind!="hypothesis"||timestamp(&h.recorded_at)?>timestamp(&t.registered_at)?{return Ok(false);}}
        for o in outcomes{let Some(t)=tmap.get(&o.test_digest)else{return Ok(false)};let expected=evaluate_test(t,&o.criterion,&o.observed_at,&o.recorded_at,&o.source_id,o.value)?;if expected.verdict!=o.verdict{return Ok(false);}}
        Ok(true)
    })();result.unwrap_or(false)
}
#[derive(Debug,Clone,Serialize,Deserialize,PartialEq)]
pub struct EfoExport{pub payload:Value,pub digest:String}
pub fn export_chain(records:&[EfoRecord],tests:&[FalsificationTest],outcomes:&[TestOutcome])->Result<EfoExport,String>{
    if !verify_chain(records,tests,outcomes){return Err("invalid EFO chain".into());}
    let payload=serde_json::json!({"schema_version":VERSION,"research_only":true,"records":records,"tests":tests,"outcomes":outcomes});
    let digest=crate::digest_json(&payload)?;Ok(EfoExport{payload,digest})
}
pub fn verify_export(doc:&EfoExport)->bool{
    if crate::digest_json(&doc.payload).ok().as_deref()!=Some(&doc.digest){return false;}
    let p=&doc.payload;if p["schema_version"]!=VERSION||p["research_only"]!=true{return false;}
    let parse=||->Result<(Vec<EfoRecord>,Vec<FalsificationTest>,Vec<TestOutcome>),String>{
        Ok((serde_json::from_value(p["records"].clone()).map_err(|e|e.to_string())?,serde_json::from_value(p["tests"].clone()).map_err(|e|e.to_string())?,serde_json::from_value(p["outcomes"].clone()).map_err(|e|e.to_string())?))
    };
    parse().map(|(r,t,o)|verify_chain(&r,&t,&o)).unwrap_or(false)
}
