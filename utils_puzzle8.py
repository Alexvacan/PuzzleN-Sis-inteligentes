# utils_puzzleN.py
import random

def barajar_desde_meta_n(goal, n, pasos=60):
    s = list(goal)
    for _ in range(pasos):
        idx0 = s.index(0)
        r, c = divmod(idx0, n)
        movs = []
        if r > 0:     movs.append(idx0 - n)
        if r < n-1:   movs.append(idx0 + n)
        if c > 0:     movs.append(idx0 - 1)
        if c < n-1:   movs.append(idx0 + 1)
        j = random.choice(movs)
        s[idx0], s[j] = s[j], s[idx0]
    return tuple(s)

def goal_for(n):
    return tuple(list(range(1, n*n)) + [0])
