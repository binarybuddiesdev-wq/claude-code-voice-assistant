"""What people have saved must still open after every change. tests/old holds a locked backup as Friday wrote it on that day, made of made-up sounds and names.
Never make an old file again to get through: a file of a user cannot be made again either. After a change of a format add a new one beside it."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

OLD = Path(__file__).resolve().parent / 'old'
# Every setting has another value than the usual one, so a setting that is lost or renamed shows.
SETTINGS = {
    'wake_phrase': 'Hey Nova', 'also_called': ['Jarvis'], 'sensitivity': 'easy', 'listen_to': 'friends', 'group': True, 'end_silence_seconds': 5.0, 'smart_end': False, 'no_speech_seconds': 9.0,
    'conversation': False, 'follow_up_seconds': 20.0, 'language': 'hindi', 'voice': 'hi-IN-SwaraNeural', 'you_speak': 'hindi', 'speed': 10, 'speak_replies': 'always', 'any_window': False,
    'updates': False, 'send_now': False, 'on_it': False, 'voice_answers': False, 'alerts': False, 'widget': True, 'corner': 'left', 'on_top': False, 'material': 'paper', 'movement': 'calm',
    'text_size': 'large', 'quiet': True, 'quiet_from': '21:00', 'quiet_until': '06:30', 'learn': False, 'private': True, 'local_voice': True,
}
# On an empty computer of its own, with the real lock and the real ways to load each file.
OPEN_IT = '''
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from friday.logic import answers, backup, heard, style, tuning
from friday.outside import speaker, state, wake
count, _ = backup.restore(Path(sys.argv[2]), 'only made-up data')
people = speaker.load_owner('friends').people
print(json.dumps({'count': count, 'settings': state.load_config(), 'name': len(wake.load_templates()), 'learned': len(wake.load_learned()), 'names': sorted(wake.saved_names().values()),
                  'extra': wake.extra_name_file('Jarvis').exists(), 'people': {name: len(rows) for name, rows in people.items()}, 'tones': speaker.tones_known(),
                  'answers': [len(takes) for takes in answers.load()], 'heard': heard.words(), 'style': style.notes(), 'calls': tuning.load()['calls'], 'slack': tuning.load()['slack']}))
'''


class OldBackups(unittest.TestCase):
    def test_everything_in_them_still_opens(self):
        with tempfile.TemporaryDirectory() as home:
            done = subprocess.run([sys.executable, '-X', 'utf8', '-c', OPEN_IT, str(OLD.parent.parent), str(OLD / 'backup-2026-12-24.bin')], cwd=home, env={**os.environ, 'FRIDAY_HOME': home},
                                  capture_output=True, encoding='utf-8', timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        found = json.loads(done.stdout)
        self.assertEqual({name: found['settings'].get(name) for name in SETTINGS}, SETTINGS)
        del found['settings']
        self.assertEqual(found, {'count': 16, 'name': 2, 'learned': 1, 'names': ['Hey Nova', 'Jarvis'], 'extra': True, 'people': found['people'], 'tones': 1, 'answers': [2, 2],
                                 'heard': {'kanye hermi': 'can you hear me'}, 'style': ['likes short answers'], 'calls': [0.6], 'slack': 1.25})
        self.assertEqual(set(found['people']), {'me', 'Ravi'})


if __name__ == '__main__':
    unittest.main()
