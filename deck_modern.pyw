"""Tablet Deck desktop app. Keep it in the same folder as tablet_deck.py.
Run: py deck_modern.pyw
"""
import base64, io, json, os, queue, sys, threading, urllib.request
from tkinter import messagebox, filedialog

if sys.stdout is None:
    sys.stdout = sys.stderr = open(os.devnull, "w")
try:
    import customtkinter as ctk
    import tablet_deck as td
except ImportError as e:
    messagebox.showerror("Tablet Deck", f"Missing package: {e}")
    sys.exit()

PIN_FILE = os.path.join(os.path.dirname(td.CONFIG), "pin.txt")
if os.path.exists(PIN_FILE):
    with open(PIN_FILE) as f:
        td.PIN = f.read().strip()
else:
    with open(PIN_FILE, "w") as f:
        f.write(td.PIN)

TYPES = {"Single key": "key", "Hotkey": "hotkey", "Website": "url",
         "Open program": "run", "Type text": "text", "Toggle mic": "mic", "Multi action": "multi",
         "Audio output": "output", "Power": "power", "RAM temizle": "boost"}
HINTS = {"key": "playpause, volumeup, f5", "hotkey": "ctrl+shift+esc",
         "url": "https://google.com", "run": "use “Choose program”",
         "text": "Text to type (plain ASCII only)", "mic": "Value: toggle", "multi": "Pick the steps in the “Multi action” window",
         "output": "Value: next", "power": "sleep, restart, shutdown, later, cancel",
         "boost": "Value: pcmanager"}

# (icon, name, type, value)
PRESETS = {
    "Sound and media": [("🎙️", "Microphone", "mic", "toggle"), ("🔇", "Mute", "key", "volumemute"),
        ("🔊", "Volume up", "key", "volumeup"), ("🔉", "Volume down", "key", "volumedown"),
        ("⏯️", "Play / Pause", "key", "playpause"), ("⏭️", "Next", "key", "nexttrack"),
        ("⏮️", "Previous", "key", "prevtrack")],
    "Apps": [("🎮", "Steam", "url", "steam://open/main"), ("💬", "Discord", "url", "discord://"),
        ("🎵", "Spotify", "url", "spotify:"), ("📝", "Notepad", "run", "notepad"),
        ("🧮", "Calculator", "run", "calc"), ("📁", "Files", "run", "explorer")],
    "Windows": [("🖥️", "Desktop", "hotkey", ["win", "d"]), ("✂️", "Snip", "hotkey", ["win", "shift", "s"]),
        ("📸", "Screenshot", "hotkey", ["win", "printscreen"]), ("⏺️", "Screen record", "hotkey", ["win", "alt", "r"]),
        ("📊", "Task manager", "hotkey", ["ctrl", "shift", "esc"]),
        ("🔒", "Lock", "run", "rundll32.exe user32.dll,LockWorkStation"),
        ("📋", "Paste", "hotkey", ["ctrl", "v"]), ("📄", "Copy", "hotkey", ["ctrl", "c"])],
    "Sites": [("📺", "YouTube", "url", "https://youtube.com"), ("💜", "Twitch", "url", "https://twitch.tv"),
        ("✉️", "Gmail", "url", "https://mail.google.com"), ("🔎", "Google", "url", "https://google.com")],
}

PRESETS["Sound and media"].append(("🎧", "Audio output", "output", "next"))
PRESETS["Windows"].append(("🚀", "RAM temizle", "boost", "pcmanager"))
PRESETS["Power"] = [("🌙", "Sleep", "power", "sleep"), ("🔁", "Restart", "power", "restart"),
    ("⏻", "Shut down", "power", "shutdown"), ("⏲️", "Shut down in 1 h", "power", "later"),
    ("✋", "Cancel shutdown", "power", "cancel")]

def web(items):
    return [(i, n, "url", "https://" + u) for i, n, u in items]

def keys(items):
    return [(i, n, "hotkey", k.split("+")) for i, n, k in items]

PRESETS["Social"] = web([("💬","WhatsApp","web.whatsapp.com"), ("✈️","Telegram","web.telegram.org"),
    ("📷","Instagram","instagram.com"), ("📘","Facebook","facebook.com"), ("✖️","X","x.com"),
    ("🎬","TikTok","tiktok.com"), ("👽","Reddit","reddit.com"), ("💼","LinkedIn","linkedin.com")])
