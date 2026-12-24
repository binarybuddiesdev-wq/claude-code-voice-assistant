"""The recording sign: a small strip above the taskbar, there only while Friday hears you or has something to say about it.
It never takes the keyboard away from Claude Code."""
import ctypes
import threading
import time
import tkinter

from friday import state

BLUE, WHITE, SOFT, RED, FAINT = '#0b1a8c', '#ffffff', '#c3cbff', '#ff4d4d', '#33409f'
WIDTH, HEIGHT, ABOVE_TASKBAR, BARS = 430, 56, 64, 12
NO_ACTIVATE, TOOL_WINDOW = 0x08000000, 0x00000080
HIDE, SHOW_WITHOUT_KEYBOARD = 0, 8
SHARP = ctypes.c_void_p(-4)   # this thread draws in real pixels, so that Windows does not enlarge a small picture
NOTES = {
    'writing': 'Writing your words…', 'not_caught': 'I heard no words. Speak while REC is on.', 'go_ahead': 'I heard only my name. Go on.',
    'not_known': 'I am not sure that was you.', 'window_changed': 'The window changed. Say it once more.',
    'answer_first': 'Answer the question on the screen first.', 'open_claude': 'Open Claude Code, then call me again.',
}


class Sign:
    """`look` gives ('listening', loudness, whether speech is heard), or None. Used from other threads: note, offer, taken."""

    def __init__(self, look, wanted):
        self.look, self.wanted = look, wanted
        self.words, self.until, self.offered, self.clicked = '', 0.0, 0.0, False

    def note(self, kind, seconds=5):
        self.words, self.until = NOTES.get(kind, ''), time.monotonic() + seconds

    def offer(self, seconds):
        self.clicked, self.offered = False, time.monotonic() + seconds

    def withdraw(self):
        self.clicked, self.offered = False, 0.0

    def taken(self):
        """Whether you clicked "Send it" since the last time this was asked."""
        clicked, self.clicked = self.clicked, False
        return clicked

    def now(self):
        """What to show as (recording, words, loudness, button), or None for nothing."""
        if not self.wanted():
            return None
        time_now, look = time.monotonic(), self.look()
        button = time_now < self.offered
        if look:
            return True, 'I hear you' if look[2] else 'Speak now', look[1], button
        if button:
            return False, NOTES['not_known'], 0.0, True
        return (False, self.words, 0.0, False) if self.words and time_now < self.until else None

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            ctypes.windll.user32.SetThreadDpiAwarenessContext(SHARP)
            self.window = tkinter.Tk()
            self.size = size = self.window.winfo_fpixels('1i') / 96
            self.window.withdraw()
            self.window.overrideredirect(True)
            self.window.attributes('-topmost', True)
            self.canvas = tkinter.Canvas(self.window, width=WIDTH * size, height=HEIGHT * size, bg=BLUE, highlightthickness=0)
            self.canvas.pack()
            self.canvas.tag_bind('button', '<Button-1>', self.click)
            self.canvas.tag_bind('button', '<Enter>', lambda _: self.canvas.configure(cursor='hand2'))
            self.canvas.tag_bind('button', '<Leave>', lambda _: self.canvas.configure(cursor=''))
            self.prepare()
            self.shown, self.levels = False, [0.0] * BARS
            self.refresh()
            self.window.mainloop()
        except Exception as error:   # Friday works without it
            state.log(f'no recording sign: {error!r}')

    def click(self, _event):
        self.offered, self.clicked = 0.0, True

    def refresh(self):
        look = self.now()
        if look:
            self.draw(*look)
        if bool(look) != self.shown:
            self.shown = bool(look)
            self.appear() if look else ctypes.windll.user32.ShowWindow(self.handle, HIDE)
        self.window.after(60 if look else 120, self.refresh)

    def prepare(self):
        """Tk gives a window the keyboard when it shows it. So Tk shows it once, unseen, before you use it; from then on only Windows does."""
        user32 = ctypes.windll.user32
        user32.GetParent.restype = user32.GetForegroundWindow.restype = ctypes.c_void_p
        user32.GetParent.argtypes = user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
        user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        user32.GetWindowLongW.argtypes, user32.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int], [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
        before = user32.GetForegroundWindow()
        self.window.attributes('-alpha', 0.0)
        self.window.update_idletasks()
        self.handle = user32.GetParent(self.window.winfo_id()) or self.window.winfo_id()
        user32.SetWindowLongW(self.handle, -20, user32.GetWindowLongW(self.handle, -20) | NO_ACTIVATE | TOOL_WINDOW)
        self.window.deiconify()
        self.window.update()
        if before and user32.GetForegroundWindow() != before:
            user32.SetForegroundWindow(before)
        user32.ShowWindow(self.handle, HIDE)
        user32.SetWindowLongW(self.handle, -20, user32.GetWindowLongW(self.handle, -20) | NO_ACTIVATE | TOOL_WINDOW)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(self.handle), 33, ctypes.byref(ctypes.c_int(2)), 4)   # round corners
        self.window.attributes('-alpha', 1.0)

    def appear(self):
        size = self.size
        x = (self.window.winfo_screenwidth() - WIDTH * size) / 2
        y = self.window.winfo_screenheight() - (HEIGHT + ABOVE_TASKBAR) * size
        self.window.geometry(f'+{int(x)}+{int(y)}')
        self.window.update_idletasks()
        ctypes.windll.user32.ShowWindow(self.handle, SHOW_WITHOUT_KEYBOARD)
        self.window.attributes('-topmost', True)

    def draw(self, recording, words, level, button):
        size, canvas, middle = self.size, self.canvas, HEIGHT / 2
        canvas.delete('all')

        def text(x, content, colour, weight='normal', points=11, **more):
            canvas.create_text(x * size, middle * size, text=content, fill=colour, font=('Segoe UI', points, weight), **{'anchor': 'w', **more})
        if recording:
            dot = RED if time.monotonic() % 1 < 0.65 else FAINT
            canvas.create_oval(18 * size, (middle - 6) * size, 30 * size, (middle + 6) * size, fill=dot, outline='')
            text(38, 'REC', WHITE, 'bold')
            text(80, words, SOFT)
            self.levels = [*self.levels[1:], level]
            for number, height in enumerate(self.levels):
                x, half = 168 + number * 9, 2 + 16 * min(1.0, height * 2.5)
                canvas.create_rectangle(x * size, (middle - half) * size, (x + 4) * size, (middle + half) * size, fill=WHITE, outline='')
        else:
            text(18, words, WHITE)
        if button:
            canvas.create_rectangle((WIDTH - 142) * size, 11 * size, (WIDTH - 12) * size, (HEIGHT - 11) * size, fill=WHITE, outline='', tags='button')
            text(WIDTH - 77, 'It was me, send', BLUE, 'bold', 10, anchor='center', tags='button')
