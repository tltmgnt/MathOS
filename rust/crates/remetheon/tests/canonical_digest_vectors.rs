use remetheon::digest_json;
use serde_json::Value;

#[test]
fn python_canonical_digest_vectors_match() {
    let vectors: Vec<Value> = serde_json::from_str(include_str!("canonical_digest_vectors.json"))
        .expect("valid digest vectors");
    for vector in vectors {
        let expected = vector["sha256"].as_str().expect("expected digest");
        let actual = digest_json(&vector["value"]).expect("canonical JSON digest");
        assert_eq!(actual, expected, "value: {}", vector["value"]);
    }
}
