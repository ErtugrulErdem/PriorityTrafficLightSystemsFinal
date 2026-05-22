"""
Merkezi yapilandirma dosyasi.
Tum sabitler (renkler, hizlar, isik sureleri vs.) burada toplanmistir
boylece tek bir yerden ayar yapilabilir.
"""

# --- Pencere / Ekran ---
SIM_AREA_WIDTH = 800           # Simulasyon alani genisligi (sol)
PANEL_WIDTH = 420              # Bilgi paneli genisligi (sag)
WIDTH = SIM_AREA_WIDTH + PANEL_WIDTH
HEIGHT = 700
FPS = 60

# --- Renk Paleti (modern, koyu tema) ---
BG_DARK       = (15, 18, 25)
PANEL_BG      = (28, 32, 44)
PANEL_BORDER  = (60, 70, 90)
ROAD_GRAY     = (55, 60, 70)
ROAD_DARK     = (40, 45, 55)
LANE_YELLOW   = (255, 200, 50)
LANE_WHITE    = (210, 215, 225)
TEXT_WHITE    = (240, 240, 245)
TEXT_DIM      = (160, 170, 185)
ACCENT_BLUE   = (80, 180, 255)
ACCENT_PURPLE = (175, 130, 255)
RED           = (235, 70, 70)
GREEN         = (80, 220, 110)
YELLOW        = (250, 220, 50)
ORANGE        = (255, 150, 50)
STOP_LINE_RED = (200, 40, 40)

# Acil durum tipleri icin ayri renkler
EMERGENCY_COLORS = {
    'POLİS':    (60, 100, 240),
    'AMBULANS': (255, 255, 255),
    'İTFAİYE':  (220, 60, 60),
}

# --- Arac Fizigi (px/frame, 60 FPS varsayimi ile) ---
# Sehir ici ortalama hiz ~50 km/h. Gorsellik icin olcekleniyor.
MAX_SPEED         = 2.6     # araclarin ulasabilecegi en yuksek hiz (px/frame)
ACCELERATION      = 0.06    # bir frame'de hiz artisi
DECELERATION      = 0.10    # frenleme (hizlanmadan biraz daha guclu, gercekci)
EMERGENCY_SPEED_MULT = 1.25 # acil durum araclari %25 daha hizli
SAFE_DISTANCE     = 55      # px, onundeki araca biraktigi guvenli mesafe
SLOW_DISTANCE     = 80      # px, bu mesafeden once yavaslamaya basla

# --- Trafik Isigi Sureleri (saniye) ---
# Standart mod (sabit, gercek hayata yakin)
STD_GREEN_DURATION  = 15.0
STD_YELLOW_DURATION = 3.0

# Akilli mod
SMART_MIN_GREEN  = 5.0    # asgari yesil suresi (cok hizli gecisleri engeller)
SMART_MAX_GREEN  = 30.0   # azami yesil suresi (acliktan koruma)
SMART_YELLOW     = 3.0

# --- Arac Uretimi ---
SPAWN_PROBABILITY     = 0.030  # her frame'de yeni arac dogma olasiligi (yon basina degil, toplam)
EMERGENCY_PROBABILITY = 0.05   # uretilen aracin acil durum aracı olma olasiligi

# --- Kavsak Geometrisi (mevcut yerlesimi koruyoruz) ---
CENTER_X = 400
CENTER_Y = 300
ROAD_HALF_WIDTH = 100
INTERSECTION_TOP    = CENTER_Y - ROAD_HALF_WIDTH    # 200
INTERSECTION_BOTTOM = CENTER_Y + ROAD_HALF_WIDTH    # 400
INTERSECTION_LEFT   = CENTER_X - ROAD_HALF_WIDTH    # 300
INTERSECTION_RIGHT  = CENTER_X + ROAD_HALF_WIDTH    # 500

# Kuyruk algilamasinin yapildigi mesafe (kavsaktan ne kadar geri)
QUEUE_DETECT_RANGE = 200

# Bekleme suresi sayilirken hizin altinda olunmasi gereken esik
WAITING_SPEED_THRESHOLD = 0.4

# --- Karsilastirma ---
COMPARISON_DURATION = 60.0     # her mod kac saniye calisacak

# Yon kisaltmalari -> tam ad
DIRECTION_NAMES = {'K': 'Kuzey', 'G': 'Guney', 'D': 'Dogu', 'B': 'Bati'}
