"""01.12: автокопия базы раз в день, 10 файлов по кругу, базу не трогает."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['KIVY_NO_ARGS'] = '1'
import main
import transfer


class DailyCopyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_base, self.old_file = main.BASE_PATH, main.DATA_FILE
        main.BASE_PATH, main.DATA_FILE = self.tmp.name, self.tmp.name + '/business_data.json'
        self.app = main.BusinessApp()
        main.App._running_app = self.app
        self.app.load_data()
        self.app.clients.append({'name': 'САША', 'debt': '1000', 'history': []})
        self.app.save_data()

    def tearDown(self):
        main.BASE_PATH, main.DATA_FILE = self.old_base, self.old_file
        self.tmp.cleanup()

    def test_once_per_day_and_rotation(self):
        base = self.tmp.name
        before = open(main.DATA_FILE, encoding='utf-8').read()
        p1 = transfer.daily_copy(self.app, base, today='2026-12-01')
        self.assertTrue(p1.endswith('Учёт_копия_01.json'))
        self.assertIsNone(transfer.daily_copy(self.app, base, today='2026-12-01'))   # тот же день — нет
        data = json.load(open(p1, encoding='utf-8'))
        self.assertTrue(any(c.get('name') == 'САША' for c in data['clients']))
        for k in range(2, 12):
            p = transfer.daily_copy(self.app, base, today=f'2026-12-{k:02d}')
        self.assertTrue(p.endswith('Учёт_копия_01.json'))                             # 11-я — снова первый
        self.assertEqual(len(os.listdir(os.path.join(base, 'exports', 'auto'))), 10)
        self.assertEqual(open(main.DATA_FILE, encoding='utf-8').read(), before)      # база не тронута

    def test_skip_when_base_not_opened(self):
        self.app.load_failed = True
        self.assertIsNone(transfer.daily_copy(self.app, self.tmp.name, today='2026-12-01'))


if __name__ == '__main__':
    unittest.main()
