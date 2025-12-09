import ctypes
from ctypes import wintypes
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd

COLORS = {
    "bg_primary": "#0a0a0f",
    "bg_secondary": "#12121a",
    "bg_card": "#1a1a2e",
    "bg_hover": "#252540",
    "accent": "#6366f1",
    "accent_hover": "#4f46e5",
    "accent_light": "#818cf8",
    "success": "#10b981",
    "success_hover": "#059669",
    "danger": "#ef4444",
    "danger_hover": "#dc2626",
    "text_primary": "#f8fafc",
    "text_secondary": "#94a3b8",
    "text_muted": "#64748b",
    "border": "#2d2d44",
    "input_bg": "#0f0f18",
    "glass": "#16162a",
}

def enable_acrylic_for_hwnd(hwnd_int, tint_rgb=0x0a0a14, alpha=0xA0):
    try:
        user32 = ctypes.windll.user32

        class ACCENTPOLICY(ctypes.Structure):
            _fields_ = [
                ("AccentState", wintypes.DWORD),
                ("AccentFlags", wintypes.DWORD),
                ("GradientColor", wintypes.DWORD),
                ("AnimationId", wintypes.DWORD),
            ]

        class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
            _fields_ = [
                ("Attribute", wintypes.DWORD),
                ("Data", ctypes.c_void_p),
                ("SizeOfData", ctypes.c_size_t),
            ]

        WCA_ACCENT_POLICY = 19
        ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

        accent = ACCENTPOLICY()
        accent.AccentState = ACCENT_ENABLE_ACRYLICBLURBEHIND
        accent.AccentFlags = 0x20
        rgb = tint_rgb & 0x00FFFFFF
        gradient = (alpha << 24) | rgb
        accent.GradientColor = ctypes.c_uint(gradient).value
        accent.AnimationId = 0

        data = WINDOWCOMPOSITIONATTRIBDATA()
        data.Attribute = WCA_ACCENT_POLICY
        data.SizeOfData = ctypes.sizeof(accent)
        data.Data = ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p)

        SetWindowCompositionAttribute = user32.SetWindowCompositionAttribute
        SetWindowCompositionAttribute.argtypes = [wintypes.HWND, ctypes.POINTER(WINDOWCOMPOSITIONATTRIBDATA)]
        SetWindowCompositionAttribute.restype = wintypes.BOOL

        res = SetWindowCompositionAttribute(hwnd_int, ctypes.byref(data))
        return bool(res)
    except Exception:
        return False

def fallback_dwm_blur(hwnd_int):
    try:
        dwm = ctypes.windll.dwmapi
        class DWM_BLURBEHIND(ctypes.Structure):
            _fields_ = [
                ("dwFlags", ctypes.c_uint),
                ("fEnable", wintypes.BOOL),
                ("hRgnBlur", wintypes.HRGN),
                ("fTransitionOnMaximized", wintypes.BOOL)
            ]
        DWM_BB_ENABLE = 0x00000001
        bb = DWM_BLURBEHIND()
        bb.dwFlags = DWM_BB_ENABLE
        bb.fEnable = True
        bb.hRgnBlur = None
        bb.fTransitionOnMaximized = False
        res = dwm.DwmEnableBlurBehindWindow(hwnd_int, ctypes.byref(bb))
        return res == 0
    except Exception:
        return False

def try_enable_acrylic(hwnd_int):
    ok = enable_acrylic_for_hwnd(hwnd_int, tint_rgb=0x0a0a14, alpha=0x90)
    if ok:
        return True
    return fallback_dwm_blur(hwnd_int)

def sanitize_folder_name(name: str) -> str:
    s = str(name).strip()
    for bad in r'\/:*?"<>|':
        s = s.replace(bad, "")
    return " ".join(s.split())

def detect_header_and_read(path: str):
    low = path.lower()
    if low.endswith(".csv"):
        return pd.read_csv(path, header=0, dtype=str)
    df_raw = pd.read_excel(path, header=None, dtype=str)
    header_row = None
    for i, row in df_raw.iterrows():
        if row.astype(str).str.lower().str.contains("style").any():
            header_row = i
            break
    if header_row is None:
        raise ValueError("Could not find a header row containing 'style'.")
    return pd.read_excel(path, header=header_row, dtype=str)

