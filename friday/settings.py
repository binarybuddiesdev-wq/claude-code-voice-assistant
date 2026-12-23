"""A small settings window. Every button runs the same `friday` command that you could type."""
import ctypes
import subprocess
import sys
import threading
import tkinter
from tkinter import simpledialog, ttk

from friday import sarvam, state
from friday.languages import LANGUAGES

LISTEN = {'Only me': 'me', 'Me and my friends': 'friends', 'Everyone': 'everyone'}
WAKE = {'Easy': 'easy', 'Normal': 'normal', 'Strict': 'strict'}
SWITCHES = {   # setting: (words, command)
    'any_window': ('Open Claude Code when I call from another window', 'any-window'),
    'conversation': ('Keep listening after each reply', 'conversation'),
    'updates': ('Tell me news during long work', 'updates'),
    'alerts': ('Tell me when Claude needs me', 'alerts'),
    'voice_answers': ('Answer small permission questions by voice (teach me first)', 'voice-answers'),
    'icon': ('Show the dot on the screen', 'icon'),
    'private': ('Private mode: speech becomes text on this computer', 'private'),
}


def voices_of(language):
    """The voices that can be used now, by the name people know them by."""
    return {name.title(): name for name, voice in LANGUAGES[language]['voices'].items() if not sarvam.is_one(voice) or sarvam.KEY.exists()}


def voice_name(config):
    return next((name.title() for name, voice in LANGUAGES[config['language']]['voices'].items() if voice == config['voice']), '')


class Window:
    def __init__(self):
        self.window = tkinter.Tk()
        self.window.title('Friday settings')
        self.window.resizable(False, False)
        self.page = ttk.Frame(self.window, padding=16)
        self.page.grid()
        self.message = tkinter.StringVar(value='')
        self.shown_at, self.busy = None, False
        self.refresh()

    # What is on the page

    def fill(self):
        from friday import speaker, startup, wake
        for part in self.page.winfo_children():
            part.destroy()
        self.config, self.row, self.controls = state.load_config(), 0, []
        saved = [*wake.saved_names().values()]
        self.choice('Name', {name: name for name in dict.fromkeys([self.config['wake_phrase'], *saved])}, self.config['wake_phrase'], 'name')
        extra = self.config['also_called']
        self.line('', *([f'and {", ".join(extra)}'] if extra else []), ('New name', self.new_name), ('Add one', self.extra_name))
        self.choice('Language', {name.title(): name for name in LANGUAGES}, self.config['language'].title(), 'language')
        self.choice('Voice', voices_of(self.config['language']), voice_name(self.config), 'voice')
        self.line('Speed', ('Slower', lambda: self.run('speed', 'slower')), ('Normal', lambda: self.run('speed', 'normal')),
                  ('Faster', lambda: self.run('speed', 'faster')))
        self.choice('Listen to', LISTEN, next((words for words, value in LISTEN.items() if value == self.config['listen_to']), ''), 'listen')
        self.line('Voices', ('Learn mine again', lambda: self.run('me')), ('Add a friend', self.new_friend))
        for name in speaker.friends():
            self.line('', name, ('Forget', lambda name=name: self.run('forget', name)))
        self.choice('Wakes up', WAKE, self.config['sensitivity'].title(), 'sensitivity')
        for setting, (words, command) in SWITCHES.items():
            self.switch(words, self.config[setting], command)
        self.switch('Start with Windows', startup.enabled(), 'startup')
        self.line('', ('Teach my yes and no', lambda: self.run('answers')), ('Hear the voice', lambda: self.run('repeat')))
        ttk.Label(self.page, textvariable=self.message, wraplength=380, foreground='#475569').grid(
            row=self.row, column=0, columnspan=2, sticky='w', pady=(12, 0))

    def line(self, words, *parts):
        """`parts` are words to show, or (words, action) for a button."""
        ttk.Label(self.page, text=words).grid(row=self.row, column=0, sticky='w', padx=(0, 16), pady=4)
        together = ttk.Frame(self.page)
        together.grid(row=self.row, column=1, sticky='w', pady=4)
        for part in parts:
            if isinstance(part, str):
                control = ttk.Label(together, text=part)
            else:
                control = ttk.Button(together, text=part[0], command=part[1])
                self.controls.append(control)
            control.pack(side='left', padx=(0, 6))
        self.row += 1

    def choice(self, words, options, current, command):
        control = ttk.Combobox(self.page, values=list(options), state='readonly', width=22)
        control.set(current)
        control.bind('<<ComboboxSelected>>', lambda _: self.run(command, options[control.get()]))
        self.controls.append(control)
        ttk.Label(self.page, text=words).grid(row=self.row, column=0, sticky='w', padx=(0, 16), pady=4)
        control.grid(row=self.row, column=1, sticky='w', pady=4)
        self.row += 1

    def switch(self, words, on, command):
        value = tkinter.BooleanVar(value=on)
        control = ttk.Checkbutton(self.page, text=words, variable=value, command=lambda: self.run(command, 'on' if value.get() else 'off'))
        control.value = value   # otherwise it is forgotten and the box looks half-set
        self.controls.append(control)
        control.grid(row=self.row, column=0, columnspan=2, sticky='w', pady=2)
        self.row += 1

    def refresh(self):
        """Shows changes that were made by voice, too."""
        stamp = state.CONFIG.stat().st_mtime if state.CONFIG.exists() else 0
        if not self.busy and stamp != self.shown_at:
            self.shown_at = stamp
            self.fill()
        self.window.after(700, self.refresh)

    # What the buttons do

    def ask(self, title, question):
        return (simpledialog.askstring(title, question, parent=self.window) or '').strip()

    def new_name(self):
        if name := self.ask('New name', 'What should I be called? You will say it three times.'):
            self.run('name', name)

    def extra_name(self):
        if name := self.ask('One more name', 'What else should I answer to? You will say it three times.'):
            self.run('also', name)

    def new_friend(self):
        if name := self.ask('A friend', "Your friend's name? They will talk for 20 seconds."):
            self.run('friend', name)

    def run(self, *command):
        if self.busy:
            return
        self.busy = True
        for control in self.controls:
            control.state(['disabled'])
        self.message.set('One moment. If you hear me ask something, just answer.')
        threading.Thread(target=self.work, args=(command,), daemon=True).start()

    def work(self, command):
        done = subprocess.run([sys.executable.replace('pythonw', 'python'), '-m', 'friday', *command], cwd=state.ROOT, capture_output=True,
                              encoding='utf-8', stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        lines = (done.stderr if done.returncode else done.stdout).strip().splitlines()
        self.window.after(0, self.finished, lines[-1] if lines else 'Done.')

    def finished(self, words):
        self.busy, self.shown_at = False, None   # draws the page again
        self.message.set(words)


def main():
    ctypes.windll.shcore.SetProcessDpiAwareness(1)   # sharp letters on a high-resolution screen
    Window().window.mainloop()


if __name__ == '__main__':
    main()
