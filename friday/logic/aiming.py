"""Where your words go. A target is the number of a window, as Windows counts them, or the name of a terminal in the app, a text. Windows need to be in front and get real key presses; terminals do not."""
from friday.outside import aim, state, window


class Aiming:
    """A part of `Listener`, which holds everything that is shared with the other parts."""

    def looking_at(self):
        """The Claude Code before your eyes, or None. Only there can a key that you press be meant for it."""
        number = aim.looked_at()
        if number is None:
            return window.claude_window()
        return number if number and aim.claude(number) else None

    def within_reach(self):
        """The Claude Code that you see, or the terminal you talked to last, while you look at something without Claude. On the page with the terminals only the one you see counts."""
        if aim.looked_at() is not None:
            return self.looking_at()
        return window.claude_window() or (self.target if self.in_a_terminal(self.target) and self.config['any_window'] and aim.claude(self.target) else None)

    @staticmethod
    def in_a_terminal(target):
        return isinstance(target, str)

    def bring(self, preferred):
        """Makes a Claude Code ready for you: the one you talked to last, or else another. Returns which one, or None."""
        if self.in_a_terminal(preferred) and aim.claude(preferred):
            return preferred
        return window.go_to_claude(None if self.in_a_terminal(preferred) else preferred) or aim.any_with_claude()

    def choose_target(self):
        """Where the message that begins now goes. Returns whether you called from somewhere else."""
        before, self.target = self.target, self.within_reach()
        elsewhere = self.in_a_terminal(self.target) and aim.looked_at() is None
        if not self.target and self.config['any_window'] and aim.looked_at() is None and not state.open_questions(('shown',)):
            self.target = self.bring(before)
            elsewhere = bool(self.target)
            state.log('brought Claude Code to the front' if self.target else 'no Claude Code window could be opened')
        if self.target:
            state.write_atomic(state.AIMED, self.target if self.in_a_terminal(self.target) else '')   # the page says there where your words go
        return elsewhere

    # Keys

    def press(self, target, *key):
        return aim.press(target, *(key or (window.VK_SPACE,))) if self.in_a_terminal(target) else window.press(*key)

    def write(self, target, text):
        return aim.write(target, text) if self.in_a_terminal(target) else window.type_text(text)

    def press_stop(self, target):
        return self.press(target, window.VK_ESCAPE)

    def press_send_now(self, target):
        return aim.send_now(target) if self.in_a_terminal(target) else window.press_with_control('X', 'S')

    # Whose program is it

    def belongs_to(self, target, program):
        return aim.belongs_to(target, program) if self.in_a_terminal(target) else window.belongs_to(target, program)

    def holds(self, target, claude):
        return aim.holds(target, claude) if self.in_a_terminal(target) else window.holds(target, claude)
