# experimentos.py
import csv, io, random, statistics, math
from contextlib import redirect_stdout
from AgentePuzzle8 import AgentePuzzle8

# ---------- Utils ----------
try:
    from utils_puzzle8 import barajar_desde_meta
except Exception:
    # Fallback por si no existe el módulo
    def barajar_desde_meta(ef=(1,2,3,4,5,6,7,8,0), pasos=60):
        s = list(ef)
        for _ in range(pasos):
            idx0 = s.index(0)
            r, c = divmod(idx0, 3)
            movs = []
            if r > 0: movs.append(idx0 - 3)
            if r < 2: movs.append(idx0 + 3)
            if c > 0: movs.append(idx0 - 1)
            if c < 2: movs.append(idx0 + 1)
            j = random.choice(movs)
            s[idx0], s[j] = s[j], s[idx0]
        return tuple(s)

# --- Wilcoxon: SciPy si existe; si no, versión pura en Python ---
HAS_SCIPY = False
try:
    from scipy.stats import wilcoxon as scipy_wilcoxon  # type: ignore
    HAS_SCIPY = True
except Exception:
    def _rank_abs(values):
        indexed = sorted([(abs(v), i) for i, v in enumerate(values)])
        ranks = [0.0]*len(values)
        i = 0
        r = 1
        while i < len(indexed):
            j = i
            while j+1 < len(indexed) and indexed[j+1][0] == indexed[i][0]:
                j += 1
            avg_rank = (r + (r + (j - i))) / 2.0
            for k in range(i, j+1):
                ranks[indexed[k][1]] = avg_rank
            r += (j - i + 1)
            i = j + 1
        return ranks

    def scipy_wilcoxon(a, b):
        # Implementación aproximada (normal) del test de Wilcoxon pareado
        diffs = [x - y for x, y in zip(a, b)]
        diffs = [d for d in diffs if d != 0]
        n = len(diffs)
        if n == 0:
            return 0.0, 1.0
        ranks = _rank_abs(diffs)
        Wpos = sum(r for d, r in zip(diffs, ranks) if d > 0)
        Wneg = sum(r for d, r in zip(diffs, ranks) if d < 0)
        W = min(Wpos, Wneg)
        mean = n * (n + 1) / 4.0
        # var con corrección por empates
        absvals = [abs(d) for d in diffs]; absvals.sort()
        var = n * (n + 1) * (2 * n + 1) / 24.0
        i = 0
        while i < n:
            j = i
            while j + 1 < n and absvals[j+1] == absvals[i]:
                j += 1
            t = j - i + 1
            if t > 1:
                var -= (t * (t - 1) * (t + 1)) / 48.0
            i = j + 1
        if var <= 0:
            return W, 1.0
        z = abs((W - mean) / math.sqrt(var))
        p = 2.0 * (0.5 * math.erfc(z / math.sqrt(2.0)))
        return W, max(0.0, min(1.0, p))

# --- Factor de ramificación efectivo ---
def branching_from_Nd(N, d, tol=1e-6, maxit=50):
    if d <= 1:
        return max(N-1, 0.0)
    def S(b):
        if abs(b-1.0) < 1e-9:
            return (d+1) - N
        return (b**(d+1) - 1.0)/(b - 1.0) - N
    lo, hi = 1.0, 1000.0
    if N <= d + 1:
        return 1.0
    if S(lo) > 0:
        lo, hi = hi, lo
    for _ in range(maxit):
        mid = 0.5*(lo+hi); val = S(mid)
        if abs(val) < tol: return mid
        if val > 0: hi = mid
        else: lo = mid
    return 0.5*(lo+hi)

# ---------- Config ----------
N = 1000
GOAL = (1,2,3,4,5,6,7,8,0)
HEURS = ["misplaced", "manhattan", "linear_conflict"]
TECHS = ["greedy", "a_estrella"]
RANGE_SHUFFLE = (40, 80)
CSV_OUT = "resultados_puzzle8.csv"
SEED = 42
random.seed(SEED)

