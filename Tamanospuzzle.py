# PruebasSimple.py
import csv, io, os, math, random, statistics, datetime, tempfile, uuid
from contextlib import redirect_stdout

# ====== Imports de agentes/utilidades ======
try:
    from AgentePuzzleN import AgentePuzzleN
except Exception as e:
    raise SystemExit("Falta AgentePuzzleN.py en la carpeta actual. Copia el que te pasé antes.") from e

try:
    from utils_puzzleN import barajar_desde_meta_n, goal_for
except Exception:
    def goal_for(n): return tuple(list(range(1, n*n)) + [0])
    def barajar_desde_meta_n(goal, n, pasos=60):
        s = list(goal)
        for _ in range(pasos):
            idx0 = s.index(0)
            r, c = divmod(idx0, n)
            movs = []
            if r > 0:   movs.append(idx0 - n)
            if r < n-1: movs.append(idx0 + n)
            if c > 0:   movs.append(idx0 - 1)
            if c < n-1: movs.append(idx0 + 1)
            j = random.choice(movs)
            s[idx0], s[j] = s[j], s[idx0]
        return tuple(s)

# ====== Wilcoxon (puro Python, por si no hay SciPy) ======
def _rank_abs(values):
    indexed = sorted([(abs(v), i) for i, v in enumerate(values)])
    ranks = [0.0]*len(values)
    i = 0; r = 1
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

