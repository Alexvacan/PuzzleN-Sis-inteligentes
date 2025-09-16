# AgentePuzzleN.py
import heapq, time
from AgenteBuscador import AgenteBuscador

class AgentePuzzleN(AgenteBuscador):
    """
    Estado: tupla de n*n enteros (0 es el hueco), row-major.
    Meta por defecto: (1,2,...,n*n-1,0)
    Técnicas: set_tecnica("a_estrella" | "greedy")
    Heurísticas: set_heuristica("misplaced" | "manhattan" | "linear_conflict")
    """

    def __init__(self, n=3):
        super().__init__()
        self.n = n
        self.__heuristica = "manhattan"
        goal = tuple(list(range(1, n*n)) + [0])
        self._goal_index = {v: i for i, v in enumerate(goal)}

    def set_heuristica(self, nombre: str):
        self.__heuristica = nombre.lower()

    # --------- Sucesores ----------
    def generar_hijos(self, e):
        n = self.n
        idx0 = e.index(0)
        r, c = divmod(idx0, n)
        hijos = []

        def swap(tupla, i, j):
            lst = list(tupla)
            lst[i], lst[j] = lst[j], lst[i]
            return tuple(lst)

        if r > 0:   hijos.append(swap(e, idx0, idx0 - n))
        if r < n-1: hijos.append(swap(e, idx0, idx0 + n))
        if c > 0:   hijos.append(swap(e, idx0, idx0 - 1))
        if c < n-1: hijos.append(swap(e, idx0, idx0 + 1))
        return hijos

    # --------- Coste del camino ----------
    def get_costo(self, camino):
        return len(camino) - 1

    # --------- Heurísticas ----------
    def _h_misplaced(self, s):
        meta = self.get_estado_meta()
        return sum(1 for i, v in enumerate(s) if v != 0 and v != meta[i])

    def _h_manhattan(self, s):
        n = self.n
        dist = 0
        for idx, v in enumerate(s):
            if v == 0: continue
            g = self._goal_index[v]
            r1, c1 = divmod(idx, n)
            r2, c2 = divmod(g, n)
            dist += abs(r1-r2) + abs(c1-c2)
        return dist

    def _linear_conflicts_in_line(self, line_vals, is_row=True, row_or_col_idx=0):
        # Cuenta conflictos en una fila/columna de longitud n
        n = self.n
        conflicts = 0
        for i in range(n):
            vi = line_vals[i]
            if vi == 0: continue
            gi = self._goal_index[vi]
            ri, ci = divmod(gi, n)
            for j in range(i+1, n):
                vj = line_vals[j]
                if vj == 0: continue
                gj = self._goal_index[vj]
                rj, cj = divmod(gj, n)
                # Ambos pertenecen a esta fila meta (is_row) o a esta columna meta (!is_row)
                if is_row and ri == row_or_col_idx and rj == row_or_col_idx:
                    if ci > cj: conflicts += 1
                if (not is_row) and ci == row_or_col_idx and cj == row_or_col_idx:
                    if ri > rj: conflicts += 1
        return conflicts

    def _h_linear_conflict(self, s):
        base = self._h_manhattan(s)
        n = self.n
        conflicts = 0
        # filas
        for r in range(n):
            line = [s[r*n + c] for c in range(n)]
            conflicts += self._linear_conflicts_in_line(line, True, r)
        # columnas
        for c in range(n):
            line = [s[r*n + c] for r in range(n)]
            conflicts += self._linear_conflicts_in_line(line, False, c)
        return base + 2*conflicts

    # Wrapper
    def _h(self, s):
        if self.__heuristica == "misplaced": return self._h_misplaced(s)
        if self.__heuristica == "manhattan": return self._h_manhattan(s)
        if self.__heuristica == "linear_conflict": return self._h_linear_conflict(s)
        return self._h_manhattan(s)

    # --------- Solubilidad general (n impar/par) ----------
    def es_soluble(self, s, meta):
        n = self.n
        def invs(t):
            arr = [x for x in t if x != 0]
            inv = 0
            for i in range(len(arr)):
                for j in range(i+1, len(arr)):
                    if arr[i] > arr[j]: inv += 1
            return inv

        if n % 2 == 1:
            # n impar: paridad de inversiones igual en s y meta
            return invs(s) % 2 == invs(meta) % 2
        else:
            # n par: (inversions + fila_del_hueco_desde_abajo) % 2 debe coincidir en s y meta
            def row_from_bottom(t):
                r_top = (t.index(0) // n)
                return n - r_top  # 1..n
            return ((invs(s) + row_from_bottom(s)) % 2) == ((invs(meta) + row_from_bottom(meta)) % 2)

    # --------- Búsqueda (A* / Greedy) con métricas ----------
    def programa(self):
        inicio_t = time.time()
        n = self.n
        start = self.get_estado_inicial()
        goal = self.get_estado_meta()
        if not self.es_soluble(start, goal):
            self.set_acciones([start])
            self._medida_rendimiento.update({
                "pasos": 0, "costo": float("inf"),
                "operaciones": 0, "generados": 0,
                "tiempo": time.time() - inicio_t
            })
            print("Instancia NO soluble.")
            return

        tecnica = getattr(self, "_AgenteBuscador__tecnica", "").lower()
        open_heap = []
        tie = 0
        g_score = {start: 0}
        parent = {start: None}

        def h_estado(s): return self._h(s)

        h0 = h_estado(start)
        # push inicial: f = h0 (sirve para A* y Greedy)
        heapq.heappush(open_heap, (h0, tie, start)); tie += 1
        closed = set(); expansions = 0; generated = 0

        while open_heap:
            _, _, current = heapq.heappop(open_heap)
            if current in closed: continue
            closed.add(current); expansions += 1

            if current == goal:
                path = []
                s = current
                while s is not None:
                    path.append(s); s = parent[s]
                path.reverse()
                self.set_acciones(path)
                self._medida_rendimiento.update({
                    "pasos": len(path)-1, "costo": len(path)-1,
                    "operaciones": expansions, "generados": generated,
                    "tiempo": time.time() - inicio_t
                })
                return

            g_curr = g_score[current]
            sucesores = self.generar_hijos(current)
            generated += len(sucesores)

            for vecino in sucesores:
                tentative_g = g_curr + 1
                if vecino in closed and tentative_g >= g_score.get(vecino, float("inf")):
                    continue
                if tentative_g < g_score.get(vecino, float("inf")):
                    parent[vecino] = current
                    g_score[vecino] = tentative_g
                    h = h_estado(vecino)
                    f = h if tecnica == "greedy" else tentative_g + h
                    heapq.heappush(open_heap, (f, tie, vecino)); tie += 1

        # Frontera vacía
        self.set_acciones([start])
        self._medida_rendimiento.update({
            "pasos": 0, "costo": float("inf"),
            "operaciones": expansions, "generados": generated,
            "tiempo": time.time() - inicio_t
        })
        print("No se encontró solución.")
