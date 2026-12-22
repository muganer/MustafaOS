import flet as ft
from datetime import datetime
import json
import math
import os
import random
import threading
import urllib.request

# --- UYGULAMA, GÜVENLİK VE GÜNCELLEME BİLGİLERİ ---
APP_VERSION = "1.1.0"
APP_PIN = "1234"  # <--- BURAYI KENDİ 4 HANELİ PIN KODUNLA DEĞİŞTİR
VERSION_URL = "https://raw.githubusercontent.com/muganer/MustafaOS/main/version.json"

# Yerel JSON veri dosyaları
KLASOR = os.path.dirname(os.path.abspath(__file__))
GOREV_DOSYASI = os.path.join(KLASOR, "gorevler.json")
AKTARIM_BAYRAGI = os.path.join(KLASOR, "gorevler_aktarildi.flag")
TEMA_DOSYASI = os.path.join(KLASOR, "tema.json")
KILIT_DOSYASI = os.path.join(KLASOR, "kilit.json")
YAKIT_DOSYASI = os.path.join(KLASOR, "yakit.json")
NOT_DOSYASI = os.path.join(KLASOR, "notlar.json")
AIDAT_DOSYASI = os.path.join(KLASOR, "aidat.json")
SKOR2048_DOSYASI = os.path.join(KLASOR, "skor2048.json")

# --- RENK PALETİ (Koyu Teknoloji / Neon) ---
NEON_BG = "#0B1120"
NEON_CARD = "#111827"
NEON_BORDER = "#1F2937"
NEON_CYAN = "#38BDF8"
NEON_EMERALD = "#10B981"
NEON_AMBER = "#F59E0B"
NEON_ROSE = "#F43F5E"


def json_oku(yol, varsayilan):
    if os.path.exists(yol):
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return varsayilan
    return varsayilan


def json_yaz(yol, veri):
    try:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def gorevleri_notlara_tek_sefer_aktar():
    if os.path.exists(AKTARIM_BAYRAGI) or not os.path.exists(GOREV_DOSYASI):
        return 0
    eski_gorevler = json_oku(GOREV_DOSYASI, [])
    notlar = json_oku(NOT_DOSYASI, [])
    if not isinstance(notlar, list):
        notlar = []

    aktarilan = 0
    yeni_kayitlar = []
    if isinstance(eski_gorevler, list):
        for g in eski_gorevler:
            if not isinstance(g, dict):
                continue
            metin = str(g.get("metin", "")).strip()
            if not metin:
                continue
            oncelik = str(g.get("oncelik", "Normal")).strip()
            termin = str(g.get("termin", "")).strip()
            tamamlandi = bool(g.get("tamamlandi", False))

            detay = []
            if termin:
                detay.append(f"Termin: {termin}")
            if oncelik == "Acil":
                detay.append("Acil")

            yeni_kayitlar.append({
                "baslik": metin[:60],
                "icerik": " • ".join(detay),
                "sabit": oncelik == "Acil" and not tamamlandi,
                "tarih": termin or datetime.now().strftime("%d.%m.%Y %H:%M"),
                "maddeler": [{"metin": metin, "tamam": tamamlandi}],
            })
            aktarilan += 1

    if yeni_kayitlar:
        json_yaz(NOT_DOSYASI, yeni_kayitlar + notlar)

    try:
        with open(AKTARIM_BAYRAGI, "w", encoding="utf-8") as f:
            f.write(f"aktarildi={datetime.now().isoformat()} adet={aktarilan}\n")
    except Exception:
        pass
    return aktarilan


