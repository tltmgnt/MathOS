"""Exact finite-alphabet cylinder laws and an infinite Markov projective family.

A finite consistency audit is not an extension certificate for arbitrary
unrepresented levels. The Markov construction is consistent at every
level by stochasticity, using the classical countable extension theorem.
"""
from fractions import Fraction
from itertools import product
from mathos.research.analytic_intervals import rational,pack
from mathos.research.polynomial_forms import _same
from mathos.research import rational_cohomology as rc
from mathos.research.quantum_transfer import _power


def _alphabet(n):
    if type(n) is not int or n<1:
        raise ValueError("positive alphabet size required")
    return n


def _word(n,k,x):
    if type(x) is not list or len(x)!=k or any(type(i) is not int or not 0<=i<n for i in x):
        raise ValueError("invalid cylinder word")
    return tuple(x)


def _law(n,k,rows):
    if type(rows) is not list:
        raise ValueError("sparse probability rows required")
    out={}
    for row in rows:
        if type(row) is not list or len(row)!=2:
            raise ValueError("expected [word, probability]")
        x=_word(n,k,row[0])
        p=rational(row[1])
        if x in out or p<=0:
            raise ValueError("distinct words and positive masses required")
        out[x]=p
    if sum(out.values())!=1:
        raise ValueError("probabilities must sum to one")
    return out


def _record(a):
    return [[list(x),pack(p)] for x,p in sorted(a.items())]


def _marginal(a,indices):
    out={}
    for x,p in a.items():
        y=tuple(x[i] for i in indices)
        out[y]=out.get(y,Fraction(0))+p
    return out


def finite_audit(alphabet,levels):
    n=_alphabet(alphabet)
    if type(levels) is not list or not levels:
        raise ValueError("nonempty prefix law list (starting at length zero)")
    laws=[_law(n,k,rows) for k,rows in enumerate(levels)]
    for k in range(1,len(laws)):
        if _marginal(laws[k],range(k-1))!=laws[k-1]:
            raise ValueError("inconsistent adjacent marginal")
    return {"schema":"finite-cylinder-consistency/v1","alphabet":n,
            "levels":[_record(a) for a in laws],"max_length":len(laws)-1,
            "all_supplied_marginals_consistent":True,
            "arbitrary_future_levels_verified":False}


def verify_audit(alphabet,levels,c):
    try:
        return _same(c,finite_audit(alphabet,levels))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def marginal(alphabet,length,rows,indices):
    n=_alphabet(alphabet)
    if type(length) is not int or length<0 or type(indices) is not list or any(type(i) is not int or not 0<=i<length for i in indices) or len(set(indices))!=len(indices):
        raise ValueError("distinct valid coordinate indices required")
    a=_law(n,length,rows)
    return {"schema":"finite-cylinder-marginal/v1","alphabet":n,
            "law":_record(a),"indices":indices[:],"marginal":_record(_marginal(a,indices))}


def verify_marginal(alphabet,length,rows,indices,c):
    try:
        return _same(c,marginal(alphabet,length,rows,indices))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def _markov(initial,transition):
    if type(initial) is not list:
        raise ValueError("initial probability vector required")
    n=_alphabet(len(initial))
    p=list(map(rational,initial))
    T=rc._read(transition)
    if (T["rows"],T["cols"])!=(n,n) or any(x<0 for x in p) or sum(p)!=1:
        raise ValueError("invalid initial distribution or transition dimension")
    if any(any(x<0 for x in row) or sum(row)!=1 for row in T["entries"]):
        raise ValueError("stochastic rows required")
    return p,T


def _row_apply(p,T):
    return [sum((x*T["entries"][i][j] for i,x in enumerate(p)),Fraction(0)) for j in range(len(p))]


def markov(initial,transition,times,word):
    """Finite-dimensional cylinder at strictly increasing natural times.
    Stochasticity and T^(a+b)=T^a T^b give all marginal identities.
    Stationarity/reversibility are separately reported, not required.
    """
    p,T=_markov(initial,transition)
    if type(times) is not list or any(type(t) is not int or t<0 for t in times) or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError("strictly increasing natural times required")
    x=_word(len(p),len(times),word)
    mass=Fraction(1)
    if times:
        mass=_row_apply(p,_power(T,times[0]))[x[0]]
        for t,s,i,j in zip(times,times[1:],x,x[1:]):
            mass*=_power(T,s-t)["entries"][i][j]
    return {"schema":"infinite-markov-cylinder/v1","initial":list(map(pack,p)),
            "transition":rc._packed(T),"times":times[:],"word":word[:],
            "probability":pack(mass),"stationary":_row_apply(p,T)==p,
            "reversible_stationary":_row_apply(p,T)==p and all(
                p[i]*T["entries"][i][j]==p[j]*T["entries"][j][i]
                for i in range(len(p)) for j in range(len(p))),
            "scope":"all natural-time cylinders by Markov formula and classical extension"}


def verify_markov(initial,transition,times,word,c):
    try:
        return _same(c,markov(initial,transition,times,word))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False


def markov_marginal(initial,transition,times,word,omitted_time):
    """Independently sum one inserted coordinate and compare deletion."""
    p,T=_markov(initial,transition)
    base=markov(initial,transition,times,word)
    if type(omitted_time) is not int or omitted_time<0 or omitted_time in times:
        raise ValueError("new natural time required")
    ts=sorted(times+[omitted_time])
    i=ts.index(omitted_time)
    from mathos.research.analytic_intervals import unpack
    total=sum((unpack(markov(initial,transition,ts,word[:i]+[j]+word[i:])["probability"])
               for j in range(len(p))),Fraction(0))
    if total!=unpack(base["probability"]):
        raise ArithmeticError("Markov marginal identity failed")
    return {"schema":"markov-cylinder-deletion/v1","base":base,"inserted_time":omitted_time,
            "marginal_sum":pack(total)}


def verify_markov_marginal(initial,transition,times,word,omitted_time,c):
    try:
        return _same(c,markov_marginal(initial,transition,times,word,omitted_time))
    except (ValueError,TypeError,KeyError,ArithmeticError):
        return False
