"""
Performans metrikleri toplama modulu.
"""
import time

class MetricsCollector:
    def __init__(self, label="Simulasyon"):
        self.label = label
        self.start_time = None
        
        # Eklenen metrikler:
        self.spawned_vehicles = 0
        self.spawned_emergencies = 0
        
        self.completed_vehicles = 0
        self.emergency_completed = 0
        self.total_wait_time = 0.0
        self.queue_history = []
        self.max_wait_observed = 0.0

    def ensure_started(self):
        if self.start_time is None:
            self.start_time = time.time()

    def record_spawn(self, is_emergency=False):
        """Bir arac haritada uretildiginde cagrilir."""
        self.spawned_vehicles += 1
        if is_emergency:
            self.spawned_emergencies += 1

    def record_vehicle_completed(self, wait_time, is_emergency=False):
        self.completed_vehicles += 1
        self.total_wait_time += wait_time
        if wait_time > self.max_wait_observed:
            self.max_wait_observed = wait_time
        if is_emergency:
            self.emergency_completed += 1

    def record_queue_snapshot(self, total_queue):
        self.queue_history.append(total_queue)

    @property
    def elapsed(self):
        if self.start_time is None: return 0.0
        return time.time() - self.start_time

    @property
    def avg_wait_time(self):
        if self.completed_vehicles == 0: return 0.0
        return self.total_wait_time / self.completed_vehicles

    @property
    def avg_queue_length(self):
        if not self.queue_history: return 0.0
        return sum(self.queue_history) / len(self.queue_history)

    @property
    def max_queue_length(self):
        if not self.queue_history: return 0
        return max(self.queue_history)

    @property
    def throughput_per_min(self):
        e = self.elapsed
        if e < 1: return 0.0
        return self.completed_vehicles / (e / 60.0)

    @property
    def completion_rate(self):
        if self.spawned_vehicles == 0: return 0.0
        return (self.completed_vehicles / self.spawned_vehicles) * 100

    @property
    def emergency_completion_rate(self):
        if self.spawned_emergencies == 0: return 0.0
        return (self.emergency_completed / self.spawned_emergencies) * 100

    def summary_dict(self):
        return {
            "label": self.label,
            "sure_s": round(self.elapsed, 1),
            "olusan_arac": self.spawned_vehicles,
            "tamamlanan_arac": self.completed_vehicles,
            "tamamlanma_orani": round(self.completion_rate, 1),
            "olusan_acil": self.spawned_emergencies,
            "acil_tamamlanan": self.emergency_completed,
            "acil_tamamlanma_orani": round(self.emergency_completion_rate, 1),
            "ortalama_bekleme_s": round(self.avg_wait_time, 2),
            "max_bekleme_s": round(self.max_wait_observed, 2),
            "ortalama_kuyruk": round(self.avg_queue_length, 2),
            "max_kuyruk": self.max_queue_length,
            "throughput_arac_dk": round(self.throughput_per_min, 1),
        }

    def print_summary(self):
        s = self.summary_dict()
        print(f"\n--- {s['label']} SONUCLARI ---")
        print(f"  Sure                : {s['sure_s']} s")
        print(f"  Genel Arac Durumu   : {s['olusan_arac']} arac olustu, {s['tamamlanan_arac']} arac tamamlandi (%{s['tamamlanma_orani']})")
        print(f"  Acil Arac Durumu    : {s['olusan_acil']} arac olustu, {s['acil_tamamlanan']} arac tamamlandi (%{s['acil_tamamlanma_orani']})")
        print(f"  Ortalama bekleme    : {s['ortalama_bekleme_s']} s")
        print(f"  En uzun bekleme     : {s['max_bekleme_s']} s")
        print(f"  Ortalama kuyruk     : {s['ortalama_kuyruk']} arac")
        print(f"  Max kuyruk          : {s['max_kuyruk']} arac")
        print(f"  Verim (throughput)  : {s['throughput_arac_dk']} arac/dk")