# =====================================================================
# SUDOKU ÜRETİCİ MOTOR
# =====================================================================
def sudoku_uret(zorluk="Orta"):
    def pattern(r, c):
        return (3 * (r % 3) + r // 3 + c) % 9

    def shuffle(s):
        return random.sample(s, len(s))

    rBase = range(3)
    rows = [g * 3 + r for g in shuffle(rBase) for r in shuffle(rBase)]
    cols = [g * 3 + c for g in shuffle(rBase) for c in shuffle(rBase)]
    nums = shuffle(range(1, 10))

    cozum = [[nums[pattern(r, c)] for c in cols] for r in rows]
    bulmaca = [satir[:] for satir in cozum]

    bos_sayisi = 36 if zorluk == "Kolay" else (46 if zorluk == "Orta" else 54)
    kareler = random.sample(range(81), bos_sayisi)
    for k in kareler:
        bulmaca[k // 9][k % 9] = 0

    return bulmaca, cozum


# =====================================================================
# ISO 286-1 / ISO 286-2 TAM HESAPLAMA MOTORU (1 - 500 mm)
# =====================================================================
ISO_RANGES = [
    (0, 3), (3, 6), (6, 10), (10, 18), (18, 30),
    (30, 50), (50, 80), (80, 120), (120, 180),
    (180, 250), (250, 315), (315, 400), (400, 500),
]

ISO_IT_MULT = {
    5: 7, 6: 10, 7: 16, 8: 25, 9: 40, 10: 64, 11: 100,
    12: 160, 13: 250, 14: 400, 15: 640, 16: 1000, 17: 1600, 18: 2500,
}

SHAFT_ES_TABLE = {
    "a":  [-270, -270, -280, -290, -300, -310, -320, -340, -360, -410, -460, -520, -580],
    "b":  [-140, -140, -150, -150, -160, -170, -180, -200, -220, -260, -300, -340, -380],
    "c":  [-60,  -70,  -80,  -95,  -110, -120, -130, -140, -150, -170, -190, -210, -230],
    "d":  [-20,  -30,  -40,  -50,  -65,  -80,  -100, -120, -145, -170, -190, -210, -230],
    "e":  [-14,  -20,  -25,  -32,  -40,  -50,  -60,  -72,  -85,  -100, -110, -125, -135],
    "f":  [-6,   -10,  -13,  -16,  -20,  -25,  -30,  -36,  -43,  -50,  -56,  -62,  -68],
    "g":  [-2,   -4,   -5,   -6,   -7,   -9,   -10,  -12,  -14,  -15,  -17,  -18,  -20],
    "h":  [0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0,    0],
}

SHAFT_EI_TABLE = {
    "k":  [0,  1,  1,  1,  2,  2,  2,  3,  3,  4,  4,  4,  5],
    "m":  [2,  4,  6,  7,  8,  9,  11, 13, 15, 17, 20, 21, 23],
    "n":  [4,  8,  10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40],
    "p":  [6,  12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68],
    "r":  [10, 15, 19, 23, 28, 34, 41, 48, 55, 63, 73, 82, 92],
    "s":  [14, 19, 23, 28, 35, 43, 53, 59, 68, 79, 88, 98, 108],
    "t":  [18, 23, 28, 33, 41, 48, 60, 71, 86, 104, 120, 136, 150],
    "u":  [18, 23, 28, 33, 41, 60, 70, 87, 102, 124, 144, 166, 190],
    "v":  [20, 28, 34, 39, 47, 68, 81, 102, 120, 148, 172, 202, 232],
    "x":  [20, 28, 34, 40, 54, 80, 97, 122, 146, 180, 210, 240, 272],
    "y":  [26, 35, 42, 50, 63, 94, 114, 144, 174, 214, 250, 288, 326],
    "z":  [26, 35, 42, 50, 73, 112, 136, 172, 210, 258, 300, 350, 400],
}


def iso_it_um(d_min, d_max, grade):
    d = math.sqrt(d_min * d_max) if d_min > 0 else math.sqrt(1 * d_max)
    i = 0.45 * (d ** (1 / 3)) + 0.001 * d
    mult = ISO_IT_MULT.get(grade)
    if mult is None:
        return None
    val = mult * i
    return round(val, 1) if val < 10 else int(round(val))


def iso_range_index(d):
    if d <= 0 or d > 500:
        return None
    for idx, (d_min, d_max) in enumerate(ISO_RANGES):
        if d_min < d <= d_max:
            return idx
    return None


def parse_tolerance_class(cls_str):
    s = cls_str.strip()
    i = 0
    while i < len(s) and s[i].isalpha():
        i += 1
    letter = s[:i]
    grade_str = s[i:]
    if not letter or not grade_str.isdigit():
        return None, None
    return letter, int(grade_str)


def iso_calculate(d, hole_cls, shaft_cls):
    idx = iso_range_index(d)
    if idx is None:
        return None, "Çap 1 - 500 mm arasında olmalıdır."

    d_min, d_max = ISO_RANGES[idx]
    h_letter, h_grade = parse_tolerance_class(hole_cls)
    s_letter, s_grade = parse_tolerance_class(shaft_cls)

    if not h_letter or h_grade not in ISO_IT_MULT:
        return None, f"Geçersiz delik sınıfı: {hole_cls}"
    if not s_letter or s_grade not in ISO_IT_MULT:
        return None, f"Geçersiz mil sınıfı: {shaft_cls}"

    it_h = iso_it_um(d_min, d_max, h_grade)
    it_s = iso_it_um(d_min, d_max, s_grade)

    sl = s_letter.lower()
    if sl == "js":
        es, ei = round(it_s / 2, 1), -round(it_s / 2, 1)
    elif sl == "j":
        es = round(it_s * 0.6, 1)
        ei = es - it_s
    elif sl in SHAFT_ES_TABLE:
        es = SHAFT_ES_TABLE[sl][idx]
        ei = es - it_s
    elif sl in SHAFT_EI_TABLE:
        ei = SHAFT_EI_TABLE[sl][idx]
        es = ei + it_s
    else:
        return None, f"Desteklenmeyen mil harfi: {s_letter}"

    hl = h_letter.lower()
    if hl == "js":
        ES, EI = round(it_h / 2, 1), -round(it_h / 2, 1)
    elif hl == "j":
        ES = round(it_h * 0.6, 1)
        EI = ES - it_h
    elif hl == "h":
        EI, ES = 0, it_h
    elif hl in SHAFT_ES_TABLE:
        EI = -SHAFT_ES_TABLE[hl][idx]
        ES = EI + it_h
    elif hl in SHAFT_EI_TABLE:
        ES = -SHAFT_ES_TABLE[hl][idx]
        EI = ES - it_h
    else:
        return None, f"Desteklenmeyen delik harfi: {h_letter}"

    max_clearance = ES - ei
    min_clearance = EI - es

    if min_clearance >= 0:
        fit_type, fit_color = "Boşluklu Geçme", NEON_EMERALD
    elif max_clearance <= 0:
        fit_type, fit_color = "Sıkı Geçme", NEON_ROSE
    else:
        fit_type, fit_color = "Ara Geçme (Geçiş)", NEON_AMBER

    return {
        "d": d,
        "hole_cls": f"{h_letter.upper()}{h_grade}",
        "shaft_cls": f"{s_letter.lower()}{s_grade}",
        "ES": ES, "EI": EI, "es": es, "ei": ei,
        "hole_max": d + ES / 1000.0, "hole_min": d + EI / 1000.0,
        "shaft_max": d + es / 1000.0, "shaft_min": d + ei / 1000.0,
        "max_c": max_clearance, "min_c": min_clearance,
        "fit_type": fit_type, "fit_color": fit_color,
    }, None


def main(page: ft.Page):
    page.title = "MustafaOS"
    page.window.width = 415
    page.window.height = 840
    page.padding = ft.Padding.only(top=36, left=12, right=12, bottom=0)
    page.scroll = None

    aktarilan_adet = gorevleri_notlara_tek_sefer_aktar()

    kayitli_tema = json_oku(TEMA_DOSYASI, {"tema": "koyu"}).get("tema", "koyu")
    page.theme_mode = ft.ThemeMode.DARK if kayitli_tema in ("dark", "koyu") else ft.ThemeMode.LIGHT
    page.bgcolor = NEON_BG if page.theme_mode == ft.ThemeMode.DARK else "#F8FAFC"

    notlar = json_oku(NOT_DOSYASI, [])
    yakit_kayitlari = json_oku(YAKIT_DOSYASI, [])
    aidat_kayitlari = json_oku(AIDAT_DOSYASI, [])
    skor2048_veri = json_oku(SKOR2048_DOSYASI, {"best": 0})

    def kart_stil(content, padding=12, ink=False, on_click=None, border_color=None):
        koyu = page.theme_mode == ft.ThemeMode.DARK
        varsayilan_border = NEON_BORDER if koyu else "#E2E8F0"
        return ft.Container(
            content=content,
            padding=padding,
            border_radius=16,
            bgcolor=NEON_CARD if koyu else ft.Colors.WHITE,
            border=ft.Border.all(1, border_color or varsayilan_border),
            ink=ink,
            on_click=on_click,
        )

    def dialog_ac(dlg):
        if hasattr(page, "open"):
            page.open(dlg)
        elif hasattr(page, "show_dialog"):
            page.show_dialog(dlg)
        else:
            page.overlay.append(dlg)
            dlg.open = True
            page.update()

    def dialog_kapat(dlg):
        if hasattr(page, "close"):
            page.close(dlg)
        elif hasattr(page, "pop_dialog"):
            page.pop_dialog()
        else:
            dlg.open = False
            page.update()

    def mesaj_goster(metin):
        sb = ft.SnackBar(content=ft.Text(metin))
        if hasattr(page, "open"):
            page.open(sb)
        else:
            page.overlay.append(sb)
            sb.open = True
            page.update()

    # --- GITHUB GÜNCELLEME KONTROLÜ (UYGULAMA İÇİ İNDİRİCİ) ---
    def guncelleme_kontrol_et(manuel=False):
        def kontrol():
            try:
                req = urllib.request.Request(VERSION_URL, headers={"Cache-Control": "no-cache"})
                with urllib.request.urlopen(req, timeout=5) as res:
                    data = json.loads(res.read().decode("utf-8"))
                yeni_surum = str(data.get("version", APP_VERSION)).strip()
                apk_url = data.get("apk_url", "").strip()
                notlar_txt = data.get("notes", "").strip()

                if yeni_surum != APP_VERSION and apk_url:
                    progress_bar = ft.ProgressBar(value=0, visible=False, width=260, color=NEON_CYAN)
                    durum_text = ft.Text("", size=12, color=NEON_CYAN, visible=False)
                    indir_btn = ft.Button(content=ft.Text("İndir"), bgcolor=NEON_EMERALD, color=ft.Colors.WHITE)

                    def link_kopyala(e):
                        try:
                            page.set_clipboard(apk_url)
                            mesaj_goster("İndirme linki kopyalandı!")
                        except Exception:
                            mesaj_goster("Link kopyalanamadı.")

                    def hedef_dosya_yolu():
                        android_dl = "/storage/emulated/0/Download"
                        if os.path.isdir(android_dl):
                            test_yol = os.path.join(android_dl, "MustafaOS.apk")
                            try:
                                with open(test_yol, "ab"):
                                    pass
                                return test_yol, True
                            except Exception:
                                pass
                        return os.path.join(KLASOR, "MustafaOS.apk"), False

                    def indirmeyi_baslat(e):
                        indir_btn.disabled = True
                        progress_bar.visible = True
                        progress_bar.value = None
                        durum_text.visible = True
                        durum_text.color = NEON_CYAN
                        durum_text.value = "Sunucuya bağlanılıyor..."
                        page.update()

                        def indir_gorev():
                            try:
                                hedef_yol, genel_dl = hedef_dosya_yolu()
                                req_apk = urllib.request.Request(apk_url, headers={"User-Agent": "MustafaOS"})
                                with urllib.request.urlopen(req_apk, timeout=30) as yanit:
                                    toplam = int(yanit.headers.get("Content-Length", 0))
                                    inen = 0
                                    son_yuzde = -1
                                    with open(hedef_yol, "wb") as f:
                                        while True:
                                            parca = yanit.read(65536)
                                            if not parca:
                                                break
                                            f.write(parca)
                                            inen += len(parca)
                                            if toplam > 0:
                                                oran = inen / toplam
                                                yuzde = int(oran * 100)
                                                if yuzde != son_yuzde:
                                                    son_yuzde = yuzde
                                                    progress_bar.value = oran
                                                    durum_text.value = (
                                                        f"İndiriliyor: %{yuzde} "
                                                        f"({inen / (1024 * 1024):.1f} / {toplam / (1024 * 1024):.1f} MB)"
                                                    )
                                                    page.update()
                                            else:
                                                durum_text.value = f"İndiriliyor: {inen / (1024 * 1024):.1f} MB"
                                                page.update()

                                progress_bar.value = 1.0
                                durum_text.color = NEON_EMERALD
                                durum_text.value = (
                                    "Tamamlandı! Dosyalarım > İndirilenler > MustafaOS.apk dosyasına dokunup Güncelle de."
                                    if genel_dl
                                    else f"Tamamlandı! Kaydedilen yer:\n{hedef_yol}"
                                )
                                indir_btn.disabled = False
                                page.update()
                            except Exception as ex:
                                progress_bar.visible = False
                                durum_text.color = NEON_ROSE
                                durum_text.value = f"İndirme hatası: {ex}"
                                indir_btn.disabled = False
                                page.update()

                        threading.Thread(target=indir_gorev, daemon=True).start()

                    indir_btn.on_click = indirmeyi_baslat
                    guncelle_dlg = ft.AlertDialog(
                        title=ft.Text(f"Yeni Sürüm: v{yeni_surum}", weight=ft.FontWeight.BOLD),
                        content=ft.Column(
                            [
                                ft.Text(f"Mevcut: v{APP_VERSION}\n\nYenilikler:\n{notlar_txt}"),
                                progress_bar,
                                durum_text,
                                ft.TextButton(
                                    content=ft.Text("Linki Kopyala (Yedek)"),
                                    icon=ft.Icons.COPY,
                                    on_click=link_kopyala,
                                ),
                            ],
                            tight=True, spacing=8,
                        ),
                        actions=[
                            ft.TextButton(content=ft.Text("Kapat"), on_click=lambda e: dialog_kapat(guncelle_dlg)),
                            indir_btn,
                        ],
                    )
                    dialog_ac(guncelle_dlg)
                elif manuel:
                    mesaj_goster(f"Uygulama güncel (v{APP_VERSION})")
            except Exception:
                if manuel:
                    mesaj_goster("Güncelleme kontrol edilemedi.")

        threading.Thread(target=kontrol, daemon=True).start()

    # --- ANA UYGULAMA ---
    def ana_uygulamayi_baslat():
        page.controls.clear()
        page.padding = ft.Padding.only(top=34, left=12, right=12, bottom=0)

        def tema_degistir(e):
            if page.theme_mode == ft.ThemeMode.LIGHT:
                page.theme_mode = ft.ThemeMode.DARK
                page.bgcolor = NEON_BG
                json_yaz(TEMA_DOSYASI, {"tema": "koyu"})
            else:
                page.theme_mode = ft.ThemeMode.LIGHT
                page.bgcolor = "#F8FAFC"
                json_yaz(TEMA_DOSYASI, {"tema": "acik"})
            ana_uygulamayi_baslat()

        tema_btn = ft.IconButton(
            icon=ft.Icons.LIGHT_MODE if page.theme_mode == ft.ThemeMode.DARK else ft.Icons.DARK_MODE,
            tooltip="Tema Değiştir",
            on_click=tema_degistir,
        )

        ust_bar = ft.Row(
            [
                ft.Row(
                    [
                        ft.Container(width=10, height=10, border_radius=5, bgcolor=NEON_CYAN),
                        ft.Text("MustafaOS", size=22, weight=ft.FontWeight.BOLD),
                        ft.Container(
                            content=ft.Text(f"v{APP_VERSION}", size=10, weight=ft.FontWeight.BOLD, color=NEON_CYAN),
                            padding=ft.Padding.symmetric(horizontal=7, vertical=2),
                            border_radius=8,
                            border=ft.Border.all(1, NEON_CYAN),
                        ),
                    ],
                    spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, expand=True,
                ),
                ft.IconButton(
                    icon=ft.Icons.SYSTEM_UPDATE,
                    tooltip="Güncellemeleri Kontrol Et",
                    on_click=lambda e: guncelleme_kontrol_et(manuel=True),
                ),
                tema_btn,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        # =========================================
        # SEKME 1: NOTLAR (DEFTER + SABİTLEME + MADDELER)
        # =========================================
        not_baslik = ft.TextField(hint_text="Başlık (opsiyonel)", border_radius=10, height=42)
        not_icerik = ft.TextField(
            hint_text="Hızlı not yaz, kopyala, teknik kayıt al...",
            multiline=True, min_lines=2, max_lines=4, border_radius=12,
        )
        not_liste = ft.ListView(expand=True, spacing=8, padding=ft.Padding.only(top=4, bottom=12))
        not_ozet_txt = ft.Text("", size=11, color=ft.Colors.GREY_500)

        def not_duzenle_ac(idx):
            n = notlar[idx]
            baslik_tf = ft.TextField(label="Başlık", value=n.get("baslik", ""), border_radius=10)
            icerik_tf = ft.TextField(
                label="Not İçeriği", value=n.get("icerik", ""),
                multiline=True, min_lines=4, max_lines=8, border_radius=10,
            )
            maddeler_tf = ft.TextField(
                label="Kontrol Maddeleri (her satır bir madde)",
                value="\n".join(m.get("metin", "") for m in n.get("maddeler", [])),
                multiline=True, min_lines=2, max_lines=5, border_radius=10,
            )

            def kaydet(e):
                eski_maddeler = n.get("maddeler", [])
                yeni_satirlar = [s.strip() for s in (maddeler_tf.value or "").splitlines() if s.strip()]
                yeni_maddeler = []
                for i_m, s in enumerate(yeni_satirlar):
                    tamam = eski_maddeler[i_m].get("tamam", False) if i_m < len(eski_maddeler) else False
                    yeni_maddeler.append({"metin": s, "tamam": tamam})

                n["baslik"] = (baslik_tf.value or "").strip()
                n["icerik"] = (icerik_tf.value or "").strip()
                n["maddeler"] = yeni_maddeler
                n["tarih"] = datetime.now().strftime("%d.%m.%Y %H:%M")
                json_yaz(NOT_DOSYASI, notlar)
                dialog_kapat(dlg)
                not_listesi_guncelle()

            dlg = ft.AlertDialog(
                title=ft.Text("Notu Düzenle", weight=ft.FontWeight.BOLD),
                content=ft.Column([baslik_tf, icerik_tf, maddeler_tf], tight=True, spacing=10),
                actions=[
                    ft.TextButton(content=ft.Text("İptal"), on_click=lambda e: dialog_kapat(dlg)),
                    ft.Button(content=ft.Text("Kaydet"), bgcolor=NEON_EMERALD, color="#0B1120", on_click=kaydet),
                ],
            )
            dialog_ac(dlg)

        def not_ekle(e=None):
            baslik = (not_baslik.value or "").strip()
            icerik = (not_icerik.value or "").strip()
            if not baslik and not icerik:
                return
            notlar.insert(0, {
                "baslik": baslik,
                "icerik": icerik,
                "sabit": False,
                "tarih": datetime.now().strftime("%d.%m.%Y %H:%M"),
                "maddeler": [],
            })
            json_yaz(NOT_DOSYASI, notlar)
            not_baslik.value = ""
            not_icerik.value = ""
            not_listesi_guncelle()

        def not_sabit_degistir(idx):
            notlar[idx]["sabit"] = not notlar[idx].get("sabit", False)
            json_yaz(NOT_DOSYASI, notlar)
            not_listesi_guncelle()

        def not_sil(idx):
            del notlar[idx]
            json_yaz(NOT_DOSYASI, notlar)
            not_listesi_guncelle()

        def madde_degistir(n_idx, m_idx):
            maddeler = notlar[n_idx].get("maddeler", [])
            if m_idx < len(maddeler):
                maddeler[m_idx]["tamam"] = not maddeler[m_idx].get("tamam", False)
                json_yaz(NOT_DOSYASI, notlar)
                not_listesi_guncelle()

        def not_listesi_guncelle():
            not_liste.controls.clear()
            sabit_sayi = sum(1 for x in notlar if x.get("sabit", False))
            not_ozet_txt.value = f"{len(notlar)} not  •  {sabit_sayi} sabitli"

            sirali = sorted(enumerate(notlar), key=lambda pair: (not pair[1].get("sabit", False), pair[0]))
            gosterilen = 0
            for idx, n in sirali:
                baslik = n.get("baslik", "")
                icerik = n.get("icerik", "")
                sabit = bool(n.get("sabit", False))
                tarih = n.get("tarih", "")
                maddeler = n.get("maddeler", [])

                madde_kontrolleri = []
                for m_i, m in enumerate(maddeler):
                    tamam = bool(m.get("tamam", False))
                    madde_kontrolleri.append(
                        ft.Row(
                            [
                                ft.Checkbox(
                                    value=tamam,
                                    on_change=lambda e, ni=idx, mi=m_i: madde_degistir(ni, mi),
                                ),
                                ft.Text(
                                    m.get("metin", ""),
                                    size=12,
                                    expand=True,
                                    style=ft.TextStyle(
                                        decoration=ft.TextDecoration.LINE_THROUGH if tamam else ft.TextDecoration.NONE
                                    ),
                                ),
                            ],
                            spacing=4,
                        )
                    )

                kart_icerik = ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Text(
                                    baslik or (icerik.splitlines()[0][:50] if icerik else "Not"),
                                    size=14, weight=ft.FontWeight.BOLD, expand=True,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.PUSH_PIN,
                                    icon_size=18,
                                    icon_color=NEON_CYAN if sabit else ft.Colors.GREY_500,
                                    tooltip="Sabitle",
                                    on_click=lambda e, i=idx: not_sabit_degistir(i),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    icon_size=18,
                                    on_click=lambda e, i=idx: not_duzenle_ac(i),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE,
                                    icon_size=18,
                                    icon_color=NEON_ROSE,
                                    on_click=lambda e, i=idx: not_sil(i),
                                ),
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Text(icerik, size=12, color=ft.Colors.GREY_400) if icerik else ft.Container(),
                        ft.Column(madde_kontrolleri, spacing=0) if madde_kontrolleri else ft.Container(),
                        ft.Text(tarih, size=10, color=ft.Colors.GREY_500),
                    ],
                    spacing=4,
                )

                not_liste.controls.append(
                    kart_stil(kart_icerik, padding=10, border_color=NEON_CYAN if sabit else None)
                )
                gosterilen += 1

            if gosterilen == 0:
                not_liste.controls.append(
                    ft.Container(
                        padding=36, alignment=ft.Alignment.CENTER,
                        content=ft.Text("Henüz not yok.", color=ft.Colors.GREY_500),
                    )
                )
            page.update()

        not_ekle_karti = kart_stil(
            ft.Column(
                [
                    ft.Row([not_baslik, not_ozet_txt], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Row([
                        not_icerik,
                        ft.IconButton(
                            icon=ft.Icons.ADD_CIRCLE, icon_size=36,
                            icon_color=NEON_CYAN, on_click=not_ekle,
                        ),
                    ], vertical_alignment=ft.CrossAxisAlignment.END),
                ],
                spacing=6,
            ),
            padding=10,
        )

        notlar_sekme = ft.Column([not_ekle_karti, not_liste], expand=True, spacing=8)

        # =========================================
        # SEKME 2: MÜHENDİS (ISO 286 + REDÜKTÖR + BİRİM DÖNÜŞTÜRÜCÜ)
        # =========================================
        muhendis_konteyner = ft.Container(expand=True)

        iso_cap = ft.TextField(label="Anma Çapı (mm)", value="40", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10, expand=True)
        delik_harfler = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "JS", "K", "M", "N", "P", "R", "S", "T", "U", "V", "X", "Y", "Z"]
        mil_harfler = ["a", "b", "c", "d", "e", "f", "g", "h", "j", "js", "k", "m", "n", "p", "r", "s", "t", "u", "v", "x", "y", "z"]
        it_kaliteler = [str(x) for x in range(5, 19)]

        iso_delik_harf = ft.Dropdown(label="Delik", value="H", options=[ft.dropdown.Option(h) for h in delik_harfler], border_radius=10, expand=True)
        iso_delik_it = ft.Dropdown(label="IT", value="7", options=[ft.dropdown.Option(k) for k in it_kaliteler], border_radius=10, width=82)
        iso_mil_harf = ft.Dropdown(label="Mil", value="g", options=[ft.dropdown.Option(h) for h in mil_harfler], border_radius=10, expand=True)
        iso_mil_it = ft.Dropdown(label="IT", value="6", options=[ft.dropdown.Option(k) for k in it_kaliteler], border_radius=10, width=82)
        iso_sonuc_kutusu = ft.Container()

        def iso_profil_sec(dh, di, mh, mi):
            iso_delik_harf.value, iso_delik_it.value = dh, di
            iso_mil_harf.value, iso_mil_it.value = mh, mi
            iso_hesapla_tikla()

        def iso_hesapla_tikla(e=None):
            try:
                d_val = float(iso_cap.value.replace(",", ".").strip())
            except Exception:
                iso_sonuc_kutusu.content = kart_stil(ft.Text("Geçerli bir çap girin.", color=NEON_ROSE))
                page.update()
                return
            res, err = iso_calculate(d_val, f"{iso_delik_harf.value}{iso_delik_it.value}", f"{iso_mil_harf.value}{iso_mil_it.value}")
            if err:
                iso_sonuc_kutusu.content = kart_stil(ft.Text(err, color=NEON_ROSE))
                page.update()
                return

            fmt_um = lambda v: f"+{v:g} µm" if v > 0 else f"{v:g} µm"
            iso_sonuc_kutusu.content = ft.Column(
                [
                    kart_stil(
                        ft.Column([
                            ft.Row([
                                ft.Text(f"Ø{res['d']:g} {res['hole_cls']}/{res['shaft_cls']}", size=18, weight=ft.FontWeight.BOLD),
                                ft.Container(
                                    content=ft.Text(res["fit_type"], size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    bgcolor=res["fit_color"], padding=ft.Padding.symmetric(horizontal=9, vertical=3), border_radius=8,
                                ),
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            ft.Divider(height=8),
                            ft.Text(f"Min Boşluk / Sıkılık: {fmt_um(res['min_c'])} ({res['min_c']/1000:+.4f} mm)", size=13),
                            ft.Text(f"Max Boşluk / Sıkılık: {fmt_um(res['max_c'])} ({res['max_c']/1000:+.4f} mm)", size=13),
                        ], spacing=5)
                    ),
                    kart_stil(
                        ft.Column([
                            ft.Text(f"Delik ({res['hole_cls']})", size=14, weight=ft.FontWeight.BOLD, color=NEON_CYAN),
                            ft.Text(f"ES: {fmt_um(res['ES'])}  |  EI: {fmt_um(res['EI'])}", size=13),
                            ft.Text(f"Max: {res['hole_max']:.4f} mm  |  Min: {res['hole_min']:.4f} mm", size=13),
                            ft.Divider(height=8),
                            ft.Text(f"Mil ({res['shaft_cls']})", size=14, weight=ft.FontWeight.BOLD, color=NEON_AMBER),
                            ft.Text(f"es: {fmt_um(res['es'])}  |  ei: {fmt_um(res['ei'])}", size=13),
                            ft.Text(f"Max: {res['shaft_max']:.4f} mm  |  Min: {res['shaft_min']:.4f} mm", size=13),
                        ], spacing=5)
                    ),
                ],
                spacing=8,
            )
            page.update()

        def iso_ekranini_goster(e=None):
            iso_hesapla_tikla()
            profiller = ft.Row(
                [
                    ft.Button(content=ft.Text("H7/g6", size=11), height=30, on_click=lambda e: iso_profil_sec("H", "7", "g", "6")),
                    ft.Button(content=ft.Text("H7/h6", size=11), height=30, on_click=lambda e: iso_profil_sec("H", "7", "h", "6")),
                    ft.Button(content=ft.Text("H7/k6", size=11), height=30, on_click=lambda e: iso_profil_sec("H", "7", "k", "6")),
                    ft.Button(content=ft.Text("H7/m6", size=11), height=30, on_click=lambda e: iso_profil_sec("H", "7", "m", "6")),
                    ft.Button(content=ft.Text("H7/p6", size=11), height=30, on_click=lambda e: iso_profil_sec("H", "7", "p", "6")),
                    ft.Button(content=ft.Text("H7/s6", size=11), height=30, on_click=lambda e: iso_profil_sec("H", "7", "s", "6")),
                ],
                scroll=ft.ScrollMode.AUTO, spacing=5,
            )
            muhendis_konteyner.content = ft.Column(
                [
                    ft.TextButton(content=ft.Text("← Mühendislik Araçları"), on_click=muhendis_menusunu_goster),
                    kart_stil(
                        ft.Column([
                            ft.Text("ISO 286 Geçme Toleransları", size=16, weight=ft.FontWeight.BOLD),
                            profiller,
                            iso_cap,
                            ft.Row([iso_delik_harf, iso_delik_it], spacing=8),
                            ft.Row([iso_mil_harf, iso_mil_it], spacing=8),
                            ft.Button(content=ft.Text("Hesapla"), bgcolor=NEON_CYAN, color="#0B1120", height=42, on_click=iso_hesapla_tikla),
                        ], spacing=8)
                    ),
                    iso_sonuc_kutusu,
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def reduktor_ekranini_goster(e=None):
            n1_tf = ft.TextField(label="Giriş Devri n1 (rpm)", value="1450", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10)
            i_tf = ft.TextField(label="Çevrim Oranı (i)", value="25", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10)
            p_tf = ft.TextField(label="Motor Gücü P (kW)", value="5.5", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10)
            eta_tf = ft.TextField(label="Verim η (0-1)", value="0.95", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10)
            sonuc_txt = ft.Text("", size=14)

            def red_hesapla(e=None):
                try:
                    n1 = float(n1_tf.value.replace(",", "."))
                    i_or = float(i_tf.value.replace(",", "."))
                    p_kw = float(p_tf.value.replace(",", "."))
                    eta = float(eta_tf.value.replace(",", "."))
                    n2 = n1 / i_or
                    m2 = 9550.0 * (p_kw * eta) / n2
                    sonuc_txt.value = (
                        f"Çıkış Devri (n2): {n2:.2f} rpm\n"
                        f"Çıkış Momenti (M2): {m2:.1f} N·m\n"
                        f"({m2 / 9.80665:.1f} kgf·m)"
                    )
                    sonuc_txt.color = NEON_EMERALD
                except Exception:
                    sonuc_txt.value = "Lütfen geçerli sayısal değerler girin."
                    sonuc_txt.color = NEON_ROSE
                page.update()

            red_hesapla()
            muhendis_konteyner.content = ft.Column(
                [
                    ft.TextButton(content=ft.Text("← Mühendislik Araçları"), on_click=muhendis_menusunu_goster),
                    kart_stil(
                        ft.Column([
                            ft.Text("Redüktör Devir & Moment Hesabı", size=16, weight=ft.FontWeight.BOLD),
                            n1_tf, i_tf, p_tf, eta_tf,
                            ft.Button(content=ft.Text("Hesapla"), bgcolor=NEON_CYAN, color="#0B1120", height=42, on_click=red_hesapla),
                        ], spacing=8)
                    ),
                    kart_stil(sonuc_txt),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def birim_ekranini_goster(e=None):
            tip_dd = ft.Dropdown(
                label="Dönüşüm Türü", value="kW → HP",
                options=[
                    ft.dropdown.Option("kW → HP"), ft.dropdown.Option("HP → kW"),
                    ft.dropdown.Option("N·m → kgf·m"), ft.dropdown.Option("kgf·m → N·m"),
                    ft.dropdown.Option("bar → MPa"), ft.dropdown.Option("MPa → bar"),
                    ft.dropdown.Option("mm → inç"), ft.dropdown.Option("inç → mm"),
                ],
                border_radius=10,
            )
            deger_tf = ft.TextField(label="Değer", value="10", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10)
            sonuc_txt = ft.Text("", size=18, weight=ft.FontWeight.BOLD, color=NEON_CYAN)

            katsayilar = {
                "kW → HP": (1.34102, "HP"), "HP → kW": (0.7457, "kW"),
                "N·m → kgf·m": (0.101972, "kgf·m"), "kgf·m → N·m": (9.80665, "N·m"),
                "bar → MPa": (0.1, "MPa"), "MPa → bar": (10.0, "bar"),
                "mm → inç": (0.0393701, "inç"), "inç → mm": (25.4, "mm"),
            }

            def cevir(e=None):
                try:
                    v = float(deger_tf.value.replace(",", "."))
                    k, birim = katsayilar[tip_dd.value]
                    sonuc_txt.value = f"{v * k:.4f} {birim}"
                except Exception:
                    sonuc_txt.value = "Geçersiz değer"
                page.update()

            cevir()
            muhendis_konteyner.content = ft.Column(
                [
                    ft.TextButton(content=ft.Text("← Mühendislik Araçları"), on_click=muhendis_menusunu_goster),
                    kart_stil(
                        ft.Column([
                            ft.Text("Birim Dönüştürücü", size=16, weight=ft.FontWeight.BOLD),
                            tip_dd, deger_tf,
                            ft.Button(content=ft.Text("Dönüştür"), bgcolor=NEON_CYAN, color="#0B1120", height=42, on_click=cevir),
                        ], spacing=8)
                    ),
                    kart_stil(ft.Container(content=sonuc_txt, alignment=ft.Alignment.CENTER, padding=8)),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def muhendis_menusunu_goster(e=None):
            def modul_kart(ikon, renk, baslik, alt, tikla):
                return kart_stil(
                    ft.Row([
                        ft.Icon(ikon, size=30, color=renk),
                        ft.Column([
                            ft.Text(baslik, size=15, weight=ft.FontWeight.BOLD),
                            ft.Text(alt, size=11, color=ft.Colors.GREY_500),
                        ], expand=True, spacing=2),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.GREY_500),
                    ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ink=True, on_click=tikla,
                )

            muhendis_konteyner.content = ft.Column(
                [
                    ft.Text("Mühendislik Araçları", size=18, weight=ft.FontWeight.BOLD),
                    modul_kart(ft.Icons.STRAIGHTEN, NEON_CYAN, "ISO 286 Toleranslar", "1–500 mm • Hazır profillerle", iso_ekranini_goster),
                    modul_kart(ft.Icons.SETTINGS_SUGGEST, NEON_EMERALD, "Redüktör Devir & Moment", "n1, i, P, η → n2 ve M2", reduktor_ekranini_goster),
                    modul_kart(ft.Icons.SWAP_HORIZ, NEON_AMBER, "Birim Dönüştürücü", "kW/HP, N·m/kgf·m, bar/MPa, mm/inç", birim_ekranini_goster),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=10,
            )
            page.update()

        muhendis_menusunu_goster()

        # =========================================
        # SEKME 3: BİLİMSEL HESAP MAKİNESİ
        # =========================================
        calc = {"expr": "", "res": "0", "ans": 0.0, "mem": 0.0, "deg": True, "shift": False, "hyp": False}
        calc_durum_text = ft.Text("DEG", size=11, weight=ft.FontWeight.BOLD, color=NEON_CYAN)
        calc_expr_text = ft.Text("", size=16, color=ft.Colors.GREY_500, text_align=ft.TextAlign.RIGHT)
        calc_res_text = ft.Text("0", size=28, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.RIGHT)

        def calc_ekran_guncelle():
            modlar = ["DEG" if calc["deg"] else "RAD"]
            if calc["shift"]:
                modlar.append("S")
            if calc["hyp"]:
                modlar.append("HYP")
            if calc["mem"] != 0:
                modlar.append(f"M={calc['mem']:g}")
            calc_durum_text.value = " • ".join(modlar)
            calc_expr_text.value = calc["expr"] if calc["expr"] else " "
            calc_res_text.value = calc["res"]
            page.update()

        def calc_env():
            deg = calc["deg"]
            return {
                "sin": lambda x: math.sin(math.radians(x)) if deg else math.sin(x),
                "cos": lambda x: math.cos(math.radians(x)) if deg else math.cos(x),
                "tan": lambda x: math.tan(math.radians(x)) if deg else math.tan(x),
                "asin": lambda x: math.degrees(math.asin(x)) if deg else math.asin(x),
                "acos": lambda x: math.degrees(math.acos(x)) if deg else math.acos(x),
                "atan": lambda x: math.degrees(math.atan(x)) if deg else math.atan(x),
                "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
                "asinh": math.asinh, "acosh": math.acosh, "atanh": math.atanh,
                "log": math.log10, "ln": math.log, "sqrt": math.sqrt,
                "cbrt": lambda x: (x ** (1 / 3)) if x >= 0 else -((-x) ** (1 / 3)),
                "fact": lambda x: math.factorial(int(x)),
                "nCr": lambda n, r: math.comb(int(n), int(r)),
                "nPr": lambda n, r: math.perm(int(n), int(r)),
                "Pol": lambda x, y: math.hypot(x, y),
                "Rec": lambda r, t: r * math.cos(math.radians(t) if deg else t),
                "pi": math.pi, "e": math.e, "Ans": calc["ans"], "M": calc["mem"],
            }

        def calc_degerlendir(ifade):
            temiz = (
                ifade.replace("×", "*").replace("÷", "/").replace("−", "-")
                .replace("^", "**").replace("π", "pi").replace("√(", "sqrt(")
                .replace("∛(", "cbrt(").replace("sin⁻¹(", "asin(").replace("cos⁻¹(", "acos(")
                .replace("tan⁻¹(", "atan(").replace("sinh⁻¹(", "asinh(")
                .replace("cosh⁻¹(", "acosh(").replace("tanh⁻¹(", "atanh(")
            )
            acik = temiz.count("(") - temiz.count(")")
            if acik > 0:
                temiz += ")" * acik
            return eval(temiz, {"__builtins__": {}}, calc_env())

        def calc_bas(tus):
            s, h = calc["shift"], calc["hyp"]
            if tus == "SHIFT":
                calc["shift"] = not s
                return calc_ekran_guncelle()
            if tus == "HYP":
                calc["hyp"] = not h
                return calc_ekran_guncelle()
            if tus == "DRG":
                calc["deg"], calc["shift"] = not calc["deg"], False
                return calc_ekran_guncelle()

            if tus == "AC":
                calc["expr"], calc["res"] = "", "0"
            elif tus == "DEL":
                calc["expr"] = calc["expr"][:-1]
            elif tus == "=" and calc["expr"]:
                try:
                    val = calc_degerlendir(calc["expr"])
                    calc["ans"] = float(val)
                    calc["res"] = "0" if isinstance(val, float) and abs(val) < 1e-12 else (f"{val:.10g}" if isinstance(val, float) else str(val))
                except Exception:
                    calc["res"] = "Hata"
            elif tus == "M+":
                try:
                    val = calc_degerlendir(calc["expr"]) if calc["expr"] else calc["ans"]
                    calc["mem"] += float(val)
                    calc["res"] = f"{val:.10g}"
                except Exception:
                    calc["res"] = "Hata"
            elif tus == "RCL":
                if s:
                    calc["mem"] = 0.0
                else:
                    calc["expr"] += "M"
            elif tus == "ENG":
                try:
                    calc["res"] = f"{float(calc['res']):.4e}"
                except Exception:
                    pass
            elif tus == "x⁻¹":
                calc["expr"] += "fact(" if s else "**(-1)"
            elif tus == "nCr":
                calc["expr"] += "nPr(" if s else "nCr("
            elif tus == "Pol(":
                calc["expr"] += "Rec(" if s else "Pol("
            elif tus == "x³":
                calc["expr"] += "∛(" if s else "**3"
            elif tus == "√":
                calc["expr"] += "√("
            elif tus == "x²":
                calc["expr"] += "**2"
            elif tus == "^":
                calc["expr"] += "**(1/" if s else "^"
            elif tus == "log":
                calc["expr"] += "10**(" if s else "log("
            elif tus == "ln":
                calc["expr"] += "e**(" if s else "ln("
            elif tus in ("sin", "cos", "tan"):
                if h and s:
                    calc["expr"] += f"{tus}h⁻¹("
                elif h:
                    calc["expr"] += f"{tus}h("
                elif s:
                    calc["expr"] += f"{tus}⁻¹("
                else:
                    calc["expr"] += f"{tus}("
            elif tus == "EXP":
                calc["expr"] += "π" if s else "*10**"
            elif tus == "Ans":
                calc["expr"] += "Ans"
            elif tus == "%":
                calc["expr"] += "/100"
            elif tus == "(−)":
                calc["expr"] += "-"
            else:
                calc["expr"] += tus

            calc["shift"] = False
            if tus not in ("sin", "cos", "tan"):
                calc["hyp"] = False
            calc_ekran_guncelle()

        def sci_btn(label, bg=None, fg=None, yukseklik=40, punto=13):
            return ft.Button(
                content=ft.Text(label, size=punto, weight=ft.FontWeight.BOLD),
                expand=True, height=yukseklik, bgcolor=bg, color=fg,
                on_click=lambda e, x=label: calc_bas(x),
            )

        hesap_sekme = ft.Column(
            [
                kart_stil(
                    ft.Column([
                        calc_durum_text,
                        ft.Container(content=calc_expr_text, alignment=ft.Alignment.CENTER_RIGHT),
                        ft.Container(content=calc_res_text, alignment=ft.Alignment.CENTER_RIGHT),
                    ], spacing=2), padding=12
                ),
                ft.Row([
                    sci_btn("SHIFT", NEON_AMBER, "#0B1120", 35, 11),
                    sci_btn("HYP", "#1F2937", ft.Colors.WHITE, 35, 11),
                    sci_btn("DRG", "#1F2937", ft.Colors.WHITE, 35, 11),
                    sci_btn("RCL", "#1F2937", ft.Colors.WHITE, 35, 11),
                    sci_btn("M+", "#1F2937", ft.Colors.WHITE, 35, 11),
                ], spacing=4),
                ft.Row([
                    sci_btn("x⁻¹", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("nCr", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("Pol(", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("x³", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("ENG", "#111827", ft.Colors.WHITE, 36, 12),
                ], spacing=4),
                ft.Row([
                    sci_btn("√", "#111827", ft.Colors.WHITE, 36, 13),
                    sci_btn("x²", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("^", "#111827", ft.Colors.WHITE, 36, 13),
                    sci_btn("log", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("ln", "#111827", ft.Colors.WHITE, 36, 12),
                ], spacing=4),
                ft.Row([
                    sci_btn("(−)", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("sin", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("cos", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn("tan", "#111827", ft.Colors.WHITE, 36, 12),
                    sci_btn(",", "#111827", ft.Colors.WHITE, 36, 13),
                ], spacing=4),
                ft.Row([
                    sci_btn("(", "#1F2937", ft.Colors.WHITE, 36, 13),
                    sci_btn(")", "#1F2937", ft.Colors.WHITE, 36, 13),
                    sci_btn("%", "#1F2937", ft.Colors.WHITE, 36, 13),
                    sci_btn("DEL", "#BE123C", ft.Colors.WHITE, 36, 12),
                    sci_btn("AC", NEON_ROSE, ft.Colors.WHITE, 36, 12),
                ], spacing=4),
                ft.Row([
                    sci_btn("7", None, None, 48, 17), sci_btn("8", None, None, 48, 17), sci_btn("9", None, None, 48, 17),
                    sci_btn("×", NEON_CYAN, "#0B1120", 48, 18), sci_btn("÷", NEON_CYAN, "#0B1120", 48, 18),
                ], spacing=4),
                ft.Row([
                    sci_btn("4", None, None, 48, 17), sci_btn("5", None, None, 48, 17), sci_btn("6", None, None, 48, 17),
                    sci_btn("+", NEON_CYAN, "#0B1120", 48, 18), sci_btn("−", NEON_CYAN, "#0B1120", 48, 18),
                ], spacing=4),
                ft.Row([
                    sci_btn("1", None, None, 48, 17), sci_btn("2", None, None, 48, 17), sci_btn("3", None, None, 48, 17),
                    sci_btn("EXP", "#1F2937", ft.Colors.WHITE, 48, 12), sci_btn("Ans", "#1F2937", ft.Colors.WHITE, 48, 12),
                ], spacing=4),
                ft.Row([
                    sci_btn("0", None, None, 48, 17), sci_btn(".", None, None, 48, 18),
                    sci_btn("=", NEON_EMERALD, "#0B1120", 48, 19),
                ], spacing=4),
            ],
            expand=True, scroll=ft.ScrollMode.AUTO, spacing=5,
        )

        # =========================================
        # SEKME 4: OYUNLAR (SUDOKU + 2048)
        # =========================================
        oyun_konteyner = ft.Container(expand=True)
        sudoku_state = {
            "zorluk": "Orta",
            "sabit": [[0] * 9 for _ in range(9)],
            "tahta": [[0] * 9 for _ in range(9)],
            "cozum": [[0] * 9 for _ in range(9)],
        }
        sudoku_durum_text = ft.Text("Zorluk: Orta • Kutuya dokun ve yaz", size=12, color=ft.Colors.GREY_500)
        sudoku_grid_konteyner = ft.Container()

        def sudoku_yeni_oyun(zorluk=None):
            if zorluk:
                sudoku_state["zorluk"] = zorluk
            bulmaca, cozum = sudoku_uret(sudoku_state["zorluk"])
            sudoku_state["sabit"] = [r[:] for r in bulmaca]
            sudoku_state["tahta"] = [r[:] for r in bulmaca]
            sudoku_state["cozum"] = cozum
            sudoku_durum_text.value = f"Zorluk: {sudoku_state['zorluk']} • Kutuya dokun ve yaz"
            sudoku_durum_text.color = ft.Colors.GREY_500
            sudoku_ciz()

        def sudoku_hucre_degisti(e, r, c):
            val_str = "".join(ch for ch in (e.control.value or "") if ch in "123456789")
            val_str = val_str[-1:] if val_str else ""
            e.control.value = val_str
            num = int(val_str) if val_str else 0
            sudoku_state["tahta"][r][c] = num
            e.control.color = NEON_ROSE if (num != 0 and num != sudoku_state["cozum"][r][c]) else NEON_CYAN
            if num != 0 and sudoku_state["tahta"] == sudoku_state["cozum"]:
                sudoku_durum_text.value = "Tebrikler! Sudokuyu çözdün!"
                sudoku_durum_text.color = NEON_EMERALD
            page.update()

        def sudoku_ciz():
            koyu = page.theme_mode == ft.ThemeMode.DARK
            satirlar = []
            border_col = "#374151" if koyu else "#94A3B8"
            for r in range(9):
                hucreler = []
                for c in range(9):
                    val = sudoku_state["tahta"][r][c]
                    sabit_mi = sudoku_state["sabit"][r][c] != 0
                    hatali_mi = (val != 0 and not sabit_mi and val != sudoku_state["cozum"][r][c])
                    bg = ("#1F2937" if sabit_mi else NEON_CARD) if koyu else ("#E2E8F0" if sabit_mi else ft.Colors.WHITE)
                    fg = NEON_ROSE if hatali_mi else ((ft.Colors.WHITE if koyu else ft.Colors.BLACK) if sabit_mi else NEON_CYAN)
                    br, bb = (2.0 if c in (2, 5) else 0.5), (2.0 if r in (2, 5) else 0.5)
                    icerik = (
                        ft.Text(str(val), size=17, weight=ft.FontWeight.BOLD, color=fg)
                        if sabit_mi
                        else ft.TextField(
                            value=str(val) if val != 0 else "",
                            text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER,
                            border=ft.InputBorder.NONE, content_padding=ft.Padding.all(0),
                            text_size=17, color=fg,
                            on_change=lambda e, rr=r, cc=c: sudoku_hucre_degisti(e, rr, cc),
                        )
                    )
                    hucreler.append(
                        ft.Container(
                            content=icerik, alignment=ft.Alignment.CENTER, bgcolor=bg, expand=True, height=40,
                            border=ft.Border(
                                top=ft.BorderSide(0.5, border_col), left=ft.BorderSide(0.5, border_col),
                                right=ft.BorderSide(br, border_col), bottom=ft.BorderSide(bb, border_col),
                            ),
                        )
                    )
                satirlar.append(ft.Row(hucreler, spacing=0))
            sudoku_grid_konteyner.content = ft.Column(satirlar, spacing=0)
            page.update()

        def sudoku_ekranini_goster(e=None):
            if sum(sum(r) for r in sudoku_state["tahta"]) == 0:
                sudoku_yeni_oyun()
            else:
                sudoku_ciz()
            oyun_konteyner.content = ft.Column(
                [
                    ft.Row([
                        ft.TextButton(content=ft.Text("← Oyunlar"), on_click=oyun_menusunu_goster),
                        ft.Row([
                            ft.TextButton(content=ft.Text("Kolay"), on_click=lambda e: sudoku_yeni_oyun("Kolay")),
                            ft.TextButton(content=ft.Text("Orta"), on_click=lambda e: sudoku_yeni_oyun("Orta")),
                            ft.TextButton(content=ft.Text("Zor"), on_click=lambda e: sudoku_yeni_oyun("Zor")),
                        ], spacing=0),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    sudoku_durum_text,
                    sudoku_grid_konteyner,
                    ft.Button(content=ft.Text("Yeni Oyun"), bgcolor=NEON_EMERALD, color="#0B1120", on_click=lambda e: sudoku_yeni_oyun()),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def oyun_2048_goster(e=None):
            st = {"grid": [[0] * 4 for _ in range(4)], "score": 0, "best": skor2048_veri.get("best", 0)}
            grid_kutu = ft.Container()
            skor_txt = ft.Text(f"Skor: 0  •  En İyi: {st['best']}", size=15, weight=ft.FontWeight.BOLD, color=NEON_CYAN)

            def ekle():
                bos = [(r, c) for r in range(4) for c in range(4) if st["grid"][r][c] == 0]
                if bos:
                    r, c = random.choice(bos)
                    st["grid"][r][c] = 4 if random.random() < 0.1 else 2

            def sikistir(row):
                yeni = [x for x in row if x != 0]
                puan = 0
                i = 0
                while i < len(yeni) - 1:
                    if yeni[i] == yeni[i + 1]:
                        yeni[i] *= 2
                        puan += yeni[i]
                        yeni[i + 1] = 0
                        i += 2
                    else:
                        i += 1
                son = [x for x in yeni if x != 0]
                return son + [0] * (4 - len(son)), puan

            def hamle(yon):
                eski = [r[:] for r in st["grid"]]
                puan_top = 0
                g = st["grid"]
                if yon == "L":
                    for r in range(4):
                        g[r], p = sikistir(g[r]); puan_top += p
                elif yon == "R":
                    for r in range(4):
                        nv, p = sikistir(g[r][::-1]); g[r] = nv[::-1]; puan_top += p
                elif yon == "U":
                    for c in range(4):
                        col = [g[r][c] for r in range(4)]
                        nv, p = sikistir(col); puan_top += p
                        for r in range(4):
                            g[r][c] = nv[r]
                elif yon == "D":
                    for c in range(4):
                        col = [g[r][c] for r in range(4)][::-1]
                        nv, p = sikistir(col); nv = nv[::-1]; puan_top += p
                        for r in range(4):
                            g[r][c] = nv[r]
                if g != eski:
                    st["score"] += puan_top
                    if st["score"] > st["best"]:
                        st["best"] = st["score"]
                        skor2048_veri["best"] = st["best"]
                        json_yaz(SKOR2048_DOSYASI, skor2048_veri)
                    ekle()
                ciz()

            renkler = {
                0: "#1F2937", 2: "#334155", 4: "#475569", 8: "#0284C7",
                16: "#0369A1", 32: "#0EA5E9", 64: "#06B6D4", 128: "#10B981",
                256: "#059669", 512: "#F59E0B", 1024: "#D97706", 2048: "#F43F5E",
            }

            def ciz():
                skor_txt.value = f"Skor: {st['score']}  •  En İyi: {st['best']}"
                satirlar = []
                for r in range(4):
                    hucreler = []
                    for c in range(4):
                        v = st["grid"][r][c]
                        hucreler.append(
                            ft.Container(
                                expand=True, height=68, border_radius=12,
                                bgcolor=renkler.get(v, "#BE123C"),
                                alignment=ft.Alignment.CENTER,
                                content=ft.Text(str(v) if v else "", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            )
                        )
                    satirlar.append(ft.Row(hucreler, spacing=6))
                grid_kutu.content = ft.Column(satirlar, spacing=6)
                page.update()

            def sifirla(e=None):
                st["grid"] = [[0] * 4 for _ in range(4)]
                st["score"] = 0
                ekle(); ekle(); ciz()

            sifirla()
            oyun_konteyner.content = ft.Column(
                [
                    ft.Row([
                        ft.TextButton(content=ft.Text("← Oyunlar"), on_click=oyun_menusunu_goster),
                        ft.TextButton(content=ft.Text("Yeniden Başlat"), on_click=sifirla),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    skor_txt,
                    grid_kutu,
                    ft.Row([ft.Button(content=ft.Text("▲"), width=80, on_click=lambda e: hamle("U"))], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Row([
                        ft.Button(content=ft.Text("◀"), width=80, on_click=lambda e: hamle("L")),
                        ft.Button(content=ft.Text("▼"), width=80, on_click=lambda e: hamle("D")),
                        ft.Button(content=ft.Text("▶"), width=80, on_click=lambda e: hamle("R")),
                    ], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def oyun_menusunu_goster(e=None):
            def okart(ikon, renk, baslik, alt, tikla):
                return kart_stil(
                    ft.Row([
                        ft.Icon(ikon, size=30, color=renk),
                        ft.Column([
                            ft.Text(baslik, size=15, weight=ft.FontWeight.BOLD),
                            ft.Text(alt, size=11, color=ft.Colors.GREY_500),
                        ], expand=True, spacing=2),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.GREY_500),
                    ], spacing=12),
                    ink=True, on_click=tikla,
                )

            oyun_konteyner.content = ft.Column(
                [
                    ft.Text("Oyunlar", size=18, weight=ft.FontWeight.BOLD),
                    okart(ft.Icons.GRID_ON, NEON_EMERALD, "Sudoku", "Kolay / Orta / Zor • Klavye girişli", sudoku_ekranini_goster),
                    okart(ft.Icons.GRID_VIEW, NEON_CYAN, "2048", f"En İyi Skor: {skor2048_veri.get('best', 0)}", oyun_2048_goster),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=10,
            )
            page.update()

        oyun_menusunu_goster()

        # =========================================
        # SEKME 5: KİŞİSEL (YAKIT + AİDAT/FİŞ + AYARLAR)
        # =========================================
        kisisel_konteyner = ft.Container(expand=True)

        def yakit_ekranini_goster(e=None):
            litre_tf = ft.TextField(label="Litre", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10, expand=True)
            tutar_tf = ft.TextField(label="Tutar (TL)", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10, expand=True)
            km_tf = ft.TextField(label="KM", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10)
            y_liste = ft.Column(spacing=6)
            toplam_txt = ft.Text("", size=13, color=NEON_CYAN, weight=ft.FontWeight.BOLD)

            def y_guncelle():
                top_tl = sum(x.get("tutar", 0) for x in yakit_kayitlari)
                top_lt = sum(x.get("litre", 0) for x in yakit_kayitlari)
                toplam_txt.value = f"Toplam: {top_tl:.0f} TL  •  {top_lt:.1f} L  ({len(yakit_kayitlari)} kayıt)"
                y_liste.controls.clear()
                for idx, x in enumerate(yakit_kayitlari[:15]):
                    y_liste.controls.append(
                        kart_stil(
                            ft.Row([
                                ft.Column([
                                    ft.Text(f"{x['tarih']}  •  {x['tutar']:.0f} TL", weight=ft.FontWeight.BOLD, size=13),
                                    ft.Text(f"{x['litre']:.1f} L  •  {x.get('km', '-')} km", size=11, color=ft.Colors.GREY_500),
                                ], expand=True, spacing=2),
                                ft.IconButton(icon=ft.Icons.DELETE, icon_size=18, icon_color=NEON_ROSE, on_click=lambda e, i=idx: y_sil(i)),
                            ]),
                            padding=8,
                        )
                    )
                page.update()

            def y_sil(i):
                del yakit_kayitlari[i]
                json_yaz(YAKIT_DOSYASI, yakit_kayitlari)
                y_guncelle()

            def y_ekle(e):
                try:
                    lt = float(litre_tf.value.replace(",", "."))
                    tl = float(tutar_tf.value.replace(",", "."))
                    km = km_tf.value.strip()
                except Exception:
                    return mesaj_goster("Litre ve tutarı sayı olarak girin.")
                yakit_kayitlari.insert(0, {"tarih": datetime.now().strftime("%d.%m.%Y"), "litre": lt, "tutar": tl, "km": km})
                json_yaz(YAKIT_DOSYASI, yakit_kayitlari)
                litre_tf.value = tutar_tf.value = km_tf.value = ""
                y_guncelle()

            y_guncelle()
            kisisel_konteyner.content = ft.Column(
                [
                    ft.TextButton(content=ft.Text("← Kişisel & Ayarlar"), on_click=ayarlar_menusunu_goster),
                    kart_stil(
                        ft.Column([
                            ft.Text("Yakıt & Fiş Takibi", size=16, weight=ft.FontWeight.BOLD),
                            toplam_txt,
                            ft.Row([litre_tf, tutar_tf], spacing=8),
                            km_tf,
                            ft.Button(content=ft.Text("Kaydet"), bgcolor=NEON_EMERALD, color="#0B1120", on_click=y_ekle),
                        ], spacing=8)
                    ),
                    y_liste,
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def aidat_ekranini_goster(e=None):
            baslik_tf = ft.TextField(label="Kalem (örn. Aidat / Elektrik)", border_radius=10, expand=True)
            tutar_tf = ft.TextField(label="Tutar (TL)", keyboard_type=ft.KeyboardType.NUMBER, border_radius=10, width=120)
            a_liste = ft.Column(spacing=6)

            def a_guncelle():
                a_liste.controls.clear()
                for idx, x in enumerate(aidat_kayitlari):
                    odendi = bool(x.get("odendi", False))
                    a_liste.controls.append(
                        kart_stil(
                            ft.Row([
                                ft.Checkbox(value=odendi, on_change=lambda e, i=idx: a_toggle(i)),
                                ft.Column([
                                    ft.Text(
                                        f"{x['baslik']} • {x['tutar']:.0f} TL",
                                        weight=ft.FontWeight.BOLD, size=13,
                                        style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH if odendi else ft.TextDecoration.NONE),
                                    ),
                                    ft.Text(x.get("tarih", ""), size=10, color=ft.Colors.GREY_500),
                                ], expand=True, spacing=2),
                                ft.IconButton(icon=ft.Icons.DELETE, icon_size=18, icon_color=NEON_ROSE, on_click=lambda e, i=idx: a_sil(i)),
                            ]),
                            padding=8,
                        )
                    )
                page.update()

            def a_toggle(i):
                aidat_kayitlari[i]["odendi"] = not aidat_kayitlari[i].get("odendi", False)
                json_yaz(AIDAT_DOSYASI, aidat_kayitlari)
                a_guncelle()

            def a_sil(i):
                del aidat_kayitlari[i]
                json_yaz(AIDAT_DOSYASI, aidat_kayitlari)
                a_guncelle()

            def a_ekle(e):
                b = (baslik_tf.value or "").strip()
                if not b:
                    return
                try:
                    t = float((tutar_tf.value or "0").replace(",", "."))
                except Exception:
                    t = 0.0
                aidat_kayitlari.insert(0, {"baslik": b, "tutar": t, "odendi": False, "tarih": datetime.now().strftime("%d.%m.%Y")})
                json_yaz(AIDAT_DOSYASI, aidat_kayitlari)
                baslik_tf.value = tutar_tf.value = ""
                a_guncelle()

            a_guncelle()
            kisisel_konteyner.content = ft.Column(
                [
                    ft.TextButton(content=ft.Text("← Kişisel & Ayarlar"), on_click=ayarlar_menusunu_goster),
                    kart_stil(
                        ft.Column([
                            ft.Text("Aidat & Fatura Kasası", size=16, weight=ft.FontWeight.BOLD),
                            ft.Row([baslik_tf, tutar_tf], spacing=8),
                            ft.Button(content=ft.Text("Ekle"), bgcolor=NEON_CYAN, color="#0B1120", on_click=a_ekle),
                        ], spacing=8)
                    ),
                    a_liste,
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=8,
            )
            page.update()

        def kilitle_ve_cik(e):
            json_yaz(KILIT_DOSYASI, {"giris_yapildi": False})
            page.navigation_bar = None
            kilit_ekranini_goster()

        def ayarlar_menusunu_goster(e=None):
            kisisel_konteyner.content = ft.Column(
                [
                    ft.Text("Kişisel & Ayarlar", size=18, weight=ft.FontWeight.BOLD),
                    kart_stil(
                        ft.Row([
                            ft.Icon(ft.Icons.LOCAL_GAS_STATION, size=28, color=NEON_AMBER),
                            ft.Column([
                                ft.Text("Yakıt & Fiş Takibi", size=15, weight=ft.FontWeight.BOLD),
                                ft.Text(f"{len(yakit_kayitlari)} kayıt • Çevrimdışı", size=11, color=ft.Colors.GREY_500),
                            ], expand=True),
                            ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.GREY_500),
                        ], spacing=12),
                        ink=True, on_click=yakit_ekranini_goster,
                    ),
                    kart_stil(
                        ft.Row([
                            ft.Icon(ft.Icons.RECEIPT_LONG, size=28, color=NEON_CYAN),
                            ft.Column([
                                ft.Text("Aidat & Fatura Kasası", size=15, weight=ft.FontWeight.BOLD),
                                ft.Text(f"{len(aidat_kayitlari)} kayıt", size=11, color=ft.Colors.GREY_500),
                            ], expand=True),
                            ft.Icon(ft.Icons.CHEVRON_RIGHT, color=ft.Colors.GREY_500),
                        ], spacing=12),
                        ink=True, on_click=aidat_ekranini_goster,
                    ),
                    kart_stil(
                        ft.Column([
                            ft.Text(f"MustafaOS v{APP_VERSION}", size=15, weight=ft.FontWeight.BOLD),
                            ft.Row([
                                ft.Button(
                                    content=ft.Text("Güncelleme Kontrol"),
                                    icon=ft.Icons.SYSTEM_UPDATE,
                                    expand=True,
                                    on_click=lambda e: guncelleme_kontrol_et(manuel=True),
                                ),
                                ft.Button(
                                    content=ft.Text("Kilitle"),
                                    icon=ft.Icons.LOCK,
                                    bgcolor=NEON_ROSE, color=ft.Colors.WHITE,
                                    on_click=kilitle_ve_cik,
                                ),
                            ], spacing=8),
                        ], spacing=10)
                    ),
                ],
                expand=True, scroll=ft.ScrollMode.AUTO, spacing=10,
            )
            page.update()

        ayarlar_menusunu_goster()

        icerik_alani = ft.Container(content=notlar_sekme, expand=True)

        def sekme_degisti(e):
            idx = e.control.selected_index
            icerik_alani.content = [notlar_sekme, muhendis_konteyner, hesap_sekme, oyun_konteyner, kisisel_konteyner][idx]
            page.update()

        page.navigation_bar = ft.NavigationBar(
            selected_index=0,
            on_change=sekme_degisti,
            bgcolor=NEON_CARD if page.theme_mode == ft.ThemeMode.DARK else ft.Colors.WHITE,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.NOTE_ALT, label="Notlar"),
                ft.NavigationBarDestination(icon=ft.Icons.ENGINEERING, label="Mühendis"),
                ft.NavigationBarDestination(icon=ft.Icons.CALCULATE, label="Hesap"),
                ft.NavigationBarDestination(icon=ft.Icons.SPORTS_ESPORTS, label="Oyun"),
                ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Ayarlar"),
            ],
        )

        page.add(ust_bar, icerik_alani)
        not_listesi_guncelle()
        if aktarilan_adet > 0:
            mesaj_goster(f"{aktarilan_adet} eski görev Notlar sekmesine aktarıldı.")
        guncelleme_kontrol_et(manuel=False)

    # --- 4 HANELİ PIN GİRİŞ EKRANI ---
    def kilit_ekranini_goster():
        page.controls.clear()
        page.navigation_bar = None
        page.padding = ft.Padding.all(24)

        pin_kutusu = ft.TextField(
            label="4 Haneli PIN", password=True, can_reveal_password=True,
            max_length=4, keyboard_type=ft.KeyboardType.NUMBER,
            text_align=ft.TextAlign.CENTER, text_size=24,
            border_radius=12, width=220, on_submit=lambda e: pin_kontrol(e),
        )
        hata_yazisi = ft.Text("", color=NEON_ROSE, size=13)

        def pin_kontrol(e):
            if pin_kutusu.value == APP_PIN:
                json_yaz(KILIT_DOSYASI, {"giris_yapildi": True})
                ana_uygulamayi_baslat()
            else:
                hata_yazisi.value = "Hatalı PIN! Tekrar deneyin."
                pin_kutusu.value = ""
                page.update()

        page.add(
            ft.Container(
                expand=True, alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.LOCK_OUTLINE, size=64, color=NEON_CYAN),
                        ft.Text("MustafaOS", size=28, weight=ft.FontWeight.BOLD),
                        ft.Text("Devam etmek için PIN kodunu girin", color=ft.Colors.GREY_500, size=14),
                        ft.Container(height=10),
                        pin_kutusu,
                        hata_yazisi,
                        ft.Button(
                            content=ft.Text("Giriş Yap", size=16, weight=ft.FontWeight.BOLD),
                            width=220, height=48, bgcolor=NEON_CYAN, color="#0B1120", on_click=pin_kontrol,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10, expand=True,
                ),
            )
        )
        page.update()

    if json_oku(KILIT_DOSYASI, {"giris_yapildi": False}).get("giris_yapildi", False):
        ana_uygulamayi_baslat()
    else:
        kilit_ekranini_goster()


ft.run(main)
