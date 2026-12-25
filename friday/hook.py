"""What Claude Code starts at each prompt, answer and question. Only the door: the work is in logic/prompts.py. This file stays where it is, because its place stands in the settings of Claude Code."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from friday.logic import awake


def give(words, **_facts):
    """What stands here goes to Claude."""
    print(words)


def main():
    written = sys.stdin.buffer.read()   # always: Claude Code is still writing it
    if not awake.anybody():   # off: nothing more is loaded
        return
    from friday.logic import channel, prompts
    sys.stdout.reconfigure(encoding='utf-8')
    channel.told_to(give)
    prompts.answer(sys.argv[1], written)


if __name__ == '__main__':
    main()
