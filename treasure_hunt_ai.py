"""
🎮 TREASURE HUNT  🎮
- IA: FACILE/MOYEN: Joueur avec schéma intelligent
- UN niveau difficile, 
- IA pour l'apprentissage 
"""

import pygame    # Moteur graphique et gestion des événements
import sys       # Gestion système
import heapq     # Priority queue pour A* (file de priorité)
import random    # Génération aléatoire (niveaux, respawn)
import time      # Gestion du temps et des combos
import math      # Calculs mathématiques (distances, animations)

# CONFIGURATION GLOBALE DU JEU
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
GRID_SIZE = 20  # Grille 20x20 cases
CELL_SIZE = 40  # Chaque case = 40 pixels
GAME_AREA_WIDTH = GRID_SIZE * CELL_SIZE   # Zone de jeu = 800px

# Palette de couleurs du jeu
COLORS = {
    'bg': (20, 24, 35), 'grid': (30, 34, 45), 'wall': (45, 52, 70),
    'treasure': (255, 215, 0), 'trap': (255, 100, 50), 'monster': (180, 50, 200),
    'agent': (50, 200, 100), 'white': (255, 255, 255), 'gold': (255, 215, 0),
    'cyan': (0, 230, 240), 'red': (255, 80, 80), 'green': (80, 255, 120),
    'purple': (180, 50, 200), 'orange': (255, 165, 0), 'blue': (100, 150, 255),
}

# ÉNUMÉRATIONS POUR TYPES DE CELLULES
class CellType:
    EMPTY, WALL, TRAP, MONSTER, TREASURE = 0, 1, 2, 3, 4

# MACHINE À ÉTATS FINIS (FSM)
class AgentState:
    IDLE, MOVING, VICTORY, GAME_OVER = "IDLE", "MOVING", "VICTORY", "GAME_OVER"

# CONFIGURATION DES 4 NIVEAUX
LEVELS = [
    {"name": "🌟 FACILE", "treasures": 8, "traps": 5, "monsters_static": 2, "monsters_mobile": 1, "time_limit": 120},
    {"name": "⚡ MOYEN", "treasures": 12, "traps": 10, "monsters_static": 3, "monsters_mobile": 2, "time_limit": 90},
    {"name": "🔥 DIFFICILE", "treasures": 18, "traps": 18, "monsters_static": 5, "monsters_mobile": 4, "time_limit": 75},
    {"name": "🤖 IA (Expert)", "treasures": 15, "traps": 12, "monsters_static": 4, "monsters_mobile": 3, "time_limit": 180},  # IA a 3 min
]

# SYSTÈME DE PARTICULES (EFFETS VISUELS)
class Particle:
    def __init__(self, x, y, color):
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(3, 8)
        self.x, self.y = x, y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 4
        self.color = color
        self.life = 1.0
        self.size = random.randint(4, 8)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.5
        self.life -= 0.02
        return self.life > 0
    
    def draw(self, screen):
        if self.life > 0:
            alpha = int(255 * self.life)
            s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
            screen.blit(s, (int(self.x - self.size), int(self.y - self.size)))

class ParticleSystem:
    def __init__(self):
        self.particles = []
    
    def add_burst(self, x, y, color, count=30):
        for _ in range(count):
            self.particles.append(Particle(x, y, color))
    
    def update(self):
        self.particles = [p for p in self.particles if p.update()]
    
    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)