def find_style_column(df: pd.DataFrame):
    for col in df.columns:
        if "style" in str(col).lower():
            return col
    return None

def create_folders_from_df(df: pd.DataFrame, out_path: str):
    col = find_style_column(df)
    if col is None:
        raise ValueError("No column name containing 'style' found in headers.")
    styles = df[col].dropna().unique()
    created = 0
    for s in styles:
        name = sanitize_folder_name(s)
        if not name:
            continue
        dest = os.path.join(out_path, name)
        os.makedirs(dest, exist_ok=True)
        created += 1
    return created

class ModernButton(tk.Canvas):
    def __init__(self, parent, text, command, width=140, height=42, 
                 bg=COLORS["accent"], hover_bg=COLORS["accent_hover"], 
                 fg=COLORS["text_primary"], icon="", font_size=11, **kwargs):
        super().__init__(parent, width=width, height=height, 
                        bg=parent["bg"], highlightthickness=0, **kwargs)
        
        self.command = command
        self.bg_color = bg
        self.hover_bg = hover_bg
        self.fg_color = fg
        self.btn_width = width
        self.btn_height = height
        self.radius = 8
        self.icon = icon
        self.text = text
        self.font_size = font_size
        
        self.draw_button(self.bg_color)
        
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
    
    def draw_button(self, color):
        self.delete("all")
        self.create_rounded_rect(2, 2, self.btn_width-2, self.btn_height-2, 
                                 self.radius, fill=color, outline="")
        display_text = f"{self.icon} {self.text}" if self.icon else self.text
        self.create_text(self.btn_width//2, self.btn_height//2, 
                        text=display_text, fill=self.fg_color,
                        font=("Segoe UI", self.font_size, "bold"))
    
    def create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1+r, y1, x2-r, y1,
            x2, y1, x2, y1+r,
            x2, y2-r, x2, y2,
            x2-r, y2, x1+r, y2,
            x1, y2, x1, y2-r,
            x1, y1+r, x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def on_enter(self, event):
        self.draw_button(self.hover_bg)
        self.config(cursor="hand2")
    
    def on_leave(self, event):
        self.draw_button(self.bg_color)
    
    def on_click(self, event):
        if self.command:
            self.command()

