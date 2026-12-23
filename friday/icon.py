"""A small dot in the corner of the screen that shows what Friday is doing. Click: stop talking, or pause / resume.
Right click: the settings window."""
import ctypes
import subprocess
import sys
import threading
import tkinter

from friday import state

LOOKS = {   # mood: (colour, words)
    'paused': ('#6b7280', 'paused'), 'sleeping': ('#475569', ''), 'listening': ('#22c55e', 'listening'),
    'thinking': ('#3b82f6', 'thinking'), 'speaking': ('#a855f7', 'speaking'),
}
BACKGROUND, PLACE = '#111827', state.HOME / 'icon-place.txt'
NO_ACTIVATE, TOOL_WINDOW = 0x08000000, 0x00000080


def open_settings():
    subprocess.Popen([sys.executable, '-m', 'friday.settings'], cwd=state.ROOT, close_fds=True)


class Icon:
    def __init__(self, mood, clicked, wanted):
        self.mood, self.clicked, self.wanted, self.shown = mood, clicked, wanted, None
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            self.window = tkinter.Tk()
            self.window.withdraw()
            self.window.overrideredirect(True)
            self.window.attributes('-topmost', True, '-alpha', 0.9)
            self.window.configure(bg=BACKGROUND)
            self.dot = tkinter.Label(self.window, text='●', font=('Segoe UI', 13), bg=BACKGROUND, padx=6)
            self.words = tkinter.Label(self.window, font=('Segoe UI', 9), fg='#e5e7eb', bg=BACKGROUND, padx=6)
            self.dot.pack(side='left')
            for part in (self.window, self.dot, self.words):
                part.bind('<Button-1>', self.press)
                part.bind('<B1-Motion>', self.drag)
                part.bind('<ButtonRelease-1>', self.release)
                part.bind('<Button-3>', lambda _: open_settings())
            self.window.update_idletasks()
            self.keep_focus_elsewhere()
            self.place()
            self.refresh()
            self.window.mainloop()
        except Exception as error:  # the assistant works without it
            state.log(f'no icon: {error!r}')

    def keep_focus_elsewhere(self):
        """A click must not take the keyboard away from Claude Code."""
        user32 = ctypes.windll.user32
        handle = user32.GetParent(self.window.winfo_id()) or self.window.winfo_id()
        user32.SetWindowLongW(handle, -20, user32.GetWindowLongW(handle, -20) | NO_ACTIVATE | TOOL_WINDOW)

    def place(self):
        width, height = self.window.winfo_screenwidth(), self.window.winfo_screenheight()
        try:
            x, y = (int(part) for part in PLACE.read_text().split())
        except (OSError, ValueError):
            x, y = width - 150, height - 100
        self.window.geometry(f'+{min(max(x, 0), width - 40)}+{min(max(y, 0), height - 40)}')

    def refresh(self):
        look = self.mood() if self.wanted() else None
        if look != self.shown:
            if look is None:
                self.window.withdraw()
            else:
                colour, words = LOOKS[look]
                self.dot.configure(fg=colour)
                self.words.configure(text=words)
                self.words.pack(side='left') if words else self.words.pack_forget()
                if self.shown is None:
                    self.window.deiconify()
                    self.keep_focus_elsewhere()
            self.shown = look
        self.window.after(150, self.refresh)

    def press(self, event):
        self.start, self.moved = (event.x_root - self.window.winfo_x(), event.y_root - self.window.winfo_y()), False
        self.origin = event.x_root, event.y_root

    def drag(self, event):
        self.moved |= abs(event.x_root - self.origin[0]) + abs(event.y_root - self.origin[1]) > 5
        if self.moved:
            self.window.geometry(f'+{event.x_root - self.start[0]}+{event.y_root - self.start[1]}')

    def release(self, _event):
        if self.moved:
            state.write_atomic(PLACE, f'{self.window.winfo_x()} {self.window.winfo_y()}')
        else:
            self.clicked()
