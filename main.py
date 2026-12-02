import os
import sys
import json
import time
import base64
import winreg
import winsound
import threading
import subprocess
import requests
import psutil
from tkinter import filedialog
from PIL import Image
import customtkinter as ctk

ctk.set_appearance_mode("dark")

CURRENT_VERSION = "v1.1.0"
GITHUB_REPO = "Peskonavt/Anti-Repack-PRO"

B64_BAD = "eG1yaWcsbWluZXJkLGNnbWluZXIsZXRobWluZXIsbmJtaW5lcix0LXJleCxwaG9lbml4bWluZXIsZ21pbmVyLGxvbG1pbmVyLG5pY2VoYXNoLGtyeXB0ZXgsYnJvd3Nlcm1hbmFnZXIseWFuZGV4dXBkYXRlLG1haWxydSxhbWlnbyxrb21ldGEsd2ViYWx0YSxtZWRpYWdldCxkcml2ZXJwYWNrLHpheGFy"
DEFAULT_BAD = base64.b64decode(B64_BAD).decode().split(",")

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
        "sub": f"Защита от майнеров и мусора ({CURRENT_VERSION})",
        "kills": "Убито: {}",
        "idle": "Защита на паузе",
        "active": "Защита активна",
        "btn_start": "⚡  Включить Авто-стража",
        "btn_stop": "⏹  Остановить защиту",
        "btn_scan": "🔍  Процессы",
        "btn_dir": "📂  Папку / Диск",
        "autostart": "Автозапуск вместе с Windows",
        "mode_lbl": "Режим анализа",
        "modes": ["Базовый (по базе)", "Умный (+ЦП >60%)", "Жёсткий (+ЦП >35%)"],
        "bl_lbl": "Блэк-лист рекламных спутников (Temp и Загрузки):",
        "save": "Сохранить",
        "presets_lbl": "Быстро добавить частых спутников:",
        "ready": "Авто-страж включён. Можно проверить папку или целый диск.",
        "clean": "✅ Активных угроз не обнаружено."
    },
    "en": {
        "sub": f"Anti-miner & bloatware guard ({CURRENT_VERSION})",
        "kills": "Killed: {}",
        "idle": "Protection Paused",
        "active": "Guard Active",
        "btn_start": "⚡  Enable Auto-Guard",
        "btn_stop": "⏹  Stop Protection",
        "btn_scan": "🔍  Processes",
        "btn_dir": "📂  Folder / Drive",
        "autostart": "Start automatically with Windows",
        "mode_lbl": "Scan Mode",
        "modes": ["Basic (Blacklist)", "Smart (+CPU >60%)", "Strict (+CPU >35%)"],
        "bl_lbl": "Bloatware blacklist (Temp & Downloads):",
        "save": "Save",
        "presets_lbl": "Quick-add common bloatware:",
        "ready": "Auto-Guard active. Ready to scan a folder or full drive.",
        "clean": "✅ Clean! No active threats found."
    }
}

def resource_path(rel_path):
    base = getattr(sys, '_MEIPASS', os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop", "Anti-Repack PRO"))
    p = os.path.join(base, rel_path)
    return p if os.path.exists(p) else rel_path

def is_digitally_signed(filepath):
    try:
        ps = f'(Get-AuthenticodeSignature -LiteralPath "{filepath}").Status -eq "Valid"'
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=3, creationflags=0x08000000)
        return "True" in res.stdout
    except Exception:
        return False
