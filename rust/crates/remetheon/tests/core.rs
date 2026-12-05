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
