from AgenteBuscador import AgenteBuscador
import heapq
import time

class AgentePuzzle8(AgenteBuscador):
    """
    Estado: tupla de 9 enteros (0 es el hueco), fila mayor.
    Meta por defecto: (1,2,3,4,5,6,7,8,0)
    """

    def __init__(self):
        super().__init__()
        self.__heuristica = "manhattan" 
        self._goal_index = {v: i for i, v in enumerate((1,2,3,4,5,6,7,8,0))}

    def set_heuristica(self, nombre: str):
        self.__heuristica = nombre.lower()

    def generar_hijos(self, e):
        idx0 = e.index(0)
        fila, col = divmod(idx0, 3)
        hijos = []

        def swap(tupla, i, j):
            lst = list(tupla)
            lst[i], lst[j] = lst[j], lst[i]
            return tuple(lst)

        if fila > 0:   # arriba
            hijos.append(swap(e, idx0, idx0 - 3))
        if fila < 2:   # abajo
            hijos.append(swap(e, idx0, idx0 + 3))
        if col > 0:    # izquierda
            hijos.append(swap(e, idx0, idx0 - 1))
        if col < 2:    # derecha
            hijos.append(swap(e, idx0, idx0 + 1))

        return hijos

    def get_costo(self, camino):
        return len(camino) - 1

    def get_heuristica(self, camino):
        estado = camino[-1]
        if self.__heuristica == "misplaced":
            return self._h_misplaced(estado)
        elif self.__heuristica == "manhattan":
            return self._h_manhattan(estado)
        elif self.__heuristica == "linear_conflict":
            return self._h_linear_conflict(estado)
        elif self.__heuristica == "nilsson":
            return self._h_nilsson(estado)
        elif self.__heuristica == "gaschnig":
            return self._h_gaschnig(estado)
        else:
            return self._h_manhattan(estado)

    def _h_misplaced(self, s):
        meta = self.get_estado_meta()
        return sum(1 for i in range(9) if s[i] != 0 and s[i] != meta[i])

    def _h_manhattan(self, s):
        dist = 0
        for idx, v in enumerate(s):
            if v == 0: 
                continue
            goal = self._goal_index[v]
            r1, c1 = divmod(idx, 3)
            r2, c2 = divmod(goal, 3)
            dist += abs(r1 - r2) + abs(c1 - c2)
        return dist

    def _linear_conflicts_in_line(self, line_vals, is_row=True, row_or_col_idx=0):
        conflicts = 0
        for i in range(3):
            vi = line_vals[i]
            if vi == 0:
                continue
            goal_i = self._goal_index[vi]
            r_i, c_i = divmod(goal_i, 3)
            for j in range(i+1, 3):
                vj = line_vals[j]
                if vj == 0:
                    continue
                goal_j = self._goal_index[vj]
                r_j, c_j = divmod(goal_j, 3)
                if is_row and r_i == row_or_col_idx and r_j == row_or_col_idx:
                    if c_i > c_j:
                        conflicts += 1
                if (not is_row) and c_i == row_or_col_idx and c_j == row_or_col_idx:
                    if r_i > r_j:
                        conflicts += 1
        return conflicts

    def _h_linear_conflict(self, s):
        base = self._h_manhattan(s)
        conflicts = 0
        for r in range(3):
            line = [s[3*r + c] for c in range(3)]
            conflicts += self._linear_conflicts_in_line(line, is_row=True, row_or_col_idx=r)
        for c in range(3):
            line = [s[r*3 + c] for r in range(3)]
            conflicts += self._linear_conflicts_in_line(line, is_row=False, row_or_col_idx=c)
        return base + 2 * conflicts

    def _h_nilsson(self, s):
        h = self._h_manhattan(s)
        perim = [0,1,2,5,8,7,6,3]
        def next_goal(v): return 1 if v == 8 else (v + 1)
        seq = 0
        if s[4] != 0:
            seq += 1
        perim_vals = [s[i] for i in perim]
        for k in range(8):
            v = perim_vals[k]
            w = perim_vals[(k+1) % 8]
            if v == 0 or w == 0 or next_goal(v) != w:
                seq += 1
        return h + 3*seq

    def _h_gaschnig(self, s):
        s_list = list(s)
        meta = list(self.get_estado_meta())
        pos = {v:i for i,v in enumerate(s_list)}
        swaps = 0
        while s_list != meta:
            zero_idx = pos[0]
            if s_list[zero_idx] != meta[zero_idx]:
                target_val = meta[zero_idx]
                target_idx = pos[target_val]
                s_list[zero_idx], s_list[target_idx] = s_list[target_idx], s_list[zero_idx]
                pos[0], pos[target_val] = target_idx, zero_idx
            else:
                for i in range(9):
                    if s_list[i] != meta[i]:
                        v = s_list[i]                         # <-- capturar antes
                        s_list[zero_idx], s_list[i] = s_list[i], s_list[zero_idx]
                        pos[v] = zero_idx                    # <-- actualizar correcto
                        pos[0] = i
                        break
            swaps += 1
        return swaps

    # ------ Comprobación de solubilidad (8-puzzle) ------
    def es_soluble(self, s, meta):
        # Para 3x3, es soluble si la paridad de inversiones es la misma en s y meta.
        def inversiones(t):
            arr = [x for x in t if x != 0]
            inv = 0
            for i in range(len(arr)):
                for j in range(i+1, len(arr)):
                    if arr[i] > arr[j]:
                        inv += 1
            return inv
        return inversiones(s) % 2 == inversiones(meta) % 2

    # ------ A* optimizado con heapq ------
    def programa(self):
        inicio_t = time.time()

        start = self.get_estado_inicial()
        goal = self.get_estado_meta()

        # Chequeo rápido de solubilidad
        if not self.es_soluble(start, goal):
            self.set_acciones([start])  # sin plan
            self._medida_rendimiento["pasos"] = 0
            self._medida_rendimiento["costo"] = float("inf")
            self._medida_rendimiento["operaciones"] = 0
            self._medida_rendimiento["generados"] = 0
            self._medida_rendimiento["tiempo"] = time.time() - inicio_t
            print("Instancia NO soluble. (paridad de inversiones distinta)")
            return

        # Detectar técnica (greedy | a_estrella)
        tecnica = getattr(self, "_AgenteBuscador__tecnica", "").lower()

        # Estructuras de búsqueda con heap
        # open: heap de (f, tie, estado)
        open_heap = []
        tie = 0  # desempate estable para heap
        g_score = {start: 0}
        parent = {start: None}

        # Heurística directa sobre estado (igual a lo que ya usas en tu código)
        def h_estado(s):
            if self.__heuristica == "misplaced":
                meta = goal
                return sum(1 for i in range(9) if s[i] != 0 and s[i] != meta[i])
            elif self.__heuristica == "manhattan":
                dist = 0
                for idx, v in enumerate(s):
                    if v == 0: continue
                    goal_idx = self._goal_index[v]
                    r1, c1 = divmod(idx, 3)
                    r2, c2 = divmod(goal_idx, 3)
                    dist += abs(r1 - r2) + abs(c1 - c2)
                return dist
            elif self.__heuristica == "linear_conflict":
                base = 0
                for idx, v in enumerate(s):
                    if v == 0: continue
                    goal_idx = self._goal_index[v]
                    r1, c1 = divmod(idx, 3)
                    r2, c2 = divmod(goal_idx, 3)
                    base += abs(r1 - r2) + abs(c1 - c2)
                conflicts = 0
                for r in range(3):
                    line = [s[3*r + c] for c in range(3)]
                    conflicts += self._linear_conflicts_in_line(line, True, r)
                for c in range(3):
                    line = [s[r*3 + c] for r in range(3)]
                    conflicts += self._linear_conflicts_in_line(line, False, c)
                return base + 2*conflicts
            elif self.__heuristica == "nilsson":
                dist = 0
                for idx, v in enumerate(s):
                    if v == 0: continue
                    goal_idx = self._goal_index[v]
                    r1, c1 = divmod(idx, 3)
                    r2, c2 = divmod(goal_idx, 3)
                    dist += abs(r1 - r2) + abs(c1 - c2)
                perim = [0,1,2,5,8,7,6,3]
                def next_goal(v): return 1 if v == 8 else (v + 1)
                seq = 0
                if s[4] != 0:
                    seq += 1
                perim_vals = [s[i] for i in perim]
                for k in range(8):
                    v = perim_vals[k]
                    w = perim_vals[(k+1) % 8]
                    if v == 0 or w == 0 or next_goal(v) != w:
                        seq += 1
                return dist + 3*seq
            elif self.__heuristica == "gaschnig":
                return self._h_gaschnig(s)
            else:
                # fallback manhattan
                dist = 0
                for idx, v in enumerate(s):
                    if v == 0: continue
                    goal_idx = self._goal_index[v]
                    r1, c1 = divmod(idx, 3)
                    r2, c2 = divmod(goal_idx, 3)
                    dist += abs(r1 - r2) + abs(c1 - c2)
                return dist

        h0 = h_estado(start)
        # Para A*: f = g(=0) + h0; para Greedy: f = h0 (idéntico en el push inicial)
        heapq.heappush(open_heap, (h0, tie, start))
        tie += 1

        closed = set()
        expansions = 0
        generated = 0  # nuevos: contador de nodos generados

        while open_heap:
            _, _, current = heapq.heappop(open_heap)

            if current in closed:
                continue
            closed.add(current)
            expansions += 1

            if current == goal:
                # reconstruir camino
                path = []
                s = current
                while s is not None:
                    path.append(s)
                    s = parent[s]
                path.reverse()
                self.set_acciones(path)
                self._medida_rendimiento["pasos"] = len(path) - 1
                self._medida_rendimiento["costo"] = len(path) - 1
                self._medida_rendimiento["operaciones"] = expansions
                self._medida_rendimiento["generados"] = generated
                self._medida_rendimiento["tiempo"] = time.time() - inicio_t
                print("Tiempo de ejecucion:", self._medida_rendimiento["tiempo"])
                return

            # expandir
            g_curr = g_score[current]

            # Generar sucesores y contarlos como "generados"
            sucesores = self.generar_hijos(current)
            generated += len(sucesores)

            for vecino in sucesores:
                tentative_g = g_curr + 1

                # Si ya está cerrado y no mejora g, no hacemos nada
                if vecino in closed and tentative_g >= g_score.get(vecino, float("inf")):
                    continue

                if tentative_g < g_score.get(vecino, float("inf")):
                    parent[vecino] = current
                    g_score[vecino] = tentative_g
                    h = h_estado(vecino)

                    if tecnica == "greedy":
                        f = h                    # Greedy Best-First (solo h)
                    else:
                        f = tentative_g + h      # A* por defecto

                    heapq.heappush(open_heap, (f, tie, vecino))
                    tie += 1

        # Si se vacía la frontera sin meta
        self.set_acciones([start])
        self._medida_rendimiento["pasos"] = 0
        self._medida_rendimiento["costo"] = float("inf")
        self._medida_rendimiento["operaciones"] = expansions
        self._medida_rendimiento["generados"] = generated
        self._medida_rendimiento["tiempo"] = time.time() - inicio_t
        print("Tiempo de ejecucion:", self._medida_rendimiento["tiempo"])
        print("No se encontró solución (frontera vacía).")

    def programa_bfs(self):
        from collections import deque
        inicio_t = time.time()
        start = self.get_estado_inicial()
        goal = self.get_estado_meta()
        if not self.es_soluble(start, goal):
            self.set_acciones([start])
            self._medida_rendimiento["pasos"] = 0
            self._medida_rendimiento["costo"] = float("inf")
            self._medida_rendimiento["operaciones"] = 0
            print("Instancia NO soluble. (paridad de inversiones distinta)")
            return

        frontier = deque([[start]])
        explored = set()
        expansions = 0

        while frontier:
            path = frontier.popleft()
            state = path[-1]
            if state == goal:
                self.set_acciones(path)
                self._medida_rendimiento["pasos"] = len(path) - 1
                self._medida_rendimiento["costo"] = len(path) - 1
                self._medida_rendimiento["operaciones"] = expansions
                print("Tiempo de ejecucion:", time.time() - inicio_t)
                return
            if state in explored:
                continue
            explored.add(state)
            expansions += 1
            for child in self.generar_hijos(state):
                if child not in explored:
                    frontier.append(path + [child])

        self.set_acciones([start])
        self._medida_rendimiento["pasos"] = 0
        self._medida_rendimiento["costo"] = float("inf")
        self._medida_rendimiento["operaciones"] = expansions
        print("Tiempo de ejecucion:", time.time() - inicio_t)
        print("No se encontró solución (frontera vacía).")
