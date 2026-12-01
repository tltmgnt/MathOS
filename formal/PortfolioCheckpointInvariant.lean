import Lean

namespace PortfolioCheckpointInvariant

/-- Given valid intervals for the same modeled optimum, intersect them.
    This does not formalize SQLite persistence or the Python search. -/
theorem intersection_preserves (lo hi nextLo nextHi opt : Nat)
    (h1 : lo ≤ opt) (h2 : opt ≤ hi)
    (h3 : nextLo ≤ opt) (h4 : opt ≤ nextHi) :
    lo ≤ max lo nextLo ∧ max lo nextLo ≤ opt ∧
    opt ≤ min hi nextHi ∧ min hi nextHi ≤ hi ∧
    min hi nextHi - max lo nextLo ≤ hi - lo := by
  omega

#print axioms intersection_preserves
end PortfolioCheckpointInvariant
