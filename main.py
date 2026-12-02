import os
import sys
import json
import time
import winsound
import threading
import psutil
import pystray
from PIL import Image
import customtkinter as ctk

ctk.set_appearance_mode("dark")

DEFAULT_BAD = [
    "xmrig", "minerd", "cgminer", "ethminer", "nbminer", "t-rex",
    "phoenixminer", "gminer", "lolminer", "nicehash", "kryptex",
    "browsermanager", "yandexupdate", "mailru", "amigo", "kometa",
    "webalta", "mediaget", "driverpack", "zaxar", "utorrentie"
]
FAKE_SYS = ["svchost.exe", "csrss.exe", "winlogon.exe", "lsass.exe", "services.exe", "smss.exe"]
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".antirepack_cfg.json")
JUNK_PATHS = ("\\temp\\", "\\downloads\\", "\\appdata\\local\\temp\\")

PRESETS = [
    ("+ War Thunder", "warthunder"),
    ("+ Yandex", "yandex"),
    ("+ Mail.ru", "mail"),
    ("+ Opera GX", "operagx"),
    ("+ Zona", "zona"),
    ("+ Crossout", "crossout")
]

TEXTS = {
    "ru": {
        "sub": "Защита от майнеров и мусора",
        "kills": "Убито: {}",
        "idle": "Ожидание",
        "active": "Защита активна",
        "btn_start": "⚡  Включить Авто-стража",
        "btn_stop": "⏹  Остановить защиту",
        "btn_scan": "🔍  Разовое сканирование",
        "mode_lbl": "Режим анализа",
        "modes": ["Базовый (по базе)", "Умный (+ЦП >60%)", "Жёсткий (+ЦП >35%)"],
        "bl_lbl": "Блэк-лист спутников (только для Temp и Загрузок):",
        "save": "Сохранить",
        "presets_lbl": "Быстро добавить частых спутников репаков:",
        "ready": "Система готова. Закрытие окна (X) сворачивает в трей.",
        "clean": "✅ Угроз не обнаружено."
    },
    "en": {
        "sub": "Anti-miner & repack bloatware guard",
        "kills": "Killed: {}",
        "idle": "Standby",
        "active": "Guard Active",
        "btn_start": "⚡  Enable Auto-Guard",
        "btn_stop": "⏹  Stop Protection",
        "btn_scan": "🔍  Quick Scan Now",
        "mode_lbl": "Scan Mode",
        "modes": ["Basic (Blacklist)", "Smart (+CPU >60%)", "Strict (+CPU >35%)"],
        "bl_lbl": "Bloatware blacklist (Temp & Downloads only):",
        "save": "Save",
        "presets_lbl": "Quick-add common repack bloatware:",
        "ready": "System ready. Closing window (X) minimizes to tray.",
        "clean": "✅ Clean! No active threats found."
    }
}