def wilcoxon_signed_rank(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    diffs = [d for d in diffs if d != 0]
    n = len(diffs)
    if n == 0: return 0.0, 1.0
    ranks = _rank_abs(diffs)
    Wpos = sum(r for d, r in zip(diffs, ranks) if d > 0)
    Wneg = sum(r for d, r in zip(diffs, ranks) if d < 0)
    W = min(Wpos, Wneg)
    mean = n * (n + 1) / 4.0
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
    if var <= 0: return W, 1.0
    z = abs((W - mean) / math.sqrt(var))
    p = 2.0 * (0.5 * math.erfc(z / math.sqrt(2.0)))
    return W, max(0.0, min(1.0, p))

# ====== Factor de ramificación efectivo ======
def branching_from_Nd(N, d, tol=1e-6, maxit=50):
    if d <= 1: return max(N-1, 0.0)
    def S(b):
        if abs(b-1.0) < 1e-9: return (d+1) - N
        return (b**(d+1) - 1.0)/(b - 1.0) - N
    lo, hi = 1.0, 1000.0
    if N <= d + 1: return 1.0
    if S(lo) > 0: lo, hi = hi, lo
    for _ in range(maxit):
        mid = 0.5*(lo+hi); val = S(mid)
        if abs(val) < tol: return mid
        if val > 0: hi = mid
        else: lo = mid
    return 0.5*(lo+hi)

# ====== Helpers ======
def write_csv_safely(rows, fieldnames, base_path):
    os.makedirs(os.path.dirname(base_path), exist_ok=True)
    try:
        with open(base_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader(); w.writerows(rows)
        print(f"\nCSV guardado en: {os.path.abspath(base_path)}")
        return base_path
    except PermissionError:
        root, ext = os.path.splitext(base_path)
        alt = f"{root}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
        try:
            with open(alt, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader(); w.writerows(rows)
            print(f"\n[AVISO] Archivo bloqueado. Guardé en: {os.path.abspath(alt)}")
            return alt
        except PermissionError:
            temp_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4().hex}.csv")
            with open(temp_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader(); w.writerows(rows)
            print(f"\n[AVISO] Guardé en TEMP: {temp_path}")
            return temp_path

# ====== Núcleo ======
def run_one(n, e0, heur, tech, goal):
    ag = AgentePuzzleN(n)
    ag.set_estado_inicial(e0)
    ag.set_estado_meta(goal)
    ag.set_heuristica(heur)
    ag.set_tecnica(tech)
    f = io.StringIO()
    with redirect_stdout(f):
        ag.programa()
    mr = ag.get_medida_rendimiento()
    return {
        "heuristica": heur, "tecnica": tech,
        "pasos": mr.get("pasos", 0), "costo": mr.get("costo", 0),
        "expandidos": mr.get("operaciones", 0),
        "generados": mr.get("generados", 0),
        "tiempo": mr.get("tiempo", 0.0),
    }

def main():
    print("=== Experimentos N-Puzzle (Greedy / A*) ===")
    # ---- ÚNICA pregunta ----
    s = input("Tamaño n (3 o 4 recomendado) [3]: ").strip()
    n = int(s) if s else 3

    # Defaults según n
    if n == 3:
        N = 1000; rmin, rmax = 40, 80
    elif n == 4:
        N = 200;  rmin, rmax = 10, 30
    else:
        # Para n>4, mantenemos números moderados
        N = 100;  rmin, rmax = 5, 15

    TECHS = ["greedy", "a_estrella"]
    HEURS = ["misplaced", "manhattan", "linear_conflict"]
    seed = 42
    random.seed(seed)

    goal = goal_for(n)
    rows = []
    print(f"\nCorriendo {N} instancias en {n}x{n} (barajado {rmin}-{rmax}), técnicas={TECHS}, heurísticas={HEURS} ...")
    tick_every = max(1, N // 10)

    for i in range(N):
        pasos_baraj = random.randint(rmin, rmax)
        e0 = barajar_desde_meta_n(goal, n, pasos=pasos_baraj)
        for heur in HEURS:
            for tech in TECHS:
                r = run_one(n, e0, heur, tech, goal)
                r["instancia"] = i
                r["barajado"] = pasos_baraj
                rows.append(r)
        if (i+1) % tick_every == 0:
            print(f"  progreso: {i+1}/{N} ({(i+1)/N:0.0%})")

    # CSV
    out_dir = "out"
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_name = f"resultados_puzzle{n}x{n}_{ts}.csv"
    fieldnames = ["instancia","barajado","heuristica","tecnica","pasos","costo","expandidos","generados","tiempo"]
    csv_path = write_csv_safely(rows, fieldnames, os.path.join(out_dir, csv_name))

    # Promedios
    def filt(h, t): return [r for r in rows if r["heuristica"]==h and r["tecnica"]==t]
    print(f"\n== Promedios {n}x{n} por (heurística, técnica) ==")
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            mp = statistics.fmean(r["pasos"] for r in data) if data else 0.0
            me = statistics.fmean(r["expandidos"] for r in data) if data else 0.0
            mg = statistics.fmean(r["generados"] for r in data) if data else 0.0
            mt = statistics.fmean(r["tiempo"] for r in data) if data else 0.0
            print(f"{h:16s} {t:10s}  pasos={mp:.2f}  expandidos={me:.1f}  generados={mg:.1f}  tiempo={mt:.4f}s")

    # Completitud
    print("\n== Completitud (por combinación) ==")
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            solved = sum(1 for r in data if r["costo"] != float("inf"))
            rate = 100.0 * solved / len(data) if data else 0.0
            print(f"{h:16s} {t:10s}  completitud={rate:.1f}%  ({solved}/{len(data)})")

    # Factor de ramificación efectivo
    print("\n== Factor de ramificación efectivo (promedio) ==")
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            mean_d = statistics.fmean(r["pasos"] for r in data) if data else 0.0
            mean_N = statistics.fmean(r["expandidos"] for r in data) if data else 0.0
            b_eff = branching_from_Nd(mean_N, mean_d) if mean_d > 0 else 0.0
            print(f"{h:16s} {t:10s}  b_efectivo≈{b_eff:.3f}  (d≈{mean_d:.2f}, N≈{mean_N:.1f})")

    # Wilcoxon pareado (expandidos)
    print("\n== Wilcoxon por técnica (métrica: expandidos) ==")
    def series(rows, t, h):
        return [r["expandidos"] for r in sorted([r for r in rows if r["tecnica"]==t and r["heuristica"]==h], key=lambda x: x["instancia"])]

    pairs = [("manhattan","misplaced"), ("linear_conflict","manhattan"), ("linear_conflict","misplaced")]
    for t in TECHS:
        for h1, h2 in pairs:
            a = series(rows, t, h1); b = series(rows, t, h2)
            m = min(len(a), len(b))
            if m == 0:
                print(f"{t:10s}: {h1} vs {h2}  -> sin datos")
                continue
            W, p = wilcoxon_signed_rank(a[:m], b[:m])
            print(f"{t:10s}: {h1:16s} vs {h2:16s}  -> W={W:.1f}, p≈{p:.4g}")

    print(f"\nArchivo con resultados: {os.path.abspath(csv_path)}")
    print("¡Listo!")

if __name__ == "__main__":
    main()
