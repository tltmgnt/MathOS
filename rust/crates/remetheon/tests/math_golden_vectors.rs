use remetheon::solve_linear;
use serde_json::{json, Value};

#[test]
fn shared_python_math_engine_golden_vectors() {
    let vectors: Vec<Value> =
        serde_json::from_str(include_str!("math_contract_vectors.json")).unwrap();

    for vector in vectors {
        let input = vector["input"].as_str().unwrap();
        if let Some(expected) = vector.get("result") {
            let actual = serde_json::to_value(solve_linear(input).expect(input)).unwrap();
            assert_eq!(actual, *expected, "result contract for {input:?}");
        } else {
            let expected_error = vector["error"].as_str().unwrap();
            assert_eq!(solve_linear(input).unwrap_err(), expected_error, "error contract for {input:?}");
        }
    }
}

#[test]
fn golden_vectors_are_auditable_and_cover_both_outcomes() {
    let vectors: Vec<Value> =
        serde_json::from_str(include_str!("math_contract_vectors.json")).unwrap();
    assert!(vectors.iter().any(|v| v.get("result").is_some()));
    assert!(vectors.iter().any(|v| v.get("error").is_some()));
    assert_eq!(json!(vectors.len()), json!(13));
}
