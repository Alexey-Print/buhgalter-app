"""4.55: общие суммы в истории клиента — сколько напечатано, доп, оплаты, взаимозачёт, итог."""
import unittest
import main
from test_partners import PartnerTests as _Base


class ClientTotalsTests(unittest.TestCase):
    setUp, tearDown, profit, add_dima_client = _Base.setUp, _Base.tearDown, _Base.profit, _Base.add_dima_client

    def order(self, client, amount, desc, tag=None, **kw):
        self.screen._mat_tag = tag
        self.assertTrue(self.screen._final_save(self.app.clients.index(client), f'{amount} руб', None,
                                                kw.pop('mode', 'client_material'), order_desc=desc, **kw))

    def total(self, t):
        res = t['start'] - (t['paid'] or 0)
        for g in (t['before'], t['after']):
            if g:
                res += g['printed'] + g['extra'] + g['bought'] + g['other']
        self.assertAlmostEqual(res, t['now'], 2)

    def test_self_print_extra_payment(self):
        c = self.nastya
        self.order(c, 2345.25, '5.3x2.95 x1шт', 'sam')
        self.order(c, 900, '3x2 x1шт', 'sam')
        self.order(c, 700, 'Допобработка', mode='dop')
        t = self.screen.settlement_totals(c)
        self.assertEqual((t['start'], t['after']['printed'], t['after']['extra'], t['now']), (0.0, 3245.25, 700.0, 3945.25))
        self.assertAlmostEqual(t['after']['m2'], 21.64, 1)
        self.total(t)
        self.assertTrue(main.change_balance(self.app, c, '945.25', op='оплата')[0])
        t = self.screen.settlement_totals(c)
        self.assertEqual((t['paid'], t['now']), (3000.0, 945.25))
        self.total(t)
        for p in self.screen.settlement_periods(c):
            self.assertAlmostEqual(p['start'] + sum(x[2] for x in p['lines']), p['end'], 2)
        # удаление заказа вычитается, суммы сходятся
        self.assertTrue(main.reverse_order(self.app, c, c['history'][1])[0])
        self.total(self.screen.settlement_totals(c))

    def test_backdated_order_keeps_metres(self):
        c = self.nastya
        self.assertTrue(main.change_balance(self.app, c, '100')[0])
        self.screen._order_date_override = '01.01.26'
        self.order(c, 900, '3x2 x1шт', 'sam')
        self.screen._order_date_override = None
        t = self.screen.settlement_totals(c)
        self.assertEqual((t['after']['printed'], t['after']['m2']), (900.0, 6.0))
        self.total(t)

    def test_windows_and_partner_link(self):
        dima = self.add_dima_client()
        self.order(dima, 900, '3x2 x1шт', 'sam')
        before = main.journal_balances(self.app)
        t = self.screen.settlement_totals(dima)
        self.assertEqual((t['after']['other'], t['after']['net_only'], t['now']), (-900.0, True, 0.0))
        self.assertIs(self.screen._partner_card(dima), self.dima_cr)
        self.assertIs(self.screen._partner_card(self.dima_cr), dima)
        self.assertIsNone(self.screen._partner_card(self.nastya))
        from kivy.core.window import Window
        for c, word in ((dima, 'ОН МНЕ ПЕЧАТАЛ >'), (self.dima_cr, 'ЕГО ЗАКАЗЫ >'), (self.nastya, None)):
            self.screen.show_history_popup(self.app.clients.index(c))
            texts = [str(getattr(w, 'text', '')) for w in Window.children[0].walk()]
            self.assertIn('ПОДРОБНО >', texts)
            if word:
                self.assertIn(word, texts)
            else:
                self.assertFalse({'ОН МНЕ ПЕЧАТАЛ >', 'ЕГО ЗАКАЗЫ >'} & set(texts))
            self.screen.show_settlement(c)
        self.assertEqual(main.journal_balances(self.app), before)      # окна ничего не меняют


if __name__ == '__main__':
    unittest.main()
