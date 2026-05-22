"""
Trafik simulasyonu (Sağdan Akan Trafik, Kaza Önleme ve Hizli Sarim Modu ile)
"""
import math
import time
import random
import pygame

from config import (
    WIDTH, HEIGHT, SIM_AREA_WIDTH, PANEL_WIDTH, FPS,
    BG_DARK, PANEL_BG, PANEL_BORDER, ROAD_GRAY, ROAD_DARK,
    LANE_YELLOW, LANE_WHITE, TEXT_WHITE, TEXT_DIM, ACCENT_BLUE, ACCENT_PURPLE,
    RED, GREEN, YELLOW, ORANGE, STOP_LINE_RED, EMERGENCY_COLORS,
    MAX_SPEED, ACCELERATION, DECELERATION, EMERGENCY_SPEED_MULT,
    SAFE_DISTANCE, SLOW_DISTANCE,
    SPAWN_PROBABILITY, EMERGENCY_PROBABILITY,
    INTERSECTION_TOP, INTERSECTION_BOTTOM, INTERSECTION_LEFT, INTERSECTION_RIGHT,
    QUEUE_DETECT_RANGE, WAITING_SPEED_THRESHOLD,
    DIRECTION_NAMES,
)

class Vehicle(pygame.sprite.Sprite):
    IMAGES = {'CARS': [], 'POLİS': None, 'AMBULANS': None, 'İTFAİYE': None}
    LIGHT_IMAGES = {'RED': None, 'YELLOW': None, 'GREEN': None}
    IMAGE_SIZE_BASE = (25, 40)

    @classmethod
    def load_images_class(cls):
        v_size, l_size = cls.IMAGE_SIZE_BASE, (24, 60)
        def fallback_v(color):
            surf = pygame.Surface(v_size, pygame.SRCALPHA)
            pygame.draw.rect(surf, color, (0, 0, *v_size), border_radius=4)
            pygame.draw.rect(surf, (0, 0, 0), (0, 0, *v_size), 1, border_radius=4)
            return surf

        def fallback_light(active_color, idx):
            surf = pygame.Surface(l_size, pygame.SRCALPHA)
            pygame.draw.rect(surf, (35, 35, 40), (0, 0, *l_size), border_radius=4)
            colors = [(80, 30, 30), (80, 80, 30), (30, 80, 30)]
            colors[idx] = active_color
            for i, c in enumerate(colors):
                pygame.draw.circle(surf, c, (12, 10 + i * 20), 8)
            return surf

        def try_load(path, size, fallback):
            try: return pygame.transform.scale(pygame.image.load(path), size)
            except: return fallback

        cls.IMAGES['CARS'] = [
            try_load("car.png", v_size, fallback_v((255, 80, 140))),
            try_load("yellowcar.png", v_size, fallback_v((255, 255, 0))),
            try_load("redcar.png", v_size, fallback_v((255, 0, 0)))
        ]
        cls.IMAGES['POLİS']     = try_load("police.png",     v_size, fallback_v(EMERGENCY_COLORS['POLİS']))
        cls.IMAGES['AMBULANS']  = try_load("ambulance.png",  v_size, fallback_v(EMERGENCY_COLORS['AMBULANS']))
        cls.IMAGES['İTFAİYE']   = try_load("fire_truck.png", v_size, fallback_v(EMERGENCY_COLORS['İTFAİYE']))

        cls.LIGHT_IMAGES['RED']    = try_load("light_red.png",    l_size, fallback_light(RED, 0))
        cls.LIGHT_IMAGES['YELLOW'] = try_load("light_yellow.png", l_size, fallback_light(YELLOW, 1))
        cls.LIGHT_IMAGES['GREEN']  = try_load("light_green.png",  l_size, fallback_light(GREEN, 2))

    def __init__(self, direction):
        super().__init__()
        self.direction = direction
        self.lane = random.choice([0, 1]) # 0 = Sağ Şerit, 1 = Sol Şerit

        # KAZA ÖNLEYİCİ KATI KURALLAR:
        # Sağ Şerit (0): Sadece Düz veya Sağa
        # Sol Şerit (1): Sadece Düz veya Sola
        routes = {
            'K': {0: ['G', 'B'], 1: ['G', 'D']},
            'G': {0: ['K', 'D'], 1: ['K', 'B']},
            'D': {0: ['B', 'K'], 1: ['B', 'G']},
            'B': {0: ['D', 'G'], 1: ['D', 'K']}
        }
        self.hedef = random.choice(routes[direction][self.lane])

        if direction == 'K':   self.movement = 'DOWN'
        elif direction == 'G': self.movement = 'UP'
        elif direction == 'D': self.movement = 'LEFT'
        elif direction == 'B': self.movement = 'RIGHT'

        self.passed_center = False
        self.emergency_type = None

        if random.random() < EMERGENCY_PROBABILITY:
            self.emergency_type = random.choice(['AMBULANS', 'POLİS', 'İTFAİYE'])

        if self.emergency_type:
            self.base_image = Vehicle.IMAGES[self.emergency_type].copy()
        else:
            self.base_image = random.choice(Vehicle.IMAGES['CARS']).copy()

        self.max_speed = MAX_SPEED * (EMERGENCY_SPEED_MULT if self.emergency_type else 1.0)
        self.current_speed = 0.0
        self.target_speed = self.max_speed
        self.total_wait_time = 0.0 
        self.spawn_time = time.time()

        self.execute_initial_rotation()
        self.fx = float(self.rect.centerx)
        self.fy = float(self.rect.centery)

    def _rotated_image(self, base_image, movement):
        if movement == 'UP':    return base_image
        if movement == 'DOWN':  return pygame.transform.rotate(base_image, 180)
        if movement == 'LEFT':  return pygame.transform.rotate(base_image, 90)
        if movement == 'RIGHT': return pygame.transform.rotate(base_image, 270)
        return base_image

    def execute_initial_rotation(self):
        base_image = self.base_image.copy()
        offset = 75 if self.lane == 0 else 25 # Sağdan akışa uygun şerit offset'i

        # SAĞDAN AKAN TRAFİK (Konumlandırmalar)
        if self.direction == 'K': 
            self.image = pygame.transform.rotate(base_image, 180)
            self.rect = self.image.get_rect(center=(400 - offset, -50)) 
        elif self.direction == 'G': 
            self.image = base_image
            self.rect = self.image.get_rect(center=(400 + offset, 650))
        elif self.direction == 'D': # Doğu'dan gelir, Sola (Batıya) ilerler
            self.image = pygame.transform.rotate(base_image, 90)
            self.rect = self.image.get_rect(center=(SIM_AREA_WIDTH + 50, 300 - offset))
        elif self.direction == 'B': # Batı'dan gelir, Sağa (Doğuya) ilerler
            self.image = pygame.transform.rotate(base_image, 270)
            self.rect = self.image.get_rect(center=(-50, 300 + offset))

    def execute_turn(self):
        if self.hedef == 'K': self.movement = 'UP'
        elif self.hedef == 'G': self.movement = 'DOWN'
        elif self.hedef == 'D': self.movement = 'RIGHT'
        elif self.hedef == 'B': self.movement = 'LEFT'

        base_image = self.base_image.copy()
        self.image = self._rotated_image(base_image, self.movement)
        old_center = (int(self.fx), int(self.fy))
        self.rect = self.image.get_rect(center=old_center)

    def _distance_to_stop_line(self):
        if self.direction == 'K': return INTERSECTION_TOP - self.rect.bottom
        if self.direction == 'G': return self.rect.top - INTERSECTION_BOTTOM
        if self.direction == 'D': return self.rect.left - INTERSECTION_RIGHT
        if self.direction == 'B': return INTERSECTION_LEFT - self.rect.right
        return 9999

    def _distance_to_vehicle_ahead(self, vehicles):
        nearest = 9999
        for other in vehicles:
            if other is self or other.direction != self.direction or other.lane != self.lane:
                continue
            if self.passed_center or other.passed_center:
                continue

            if self.movement == 'DOWN':
                if other.rect.centery > self.rect.centery and abs(other.rect.centerx - self.rect.centerx) < 20:
                    d = other.rect.top - self.rect.bottom
                    if 0 < d < nearest: nearest = d
            elif self.movement == 'UP':
                if other.rect.centery < self.rect.centery and abs(other.rect.centerx - self.rect.centerx) < 20:
                    d = self.rect.top - other.rect.bottom
                    if 0 < d < nearest: nearest = d
            elif self.movement == 'RIGHT':
                if other.rect.centerx > self.rect.centerx and abs(other.rect.centery - self.rect.centery) < 20:
                    d = other.rect.left - self.rect.right
                    if 0 < d < nearest: nearest = d
            elif self.movement == 'LEFT':
                if other.rect.centerx < self.rect.centerx and abs(other.rect.centery - self.rect.centery) < 20:
                    d = self.rect.left - other.rect.right
                    if 0 < d < nearest: nearest = d
        return nearest

    def update(self, lights, all_vehicles, dt=1.0 / 60):
        target = self.max_speed
        d_ahead = self._distance_to_vehicle_ahead(all_vehicles)
        
        if d_ahead < SAFE_DISTANCE: target = 0.0
        elif d_ahead < SLOW_DISTANCE:
            ratio = (d_ahead - SAFE_DISTANCE) / (SLOW_DISTANCE - SAFE_DISTANCE)
            target = min(target, self.max_speed * max(0.0, ratio))

        if not self.passed_center and lights.get(self.direction) in ('RED', 'YELLOW'):
            d_line = self._distance_to_stop_line()
            if d_line is not None and d_line >= 0:
                if d_line < SAFE_DISTANCE * 0.4: target = 0.0
                elif d_line < SLOW_DISTANCE:
                    ratio = (d_line - SAFE_DISTANCE * 0.4) / (SLOW_DISTANCE - SAFE_DISTANCE * 0.4)
                    target = min(target, self.max_speed * max(0.0, ratio))

        self.target_speed = target

        if self.current_speed < self.target_speed:
            self.current_speed = min(self.target_speed, self.current_speed + ACCELERATION)
        elif self.current_speed > self.target_speed:
            self.current_speed = max(self.target_speed, self.current_speed - DECELERATION)

        if not self.passed_center and self.current_speed < WAITING_SPEED_THRESHOLD:
            self.total_wait_time += dt

        # SAĞDAN AKIŞ KAVŞAK İÇİ MATEMATİKSEL DÖNÜŞ NOKTALARI
        if not self.passed_center:
            t_found = False
            cx, cy = self.fx, self.fy
            if self.direction == 'K': 
                if self.hedef == 'B' and cy >= 225: t_found = True 
                elif self.hedef == 'D' and cy >= 375: t_found = True 
            elif self.direction == 'G': 
                if self.hedef == 'D' and cy <= 375: t_found = True 
                elif self.hedef == 'B' and cy <= 225: t_found = True 
            elif self.direction == 'D': 
                if self.hedef == 'K' and cx <= 475: t_found = True 
                elif self.hedef == 'G' and cx <= 325: t_found = True 
            elif self.direction == 'B': 
                if self.hedef == 'G' and cx >= 325: t_found = True 
                elif self.hedef == 'K' and cx >= 475: t_found = True 

            if t_found:
                self.execute_turn()
                self.passed_center = True

        if not self.passed_center:
            if (self.direction == 'K' and self.fy > 320) or \
               (self.direction == 'G' and self.fy < 280) or \
               (self.direction == 'D' and self.fx < 280) or \
               (self.direction == 'B' and self.fx > 320):
                self.passed_center = True

        speed = self.current_speed
        if self.movement == 'DOWN':  self.fy += speed
        elif self.movement == 'UP':  self.fy -= speed
        elif self.movement == 'RIGHT': self.fx += speed
        elif self.movement == 'LEFT':  self.fx -= speed

        self.rect.center = (int(self.fx), int(self.fy))

        sim_w = SIM_AREA_WIDTH
        if self.fy > HEIGHT + 100 or self.fy < -100 or self.fx > sim_w + 100 or self.fx < -100:
            sim = getattr(Vehicle, '_active_sim', None)
            if sim is not None and sim.metrics is not None and self.passed_center:
                sim.metrics.record_vehicle_completed(
                    self.total_wait_time, is_emergency=self.emergency_type is not None
                )
            self.kill()

