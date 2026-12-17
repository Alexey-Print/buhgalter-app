"""4.36: исполнитель на своём материале (Малевич) — мой рулон не списывается и не окупается."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['KIVY_NO_ARGS'] = '1'
import main
from accounting import reverse_order


class HisMaterialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_base, self.old_file = main.BASE_PATH, main.DATA_FILE
        main.BASE_PATH, main.DATA_FILE = self.tmp.name, self.tmp.name + '/business_data.json'
        self.app = main.BusinessApp()
        main.App._running_app = self.app
        self.app.load_data()
        self.app.rolls = [{'color': 'plenka', 'width': '1.27', 'total': '50', 'remain': '10', 'rid': 'p1'},
                          {'color': 'black', 'width': '3.2', 'total': '50', 'remain': '30', 'rid': 'b1'}]
        self.app.clients.append({'name': 'НАСТЯ', 'debt': '0', 'history': []})
        self.app.clients.append({'name': 'МАЛЕВИЧ', 'debt': '0', 'is_creditor': True, 'history': [],
                                 'own_material': True})
        self.app.clients.append({'name': 'ОЛЕГ', 'debt': '0', 'is_creditor': True, 'history': []})
        main.ensure_ids(self.app.clients)
        self.app.save_data()
        self.nastya = len(self.app.clients) - 3
        self.mal, self.oleg = len(self.app.clients) - 2, len(self.app.clients) - 1
        self.screen = main.ClientsScreen(name='t')
        self.screen.refresh_list = lambda: None
        self.screen._stub_popup = lambda *a: None

    def tearDown(self):
        main.BASE_PATH, main.DATA_FILE = self.old_base, self.old_file
        self.tmp.cleanup()

    def test_his_material_keeps_roll_and_profit(self):
        profit0 = self.app.get_totals()[3]
        self.assertTrue(self.screen._final_save(self.nastya, '400 руб', None, 'plenka', print_cost=300,
                                                order_desc='1x1 x1шт', via_malevich=True, creditor_idx=self.mal))
        h = self.app.clients[self.nastya]['history'][-1]
        self.assertTrue(h.get('his_material'))
        self.assertEqual(self.app.rolls[0]['remain'], '10')
        self.assertAlmostEqual(self.app.get_totals()[3] - profit0, 100, places=2)
        ok, _ = reverse_order(self.app, self.app.clients[self.nastya], h)
        self.assertTrue(ok)
        self.assertEqual(self.app.rolls[0]['remain'], '10')

    def test_black_banner_his_material_no_payback(self):
        _, _, _, bb = self.app.get_special_clients()
        self.app.clients[bb]['debt'] = '1000'                 # минус чёрного рулона
        self.assertTrue(self.screen._final_save(self.nastya, '800 руб', None, 'banner_black', print_cost=500,
                                                order_desc='1x1 x1шт', via_malevich=True, creditor_idx=self.mal))
        # 4.47: метры не списываются, но доля (800 − 500) всё равно окупает рулон
        self.assertEqual(float(self.app.clients[bb]['debt']), 700)
        self.assertEqual(self.app.rolls[1]['remain'], '30')

    def test_my_material_still_writes_off(self):
        self.assertTrue(self.screen._final_save(self.nastya, '400 руб', None, 'plenka', print_cost=300,
                                                order_desc='1x1 x1шт', via_malevich=True, creditor_idx=self.oleg))
        self.assertFalse(self.app.clients[self.nastya]['history'][-1].get('his_material'))
        self.assertLess(float(self.app.rolls[0]['remain']), 10)

    def test_migration_returns_meters_for_3011(self):
        mal = self.app.clients[self.mal]
        mal.pop('own_material')
        self.app._extra_data.pop('malevich_own_3011', None)
        self.assertTrue(self.screen._final_save(self.nastya, '400 руб', None, 'plenka', print_cost=300,
                                                order_desc='1x1 x1шт', via_malevich=True, creditor_idx=self.mal))
        h = self.app.clients[self.nastya]['history'][-1]
        h['date'] = '30.11.26 14:00'
        old = self.app.clients[self.nastya]['history'][-1]
        self.assertLess(float(self.app.rolls[0]['remain']), 10)
        self.app.migrate_malevich_own_3011()
        self.assertTrue(mal.get('own_material'))
        self.assertTrue(old.get('his_material'))
        self.assertEqual(float(self.app.rolls[0]['remain']), 10)
        self.app.migrate_malevich_own_3011()                  # повторно ничего не делает
        self.assertEqual(float(self.app.rolls[0]['remain']), 10)


if __name__ == '__main__':
    unittest.main()
