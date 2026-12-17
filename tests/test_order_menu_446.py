"""4.46: «Новый заказ» — сначала материал, потом печатник."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['KIVY_NO_ARGS'] = '1'
import main

from kivy.core.window import Window
from kivy.uix.popup import Popup
from kivy.uix.button import Button
from kivy.clock import Clock


class OrderMenuTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = main.BASE_PATH, main.DATA_FILE
        main.BASE_PATH, main.DATA_FILE = self.tmp.name, self.tmp.name + '/business_data.json'
        self.app = main.BusinessApp(); main.App._running_app = self.app
        self.app.load_data()
        self.app.clients.append({'name': 'Олег', 'debt': '0', 'is_creditor': True, 'history': []})
        self.oleg = len(self.app.clients) - 1
        self.app.clients.append({'name': 'Саша', 'debt': '0', 'history': []})
        self.sasha = len(self.app.clients) - 1
        self.app.save_data()
        self.screen = main.ClientsScreen(name='w')
        self.screen.refresh_list = lambda: None

    def tearDown(self):
        for w in list(Window.children):
            if isinstance(w, Popup):
                w.dismiss()
        Clock.tick()
        main.BASE_PATH, main.DATA_FILE = self.old
        self.tmp.cleanup()

    def top(self):
        for _ in range(30):
            Clock.tick()
        return [w for w in Window.children if isinstance(w, Popup)][0]

    def press(self, sub):
        next(w for w in self.top().walk() if isinstance(w, Button) and sub in w.text).dispatch('on_release')

    def test_banner_at_oleg_goes_to_color_with_oleg(self):
        self.screen.show_client_choice_menu(self.sasha)
        self.press('Банер у Олега')
        self.assertIn('ОЛЕГ', self.top().title)
        self.assertIn('БАНЕР', self.top().title)

    def test_privez_then_printer_then_price(self):
        self.screen.show_client_choice_menu(self.sasha)
        self.press('Банер привёз я')
        self.press('Олег')
        self.assertEqual(self.top().title, 'ЦЕНА ПЕЧАТИ (БАНЕР ПРИВЁЗ Я)')
        rolls_before = [r.get('remain') for r in self.app.rolls]
        ok = self.screen._final_save(self.sasha, "1000 руб", Button(), mode='client_material', print_cost=110.0,
                                     via_malevich=True, creditor_idx=self.oleg, order_desc='2x1 x1шт', price=500)
        self.assertTrue(ok)
        h = self.app.clients[self.sasha]['history'][-1]
        self.assertTrue(h.get('privez'))
        self.assertEqual([r.get('remain') for r in self.app.rolls], rolls_before)

    def test_client_material_has_no_privez_flag(self):
        self.screen.show_client_choice_menu(self.sasha)
        self.press('Материал клиента')
        self.press('Печатаю сам')
        self.assertEqual(self.top().title, 'ЦЕНА ПЕЧАТИ (МАТЕРИАЛ КЛИЕНТА)')
        self.assertIsNone(self.screen._mat_tag)

    def test_sam_button_on_first_screen(self):
        self.screen.show_client_choice_menu(self.sasha)
        self.press('Печатаю сам')
        self.assertEqual(self.top().title, 'ЦЕНА (ПЕЧАТАЮ САМ)')
        self.assertEqual(self.screen._mat_tag, 'sam')
        oleg_before = self.app.clients[self.oleg]['debt']
        rolls_before = [r.get('remain') for r in self.app.rolls]
        ok = self.screen._final_save(self.sasha, "1000 руб", Button(), mode='client_material', print_cost=0.0,
                                     via_malevich=False, creditor_idx=None, order_desc='2x1 x1шт', price=500)
        self.assertTrue(ok)
        h = self.app.clients[self.sasha]['history'][-1]
        self.assertTrue(h.get('sam'))
        self.assertEqual(self.app.clients[self.oleg]['debt'], oleg_before)
        self.assertEqual([r.get('remain') for r in self.app.rolls], rolls_before)


if __name__ == '__main__':
    unittest.main()