# SYSTÈME AUDIO SYNTHÉTISÉ
class SimpleAudio:
    def __init__(self):
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2)
            self.enabled = True
            self.sounds = {}
            self.create_sounds()
        except:
            self.enabled = False
    
    def create_sounds(self):
        import array
        SR = 44100

    # Son 1: Collecte de trésor (3 notes ascendantes)
        samples = []
        for freq in [523, 659, 784]:
            for i in range(int(SR * 0.15)):
                t = i / SR
                wave = math.sin(2 * math.pi * freq * t) * math.exp(-5 * t)
                samples.extend([int(wave * 12000)] * 2)
        self.sounds['treasure'] = pygame.mixer.Sound(buffer=array.array('h', samples))
        
        # Son 2: Collision (fréquence descendante)
        samples = []
        for i in range(int(SR * 0.2)):
            t = i / SR
            freq = 300 - 200 * (t / 0.2)
            wave = math.sin(2 * math.pi * freq * t) * math.exp(-6 * t)
            samples.extend([int(wave * 15000)] * 2)
        self.sounds['hit'] = pygame.mixer.Sound(buffer=array.array('h', samples))

         # Son 3: Victoire (4 notes joyeuses)
        samples = []
        for freq in [523, 659, 784, 1047]:
            for i in range(int(SR * 0.12)):
                t = i / SR
                wave = math.sin(2 * math.pi * freq * t) * math.exp(-6 * t)
                samples.extend([int(wave * 14000)] * 2)
        self.sounds['victory'] = pygame.mixer.Sound(buffer=array.array('h', samples))
    
    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()