# ---------- Core ----------
def run_one(e0, heur, tech):
    ag = AgentePuzzle8()
    ag.set_estado_inicial(e0)
    ag.set_estado_meta(GOAL)
    ag.set_heuristica(heur)
    ag.set_tecnica(tech)
    # Silenciar prints del agente
    f = io.StringIO()
    with redirect_stdout(f):
        ag.programa()
    mr = ag.get_medida_rendimiento()
    return {
        "heuristica": heur,
        "tecnica": tech,
        "pasos": mr.get("pasos", 0),
        "costo": mr.get("costo", 0),
        "expandidos": mr.get("operaciones", 0),
        "generados": mr.get("generados", 0),
        "tiempo": mr.get("tiempo", 0.0),
    }

def main():
    rows = []
    # Generar N estados y correr 6 combinaciones
    for i in range(N):
        pasos = random.randint(*RANGE_SHUFFLE)
        e0 = barajar_desde_meta(GOAL, pasos=pasos)
        for heur in HEURS:
            for tech in TECHS:
                r = run_one(e0, heur, tech)
                r["instancia"] = i
                r["barajado"] = pasos
                rows.append(r)

    # Escribir CSV
    fieldnames = ["instancia","barajado","heuristica","tecnica",
                  "pasos","costo","expandidos","generados","tiempo"]
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    # Resumen de promedios por combinación
    print("\n== Promedios por (heurística, técnica) ==")
    def filt(h, t): return [r for r in rows if r["heuristica"]==h and r["tecnica"]==t]
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            mean_pasos = statistics.fmean(r["pasos"] for r in data)
            mean_exp = statistics.fmean(r["expandidos"] for r in data)
            mean_gen = statistics.fmean(r["generados"] for r in data)
            mean_t = statistics.fmean(r["tiempo"] for r in data)
            print(f"{h:16s} {t:10s}  pasos={mean_pasos:.2f}  expandidos={mean_exp:.1f}  generados={mean_gen:.1f}  tiempo={mean_t:.4f}s")

    # Completitud
    print("\n== Completitud (por combinación) ==")
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            solved = sum(1 for r in data if r["costo"] != float("inf"))
            rate = 100.0 * solved / len(data) if data else 0.0
            print(f"{h:16s} {t:10s}  completitud={rate:.1f}%  ({solved}/{len(data)})")

    # Factor de ramificación efectivo (promedio aproximado)
    print("\n== Factor de ramificación efectivo (promedio) ==")
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            mean_d = sum(r["pasos"] for r in data) / len(data)
            mean_N = sum(r["expandidos"] for r in data) / len(data)
            b_eff = branching_from_Nd(mean_N, mean_d) if mean_d > 0 else 0.0
            print(f"{h:16s} {t:10s}  b_efectivo≈{b_eff:.3f}  (d≈{mean_d:.2f}, N≈{mean_N:.1f})")

    # Pruebas de Wilcoxon (pareadas por instancia) usando "expandidos"
    print("\n== Wilcoxon por técnica (métrica: expandidos) ==")
    def series(rows, tecnica, heur):
        return [r["expandidos"] for r in sorted(
            [r for r in rows if r["tecnica"]==tecnica and r["heuristica"]==heur],
            key=lambda x: x["instancia"])]
    pairs = [("manhattan","misplaced"), ("linear_conflict","manhattan"), ("linear_conflict","misplaced")]
    for t in TECHS:
        for h1, h2 in pairs:
            a = series(rows, t, h1)
            b = series(rows, t, h2)
            m = min(len(a), len(b))
            stat, p = scipy_wilcoxon(a[:m], b[:m])  # SciPy o fallback puro-Python
            try:
                # SciPy retorna StatisticResult; si es así, extrae .statistic y .pvalue
                if hasattr(stat, "statistic") and hasattr(stat, "pvalue"):
                    print(f"{t:10s}: {h1:16s} vs {h2:16s}  -> W={stat.statistic:.0f}, p={stat.pvalue:.3g}")
                else:
                    print(f"{t:10s}: {h1:16s} vs {h2:16s}  -> W={stat:.1f}, p≈{p:.4g}")
            except Exception:
                print(f"{t:10s}: {h1:16s} vs {h2:16s}  -> W={stat:.1f}, p≈{p:.4g}")

    print(f"\nCSV guardado en: {CSV_OUT}")

if __name__ == "__main__":
    main()
