"""
Akilli Kavsak Sistemi - Ana program (Orijinal 3 Secenekli Gorsel Surum)
"""
import sys
import time
import pygame

from config import (
    WIDTH, HEIGHT, BG_DARK, PANEL_BG, PANEL_BORDER, TEXT_WHITE, TEXT_DIM,
    ACCENT_BLUE, ACCENT_PURPLE, GREEN, RED, YELLOW, COMPARISON_DURATION
)
from controllers import StandardController, SmartController
from metrics import MetricsCollector
from simulation import TrafficSim

def _ensure_pygame():
    if not pygame.get_init(): pygame.init()
    return pygame.display.set_mode((WIDTH, HEIGHT))

def _font(size, bold=False):
    return pygame.font.SysFont("Arial", size, bold=bold)

def _draw_centered(surf, text, font, color, y):
    img = font.render(text, True, color)
    rect = img.get_rect(center=(WIDTH // 2, y))
    surf.blit(img, rect)

def show_menu():
    screen = _ensure_pygame()
    pygame.display.set_caption("Akilli Kavsak Sistemi - Menu")
    clock = pygame.time.Clock()

    f_title = _font(40, bold=True)
    f_sub = _font(18)
    f_opt = _font(22, bold=True)
    f_desc = _font(15)
    f_hint = _font(14)

    options = [
        ("1", "STANDART MOD", "Sabit-sureli trafik isigi (klasik sinyalizasyon).", GREEN),
        ("2", "AKILLI MOD", "Bulanik mantik + acil durum onceligi + dinamik kuyruk yonetimi.", ACCENT_BLUE),
        ("3", "KARSILASTIRMA", f"Iki modu sirayla {int(COMPARISON_DURATION)}s calistirir ve sonuclari kiyaslar.", ACCENT_PURPLE),
    ]

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: return None
                if event.key == pygame.K_1: return 'STANDARD'
                if event.key == pygame.K_2: return 'SMART'
                if event.key == pygame.K_3: return 'COMPARE'

        screen.fill(BG_DARK)
        _draw_centered(screen, "AKILLI KAVSAK SISTEMI", f_title, ACCENT_PURPLE, 80)
        _draw_centered(screen, "Trafik Isigi Karsilastirma Simulatoru", f_sub, TEXT_DIM, 120)

        box_w, box_h, gap = 700, 90, 20
        x = (WIDTH - box_w) // 2
        y0 = 200

        for i, (key, name, desc, color) in enumerate(options):
            y = y0 + i * (box_h + gap)
            pygame.draw.rect(screen, PANEL_BG, (x, y, box_w, box_h), border_radius=12)
            pygame.draw.rect(screen, color, (x, y, 6, box_h), border_radius=3)
            
            key_img = f_title.render(key, True, color)
            screen.blit(key_img, (x + 30, y + (box_h - key_img.get_height()) // 2))
            
            name_img = f_opt.render(name, True, TEXT_WHITE)
            screen.blit(name_img, (x + 100, y + 20))
            
            desc_img = f_desc.render(desc, True, TEXT_DIM)
            screen.blit(desc_img, (x + 100, y + 50))

        _draw_centered(screen, "Tus: 1 / 2 / 3   |   Cikis: ESC", f_hint, TEXT_DIM, HEIGHT - 40)
        pygame.display.flip()
        clock.tick(60)

def run_simulation(mode, duration=None, label_override=None):
    if mode == 'STANDARD':
        controller = StandardController()
    elif mode == 'SMART':
        controller = SmartController()

    label = label_override or mode
    metrics = MetricsCollector(label=label)
    sim = TrafficSim(mode_label=label, controller=controller, metrics=metrics, duration=duration)

    print(f"\n--- {label} MODU BASLATILDI ---")
    if duration: print(f"Sure: {duration:.0f}s | ESC ile erken cikis yapabilirsiniz")

    while True:
        if not sim.step(): break
        counts, emergency_info = sim.get_counts()
        sim.lights = controller.update(counts, emergency_info)

    sim.close()
    
    if sim.user_quit: print(f"[{label}] Kullanici tarafindan sonlandirildi.")
    else: print(f"[{label}] Sure doldu, simulasyon tamamlandi.")
    
    metrics.print_summary()
    return metrics, sim.user_quit

def show_comparison(m_std, m_smart):
    screen = _ensure_pygame()
    pygame.display.set_caption("Sonuclar - Karsilastirma")
    clock = pygame.time.Clock()

    f_title = _font(34, bold=True)
    f_h = _font(22, bold=True)
    f_lab = _font(15)
    f_val = _font(18, bold=True)
    f_hint = _font(14)

    rows = [
        ("Arac (Biten / Olusan)", f"{m_std.completed_vehicles} / {m_std.spawned_vehicles}", f"{m_smart.completed_vehicles} / {m_smart.spawned_vehicles}", 'none'),
        ("Genel Tamamlanma Orani", f"%{m_std.completion_rate:.1f}", f"%{m_smart.completion_rate:.1f}", 'high_str'),
        ("Acil Arac (Biten / Olusan)", f"{m_std.emergency_completed} / {m_std.spawned_emergencies}", f"{m_smart.emergency_completed} / {m_smart.spawned_emergencies}", 'none'),
        ("Acil Tamamlanma Orani", f"%{m_std.emergency_completion_rate:.1f}", f"%{m_smart.emergency_completion_rate:.1f}", 'high_str'),
        ("Ortalama bekleme (s)", round(m_std.avg_wait_time, 2),  round(m_smart.avg_wait_time, 2),  'low'),
        ("Max bekleme (s)",      round(m_std.max_wait_observed, 1), round(m_smart.max_wait_observed, 1), 'low'),
        ("Ortalama kuyruk",      round(m_std.avg_queue_length, 2), round(m_smart.avg_queue_length, 2), 'low'),
        ("Throughput (arac/dk)", round(m_std.throughput_per_min, 1), round(m_smart.throughput_per_min, 1), 'high'),
    ]

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN): return

        screen.fill(BG_DARK)
        _draw_centered(screen, "KARSILASTIRMA SONUCLARI", f_title, ACCENT_PURPLE, 50)

        col_w = 460
        x_std = (WIDTH // 2 - col_w) // 2 + 20
        x_sma = WIDTH // 2 + (WIDTH // 2 - col_w) // 2 - 20
        y0 = 110

        for col_x, header, color in [(x_std, "STANDART", GREEN), (x_sma, "AKILLI", ACCENT_BLUE)]:
            pygame.draw.rect(screen, PANEL_BG, (col_x, y0, col_w, 470), border_radius=10)
            pygame.draw.rect(screen, color, (col_x, y0, col_w, 6), border_radius=3)
            h_img = f_h.render(header, True, color)
            screen.blit(h_img, (col_x + 20, y0 + 16))

        ry = y0 + 60
        row_h = 50
        for lab, sv, mv, better in rows:
            lab_img = f_lab.render(lab, True, TEXT_DIM)
            screen.blit(lab_img, (x_std + 20, ry))
            screen.blit(lab_img, (x_sma + 20, ry))

            sv_num = float(str(sv).replace('%', '')) if '%' in str(sv) else sv
            mv_num = float(str(mv).replace('%', '')) if '%' in str(mv) else mv
            
            if sv_num == mv_num or better == 'none':
                std_color = TEXT_WHITE; smart_color = TEXT_WHITE
            elif (better in ['low', 'low_str'] and mv_num < sv_num) or (better in ['high', 'high_str'] and mv_num > sv_num):
                std_color = TEXT_DIM; smart_color = GREEN
            else:
                std_color = GREEN; smart_color = TEXT_DIM

            sv_img = f_val.render(str(sv), True, std_color)
            mv_img = f_val.render(str(mv), True, smart_color)
            screen.blit(sv_img, (x_std + col_w - sv_img.get_width() - 20, ry - 2))
            screen.blit(mv_img, (x_sma + col_w - mv_img.get_width() - 20, ry - 2))
            ry += row_h

        _draw_centered(screen, "ESC veya ENTER: kapat", f_hint, TEXT_DIM, HEIGHT - 25)
        pygame.display.flip()
        clock.tick(60)

def main():
    while True:
        choice = show_menu()
        if choice is None: break

        if choice == 'STANDARD': 
            run_simulation('STANDARD')
        elif choice == 'SMART': 
            run_simulation('SMART')
        elif choice == 'COMPARE':
            m_std, quit1 = run_simulation('STANDARD', duration=COMPARISON_DURATION, label_override="STANDART (1/2)")
            if quit1: continue
            time.sleep(0.5)
            m_smart, quit2 = run_simulation('SMART', duration=COMPARISON_DURATION, label_override="AKILLI (2/2)")
            if quit2: continue
            show_comparison(m_std, m_smart)

    pygame.quit()
    print("\nProgram sonlandirildi.")
    sys.exit(0)

if __name__ == "__main__":
    main()