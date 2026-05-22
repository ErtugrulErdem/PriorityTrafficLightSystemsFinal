import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

class TrafficBrain:
    def __init__(self):
        # Bulanık Mantık Değişkenleri (Antecedents & Consequents)
        count = ctrl.Antecedent(np.arange(0, 51, 1), 'count')
        emergency = ctrl.Antecedent(np.arange(0, 4, 1), 'emergency')
        duration = ctrl.Consequent(np.arange(5, 61, 1), 'duration')

        # Üyelik Fonksiyonları (Fuzzy Sets)
        count['low'] = fuzz.trimf(count.universe, [0, 0, 15])
        count['medium'] = fuzz.trimf(count.universe, [10, 25, 40])
        count['high'] = fuzz.trapmf(count.universe, [30, 45, 50, 50])

        emergency['none'] = fuzz.trimf(emergency.universe, [0, 0, 1])
        emergency['police'] = fuzz.trimf(emergency.universe, [0, 1, 2])
        emergency['ambulance'] = fuzz.trimf(emergency.universe, [1, 2, 3])
        emergency['fire'] = fuzz.trimf(emergency.universe, [2, 3, 3])

        duration['short'] = fuzz.trimf(duration.universe, [5, 5, 20])
        duration['normal'] = fuzz.trimf(duration.universe, [15, 30, 45])
        duration['long'] = fuzz.trapmf(duration.universe, [40, 55, 60, 60])

        # Kurallar
        rule1 = ctrl.Rule(emergency['fire'], duration['long'])
        rule2 = ctrl.Rule(emergency['ambulance'], duration['long'])
        rule3 = ctrl.Rule(count['high'], duration['long'])
        rule4 = ctrl.Rule(count['medium'], duration['normal'])
        rule5 = ctrl.Rule(count['low'], duration['short'])

        self.traffic_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, rule5])
        self.sim = ctrl.ControlSystemSimulation(self.traffic_ctrl)

    def calculate_time(self, vehicle_count, emergency_type):
        """Fuzzy Logic ile atanan süreyi hesaplar (Artık sadece referans amaçlı)."""
        e_val = 0
        if emergency_type == 'POLİS': e_val = 1
        elif emergency_type == 'AMBULANS': e_val = 2
        elif emergency_type == 'İTFAİYE': e_val = 3
        
        self.sim.input['count'] = min(vehicle_count, 50)
        self.sim.input['emergency'] = e_val
        self.sim.compute()
        return int(self.sim.output['duration'])

    def get_priority_road(self, counts, emergency_info, current_road):
        # --- KURAL 1: ACİL DURUM (MUTLAK ÖNCELİK) ---
        for road, e_type in emergency_info.items():
            if e_type is not None:
                # Eğer halihazırda yeşil yanan yolda acil durum varsa, ışığı değiştirme geçsin
                if emergency_info.get(current_road) is not None:
                    return current_road
                # Başka yolda acil durum varsa anında o yolu öncelikli yap
                return road

        # --- KURAL 2: IŞIKTA BEKLEYEN ARAÇ SAYISI ---
        max_road = max(counts, key=counts.get)
        
        # Eğer tüm yollar boşsa mevcut yolda kal
        if counts[max_road] == 0:
            return current_road

        # Eğer başka bir yoldaki araç sayısı mevcut yoldan DAHA FAZLA ise, öncelik artık onun
        if counts[max_road] > counts[current_road]:
            return max_road

        # Sayılar eşitse veya mevcut yol daha kalabalıksa mevcut yolda kal
        return current_road