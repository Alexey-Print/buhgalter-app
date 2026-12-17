"""4.47: любой заказ (кроме такси) сначала окупает рулон; однократный перенос заказов за 17.12.26."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['KIVY_NO_ARGS'] = '1'
import main
from accounting import money, reverse_order, purchase_banner


class RollAnyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_base, self.old_file = main.BASE_PATH, main.DATA_FILE
        main.BASE_PATH, main.DATA_FILE = self.tmp.name, self.tmp.name + '/business_data.json'
        self.app = main.BusinessApp()
        main.App._running_app = self.app
        self.app.load_data()
        self.app.clients.append({'name': 'САША', 'debt': '0', 'history': []})
        self.app.save_data()
        self.sasha = self.app.clients[-1]
        self.s = main.ClientsScreen(name='t')
        self.s.refresh_list = lambda: None
        self.s._stub_popup = lambda *a: None

    def tearDown(self):
        main.BASE_PATH, main.DATA_FILE = self.old_base, self.old_file
        self.tmp.cleanup()

    def black(self):
        return self.app.clients[self.app.get_special_clients()[3]]

    def white(self):
        return self.app.clients[self.app.get_special_clients()[2]]

    def profit(self):
        return self.app.get_totals()[3]

    def idx(self):
        return next(i for i, c in enumerate(self.app.clients) if c is self.sasha)

    def test_client_material_pays_roll(self):
        self.assertTrue(purchase_banner(self.app, 'black', 1000)[0])
        p0 = self.profit()
        self.assertTrue(self.s._final_save(self.idx(), '1500 руб', None, 'client_material', order_desc='5x1 x1шт'))
        self.assertEqual(main.safe_float(self.black()['debt']), 0)
        self.assertEqual(round(self.profit() - p0, 2), 500)
        self.assertEqual(self.app.profit_log[-1]['to_roll'], 1000)
        item = self.sasha['history'][-1]
        ok, msg = reverse_order(self.app, self.sasha, item)
        self.assertTrue(ok, msg)
        self.assertEqual(main.safe_float(self.black()['debt']), 1000)
        self.assertEqual(round(self.profit() - p0, 2), 0)

    def test_black_first_then_white(self):
        self.assertTrue(purchase_banner(self.app, 'black', 300)[0])
        self.assertTrue(purchase_banner(self.app, 'white', 300)[0])
        self.assertTrue(self.s._final_save(self.idx(), '500 руб', None, 'dop', order_desc='Допобработка'))
        self.assertEqual(main.safe_float(self.black()['debt']), 0)
        self.assertEqual(main.safe_float(self.white()['debt']), 100)

    def test_taxi_not_to_roll(self):
        self.assertTrue(purchase_banner(self.app, 'black', 1000)[0])
        self.assertTrue(self.s._final_save(self.idx(), '300 руб', None, 'taxi', order_desc='Такси'))
        self.assertEqual(main.safe_float(self.black()['debt']), 1000)

    def test_migration_1712(self):
        self.assertTrue(purchase_banner(self.app, 'black', 6718)[0])
        self.app._extra_data['roll_any_1712'] = False
        self.sasha['history'].append({'oid': 'o1', 'date': '17.12.26 10:00', 'sum': '18000', 'print_cost': 13500,
                                      'mode': 'client_material', 'banner_deduction': 0.0})
        self.app.profit_log.append({'oid': 'o1', 'date': '17.12.26 10:00', 'name': 'САША', 'desc': '90x2.5 x1шт',
                                    'profit': 4500, 'to_roll': 0})
        self.app.save_data()
        p0 = self.profit()
        self.app.migrate_roll_any_1712()
        self.assertEqual(main.safe_float(self.black()['debt']), 2218)
        self.assertEqual(round(self.profit() - p0, 2), -4500)
        self.assertEqual(self.app.profit_log[-1]['to_roll'], 4500)
        moves = self.s.payback_moves(self.black())
        self.assertEqual(moves[-1][2], 4500)
        self.app.migrate_roll_any_1712()                 # повторно — ничего
        self.assertEqual(main.safe_float(self.black()['debt']), 2218)


if __name__ == '__main__':
    unittest.main()
