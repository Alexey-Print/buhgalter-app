"""Подпись «зачтено сегодня» и строка «Взаимозачёт» в истории: сумма берётся из журнала."""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['KIVY_NO_ARGS'] = '1'
from accounting import netting_by_day


class _App:
    def __init__(self, journal):
        self.journal = journal


class NettingNoteTests(unittest.TestCase):
    def test_sum_by_day_for_card(self):
        app = _App([
            {'t': '2026-11-30 14:10:00', 'op': 'взаимозачёт', 'cid': 'cr', 'was': '1000', 'now': '0'},
            {'t': '2026-11-30 14:15:00', 'op': 'взаимозачёт', 'cid': 'cr', 'was': '3229', 'now': '0'},
            {'t': '2026-11-30 14:15:00', 'op': 'взаимозачёт', 'cid': 'cl', 'was': '23724', 'now': '19495'},
            {'t': '2026-11-30 14:15:00', 'op': 'заказ: Настя', 'cid': 'cr', 'was': '0', 'now': '3229'},
            {'t': '2026-11-29 10:00:00', 'op': 'взаимозачёт', 'cid': 'cr', 'was': '500', 'now': '0'},
        ])
        self.assertEqual(netting_by_day(app, 'cr'), {'30.11.26': 4229.0, '29.11.26': 500.0})
        self.assertEqual(netting_by_day(app, 'cl'), {'30.11.26': 4229.0})

    def test_undo_removes_day(self):
        app = _App([
            {'t': '2026-11-30 14:10:00', 'op': 'взаимозачёт', 'cid': 'cr', 'was': '4229', 'now': '0'},
            {'t': '2026-11-30 15:00:00', 'op': 'взаимозачёт', 'cid': 'cr', 'was': '-4229', 'now': '0'},
        ])
        self.assertEqual(netting_by_day(app, 'cr'), {})
        self.assertEqual(netting_by_day(app, None), {})


if __name__ == '__main__':
    unittest.main()