def resource_path(rel_path):
    base = getattr(sys, '_MEIPASS', os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop", "Anti-Repack PRO"))
    p = os.path.join(base, rel_path)
    return p if os.path.exists(p) else rel_path

class AntiRepackPro(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Anti-Repack PRO")
        self.geometry("475x740")
        self.resizable(False, False)
        self.configure(fg_color="#0d0f14")

        ico = resource_path("icon.ico")
        if os.path.exists(ico):
            self.iconbitmap(ico)

        self.lang = "ru"
        self.kills = 0
        self.guard_active = False
        self.custom_words = self.load_custom()
        self.tray_icon = None
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        top = ctk.CTkFrame(self, fg_color="#151821", corner_radius=16, border_width=1, border_color="#1f2430")
        top.pack(fill="x", padx=18, pady=(18, 10))

        logo_file = resource_path("logo.png")
        if os.path.exists(logo_file):
            img = ctk.CTkImage(light_image=Image.open(logo_file), dark_image=Image.open(logo_file), size=(40, 40))
            ctk.CTkLabel(top, image=img, text="").pack(side="left", padx=(12, 8), pady=12)

        info = ctk.CTkFrame(top, fg_color="transparent")
        info.pack(side="left", pady=10)
        ctk.CTkLabel(info, text="Anti-Repack PRO", font=ctk.CTkFont(size=15, weight="bold"), text_color="#f8fafc").pack(anchor="w")
        self.lbl_sub = ctk.CTkLabel(info, text=TEXTS["ru"]["sub"], font=ctk.CTkFont(size=11), text_color="#64748b")
        self.lbl_sub.pack(anchor="w")

        self.btn_lang = ctk.CTkButton(top, text="RU", width=36, height=26, font=ctk.CTkFont(size=11, weight="bold"), fg_color="#1e222d", hover_color="#2d3343", text_color="#38bdf8", corner_radius=7, command=self.switch_lang)
        self.btn_lang.pack(side="right", padx=(6, 12))

        self.badge = ctk.CTkLabel(top, text="Убито: 0", font=ctk.CTkFont(size=11, weight="bold"), fg_color="#231720", text_color="#f87171", corner_radius=8, padx=8, pady=4)
        self.badge.pack(side="right", padx=4)
        hero = ctk.CTkFrame(self, fg_color="#151821", corner_radius=16, border_width=1, border_color="#1f2430")
        hero.pack(fill="x", padx=18, pady=(0, 10))

        self.lbl_state = ctk.CTkLabel(hero, text=TEXTS["ru"]["idle"], font=ctk.CTkFont(size=26, weight="bold"), text_color="#f8fafc")
        self.lbl_state.pack(pady=(20, 14))

        self.btn_main = ctk.CTkButton(
            hero, text=TEXTS["ru"]["btn_start"],
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#6d5dfc", hover_color="#5b4be0",
            height=46, corner_radius=12, command=self.toggle_guard
        )
        self.btn_main.pack(fill="x", padx=20, pady=(0, 10))

        self.btn_once = ctk.CTkButton(
            hero, text=TEXTS["ru"]["btn_scan"],
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1e222d", hover_color="#282d3c", text_color="#cbd5e1",
            height=36, corner_radius=10,
            command=lambda: threading.Thread(target=self.scan, args=(False,), daemon=True).start()
        )
        self.btn_once.pack(fill="x", padx=20, pady=(0, 16))

        cfg = ctk.CTkFrame(self, fg_color="#151821", corner_radius=16, border_width=1, border_color="#1f2430")
        cfg.pack(fill="x", padx=18, pady=(0, 10))

        row1 = ctk.CTkFrame(cfg, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=(12, 8))
        self.lbl_mode = ctk.CTkLabel(row1, text=TEXTS["ru"]["mode_lbl"], font=ctk.CTkFont(size=12), text_color="#94a3b8")
        self.lbl_mode.pack(side="left")

        self.mode_box = ctk.CTkComboBox(
            row1, values=TEXTS["ru"]["modes"],
            width=190, fg_color="#1e222d", border_color="#2d3343", button_color="#2d3343",
            font=ctk.CTkFont(size=12)
        )
        self.mode_box.set(TEXTS["ru"]["modes"][1])
        self.mode_box.pack(side="right")

        self.lbl_bl = ctk.CTkLabel(cfg, text=TEXTS["ru"]["bl_lbl"], font=ctk.CTkFont(size=11), text_color="#64748b")
        self.lbl_bl.pack(anchor="w", padx=16)

        row2 = ctk.CTkFrame(cfg, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(4, 8))

        self.entry_words = ctk.CTkEntry(row2, fg_color="#0d0f14", border_color="#252a37", height=34)
        self.entry_words.insert(0, ", ".join(self.custom_words))
        self.entry_words.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_save = ctk.CTkButton(row2, text=TEXTS["ru"]["save"], width=85, height=34, fg_color="#1e222d", hover_color="#282d3c", command=self.save_custom)
        self.btn_save.pack(side="right")

        self.lbl_presets = ctk.CTkLabel(cfg, text=TEXTS["ru"]["presets_lbl"], font=ctk.CTkFont(size=11), text_color="#64748b")
        self.lbl_presets.pack(anchor="w", padx=16, pady=(2, 4))

        tags_grid = ctk.CTkFrame(cfg, fg_color="transparent")
        tags_grid.pack(fill="x", padx=16, pady=(0, 14))

        for idx, (label, kw) in enumerate(PRESETS):
            btn = ctk.CTkButton(
                tags_grid, text=label, height=26, width=120,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color="#1e2330", hover_color="#2c3347", text_color="#38bdf8",
                corner_radius=8, command=lambda w=kw, l=label: self.add_preset(w, l)
            )
            btn.grid(row=idx // 3, column=idx % 3, padx=3, pady=3, sticky="ew")
        tags_grid.grid_columnconfigure((0, 1, 2), weight=1)

        self.log = ctk.CTkTextbox(self, fg_color="#151821", text_color="#94a3b8", font=ctk.CTkFont(family="Consolas", size=11), corner_radius=14, border_width=1, border_color="#1f2430", state="disabled")
        self.log.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        self.add_log(TEXTS["ru"]["ready"])
        self.setup_tray()

    def switch_lang(self):
        self.lang = "en" if self.lang == "ru" else "ru"
        t = TEXTS[self.lang]
        self.btn_lang.configure(text=self.lang.upper())
        self.lbl_sub.configure(text=t["sub"])
        self.badge.configure(text=t["kills"].format(self.kills))
        self.lbl_state.configure(text=t["active"] if self.guard_active else t["idle"])
        self.btn_main.configure(text=t["btn_stop"] if self.guard_active else t["btn_start"])
        self.btn_once.configure(text=t["btn_scan"])
        self.lbl_mode.configure(text=t["mode_lbl"])
        cur_idx = 0 if "Баз" in self.mode_box.get() or "Bas" in self.mode_box.get() else (2 if "35" in self.mode_box.get() else 1)
        self.mode_box.configure(values=t["modes"])
        self.mode_box.set(t["modes"][cur_idx])
        self.lbl_bl.configure(text=t["bl_lbl"])
        self.btn_save.configure(text=t["save"])
        self.lbl_presets.configure(text=t["presets_lbl"])

    def setup_tray(self):
        logo_file = resource_path("logo.png")
        img = Image.open(logo_file) if os.path.exists(logo_file) else Image.new("RGB", (64, 64), "#10b981")
        menu = pystray.Menu(
            pystray.MenuItem("Open / Открыть", self.show_from_tray, default=True),
            pystray.MenuItem("Exit / Выход", self.quit_app)
        )
        self.tray_icon = pystray.Icon("AntiRepackPRO", img, "Anti-Repack PRO", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def hide_to_tray(self):
        self.withdraw()

    def show_from_tray(self, icon=None, item=None):
        self.after(0, self.deiconify)

    def quit_app(self, icon=None, item=None):
        self.guard_active = False
        if self.tray_icon:
            self.tray_icon.stop()
        self.after(0, self.destroy)

    def add_preset(self, word, label):
        current = [w.strip().lower() for w in self.entry_words.get().split(",") if w.strip()]
        if word not in current:
            current.append(word)
            self.entry_words.delete(0, "end")
            self.entry_words.insert(0, ", ".join(current))
            self.save_custom()
            self.add_log(f"➕ Added: {label} ({word})")

    def load_custom(self):
        if os.path.exists(CONFIG_FILE):
            try:
                return json.load(open(CONFIG_FILE, encoding="utf-8"))
            except Exception:
                pass
        return ["yandex", "amigo"]

    def save_custom(self):
        raw = self.entry_words.get()
        self.custom_words = [w.strip().lower() for w in raw.split(",") if w.strip()]
        json.dump(self.custom_words, open(CONFIG_FILE, "w", encoding="utf-8"))
        self.add_log(f"💾 Saved ({len(self.custom_words)} keywords).")

    def add_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", f"[{time.strftime('%H:%M:%S')}] {text}\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def toggle_guard(self):
        self.guard_active = not self.guard_active
        t = TEXTS[self.lang]
        if self.guard_active:
            self.lbl_state.configure(text=t["active"], text_color="#4ade80")
            self.btn_main.configure(text=t["btn_stop"], fg_color="#ef4444", hover_color="#dc2626")
            self.add_log("⚡ Auto-Guard ON (300ms).")
            threading.Thread(target=self.guard_loop, daemon=True).start()
        else:
            self.lbl_state.configure(text=t["idle"], text_color="#f8fafc")
            self.btn_main.configure(text=t["btn_start"], fg_color="#6d5dfc", hover_color="#5b4be0")
            self.add_log("○ Auto-Guard OFF.")

    def guard_loop(self):
        while self.guard_active:
            self.scan(silent=True)
            time.sleep(0.3)

    def scan(self, silent=False):
        if not silent:
            self.add_log("🔍 Scanning processes...")
        found = 0
        mode = self.mode_box.get()
        cpu_limit = 35 if "35%" in mode else (60 if "60%" in mode else 999)

        for proc in psutil.process_iter(['pid', 'name', 'exe']):
            try:
                name = (proc.info['name'] or "").lower()
                exe = (proc.info['exe'] or "").lower()
                if not exe:
                    continue

                is_bad = False
                reason = ""

                if any(b in name for b in DEFAULT_BAD):
                    is_bad = True
                    reason = "Miner / Malware DB"
                elif any(c in name for c in self.custom_words) and any(jp in exe for jp in JUNK_PATHS):
                    is_bad = True
                    reason = "Bloatware in Temp/Downloads"
                elif name in FAKE_SYS and not exe.startswith("c:\\windows\\"):
                    is_bad = True
                    reason = "Fake System Process"
                elif cpu_limit < 100 and ("\\appdata\\" in exe or "\\temp\\" in exe):
                    cpu = proc.cpu_percent(interval=None) / psutil.cpu_count()
                    if cpu > cpu_limit:
                        is_bad = True
                        reason = f"High CPU {cpu:.0f}%"

                if is_bad:
                    found += 1
                    self.kills += 1
                    self.badge.configure(text=TEXTS[self.lang]["kills"].format(self.kills))
                    self.add_log(f"🔥 KILLED: {name} ({reason})")
                    proc.kill()
                    proc.wait(timeout=2)
                    if os.path.exists(exe):
                        os.remove(exe)
                        self.add_log(f"   ✅ Deleted: {os.path.basename(exe)}")
            except Exception:
                pass

        if found > 0:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        elif not silent:
            self.add_log(TEXTS[self.lang]["clean"])

if __name__ == "__main__":
    app = AntiRepackPro()
    app.mainloop()
