"""Something that cannot be done, together with the sentence for the user."""


class Refused(Exception):
    def __init__(self, words, why=''):
        super().__init__(words)
        self.why = why   # a short name for whoever has words of their own for it: 'voice' when yours is not known yet
