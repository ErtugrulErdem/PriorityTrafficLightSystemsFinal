"""
Trafik isigi kontrolcuilen.

Iki kontrolcu ayni arayuzu (update -> dict[lights]) sunar:

  StandardController : Sabit dongulu (klasik) sinyalizasyon.
                       K -> sari -> G -> sari -> D -> sari -> B -> ... seklinde
                       sabit surelerle donen turnike.

  SmartController    : brain.py'deki TrafficBrain'i kullanir.
                        - Acil durum varsa anlik oncelik.
                        - Yoksa en kalabalik yola oncelik.
                        - Asgari yesil suresi ile thrashing onlenir.
                        - Azami yesil ile aclik (starvation) engellenir.
                        - Bulanik mantik mevcut sureyi de hesaplar.
"""

import time
from brain import TrafficBrain
from config import (
    STD_GREEN_DURATION, STD_YELLOW_DURATION,
    SMART_MIN_GREEN, SMART_MAX_GREEN, SMART_YELLOW,
)


# ---------------------------------------------------------------------------
# Ortak yardimci
# ---------------------------------------------------------------------------

ROAD_ORDER = ['K', 'G', 'D', 'B']


def _build_lights(active_road, is_yellow):
    """Aktif yon ve sari bayraktan {K,G,D,B} -> renk sozlugu uretir."""
    lights = {r: 'RED' for r in ROAD_ORDER}
    lights[active_road] = 'YELLOW' if is_yellow else 'GREEN'
    return lights


# ---------------------------------------------------------------------------
# Standart (sabit-sureli) kontrolcu
# ---------------------------------------------------------------------------

class StandardController:
    """K -> G -> D -> B sirayla sabit yesil/sari surelerle donen klasik isik."""

    name = "STANDART"

    def __init__(self):
        self.idx = 0                    # ROAD_ORDER icindeki aktif yon
        self.is_yellow = False
        self.phase_start = time.time()
        self.last_log_time = 0.0

    @property
    def current_road(self):
        return ROAD_ORDER[self.idx]

    def update(self, counts, emergency_info):
        """Faz suresi dolduysa siradaki faza gec, isik durumunu dondur.

        counts ve emergency_info bu kontrolcuda kullanilmaz; arayuz uyumu icin alinir.
        """
        now = time.time()
        elapsed = now - self.phase_start

        if not self.is_yellow:
            if elapsed >= STD_GREEN_DURATION:
                self.is_yellow = True
                self.phase_start = now
        else:
            if elapsed >= STD_YELLOW_DURATION:
                self.is_yellow = False
                self.idx = (self.idx + 1) % len(ROAD_ORDER)
                self.phase_start = now
                # Konsol log (gurultu yapmasin diye sade)
                if now - self.last_log_time > 0.5:
                    print(f"[STANDART] Yesil: {self.current_road}")
                    self.last_log_time = now

        return _build_lights(self.current_road, self.is_yellow)

    def status_text(self):
        """UI panelinde gosterilecek tek-satir durum metni."""
        elapsed = time.time() - self.phase_start
        if self.is_yellow:
            kalan = max(0.0, STD_YELLOW_DURATION - elapsed)
            return f"{self.current_road} - SARI ({kalan:.1f}s)"
        kalan = max(0.0, STD_GREEN_DURATION - elapsed)
        return f"{self.current_road} - YESIL ({kalan:.1f}s)"


# ---------------------------------------------------------------------------
# Akilli (oncelik tabanli) kontrolcu
# ---------------------------------------------------------------------------

class SmartController:
    """Bulanik mantik + acil durum + kuyruk uzunluguna gore dinamik isik."""

    name = "AKILLI"

    def __init__(self):
        self.brain = TrafficBrain()
        self.current_road = 'K'
        self.is_yellow = False
        self.phase_start = time.time()
        self.next_road = self.current_road
        self.assigned_green = SMART_MIN_GREEN
        self.last_reason = "BASLANGIC"

    def update(self, counts, emergency_info):
        now = time.time()
        elapsed = now - self.phase_start

        if not self.is_yellow:
            # Brain'e oncelikli yolu sor
            priority_road = self.brain.get_priority_road(
                counts, emergency_info, self.current_road
            )

            # Acil durum varsa: minimum sure kuralini bypass et
            emergency_active = any(v is not None for v in emergency_info.values())

            should_switch = False
            sebep = ""

            if priority_road != self.current_road:
                if emergency_active and elapsed > 1.0:
                    should_switch = True
                    sebep = "ACIL DURUM"
                elif elapsed >= SMART_MIN_GREEN:
                    if counts[self.current_road] == 0:
                        should_switch = True
                        sebep = "MEVCUT YOL BOSALDI"
                    elif counts[priority_road] > counts[self.current_road]:
                        should_switch = True
                        sebep = "DAHA KALABALIK YOL"

            # Aclik koruma: cok uzun suredir yesilse, en kalabalik bekleyene gec
            if not should_switch and elapsed >= SMART_MAX_GREEN:
                # mevcut yol disindaki en kalabalik
                others = {r: counts[r] for r in counts if r != self.current_road}
                if others and max(others.values()) > 0:
                    priority_road = max(others, key=others.get)
                    should_switch = True
                    sebep = "MAX SURE DOLDU"

            if should_switch:
                self.is_yellow = True
                self.phase_start = now
                self.next_road = priority_road
                self.last_reason = sebep
                # Bilgi amacli sure hesabi (yesilin baslamasi icin)
                self.assigned_green = self.brain.calculate_time(
                    counts[priority_road], emergency_info.get(priority_road)
                )
                print(f"[AKILLI] Gecis: {self.current_road} -> {priority_road} "
                      f"({sebep}, sure {elapsed:.1f}s, hedef yesil {self.assigned_green}s)")

        else:
            # Sari fazi
            if elapsed >= SMART_YELLOW:
                self.current_road = self.next_road
                self.is_yellow = False
                self.phase_start = now

        return _build_lights(self.current_road, self.is_yellow)

    def status_text(self):
        elapsed = time.time() - self.phase_start
        if self.is_yellow:
            kalan = max(0.0, SMART_YELLOW - elapsed)
            return f"{self.current_road} - SARI ({kalan:.1f}s)"
        return (
            f"{self.current_road} - YESIL ({elapsed:.1f}s) "
            f"[hedef ~{self.assigned_green}s]"
        )
