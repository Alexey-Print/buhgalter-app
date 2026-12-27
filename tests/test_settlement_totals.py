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

    def check(self, c, before=None, after=None, **want):
        t = self.screen.settlement_totals(c)
        self.assertEqual({k: t[k] for k in want}, want)
        total = t['start'] - (t['paid'] or 0)
        for name, w in (('before', before), ('after', after)):
            g = t[name]
            if g:
                total += g['printed'] + g['bought'] + g['other']
                self.assertEqual({k: g[k] for k in (w or {})}, w or {})
        self.assertAlmostEqual(total, t['now'])

    H = {'source_oid': 'a', 'date': '26.12.26 12:00', 'desc': 'Саша 3x6 x1шт', 'sum': '990', 'price': '55'}

    def test_order_then_payment(self):               # случай Алексея 27.12: −100 → +990 → отдал 1000 → −110
        c = self.card('-110', [('2026-12-20 10:00:00', 'оплата', '900', '-100'),
                               ('2026-12-26 12:00:03', 'заказ: 3x6', '-100', '890'),
                               ('2026-12-26 13:00:00', 'оплата', '890', '390'),
                               ('2026-12-26 13:05:00', 'оплата', '390', '-110')], [self.H])
        self.check(c, since='20.12.26', start=-100.0, paid=1000.0, day='26.12.26', now=-110.0,
                   before={'printed': 990.0, 'm2': 18.0, 'other': 0.0}, after={'printed': 0.0, 'other': 0.0})
        self.screen.show_history_popup(len(self.app.clients) - 1)
        self.screen.show_settlement(c)

    def test_deleted_order_and_purchase_after(self):
        c = self.card('1 890', [('2026-12-24 10:00:00', 'оплата', '500', '0'),
                                ('2026-12-25 10:00:00', 'заказ: 1x1', '0', '55'),
                                ('2026-12-26 12:00:03', 'заказ: 3x6', '55', '1 045'),
                                ('2026-12-26 13:00:00', 'удаление заказа: 1x1', '1 045', '990'),
                                ('2026-12-26 14:00:00', 'закупка банера: заплатил ОЛЕГ', '990', '1 890')], [self.H])
        self.check(c, since='', start=500.0, paid=500.0,
                   after={'printed': 990.0, 'm2': 18.0, 'bought': 900.0, 'other': 0.0})

    def test_no_payments_and_netting(self):
        c = self.card('700', [('2026-12-26 12:00:03', 'заказ: 3x6', '0', '990'),
                              ('2026-12-26 13:00:00', 'взаимозачёт', '990', '700')])
        self.check(c, start=0.0, paid=None, before=None, after={'printed': 990.0, 'other': -290.0})

    def test_periods_history(self):
        h2 = {'source_oid': 'b', 'date': '27.12.26 12:00', 'desc': 'Настя 1x2 x1шт', 'sum': '110', 'price': '55'}
        c = self.card('0', [('2026-12-18 10:00:00', 'оплата', '900', '-100'),
                            ('2026-12-26 12:00:03', 'заказ: 3x6', '-100', '890'),
                            ('2026-12-26 13:00:00', 'оплата', '890', '390'),
                            ('2026-12-26 13:05:00', 'оплата', '390', '-110'),
                            ('2026-12-27 12:00:02', 'заказ: 1x2', '-110', '0')], [self.H, h2])
        ps = self.screen.settlement_periods(c)
        self.assertEqual([(p['d1'], p['d2'], p['start'], p['end'], p['open']) for p in ps],
                         [('', '18.12.26', 900.0, -100.0, False), ('18.12.26', '26.12.26', -100.0, -110.0, False),
                          ('26.12.26', '', -110.0, 0.0, True)])
        self.assertEqual([(l[0], l[2], l[3]) for l in ps[1]['lines']],
                         [('26.12.26', 990.0, 'print'), ('26.12.26', -500.0, 'pay'), ('26.12.26', -500.0, 'pay')])
        for p in ps:
            self.assertAlmostEqual(p['start'] + sum(l[2] for l in p['lines']), p['end'])
        self.screen.show_settlement(c)
        self.screen.show_settlement(c, 1)

    def test_only_last_month_shown(self):
        from datetime import datetime, timedelta
        def d(n):
            return (datetime.now() - timedelta(days=n)).strftime('%Y-%m-%d 10:00:00')
        c = self.card('0', [(d(90), 'оплата', '500', '0'), (d(60), 'заказ: 1x1', '0', '55'), (d(40), 'оплата', '55', '0'),
                            (d(20), 'заказ: 1x1', '0', '55'), (d(10), 'оплата', '55', '0')])
        ps = self.screen.settlement_periods(c)
        self.assertEqual(len(ps), 4)
        self.assertEqual(self.screen.recent_periods(ps), ps[2:])
        self.assertEqual(self.screen.recent_periods(ps[:1]), ps[:1])      # последний расчёт виден всегда
        n = len(self.app.journal)
        self.screen.show_settlement(c)
        self.press(self.popup('РАСЧЁТЫ: ОЛЕГ'), 'СТАРЫЕ')
        import time                                   # окно со старыми открывается с задержкой — дождаться
        for _ in range(40):
            main.Clock.tick(); time.sleep(.03)
        texts = [getattr(w, 'text', '') for w in self.popup('РАСЧЁТЫ: ОЛЕГ').walk()]
        self.assertEqual(sum('ИТОГ' in x for x in texts), 3)      # видны все (пустой текущий не выводится)
        self.assertNotIn('СТАРЫЕ', texts)
        self.assertEqual(len(self.app.journal), n)

    def test_no_empty_orders_frame(self):
        c = self.card('0', [], [])
        self.screen.show_history_popup(len(self.app.clients) - 1)
        texts = [str(getattr(w, 'text', '')) for w in self.popup('ИСТОРИЯ ЗАКАЗОВ').walk()]
        self.assertFalse(any('Нет записей' in x for x in texts))
        self.assertTrue(any('+ комментарий к заказу' in x for x in texts))

    def test_fix_after_payment_same_card(self):      # 18.12: отдал 17 000, тут же поправил на +80
        c = self.card('-100', [('2026-12-17 10:00:00', 'заказ: 3x6', '0', '16 820'),
                               ('2026-12-18 10:00:00', 'оплата', '16 820', '-180'),
                               ('2026-12-18 10:05:00', 'правка долга', '-180', '-100')])
        ps = self.screen.settlement_periods(c)
        self.assertEqual([(p['start'], p['end'], p['open']) for p in ps], [(0.0, -100.0, False), (-100.0, -100.0, True)])
        self.assertEqual([l[1] for l in ps[0]['lines']][-2:], ['Я отдал', 'Исправил сам'])

    def test_details_button_opens_history(self):
        self.card('0', [('2026-12-26 13:00:00', 'оплата', '890', '0')])
        self.screen.show_history_popup(len(self.app.clients) - 1)
        self.press(self.popup('ИСТОРИЯ ЗАКАЗОВ'), 'ПОДРОБНО >')
        self.popup('РАСЧЁТЫ: ОЛЕГ')

    def test_expand_orders(self):
        from datetime import datetime
        import time
        day = datetime.now().strftime('%d.%m.%y 12:00')
        self.card('0', [], [dict(self.H, source_oid=str(i), date=day) for i in range(40)])
        self.screen.show_history_popup(len(self.app.clients) - 1)

        def texts():
            for _ in range(8):
                main.Clock.tick(); time.sleep(.02)
            return [str(getattr(w, 'text', '')) for w in self.popup('ИСТОРИЯ ЗАКАЗОВ').walk()]
        before = texts()
        self.assertIn('РАЗВЕРНУТЬ ВСЕ (40)', before)
        self.press(self.popup('ИСТОРИЯ ЗАКАЗОВ'), 'РАЗВЕРНУТЬ ВСЕ (40)')
        big = texts()
        self.assertIn('СВЕРНУТЬ', big)
        self.assertNotIn('ПОДРОБНО >', big)
        self.assertIn('НАЗАД', big)
        self.press(self.popup('ИСТОРИЯ ЗАКАЗОВ'), 'НАЗАД')     # «НАЗАД» сначала сворачивает
        self.assertEqual(texts(), before)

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
