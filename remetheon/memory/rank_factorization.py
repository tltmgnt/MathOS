"""Exact GF(2) rank factorization with split witnesses.

Columns are nonnegative integer bit masks. The verifier is independent of
the pivot search and checks A=B C, L B=I, C R=I by exact multiplication.
"""
def _matrix(rows, columns):
    if type(rows) is not int or rows < 0 or type(columns) is not list:
        raise ValueError("invalid matrix shape")
    if any(type(c) is not int or c < 0 or c.bit_length() > rows for c in columns):
        raise ValueError("invalid binary column")
    return columns


def _apply(columns, vector):
    _matrix(len(columns), [vector])
    result = 0
    while vector:
        bit = vector & -vector
        result ^= columns[bit.bit_length()-1]
        vector ^= bit
    return result


def _multiply(left, right):
    return [_apply(left, c) for c in right]


def _identity(n):
    return [1 << j for j in range(n)]


def _reduce(pivots, vector):
    coordinates = remainder = 0
    while vector:
        index = vector.bit_length()-1
        if index in pivots:
            value, mask = pivots[index]
            vector ^= value
            coordinates ^= mask
        else:
            bit = 1 << index
            vector ^= bit
            remainder ^= bit
    return coordinates, remainder


def factorize(rows, columns):
    columns = _matrix(rows, columns)
    pivots, basis, chosen = {}, [], []
    # Each pivot stores its representation in the chosen original columns.
    for index, column in enumerate(columns):
        mask, rest = _reduce(pivots, column)
        if rest:
            # Reconstruct the reduced vector: it equals column plus prior
            # pivot combinations, which are represented by mask.
            k = len(basis)
            pivots[rest.bit_length()-1] = (rest, mask ^ (1 << k))
            basis.append(column)
            chosen.append(index)
    r = len(basis)
    coords = [_reduce(pivots, col) for col in columns]
    if any(rest for _, rest in coords):
        raise ValueError("basis failed to span input")
    packet = {"rank": r, "B": basis, "C": [mask for mask, _ in coords],
              "L": [_reduce(pivots, 1 << i)[0] for i in range(rows)],
              "R": [1 << i for i in chosen]}
    verify(rows, columns, packet)
    return packet


def verify(rows, columns, packet):
    columns = _matrix(rows, columns)
    if type(packet) is not dict or set(packet) != {"rank", "B", "C", "L", "R"}:
        raise ValueError("invalid certificate")
    n = len(columns)
    r = packet["rank"]
    if type(r) is not int or not 0 <= r <= min(rows, n):
        raise ValueError("invalid rank")
    B,C,L,R = (_matrix(m, packet[k]) for m,k in
               ((rows,"B"),(r,"C"),(r,"L"),(n,"R")))
    if (len(B),len(C),len(L),len(R)) != (r,n,rows,r):
        raise ValueError("wrong factor shape")
    if _multiply(B,C) != columns:
        raise ValueError("factorization failed")
    if _multiply(L,B) != _identity(r) or _multiply(C,R) != _identity(r):
        raise ValueError("split witnesses failed")
    return r


def lean_example(rows, columns, packet):
    """Render validated numerical data only, never arbitrary Lean source.

    Kernel replay is separate; rendering a statement is not certification.
    """
    r = verify(rows, columns, packet)
    n = len(columns)
    def matrix(m, cols):
        entries = [(i,j) for j,c in enumerate(cols) for i in range(m) if c>>i&1]
        value = " || ".join(f"(i.val == {i} && j.val == {j})" for i,j in entries)
        body = f"if {value} then 1 else 0" if entries else "0"
        return f"((fun i j => {body}) : Matrix (Fin {m}) (Fin {len(cols)}) (ZMod 2))"
    args = [matrix(rows,columns),matrix(rows,packet["B"]),matrix(r,packet["C"]),
            matrix(r,packet["L"]),matrix(n,packet["R"])]
    return "example : MathOS.RankCertificate.check " + "\n  ".join(args) + " = true := by decide\n"
