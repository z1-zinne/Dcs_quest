import os
import sys
import json
import shutil
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request

# dil zımbırtılarını buraya dizdim lazım olursa burdan çekeriz
TEXTS = {
    "en": {
        "title": "Discord Quest Faker (Game Spoofer)",
        "info": "This tool mimics playing a specific game\nto help you complete Discord Quests.",
        "search": "Search Game:",
        "col_name": "Game Name",
        "col_exe": "File Name (.exe)",
        "btn_start": "Start Game (Spoof)",
        "btn_refresh": "Refresh List",
        "menu_lang": "Language",
        "success": "Success",
        "fetched": "{} games fetched from Discord.",
        "error": "Error",
        "fetch_err": "Failed to fetch game list:\n{}",
        "warning": "Warning",
        "select_warn": "Please select a game from the list.",
        "copy_err": "Could not copy file:\n{}",
        "started": "Started",
        "started_msg": "{} started!\n\nYou can stream this window on Discord.\nClose the window to stop status.",
        "start_err": "Could not start game:\n{}",
        "dummy_playing": "Currently playing: {}",
        "dummy_info": "Currently playing: {}\n\n(Discord thinks this is the game.\nStatus remains until you close this.)"
    },
    "vi": {
        "title": "Discord Quest Faker (Giả lập trò chơi)",
        "info": "Công cụ này giả lập trạng thái đang chơi một trò chơi cụ thể\nđể giúp bạn hoàn thành các nhiệm vụ Discord Quests.",
        "search": "Tìm kiếm trò chơi:",
        "col_name": "Tên trò chơi",
        "col_exe": "Tên tệp (.exe)",
        "btn_start": "Khởi chạy giả lập",
        "btn_refresh": "Làm mới danh sách",
        "menu_lang": "Ngôn ngữ",
        "success": "Thành công",
        "fetched": "Đã tải {} trò chơi từ Discord.",
        "error": "Lỗi",
        "fetch_err": "Không thể tải danh sách trò chơi:\n{}",
        "warning": "Cảnh báo",
        "select_warn": "Vui lòng chọn một trò chơi trong danh sách.",
        "copy_err": "Không thể sao chép tệp:\n{}",
        "started": "Đã khởi chạy",
        "started_msg": "{} đã được khởi chạy!\n\nBạn có thể phát trực tiếp cửa sổ này trên Discord.\nĐóng cửa sổ để dừng trạng thái.",
        "start_err": "Không thể khởi chạy trò chơi:\n{}",
        "dummy_playing": "Hiện đang chơi: {}",
        "dummy_info": "Hiện đang chơi: {}\n\n(Discord sẽ nhận diện cửa sổ này như một trò chơi.\nTrạng thái sẽ được duy trì cho đến khi bạn đóng cửa sổ.)"
    }
}

# sabitler burda
DISCORD_API_URL = "https://discord.com/api/applications/detectable"
TEMP_DIR_NAME = "DiscordFakeGames"

