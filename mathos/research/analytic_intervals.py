"""Exact rational interval arithmetic for analytic number theory.

Every elementary operation rounds outward to a caller-selected dyadic grid.
Series use mathematical remainder bounds; no floating-point approximation
enters an enclosure. Finite resources and convergence rates still matter.
"""
from fractions import Fraction


def rational(x):
    if type(x) not in (int, str, Fraction):
        raise ValueError("expected exact rational, not a float")
    return Fraction(x)


def pack(x):
    x = Fraction(x)
    return [format(x.numerator, "x"), format(x.denominator, "x")]


def unpack(x):
    if type(x) is not list or len(x) != 2 or any(type(y) is not str for y in x):
        raise ValueError("invalid rational encoding")
    value = Fraction(int(x[0], 16), int(x[1], 16))
    if pack(value) != x:
        raise ValueError("noncanonical rational encoding")
    return value


class Grid:
    """Dyadic interval endpoints; intervals are ordered pairs of Fractions."""
    def __init__(self, bits):
        if type(bits) is not int or bits < 1:
            raise ValueError("precision must be a positive integer")
        self.bits, self.scale = bits, 1 << bits
        self.eps = Fraction(1, self.scale)
        self._log2 = None

    def box(self, lo, hi=None):
        lo, hi = Fraction(lo), Fraction(lo if hi is None else hi)
        if lo > hi:
            raise ValueError("reversed interval")
        a, b = lo*self.scale, hi*self.scale
        return (Fraction(a.numerator//a.denominator, self.scale),
                Fraction(-((-b.numerator)//b.denominator), self.scale))

    def add(self, a, b):
        return self.box(a[0]+b[0], a[1]+b[1])

    def neg(self, a):
        return (-a[1], -a[0])

    def sub(self, a, b):
        return self.add(a, self.neg(b))

    def mul(self, a, b):
        v = [x*y for x in a for y in b]
        return self.box(min(v), max(v))

    def square(self, a):
        lo = 0 if a[0] <= 0 <= a[1] else min(x*x for x in a)
        return self.box(lo, max(x*x for x in a))

    def div(self, a, b):
        if b[0] <= 0 <= b[1]:
            raise ValueError("division interval contains zero")
        return self.mul(a, self.box(1/b[1], 1/b[0]))

    def scale_by(self, a, q):
        q = Fraction(q)
        x,y = a[0]*q,a[1]*q
        return self.box(min(x,y),max(x,y))

    def widen(self, a, radius):
        if radius < 0:
            raise ValueError("negative error radius")
        return self.box(a[0]-radius,a[1]+radius)

    def _log_unit(self, x):
        # x in [1,2]. log x = 2 atanh((x-1)/(x+1)).
        z = (x-1)/(x+1)
        power, total, k = z, Fraction(0), 0
        while True:
            total += 2*power/(2*k+1)
            power *= z*z
            k += 1
            tail = 2*power/((2*k+1)*(1-z*z))
            if tail <= self.eps:
                return self.box(total,total+tail)

    def log_int(self, n):
        if type(n) is not int or n < 1:
            raise ValueError("positive integer logarithm required")
        k = n.bit_length()-1
        if self._log2 is None:
            self._log2 = self._log_unit(Fraction(2))
        return self.add(self._log_unit(Fraction(n,1<<k)),
                        self.scale_by(self._log2,k))

    def _exp_point(self, x):
        # Reduce to [0,1], sum positive Taylor terms, then square.
        x = Fraction(x)
        negative = x < 0
        x = abs(x)
        k = 0
        while x > 1:
            x /= 2
            k += 1
        term,total,j = Fraction(1),Fraction(1),0
        while True:
            j += 1
            term *= x/j
            total += term
            # Subsequent ratios are <= 1/2 after j >= 1.
            tail = 2*term*x/(j+1)
            if tail <= self.eps:
                break
        out = self.box(1/(total+tail),1/total) if negative else self.box(total,total+tail)
        for _ in range(k):
            out = self.square(out)
        return out

    def exp(self, a):
        return (self._exp_point(a[0])[0],self._exp_point(a[1])[1])

    def _trig_point(self, x):
        # Alternating Taylor series on [-1,1] and exact angle doubling.
        k = 0
        while abs(x)>1:
            x /= 2
            k += 1
        s,st,c,ct,j = x,x,Fraction(1),Fraction(1),0
        while True:
            sn = -st*x*x/((2*j+2)*(2*j+3))
            cn = -ct*x*x/((2*j+1)*(2*j+2))
            if max(abs(sn),abs(cn)) <= self.eps:
                sb = self.box(min(s,s+sn),max(s,s+sn))
                cb = self.box(min(c,c+cn),max(c,c+cn))
                break
            s,st,c,ct,j = s+sn,sn,c+cn,cn,j+1
        for _ in range(k):
            sb,cb = (self.scale_by(self.mul(sb,cb),2),
                     self.sub(self.square(cb),self.square(sb)))
            sb = (max(Fraction(-1),sb[0]),min(Fraction(1),sb[1]))
            cb = (max(Fraction(-1),cb[0]),min(Fraction(1),cb[1]))
        return sb,cb

    def trig(self,a):
        # Both sin and cos are 1-Lipschitz on the real line.
        mid,rad = (a[0]+a[1])/2,(a[1]-a[0])/2
        s,c = self._trig_point(mid)
        def clip(b):
            lo,hi = self.widen(b,rad)
            return max(Fraction(-1),lo),min(Fraction(1),hi)
        return clip(s),clip(c)

    def power_complex(self,n,sigma,t):
        log = self.log_int(n)
        magnitude = self.exp(self.scale_by(log,-sigma))
        sine,cosine = self.trig(self.scale_by(log,-t))
        return self.mul(magnitude,cosine),self.mul(magnitude,sine)

    def complex_div(self,a,b):
        x,y = a
        u,v = b
        norm = self.add(self.square(u),self.square(v))
        if norm[0] <= 0:
            return None
        return (self.div(self.add(self.mul(x,u),self.mul(y,v)),norm),
                self.div(self.sub(self.mul(y,u),self.mul(x,v)),norm))


def pack_box(box):
    return [[pack(lo),pack(hi)] for lo,hi in box]
