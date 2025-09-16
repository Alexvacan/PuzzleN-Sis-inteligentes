# game_puzzleN.py
import pygame, sys, time, random

from AgentePuzzleN import AgentePuzzleN

# ---- Fallback utilidades si no tienes utils_puzzleN.py ----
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
            if r>0:     movs.append(idx0-n)
            if r<n-1:   movs.append(idx0+n)
            if c>0:     movs.append(idx0-1)
            if c<n-1:   movs.append(idx0+1)
            j = random.choice(movs)
            s[idx0], s[j] = s[j], s[idx0]
        return tuple(s)

# --------- Estilo / Layout ----------
PANEL_W = 260
CANVAS_W = 820
CANVAS_H = 600
BG = (245,246,250)
OUT = (33,33,33)
TILE = (30,136,229)
TILE_GOOD = (102,187,106)
TILE_TXT = (255,255,255)
BTN_BG = (230,230,230)
BTN_BG_H = (210,210,210)
TXT = (50,50,50)
ACCENT = (255,111,0)

HEURS = ["misplaced", "manhattan", "linear_conflict"]
TECHS = ["a_estrella", "greedy"]

def tile_size_for(n):
    board_w_max = CANVAS_W - PANEL_W - 60
    board_h_max = CANVAS_H - 120
    gap = 6
    ts_w = (board_w_max - gap*(n-1)) // n
    ts_h = (board_h_max - gap*(n-1)) // n
    ts = max(28, int(min(ts_w, ts_h)))
    return ts, gap

def rc_idx(r,c,n): return r*n + c

class Button:
    def __init__(self, rect, label, font, cb):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.font = font
        self.cb = cb
    def draw(self, surf):
        m = pygame.mouse.get_pos()
        hov = self.rect.collidepoint(m)
        pygame.draw.rect(surf, BTN_BG_H if hov else BTN_BG, self.rect, border_radius=8)
        pygame.draw.rect(surf, OUT, self.rect, 1, border_radius=8)
        txt = self.font.render(self.label, True, TXT)
        surf.blit(txt, txt.get_rect(center=self.rect.center))
    def handle(self, ev):
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1 and self.rect.collidepoint(ev.pos):
            self.cb()

