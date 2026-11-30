import Mathlib

/- Independent candidate strengthening the reviewed reader_free_algebra
   schema: the original verifies algebra laws and induced maps, not this
   universal mapping property. No local pinned kernel replay performed. -/
set_option autoImplicit false
set_option warningAsError true

namespace MathOS.Assurance.Reader

universe u v w

def pure {E : Type u} {A : Type v} (x : A) : E → A :=
  fun _ => x

def mu {E : Type u} {A : Type v} (h : E → E → A) : E → A :=
  fun e => h e e

def lift {E : Type u} {A : Type v} {C : Type w}
    (alg : (E → C) → C) (f : A → C) (t : E → A) : C :=
  alg (fun e => f (t e))

theorem free_universal {E : Type u} {A : Type v} {C : Type w}
    (alg : (E → C) → C)
    (unit : ∀ x : C, alg (pure x) = x)
    (assoc : ∀ h : E → E → C,
      alg (mu h) = alg (fun e => alg (h e)))
    (f : A → C) :
    ∃! g : (E → A) → C,
      (∀ x : A, g (pure x) = f x) ∧
      (∀ h : E → E → A, g (mu h) = alg (fun e => g (h e))) := by
  refine ⟨lift alg f, ⟨?_, ?_⟩, ?_⟩
  · intro x
    exact unit (f x)
  · intro h
    exact assoc (fun e e' => f (h e e'))
  · intro k hk
    funext t
    have hh := hk.2 (fun e _ => t e)
    change k t = alg (fun e => k (fun _ : E => t e)) at hh
    have he : (fun e : E => k (fun _ : E => t e)) =
        (fun e : E => f (t e)) := funext (fun e => hk.1 (t e))
    rw [he] at hh
    exact hh

end MathOS.Assurance.Reader

#print axioms MathOS.Assurance.Reader.free_universal
