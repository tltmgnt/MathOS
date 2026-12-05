import Mathlib

namespace MathOS.NSAnisotropic

/-- Projection removes the squared longitudinal component. -/
theorem projection_energy (x y z k l m : ℝ) (h : k^2+l^2+m^2=1) :
    (x-(k*x+l*y+m*z)*k)^2+
    (y-(k*x+l*y+m*z)*l)^2+
    (z-(k*x+l*y+m*z)*m)^2 =
      x^2+y^2+z^2-(k*x+l*y+m*z)^2 := by
  calc
    _ = x^2+y^2+z^2-(k*x+l*y+m*z)^2+
      (k*x+l*y+m*z)^2*(k^2+l^2+m^2-1) := by ring
    _ = _ := by rw [h]; ring

/-- A normal orthogonal to the frequency is preserved by projection. -/
theorem normal_preserved (x y z k l m a b c : ℝ)
    (h : k*a+l*b+m*c=0) :
    a*(x-(k*x+l*y+m*z)*k)+b*(y-(k*x+l*y+m*z)*l)+
    c*(z-(k*x+l*y+m*z)*m) = a*x+b*y+c*z := by
  calc
    _ = a*x+b*y+c*z-(k*x+l*y+m*z)*(k*a+l*b+m*c) := by ring
    _ = _ := by rw [h]; ring

/-- A positive normal weight supplies a positive lower eigenvalue. -/
theorem metric_lower (a b eta : ℝ) (ha : 0 ≤ a) (he : 0 ≤ eta)
    (h1 : eta ≤ 1) :
    eta^2*(a+b) ≤ a+eta^2*b := by
  have h : 0 ≤ 1-eta^2 := by
    nlinarith [mul_nonneg (sub_nonneg.mpr h1) (show 0 ≤ 1+eta by linarith)]
  nlinarith [mul_nonneg ha h]

/-- The anisotropic metric contracts when the normal part is fixed. -/
theorem metric_contraction (a b loss eta : ℝ) (h : 0 ≤ loss) :
    (a-loss)+eta^2*b ≤ a+eta^2*b := by linarith

/-- A strict active margin permits an arbitrary finite passive mass. -/
theorem select_weight (A B nu : ℝ) (hA : A < nu) (hB : 0 < B) :
    A + ((nu-A)/(2*B))*B < nu := by
  have h : ((nu-A)/(2*B))*B = (nu-A)/2 := by
    field_simp [ne_of_gt hB] <;> ring
  rw [h]
  linarith

/-- The normal constraint is invariant under Fourier convolution. -/
theorem plane_closed (a b c p q r x y z : ℝ)
    (hp : a*p+b*q+c*r=0) (hx : a*x+b*y+c*z=0) :
    a*(p+x)+b*(q+y)+c*(r+z)=0 := by linarith

end MathOS.NSAnisotropic

#print axioms MathOS.NSAnisotropic.projection_energy
#print axioms MathOS.NSAnisotropic.normal_preserved
#print axioms MathOS.NSAnisotropic.metric_lower
#print axioms MathOS.NSAnisotropic.metric_contraction
#print axioms MathOS.NSAnisotropic.select_weight
#print axioms MathOS.NSAnisotropic.plane_closed