class TextInputModal:
    def __init__(self, prompt, font, initial="3"):
        self.prompt = prompt
        self.font = font
        self.value = initial
        self.active = True
        self.ok = False
    def handle(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_RETURN:
                self.ok = True; self.active = False
            elif ev.key == pygame.K_ESCAPE:
                self.active = False
            elif ev.key == pygame.K_BACKSPACE:
                self.value = self.value[:-1]
            else:
                ch = ev.unicode
                if ch.isdigit() and len(self.value) < 2:
                    self.value += ch
    def draw(self, surf):
        overlay = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        overlay.fill((0,0,0,120))
        surf.blit(overlay, (0,0))
        box = pygame.Rect(0,0,420,160)
        box.center = (CANVAS_W//2, CANVAS_H//2)
        pygame.draw.rect(surf, (250,250,250), box, border_radius=12)
        pygame.draw.rect(surf, OUT, box, 2, border_radius=12)
        title = self.font.render(self.prompt, True, TXT)
        surf.blit(title, title.get_rect(center=(box.centerx, box.y+40)))
        val_txt = self.font.render(self.value or "", True, ACCENT)
        surf.blit(val_txt, val_txt.get_rect(center=(box.centerx, box.y+95)))
        hint = self.font.render("Enter confirmar  |  Esc cancelar", True, (90,90,90))
        surf.blit(hint, hint.get_rect(center=(box.centerx, box.y+130)))

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("N-Puzzle — Greedy / A* con pista")
        self.win = pygame.display.set_mode((CANVAS_W, CANVAS_H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22)
        self.font_s = pygame.font.SysFont("arial", 16)
        self.font_t = pygame.font.SysFont("arial", 14)

        self.n = 3
        self.goal = goal_for(self.n)
        self.state = self.goal
        self.heur = HEURS[2]     # linear_conflict
        self.tech = TECHS[0]     # a_estrella
        self.solution = []
        self.metrics = {}
        self.preset_idx = 0
        self.presets = self.make_presets()

        # entrada de tamaño
        self.modal = None

        # botones
        x0 = CANVAS_W - PANEL_W + 16
        y = 20; w, h = PANEL_W-32, 36; dy=44
        self.btn_shuffle = Button((x0,y,w,h),"Mezclar (R)", self.font_s, self.shuffle); y+=dy
        self.btn_solve   = Button((x0,y,w,h),"Resolver (S)", self.font_s, self.solve); y+=dy
        self.btn_hint    = Button((x0,y,w,h),"Pista (H)",    self.font_s, self.hint);   y+=dy
        self.btn_reset   = Button((x0,y,w,h),"Reset",        self.font_s, self.reset);  y+=dy
        self.btn_alg     = Button((x0,y,w,h),f"Alg: {self.tech}", self.font_s, self.toggle_alg); y+=dy
        self.btn_heu     = Button((x0,y,w,h),f"Heur: {self.heur}", self.font_s, self.toggle_heu); y+=dy
        self.btn_size    = Button((x0,y,w,h),f"Tamaño: {self.n}x{self.n} (N)", self.font_s, self.open_size_modal); y+=dy
        self.btn_preset  = Button((x0,y,w,h),"Preset", self.font_s, self.next_preset)

        # iniciar mezclado leve
        self.shuffle()

    # ----- “modelo”: SIEMPRE es el estado visible self.state -----
    def shuffle(self):
        pasos = 40 if self.n==3 else 18
        self.state = barajar_desde_meta_n(self.goal, self.n, pasos=pasos)
        self.solution = []; self.metrics = {}

    def reset(self):
        self.state = self.goal
        self.solution = []; self.metrics = {}

    def toggle_alg(self):
        i = TECHS.index(self.tech); self.tech = TECHS[(i+1)%len(TECHS)]
        self.btn_alg.label = f"Alg: {self.tech}"

    def toggle_heu(self):
        i = HEURS.index(self.heur); self.heur = HEURS[(i+1)%len(HEURS)]
        self.btn_heu.label = f"Heur: {self.heur}"

    def open_size_modal(self):
        self.modal = TextInputModal("Tamaño n (3–8 recomendado)", self.font, str(self.n))

    def apply_new_size(self, n_new):
        n_new = max(2, min(12, n_new))  # límite sano
        self.n = n_new
        self.goal = goal_for(self.n)
        self.presets = self.make_presets()
        self.reset()
        self.btn_size.label = f"Tamaño: {self.n}x{self.n} (N)"

    def make_presets(self):
        presets = []
        # presets desde meta (siempre solubles)
        if self.n == 3:
            steps = (10, 20, 40, 60, 80)
        elif self.n == 4:
            steps = (6, 10, 16, 22, 28)
        else:
            steps = (5, 10, 15, 20, 25)
        for pasos in steps:
            presets.append(barajar_desde_meta_n(self.goal, self.n, pasos=pasos))
        return presets

    def next_preset(self):
        if not self.presets: return
        self.preset_idx = (self.preset_idx + 1) % len(self.presets)
        self.state = self.presets[self.preset_idx]
        self.solution = []; self.metrics = {}

    def solve(self):
        ag = AgentePuzzleN(self.n)
        ag.set_estado_inicial(self.state)
        ag.set_estado_meta(self.goal)
        ag.set_heuristica(self.heur)
        ag.set_tecnica(self.tech)
        t0 = time.time()
        ag.programa()
        t1 = time.time()
        self.solution = ag.get_acciones() or []
        self.metrics = ag.get_medida_rendimiento().copy()
        self.metrics["tiempo"] = self.metrics.get("tiempo", t1 - t0)

    def hint(self):
        """Calcula la solución y aplica SOLO el primer movimiento (un paso)."""
        ag = AgentePuzzleN(self.n)
        ag.set_estado_inicial(self.state)
        ag.set_estado_meta(self.goal)
        ag.set_heuristica(self.heur)
        ag.set_tecnica(self.tech)
        ag.programa()
        plan = ag.get_acciones() or []
        if len(plan) >= 2:
            self.state = plan[1]           # avanzar 1 paso
            self.solution = []             # no animar todo
            # opcional: no tocamos self.metrics para no confundir

    # ----- Interacción -----
    def handle_mouse(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            # botones
            for b in (self.btn_shuffle, self.btn_solve, self.btn_hint, self.btn_reset,
                      self.btn_alg, self.btn_heu, self.btn_size, self.btn_preset):
                if b.rect.collidepoint(ev.pos):
                    b.cb(); return
            # clic en ficha
            bx, by, ts, gap = self.board_geom()
            x, y = ev.pos
            for r in range(self.n):
                for c in range(self.n):
                    rect = pygame.Rect(bx + c*(ts+gap), by + r*(ts+gap), ts, ts)
                    if rect.collidepoint(x, y):
                        self.try_move_tile(r, c)
                        return

    def handle_keys(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_r: self.shuffle()
            elif ev.key == pygame.K_s: self.solve()
            elif ev.key == pygame.K_h: self.hint()
            elif ev.key == pygame.K_n: self.open_size_modal()
            else:
                self.move_with_arrows(ev.key)

    def try_move_tile(self, r, c):
        idx = rc_idx(r,c,self.n)
        s = list(self.state)
        idx0 = s.index(0)
        r0, c0 = divmod(idx0, self.n)
        if (abs(r-r0) + abs(c-c0)) == 1:
            s[idx0], s[idx] = s[idx], s[idx0]
            self.state = tuple(s); self.solution=[]; self.metrics={}

    def move_with_arrows(self, key):
        s = list(self.state)
        idx0 = s.index(0); r0, c0 = divmod(idx0, self.n)
        dest = None
        if key == pygame.K_UP   and r0 < self.n-1: dest = rc_idx(r0+1, c0, self.n)
        if key == pygame.K_DOWN and r0 > 0:        dest = rc_idx(r0-1, c0, self.n)
        if key == pygame.K_LEFT and c0 < self.n-1: dest = rc_idx(r0, c0+1, self.n)
        if key == pygame.K_RIGHT and c0 > 0:       dest = rc_idx(r0, c0-1, self.n)
        if dest is not None:
            s[idx0], s[dest] = s[dest], s[idx0]
            self.state = tuple(s); self.solution=[]; self.metrics={}

    # ----- Dibujo -----
    def board_geom(self):
        ts, gap = tile_size_for(self.n)
        board_w = ts*self.n + gap*(self.n-1)
        bx = 30
        by = (CANVAS_H - board_w)//2
        return bx, by, ts, gap

    def draw_board(self):
        bx, by, ts, gap = self.board_geom()
        for r in range(self.n):
            for c in range(self.n):
                idx = rc_idx(r,c,self.n)
                val = self.state[idx]
                rect = pygame.Rect(bx + c*(ts+gap), by + r*(ts+gap), ts, ts)
                if val == 0:
                    pygame.draw.rect(self.win, (230,233,239), rect, border_radius=12)
                    pygame.draw.rect(self.win, OUT, rect, 1, border_radius=12)
                else:
                    good = (val == self.goal[idx])
                    color = TILE_GOOD if good else TILE
                    pygame.draw.rect(self.win, color, rect, border_radius=12)
                    pygame.draw.rect(self.win, OUT, rect, 1, border_radius=12)
                    t = self.font.render(str(val), True, TILE_TXT)
                    self.win.blit(t, t.get_rect(center=rect.center))

    def draw_side(self):
        x0 = CANVAS_W - PANEL_W + 16
        # título
        title = self.font.render(f"{self.n}x{self.n} N-Puzzle", True, TXT)
        self.win.blit(title, (x0, 8))
        # botones
        for b in (self.btn_shuffle, self.btn_solve, self.btn_hint, self.btn_reset,
                  self.btn_alg, self.btn_heu, self.btn_size, self.btn_preset):
            b.draw(self.win)
        # ayuda
        y = CANVAS_H - 100
        self.win.blit(self.font_s.render("R: mezclar  |  S: resolver  |  H: pista  |  N: tamaño", True, TXT), (x0, y)); y+=20
        self.win.blit(self.font_s.render("Flechas/clic: mover ficha", True, TXT), (x0, y))
        # métricas
        if self.metrics:
            y2 = 280
            self.win.blit(self.font_s.render("Métricas:", True, ACCENT), (x0, y2)); y2 += 20
            def line(k):
                nonlocal y2
                v = self.metrics.get(k, None)
                if v is None: return
                if isinstance(v, float):
                    txt = self.font_t.render(f"{k}: {v:.4f}", True, TXT)
                else:
                    txt = self.font_t.render(f"{k}: {v}", True, TXT)
                self.win.blit(txt, (x0, y2)); y2 += 18
            line("pasos"); line("costo"); line("operaciones"); line("generados"); line("tiempo")

    def animate_solution(self):
        if not self.solution or len(self.solution)<=1: return
        for st in self.solution[1:]:
            self.state = st
            self.draw()
            pygame.display.flip()
            self.clock.tick(8)
        self.solution = []

    def draw(self):
        self.win.fill(BG)
        self.draw_board()
        self.draw_side()
        if self.modal and self.modal.active:
            self.modal.draw(self.win)

    def run(self):
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit(0)

                # si modal abierto, sólo procesa modal
                if self.modal and self.modal.active:
                    self.modal.handle(ev)
                    continue

                # botones
                self.btn_shuffle.handle(ev); self.btn_solve.handle(ev); self.btn_hint.handle(ev)
                self.btn_reset.handle(ev);   self.btn_alg.handle(ev);  self.btn_heu.handle(ev)
                self.btn_size.handle(ev);    self.btn_preset.handle(ev)

                self.handle_mouse(ev)
                self.handle_keys(ev)

            # si se cerró modal, aplicar tamaño si confirmó
            if self.modal and not self.modal.active:
                if self.modal.ok:
                    try:
                        n_new = int(self.modal.value) if self.modal.value else self.n
                        self.apply_new_size(n_new)
                    except ValueError:
                        pass
                self.modal = None

            self.draw()
            pygame.display.flip()
            self.clock.tick(60)
            if self.solution:
                self.animate_solution()

if __name__ == "__main__":
    Game().run()
