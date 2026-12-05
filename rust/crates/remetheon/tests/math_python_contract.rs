use remetheon::solve_linear;

#[test]
fn python_contract_normal_cases() {
    let cases = [
        ("2x + 5 = 13", "4"),
        ("-x + 3 = 7", "-4"),
        ("x=0", "0"),
        ("2*x-5=0", "5/2"),
        ("  +2 x + 1 = +5  ", "2"),
    ];
    for (equation, expected) in cases {
        let got = solve_linear(equation).expect(equation);
        assert_eq!(got.answer, expected, "{equation}");
        assert_eq!(got.equation.as_deref(), Some(equation));
        assert_eq!(got.verification_status, "verified");
        assert!(got.explanation.is_some());
        assert_eq!(got.verification_method.as_deref(), Some("Exact substitution using rational arithmetic"));
    }
}

#[test]
fn python_contract_zero_coefficient_shape() {
    for (equation, expected) in [("0x + 4 = 4", "Infinitely many solutions"), ("0x+4=5", "No solution")] {
        let got = solve_linear(equation).expect(equation);
        assert_eq!(got.answer, expected);
        assert_eq!(got.equation, None);
        assert_eq!(got.explanation, None);
        assert_eq!(got.verification_method, None);
    }
}

#[test]
fn python_contract_rejects_unsupported_grammar() {
    for equation in ["x + 2 = 3", "2x + 1 = 2.5", "2x + 1 = y", "2x + 1 = 2 = 2", "2x + 1", "2x + -1 = 3", "2x + 1 = 3 trailing"] {
        assert!(solve_linear(equation).is_err(), "must reject: {equation}");
    }
}
