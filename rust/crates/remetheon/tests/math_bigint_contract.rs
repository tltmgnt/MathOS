use remetheon::solve_linear;

#[test]
fn python_big_integer_contract_is_exact_beyond_i128() {
    let n = "100000000000000000000000000000000000000000000000000";
    let equation = format!("{n}x = {n}");
    let result = solve_linear(&equation).expect("Python arbitrary precision contract");
    assert_eq!(result.answer, "1");
    assert_eq!(result.verification_status, "verified");

    let equation = format!("{}x = 1", "100000000000000000000000000000000000000000000000000");
    let result = solve_linear(&equation).expect("large exact rational");
    assert_eq!(result.answer, format!("1/{n}"));
}