PRESETS["Entertainment"] = web([("🍿","Netflix","netflix.com"), ("📦","Prime Video","primevideo.com"),
    ("🏰","Disney+","disneyplus.com"), ("🎶","YouTube Music","music.youtube.com"),
    ("🟢","Kick","kick.com"), ("☁️","SoundCloud","soundcloud.com")])
PRESETS["Work and AI"] = web([("📹","Zoom","zoom.us"), ("👥","Teams","teams.microsoft.com"),
    ("📅","Calendar","calendar.google.com"), ("🗂️","Drive","drive.google.com"), ("🤖","ChatGPT","chatgpt.com"),
    ("✴️","Claude","claude.ai"), ("✨","Gemini","gemini.google.com"), ("🐙","GitHub","github.com"),
    ("🎨","Canva","canva.com"), ("🌐","Translate","translate.google.com")])
PRESETS["Shortcuts"] = keys([("↩️","Undo","ctrl+z"), ("💾","Save","ctrl+s"), ("🔍","Find","ctrl+f"),
    ("➕","New tab","ctrl+t"), ("❌","Close tab","ctrl+w"), ("♻️","Reopen tab","ctrl+shift+t"),
    ("🔄","Refresh","f5"), ("⛶","Full screen","f11"), ("🔀","Switch window","alt+tab"),
    ("🚪","Close program","alt+f4"), ("😀","Emoji","win+."), ("⚙️","Settings","win+i")])

SITES = {"Steam": "steampowered.com", "Discord": "discord.com", "Spotify": "spotify.com"}

def data_uri(source):
    from PIL import Image
    img = Image.open(source).convert("RGBA")
    img.thumbnail((128, 128))
    out = io.BytesIO()
    img.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()

def site_logo(domain):
    try:
        url = "https://www.google.com/s2/favicons?sz=128&domain=" + domain
        with urllib.request.urlopen(url, timeout=4) as r:
            return data_uri(io.BytesIO(r.read()))
    except Exception:
        return ""  # keep the emoji if the logo can't be fetched

def picture(uri):
    from PIL import Image
    img = Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1])))
    return ctk.CTkImage(img, size=(30, 30))

logo = ""

base_act = td.act

def act(b):
    if b["type"] != "mic":
        return base_act(b)
    mic = td.endpoint(True)
    mic.SetMute(not mic.GetMute(), None)

td.act = act
TILE, ACCENT, FONT = "#14161b", "#4b3fc4", "Segoe UI"

# already running in the background: open its window and exit
try:
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    direct.open(f"http://127.0.0.1:{td.PORT}/show", timeout=1).close()
    sys.exit()
except OSError:
    pass

ctk.set_appearance_mode("dark")
root = ctk.CTk()
root.title("Tablet Deck")
root.configure(fg_color="#07080a")
root.geometry("900x560")
root.minsize(900, 520)
try:
    server = td.ThreadingHTTPServer(("0.0.0.0", td.PORT), td.Handler)
except OSError as e:
    messagebox.showerror("Tablet Deck", f"Server could not start: {e}")
    sys.exit()
threading.Thread(target=server.serve_forever, daemon=True).start()

buttons = td.load()
current = None  # selected button; None = new button
editing = False  # is the panel open for a new button

root.grid_columnconfigure(0, weight=1)
root.grid_rowconfigure(1, weight=1)

top = ctk.CTkFrame(root, corner_radius=0, height=56)
top.grid(row=0, column=0, columnspan=2, sticky="ew")
ctk.CTkLabel(top, text="Tablet Deck", font=(FONT, 20, "bold")).pack(side="left", padx=20, pady=14)
ctk.CTkLabel(top, text=f"http://{td.local_ip()}:{td.PORT}    PIN {td.PIN}",
             font=(FONT, 14)).pack(side="right", padx=20)

deck = ctk.CTkScrollableFrame(root, fg_color="transparent")
deck.grid(row=1, column=0, sticky="nsew", padx=12, pady=(52, 12))
tabs = ctk.CTkSegmentedButton(root, command=lambda p: show_page(p), selected_color=ACCENT)
tabs.grid(row=1, column=0, sticky="nw", padx=8, pady=12)
panel = ctk.CTkScrollableFrame(root, width=216, corner_radius=14, fg_color="#0e1014")
panel.grid(row=1, column=1, sticky="ns", padx=(0, 16), pady=16)

ctk.CTkButton(panel, text="✕ Close", width=70, height=24, fg_color="transparent",
              command=lambda: select(None)).pack(anchor="e")