class TrafficSim:
    def __init__(self, mode_label="SIMULASYON", controller=None, metrics=None, duration=None, fast_forward=False):
        self.fast_forward = fast_forward 
        
        if not self.fast_forward:
            pygame.init()
            pygame.display.set_caption("Akilli Kavsak Sistemi")
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        else:
            pygame.init()
            self.screen = pygame.Surface((WIDTH, HEIGHT))

        self.clock = pygame.time.Clock()
        self.vehicles = pygame.sprite.Group()
        self.lights = {'K': 'RED', 'G': 'RED', 'D': 'RED', 'B': 'RED'}
        
        if hasattr(Vehicle, 'load_images_class') and not hasattr(Vehicle, '_images_loaded'):
            Vehicle.load_images_class()
            Vehicle._images_loaded = True

        self.mode_label = mode_label
        self.controller = controller
        self.metrics = metrics
        self.duration = duration
        self.user_quit = False

        self.font_xl = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_lg = pygame.font.SysFont("Arial", 20, bold=True)
        self.font_md = pygame.font.SysFont("Arial", 16)
        self.font_sm = pygame.font.SysFont("Arial", 13)

        Vehicle._active_sim = self

    def get_counts(self):
        counts = {'K': 0, 'G': 0, 'D': 0, 'B': 0}
        emergency_info = {'K': None, 'G': None, 'D': None, 'B': None}

        for v in self.vehicles:
            if v.passed_center: continue
            d = v.direction
            if d == 'K' and INTERSECTION_TOP - QUEUE_DETECT_RANGE <= v.rect.bottom <= INTERSECTION_TOP + 5:
                counts['K'] += 1
                if v.emergency_type: emergency_info['K'] = v.emergency_type
            elif d == 'G' and INTERSECTION_BOTTOM - 5 <= v.rect.top <= INTERSECTION_BOTTOM + QUEUE_DETECT_RANGE:
                counts['G'] += 1
                if v.emergency_type: emergency_info['G'] = v.emergency_type
            elif d == 'D' and INTERSECTION_RIGHT - 5 <= v.rect.left <= INTERSECTION_RIGHT + QUEUE_DETECT_RANGE:
                counts['D'] += 1
                if v.emergency_type: emergency_info['D'] = v.emergency_type
            elif d == 'B' and INTERSECTION_LEFT - QUEUE_DETECT_RANGE <= v.rect.right <= INTERSECTION_LEFT + 5:
                counts['B'] += 1
                if v.emergency_type: emergency_info['B'] = v.emergency_type

        return counts, emergency_info

    def _draw_roads(self):
        s = self.screen
        pygame.draw.rect(s, BG_DARK, (0, 0, SIM_AREA_WIDTH, HEIGHT))
        pygame.draw.rect(s, ROAD_GRAY, (INTERSECTION_LEFT, 0, 200, HEIGHT))
        pygame.draw.rect(s, ROAD_GRAY, (0, INTERSECTION_TOP, SIM_AREA_WIDTH, 200))
        pygame.draw.rect(s, ROAD_DARK, (INTERSECTION_LEFT, INTERSECTION_TOP, 200, 200))

        for (x1, y1, x2, y2) in [
            (398, 0, 398, INTERSECTION_TOP), (402, 0, 402, INTERSECTION_TOP),
            (398, INTERSECTION_BOTTOM, 398, HEIGHT), (402, INTERSECTION_BOTTOM, 402, HEIGHT),
            (0, 298, INTERSECTION_LEFT, 298), (0, 302, INTERSECTION_LEFT, 302),
            (INTERSECTION_RIGHT, 298, SIM_AREA_WIDTH, 298),
            (INTERSECTION_RIGHT, 302, SIM_AREA_WIDTH, 302),
        ]:
            pygame.draw.line(s, LANE_YELLOW, (x1, y1), (x2, y2), 2)

        for i in range(0, INTERSECTION_TOP, 30):
            pygame.draw.line(s, LANE_WHITE, (350, i), (350, i + 15), 1)
            pygame.draw.line(s, LANE_WHITE, (450, i), (450, i + 15), 1)
        for i in range(0, HEIGHT - INTERSECTION_BOTTOM, 30):
            pygame.draw.line(s, LANE_WHITE, (350, INTERSECTION_BOTTOM + i), (350, INTERSECTION_BOTTOM + i + 15), 1)
            pygame.draw.line(s, LANE_WHITE, (450, INTERSECTION_BOTTOM + i), (450, INTERSECTION_BOTTOM + i + 15), 1)
        for i in range(0, SIM_AREA_WIDTH, 30):
            if i < INTERSECTION_LEFT or i > INTERSECTION_RIGHT:
                pygame.draw.line(s, LANE_WHITE, (i, 250), (i + 15, 250), 1)
                pygame.draw.line(s, LANE_WHITE, (i, 350), (i + 15, 350), 1)

    def _draw_stop_lines(self):
        s = self.screen
        color_map = {'RED': STOP_LINE_RED, 'YELLOW': YELLOW, 'GREEN': GREEN}

        pygame.draw.rect(s, color_map[self.lights['K']], (INTERSECTION_LEFT, INTERSECTION_TOP - 4, 100, 4))
        pygame.draw.rect(s, color_map[self.lights['G']], (INTERSECTION_RIGHT - 100, INTERSECTION_BOTTOM, 100, 4))
        pygame.draw.rect(s, color_map[self.lights['D']], (INTERSECTION_RIGHT, INTERSECTION_TOP, 4, 100))
        pygame.draw.rect(s, color_map[self.lights['B']], (INTERSECTION_LEFT - 4, INTERSECTION_BOTTOM - 100, 4, 100))

    def _draw_lights(self):
        positions = {
            'K': (INTERSECTION_LEFT - 35, INTERSECTION_TOP - 60),
            'G': (INTERSECTION_RIGHT + 10, INTERSECTION_BOTTOM + 10),
            'D': (INTERSECTION_RIGHT + 10, INTERSECTION_TOP - 60),
            'B': (INTERSECTION_LEFT - 35, INTERSECTION_BOTTOM + 10),
        }
        for d, state in self.lights.items():
            img = Vehicle.LIGHT_IMAGES.get(state)
            if img: self.screen.blit(img, positions[d])

    def _draw_direction_labels(self):
        labels = {'K': (400, 12), 'G': (400, HEIGHT - 18), 'D': (SIM_AREA_WIDTH - 18, 300), 'B': (12, 300)}
        for d, pos in labels.items():
            txt = self.font_lg.render(d, True, ACCENT_BLUE)
            rect = txt.get_rect(center=pos)
            bg = rect.inflate(10, 4)
            pygame.draw.rect(self.screen, PANEL_BG, bg, border_radius=4)
            self.screen.blit(txt, rect)

    def _draw_panel(self, counts, emergency_info):
        s = self.screen
        x0 = SIM_AREA_WIDTH
        pygame.draw.rect(s, PANEL_BG, (x0, 0, PANEL_WIDTH, HEIGHT))
        pygame.draw.line(s, PANEL_BORDER, (x0, 0), (x0, HEIGHT), 2)

        pad = 16
        y = pad

        title = self.font_xl.render(self.mode_label, True, ACCENT_PURPLE)
        s.blit(title, (x0 + pad, y)); y += title.get_height() + 4

        sub = self.font_sm.render("Trafik Isigi Modu", True, TEXT_DIM)
        s.blit(sub, (x0 + pad, y)); y += sub.get_height() + 14

        elapsed = self.metrics.elapsed if self.metrics else 0.0
        time_text = f"Sure: {elapsed:.1f}s / {self.duration:.0f}s" if self.duration else f"Sure: {elapsed:.1f}s"
        ts = self.font_md.render(time_text, True, TEXT_WHITE)
        s.blit(ts, (x0 + pad, y)); y += ts.get_height() + 6

        if self.duration:
            bar_w = PANEL_WIDTH - 2 * pad
            ratio = min(1.0, elapsed / self.duration)
            pygame.draw.rect(s, (50, 55, 70), (x0 + pad, y, bar_w, 8), border_radius=4)
            pygame.draw.rect(s, ACCENT_BLUE, (x0 + pad, y, int(bar_w * ratio), 8), border_radius=4)
            y += 14

        y += 8
        pygame.draw.line(s, PANEL_BORDER, (x0 + pad, y), (x0 + PANEL_WIDTH - pad, y), 1); y += 12

        if self.controller is not None:
            st = self.controller.status_text()
            label = self.font_sm.render("AKTIF FAZ", True, TEXT_DIM)
            s.blit(label, (x0 + pad, y)); y += label.get_height() + 2
            stxt = self.font_md.render(st, True, GREEN if 'YESIL' in st else (YELLOW if 'SARI' in st else TEXT_WHITE))
            s.blit(stxt, (x0 + pad, y)); y += stxt.get_height() + 12

        label = self.font_sm.render("KUYRUK (bekleyen arac)", True, TEXT_DIM)
        s.blit(label, (x0 + pad, y)); y += label.get_height() + 6

        max_count = max(1, max(counts.values())) if counts else 1
        for d in ['K', 'G', 'D', 'B']:
            cnt = counts[d]
            row_h = 22
            d_label = f"{d}  {DIRECTION_NAMES[d]}"
            txt = self.font_sm.render(d_label, True, TEXT_WHITE)
            s.blit(txt, (x0 + pad, y + 4))

            bar_x = x0 + pad + 90
            bar_w_total = PANEL_WIDTH - pad - 90 - pad - 30
            bar_h = 14
            pygame.draw.rect(s, (45, 50, 65), (bar_x, y + 4, bar_w_total, bar_h), border_radius=3)
            ratio = min(1.0, cnt / max(8, max_count))
            color = RED if cnt >= 7 else (ORANGE if cnt >= 4 else GREEN)
            if emergency_info[d]: color = ACCENT_BLUE
            pygame.draw.rect(s, color, (bar_x, y + 4, int(bar_w_total * ratio), bar_h), border_radius=3)

            ctxt = self.font_sm.render(str(cnt), True, TEXT_WHITE)
            s.blit(ctxt, (bar_x + bar_w_total + 8, y + 4))

            if emergency_info[d]:
                e_text = self.font_sm.render(f"! {emergency_info[d]}", True, EMERGENCY_COLORS.get(emergency_info[d], ACCENT_BLUE))
                s.blit(e_text, (x0 + pad, y + row_h - 2))
                y += 12
            y += row_h

        y += 6
        pygame.draw.line(s, PANEL_BORDER, (x0 + pad, y), (x0 + PANEL_WIDTH - pad, y), 1); y += 12

        if self.metrics:
            m = self.metrics
            label = self.font_sm.render("CANLI METRIKLER", True, TEXT_DIM)
            s.blit(label, (x0 + pad, y)); y += label.get_height() + 4

            # hasattr kontrolü ile metrikler.py henüz tam güncellenmediyse çökmesini engelledik
            sp_veh = getattr(m, 'spawned_vehicles', m.completed_vehicles)
            sp_emg = getattr(m, 'spawned_emergencies', m.emergency_completed)
            c_rate = getattr(m, 'completion_rate', 100.0)
            e_rate = getattr(m, 'emergency_completion_rate', 100.0)

            metric_rows = [
                ("Oluşan / Biten", f"{sp_veh} oluştu, {m.completed_vehicles} tamamlandı"),
                ("Tamamlanma Oranı", f"%{c_rate:.1f}"),
                ("Acil Durum (Olş/Bit)", f"{sp_emg} oluştu, {m.emergency_completed} tamamlandı"),
                ("Acil Tamamlanma", f"%{e_rate:.1f}"),
                ("Ortalama bekleme", f"{m.avg_wait_time:.1f} s"),
                ("Max bekleme", f"{m.max_wait_observed:.1f} s"),
            ]
            for lab, val in metric_rows:
                lt = self.font_md.render(lab, True, TEXT_DIM)
                vt = self.font_md.render(val, True, TEXT_WHITE)
                s.blit(lt, (x0 + pad, y))
                s.blit(vt, (x0 + PANEL_WIDTH - pad - vt.get_width(), y))
                y += lt.get_height() + 4

    def step(self):
        if self.metrics is not None:
            self.metrics.ensure_started()

        if not self.fast_forward:
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    self.user_quit = True
                    return False

        if random.random() < SPAWN_PROBABILITY:
            yeni = Vehicle(random.choice(['K', 'G', 'D', 'B']))
            cakisma = any(v.rect.colliderect(yeni.rect) for v in self.vehicles)
            if not cakisma:
                self.vehicles.add(yeni)
                if self.metrics and hasattr(self.metrics, 'record_spawn'):
                    self.metrics.record_spawn(yeni.emergency_type is not None)

        all_list = list(self.vehicles)
        for v in all_list: 
            v.update(self.lights, all_list)

        counts, emergency_info = self.get_counts()
        if self.metrics is not None:
            self.metrics.record_queue_snapshot(sum(counts.values()))

        if not self.fast_forward:
            self._draw_roads()
            self._draw_stop_lines()
            self._draw_direction_labels()
            self.vehicles.draw(self.screen)
            self._draw_lights()
            self._draw_panel(counts, emergency_info)
            pygame.display.flip()
            self.clock.tick(FPS)

        if self.duration is not None and self.metrics is not None and self.metrics.elapsed >= self.duration:
            return False
        return True

    def close(self):
        if self.metrics is not None:
            for v in list(self.vehicles):
                if v.total_wait_time > 0 and v.total_wait_time > self.metrics.max_wait_observed:
                    self.metrics.max_wait_observed = v.total_wait_time