class ModernEntry(tk.Frame):
    def __init__(self, parent, textvariable, placeholder="", width=300, **kwargs):
        super().__init__(parent, bg=COLORS["bg_card"])
        
        self.container = tk.Frame(self, bg=COLORS["input_bg"], 
                                  highlightbackground=COLORS["border"],
                                  highlightthickness=1, highlightcolor=COLORS["accent"])
        self.container.pack(fill="x")
        
        self.entry = tk.Entry(self.container, textvariable=textvariable,
                             font=("Segoe UI", 10), bg=COLORS["input_bg"],
                             fg=COLORS["text_primary"], insertbackground=COLORS["text_primary"],
                             relief="flat", width=width//8)
        self.entry.pack(padx=12, pady=10, fill="x")

class ModernAcrylicApp:
    def __init__(self, root):
        self.root = root
        self.root.withdraw()
        self.W, self.H = 1000, 680
        self._drag_data = {"x": 0, "y": 0}
        
        self.root.overrideredirect(True)
        self.root.configure(bg=COLORS["bg_primary"])
        
        self.center()
        self.build_ui()
        
        self.root.deiconify()
        self.root.update_idletasks()
        hwnd = wintypes.HWND(self.root.winfo_id())
        supported = try_enable_acrylic(hwnd)
        if supported:
            self.status_var.set("✓ Acrylic glass effect enabled")
        else:
            self.status_var.set("Running in compatibility mode")

    def center(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw // 2) - (self.W // 2)
        y = (sh // 2) - (self.H // 2)
        self.root.geometry(f"{self.W}x{self.H}+{x}+{y}")

    def start_move(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def stop_move(self, event):
        self._drag_data["x"] = 0
        self._drag_data["y"] = 0

    def do_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_data["x"]
        y = self.root.winfo_y() + event.y - self._drag_data["y"]
        self.root.geometry(f"+{x}+{y}")

    def close(self):
        self.root.destroy()

    def minimize(self):
        self.root.iconify()

    def build_ui(self):
        self.main = tk.Frame(self.root, bg=COLORS["bg_primary"])
        self.main.place(x=0, y=0, width=self.W, height=self.H)
        
        self.main.bind("<ButtonPress-1>", self.start_move)
        self.main.bind("<ButtonRelease-1>", self.stop_move)
        self.main.bind("<B1-Motion>", self.do_move)
        
        glass_border = tk.Frame(self.main, bg=COLORS["border"], padx=1, pady=1)
        glass_border.place(x=0, y=0, width=self.W, height=self.H)
        
        inner_frame = tk.Frame(glass_border, bg=COLORS["bg_primary"])
        inner_frame.place(x=1, y=1, width=self.W-2, height=self.H-2)
        
        self.title_bar = tk.Frame(inner_frame, bg=COLORS["bg_secondary"], height=50)
        self.title_bar.pack(fill="x")
        self.title_bar.pack_propagate(False)

        title_frame = tk.Frame(self.title_bar, bg=COLORS["bg_secondary"])
        title_frame.pack(side="left", padx=20)
        
        icon_label = tk.Label(title_frame, text="📂", font=("Segoe UI", 16), 
                             bg=COLORS["bg_secondary"], fg=COLORS["accent"])
        icon_label.pack(side="left", pady=10)
        
        title_label = tk.Label(title_frame, text="Folder Creator Pro", 
                              font=("Segoe UI", 12, "bold"),
                              bg=COLORS["bg_secondary"], fg=COLORS["text_primary"])
        title_label.pack(side="left", padx=10, pady=10)
        
        glass_badge = tk.Label(title_frame, text="GLASS", 
                              font=("Segoe UI", 8, "bold"),
                              bg=COLORS["accent"], fg=COLORS["text_primary"],
                              padx=6, pady=2)
        glass_badge.pack(side="left", padx=5)

        controls_frame = tk.Frame(self.title_bar, bg=COLORS["bg_secondary"])
        controls_frame.pack(side="right", padx=10)

        min_btn = tk.Label(controls_frame, text="─", font=("Segoe UI", 12),
                          bg=COLORS["bg_secondary"], fg=COLORS["text_secondary"],
                          cursor="hand2", padx=15, pady=8)
        min_btn.pack(side="left")
        min_btn.bind("<Button-1>", lambda e: self.minimize())
        min_btn.bind("<Enter>", lambda e: min_btn.config(bg=COLORS["bg_hover"]))
        min_btn.bind("<Leave>", lambda e: min_btn.config(bg=COLORS["bg_secondary"]))

        close_btn = tk.Label(controls_frame, text="✕", font=("Segoe UI", 12),
                            bg=COLORS["bg_secondary"], fg=COLORS["text_secondary"],
                            cursor="hand2", padx=15, pady=8)
        close_btn.pack(side="left")
        close_btn.bind("<Button-1>", lambda e: self.close())
        close_btn.bind("<Enter>", lambda e: close_btn.config(bg=COLORS["danger"], fg=COLORS["text_primary"]))
        close_btn.bind("<Leave>", lambda e: close_btn.config(bg=COLORS["bg_secondary"], fg=COLORS["text_secondary"]))

        for widget in [self.title_bar, title_frame, icon_label, title_label]:
            widget.bind("<ButtonPress-1>", self.start_move)
            widget.bind("<ButtonRelease-1>", self.stop_move)
            widget.bind("<B1-Motion>", self.do_move)

        content = tk.Frame(inner_frame, bg=COLORS["bg_primary"])
        content.pack(fill="both", expand=True, padx=30, pady=20)
        left_panel = tk.Frame(content, bg=COLORS["bg_primary"])
        left_panel.pack(side="left", fill="both", expand=True)
        header = tk.Label(left_panel, text="Create Folders from Excel", 
                         font=("Segoe UI", 24, "bold"),
                         bg=COLORS["bg_primary"], fg=COLORS["text_primary"])
        header.pack(anchor="w")
        
        subtitle = tk.Label(left_panel, 
                           text="Import your Excel or CSV file and automatically generate folders",
                           font=("Segoe UI", 11),
                           bg=COLORS["bg_primary"], fg=COLORS["text_secondary"])
        subtitle.pack(anchor="w", pady=(5, 25))
        
        file_card = tk.Frame(left_panel, bg=COLORS["glass"], 
                            highlightbackground=COLORS["border"], 
                            highlightthickness=1)
        file_card.pack(fill="x", pady=(0, 15))
        
        file_inner = tk.Frame(file_card, bg=COLORS["glass"], padx=20, pady=20)
        file_inner.pack(fill="x")
        
        file_header = tk.Frame(file_inner, bg=COLORS["glass"])
        file_header.pack(fill="x")
        
        tk.Label(file_header, text="📄", font=("Segoe UI", 14),
                bg=COLORS["glass"], fg=COLORS["accent"]).pack(side="left")
        tk.Label(file_header, text="Source File", font=("Segoe UI", 12, "bold"),
                bg=COLORS["glass"], fg=COLORS["text_primary"]).pack(side="left", padx=10)
        
        self.file_var = tk.StringVar(value="No file selected")
        file_label = tk.Label(file_inner, textvariable=self.file_var, 
                             font=("Segoe UI", 10),
                             bg=COLORS["glass"], fg=COLORS["text_secondary"],
                             wraplength=380, justify="left")
        file_label.pack(anchor="w", pady=(10, 15))
        
        file_buttons = tk.Frame(file_inner, bg=COLORS["glass"])
        file_buttons.pack(fill="x")
        
        ModernButton(file_buttons, "Browse File", self.browse_file, 
                    width=130, icon="📂").pack(side="left")
        ModernButton(file_buttons, "Clear", self.clear_file, 
                    width=100, bg=COLORS["danger"], hover_bg=COLORS["danger_hover"],
                    icon="✕").pack(side="left", padx=10)
        
        output_card = tk.Frame(left_panel, bg=COLORS["glass"],
                              highlightbackground=COLORS["border"],
                              highlightthickness=1)
        output_card.pack(fill="x", pady=(0, 20))
        
        output_inner = tk.Frame(output_card, bg=COLORS["glass"], padx=20, pady=20)
        output_inner.pack(fill="x")
        
        output_header = tk.Frame(output_inner, bg=COLORS["glass"])
        output_header.pack(fill="x")
        
        tk.Label(output_header, text="📁", font=("Segoe UI", 14),
                bg=COLORS["glass"], fg=COLORS["accent"]).pack(side="left")
        tk.Label(output_header, text="Output Folder", font=("Segoe UI", 12, "bold"),
                bg=COLORS["glass"], fg=COLORS["text_primary"]).pack(side="left", padx=10)
        
        self.out_var = tk.StringVar(value="No folder selected")
        out_label = tk.Label(output_inner, textvariable=self.out_var,
                            font=("Segoe UI", 10),
                            bg=COLORS["glass"], fg=COLORS["text_secondary"],
                            wraplength=380, justify="left")
        out_label.pack(anchor="w", pady=(10, 15))
        
        ModernButton(output_inner, "Select Folder", self.browse_output,
                    width=140, icon="📁").pack(anchor="w")
        
        create_frame = tk.Frame(left_panel, bg=COLORS["bg_primary"])
        create_frame.pack(fill="x", pady=(10, 15))
        
        ModernButton(create_frame, "Create Folders", self.create_action,
                    width=220, height=55, icon="✨", font_size=14,
                    bg=COLORS["success"], hover_bg=COLORS["success_hover"]).pack(anchor="w")
        
        status_frame = tk.Frame(left_panel, bg=COLORS["glass"], 
                               highlightbackground=COLORS["border"],
                               highlightthickness=1)
        status_frame.pack(fill="x", side="bottom")
        
        self.status_var = tk.StringVar(value="Ready to create folders")
        status_label = tk.Label(status_frame, textvariable=self.status_var,
                               font=("Segoe UI", 10),
                               bg=COLORS["glass"], fg=COLORS["text_secondary"],
                               pady=12, padx=15)
        status_label.pack(side="left")
        
        right_panel = tk.Frame(content, bg=COLORS["glass"], width=280,
                              highlightbackground=COLORS["border"],
                              highlightthickness=1)
        right_panel.pack(side="right", fill="both", padx=(20, 0))
        right_panel.pack_propagate(False)
        
        preview_header = tk.Frame(right_panel, bg=COLORS["glass"])
        preview_header.pack(fill="x", padx=20, pady=15)
        
        tk.Label(preview_header, text="👁", font=("Segoe UI", 14),
                bg=COLORS["glass"], fg=COLORS["accent"]).pack(side="left")
        tk.Label(preview_header, text="Preview", font=("Segoe UI", 12, "bold"),
                bg=COLORS["glass"], fg=COLORS["text_primary"]).pack(side="left", padx=10)
        list_frame = tk.Frame(right_panel, bg=COLORS["input_bg"],
                             highlightbackground=COLORS["border"],
                             highlightthickness=1)
        list_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        self.preview_box = tk.Listbox(list_frame, 
                                      font=("Consolas", 10),
                                      bg=COLORS["input_bg"],
                                      fg=COLORS["text_primary"],
                                      selectbackground=COLORS["accent"],
                                      selectforeground=COLORS["text_primary"],
                                      highlightthickness=0,
                                      bd=0,
                                      activestyle="none")
        self.preview_box.pack(fill="both", expand=True, padx=10, pady=10)
        scrollbar = tk.Scrollbar(self.preview_box, orient="vertical", 
                                command=self.preview_box.yview)
        scrollbar.pack(side="right", fill="y")
        self.preview_box.config(yscrollcommand=scrollbar.set)
        self.chk_preview_var = tk.IntVar(value=1)
        chk_frame = tk.Frame(right_panel, bg=COLORS["glass"])
        chk_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        chk = tk.Checkbutton(chk_frame, text="Show preview on file load",
                            variable=self.chk_preview_var,
                            font=("Segoe UI", 10),
                            bg=COLORS["glass"], fg=COLORS["text_secondary"],
                            selectcolor=COLORS["input_bg"],
                            activebackground=COLORS["glass"],
                            activeforeground=COLORS["text_secondary"])
        chk.pack(anchor="w")

    def browse_file(self):
        path = filedialog.askopenfilename(
            title="Select Excel or CSV file",
            filetypes=[("Excel Files", "*.xlsx *.xls"), ("CSV Files", "*.csv"), ("All files", "*.*")]
        )
        if path:
            display_path = path if len(path) < 45 else "..." + path[-42:]
            self.file_var.set(display_path)
            self.full_file_path = path
            self.preview_box.delete(0, tk.END)
            self.status_var.set("✓ File selected successfully")
            if self.chk_preview_var.get():
                try:
                    df = detect_header_and_read(path)
                    col = find_style_column(df)
                    if col:
                        sample = df[col].dropna().astype(str).unique()[:50]
                        for s in sample:
                            self.preview_box.insert(tk.END, f"  📁 {sanitize_folder_name(s)}")
                except Exception:
                    pass

    def clear_file(self):
        self.file_var.set("No file selected")
        self.full_file_path = None
        self.preview_box.delete(0, tk.END)
        self.status_var.set("File cleared")

    def browse_output(self):
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            display_path = path if len(path) < 45 else "..." + path[-42:]
            self.out_var.set(display_path)
            self.full_output_path = path
            self.status_var.set("✓ Output folder selected")

    def create_action(self):
        filep = getattr(self, 'full_file_path', None)
        outp = getattr(self, 'full_output_path', None)
        
        if not filep or "No file" in self.file_var.get():
            messagebox.showerror("Missing File", "Please select an Excel or CSV file first.")
            return
        if not outp or "No folder" in self.out_var.get():
            messagebox.showerror("Missing Folder", "Please select an output folder first.")
            return
        
        try:
            self.status_var.set("⏳ Reading file...")
            self.root.update_idletasks()
            
            df = detect_header_and_read(filep)
            col = find_style_column(df)
            
            if col is None:
                messagebox.showerror("Error", "Could not find a column containing 'style' in the file.")
                self.status_var.set("✗ Failed - no style column found")
                return
            self.preview_box.delete(0, tk.END)
            if self.chk_preview_var.get():
                sample = df[col].dropna().astype(str).unique()[:100]
                for s in sample:
                    self.preview_box.insert(tk.END, f"  📁 {sanitize_folder_name(s)}")
            
            self.status_var.set("⏳ Creating folders...")
            self.root.update_idletasks()
            
            count = create_folders_from_df(df, outp)
            
            self.status_var.set(f"✓ Successfully created {count} folders")
            messagebox.showinfo("Success! 🎉", f"Created {count} folders in:\n{outp}")
            
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.status_var.set("✗ Error occurred")

if __name__ == "__main__":
    if sys.platform != "win32":
        print("This application requires Windows.")
        sys.exit(1)

    root = tk.Tk()
    app = ModernAcrylicApp(root)
    root.mainloop()