class GameSpooferApp:
    def __init__(self, root):
        self.root = root
        # varsayılan dil ingilizce olsun dedin yapıştırdım en'i
        self.lang = 'vi'
        
        # pencere boyutu fln
        self.root.geometry("600x500")
        
        # stil olayı biraz şekil olsun
        style = ttk.Style()
        style.theme_use('clam')

        # menüyü oluşturuyoz burda
        self.create_menu()
        
        # arayüz elemanlarını tanımla ama içini sonra doldurcaz
        self.setup_ui()
        
        # metinleri ayarla
        self.update_texts()
        
        # veri hazırlığı
        self.all_games = []
        # dosya yolu bulmaca
        self.temp_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), TEMP_DIR_NAME)
        
        # açılır açılmaz listeyi çekelim beklemesinler
        self.root.after(100, self.load_games)

    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # dil menüsü
        self.lang_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Language", menu=self.lang_menu)
        self.lang_menu.add_command(label="English", command=lambda: self.set_lang('en'))
        self.lang_menu.add_command(label="Türkçe", command=lambda: self.set_lang('tr'))
        
        # menü referansını saklayalım ki adını değiştirebilelim
        self.main_menu_ref = menubar

    def set_lang(self, code):
        # dil değişince burası çalışıyo
        self.lang = code
        self.update_texts()

    def setup_ui(self):
        # üst bilgi kısmı
        self.info_frame = ttk.Frame(self.root, padding="10")
        self.info_frame.pack(fill=tk.X)
        self.info_label = ttk.Label(self.info_frame, text="", font=("Arial", 10))
        self.info_label.pack()
        
        # arama zımbırtısı
        self.search_frame = ttk.Frame(self.root, padding="5")
        self.search_frame.pack(fill=tk.X)
        self.search_label = ttk.Label(self.search_frame, text="")
        self.search_label.pack(side=tk.LEFT, padx=5)
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.filter_list)
        ttk.Entry(self.search_frame, textvariable=self.search_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # liste kısmı
        list_frame = ttk.Frame(self.root, padding="5")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        self.tree = ttk.Treeview(list_frame, columns=("name", "exe"), show="headings")
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # butonlar
        self.btn_frame = ttk.Frame(self.root, padding="10")
        self.btn_frame.pack(fill=tk.X)
        self.btn_start = ttk.Button(self.btn_frame, text="", command=self.launch_game)
        self.btn_start.pack(side=tk.RIGHT, padx=5)
        self.btn_refresh = ttk.Button(self.btn_frame, text="", command=self.load_games)
        self.btn_refresh.pack(side=tk.RIGHT, padx=5)

    def update_texts(self):
        # bütün yazıları dilden çekip güncelliyoz
        t = TEXTS[self.lang]
        
        self.root.title(t["title"])
        self.info_label.config(text=t["info"])
        self.search_label.config(text=t["search"])
        self.tree.heading("name", text=t["col_name"])
        self.tree.heading("exe", text=t["col_exe"])
        self.btn_start.config(text=t["btn_start"])
        self.btn_refresh.config(text=t["btn_refresh"])
        
        # menü başlığını güncelleme biraz tricky
        # index 1 genelde ilk eleman oluyo tkinterde garip bi olay
        try:
            self.main_menu_ref.entryconfigure(1, label=t["menu_lang"])
        except:
            pass # patlarsa da çok önemli değil menu kalsın öyle

    def load_games(self):
        t = TEXTS[self.lang]
        try:
            # discorddan çekiyoz datayı api değişmez inş
            req = urllib.request.Request(DISCORD_API_URL, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode())
                
            self.all_games = []
            for app in data:
                # sadece windowsta çalışanları alalım yoksa patlar
                if 'executables' in app and app['executables']:
                    for exe in app['executables']:
                        if exe.get('os') == 'win32':
                            game_name = app.get('name', 'Unknown')
                            exe_name = exe.get('name', '').replace('/', '\\')
                            # yolunu boşver sadece exe adı lazım
                            exe_filename = os.path.basename(exe_name)
                            if exe_filename:
                                self.all_games.append({
                                    'name': game_name,
                                    'exe': exe_filename,
                                    'full_exe_path': exe_name
                                })
                            break # bi tane exe bulduk yeter
            
            # isim sırasına sokalım düzgün dursun
            self.all_games.sort(key=lambda x: x['name'])
            self.filter_list()
            messagebox.showinfo(t["success"], t["fetched"].format(len(self.all_games)))
            
        except Exception as e:
            messagebox.showerror(t["error"], t["fetch_err"].format(str(e)))

    def filter_list(self, *args):
        # arama yapınca burası çalışıyo
        search_term = self.search_var.get().lower()
        self.tree.delete(*self.tree.get_children())
        
        for game in self.all_games:
            if search_term in game['name'].lower() or search_term in game['exe'].lower():
                self.tree.insert("", tk.END, values=(game['name'], game['exe']))

    def launch_game(self):
        t = TEXTS[self.lang]
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning(t["warning"], t["select_warn"])
            return
            
        item_data = self.tree.item(selected_item[0])['values']
        game_name = item_data[0]
        target_exe_name = item_data[1]
        
        self.run_fake_process(game_name, target_exe_name)

    def run_fake_process(self, game_name, exe_name):
        t = TEXTS[self.lang]
        
        # klasör yoksa oluştur
        if not os.path.exists(self.temp_path):
            os.makedirs(self.temp_path)
            
        # pythonu oyun gibi kopyalıyoz çaktırma
        current_python = sys.executable
        fake_exe_path = os.path.join(self.temp_path, exe_name)
        
        try:
            shutil.copy2(current_python, fake_exe_path)
        except Exception as e:
            messagebox.showerror(t["error"], t["copy_err"].format(e))
            return

        # sahte script oluşturuyoz
        script_path = os.path.join(self.temp_path, "run_dummy.py")
        
        # scriptin içine yazılacak metinleri de dile göre ayarlayalım
        dummy_title_text = t["dummy_playing"].format(game_name)
        dummy_label_text = t["dummy_info"].format(game_name).replace('\n', '\\n')
        
        script_content = f"""
import tkinter as tk
import sys

def on_closing():
    root.destroy()

root = tk.Tk()
root.title("{dummy_title_text}")
root.geometry("400x200")

label = tk.Label(root, text="{dummy_label_text}", font=("Arial", 12))
label.pack(expand=True, padx=20, pady=20)

root.protocol("WM_DELETE_WINDOW", on_closing)
root.mainloop()
"""
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(script_content)

        # çalıştır bakam
        try:
            subprocess.Popen([fake_exe_path, script_path], cwd=self.temp_path)
            messagebox.showinfo(t["started"], t["started_msg"].format(game_name))
        except Exception as e:
            messagebox.showerror(t["error"], t["start_err"].format(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = GameSpooferApp(root)
    root.mainloop()
