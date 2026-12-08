"""4.43: исправление заказа задним числом после окупаемости рулона.
Если рулон уже окупился и позже шла прибыль — разницу доплачивают в рулон более поздние заказы,
минус рулона остаётся как был. Если рулон ещё не окупался — разница в минус рулона, как раньше."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['KIVY_NO_ARGS'] = '1'
import main
from accounting import money, reverse_order, purchase_banner


class EditPaybackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_base, self.old_file = main.BASE_PATH, main.DATA_FILE
        main.BASE_PATH, main.DATA_FILE = self.tmp.name, self.tmp.name + '/business_data.json'
        self.app = main.BusinessApp()
        main.App._running_app = self.app
        self.app.load_data()
        self.app.clients.extend([{'name': 'НАСТЯ', 'debt': '0', 'history': []},
                                 {'name': 'САША', 'debt': '0', 'history': []}])
        self.app.save_data()
        self.nastya, self.sasha = self.app.clients[-2:]
        self.s = main.ClientsScreen(name='t')
        self.s.refresh_list = lambda: None
        self.s._stub_popup = lambda *a: None

    def tearDown(self):
        main.BASE_PATH, main.DATA_FILE = self.old_base, self.old_file
        self.tmp.cleanup()

    def profit(self):
        return self.app.get_totals()[3]

    def black(self):
        return self.app.clients[self.app.get_special_clients()[3]]

    def order(self, client, amount):
        idx = next(i for i, c in enumerate(self.app.clients) if c is client)
        self.assertTrue(self.s._final_save(idx, money(amount) + ' руб', None, 'banner_black',
                                           order_desc='5x1 x1шт', price=amount / 5))
        return client['history'][-1]

    def test_edit_after_payback_takes_from_later_profit(self):
        self.assertTrue(purchase_banner(self.app, 'black', 1000)[0])
        nastya = self.order(self.nastya, 900)            # 5 м² × 180
        self.assertEqual(self.black()['debt'], '100')
        self.order(self.sasha, 350)                      # 100 в рулон, 250 прибыль
        self.assertEqual(self.black()['debt'], '0')
        p0 = self.profit()
        ok, msg = self.s.apply_order_edit(self.nastya, nastya, 650, 0, desc='5x1 x1шт', price=130)
        self.assertTrue(ok, msg)
        self.assertEqual(self.black()['debt'], '0')              # минус не вырос
        self.assertEqual(round(self.profit() - p0, 2), -250)     # разницу заплатила прибыль Саши
        self.assertEqual(self.nastya['debt'], money(650))
        sasha_item = self.sasha['history'][-1]
        reverse_order(self.app, self.sasha, sasha_item)          # удалить Сашу — всё его ушло в рулон
        self.assertEqual(self.black()['debt'], money(350))       # 1000 − 650 Насти
        self.assertEqual(round(self.profit() - p0, 2), -250)     # прибыль Саши уже была снята

    def test_edit_before_payback_goes_to_minus(self):
        self.assertTrue(purchase_banner(self.app, 'black', 1000)[0])
        nastya = self.order(self.nastya, 900)
        p0 = self.profit()
        ok, msg = self.s.apply_order_edit(self.nastya, nastya, 800, 0, desc='5x1 x1шт', price=160)
        self.assertTrue(ok, msg)
        self.assertEqual(self.black()['debt'], money(200))
        self.assertEqual(round(self.profit() - p0, 2), 0)


if __name__ == '__main__':
    unittest.main()
