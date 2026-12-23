"""VIGÍLIA 0.1.0, classe Adwin autoral extraída integralmente do blob d24efce7. Sem River, sem HST."""
import math

class Adwin:
    """Janela que cresce enquanto o mundo é o mesmo e se corta quando a média muda. Guarda a história em baldes de tamanho 1, 2, 4…"""
    def __init__(s, delta=.002, M=5): s.d = delta; s.M = M; s.b = []; s.t = 0
    def tam(s): return sum(n for n, _, _ in s.b)
    def media(s): n = s.tam(); return sum(x for _, x, _ in s.b) / n if n else 0.
    def por(s, x):
        s.b.append((1, x, 0.)); s.t += 1; k = 1; mudou = False
        while True:
            ix = [i for i, q in enumerate(s.b) if q[0] == k]
            if len(ix) <= s.M: break
            (n1, a, v1), (n2, c, v2) = s.b[ix[0]], s.b[ix[1]]; s.b[ix[0]:ix[1] + 1] = [(n1 + n2, a + c, v1 + v2 + n1 * n2 / (n1 + n2) * (a / n1 - c / n2) ** 2)]; k *= 2
        while s.tam() >= 10:
            n = s.tam(); tot = sum(q[1] for q in s.b); m = tot / n; var = sum(q[2] + q[0] * (q[1] / q[0] - m) ** 2 for q in s.b) / n; n0 = s0 = 0; cortar = False
            for q in s.b[:-1]:
                n0 += q[0]; s0 += q[1]; n1 = n - n0
                if n0 < 5 or n1 < 5: continue
                dl = math.log(2 * math.log(n) / s.d); mm = 1 / (1 / n0 + 1 / n1); eps = math.sqrt(2 / mm * var * dl) + 2 / 3 / mm * dl * s.esc
                if abs(s0 / n0 - (tot - s0) / n1) > eps: cortar = True; break
            if not cortar: break
            s.b.pop(0); mudou = True
        return mudou
    esc = 1.