def field(title, widget):
    ctk.CTkLabel(panel, text=title, font=(FONT, 12)).pack(anchor="w", padx=8, pady=(8, 0))
    widget.pack(padx=8)
    return widget

name = field("Name", ctk.CTkEntry(panel, width=200))
icon = field("Icon (Windows key + period)", ctk.CTkEntry(panel, width=200))
kind = field("Type", ctk.CTkOptionMenu(panel, width=200, values=list(TYPES), fg_color=TILE,
             command=lambda k: hint.configure(text=HINTS[TYPES[k]])))
value = field("Value", ctk.CTkEntry(panel, width=200))
hint = ctk.CTkLabel(panel, text=HINTS["key"], text_color="gray", font=(FONT, 11))
hint.pack(anchor="w", padx=8)

def fill(entry, text):
    entry.delete(0, "end")
    entry.insert(0, text)

def set_kind(k):
    kind.set(k)
    hint.configure(text=HINTS[TYPES[k]])

def select(i):
    global current, logo, editing
    editing = False
    current = i
    b = buttons[i] if i is not None else {"label": "", "icon": "⭐", "type": "key", "value": ""}
    logo = b.get("image", "")
    fill(name, b["label"])
    fill(icon, b["icon"])
    set_kind(next(k for k, v in TYPES.items() if v == b["type"]))
    fill(value, "+".join(b["value"]) if b["type"] == "hotkey" else
         f'{len(b["value"])} steps' if b["type"] == "multi" else b["value"])
    panel.grid_remove() if i is None else panel.grid()
    draw()

def add_preset(win, preset):
    icon_, label_, type_, value_ = preset
    domain = SITES.get(label_) or (value_.split("//")[1] if str(value_).startswith("https://") else "")
    buttons.append({"label": label_, "icon": icon_, "type": type_, "value": value_,
                    "image": site_logo(domain) if domain else "", "page": view})
    write()
    win.destroy()
    select(len(buttons) - 1)

def custom(win):
    win.destroy()
    global editing
    select(None)
    editing = True
    panel.grid()
    draw()
    name.focus()

def open_multi(parent):
    parent.destroy()
    win = ctk.CTkToplevel(root)
    win.title("Multi action")
    win.geometry("420x560")
    win.transient(root)
    win.after(150, win.grab_set)
    title = ctk.CTkEntry(win, width=360, placeholder_text="Name (e.g. Game mode)")
    title.pack(pady=(12, 4))
    count = ctk.CTkLabel(win, text="Tick in the order to run")
    count.pack()
    frame = ctk.CTkScrollableFrame(win, width=360, height=340)
    frame.pack(fill="both", expand=True, padx=12)
    chosen, boxes = [], []

    def toggle(b, box):
        chosen.append((b, box)) if box.get() else chosen.remove((b, box))
        for _, c in boxes:
            c[1].configure(text=c[0])
        for n, (_, c) in enumerate(chosen, 1):
            c.configure(text=f"{n}. {c.cget('text')}")

    for b in [x for x in buttons if x["type"] not in ("multi", "power")]:
        text = f'{b["icon"]}  {b["label"]}  ({b.get("page", "General")})'
        box = ctk.CTkCheckBox(frame, text=text)
        box.configure(command=lambda b=b, box=box: toggle(b, box))
        box.pack(anchor="w", pady=4)
        boxes.append((b, (text, box)))
    level = ctk.CTkEntry(win, width=360, placeholder_text="Volume at the end, 0-100 (optional)")
    level.pack(pady=8)

    def create():
        steps = [{"type": b["type"], "value": b["value"]} for b, _ in chosen]
        v = level.get().strip()
        if v:
            if not v.isdecimal() or int(v) > 100:
                return messagebox.showwarning("Volume", "Enter a number from 0 to 100.", parent=win)
            steps.append({"type": "volume", "value": int(v)})
        if not (title.get().strip() and steps):
            return messagebox.showwarning("Missing info", "Enter a name and pick at least one step.", parent=win)
        add_preset(win, ("⚡", title.get().strip(), "multi", steps))

    action("Create", create, ACCENT, win).pack(pady=(0, 12))