class AntiRepackPro(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"Anti-Repack PRO {CURRENT_VERSION}")
        self.geometry("485x780")
        self.resizable(False, False)
        self.configure(fg_color="#0d0f14")

        ico = resource_path("icon.ico")
        if os.path.exists(ico):
            self.iconbitmap(ico)

        self.lang = "ru"
        self.kills = 0
        self.guard_active = True
        self.custom_words = self.load_custom()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        top = ctk.CTkFrame(self, fg_color="#151821", corner_radius=16, border_width=1, border_color="#1f2430")
        top.pack(fill="x", padx=18, pady=(18, 10))

        logo_file = resource_path("logo.png")
        if os.path.exists(logo_file):
            img = ctk.CTkImage(light_image=Image.open(logo_file), dark_image=Image.open(logo_file), size=(38, 38))
            ctk.CTkLabel(top, image=img, text="").pack(side="left", padx=(12, 8), pady=12)

        info = ctk.CTkFrame(top, fg_color="transparent")
        info.pack(side="left", pady=10)
        ctk.CTkLabel(info, text="Anti-Repack PRO", font=ctk.CTkFont(size=15, weight="bold"), text_color="#f8fafc").pack(anchor="w")
        self.lbl_sub = ctk.CTkLabel(info, text=TEXTS["ru"]["sub"], font=ctk.CTkFont(size=11), text_color="#64748b")
        self.lbl_sub.pack(anchor="w")

        self.btn_upd = ctk.CTkButton(top, text="🔄", width=32, height=26, font=ctk.CTkFont(size=12), fg_color="#1e222d", hover_color="#2d3343", text_color="#4ade80", corner_radius=7, command=lambda: threading.Thread(target=self.check_update, daemon=True).start())
        self.btn_upd.pack(side="right", padx=(4, 12))

        self.btn_lang = ctk.CTkButton(top, text="RU", width=34, height=26, font=ctk.CTkFont(size=11, weight="bold"), fg_color="#1e222d", hover_color="#2d3343", text_color="#38bdf8", corner_radius=7, command=self.switch_lang)
        self.btn_lang.pack(side="right", padx=2)

        self.badge = ctk.CTkLabel(top, text="Убито: 0", font=ctk.CTkFont(size=11, weight="bold"), fg_color="#231720", text_color="#f87171", corner_radius=8, padx=8, pady=4)
        self.badge.pack(side="right", padx=4)

        hero = ctk.CTkFrame(self, fg_color="#151821", corner_radius=16, border_width=1, border_color="#1f2430")
        hero.pack(fill="x", padx=18, pady=(0, 10))

        self.lbl_state = ctk.CTkLabel(hero, text=TEXTS["ru"]["active"], font=ctk.CTkFont(size=26, weight="bold"), text_color="#4ade80")
        self.lbl_state.pack(pady=(20, 14))

        self.btn_main = ctk.CTkButton(hero, text=TEXTS["ru"]["btn_stop"], font=ctk.CTkFont(size=15, weight="bold"), fg_color="#ef4444", hover_color="#dc2626", height=46, corner_radius=12, command=self.toggle_guard)
        self.btn_main.pack(fill="x", padx=20, pady=(0, 10))

        scan_row = ctk.CTkFrame(hero, fg_color="transparent")
        scan_row.pack(fill="x", padx=20, pady=(0, 16))

        self.btn_once = ctk.CTkButton(scan_row, text=TEXTS["ru"]["btn_scan"], font=ctk.CTkFont(size=13, weight="bold"), fg_color="#1e222d", hover_color="#282d3c", text_color="#cbd5e1", height=36, corner_radius=10, command=lambda: threading.Thread(target=self.scan, args=(False,), daemon=True).start())
        self.btn_once.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_dir = ctk.CTkButton(scan_row, text=TEXTS["ru"]["btn_dir"], font=ctk.CTkFont(size=13, weight="bold"), fg_color="#1e222d", hover_color="#282d3c", text_color="#38bdf8", height=36, corner_radius=10, command=self.pick_and_scan_dir)
        self.btn_dir.pack(side="right", fill="x", expand=True, padx=(6, 0))
        cfg = ctk.CTkFrame(self, fg_color="#151821", corner_radius=16, border_width=1, border_color="#1f2430")
        cfg.pack(fill="x", padx=18, pady=(0, 10))

        self.auto_var = ctk.BooleanVar(value=self.check_autostart())
        self.sw_auto = ctk.CTkSwitch(cfg, text=TEXTS["ru"]["autostart"], variable=self.auto_var, font=ctk.CTkFont(size=12, weight="bold"), text_color="#e2e8f0", progress_color="#6d5dfc", command=self.toggle_autostart)
        self.sw_auto.pack(anchor="w", padx=16, pady=(12, 6))

        row1 = ctk.CTkFrame(cfg, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=(4, 8))
        self.lbl_mode = ctk.CTkLabel(row1, text=TEXTS["ru"]["mode_lbl"], font=ctk.CTkFont(size=12), text_color="#94a3b8")
        self.lbl_mode.pack(side="left")

        self.mode_box = ctk.CTkComboBox(row1, values=TEXTS["ru"]["modes"], width=190, fg_color="#1e222d", border_color="#2d3343", button_color="#2d3343", font=ctk.CTkFont(size=12))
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
            btn = ctk.CTkButton(tags_grid, text=label, height=26, width=120, font=ctk.CTkFont(size=11, weight="bold"), fg_color="#1e2330", hover_color="#2c3347", text_color="#38bdf8", corner_radius=8, command=lambda w=kw, l=label: self.add_preset(w, l))
            btn.grid(row=idx // 3, column=idx % 3, padx=3, pady=3, sticky="ew")
        tags_grid.grid_columnconfigure((0, 1, 2), weight=1)

        self.log = ctk.CTkTextbox(self, fg_color="#151821", text_color="#94a3b8", font=ctk.CTkFont(family="Consolas", size=11), corner_radius=14, border_width=1, border_color="#1f2430", state="disabled")
        self.log.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        self.add_log(TEXTS["ru"]["ready"])
        threading.Thread(target=self.guard_loop, daemon=True).start()

    def on_close(self):
        self.guard_active = False
        self.destroy()

    def check_autostart(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
            winreg.QueryValueEx(key, "AntiRepackPRO")
            winreg.CloseKey(key)
            return True
        except Exception:
            return False

    def toggle_autostart(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            if self.auto_var.get():
                exe_path = f'"{sys.executable}"' if getattr(sys, 'frozen', False) else f'"{sys.executable}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(key, "AntiRepackPRO", 0, winreg.REG_SZ, exe_path)
                self.add_log("✅ Автозапуск с Windows включён.")
            else:
                winreg.DeleteValue(key, "AntiRepackPRO")
                self.add_log("○ Автозапуск с Windows отключён.")
            winreg.CloseKey(key)
        except Exception as e:
            self.add_log(f"❌ Ошибка автозапуска: {e}")

    def pick_and_scan_dir(self):
        folder = filedialog.askdirectory(title="Выберите папку или целый диск для сканирования")
        if folder:
            threading.Thread(target=self.scan_directory, args=(folder,), daemon=True).start()

    def scan_directory(self, folder):
        self.add_log(f"📂 Умное сканирование: {folder} ...")
        threats = []
        checked = 0
        skip_dirs = ("c:\\windows", "c:\\program files", "c:\\program files (x86)", "c:\\programdata\\microsoft", "c:\\$recycle.bin", "\\appdata\\local\\packages", "\\appdata\\local\\google", "\\appdata\\local\\yandex", "\\appdata\\local\\programs\\python")
        exec_ext = (".exe", ".bat", ".cmd", ".vbs", ".ps1", ".scr", ".msi")
        strict_pools = (b"stratum+tcp://", b"stratum+ssl://", b"stratum2+tcp://", b"--donate-level", b'"algo": "rx/0"')

        for root, dirs, files in os.walk(folder):
            low_root = root.replace("/", "\\").lower()
            if any(s in low_root for s in skip_dirs):
                dirs[:] = []
                continue
            for file in files:
                low_name = file.lower()
                if not low_name.endswith(exec_ext):
                    continue
                full_path = os.path.join(root, file)
                if os.path.abspath(full_path) == os.path.abspath(sys.executable):
                    continue
                checked += 1
                reason = None

                if any(b in low_name for b in DEFAULT_BAD):
                    reason = "Известный майнер из базы"
                elif low_name in FAKE_SYS and not low_root.startswith("c:\\windows"):
                    reason = "Подделка системного файла"
                elif any(c in low_name for c in self.custom_words) and any(jp in low_root for jp in ("temp", "downloads")):
                    reason = "Рекламный спутник из блэк-листа"
                elif low_name.endswith(".exe"):
                    try:
                        fsize = os.path.getsize(full_path)
                        if 50 * 1024 < fsize < 15 * 1024 * 1024:
                            with open(full_path, "rb") as f:
                                low_blob = f.read().lower()
                            for sig in strict_pools:
                                if sig in low_blob:
                                    reason = f"Протокол пула майнинга ({sig.decode()})"
                                    break
                    except Exception:
                        pass

                if reason:
                    if low_name.endswith(".exe") and is_digitally_signed(full_path):
                        continue
                    threats.append((full_path, file, reason))
                    self.add_log(f"⚠️ НАЙДЕНО: {file} -> {reason}")

        self.add_log(f"📊 Проверено программ: {checked}. Угроз: {len(threats)}.")
        if not threats:
            self.add_log("✅ Угроз не обнаружено — диск/папка чистые!")
            return

        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        self.after(0, lambda: self.show_threats_window(threats))
    def show_threats_window(self, threats):
        win = ctk.CTkToplevel(self)
        win.title("Найденные угрозы")
        win.geometry("460x440")
        win.configure(fg_color="#0d0f14")
        win.attributes("-topmost", True)

        ctk.CTkLabel(win, text=f"⚠️ Обнаружено угроз: {len(threats)}", font=ctk.CTkFont(size=18, weight="bold"), text_color="#f87171").pack(pady=(16, 4))
        ctk.CTkLabel(win, text="Сними галочку с файлов, которые хочешь оставить:", font=ctk.CTkFont(size=11), text_color="#94a3b8").pack(pady=(0, 10))

        scroll = ctk.CTkScrollableFrame(win, fg_color="#151821", corner_radius=12, border_width=1, border_color="#1f2430")
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        checks = []
        for path, fname, reason in threats:
            card = ctk.CTkFrame(scroll, fg_color="#1e222d", corner_radius=10)
            card.pack(fill="x", pady=4, padx=4)
            var = ctk.BooleanVar(value=True)
            cb = ctk.CTkCheckBox(card, text=f"{fname}  ({reason})", variable=var, font=ctk.CTkFont(size=12, weight="bold"), text_color="#f8fafc", fg_color="#ef4444", hover_color="#dc2626")
            cb.pack(anchor="w", padx=10, pady=(8, 2))
            ctk.CTkLabel(card, text=path, font=ctk.CTkFont(size=10), text_color="#64748b").pack(anchor="w", padx=34, pady=(0, 8))
            checks.append((var, path, fname))

        def delete_selected():
            deleted = 0
            for var, path, fname in checks:
                if var.get():
                    try:
                        os.remove(path)
                        deleted += 1
                        self.kills += 1
                        self.add_log(f"🗑️ УДАЛЕНО: {fname}")
                    except Exception as e:
                        self.add_log(f"❌ Ошибка удаления {fname}: {e}")
            self.badge.configure(text=TEXTS[self.lang]["kills"].format(self.kills))
            self.add_log(f"✨ Очистка завершена: удалено {deleted} из {len(threats)}.")
            win.destroy()

        btns = ctk.CTkFrame(win, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=(0, 16))
        ctk.CTkButton(btns, text="🗑️ Удалить выбранные", font=ctk.CTkFont(size=13, weight="bold"), fg_color="#ef4444", hover_color="#dc2626", height=38, command=delete_selected).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(btns, text="Отмена", font=ctk.CTkFont(size=13), fg_color="#1e222d", hover_color="#2d3343", height=38, width=100, command=win.destroy).pack(side="right")

    def check_update(self):
        self.add_log("🌐 Проверка обновлений на GitHub...")
        try:
            r = requests.get(f"https://github.com{GITHUB_REPO}/releases/latest", timeout=5)
            data = r.json()
            latest = data.get("tag_name", "")
            if not latest:
                self.add_log("⚠️ Не удалось получить версию с GitHub.")
                return
            if latest == CURRENT_VERSION:
                self.add_log(f"✅ Актуальная версия ({CURRENT_VERSION}).")
                return
            exe_url = next((a["browser_download_url"] for a in data.get("assets", []) if a["name"].endswith(".exe")), None)
            if not exe_url or not getattr(sys, 'frozen', False):
                self.add_log(f"🆕 Доступна {latest}! Авто-замена работает в собранном .exe.")
                return
            self.add_log(f"⬇️ Скачиваю обновление {latest}...")
            cur_exe = sys.executable
            new_exe = cur_exe + ".new"
            with requests.get(exe_url, stream=True, timeout=30) as dl:
                with open(new_exe, "wb") as f:
                    for chunk in dl.iter_content(8192):
                        f.write(chunk)
            bat = cur_exe + ".bat"
            with open(bat, "w") as f:
                f.write(f'@echo off\ntimeout /t 2 /nobreak >nul\nmove /y "{new_exe}" "{cur_exe}"\nstart "" "{cur_exe}"\ndel "%~f0"\n')
            subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000)
            self.on_close()
        except Exception as e:
            self.add_log(f"❌ Ошибка обновления: {e}")

    def switch_lang(self):
        self.lang = "en" if self.lang == "ru" else "ru"
        t = TEXTS[self.lang]
        self.btn_lang.configure(text=self.lang.upper())
        self.lbl_sub.configure(text=t["sub"])
        self.badge.configure(text=t["kills"].format(self.kills))
        self.lbl_state.configure(text=t["active"] if self.guard_active else t["idle"])
        self.btn_main.configure(text=t["btn_stop"] if self.guard_active else t["btn_start"])
        self.btn_once.configure(text=t["btn_scan"])
        self.btn_dir.configure(text=t["btn_dir"])
        self.sw_auto.configure(text=t["autostart"])
        self.lbl_mode.configure(text=t["mode_lbl"])
        cur_idx = 0 if ("Баз" in self.mode_box.get() or "Bas" in self.mode_box.get()) else (2 if "35" in self.mode_box.get() else 1)
        self.mode_box.configure(values=t["modes"])
        self.mode_box.set(t["modes"][cur_idx])
        self.lbl_bl.configure(text=t["bl_lbl"])
        self.btn_save.configure(text=t["save"])
        self.lbl_presets.configure(text=t["presets_lbl"])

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
                is_bad, reason = False, ""
                if any(b in name for b in DEFAULT_BAD):
                    is_bad, reason = True, "Miner / Malware DB"
                elif any(c in name for c in self.custom_words) and any(jp in exe for jp in JUNK_PATHS):
                    is_bad, reason = True, "Bloatware in Temp/Downloads"
                elif name in FAKE_SYS and not exe.startswith("c:\\windows\\"):
                    is_bad, reason = True, "Fake System Process"
                elif cpu_limit < 100 and ("\\appdata\\" in exe or "\\temp\\" in exe):
                    cpu = proc.cpu_percent(interval=None) / psutil.cpu_count()
                    if cpu > cpu_limit:
                        is_bad, reason = True, f"High CPU {cpu:.0f}%"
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