# ENNEMI MOBILE (MONSTRE ROUGE)
class Enemy:
    def __init__(self, position, grid):
        self.pos = list(position)
        self.grid = grid
        self.display_x = position[0] * CELL_SIZE + CELL_SIZE // 2
        self.display_y = position[1] * CELL_SIZE + CELL_SIZE // 2
        self.speed = 0.02  # Lent
        self.detection_range = 6
    
    def update(self, player_pos):
        # Calcule le vecteur vers le joueur
        dx = player_pos[0] - self.pos[0]
        dy = player_pos[1] - self.pos[1]
        dist = math.sqrt(dx*dx + dy*dy)
        # Si le joueur est dans le rayon de détection
        if dist <= self.detection_range and dist > 0.5:
             # Normalise le vecteur direction
            dx = (dx / dist) * self.speed
            dy = (dy / dist) * self.speed
            # Nouvelle position candidate
            new_x = self.pos[0] + dx
            new_y = self.pos[1] + dy
            gx, gy = int(new_x), int(new_y)
            # Vérifie si la case est traversable
            if (0 <= gx < GRID_SIZE and 0 <= gy < GRID_SIZE and
                self.grid[gy][gx] not in [CellType.WALL, CellType.MONSTER]):
                self.pos[0] = new_x
                self.pos[1] = new_y
        # Animation fluide (interpolation vers la position réelle)
        target_x = self.pos[0] * CELL_SIZE + CELL_SIZE // 2
        target_y = self.pos[1] * CELL_SIZE + CELL_SIZE // 2
        self.display_x += (target_x - self.display_x) * 0.25
        self.display_y += (target_y - self.display_y) * 0.25
    
    def draw(self, screen, offset_x, offset_y, shake_x, shake_y):
        x = int(self.display_x + offset_x + shake_x)
        y = int(self.display_y + offset_y + shake_y)
        pygame.draw.circle(screen, COLORS['red'], (x, y), CELL_SIZE // 3)
        pygame.draw.circle(screen, COLORS['gold'], (x - 6, y - 3), 3)
        pygame.draw.circle(screen, COLORS['gold'], (x + 6, y - 3), 3)
    
    def check_collision(self, player_pos):
        dx = self.pos[0] - player_pos[0]
        dy = self.pos[1] - player_pos[1]
        return math.sqrt(dx*dx + dy*dy) < 0.6
    
# AGENT (JOUEUR OU IA)
class Agent:
    def __init__(self, pos, grid, is_ai, level_index):
        self.pos = list(pos)
        self.grid = grid
        self.is_ai = is_ai
        self.path = []
        self.state = AgentState.IDLE
        self.score = 0
        self.treasures = 0
        self.total_treasures = 0
        self.lives = 3
        self.combo = 0
        self.last_treasure_time = 0
        self.start_time = time.time()
        self.display_x = pos[0] * CELL_SIZE + CELL_SIZE // 2
        self.display_y = pos[1] * CELL_SIZE + CELL_SIZE // 2
        self.count_treasures()
        self.frame_count = 0
        # Schéma: OUI pour FACILE/MOYEN, NON pour DIFFICILE et IA
        self.show_path = (not is_ai and level_index < 2)
    
    def count_treasures(self):
        self.total_treasures = sum(1 for row in self.grid for cell in row if cell == CellType.TREASURE)
    
    # ALGORITHME A* (A-STAR) - CŒUR DU PROJET
    def astar(self, goal, enemies_positions=None):
        """A* avec coûts progressifs - INTELLIGENT!"""
        start = tuple(self.pos)
        if start == goal:
            return []
        
        frontier = []
        heapq.heappush(frontier, (0, start))
        came_from = {start: None}
        cost_so_far = {start: 0}
        
        # Calcul coûts de danger PROGRESSIFS
        danger_costs = {}
        if enemies_positions:
            for ex, ey in enemies_positions:
                for dx in range(-6, 7):
                    for dy in range(-6, 7):
                        fx, fy = int(ex) + dx, int(ey) + dy
                        if 0 <= fx < GRID_SIZE and 0 <= fy < GRID_SIZE:
                            distance = abs(dx) + abs(dy)
                            
                            if distance == 0:
                                danger_cost = 999999
                            elif distance == 1:
                                danger_cost = 2000
                            elif distance == 2:
                                danger_cost = 1000
                            elif distance == 3:
                                danger_cost = 400
                            elif distance == 4:
                                danger_cost = 100
                            elif distance == 5:
                                danger_cost = 30
                            else:
                                danger_cost = 5
                            
                            if (fx, fy) in danger_costs:
                                danger_costs[(fx, fy)] += danger_cost
                            else:
                                danger_costs[(fx, fy)] = danger_cost
         # BOUCLE PRINCIPALE DE A*
        while frontier:
            _, current = heapq.heappop(frontier)
            
            if current == goal:
                path = []
                while current != start:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path
            
            for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                nx, ny = current[0] + dx, current[1] + dy
                neighbor = (nx, ny)
                
                if not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE):
                    continue
                
                cell = self.grid[ny][nx]
                
                if cell == CellType.WALL or cell == CellType.MONSTER:
                    continue
                
                base_cost = 10 if cell == CellType.TRAP else 1
                danger_cost = danger_costs.get(neighbor, 0)
                
                # Joueur évite plus
                if not self.is_ai:
                    danger_cost = int(danger_cost * 2)
                
                new_cost = cost_so_far[current] + base_cost + danger_cost
                
                if neighbor not in cost_so_far or new_cost < cost_so_far[neighbor]:
                    cost_so_far[neighbor] = new_cost
                    priority = new_cost + abs(nx - goal[0]) + abs(ny - goal[1])
                    heapq.heappush(frontier, (priority, neighbor))
                    came_from[neighbor] = current
        
        return []
    
    def find_nearest_treasure(self, enemies_positions=None):
        """Trouve trésor le plus proche"""
        best = None
        best_path = None
        best_cost = 999999999
        
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                if self.grid[y][x] == CellType.TREASURE:
                    path = self.astar((x, y), enemies_positions)
                    if path:
                        # Calcule le coût réel du chemin
                        path_cost = len(path)
                        if path_cost < best_cost:
                            best_cost = path_cost
                            best_path = path
                            best = (x, y)
        
        return best, best_path
    
    def recalculate_path(self, enemies_positions=None):
        """Recalcule - NE VIDE JAMAIS sans remplacer!"""
        old_path_len = len(self.path)
        _, new_path = self.find_nearest_treasure(enemies_positions)
        
        if new_path and len(new_path) > 0:
            self.path = new_path
            if not self.is_ai and abs(len(new_path) - old_path_len) > 3:
                print(f"   🔄 Schéma: {old_path_len} → {len(new_path)} cases")
        elif not self.path:
            # Si vraiment aucun chemin ET path vide, essaie sans enemies
            _, fallback = self.find_nearest_treasure(None)
            if fallback:
                self.path = fallback
                print(f"   ⚠️ Fallback: {len(fallback)} cases")
    
    def move(self, direction):
        nx = self.pos[0] + direction[0]
        ny = self.pos[1] + direction[1]
        
        if not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE):
            return False, None
        
        cell = self.grid[ny][nx]

        # Piège? Perd des points
        if cell == CellType.WALL:
            return False, None
        
        if cell == CellType.MONSTER:
            self.lives -= 1
            self.combo = 0
            for _ in range(50):
                rx, ry = random.randint(2, 5), random.randint(2, 5)
                if self.grid[ry][rx] == CellType.EMPTY:
                    self.pos = [rx, ry]
                    break
            else:
                self.pos = [1, 1]
            
            if self.lives <= 0:
                self.state = AgentState.GAME_OVER
                return True, "death"
            return True, "hit"
        
        if cell == CellType.TRAP:
            self.score = max(0, self.score - 5)
            self.combo = 0
            self.grid[ny][nx] = CellType.EMPTY
        
        elif cell == CellType.TREASURE:
            if time.time() - self.last_treasure_time < 3:
                self.combo += 1
            else:
                self.combo = 1
            
            points = 100 * self.combo
            self.score += points
            self.treasures += 1
            self.last_treasure_time = time.time()
            self.grid[ny][nx] = CellType.EMPTY
            self.path = []
            
            if self.is_ai:
                self.state = AgentState.IDLE
            return True, f"treasure_{points}"
        
        self.pos = [nx, ny]
        return True, "move"
    
    def update_ai(self, game):
        """FSM IA - OPTIMISÉE pour gagner"""
        if not self.is_ai or self.state in [AgentState.VICTORY, AgentState.GAME_OVER]:
            return
        
        if self.treasures >= self.total_treasures:
            self.state = AgentState.VICTORY
            return
        
        enemies_pos = [(e.pos[0], e.pos[1]) for e in game.enemies]
        
        if self.state == AgentState.IDLE or not self.path:
            _, path = self.find_nearest_treasure(enemies_pos)
            if path:
                self.path = path
                self.state = AgentState.MOVING
            return
        
        if self.state == AgentState.MOVING:
            self.frame_count += 1
            if self.frame_count % 3 == 0:  # Rapide!
                if self.path:
                    if len(self.path) % 4 == 0 and enemies_pos:
                        _, new_path = self.find_nearest_treasure(enemies_pos)
                        if new_path and len(new_path) < len(self.path) * 1.3:
                            self.path = new_path
                    
                    next_pos = self.path.pop(0)
                    direction = (next_pos[0] - self.pos[0], next_pos[1] - self.pos[1])
                    moved, result = self.move(direction)
                    
                    if moved and result:
                        cx = self.pos[0] * CELL_SIZE + CELL_SIZE // 2
                        cy = self.pos[1] * CELL_SIZE + CELL_SIZE // 2 + 50
                        
                        if "treasure" in result:
                            game.audio.play('treasure')
                            game.particles.add_burst(cx, cy, COLORS['gold'], 40)
                            game.shake = 10
                            self.state = AgentState.IDLE
                        elif result in ["hit", "death"]:
                            game.audio.play('hit')
                            game.particles.add_burst(cx, cy, COLORS['red'], 30)
                            game.shake = 15
                            self.state = AgentState.IDLE
                else:
                    self.state = AgentState.IDLE
    
    def update_animation(self):
        target_x = self.pos[0] * CELL_SIZE + CELL_SIZE // 2
        target_y = self.pos[1] * CELL_SIZE + CELL_SIZE // 2
        self.display_x += (target_x - self.display_x) * 0.3
        self.display_y += (target_y - self.display_y) * 0.3

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("🎮 Treasure Hunt")
        self.clock = pygame.time.Clock()
        self.font_big = pygame.font.Font(None, 80)
        self.font_med = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        
        self.state = "MENU"
        self.agent = None
        self.grid = None
        self.enemies = []
        self.particles = ParticleSystem()
        self.audio = SimpleAudio()
        self.running = True
        self.shake = 0
        self.current_level = 0
        
        print("\n🎮 TREASURE HUNT ")
        print("📍 FACILE/MOYEN: Schéma intelligent")
        print("🔥 DIFFICILE: Sans schéma, challenge!")
        print("🤖 IA: Regarde l'expert jouer!")
    
    def create_level(self, level_index, is_ai):
        cfg = LEVELS[level_index]
        self.current_level = level_index
        self.grid = [[CellType.EMPTY] * GRID_SIZE for _ in range(GRID_SIZE)]
        
        for i in range(GRID_SIZE):
            self.grid[0][i] = self.grid[GRID_SIZE-1][i] = CellType.WALL
            self.grid[i][0] = self.grid[i][GRID_SIZE-1] = CellType.WALL
        
        for _ in range(20):
            x, y = random.randint(2, GRID_SIZE-3), random.randint(2, GRID_SIZE-3)
            for i in range(random.randint(2, 5)):
                if random.choice([True, False]):
                    nx = x + i
                    if 0 < nx < GRID_SIZE-1:
                        self.grid[y][nx] = CellType.WALL
                else:
                    ny = y + i
                    if 0 < ny < GRID_SIZE-1:
                        self.grid[ny][x] = CellType.WALL
        
        count = 0
        while count < cfg['treasures']:
            x, y = random.randint(3, GRID_SIZE-4), random.randint(3, GRID_SIZE-4)
            if self.grid[y][x] == CellType.EMPTY:
                self.grid[y][x] = CellType.TREASURE
                count += 1
        
        count = 0
        while count < cfg['traps']:
            x, y = random.randint(3, GRID_SIZE-4), random.randint(3, GRID_SIZE-4)
            if self.grid[y][x] == CellType.EMPTY:
                self.grid[y][x] = CellType.TRAP
                count += 1
        
        count = 0
        while count < cfg['monsters_static']:
            x, y = random.randint(7, GRID_SIZE-4), random.randint(7, GRID_SIZE-4)
            if self.grid[y][x] == CellType.EMPTY:
                self.grid[y][x] = CellType.MONSTER
                count += 1
        
        self.enemies = []
        count = 0
        while count < cfg['monsters_mobile']:
            x, y = random.randint(10, GRID_SIZE-4), random.randint(10, GRID_SIZE-4)
            if self.grid[y][x] == CellType.EMPTY:
                self.enemies.append(Enemy((x, y), self.grid))
                count += 1
        
        print(f"   📊 {cfg['treasures']} trésors, {cfg['traps']} pièges, {cfg['monsters_static']}+{len(self.enemies)} monstres")
    
    def start_game(self, level_index, is_ai):
        self.create_level(level_index, is_ai)
        self.agent = Agent([1, 1], self.grid, is_ai, level_index)
        self.agent.level_time = LEVELS[level_index]['time_limit']
        self.particles = ParticleSystem()
        self.state = "PLAYING"
        
        # Calcul schéma initial (si applicable)
        if self.agent.show_path:
            enemies_pos = [(e.pos[0], e.pos[1]) for e in self.enemies]
            self.agent.recalculate_path(enemies_pos)
            print(f"   ✅ Schéma calculé: {len(self.agent.path)} cases")
        else:
            print(f"   ⚠️ PAS DE SCHÉMA - Tu es seul!")
        
        mode_text = "🤖 MODE IA" if is_ai else "🎮 JOUEUR"
        print(f"\n{mode_text} | {LEVELS[level_index]['name']}")
    
    def draw_gradient_bg(self):
        for y in range(WINDOW_HEIGHT):
            ratio = y / WINDOW_HEIGHT
            r, g, b = int(20 + ratio * 10), int(24 + ratio * 10), int(35 + ratio * 10)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WINDOW_WIDTH, y))
    
    def draw_menu(self):
        self.draw_gradient_bg()
        
        s = self.font_big.render("TREASURE HUNT", True, COLORS['gold'])
        self.screen.blit(s, (WINDOW_WIDTH//2 - 280, 80))
        
       
        
        buttons = [
            ("🌟 FACILE (avec schéma)", 240, 0, False),
            ("⚡ MOYEN (avec schéma)", 310, 1, False),
            ("🔥 DIFFICILE (sans schéma)", 380, 2, False),
            ("🤖 REGARDE L'IA!", 450, 3, True),
        ]
        
        mouse = pygame.mouse.get_pos()
        for text, y, idx, is_ai_btn in buttons:
            btn = pygame.Rect(WINDOW_WIDTH//2 - 270, y, 540, 55)
            hover = btn.collidepoint(mouse)
            
            color = COLORS['purple'] if is_ai_btn else (COLORS['cyan'] if hover else COLORS['grid'])
            pygame.draw.rect(self.screen, color, btn, border_radius=10)
            pygame.draw.rect(self.screen, COLORS['gold'], btn, 3, border_radius=10)
            
            s = self.font_med.render(text, True, COLORS['white'])
            self.screen.blit(s, (btn.x + 40, btn.y + 8))
            
            if hover and pygame.mouse.get_pressed()[0]:
                self.start_game(idx, is_ai_btn)
        
        # Instructions
        y = 550
        instructions = [
            "FACILE/MOYEN: Suis le schéma bleu!",
            "DIFFICILE: Pas de schéma, compte sur toi!",
            "IA: Regarde et apprends les stratégies!",
        ]
        for text in instructions:
            s = self.font_small.render(text, True, COLORS['white'])
            self.screen.blit(s, (WINDOW_WIDTH//2 - 270, y))
            y += 40
    
    def draw_game(self):
        self.draw_gradient_bg()

       # Screen shake (après collisions)
        sx = random.randint(-int(self.shake), int(self.shake))
        sy = random.randint(-int(self.shake), int(self.shake))
        if self.shake > 0:
            self.shake *= 0.9
        
        t = time.time()
        
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                px, py = x * CELL_SIZE + sx + 20, y * CELL_SIZE + sy + 50
                rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)
                cell = self.grid[y][x]
                
                if cell == CellType.WALL:
                    pygame.draw.rect(self.screen, COLORS['wall'], rect, border_radius=3)
                elif cell == CellType.TREASURE:
                    r = rect.copy()
                    r.y += int(math.sin(t * 4 + x + y) * 2)
                    pygame.draw.rect(self.screen, COLORS['treasure'], r, border_radius=5)
                elif cell == CellType.TRAP:
                    pulse = abs(math.sin(t * 6))
                    color = tuple(int(c * (0.5 + pulse * 0.5)) for c in COLORS['trap'])
                    pygame.draw.rect(self.screen, color, rect, border_radius=3)
                elif cell == CellType.MONSTER:
                    r = rect.copy()
                    r.y += int(math.sin(t * 5) * 3)
                    pygame.draw.rect(self.screen, COLORS['monster'], r, border_radius=5)
                    pygame.draw.circle(self.screen, COLORS['gold'], (r.centerx - 8, r.centery), 3)
                    pygame.draw.circle(self.screen, COLORS['gold'], (r.centerx + 8, r.centery), 3)
                else:
                    pygame.draw.rect(self.screen, COLORS['grid'], rect, border_radius=2)
                
                pygame.draw.rect(self.screen, (255, 255, 255, 20), rect, 1)
        
        # SCHÉMA BLEU - TOUJOURS VISIBLE
        if self.agent.show_path and len(self.agent.path) > 0:
            for px, py in self.agent.path:
                rect = pygame.Rect(px * CELL_SIZE + 10 + sx + 20, 
                                  py * CELL_SIZE + 10 + sy + 50,
                                  CELL_SIZE - 20, CELL_SIZE - 20)
                surf = pygame.Surface((CELL_SIZE - 20, CELL_SIZE - 20), pygame.SRCALPHA)
                pygame.draw.rect(surf, (*COLORS['blue'], 200), surf.get_rect(), border_radius=5)
                self.screen.blit(surf, rect)
        
        # Agent
        self.agent.update_animation()
        ax = int(self.agent.display_x + sx + 20)
        ay = int(self.agent.display_y + sy + 50) + int(math.sin(t * 10) * 3)
        
        pygame.draw.circle(self.screen, COLORS['agent'], (ax, ay), CELL_SIZE // 2 - 2)
        pygame.draw.circle(self.screen, COLORS['green'], (ax, ay), CELL_SIZE // 2 - 6)
        pygame.draw.circle(self.screen, COLORS['white'], (ax - 8, ay - 4), 4)
        pygame.draw.circle(self.screen, COLORS['white'], (ax + 8, ay - 4), 4)
        
        for enemy in self.enemies:
            enemy.draw(self.screen, 20, 50, sx, sy)
        
        self.particles.draw(self.screen)
        
        # HUD
        px, y = GAME_AREA_WIDTH + 40, 60
        
        mode = "🤖 MODE IA" if self.agent.is_ai else "🎮 JOUEUR"
        s = self.font_small.render(mode, True, COLORS['purple'] if self.agent.is_ai else COLORS['cyan'])
        self.screen.blit(s, (px, y))
        y += 40
        
        s = self.font_small.render(LEVELS[self.current_level]['name'], True, COLORS['white'])
        self.screen.blit(s, (px, y))
        y += 40
        
        # Affiche schéma status
        if self.agent.show_path:
            s = self.font_small.render(f"📍 SCHÉMA: {len(self.agent.path)}", True, COLORS['cyan'])
            self.screen.blit(s, (px, y))
        else:
            s = self.font_small.render("⚠️ PAS DE SCHÉMA", True, COLORS['red'])
            self.screen.blit(s, (px, y))
        y += 60
        
        s = self.font_small.render("SCORE", True, COLORS['white'])
        self.screen.blit(s, (px, y))
        s = self.font_big.render(f"{self.agent.score}", True, COLORS['gold'])
        self.screen.blit(s, (px, y + 40))
        y += 120
        
        if self.agent.combo > 1:
            s = self.font_med.render(f"COMBO x{self.agent.combo}!", True, COLORS['red'])
            self.screen.blit(s, (px, y))
            y += 60
        
        s = self.font_small.render("VIES", True, COLORS['white'])
        self.screen.blit(s, (px, y))
        for i in range(3):
            color = COLORS['red'] if i < self.agent.lives else (80, 80, 80)
            pygame.draw.circle(self.screen, color, (px + 30 + i*40, y + 50), 12)
        y += 100
        
        s = self.font_small.render("TRÉSORS", True, COLORS['white'])
        self.screen.blit(s, (px, y))
        s = self.font_big.render(f"{self.agent.treasures}/{self.agent.total_treasures}", True, COLORS['treasure'])
        self.screen.blit(s, (px, y + 40))
        y += 120
        
        if self.agent.state in [AgentState.VICTORY, AgentState.GAME_OVER]:
            if not hasattr(self.agent, 'final_time'):
                self.agent.final_time = time.time() - self.agent.start_time
            time_left = int(self.agent.final_time)
        else:
            time_left = max(0, self.agent.level_time - (time.time() - self.agent.start_time))
        
        s = self.font_small.render("TEMPS", True, COLORS['white'])
        self.screen.blit(s, (px, y))
        time_color = COLORS['red'] if time_left < 20 else COLORS['cyan']
        s = self.font_big.render(f"{int(time_left)}s", True, time_color)
        self.screen.blit(s, (px, y + 40))
    
    def draw_end(self):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 220))
        self.screen.blit(overlay, (0, 0))
        
        y = WINDOW_HEIGHT // 2 - 150
        if self.agent.state == AgentState.VICTORY:
            title, color = "🏆 VICTOIRE! 🏆", COLORS['gold']
        else:
            title, color = "💀 GAME OVER 💀", COLORS['red']
        
        s = self.font_big.render(title, True, color)
        self.screen.blit(s, (WINDOW_WIDTH//2 - 250, y))
        
        y += 150
        for stat in [f"Score: {self.agent.score}", f"Trésors: {self.agent.treasures}/{self.agent.total_treasures}"]:
            s = self.font_med.render(stat, True, COLORS['white'])
            self.screen.blit(s, (WINDOW_WIDTH//2 - 150, y))
            y += 50
        
        y += 50
        s = self.font_small.render("R = Rejouer  |  ESC = Menu", True, COLORS['cyan'])
        self.screen.blit(s, (WINDOW_WIDTH//2 - 200, y))
    
    # BOUCLE PRINCIPALE
    def run(self):
        frame_count = 0
        while self.running:

            # Gestion des événements
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                    elif event.key == pygame.K_r and self.state == "PLAYING":
                        self.start_game(self.current_level, self.agent.is_ai)

                    # Contrôles du joueur (flèches)
                    elif self.state == "PLAYING" and not self.agent.is_ai:
                        moved, result = False, None
                        if event.key == pygame.K_UP:
                            moved, result = self.agent.move((0, -1))
                        elif event.key == pygame.K_DOWN:
                            moved, result = self.agent.move((0, 1))
                        elif event.key == pygame.K_LEFT:
                            moved, result = self.agent.move((-1, 0))
                        elif event.key == pygame.K_RIGHT:
                            moved, result = self.agent.move((1, 0))
                        
                        if moved and result:
                            ax = self.agent.pos[0] * CELL_SIZE + CELL_SIZE // 2 + 20
                            ay = self.agent.pos[1] * CELL_SIZE + CELL_SIZE // 2 + 50
                            
                            if "treasure" in result:
                                self.audio.play('treasure')
                                self.particles.add_burst(ax, ay, COLORS['treasure'], 40)
                                self.shake = 10
                                # Recalcule immédiatement
                                enemies_pos = [(e.pos[0], e.pos[1]) for e in self.enemies]
                                self.agent.recalculate_path(enemies_pos)
                            elif result in ["hit", "death"]:
                                self.audio.play('hit')
                                self.particles.add_burst(ax, ay, COLORS['red'], 30)
                                self.shake = 15
                                # Recalcule immédiatement
                                enemies_pos = [(e.pos[0], e.pos[1]) for e in self.enemies]
                                self.agent.recalculate_path(enemies_pos)

             # Mise à jour du jeu
            if self.state == "PLAYING":
                enemies_pos = [(e.pos[0], e.pos[1]) for e in self.enemies]
                
                # Recalcul pour joueur
                if not self.agent.is_ai:
                    frame_count += 1
                    if frame_count % 10 == 0:
                        self.agent.recalculate_path(enemies_pos)
                
                # Met à jour les ennemis mobiles
                for enemy in self.enemies:
                    enemy.update(self.agent.pos)
                    if enemy.check_collision(self.agent.pos):
                        self.agent.lives -= 1
                        self.agent.combo = 0
                        self.agent.pos = [1, 1]
                        self.agent.recalculate_path(enemies_pos)
                        self.audio.play('hit')
                        self.particles.add_burst(
                            self.agent.pos[0] * CELL_SIZE + CELL_SIZE // 2 + 20,
                            self.agent.pos[1] * CELL_SIZE + CELL_SIZE // 2 + 50,
                            COLORS['red'], 30
                        )
                        self.shake = 15
                        if self.agent.lives <= 0:
                            self.agent.state = AgentState.GAME_OVER

                # Met à jour l'IA
                self.agent.update_ai(self)
                # Met à jour les particules
                self.particles.update()
                
                # Vérifie la victoire
                if self.agent.treasures >= self.agent.total_treasures:
                    if self.agent.state != AgentState.VICTORY:
                        self.agent.state = AgentState.VICTORY
                        self.audio.play('victory')
                        for _ in range(80):
                            x = random.randint(100, GAME_AREA_WIDTH)
                            y = random.randint(100, WINDOW_HEIGHT - 100)
                            self.particles.add_burst(x, y, COLORS['gold'], 5)
                
                 # Vérifie le game over
                elif self.agent.lives <= 0:
                    self.agent.state = AgentState.GAME_OVER
                
                # Vérifie le temps
                elif time.time() - self.agent.start_time >= self.agent.level_time:
                    if self.agent.state not in [AgentState.VICTORY, AgentState.GAME_OVER]:
                        self.agent.lives = 0
                        self.agent.state = AgentState.GAME_OVER
                        self.audio.play('hit')
            
            if self.state == "MENU":
                self.draw_menu()
            elif self.state == "PLAYING":
                self.draw_game()
                if self.agent.state in [AgentState.VICTORY, AgentState.GAME_OVER]:
                    self.draw_end()
            
            pygame.display.flip()
            self.clock.tick(60)
        
        pygame.quit()

# POINT D'ENTRÉE
if __name__ == "__main__":
    try:
        game = Game()
        game.run()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter...")