def open_picker():
    win = ctk.CTkToplevel(root)
    win.title("Add button")
    win.geometry("680x520")
    win.transient(root)
    win.after(150, win.grab_set)
    tabs = ctk.CTkTabview(win)
    tabs.pack(fill="both", expand=True, padx=12, pady=(4, 8))
    for title, items in PRESETS.items():
        tab = ctk.CTkScrollableFrame(tabs.add(title), fg_color="transparent")
        tab.pack(fill="both", expand=True)
        tab.grid_columnconfigure((0, 1), weight=1)
        for n, p in enumerate(items):
            action(f"{p[0]}  {p[1]}", lambda p=p: add_preset(win, p), TILE, tab, 220
                   ).grid(row=n // 2, column=n % 2, padx=4, pady=4)
    action("⚡ Create multi action", lambda: open_multi(win), ACCENT, win).pack(pady=(0, 6))
    action("Custom button", lambda: custom(win), ACCENT, win).pack(pady=(0, 12))

view = "General"

def page_names():
    return list(dict.fromkeys([b.get("page", "General") for b in buttons] + [view]))

def show_page(p):
    global view
    if p == "＋ Page":
        p = (ctk.CTkInputDialog(title="New page", text="Page name (e.g. Game)").get_input() or "").strip() or view
    view = p
    select(None)

def emoji_picture(char):
    char = "➕" if char == "＋" else char  # the font has no full-width plus
    try:
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype("seguiemj.ttf", 72)
        img = Image.new("RGBA", (110, 110))
        ImageDraw.Draw(img).text((55, 55), char, font=font, anchor="mm", embedded_color=True)
        return ctk.CTkImage(img.crop(img.getbbox()), size=(30, 30))
    except Exception:
        return None

def draw():
    tabs.configure(values=page_names() + ["＋ Page"])
    tabs.set(view)
    columns = 5 if current is not None or editing else 8
    for w in deck.winfo_children():
        w.destroy()
    shown = [(i, b) for i, b in enumerate(buttons) if b.get("page", "General") == view]
    for n, (i, b) in enumerate(shown + [(len(buttons), {"icon": "＋", "label": "New"})]):
        new = i == len(buttons)
        chosen = current == (None if new else i)
        art = picture(b["image"]) if b.get("image") else emoji_picture(b["icon"])
        text = b["label"] if art else f'{b["icon"]}\n{b["label"]}'
        if len(b["label"]) > 13:
            text = text.replace(b["label"], b["label"][:12] + "…")
        ctk.CTkButton(deck, text=text, image=art, compound="top", width=96, height=88,
                      corner_radius=14, font=(FONT, 12), fg_color=ACCENT if chosen else TILE,
                      hover_color="#252936", command=open_picker if new else lambda i=i: select(i)
                      ).grid(row=n // columns, column=n % columns, padx=4, pady=4)

def write():
    with open(td.CONFIG, "w", encoding="utf-8") as f:
        json.dump(buttons, f, ensure_ascii=False, indent=2)

def save():
    t, v = TYPES[kind.get()], value.get()
    if not (name.get() and v):
        return messagebox.showwarning("Missing info", "Fill in the name and value.")
    if t == "multi":
        if current is None or buttons[current]["type"] != "multi":
            return messagebox.showwarning("Multi action", "Create it in the “Multi action” window first.")
        v = buttons[current]["value"]
    allowed = {"boost": ["pcmanager"], "output": ["next"], "power": ["sleep", "restart", "shutdown", "later", "cancel"]}
    if t in allowed and v not in allowed[t]:
        return messagebox.showwarning("Invalid value", "Example: " + HINTS[t])
    if t in ("key", "hotkey"):
        keys = [k.strip().lower() for k in v.split("+")]
        if any(k not in td.pyautogui.KEYBOARD_KEYS for k in keys) or (t == "key" and len(keys) > 1):
            return messagebox.showwarning("Invalid key", "Example: " + HINTS[t])
        v = keys if t == "hotkey" else keys[0]
    image = logo or (site_logo(v.split("//")[-1].split("/")[0]) if t == "url" and v.startswith("http") else "")
    b = {"label": name.get(), "icon": icon.get(), "type": t, "value": v, "image": image, "page": view}
    if current is None:
        buttons.append(b)
    else:
        buttons[current] = b
    write()
    select(len(buttons) - 1 if current is None else current)

def delete():
    if current is not None and messagebox.askyesno("Delete", "Delete this button?"):
        buttons.pop(current)
        write()
        select(None)

def move(step):
    same = [i for i, b in enumerate(buttons) if b.get("page", "General") == view]
    if current in same and 0 <= same.index(current) + step < len(same):
        j = same[same.index(current) + step]
        buttons[current], buttons[j] = buttons[j], buttons[current]
        write()
        select(j)

def browse():
    path = filedialog.askopenfilename(filetypes=[("Program", "*.exe *.bat *.lnk"), ("All files", "*.*")])
    if path:
        set_kind("Open program")
        fill(value, f'"{os.path.normpath(path)}"')

def action(text, cmd, color=TILE, parent=panel, width=200):
    return ctk.CTkButton(parent, text=text, command=cmd, fg_color=color, width=width, height=28)

def choose_logo():
    global logo
    path = filedialog.askopenfilename(filetypes=[("Image", "*.png *.jpg *.jpeg *.ico *.webp *.bmp")])
    if path:
        logo = data_uri(path)
        messagebox.showinfo("Logo", "Logo selected. Press Save.")

def clear_logo():
    global logo
    logo = ""

action("Choose logo (image)", choose_logo).pack(pady=(10, 4))
action("Remove logo", clear_logo).pack(pady=4)
action("Choose program", browse).pack(pady=4)
action("Save", save, ACCENT).pack(pady=4)
row = ctk.CTkFrame(panel, fg_color="transparent")
row.pack(pady=4)
for text, cmd in [("◀ Back", lambda: move(-1)), ("Next ▶", lambda: move(1)), ("Delete", delete)]:
    action(text, cmd, "#8a3b3b" if text == "Delete" else TILE, row, 62).pack(side="left", padx=3)

def show_qr():
    try:
        import qrcode
    except ImportError:
        return messagebox.showwarning("QR", "First run: py -m pip install qrcode pillow")
    img = qrcode.make(f"http://{td.local_ip()}:{td.PORT}/#{td.PIN}").get_image().convert("RGB")
    win = ctk.CTkToplevel(root)
    win.title("Scan with your tablet")
    win.transient(root)
    ctk.CTkLabel(win, text="", image=ctk.CTkImage(img, size=(300, 300))).pack(padx=20, pady=20)

STARTUP = os.path.join(os.environ.get("APPDATA", ""),
                       r"Microsoft\Windows\Start Menu\Programs\Startup", "TabletDeck.bat")

def toggle_startup():
    if not auto.get():
        if os.path.exists(STARTUP):
            os.remove(STARTUP)
        return
    if getattr(sys, "frozen", False):
        command = f'"{sys.executable}"'
    else:
        python = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        command = f'"{python}" "{os.path.abspath(__file__)}"'
    with open(STARTUP, "w", encoding="utf-8") as f:
        f.write(f'@echo off\nchcp 65001 >nul\nstart "" {command}\n')

auto = ctk.BooleanVar(value=os.path.exists(STARTUP))
ctk.CTkButton(top, text="QR code", width=90, fg_color=ACCENT, command=show_qr).pack(side="right")
ctk.CTkCheckBox(top, text="Start with Windows", variable=auto,
                command=toggle_startup).pack(side="right", padx=16)

requests = queue.Queue()  # tray icon and server run on other threads
td.show_window = lambda: requests.put("open")

def show():
    root.deiconify()
    root.lift()
    root.attributes("-topmost", True)
    root.after(200, lambda: root.attributes("-topmost", False))
    root.focus_force()

def poll():
    while not requests.empty():
        what = requests.get()
        if what == "quit":
            tray.stop()
            root.destroy()
            return
        show()
        if what == "qr":
            show_qr()
    root.after(200, poll)

def start_tray():
    import pystray
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (64, 64))
    pen = ImageDraw.Draw(img)
    pen.rounded_rectangle((0, 0, 63, 63), 14, fill="#6d5dfc")
    for x in (12, 36):
        for y in (12, 36):
            pen.rounded_rectangle((x, y, x + 16, y + 16), 4, fill="white")
    menu = pystray.Menu(
        pystray.MenuItem("Open", lambda *_: requests.put("open"), default=True),
        pystray.MenuItem("QR code", lambda *_: requests.put("qr")),
        pystray.MenuItem("Quit", lambda *_: requests.put("quit")))
    icon_ = pystray.Icon("TabletDeck", img, "Tablet Deck", menu)
    icon_.run_detached()
    return icon_

select(None)
try:
    tray = start_tray()
    root.protocol("WM_DELETE_WINDOW", root.withdraw)  # X hides the window instead of closing
    root.withdraw()
    poll()
except Exception as e:  # if the tray icon fails, show the window normally
    messagebox.showwarning("Tablet Deck", f"Could not create tray icon: {e}")
root.mainloop()
