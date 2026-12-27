"""Общие суммы у исполнителя: был должен − отдал = осталось; + напечатали = стало."""
import unittest
import main
from test_windows import WindowTests as _Base


class SettlementTotalsTests(unittest.TestCase):
    setUp, tearDown, popup, press = _Base.setUp, _Base.tearDown, _Base.popup, _Base.press

    def card(self, debt, journal, history=()):
        c = self.app.clients[-1]
        c.update({'cid': 'OL', 'debt': debt, 'history': list(history)})
        self.app.journal = [dict(zip(('t', 'op', 'was', 'now'), e), cid='OL') for e in journal]
        return c

    def check(self, c, **want):
        t = self.screen.settlement_totals(c)
        self.assertEqual({k: t[k] for k in want}, want)
        self.assertAlmostEqual(t['left'] + t['printed'] + t['bought'] + t['other'], t['now'])

    H = {'source_oid': 'a', 'date': '26.12.26 12:00', 'desc': 'Саша 3x6 x1шт', 'sum': '990', 'price': '55'}

    def test_payment_then_order(self):
        c = self.card('-110', [('2026-12-24 10:00:00', 'оплата', '900', '-100'),
                               ('2026-12-24 10:05:00', 'оплата', '-100', '-1 100'),
                               ('2026-12-26 12:00:03', 'заказ: 3x6', '-1 100', '-110')], [self.H])
        self.check(c, was=900.0, paid=2000.0, left=-1100.0, printed=990.0, m2=18.0, other=0.0, now=-110.0)
        self.screen.show_history_popup(len(self.app.clients) - 1)
        self.screen.show_settlement(c)

    def test_deleted_order_and_purchase(self):
        c = self.card('1 890', [('2026-12-24 10:00:00', 'оплата', '500', '0'),
                                ('2026-12-25 10:00:00', 'заказ: 1x1', '0', '55'),
                                ('2026-12-26 12:00:03', 'заказ: 3x6', '55', '1 045'),
                                ('2026-12-26 13:00:00', 'удаление заказа: 1x1', '1 045', '990'),
                                ('2026-12-26 14:00:00', 'закупка банера: заплатил ОЛЕГ', '990', '1 890')], [self.H])
        self.check(c, was=500.0, paid=500.0, printed=990.0, bought=900.0, other=0.0)

    def test_no_payments_and_netting(self):
        c = self.card('700', [('2026-12-26 12:00:03', 'заказ: 3x6', '0', '990'),
                              ('2026-12-26 13:00:00', 'взаимозачёт', '990', '700')])
        self.check(c, was=0.0, paid=None, printed=990.0, other=-290.0)

    def test_printer_window(self):
        i = len(self.app.clients) - 1
        self.screen.show_creditor_edit_popup(i)
        pop = self.popup('ПЕЧАТНИК: ОЛЕГ')
        self.press(pop, 'НА СВОЁМ')
        self.assertTrue(self.app.clients[i].get('own_material'))
        self.press(pop, 'НА МОЁМ')
        self.assertFalse(self.app.clients[i].get('own_material'))

    def test_delete_asks_first(self):
        self.screen.show_creditor_edit_popup(len(self.app.clients) - 1)
        self.press(self.popup('ПЕЧАТНИК: ОЛЕГ'), 'УДАЛИТЬ')
        self.assertTrue(any(c['name'] == 'ОЛЕГ' for c in self.app.clients))
        self.press(self.popup('ВНИМАНИЕ'), 'ДА, УДАЛИТЬ')
        self.assertFalse(any(c['name'] == 'ОЛЕГ' for c in self.app.clients))


if __name__ == '__main__':
    unittest.main()
