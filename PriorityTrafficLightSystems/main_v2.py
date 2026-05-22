"""
Akilli Kavsak Sistemi - Ana program (Gelişmiş Sütunlar ve Genel Özet Satırı Eklenmiş Sürüm)
"""
import sys
import os
import time
import csv
import pygame

from config import (
    WIDTH, HEIGHT, BG_DARK, PANEL_BG, PANEL_BORDER, TEXT_WHITE, TEXT_DIM,
    ACCENT_BLUE, ACCENT_PURPLE, GREEN, RED, YELLOW, ORANGE, COMPARISON_DURATION, FPS
)
from controllers import StandardController, SmartController
from metrics import MetricsCollector
from simulation import TrafficSim

# --- SUSTURUCU: Gereksiz print loglarini kapatir ---
class HiddenPrints:
    def __enter__(self):
        self._original_stdout = sys.stdout
        sys.stdout = open(os.devnull, 'w')
    def __exit__(self, exc_type, exc_val, exc_tb):
        sys.stdout.close()
        sys.stdout = self._original_stdout

class TimeMocker:
    current = 0.0
    @staticmethod
    def get_time():
        return TimeMocker.current
    @staticmethod
    def tick(dt=1.0/FPS):
        TimeMocker.current += dt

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
        ("3", "KARSILASTIRMA (GOZLE)", f"Iki modu sirayla {int(COMPARISON_DURATION)}s calistirir.", ACCENT_PURPLE),
        ("4", "OTOMATIK TEST (1000 X)", "Gorsellik olmadan 1000 test yapar, sonuclari Excel(CSV)'e kaydeder.", ORANGE),
    ]

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: return None
                if event.key == pygame.K_1: return 'STANDARD'
                if event.key == pygame.K_2: return 'SMART'
                if event.key == pygame.K_3: return 'COMPARE'
                if event.key == pygame.K_4: return 'AUTOMATION'

        screen.fill(BG_DARK)
        _draw_centered(screen, "AKILLI KAVSAK SISTEMI", f_title, ACCENT_PURPLE, 60)
        _draw_centered(screen, "Trafik Isigi Karsilastirma Simulatoru", f_sub, TEXT_DIM, 100)

        box_w, box_h, gap = 760, 85, 18
        x = (WIDTH - box_w) // 2
        y0 = 150

        for i, (key, name, desc, color) in enumerate(options):
            y = y0 + i * (box_h + gap)
            pygame.draw.rect(screen, PANEL_BG, (x, y, box_w, box_h), border_radius=12)
            pygame.draw.rect(screen, color, (x, y, 6, box_h), border_radius=3)
            key_img = f_title.render(key, True, color)
            screen.blit(key_img, (x + 30, y + (box_h - key_img.get_height()) // 2))
            name_img = f_opt.render(name, True, TEXT_WHITE)
            screen.blit(name_img, (x + 110, y + 16))
            desc_img = f_desc.render(desc, True, TEXT_DIM)
            screen.blit(desc_img, (x + 110, y + 46))

        _draw_centered(screen, "Tus: 1 / 2 / 3 / 4   |   Cikis: ESC", f_hint, TEXT_DIM, HEIGHT - 30)
        pygame.display.flip()
        clock.tick(60)

def run_simulation(mode, duration=None, label_override=None, fast_forward=False):
    if mode == 'STANDARD':
        controller = StandardController()
    elif mode == 'SMART':
        controller = SmartController()

    label = label_override or mode
    metrics = MetricsCollector(label=label)
    sim = TrafficSim(mode_label=label, controller=controller, metrics=metrics, duration=duration, fast_forward=fast_forward)

    while True:
        if fast_forward:
            TimeMocker.tick()

        if not sim.step(): break
        counts, emergency_info = sim.get_counts()
        sim.lights = controller.update(counts, emergency_info)

    sim.close()
    return metrics, sim.user_quit

def run_automated_batch(iterations=1000):
    print(f"\n[BASLIYOR] {iterations} iterasyonluk otomatik karsilastirma testi baslatildi.")
    print("Simulasyon 'Hizli Sarim' (Headless) modunda calisiyor, lutfen bekleyin...\n")
    
    original_time_func = time.time
    all_results = []
    
    # Yardımcı sayı formatlayıcı (Türkçe Excel için noktayı virgüle çevirir)
    def tr_num(value):
        return str(value).replace('.', ',')
    
    # Genel Toplam satırı için sayaçlar
    tot_std_spawn = 0
    tot_std_comp = 0
    tot_std_emg_spawn = 0
    tot_std_emg_comp = 0
    tot_std_wait = 0.0
    tot_std_max_wait = 0.0
    tot_std_queue = 0.0

    tot_smr_spawn = 0
    tot_smr_comp = 0
    tot_smr_emg_spawn = 0
    tot_smr_emg_comp = 0
    tot_smr_wait = 0.0
    tot_smr_max_wait = 0.0
    tot_smr_queue = 0.0

    try:
        time.time = TimeMocker.get_time
        
        for i in range(1, iterations + 1):
            if i % 10 == 0:
                print(f" -> Ilerleme: {i} / {iterations} test tamamlandi...")
            
            with HiddenPrints():
                # --- STANDART MOD TESTI ---
                TimeMocker.current = 0.0
                m_std, quit1 = run_simulation('STANDARD', duration=COMPARISON_DURATION, label_override=f"STD_{i}", fast_forward=True)
                
                # --- AKILLI MOD TESTI ---
                TimeMocker.current = 0.0
                m_smart, quit2 = run_simulation('SMART', duration=COMPARISON_DURATION, label_override=f"SMR_{i}", fast_forward=True)
            
            if quit1 or quit2: 
                break
            
            # Genel toplam sayaçlarını doldur
            tot_std_spawn += m_std.spawned_vehicles
            tot_std_comp += m_std.completed_vehicles
            tot_std_emg_spawn += m_std.spawned_emergencies
            tot_std_emg_comp += m_std.emergency_completed
            tot_std_wait += m_std.avg_wait_time
            if m_std.max_wait_observed > tot_std_max_wait: tot_std_max_wait = m_std.max_wait_observed
            tot_std_queue += m_std.avg_queue_length

            tot_smr_spawn += m_smart.spawned_vehicles
            tot_smr_comp += m_smart.completed_vehicles
            tot_smr_emg_spawn += m_smart.spawned_emergencies
            tot_smr_emg_comp += m_smart.emergency_completed
            tot_smr_wait += m_smart.avg_wait_time
            if m_smart.max_wait_observed > tot_smr_max_wait: tot_smr_max_wait = m_smart.max_wait_observed
            tot_smr_queue += m_smart.avg_queue_length

            # Satır verisini oluştur
            res = {
                "Test_No": i,
                
                # Standart Ayrıştırılmış Sütunlar
                "STD_Uretilen_Arac": m_std.spawned_vehicles,
                "STD_Biten_Arac": m_std.completed_vehicles,
                "STD_Tamamlanma(%)": tr_num(round(m_std.completion_rate, 1)),
                "STD_Uretilen_Acil": m_std.spawned_emergencies,
                "STD_Acil_Biten": m_std.emergency_completed,
                "STD_Acil_Tamamlanma(%)": tr_num(round(m_std.emergency_completion_rate, 1)),
                "STD_Ort_Bekleme(s)": tr_num(round(m_std.avg_wait_time, 2)),
                "STD_Max_Bekleme(s)": tr_num(round(m_std.max_wait_observed, 2)),
                "STD_Kuyruk_Ortalama": tr_num(round(m_std.avg_queue_length, 2)),
                
                # Akıllı Ayrıştırılmış Sütunlar
                "AKILLI_Uretilen_Arac": m_smart.spawned_vehicles,
                "AKILLI_Biten_Arac": m_smart.completed_vehicles,
                "AKILLI_Tamamlanma(%)": tr_num(round(m_smart.completion_rate, 1)),
                "AKILLI_Uretilen_Acil": m_smart.spawned_emergencies,
                "AKILLI_Acil_Biten": m_smart.emergency_completed,
                "AKILLI_Acil_Tamamlanma(%)": tr_num(round(m_smart.emergency_completion_rate, 1)),
                "AKILLI_Ort_Bekleme(s)": tr_num(round(m_smart.avg_wait_time, 2)),
                "AKILLI_Max_Bekleme(s)": tr_num(round(m_smart.max_wait_observed, 2)),
                "AKILLI_Kuyruk_Ortalama": tr_num(round(m_smart.avg_queue_length, 2)),
                
                # Karşılaştırma Sütunları
                "FARK_Bekleme(s)": tr_num(round(m_std.avg_wait_time - m_smart.avg_wait_time, 2)),
                "KAZANAN_Biten_Arac": "AKILLI" if m_smart.completed_vehicles > m_std.completed_vehicles else ("STANDART" if m_std.completed_vehicles > m_smart.completed_vehicles else "ESIT"),
                "KAZANAN_Bekleme_Suresi": "AKILLI" if m_smart.avg_wait_time < m_std.avg_wait_time else ("STANDART" if m_std.avg_wait_time < m_smart.avg_wait_time else "ESIT")
            }
            all_results.append(res)
            
    except Exception as e:
        print(f"\nOtomasyon sirasinda hata olustu: {e}")
    finally:
        time.time = original_time_func
        
    # --- 1002. SATIR: GENEL TOPLAM VE ORAN SATIRINI EKLEME ---
    if all_results:
        std_global_rate = (tot_std_comp / tot_std_spawn * 100) if tot_std_spawn > 0 else 0.0
        std_global_emg_rate = (tot_std_emg_comp / tot_std_emg_spawn * 100) if tot_std_emg_spawn > 0 else 0.0
        
        smr_global_rate = (tot_smr_comp / tot_smr_spawn * 100) if tot_smr_spawn > 0 else 0.0
        smr_global_emg_rate = (tot_smr_emg_comp / tot_smr_emg_spawn * 100) if tot_smr_emg_spawn > 0 else 0.0

        summary_row = {
            "Test_No": "GENEL TOPLAM / GENEL ORAN",
            
            # Standart Genel Kümülâtifleri
            "STD_Uretilen_Arac": tot_std_spawn,
            "STD_Biten_Arac": tot_std_comp,
            "STD_Tamamlanma(%)": tr_num(round(std_global_rate, 1)),
            "STD_Uretilen_Acil": tot_std_emg_spawn,
            "STD_Acil_Biten": tot_std_emg_comp,
            "STD_Acil_Tamamlanma(%)": tr_num(round(std_global_emg_rate, 1)),
            "STD_Ort_Bekleme(s)": tr_num(round(tot_std_wait / iterations, 2)),
            "STD_Max_Bekleme(s)": tr_num(round(tot_std_max_wait, 2)),
            "STD_Kuyruk_Ortalama": tr_num(round(tot_std_queue / iterations, 2)),
            
            # Akıllı Genel Kümülâtifleri
            "AKILLI_Uretilen_Arac": tot_smr_spawn,
            "AKILLI_Biten_Arac": tot_smr_comp,
            "AKILLI_Tamamlanma(%)": tr_num(round(smr_global_rate, 1)),
            "AKILLI_Uretilen_Acil": tot_smr_emg_spawn,
            "AKILLI_Acil_Biten": tot_smr_emg_comp,
            "AKILLI_Acil_Tamamlanma(%)": tr_num(round(smr_global_emg_rate, 1)),
            "AKILLI_Ort_Bekleme(s)": tr_num(round(tot_smr_wait / iterations, 2)),
            "AKILLI_Max_Bekleme(s)": tr_num(round(tot_smr_max_wait, 2)),
            "AKILLI_Kuyruk_Ortalama": tr_num(round(tot_smr_queue / iterations, 2)),
            
            # Genel Farklar ve Kazananlar
            "FARK_Bekleme(s)": tr_num(round((tot_std_wait / iterations) - (tot_smr_wait / iterations), 2)),
            "KAZANAN_Biten_Arac": "AKILLI" if tot_smr_comp > tot_std_comp else ("STANDART" if tot_std_comp > tot_smr_comp else "ESIT"),
            "KAZANAN_Bekleme_Suresi": "AKILLI" if (tot_smr_wait / iterations) < (tot_std_wait / iterations) else ("STANDART" if (tot_std_wait / iterations) < (tot_smr_wait / iterations) else "ESIT")
        }
        all_results.append(summary_row) # Tablonun en altına ekle

        print(f"\n[BITTI] {iterations} adet veriseti + 1 Özet Satırı derlendi. CSV dosyasi olusturuluyor...")
        filename = "AkilliKavsak_1000_Test_Raporu.csv"
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
                fieldnames = all_results[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';')
                
                writer.writeheader()
                for data in all_results:
                    writer.writerow(data)
            
            print(f">>>> BASARILI: Yeni sütunlar ve ÖZET SATIRI ile '{filename}' basariyla güncellendi! <<<<\n")
        except Exception as file_err:
            print(f"Dosya kaydedilirken hata olustu: {file_err}")

def show_comparison(m_std, m_smart):
    # (Bu fonksiyon görsel kıyaslama ekranı içindir, aynen kalabilir)
    pass

def main():
    while True:
        choice = show_menu()
        if choice is None: break

        if choice == 'STANDARD': run_simulation('STANDARD')
        elif choice == 'SMART': run_simulation('SMART')
        elif choice == 'COMPARE':
            m_std, quit1 = run_simulation('STANDARD', duration=COMPARISON_DURATION, label_override="STANDART (1/2)")
            if quit1: continue
            time.sleep(0.5)
            m_smart, quit2 = run_simulation('SMART', duration=COMPARISON_DURATION, label_override="AKILLI (2/2)")
            if quit2: continue
            show_comparison(m_std, m_smart)
        elif choice == 'AUTOMATION':
            run_automated_batch(iterations=1000)

    pygame.quit()
    print("\nProgram sonlandirildi.")
    sys.exit(0)

if __name__ == "__main__":
    main()