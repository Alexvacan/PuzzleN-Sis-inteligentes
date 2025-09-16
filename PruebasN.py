# experimentos_n.py
import csv, io, random, statistics, math
from contextlib import redirect_stdout
from AgentePuzzleN import AgentePuzzleN
from utils_puzzleN import barajar_desde_meta_n, goal_for

# -------- Config --------
DIM = 3           # cambia a 4 para 15-puzzle
N = 1000 if DIM==3 else 200   # bajar si usas 4x4
GOAL = goal_for(DIM)
HEURS = ["misplaced", "manhattan", "linear_conflict"]
TECHS = ["greedy", "a_estrella"]
RANGE_SHUFFLE = (40, 80) if DIM==3 else (10, 30)
CSV_OUT = f"resultados_puzzle{DIM}x{DIM}.csv"
SEED = 42
random.seed(SEED)

def run_one(e0, heur, tech):
    ag = AgentePuzzleN(DIM)
    ag.set_estado_inicial(e0)
    ag.set_estado_meta(GOAL)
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

# (reuso de branching_from_Nd y Wilcoxon puro-Python del script anterior, si los quieres igual)

def main():
    rows = []
    for i in range(N):
        pasos = random.randint(*RANGE_SHUFFLE)
        e0 = barajar_desde_meta_n(GOAL, DIM, pasos=pasos)
        for h in HEURS:
            for t in TECHS:
                r = run_one(e0, h, t)
                r["instancia"] = i; r["barajado"] = pasos
                rows.append(r)

    # CSV
    fieldnames = ["instancia","barajado","heuristica","tecnica","pasos","costo","expandidos","generados","tiempo"]
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames); w.writeheader(); w.writerows(rows)

    # Promedios
    print(f"\n== Promedios {DIM}x{DIM} por (heurística, técnica) ==")
    def filt(h, t): return [r for r in rows if r["heuristica"]==h and r["tecnica"]==t]
    for h in HEURS:
        for t in TECHS:
            data = filt(h, t)
            mp = statistics.fmean(r["pasos"] for r in data)
            me = statistics.fmean(r["expandidos"] for r in data)
            mg = statistics.fmean(r["generados"] for r in data)
            mt = statistics.fmean(r["tiempo"] for r in data)
            print(f"{h:16s} {t:10s}  pasos={mp:.2f}  expandidos={me:.1f}  generados={mg:.1f}  tiempo={mt:.4f}s")

    print(f"\nCSV guardado en: {CSV_OUT}")

if __name__ == "__main__":
    main()
