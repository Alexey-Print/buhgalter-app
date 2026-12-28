import json
import os
import re
from kivy.utils import escape_markup
import time
import math
import uuid
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from accounting import net_partners, JOURNAL_LIMIT, journal_balances, journal_entries, check_integrity, commit, creditor_is_referenced, number, money, ensure_ids, snapshot, restore, atomic_write, reverse_order, purchase_banner, clear_history, period_totals, prepare_android_storage, change_balance, payment_result, add_roll_log, printed_meters, consume_roll_for_order, roll_log_len, roll_log_trim, order_roll_color, parse_size, roll_length, netting_by_day, is_ordinary_client
from datetime import datetime, timedelta
import transfer
from collections import defaultdict

from kivy.config import Config
Config.set('kivy', 'log_level', 'error')

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.button import Button
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput


# Клавиатура Samsung даёт запятую вместо точки: в числовых полях запятая = точка.
_orig_insert_text = TextInput.insert_text


def _insert_text_decimal(self, substring, from_undo=False):
    if self.input_filter == 'float' and not from_undo:
        substring = substring.replace(',', '.')
    return _orig_insert_text(self, substring, from_undo=from_undo)


TextInput.insert_text = _insert_text_decimal
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse, Rectangle, Mesh
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.properties import ListProperty, NumericProperty
from kivy.metrics import sp as _sp
from kivy.uix.anchorlayout import AnchorLayout

try:
    Window.softinput_mode = 'below_target'
except Exception:
    pass

BASE_PATH = os.path.dirname(os.path.abspath(__file__))
if os.environ.get('ANDROID_ARGUMENT'):
    from android.storage import app_storage_path
    BASE_PATH = prepare_android_storage(app_storage_path())
DATA_FILE = os.path.join(BASE_PATH, "business_data.json")

# Фото пользователя, вшитое в код (JPEG, base64). Отдельный файл не нужен.
_AVATAR_B64 = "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"

def safe_float(val, default=0.0):
    return number(val, default)


def format_num_simple(val):
    return money(val)


APP_VERSION = "4.55"   # должна совпадать с version в buildozer.spec (проверяется тестом)


def rub(val):
    """Сумма для показа на экране — целые рубли (внутри всё хранится и считается до копейки)."""
    try:
        d = Decimal(str(val).replace(' ', '').replace('\u00a0', '').replace(',', '.'))
        if not d.is_finite():
            return '0'
        d = d.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        return '0'
    if not d:
        return '0'
    return format(d, ',.0f').replace(',', ' ')


def _dark_input(**kw):
    """Тёмное поле ввода в стиле приложения (вместо блеклого белого)."""
    ti = TextInput(multiline=False, halign='center', font_size='22sp',
                   background_normal='', background_active='',
                   background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1),
                   hint_text_color=(0.55, 0.6, 0.68, 1),
                   cursor_color=(0.2, 0.75, 0.84, 1), padding=[10, 40, 10, 16], **kw)

    def _sel_all(inst, val):
        if val:
            from kivy.clock import Clock as _Ck
            _Ck.schedule_once(lambda dt: inst.select_all(), 0.05)
    ti.bind(focus=_sel_all)
    return ti


def _bordered_field(field, accent=(0.4, 0.8, 1, 1), height=118, width_frac=1.0):
    """Оборачивает поле в подсвеченную рамку; при width_frac<1 — уже и по центру."""
    box = BoxLayout(size_hint_y=None, height=height, padding=[5, 5, 5, 5])
    field.size_hint_y = 1

    def _d(w, *a):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(accent[0], accent[1], accent[2], 0.9)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[(18, 18)] * 4)
    box.bind(pos=_d, size=_d)
    box.add_widget(field)
    if width_frac >= 0.999:
        return box
    box.size_hint_x = width_frac
    wrap = BoxLayout(orientation='horizontal', size_hint_y=None, height=height)
    sp = (1.0 - width_frac) / 2.0
    wrap.add_widget(Widget(size_hint_x=sp))
    wrap.add_widget(box)
    wrap.add_widget(Widget(size_hint_x=sp))
    return wrap

def _sign_field(field, accent=(0.45, 0.5, 0.6, 1), height=156):
    """Поле суммы по центру и справа кнопка «±» — на клавиатуре телефона нет минуса."""
    wrap = BoxLayout(orientation='horizontal', size_hint_y=None, height=height, spacing=10)
    wrap.add_widget(Widget(size_hint_x=0.2))
    box = _bordered_field(field, accent, height, 1.0)
    box.size_hint_x = 0.6
    wrap.add_widget(box)
    holder = AnchorLayout(size_hint_x=0.2, anchor_x='left', anchor_y='center')
    btn = RoundedButton(text="±", bg_color=(0.24, 0.30, 0.42, 1), size_hint=(1, 0.75),
                        bold=True, radius=20, font_size='30sp')

    def _flip(*a):
        t = (field.text or '').strip().replace(' ', '').replace('\u00a0', '')
        if t.startswith('-'):
            field.text = t[1:] or '0'
        elif t and safe_float(t) != 0:
            field.text = '-' + t
    btn.bind(on_release=_flip)
    holder.add_widget(btn)
    wrap.add_widget(holder)
    return wrap


# ── Оформление «Графит»: общая палитра (используется экранами по мере перевода) ──
GR_BG = (0.110, 0.122, 0.141, 1)        # графитовый фон окна
GR_PANEL = (0.196, 0.212, 0.235, 1)     # панели/плашки чуть светлее
GR_BORDER = (0.34, 0.36, 0.40, 1)       # тонкая серая рамка
GR_ACCENT = (0.184, 0.478, 0.855, 1)    # голубой/синий акцент
GR_ACCENT_DIM = (0.15, 0.22, 0.32, 1)   # акцент в неактивном состоянии
GR_TEXT = (1, 1, 1, 1)                  # основной текст
GR_SUB = (0.68, 0.71, 0.75, 1)          # подписи
GR_RADIUS = 14


class RoundedButton(Button):
    bg_color = ListProperty([0.1, 0.4, 0.8, 1])
    border_color = ListProperty([0, 0, 0, 0])   # тонкая рамка (по умолчанию нет)

    def __init__(self, bg_color=(0.1, 0.4, 0.8, 1), radius=15, **kwargs):
        self.register_event_type('on_long_press')
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = (0, 0, 0, 0)
        self.original_color = list(bg_color)
        self.bg_color = list(bg_color)
        self.radius = [(radius, radius), (radius, radius), (radius, radius), (radius, radius)]
        self.long_press_time = 0.8
        self.long_press_trigger = None
        self._long_press_fired = False
        self.halign = 'center'
        self.valign = 'middle'
        self.bind(pos=self.update_canvas, size=self.update_canvas, state=self.update_canvas, bg_color=self.update_canvas,
                  border_color=self.update_canvas)
        self.bind(size=lambda s, v: setattr(s, 'text_size', (s.width - 20, s.height - 10)))

    def on_state(self, instance, value):
        if value == 'down':
            self._long_press_fired = False
            self.long_press_trigger = Clock.schedule_once(self._on_long_press, self.long_press_time)
        elif self.long_press_trigger:
            Clock.unschedule(self.long_press_trigger)
            self.long_press_trigger = None

    def _on_long_press(self, dt):
        self.long_press_trigger = None
        self._long_press_fired = True
        self.dispatch('on_long_press')

    def on_long_press(self, *args): pass

    def on_touch_up(self, touch):
        if self._long_press_fired and touch.grab_current is self:
            touch.ungrab(self)
            self._touch = None
            self._long_press_fired = False
            self.state = 'normal'
            return True
        return super().on_touch_up(touch)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            if self.state == 'down':
                Color(*[min(c * 1.6, 1) for c in self.original_color[:3]], 1)
            else:
                Color(*self.bg_color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)
            if self.border_color[3] > 0 and self.width > 4 and self.height > 4:
                Color(*self.border_color)
                Line(rounded_rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2, self.radius[0][0]), width=1.2)

class RowButton(ButtonBehavior, BoxLayout):
    bg_color = ListProperty([0.1, 0.4, 0.8, 1])

    def __init__(self, left_text, right_text, bg_color=(0.1, 0.4, 0.8, 1), radius=15, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.padding = [20, 10, 20, 10]
        self.spacing = 10
        self.original_color = list(bg_color)
        self.bg_color = list(bg_color)
        self.radius = [(radius, radius), (radius, radius), (radius, radius), (radius, radius)]
        self.left_lbl = Label(text=left_text, markup=True, halign='left', valign='middle')
        self.left_lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self.right_lbl = Label(text=right_text, markup=True, halign='right', valign='middle')
        self.right_lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self.add_widget(self.left_lbl)
        self.add_widget(self.right_lbl)
        self.bind(pos=self.update_canvas, size=self.update_canvas, state=self.update_canvas, bg_color=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            if self.state == 'down':
                Color(*[min(c * 1.6, 1) for c in self.original_color[:3]], 1)
            else:
                Color(*self.bg_color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)

    def update_texts(self, left_text, right_text):
        self.left_lbl.text = left_text
        self.right_lbl.text = right_text

class BgLabel(Label):
    bg_color = ListProperty([0, 0, 0, 0])

    def __init__(self, radius=8, **kwargs):
        super().__init__(**kwargs)
        self.radius = [(radius, radius), (radius, radius), (radius, radius), (radius, radius)]
        self.bind(pos=self.update_canvas, size=self.update_canvas, bg_color=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg_color)
            RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)

class CalendarButton(Button):
    def __init__(self, date_str, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = (0, 0, 0, 0)
        self.markup = True
        self.halign = 'center'
        self.valign = 'middle'
        self.padding = [0, 15]
        self.date_str = date_str
        self.bind(pos=self.update_canvas, size=self.update_canvas, state=self.update_canvas)
        self.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self.update_look()

    def set_date(self, date_str):
        self.date_str = date_str
        self.update_look()

    def update_look(self, *args):
        self.text = f"[color=#FFFFFF][size=6sp] [/size][/color]\n[color=#111111][size=17sp][b]{self.date_str}[/b][/size][/color]"

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            if self.state == 'down':
                Color(0.85, 0.85, 0.85, 1)
            else:
                Color(0.98, 0.98, 0.98, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[(12, 12), (12, 12), (12, 12), (12, 12)])
            if self.state == 'down':
                Color(0.7, 0.15, 0.15, 1)
            else:
                Color(0.9, 0.25, 0.25, 1)
            RoundedRectangle(pos=(self.x, self.y + self.height * 0.7), size=(self.width, self.height * 0.3), radius=[(0, 0), (0, 0), (12, 12), (12, 12)])
            Color(0.15, 0.15, 0.15, 1)
            hw = self.width * 0.14
            hh = self.height * 0.22
            y_ring = self.y + self.height * 0.90
            RoundedRectangle(pos=(self.x + self.width * 0.2, y_ring), size=(hw, hh), radius=[(4, 4), (4, 4), (4, 4), (4, 4)])
            RoundedRectangle(pos=(self.x + self.width * 0.8 - hw, y_ring), size=(hw, hh), radius=[(4, 4), (4, 4), (4, 4), (4, 4)])

class EditButton(RoundedButton):
    def update_canvas(self, *args):
        super().update_canvas(*args)
        self.canvas.after.clear()
        with self.canvas.after:
            Color(1, 1, 1, 1)
            cx, cy, d = self.center_x, self.center_y, 14
            Line(points=[cx-d-3, cy-d+3, cx+d-3, cy+d+3], width=1.5)
            Line(points=[cx-d+3, cy-d-3, cx+d+3, cy+d+3], width=1.5)
            Line(points=[cx-d-3, cy-d+3, cx-d+3, cy-d-3], width=1.5)
            Line(points=[cx-d-4, cy-d-4, cx-d-3, cy-d+3], width=1.5)
            Line(points=[cx-d-4, cy-d-4, cx-d+3, cy-d-3], width=1.5)
            tip_x, tip_y = cx+d+6, cy+d+6
            Line(points=[cx+d-3, cy+d+3, tip_x, tip_y], width=1.5)
            Line(points=[cx+d+3, cy+d-3, tip_x, tip_y], width=1.5)
            Line(points=[cx+d, cy+d, tip_x, tip_y], width=1.8)

class CancelButton(RoundedButton):
    def __init__(self, bg_color=(0.7, 0.2, 0.2, 1), **kwargs):
        if 'text' in kwargs and kwargs['text']:
            kwargs['text'] = "    " + kwargs['text'].strip()
        super().__init__(bg_color=bg_color, **kwargs)

    def update_canvas(self, *args):
        super().update_canvas(*args)
        self.canvas.after.clear()
        with self.canvas.after:
            Color(1, 1, 1, 1)
            cx, cy = self.center_x, self.center_y
            if self.text.strip():
                lx = self.x + 40
                Line(points=[lx-10, cy-10, lx+10, cy+10], width=2)
                Line(points=[lx-10, cy+10, lx+10, cy-10], width=2)
            else:
                Line(points=[cx-12, cy-12, cx+12, cy+12], width=2)
                Line(points=[cx-12, cy+12, cx+12, cy-12], width=2)


class SlideBackButton(Widget):
    """Белый кружок справа со стрелкой влево. Тяни влево для перехода назад."""
    handle_pos = NumericProperty(1.0)

    def __init__(self, callback=None, text="<<< НАЗАД",
                 bg_color=(1, 0.45, 0, 1), **kwargs):
        super().__init__(**kwargs)
        self.callback   = callback
        self._bg        = list(bg_color)
        self._triggered = False
        self._touch_id  = None
        self._start_x   = 0.0
        self._start_hp  = 1.0
        self._lbl = Label(
            text=text, font_size='20sp', bold=True,
            color=(0, 0, 0, 1), halign='center', valign='middle'
        )
        self.add_widget(self._lbl)
        self.bind(pos=self._sync, size=self._sync, handle_pos=self._redraw)

    def _sync(self, *args):
        h = self.height
        lbl_w = max(1, self.width - h)
        self._lbl.pos       = (self.x, self.y)
        self._lbl.size      = (lbl_w, h)
        self._lbl.text_size = (lbl_w, h)
        self._redraw()

    def _hcx(self):
        pad    = self.height / 2.0
        usable = max(1.0, self.width - self.height)
        return self.x + pad + usable * self.handle_pos

    def _redraw(self, *args):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 4 or h < 4:
            return
        rp  = min(h / 2.0, 46)
        hcx = self._hcx()
        t   = 1.0 - self.handle_pos
        pad = 6
        cr  = h - pad * 2
        with self.canvas.before:
            Color(0, 0, 0, 0.22)
            RoundedRectangle(pos=(x + 5, y - 5), size=(w, h), radius=[(rp, rp)] * 4)
            Color(
                self._bg[0] * (1 - t) + 0.08 * t,
                self._bg[1] * (1 - t) + 0.72 * t,
                self._bg[2] * (1 - t) + 0.08 * t,
                1
            )
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[(rp, rp)] * 4)
            Color(1, 1, 1, 1)
            Ellipse(pos=(hcx - cr / 2.0, y + pad), size=(cr, cr))
            Color(0, 0, 0, 0.85)
            cy_c = y + h / 2.0
            aw   = cr * 0.26
            al   = cr * 0.28
            Line(points=[hcx + al * 0.55, cy_c,
                         hcx - al * 0.68, cy_c], width=3.2)
            Line(points=[hcx - al * 0.68, cy_c,
                         hcx - al * 0.68 + aw * 0.78, cy_c + aw * 0.62], width=3.2)
            Line(points=[hcx - al * 0.68, cy_c,
                         hcx - al * 0.68 + aw * 0.78, cy_c - aw * 0.62], width=3.2)

    def on_touch_down(self, touch):
        if self._triggered or not self.collide_point(*touch.pos):
            return False
        self._touch_id = touch.uid
        self._start_x  = touch.x
        self._start_hp = self.handle_pos
        return True

    def on_touch_move(self, touch):
        if touch.uid != self._touch_id or self._triggered:
            return False
        usable          = max(1, self.width * 0.6)
        delta           = (touch.x - self._start_x) / usable
        self.handle_pos = max(0.0, min(1.0, self._start_hp + delta))
        if self.handle_pos <= 0.04:
            self._triggered = True
            self._fire()
        return True

    def on_touch_up(self, touch):
        if touch.uid != self._touch_id:
            return False
        self._touch_id = None
        if not self._triggered and self.handle_pos > 0.04:
            Animation(handle_pos=1.0, duration=0.35, t='out_back').start(self)
        return True

    def _fire(self):
        Animation.cancel_all(self)
        anim = Animation(handle_pos=0.0, duration=0.10)
        def _done(a, w):
            if self.callback:
                self.callback()
            Clock.schedule_once(lambda dt: self._reset(), 0.55)
        anim.bind(on_complete=_done)
        anim.start(self)

    def _reset(self):
        self._triggered = False
        if self.parent:
            Animation(handle_pos=1.0, duration=0.35, t='out_back').start(self)
        else:
            self.handle_pos = 1.0


class NeonButton(Button):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1)
        self.bold = True
        self.font_size = '26sp'
        self.halign = 'center'
        self.valign = 'middle'
        self._pulse = 0.0
        self._pulse_dir = 1
        self._anim_event = Clock.schedule_interval(self._tick, 1/20)
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        self.bind(size=lambda s, v: setattr(s, 'text_size', (s.width - 20, s.height - 10)))

    def _tick(self, dt):
        self._pulse += dt * 1.2 * self._pulse_dir
        if self._pulse >= 1.0:
            self._pulse = 1.0
            self._pulse_dir = -1
        elif self._pulse <= 0.0:
            self._pulse = 0.0
            self._pulse_dir = 1
        self._redraw()

    def on_parent(self, instance, value):
        if value is None and self._anim_event:
            self._anim_event.cancel()
            self._anim_event = None

    def _redraw(self, *args):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w <= 0 or h <= 0:
            return
        r = 16
        p = self._pulse
        pressed = self.state == 'down'
        bright = 0.7 + 0.3 * p if not pressed else 0.4
        with self.canvas.before:
            Color(0.0, 0.0, 0.06, 1)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[(r, r), (r, r), (r, r), (r, r)])
            Color(0.0, 0.5, 1.0, 0.06 * bright)
            RoundedRectangle(pos=(x-7, y-7), size=(w+14, h+14), radius=[(r+7, r+7), (r+7, r+7), (r+7, r+7), (r+7, r+7)])
            Color(0.0, 0.6, 1.0, 0.10 * bright)
            RoundedRectangle(pos=(x-5, y-5), size=(w+10, h+10), radius=[(r+5, r+5), (r+5, r+5), (r+5, r+5), (r+5, r+5)])
            Color(0.0, 0.7, 1.0, 0.16 * bright)
            RoundedRectangle(pos=(x-3, y-3), size=(w+6, h+6), radius=[(r+3, r+3), (r+3, r+3), (r+3, r+3), (r+3, r+3)])
            Color(0.0, 0.0, 0.06, 1)
            RoundedRectangle(pos=(x+2, y+2), size=(w-4, h-4), radius=[(r-1, r-1), (r-1, r-1), (r-1, r-1), (r-1, r-1)])
            Color(0.0, 0.75, 1.0, 0.55 * bright)
            RoundedRectangle(pos=(x+2, y+2), size=(w-4, h-4), radius=[(r-1, r-1), (r-1, r-1), (r-1, r-1), (r-1, r-1)])
            Color(0.0, 0.0, 0.06, 1)
            RoundedRectangle(pos=(x+5, y+5), size=(w-10, h-10), radius=[(r-4, r-4), (r-4, r-4), (r-4, r-4), (r-4, r-4)])
            Color(0.4, 0.9, 1.0, 0.18 * bright)
            RoundedRectangle(pos=(x+5, y+5), size=(w-10, h-10), radius=[(r-4, r-4), (r-4, r-4), (r-4, r-4), (r-4, r-4)])
            Color(0.0, 0.0, 0.06, 1)
            RoundedRectangle(pos=(x+8, y+8), size=(w-16, h-16), radius=[(r-6, r-6), (r-6, r-6), (r-6, r-6), (r-6, r-6)])

class BadgeLabel(Label):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.markup, self.bold, self.font_size, self.color = True, True, '13sp', (1, 1, 1, 1)
        self.size_hint, self.size, self.pos_hint = (None, None), (80, 32), {'center_y': 0.5}
        self.halign, self.valign = 'center', 'middle'
        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(0.2, 0.4, 0.6, 0.8)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[(8, 8), (8, 8), (8, 8), (8, 8)])

class AppPopup(Popup):
    def on_open(self):
        app = App.get_running_app()
        if app:
            app.active_popups = getattr(app, 'active_popups', 0) + 1
        super().on_open()

    def on_dismiss(self):
        self.is_dismissing_flag = True
        app = App.get_running_app()
        if app:
            app.active_popups = max(0, getattr(app, 'active_popups', 0) - 1)
            app.last_popup_close = time.time()
        super().on_dismiss()

class TopMenuPopup(AppPopup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title_align, self.title_size, self.separator_height = 'center', '20sp', 0
        self.background_color, self.pos_hint = (0.12, 0.12, 0.12, 0.95), {'top': 1.0}


# ═══════════════════════════════════════════════════════════════════
#  СТАРТОВЫЙ ЭКРАН: капсульные кнопки + неоновые карточки-показатели
#  (новый дизайн; логика данных и расчётов не менялась)
# ═══════════════════════════════════════════════════════════════════
class CapsuleButton(ButtonBehavior, Label):
    """Кнопка-капсула (полностью скруглённые торцы) с тёмно-синей заливкой."""
    def __init__(self, text='', **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self.markup = True
        self.bold = True
        self.color = (0.8, 0.85, 0.9, 1)
        self.font_size = '24sp'
        self.halign = 'center'
        self.valign = 'middle'
        self.border_col = (0.165, 0.29, 0.498, 1)    # #2A4A7F
        self.fill_normal = (0.094, 0.145, 0.259, 1)  # #182542
        self.fill_press = (0.063, 0.094, 0.169, 1)   # #10182B
        self.bind(pos=self._draw, size=self._draw, state=self._draw)
        self.bind(size=lambda s, v: setattr(s, 'text_size', v))

    def _draw(self, *a):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 4 or h < 4:
            return
        r = h / 2.0
        with self.canvas.before:
            Color(*self.border_col)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[(r, r)] * 4)
            f = self.fill_press if self.state == 'down' else self.fill_normal
            Color(*f)
            RoundedRectangle(pos=(x + 3, y + 3), size=(w - 6, h - 6), radius=[(r - 3, r - 3)] * 4)


class MenuIcon(Widget):
    """Вектор-иконка карточки (карта+монета / два человечка / график+стрелка)."""
    def __init__(self, kind='debt', color=(1, 1, 1, 1), **kwargs):
        super().__init__(**kwargs)
        self.kind = kind
        self.icon_color = list(color)
        self.size_hint_x = None
        self.width = 128
        self.bind(pos=self._draw, size=self._draw)

    def set_color(self, color):
        self.icon_color = list(color)
        self._draw()

    def _draw(self, *a):
        self.canvas.after.clear()
        if self.width < 4 or self.height < 4:
            return
        k = 2.85          # масштаб относительно исходной раскладки в dp
        x = self.x + 8
        cy = self.center_y
        col = self.icon_color
        c = (col[0], col[1], col[2], col[3] if len(col) > 3 else 1)
        lw = 3.4
        with self.canvas.after:
            Color(*c)
            if self.kind == 'debt':
                # тело карты
                Line(rounded_rectangle=(x, cy - 12*k, 28*k, 18*k, 3*k), width=lw)
                # полоса
                Line(points=[x, cy - 4*k, x + 28*k, cy - 4*k], width=lw)
                # монета
                Line(circle=(x + 26*k, cy + 8*k, 6*k), width=lw)
            elif self.kind == 'users':
                # человек 1 (передний, слева)
                Line(circle=(x + 10*k, cy + 6*k, 5*k), width=lw)
                Line(points=[x + 2*k, cy - 12*k, x + 2*k, cy - 2*k, x + 18*k, cy - 2*k, x + 18*k, cy - 12*k], width=lw)
                # человек 2 (сзади, справа)
                Line(circle=(x + 26*k, cy + 2*k, 4*k), width=lw)
                Line(points=[x + 18*k, cy - 12*k, x + 18*k, cy - 4*k, x + 34*k, cy - 4*k, x + 34*k, cy - 12*k], width=lw)
            elif self.kind == 'profit':
                # три столбика
                Line(rounded_rectangle=(x, cy - 12*k, 6*k, 10*k, 1.5*k), width=lw)
                Line(rounded_rectangle=(x + 10*k, cy - 12*k, 6*k, 16*k, 1.5*k), width=lw)
                Line(rounded_rectangle=(x + 20*k, cy - 12*k, 6*k, 24*k, 1.5*k), width=lw)
                # стрелка вверх
                Line(points=[x - 2*k, cy, x + 10*k, cy + 8*k, x + 25*k, cy + 18*k], width=lw)
                Line(points=[x + 17*k, cy + 18*k, x + 25*k, cy + 18*k, x + 25*k, cy + 10*k], width=lw)


class StatCard(ButtonBehavior, BoxLayout):
    """Карточка-показатель с неоновой цветной рамкой и тёмной заливкой."""
    def __init__(self, kind='debt', title='', accent=(1, 1, 1, 1), on_tap=None, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self._on_tap = on_tap
        if on_tap:
            self.bind(on_release=lambda *a: self._on_tap())
        self.accent = list(accent)
        self.size_hint_y = None
        self.height = 255
        self.padding = [28, 16, 24, 16]
        self.spacing = 16
        self.icon = MenuIcon(kind=kind, color=(accent[0], accent[1], accent[2], 1))
        txt = BoxLayout(orientation='vertical', spacing=14)
        txt.add_widget(Widget())  # верхняя распорка-центровщик
        self.title_lbl = Label(text=title, font_size='19sp', bold=True,
                               color=(0.6, 0.65, 0.7, 1), halign='left', valign='middle',
                               size_hint_y=None)
        self.title_lbl.bind(width=lambda s, v: setattr(s, 'text_size', (v, None)),
                            texture_size=lambda s, v: setattr(s, 'height', v[1]))
        self.value_lbl = Label(text='', markup=True, font_size='31sp', bold=True,
                               color=(accent[0], accent[1], accent[2], 1),
                               halign='left', valign='middle', size_hint_y=None)
        self.value_lbl.bind(width=lambda s, v: setattr(s, 'text_size', (v, None)),
                            texture_size=lambda s, v: setattr(s, 'height', v[1]))
        txt.add_widget(self.title_lbl)
        txt.add_widget(self.value_lbl)
        txt.add_widget(Widget())  # нижняя распорка-центровщик
        self.add_widget(self.icon)
        self.add_widget(txt)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *a):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 4 or h < 4:
            return
        a = self.accent
        r = 60
        with self.canvas.before:
            Color(a[0], a[1], a[2], 1)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[(r, r)] * 4)
            Color(0.07, 0.086, 0.133, 1)   # #121622
            RoundedRectangle(pos=(x + 6, y + 6), size=(w - 12, h - 12), radius=[(r - 6, r - 6)] * 4)
            if self._on_tap:
                Color(a[0], a[1], a[2], 0.9)
                pcx, pcy, d = x + w - 82, y + 74, 22
                Line(circle=(pcx, pcy, 60), width=2.6)
                Line(points=[pcx - d - 6, pcy - d + 6, pcx + d - 6, pcy + d + 6], width=3.4)
                Line(points=[pcx - d + 6, pcy - d - 6, pcx + d + 6, pcy + d + 6], width=3.4)
                Line(points=[pcx - d - 6, pcy - d + 6, pcx - d + 6, pcy - d - 6], width=3.4)
                Line(points=[pcx - d - 8, pcy - d - 8, pcx - d - 6, pcy - d + 6], width=3.4)
                Line(points=[pcx - d - 8, pcy - d - 8, pcx - d + 6, pcy - d - 6], width=3.4)
                tip_x, tip_y = pcx + d + 12, pcy + d + 12
                Line(points=[pcx + d - 6, pcy + d + 6, tip_x, tip_y], width=3.4)
                Line(points=[pcx + d + 6, pcy + d - 6, tip_x, tip_y], width=3.4)
                Line(points=[pcx + d, pcy + d, tip_x, tip_y], width=3.6)

    def set_value(self, text, color=None):
        self.value_lbl.text = text
        if color is not None:
            self.value_lbl.color = color

    def set_accent(self, accent):
        self.accent = list(accent)
        try:
            self.icon.set_color((self.accent[0], self.accent[1], self.accent[2], 1))
        except Exception:
            pass
        self._draw()


class TapTextRow(ButtonBehavior, Label):
    """Нажимаемая строка текста: высота сама подстраивается под текст (1, 2, 3 строки)."""
    def __init__(self, **kw):
        self.min_h = kw.pop('min_h', 64)
        self._fill = kw.pop('fill', (0.12, 0.15, 0.21, 1))
        self._edge = kw.pop('edge', (0.45, 0.5, 0.6, 0.55))
        kw.setdefault('markup', True)
        kw.setdefault('halign', 'left')
        kw.setdefault('valign', 'middle')
        kw.setdefault('size_hint_y', None)
        kw.setdefault('height', self.min_h)
        super().__init__(**kw)
        self.bind(width=lambda s, v: setattr(s, 'text_size', (v - 24, None)),
                  texture_size=lambda s, ts: setattr(s, 'height', max(s.min_h, ts[1] + 18)),
                  pos=self._bg, size=self._bg, state=self._bg)

    def _bg(self, *a):
        self.canvas.before.clear()
        with self.canvas.before:
            f = self._fill
            Color(*((min(1, f[0] + 0.08), min(1, f[1] + 0.11), min(1, f[2] + 0.15), 1) if self.state == 'down' else f))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[(12, 12)] * 4)
            Color(*self._edge)   # тонкая окантовка
            Line(rounded_rectangle=(self.x + 1, self.y + 1, self.width - 2, self.height - 2, 12), width=1.0)


class QuickDebtRow(ButtonBehavior, BoxLayout):
    """Крупная неоновая карточка-строка для быстрого списка долгов."""
    def __init__(self, name='', amount_text='', accent=(1, 1, 1, 1), amt_color=None, **kw):
        super().__init__(**kw)
        self.orientation = 'horizontal'
        self.accent = list(accent)
        self.size_hint_y = None
        self.height = 158
        self.padding = [30, 14, 76, 14]
        self.spacing = 8
        self.lbl_name = Label(text=f"[b]{name}[/b]", markup=True, font_size='25sp',
                              color=(1, 1, 1, 1), halign='left', valign='middle', size_hint_x=0.46)
        self.lbl_name.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self.lbl_name.bind(width=lambda *a: self._fit(self.lbl_name, 25, 12),
                           text=lambda *a: self._fit(self.lbl_name, 25, 12))
        ac = amt_color if amt_color else accent
        self.lbl_amt = Label(text=f"[b]{amount_text}[/b]", markup=True, font_size='27sp',
                             color=(ac[0], ac[1], ac[2], 1), halign='right', valign='middle', size_hint_x=0.54)
        self.lbl_amt.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self.lbl_amt.bind(width=lambda *a: self._fit(self.lbl_amt, 27, 12),
                          text=lambda *a: self._fit(self.lbl_amt, 27, 12))
        self.add_widget(self.lbl_name)
        self.add_widget(self.lbl_amt)
        self.bind(pos=self._draw, size=self._draw)

    def _fit(self, lbl, maxsp, minsp):
        from kivy.core.text import Label as CoreLabel
        from kivy.metrics import sp
        avail = lbl.width - 6
        if avail < 10:
            return
        for size in range(maxsp, minsp - 1, -1):
            cl = CoreLabel(text=lbl.text, font_size=sp(size), markup=True)
            try:
                cl.refresh()
                w = cl.texture.size[0]
            except Exception:
                w = 0
            if w <= avail:
                lbl.font_size = '%dsp' % size
                return
        lbl.font_size = '%dsp' % minsp

    def _draw(self, *a):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 4 or h < 4:
            return
        a = self.accent
        r = 26
        with self.canvas.before:
            Color(a[0], a[1], a[2], 1)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[(r, r)] * 4)
            Color(0.07, 0.086, 0.133, 1)
            RoundedRectangle(pos=(x + 3, y + 3), size=(w - 6, h - 6), radius=[(r - 3, r - 3)] * 4)
            pcx, pcy, d = x + w - 46, y + h / 2.0, 12
            Color(a[0], a[1], a[2], 0.85)
            Line(circle=(pcx, pcy, 30), width=1.8)
            Line(points=[pcx - d - 3, pcy - d + 3, pcx + d - 3, pcy + d + 3], width=2.0)
            Line(points=[pcx - d + 3, pcy - d - 3, pcx + d + 3, pcy + d + 3], width=2.0)
            Line(points=[pcx - d - 3, pcy - d + 3, pcx - d + 3, pcy - d - 3], width=2.0)
            Line(points=[pcx - d - 4, pcy - d - 4, pcx - d - 3, pcy - d + 3], width=2.0)
            Line(points=[pcx - d - 4, pcy - d - 4, pcx - d + 3, pcy - d - 3], width=2.0)
            _tx, _ty = pcx + d + 6, pcy + d + 6
            Line(points=[pcx + d - 3, pcy + d + 3, _tx, _ty], width=2.0)
            Line(points=[pcx + d + 3, pcy + d - 3, _tx, _ty], width=2.0)
            Line(points=[pcx + d, pcy + d, _tx, _ty], width=2.2)


class PhotoAvatar(Widget):
    """Круглое фото пользователя (avatar.png рядом с main.py). Если файла нет — силуэт."""
    def __init__(self, filename='avatar.png', ring=(0.2, 0.75, 0.84, 1), **kw):
        super().__init__(**kw)
        self.ring = list(ring)
        self.texture = None
        from kivy.core.image import Image as CoreImage
        # 1) необязательная замена: если рядом лежит свой файл фото — берём его
        try:
            candidates = ['avatar.png', 'avatar.jpg', 'avatar.jpeg',
                          'foto.png', 'foto.jpg', 'photo.png', 'photo.jpg', 'me.jpg', 'me.png']
            for name in candidates:
                p = os.path.join(BASE_PATH, name)
                if os.path.exists(p):
                    self.texture = CoreImage(p).texture
                    break
        except Exception:
            self.texture = None
        # 2) иначе — фото, вшитое в код (base64)
        if self.texture is None:
            try:
                import base64 as _b64
                import io as _io
                data = _b64.b64decode(_AVATAR_B64)
                self.texture = CoreImage(_io.BytesIO(data), ext='jpg').texture
            except Exception:
                self.texture = None
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *a):
        self.canvas.before.clear()
        w, h = self.width, self.height
        if w < 4 or h < 4:
            return
        d = min(w, h)
        x = self.x + (w - d) / 2.0
        y = self.y + (h - d) / 2.0
        cx, cy = x + d / 2.0, y + d / 2.0
        with self.canvas.before:
            if self.texture is not None:
                Color(1, 1, 1, 1)
                # круглая обрезка: рисуем текстуру внутри эллипса
                Ellipse(pos=(x, y), size=(d, d), texture=self.texture)
            else:
                Color(0.14, 0.16, 0.20, 1)
                Ellipse(pos=(x, y), size=(d, d))
                Color(0.4, 0.45, 0.52, 1)
                hd = d * 0.30
                Ellipse(pos=(cx - hd / 2.0, y + d * 0.46), size=(hd, hd))
                Ellipse(pos=(cx - d * 0.27, y + d * 0.10), size=(d * 0.54, d * 0.42))
            for i, a_ in enumerate((0.10, 0.18, 0.9)):
                Color(self.ring[0], self.ring[1], self.ring[2], a_)
                Line(circle=(cx, cy, d / 2.0 - 1 - i), width=2.6 if i == 2 else 5.0)


class MainMenu(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        # Фон — на всю ширину экрана (на отдельном слое FloatLayout, а не на self.canvas,
        # т.к. у Screen в canvas.before лежит PushMatrix — его нельзя стирать).
        self.bg_layer = FloatLayout()
        self.bg_layer.bind(pos=self._draw_bg, size=self._draw_bg)

        # Колонка контента — 80% ширины, по центру.
        col = BoxLayout(orientation='vertical', size_hint=(0.8, 1),
                        pos_hint={'center_x': 0.5, 'center_y': 0.5},
                        padding=[0, 24, 0, 24], spacing=34)

        btn_uchet = CapsuleButton(text="ОТКРЫТЬ УЧЁТ", size_hint=(1, None), height=192)
        btn_uchet.bind(on_release=lambda x: setattr(self.manager, 'current', 'clients_screen'))

        self.card_debt = StatCard(kind='debt', title="МОЙ ДОЛГ", accent=(1.0, 0.322, 0.322, 1),
                                  on_tap=lambda: self._open_quick_list('creditors'))       # #FF5252
        self.card_clients = StatCard(kind='users', title="КЛИЕНТЫ ДОЛЖНЫ", accent=(0.412, 0.941, 0.682, 1),
                                     on_tap=lambda: self._open_quick_list('clients'))  # #69F0AE
        self.card_profit = StatCard(kind='profit', title="ЧИСТАЯ ПРИБЫЛЬ", accent=(1.0, 0.843, 0.251, 1))   # #FFD740

        exit_btn = CapsuleButton(text="ВЫЙТИ", size_hint=(1, None), height=176)
        exit_btn.bind(on_release=lambda x: App.get_running_app().stop())

        col.add_widget(Widget(size_hint_y=1))
        col.add_widget(PhotoAvatar(size_hint=(1, None), height=340))
        col.add_widget(Widget(size_hint_y=None, height=4))
        col.add_widget(btn_uchet)
        col.add_widget(self.card_debt)
        col.add_widget(self.card_clients)
        col.add_widget(self.card_profit)
        col.add_widget(exit_btn)
        ver = Label(text=f"версия {APP_VERSION}", font_size='13sp', color=(0.45, 0.5, 0.58, 1),
                    size_hint_y=None, height=40)
        col.add_widget(ver)
        col.add_widget(Widget(size_hint_y=1))

        self.bg_layer.add_widget(col)
        self.add_widget(self.bg_layer)

    def _draw_bg(self, *a):
        self.bg_layer.canvas.before.clear()
        with self.bg_layer.canvas.before:
            Color(0.059, 0.071, 0.102, 1)   # #0F121A
            Rectangle(pos=self.bg_layer.pos, size=self.bg_layer.size)

    def on_enter(self):
        self.update_cards()

    def update_cards(self):
        app = App.get_running_app()
        if not app:
            return
        tot_debt, my_debt, _, profit = app.get_totals()
        _red = (1.0, 0.322, 0.322, 1)
        _green = (0.412, 0.941, 0.682, 1)
        _gray = (0.6, 0.65, 0.7, 1)
        if my_debt > 0.5:
            self.card_debt.title_lbl.text = "МОЙ ДОЛГ"
            self.card_debt.set_accent(_red)
            self.card_debt.set_value(f"{rub(my_debt)} \u20bd", color=_red)
        elif my_debt < -0.5:
            self.card_debt.title_lbl.text = "ПЕРЕПЛАТА"
            self.card_debt.set_accent(_green)
            self.card_debt.set_value(f"{rub(abs(my_debt))} \u20bd", color=_green)
        else:
            self.card_debt.title_lbl.text = "МОЙ ДОЛГ"
            self.card_debt.set_accent(_red)
            self.card_debt.set_value("0 \u20bd", color=_gray)
        self.card_clients.set_value(f"{rub(tot_debt)} \u20bd")
        if profit >= 0:
            self.card_profit.set_value(f"{rub(profit)} \u20bd", color=(1.0, 0.843, 0.251, 1))
        else:
            self.card_profit.set_value(f"-{rub(abs(profit))} \u20bd", color=(1.0, 0.322, 0.322, 1))

    # ── БЫСТРЫЙ ДОСТУП К ДОЛГАМ ПРЯМО СО СТАРТОВОЙ ──
    def _refresh_all(self):
        self.update_cards()
        try:
            if self.manager and self.manager.has_screen('clients_screen'):
                self.manager.get_screen('clients_screen').refresh_list()
        except Exception:
            pass

    def _open_quick_list(self, kind):
        app = App.get_running_app()
        if not app:
            return
        m_indices, o_idx, b_idx, c_idx = app.get_special_clients()
        special = set(i for i in (o_idx, b_idx, c_idx, app.plenka_index()) if i is not None)
        if kind == 'creditors':
            title = "МОЙ ДОЛГ — КОМУ Я ДОЛЖЕН"
            accent = (1.0, 0.322, 0.322, 1)
            all_idx = list(m_indices)
        else:
            title = "КЛИЕНТЫ — КТО МНЕ ДОЛЖЕН"
            accent = (0.412, 0.941, 0.682, 1)
            all_idx = [i for i in range(len(app.clients)) if i not in special and i not in m_indices]

        state = {'show_all': False}
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=18, size_hint_y=None, padding=[6, 10, 6, 10])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        pop = TopMenuPopup(title=title, content=BoxLayout(orientation='vertical', spacing=10, padding=[10, 10, 10, 10]),
                           size_hint=(0.95, 0.9))
        pop.title_size = '18sp'
        pop.background_color = (0.043, 0.055, 0.08, 1)

        def rebuild():
            grid.clear_widgets()
            if state['show_all']:
                shown = all_idx
            else:
                shown = [i for i in all_idx if abs(safe_float(app.clients[i].get('debt', 0))) > 0.001]
            if not shown:
                lbl = Label(text="[color=#5A6472]Нет активных долгов[/color]", markup=True,
                            font_size='17sp', size_hint_y=None, height=120, halign='center', valign='middle')
                lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
                grid.add_widget(lbl)
            for i in shown:
                c = app.clients[i]
                name = c.get('name', '').upper()
                val = safe_float(c.get('debt', 0))
                # переплата (< 0) — зелёным и без минуса, как на карточке;
                # реальный долг (>= 0) — акцентным цветом списка
                if val < -0.001:
                    amt_color = (0.412, 0.941, 0.682)
                    amount_text = f"{rub(abs(val))} \u20bd"
                else:
                    amt_color = accent
                    amount_text = f"{rub(c.get('debt', 0))} \u20bd"
                row = QuickDebtRow(name=name, amount_text=amount_text,
                                   accent=accent, amt_color=amt_color)
                row.bind(on_release=lambda x, idx=i: self._quick_edit_one(idx, pop))
                grid.add_widget(row)

        rebuild()

        btn_toggle = RoundedButton(text="ПОКАЗАТЬ ВСЕХ", bg_color=(0.25, 0.3, 0.42, 1),
                                   font_size='19sp', bold=True, radius=28)

        def _toggle(x):
            state['show_all'] = not state['show_all']
            btn_toggle.text = "ТОЛЬКО С ДОЛГОМ" if state['show_all'] else "ПОКАЗАТЬ ВСЕХ"
            rebuild()
        btn_toggle.bind(on_release=_toggle)

        btn_close = CancelButton(text="ЗАКРЫТЬ", bg_color=(0.6, 0.2, 0.2, 1),
                                 font_size='21sp', bold=True)
        btn_close.bind(on_release=lambda x: pop.dismiss())
        btn_back = RoundedButton(text="НАЗАД", bg_color=(1, 0.45, 0, 1),
                                 font_size='21sp', bold=True, radius=28)
        btn_back.bind(on_release=lambda x: pop.dismiss())

        pop.content.add_widget(scroll)
        btn_toggle.size_hint_y = None
        btn_toggle.height = 100
        pop.content.add_widget(btn_toggle)
        nav_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=122, spacing=14)
        nav_row.add_widget(btn_back)
        nav_row.add_widget(btn_close)
        pop.content.add_widget(nav_row)
        pop._rebuild_list = rebuild   # чтобы обновить после правки
        pop.open()

    def _stub_popup(self, title, msg):
        ClientsScreen._stub_popup(self, title, msg)

    def _quick_edit_one(self, idx, list_pop):
        app = App.get_running_app()
        if not app:
            return
        c = app.clients[idx]
        content = BoxLayout(orientation='vertical', spacing=30, padding=[18, 16, 18, 16])
        pop = TopMenuPopup(title=c.get('name', '').upper(), content=content, size_hint=(0.94, 0.82))
        pop.background_color = (0.043, 0.055, 0.08, 1)

        # ── ТЕКУЩИЙ ДОЛГ — крупно, вверху ──
        head = BoxLayout(orientation='vertical', size_hint_y=None, height=228, padding=[16, 16, 16, 18], spacing=6)
        def _draw_head(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.2, 0.75, 0.84, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(24, 24)] * 4)
                Color(0.08, 0.10, 0.15, 1)
                RoundedRectangle(pos=(w.x + 3, w.y + 3), size=(w.width - 6, w.height - 6), radius=[(21, 21)] * 4)
        head.bind(pos=_draw_head, size=_draw_head)
        cap_head = Label(text="[b]ТЕКУЩИЙ ДОЛГ[/b]", markup=True, font_size='15sp',
                         color=(0.5, 0.78, 0.85, 1), halign='center', valign='middle', size_hint_y=0.36)
        cap_head.bind(size=lambda s, v: setattr(s, 'text_size', v))
        val_head = Label(text=f"[b][color=#FFD54F]{rub(c.get('debt', '0'))} \u20bd[/color][/b]",
                         markup=True, font_size='29sp', halign='center', valign='middle', size_hint_y=0.64)
        val_head.bind(size=lambda s, v: setattr(s, 'text_size', v))
        head.add_widget(cap_head)
        head.add_widget(val_head)
        content.add_widget(head)

        content.add_widget(Label(text="[b]СКОЛЬКО ОТДАЛ (ОТНЯТЬ)[/b]", markup=True, font_size='17sp',
                                 color=(0.4, 0.8, 1, 1), halign='center', valign='middle',
                                 size_hint_y=None, height=38))
        in_minus = _dark_input(hint_text="Сумма оплаты...", input_type='number', input_filter='float')
        content.add_widget(_bordered_field(in_minus, (0.4, 0.8, 1, 1), 170, 0.6))
        content.add_widget(Label(text="ИЛИ ИЗМЕНИТЬ ДОЛГ ВРУЧНУЮ", font_size='14sp',
                                 color=(0.55, 0.6, 0.66, 1), halign='center', valign='middle',
                                 size_hint_y=None, height=32))
        in_d = _dark_input(text=format_num_simple(c.get('debt', '0')), input_type='number', input_filter='float')
        content.add_widget(_sign_field(in_d, (0.45, 0.5, 0.6, 1), 156))
        btn_save = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.62, 0.42, 1),
                                 bold=True, radius=24, font_size='21sp')

        def do_save(x):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            pop.is_dismissing_flag = True
            minus_val = safe_float(in_minus.text)
            d_val = payment_result(c.get('debt', '0'), minus_val) if minus_val > 0 else in_d.text
            ok, message = change_balance(app, c, d_val, op='оплата' if minus_val > 0 else 'правка долга')
            if not ok:
                pop.is_dismissing_flag = False
                self._stub_popup('ДОЛГ', message)
                return
            self._refresh_all()
            pop.dismiss()
            try:
                if list_pop and getattr(list_pop, '_rebuild_list', None):
                    list_pop._rebuild_list()
            except Exception:
                pass

        btn_save.bind(on_release=do_save)
        btn_save.size_hint_y = None
        btn_save.height = 110
        content.add_widget(btn_save)
        btn_back = RoundedButton(text="НАЗАД", bg_color=(1, 0.45, 0, 1),
                                 bold=True, radius=24, font_size='21sp')
        btn_back.bind(on_release=lambda x: pop.dismiss())   # назад к списку
        btn_close = CancelButton(text="ЗАКРЫТЬ", bg_color=(0.6, 0.2, 0.2, 1),
                                 bold=True, font_size='21sp')
        def _close_all(x):
            pop.dismiss()
            try:
                if list_pop:
                    list_pop.dismiss()
            except Exception:
                pass
        btn_close.bind(on_release=_close_all)   # выйти полностью
        nav_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=110, spacing=14)
        nav_row.add_widget(btn_back)
        nav_row.add_widget(btn_close)
        content.add_widget(nav_row)
        content.add_widget(Widget(size_hint_y=1))   # прижать содержимое вверх
        pop.open()


# ═══════════════════════════════════════════════════════════════════
#  НОВЫЕ ВИДЖЕТЫ ДЛЯ ДИЗАЙНА ЦЕНТРАЛЬНОЙ СТРАНИЦЫ
# ═══════════════════════════════════════════════════════════════════
class ClickBox(ButtonBehavior, BoxLayout):
    """Прозрачный кликабельный контейнер (аватар + текст)."""
    pass


class Avatar(Widget):
    """Круглый аватар с силуэтом человека (рисуется через canvas)."""
    def __init__(self, tint=(0.23, 0.23, 0.23, 1), fg=(0.72, 0.72, 0.72, 1), **kwargs):
        super().__init__(**kwargs)
        self.tint = list(tint)
        self.fg = list(fg)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *a):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 2 or h < 2:
            return
        d = min(w, h) * 0.92
        cx = x + w / 2.0
        cy = y + h / 2.0
        with self.canvas.before:
            Color(*self.tint)
            Ellipse(pos=(cx - d / 2.0, cy - d / 2.0), size=(d, d))
            Color(*self.fg)
            hd = d * 0.30
            Ellipse(pos=(cx - hd / 2.0, cy + d * 0.03), size=(hd, hd))
            sw = d * 0.54
            sh = d * 0.40
            Ellipse(pos=(cx - sw / 2.0, cy - d * 0.34), size=(sw, sh))


class IstClockButton(RoundedButton):
    """Сплошная синяя кнопка 'Ист' (история)."""
    def __init__(self, **kwargs):
        kwargs.setdefault('bg_color', (0.26, 0.45, 0.85, 1))
        super().__init__(text="Ист", **kwargs)
        self.markup = False
        self.bold = True
        self.font_size = '14sp'
        self.halign = 'center'
        self.valign = 'middle'
        self.bind(size=lambda s, v: setattr(s, 'text_size', (s.width - 6, s.height)))


class NeonIconButton(ButtonBehavior, Widget):
    """Неоновая кнопка с нарисованной иконкой и подписью (верхняя панель)."""
    def __init__(self, icon=None, label='', glow=(0.1, 0.78, 0.83), layout='top', **kwargs):
        super().__init__(**kwargs)
        self.icon = icon
        self.glow = list(glow)[:3]
        self.layout_mode = layout
        self._lbl = None
        if layout == 'top':
            self._lbl = Label(text=label, font_size='11sp', bold=True,
                              halign='center', valign='top', color=(1, 1, 1, 1))
            self.add_widget(self._lbl)
        elif layout == 'text':
            self._lbl = Label(text=label, font_size='15sp', bold=True,
                              halign='center', valign='middle', color=(1, 1, 1, 1))
            self.add_widget(self._lbl)
        self.bind(pos=self._sync, size=self._sync, state=self._sync)

    def _sync(self, *a):
        if self._lbl is not None:
            if self.layout_mode == 'top':
                self._lbl.pos = (self.x + 2, self.y + 8)
                self._lbl.size = (self.width - 4, self.height * 0.48)
                self._lbl.text_size = (self.width - 4, self.height * 0.48)
            else:
                self._lbl.pos = (self.x, self.y)
                self._lbl.size = (self.width, self.height)
                self._lbl.text_size = (self.width - 6, self.height)
        self._redraw()

    def _redraw(self, *a):
        self.canvas.before.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        if w < 4 or h < 4:
            return
        r = 26
        g = self.glow
        pressed = self.state == 'down'
        dim = 0.55 if pressed else 1.0
        with self.canvas.before:
            Color(0.05, 0.05, 0.07, 1)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[(r, r)] * 4)
            for exp, a_ in ((13, 0.04), (10, 0.06), (7, 0.10), (4, 0.15), (2, 0.22)):
                Color(g[0], g[1], g[2], a_ * dim)
                RoundedRectangle(pos=(x - exp, y - exp), size=(w + 2 * exp, h + 2 * exp), radius=[(r + exp, r + exp)] * 4)
            Color(g[0] * 0.14, g[1] * 0.14, g[2] * 0.14, 1)
            RoundedRectangle(pos=(x + 3, y + 3), size=(w - 6, h - 6), radius=[(r - 2, r - 2)] * 4)
            Color(g[0], g[1], g[2], 0.95 * dim)
            Line(rounded_rectangle=(x + 2, y + 2, w - 4, h - 4, r - 2), width=2.6)
        self._draw_icon(g, dim)

    def _draw_icon(self, g, dim):
        self.canvas.after.clear()
        if self.icon is None:
            return
        cx = self.center_x
        if self.layout_mode == 'top':
            iyc = self.y + self.height * 0.73
            s = min(self.width, self.height) * 0.155
        else:
            iyc = self.center_y
            s = min(self.width, self.height) * 0.30
        ic = [min(c * 1.5, 1.0) for c in g]
        with self.canvas.after:
            Color(ic[0], ic[1], ic[2], dim)
            if self.icon == 'plus':
                Line(points=[cx - s, iyc, cx + s, iyc], width=2.4)
                Line(points=[cx, iyc - s, cx, iyc + s], width=2.4)
            elif self.icon == 'chart':
                bw = s * 0.5
                base = iyc - s
                data = [(cx - s, s * 1.0), (cx - bw * 0.5, s * 1.7), (cx + bw * 0.7, s * 1.25)]
                for bx, bh in data:
                    Rectangle(pos=(bx, base), size=(bw, bh))
            elif self.icon == 'cart':
                Line(points=[cx - s, iyc + s * 0.5, cx - s * 0.7, iyc - s * 0.45,
                             cx + s * 0.95, iyc - s * 0.45, cx + s * 0.6, iyc + s * 0.5,
                             cx - s, iyc + s * 0.5], width=1.7)
                Line(points=[cx - s, iyc + s * 0.5, cx - s * 1.45, iyc + s * 1.0], width=1.7)
                Line(circle=(cx - s * 0.45, iyc - s * 0.75, s * 0.2), width=1.5)
                Line(circle=(cx + s * 0.5, iyc - s * 0.75, s * 0.2), width=1.5)
            elif self.icon == 'clock':
                Line(circle=(cx, iyc, s * 0.95), width=1.8)
                Line(points=[cx, iyc, cx, iyc + s * 0.55], width=1.8)
                Line(points=[cx, iyc, cx + s * 0.42, iyc], width=1.8)
            elif self.icon == 'pencil':
                bx0, by0 = cx - s * 0.7, iyc - s * 0.7
                Line(points=[bx0, by0, cx + s * 0.7, iyc + s * 0.7], width=2.6)
                Line(points=[bx0, by0, bx0 + s * 0.55, by0 - s * 0.12], width=2.2)
                Line(points=[bx0, by0, bx0 - s * 0.12, by0 + s * 0.55], width=2.2)
            elif self.icon == 'grid':
                half = s
                Line(rectangle=(cx - half, iyc - half, 2 * half, 2 * half), width=2.2)
                step = 2 * half / 4.0
                for k in (1, 2, 3):
                    Line(points=[cx - half + step * k, iyc - half, cx - half + step * k, iyc + half], width=1.6)
                    Line(points=[cx - half, iyc - half + step * k, cx + half, iyc - half + step * k], width=1.6)
            elif self.icon == 'refresh':
                Line(circle=(cx, iyc, s, 45, 340), width=2.6)
                a = math.radians(45)
                ex = cx + s * math.sin(a)
                ey = iyc + s * math.cos(a)
                Line(points=[ex, ey, ex - s * 0.45, ey + s * 0.02], width=2.6)
                Line(points=[ex, ey, ex + s * 0.02, ey + s * 0.45], width=2.6)


class ClientsScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation='vertical', padding=[10, 10, 10, 10], spacing=8)

        # ── ВЕРХНЯЯ ПАНЕЛЬ: 4 НЕОНОВЫЕ КНОПКИ ──
        top_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=192, spacing=8, padding=[40, 0, 40, 0])
        b_add = NeonIconButton(icon='plus', label='ДОБАВИТЬ\nКЛИЕНТА', glow=(0.1, 0.78, 0.83))
        b_add.bind(on_release=self.show_add_popup)
        # «ОТЧЕТЫ» заменены статистикой по месяцам (окно отчёта в коде осталось)
        b_rep = NeonIconButton(icon='grid', label='СТАТИСТИКА\nПО МЕСЯЦАМ', glow=(0.91, 0.64, 0.1))
        b_rep.bind(on_release=lambda *a: self.show_month_stats())
        b_zak = NeonIconButton(icon='cart', label='ЗАКУПКА\nБАНЕРОВ', glow=(0.69, 0.3, 0.88))
        b_zak.bind(on_release=self.show_zakupka_menu)
        top_box.add_widget(b_add)
        top_box.add_widget(b_rep)
        top_box.add_widget(b_zak)

        self.scroll = ScrollView()
        self.list_layout = GridLayout(cols=1, spacing=15, size_hint_y=None, padding=[26, 0, 26, 0])
        self.list_layout.bind(minimum_height=self.list_layout.setter('height'))
        self.scroll.add_widget(self.list_layout)

        def go_main_menu(instance=None):
            app = App.get_running_app()
            if not app:
                return
            if getattr(app, 'active_popups', 0) > 0:
                return
            if time.time() - getattr(app, 'last_popup_close', 0) < 0.5:
                return
            setattr(self.manager, 'current', 'main_menu')

        self.back_btn = RoundedButton(
            text="НАЗАД", bg_color=(1, 0.45, 0, 1),
            font_size='22sp', bold=True,
            size_hint=(0.35, None),
            height=117,
            radius=45,
            pos_hint={'center_x': 0.5}
        )
        self.back_btn.bind(on_release=lambda x: go_main_menu())

        self.layout.add_widget(top_box)
        self.layout.add_widget(self.scroll)
        self.add_widget(self.layout)

    def on_enter(self):
        self.refresh_list()

    def safe_transition(self, current_pop, next_func, *args, **kwargs):
        if getattr(current_pop, 'is_dismissing_flag', False): return
        current_pop.is_dismissing_flag = True
        current_pop.dismiss()
        Clock.schedule_once(lambda dt: next_func(*args, **kwargs), 0.15)

    def get_bottom_buttons(self, pop, prev_cb=None, cancel_text="ЗАКРЫТЬ"):
        box = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=100, padding=[25, 0, 25, 0])

        def _back_cb():
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            pop.dismiss()
            if prev_cb: Clock.schedule_once(lambda dt: prev_cb(), 0.15)

        def do_cancel(instance=None):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            pop.dismiss()

        btn_back = RoundedButton(
            text="НАЗАД", bg_color=(1, 0.45, 0, 1),
            font_size='20sp', bold=True, size_hint_x=0.45
        )
        btn_back.bind(on_release=lambda x: _back_cb())
        btn_cancel = CancelButton(
            text=cancel_text, bg_color=(0.6, 0.2, 0.2, 1),
            font_size='20sp', bold=True,
            size_hint_x=0.55
        )
        btn_cancel.bind(on_release=do_cancel)
        box.add_widget(btn_back)
        box.add_widget(btn_cancel)
        return box

    # ═══════════════════════════════════════════════════════════════
    #  ПОСТРОЕНИЕ ЦЕНТРАЛЬНОЙ СТРАНИЦЫ (новый дизайн)
    # ═══════════════════════════════════════════════════════════════
    def refresh_list(self):
        app = App.get_running_app()
        if not app:
            return
        app.ensure_default_clients()
        self.list_layout.clear_widgets()
        m_indices, o_idx, b_idx, c_idx = app.get_special_clients()
        special_indices = [i for i in (o_idx, c_idx, b_idx, app.plenka_index()) if i is not None] + m_indices
        other_indices = [i for i in range(len(app.clients)) if i not in special_indices]

        # 1. Панель материалов (ОСТАТОК / ЧЕРНЫЙ / БЕЛЫЙ / ПЛЁНКА)
        self.list_layout.add_widget(self._build_banner_panel(o_idx, c_idx, b_idx))

        # 2. Секция «КЛИЕНТЫ»
        clients_card = self._make_section("КЛИЕНТЫ", (0.2, 0.75, 0.84, 1), (0.2, 0.75, 0.84, 1), hdr_text=(0.03, 0.2, 0.23, 1))
        if other_indices:
            for i in other_indices:
                clients_card.add_widget(self._build_client_row(i))
        else:
            empty = Label(text="Нет клиентов", font_size='15sp', color=(0.55, 0.55, 0.55, 1), size_hint_y=None, height=50)
            clients_card.add_widget(empty)
        self.list_layout.add_widget(clients_card)

        # 3. Секция «МОИ ДОЛГИ» (кредиторы)
        if m_indices:
            cred_card = self._make_section("МОИ ДОЛГИ", (0.88, 0.4, 0.29, 1), (0.88, 0.4, 0.29, 1), hdr_text=(0.3, 0.08, 0.03, 1))
            for idx in m_indices:
                cred_card.add_widget(self._build_creditor_row(idx))
            self.list_layout.add_widget(cred_card)

        # 4. Секция «ОБЩИЕ ИТОГИ»
        self.list_layout.add_widget(self._build_totals_section())

        self.list_layout.add_widget(Widget(size_hint_y=None, height=20))

        # КНОПКА НАЗАД (свайп влево)
        if self.back_btn.parent:
            self.back_btn.parent.remove_widget(self.back_btn)
        back_wrapper = BoxLayout(size_hint_y=None, height=117)
        back_wrapper.add_widget(Widget(size_hint_x=0.325))
        back_wrapper.add_widget(self.back_btn)
        back_wrapper.add_widget(Widget(size_hint_x=0.325))
        self.list_layout.add_widget(back_wrapper)

    # ── ОТРИСОВКА ФОНОВ ──
    def _draw_section_bg(self, w, border):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*border)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[(22, 22)] * 4)
            Color(0.03, 0.03, 0.05, 1)
            RoundedRectangle(pos=(w.x + 7, w.y + 7), size=(w.width - 14, w.height - 14), radius=[(14, 14)] * 4)

    def _draw_header_bg(self, w, bg):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*bg)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[(0, 0), (0, 0), (15, 15), (15, 15)])

    def _draw_panel_bg(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(0.5, 0.5, 0.58, 1)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[(22, 22)] * 4)
            Color(0.05, 0.05, 0.07, 1)
            RoundedRectangle(pos=(w.x + 6, w.y + 6), size=(w.width - 12, w.height - 12), radius=[(14, 14)] * 4)

    def _draw_neon(self, w, g):
        w.canvas.before.clear()
        x, y, wd, h = w.x, w.y, w.width, w.height
        with w.canvas.before:
            for exp, a_ in ((6, 0.06), (4, 0.11), (2, 0.20)):
                Color(g[0], g[1], g[2], a_)
                RoundedRectangle(pos=(x - exp, y - exp), size=(wd + 2 * exp, h + 2 * exp), radius=[(12 + exp, 12 + exp)] * 4)
            Color(g[0], g[1], g[2], 0.95)
            Line(rounded_rectangle=(x + 1, y + 1, wd - 2, h - 2, 12), width=1.8)

    def _fit_font(self, lbl, max_sp=19, min_sp=12, fallback=None, plain=False):
        """Подобрать шрифт под ширину. Текст всегда в одну строку (без переноса, который прятал имя).
        Если не влезает даже мелким шрифтом — показать короткий вариант fallback."""
        from kivy.core.text import Label as CoreLabel
        from kivy.metrics import sp
        full = [lbl.text]
        lbl.max_lines = 1
        lbl.shorten = True
        lbl.shorten_from = 'right'

        def width_of(text, size):
            if plain:      # мерить без меток [b][color]… — иначе строка кажется длиннее и шрифт мельчает
                import re as _re
                text = _re.sub(r'\[/?[a-z_]+(=[^\]]*)?\]', '', text)
            cl = CoreLabel(text=text, font_size=sp(size), markup=True, bold=getattr(lbl, 'bold', False) or plain)
            try:
                cl.refresh()
                return cl.texture.size[0]
            except Exception:
                return 0

        def _do(*a):
            if lbl.text not in (full[0], fallback):
                full[0] = lbl.text
            avail = lbl.width - 4
            if avail < 10:
                return
            for text in [full[0]] + ([fallback] if fallback else []):
                for size in range(max_sp, min_sp - 1, -1):
                    if width_of(text, size) <= avail:
                        if lbl.text != text:
                            lbl.text = text
                        lbl.font_size = '%dsp' % size
                        return
            if fallback and lbl.text != fallback:
                lbl.text = fallback
            lbl.font_size = '%dsp' % min_sp

        lbl.bind(width=_do)
        lbl.bind(text=_do)
        _do()

    def _debt_badge(self, value_text, positive=True):
        fg = (0.82, 0.10, 0.10, 1) if positive else (0.10, 0.50, 0.28, 1)
        lbl = Label(text=f"[b]{value_text}[/b]", markup=True, font_size='20sp',
                    color=fg, halign='center', valign='middle', size_hint=(None, 1))

        def _fitw(*a):
            lbl.texture_update()
            nw = max(64, lbl.texture_size[0] + 34)
            if abs(lbl.width - nw) > 0.5:
                lbl.width = nw

        def _bg(*a):
            lbl.canvas.before.clear()
            if lbl.height < 4:
                return
            h = lbl.height * 0.64
            y = lbl.y + (lbl.height - h) / 2.0
            with lbl.canvas.before:
                Color(0.92, 0.93, 0.95, 1)
                RoundedRectangle(pos=(lbl.x, y), size=(lbl.width, h),
                                 radius=[(h / 2.0, h / 2.0)] * 4)

        lbl.bind(texture_size=lambda *a: _fitw())
        lbl.bind(pos=_bg, size=_bg)
        _fitw()
        return lbl

    def _draw_tap_bg(self, w, base=(0.17, 0.17, 0.22), border=(0.46, 0.46, 0.56), rad=12):
        w.canvas.before.clear()
        pressed = getattr(w, 'state', 'normal') == 'down'
        f = [min(c + 0.1, 1.0) for c in base] if pressed else list(base)
        with w.canvas.before:
            Color(border[0], border[1], border[2], 1)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[(rad, rad)] * 4)
            Color(f[0], f[1], f[2], 1)
            RoundedRectangle(pos=(w.x + 2, w.y + 2), size=(w.width - 4, w.height - 4), radius=[(rad - 2, rad - 2)] * 4)

    def _make_section(self, title, title_bg, border, hdr_text=(0.04, 0.04, 0.05, 1)):
        card = BoxLayout(orientation='vertical', size_hint_y=None, padding=[7, 7, 7, 14], spacing=12)
        card.bind(minimum_height=card.setter('height'))
        card.bind(pos=lambda *a: self._draw_section_bg(card, border),
                  size=lambda *a: self._draw_section_bg(card, border))
        header = Label(text=f"[b]{title}[/b]", markup=True, font_size='22sp',
                       color=hdr_text, halign='center', valign='middle',
                       size_hint_y=None, height=60)
        header.bind(size=lambda s, v: setattr(s, 'text_size', v))
        header.bind(pos=lambda *a: self._draw_header_bg(header, title_bg),
                    size=lambda *a: self._draw_header_bg(header, title_bg))
        card.add_widget(header)
        return card

    def _banner_row(self, text, edit_cb, neon=None, big=False, tap_cb=None, ist_cb=None):
        row = BoxLayout(size_hint_y=None, height=(140 if big else 106), spacing=8, padding=[6, 5, 6, 5])
        click = ClickBox(orientation='horizontal', padding=[12, 0, 0, 0])
        lbl = Label(text=text, markup=True, font_size='19sp', halign='left', valign='middle')
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        if big:
            self._fit_font(lbl, max_sp=32, min_sp=15, plain=True)
        else:
            self._fit_font(lbl, max_sp=25, min_sp=13, plain=True)
        click.add_widget(lbl)
        click.bind(on_release=lambda *a: (tap_cb or edit_cb)(None))
        if neon:
            _b = (neon[0] * 0.22, neon[1] * 0.22, neon[2] * 0.22)
            _bd = neon
        else:
            _b = (0.17, 0.17, 0.22)
            _bd = (0.46, 0.46, 0.56)
        click.bind(pos=lambda *a: self._draw_tap_bg(click, base=_b, border=_bd),
                   size=lambda *a: self._draw_tap_bg(click, base=_b, border=_bd),
                   state=lambda *a: self._draw_tap_bg(click, base=_b, border=_bd))
        edit = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, 1),
                          width=(104 if ist_cb else 216), radius=16)
        edit.bind(on_release=edit_cb)
        row.add_widget(click)
        if ist_cb:                                     # «Ист», как у клиентов
            ist = IstClockButton(size_hint=(None, 1), width=104, radius=16)
            ist.bind(on_release=lambda *a: ist_cb())
            row.add_widget(ist)
        row.add_widget(edit)
        if neon:
            row.bind(pos=lambda *a: self._draw_neon(row, neon),
                     size=lambda *a: self._draw_neon(row, neon))
        return row

    def _build_banner_panel(self, o_idx, c_idx, b_idx):
        app = App.get_running_app()
        panel = BoxLayout(orientation='vertical', size_hint_y=None, padding=[10, 10, 10, 10], spacing=10)
        panel.bind(minimum_height=panel.setter('height'))
        panel.bind(pos=lambda *a: self._draw_panel_bg(panel),
                   size=lambda *a: self._draw_panel_bg(panel))
        for idx, kind in ((o_idx, 'ost'), (c_idx, 'black'), (b_idx, 'white'), (app.plenka_index(), 'plenka')):
            if idx is None:
                continue
            client = app.clients[idx]
            if kind == 'ost':
                rolls = getattr(app, 'rolls', []) or []
                cnt = len(rolls)
                # главный рулон — белый 3.2 (его остаток на виду, как раньше)
                main = None
                for _r in rolls:
                    if _r.get('color') == 'white' and '3.2' in str(_r.get('width', '')):
                        main = _r
                        break
                if main is None:
                    for _r in rolls:
                        if _r.get('color') == 'white':
                            main = _r
                            break
                if main is None and rolls:
                    main = rolls[0]
                if cnt == 0:
                    text = "[b][color=#FFFFFF]ОСТАТКИ[/color][/b]  [color=#9A9A9A]рулонов:[/color]  [b][color=#FFB84D]нет[/color][/b]"
                else:
                    # все рулоны коротко: Б 11.4 · Ч 42 м
                    _parts = []
                    for _r in rolls:
                        _k = {'white': 'Б', 'black': 'Ч', 'plenka': 'П'}.get(_r.get('color', 'white'), '?')
                        _v = safe_float(_r.get('remain'))
                        _cl = '#FF6B6B' if _v < 0 else '#FFB84D'
                        _parts.append(f"[color=#9A9A9A]{_k}[/color] [b][color={_cl}]{format_num_simple(round(_v, 2))}[/color][/b]")
                    text = f"[b][color=#FFFFFF]ОСТАТКИ[/color][/b]   " + "  ".join(_parts) + " [color=#9A9A9A]м[/color]"
                row = self._banner_row(text, (lambda x: self.show_rolls_inventory()), None, big=True,
                                       ist_cb=self.show_rolls_log)
                panel.add_widget(row)
                # три строки (чёрный / белый / плёнка) — одной: сколько осталось до окупаемости
                _sp_idx = [i for i in (c_idx, b_idx, app.plenka_index()) if i is not None]
                _minus = sum(abs(safe_float(app.clients[i].get('debt', '0'))) for i in _sp_idx)
                if _minus > 0:
                    t2 = (f"[b][color=#FFFFFF]ДО ОКУПАЕМОСТИ:[/color][/b]  "
                          f"[b][color=#FF8A80]{rub(_minus)} р[/color][/b]")
                else:
                    t2 = "[b][color=#FFFFFF]РУЛОНЫ:[/color][/b]  [b][color=#5FD39B]всё окуплено[/color][/b]"
                row = self._banner_row(t2, (lambda x: self.show_payback_popup()), (0.30, 0.55, 1.0),
                                       ist_cb=self._payback_ist)
                panel.add_widget(row)
                break
            else:
                disp = {"white": "БЕЛЫЙ", "black": "ЧЕРНЫЙ", "plenka": "ПЛЁНКА"}[kind]
                dnum = abs(safe_float(client.get('debt', '0')))
                dval = rub(dnum)
                if dnum > 0:
                    text = f"[b][color=#FFFFFF]{disp}[/color][/b]  [color=#9A9A9A]МИНУС:[/color] [b][color=#FF8A80]{dval} р[/color][/b]"
                else:
                    text = f"[b][color=#FFFFFF]{disp}[/color][/b]  [b][color=#5FD39B]ОСТАТОК: 0 р[/color][/b]"
                neon = {"white": (0.66, 0.3, 1.0), "black": (0.30, 0.55, 1.0), "plenka": (0.25, 0.8, 0.5)}[kind]
                row = self._banner_row(text, (lambda x, i=idx: self.show_edit_popup(i)), neon)
            panel.add_widget(row)
        return panel

    def _payback_summary(self, client):
        """Строка под цветом в «Окупаемости»: последняя закупка — дата, сумма, кто платил, сколько окуплено."""
        app = App.get_running_app()
        cid = client.get('cid')
        last = None
        for e in (getattr(app, 'journal', None) or []):
            if cid and e.get('cid') == cid and str(e.get('op') or '').startswith('закупк'):
                last = e
        moves = self.payback_moves(client)
        if not moves or moves[0][1] != 'закупка':
            return ''
        day, _, first, _ = moves[0]
        bought = round(-first, 2)
        back = round(sum(m[2] for m in moves[1:]), 2)
        op = str((last or {}).get('op') or '')
        who = op.split('заплатил', 1)[1].strip(' :') if 'заплатил' in op else 'я сам'
        who = who.split('(')[0].strip()
        return (f"закупка {day}: {rub(bought)} р · платил {who} · "
                f"окуплено {rub(max(0.0, back))} р")

    def payback_moves(self, client):
        """Как гасится минус рулона: с момента, когда минус начал расти с нуля.
        [(дата 'дд.мм.гг', что, на сколько изменилось (+ гасит), минус после)].
        Первая строка — закупка (одна, итоговая): закупки + ручные правки минуса (удалил/исправил сумму).
        Дальше — только заказы (удаление/исправление заказа — тоже здесь, может быть с минусом)."""
        app = App.get_running_app()
        cid = client.get('cid')
        jr = [e for e in (getattr(app, 'journal', None) or []) if cid and e.get('cid') == cid
              and abs(safe_float(e.get('now')) - safe_float(e.get('was'))) > 0.004]
        start = None
        for k, e in enumerate(jr):                     # минус пошёл с нуля — начало текущей окупаемости
            if abs(safe_float(e.get('was'))) <= 0.004 and abs(safe_float(e.get('now'))) > 0.004:
                start = k
        if start is None:                              # нуля в журнале нет — с последней закупки (как раньше)
            start = 0
            for k, e in enumerate(jr):
                if abs(safe_float(e.get('now'))) > abs(safe_float(e.get('was'))) + 0.004:
                    start = k
        names = {}                                     # кто заказывал: из истории прибыли по минуте
        for it in (getattr(app, 'profit_log', None) or []):
            d = str(it.get('date', ''))
            if len(d) >= 14 and safe_float(it.get('to_roll')) > 0.004:
                names.setdefault(f"20{d[6:8]}-{d[3:5]}-{d[0:2]} {d[9:14]}", []).append(str(it.get('name', '')))
        buy, buy_day, out = 0.0, None, []
        for e in jr[start:]:
            t = str(e.get('t', ''))
            day = f"{t[8:10]}.{t[5:7]}.{t[2:4]}" if len(t) >= 16 else t
            was, now = abs(safe_float(e.get('was'))), abs(safe_float(e.get('now')))
            op = str(e.get('op') or '')
            order_op = op.startswith(('заказ', 'удаление заказа', 'исправление заказа', 'откат исправления'))
            if not order_op:                           # закупка или ручная правка минуса — в сумму закупки
                buy += now - was
                if op.startswith('закупк') or buy_day is None:
                    buy_day = day
                continue
            if op.startswith('заказ: '):
                nm = names.get(t[:16]) or []
                what = (nm[0] + ': ' if nm else '') + op[7:].strip()
            else:
                what = op
            out.append((day, what, round(was - now, 2), round(now, 2)))
        back = sum(m[2] for m in out)
        left_now = abs(safe_float(client.get('debt')))
        if abs(buy - (left_now + back)) > 0.5:         # журнал обрезан — закупка = осталось + вернулось
            buy = left_now + back
        if buy_day is None:
            return out
        buy = round(buy, 2)
        return [(buy_day, 'закупка', -buy, buy)] + out

    def _payback_ist(self, *a):
        """«Ист» у «ДО ОКУПАЕМОСТИ»: если в минусе один рулон — сразу его история, иначе выбор цвета."""
        app = App.get_running_app()
        if not app:
            return
        _, _, b_idx, c_idx = app.get_special_clients()
        minus = [i for i in (c_idx, b_idx, app.plenka_index())
                 if i is not None and abs(safe_float(app.clients[i].get('debt', '0'))) > 0.004]
        if len(minus) == 1:
            self.show_payback_history(minus[0])
        else:
            self.show_payback_popup()

    def _payback_orders(self, cid):
        """Заказы, которые гасили этот рулон: {ЧЧ:ММ: [{клиент, сумма, исполнителю, м², цена м², в рулон, прибыль}]}."""
        app = App.get_running_app()
        cred = {}                                      # цена исполнителя за м² по номеру заказа
        for c in app.clients:
            if c.get('is_creditor'):
                for h in c.get('history') or []:
                    if h.get('source_oid'):
                        cred[h['source_oid']] = safe_float(h.get('price'))
        prof = {str(p.get('oid')): safe_float(p.get('profit')) for p in (getattr(app, 'profit_log', None) or [])}
        out = {}
        for c in app.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history') or []:
                ded = 0.0
                if h.get('banner_deduction_id') == cid:
                    ded += safe_float(h.get('banner_deduction'))
                if h.get('banner_deduction2_id') == cid:
                    ded += safe_float(h.get('banner_deduction2'))
                if ded <= 0.004:
                    continue
                d = str(h.get('date', ''))
                pc = safe_float(h.get('print_cost'))
                pp = cred.get(h.get('oid'), 0.0)
                out.setdefault(d[9:14], []).append({
                    'day': d[:8], 'name': str(c.get('name', '')), 'sum': safe_float(h.get('sum')),
                    'pc': pc, 'who': str(h.get('creditor_name') or 'исполнителю'),
                    'm2': (pc / pp if pp > 0.004 else 0.0), 'pp': pp, 'ded': ded,
                    'profit': prof.get(str(h.get('oid')), 0.0), 'used': False})
        return out

    def _payback_match(self, client, moves):
        """Для каждой строки окупаемости — сам заказ (по минуте записи и сумме в рулон) или None."""
        app = App.get_running_app()
        cid = client.get('cid')
        orders = self._payback_orders(cid)
        tj = {}
        for e in (getattr(app, 'journal', None) or []):
            if e.get('cid') == cid:
                t = str(e.get('t', ''))
                tj.setdefault(f"{t[8:10]}.{t[5:7]}.{t[2:4]}", []).append(t[11:16])
        res = []
        for k, (d, what, diff, left) in enumerate(moves):
            o = None
            if diff > 0 and not (k == 0 and what == 'закупка'):
                for hm in (tj.get(d) or []):
                    for cand in orders.get(hm, []):
                        if not cand['used'] and abs(cand['ded'] - diff) <= 0.5:
                            o = cand
                            break
                    if o:
                        break
                if o:
                    o['used'] = True
            res.append(o)
        return res

    def show_payback_history(self, idx, day=None):
        """Окупаемость рулона в деньгах: кратко — по дням (нажать день — подробно по заказам)."""
        app = App.get_running_app()
        if not app or idx is None:
            return
        client = app.clients[idx]
        disp = str(client.get('name', '')).upper()
        moves = self.payback_moves(client)
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        title = f"{disp} · {day[:5]}" if day else f"ОКУПАЕМОСТЬ: {disp}"
        pop = TopMenuPopup(title=title, content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG
        now = abs(safe_float(client.get('debt')))
        back = 0.0
        for k, (d, w, diff, left) in enumerate(moves):
            if not (k == 0 and w == 'закупка'):
                back += diff
        if day is None:
            bought = -moves[0][2] if moves and moves[0][1] == 'закупка' else now + max(0.0, back)
            pct = int(max(0.0, min(1.0, (bought - now) / bought)) * 100) if bought > 0.004 else 100
            _nb = lambda v: rub(v).replace(' ', '\u00a0')
            head = ((f"[b]осталось: [color=#FF8A80]{_nb(now)}\u00a0р[/color][/b]" if now > 0.004
                     else "[b][color=#5FD39B]окуплен[/color][/b]")
                    + (f"\n[size=15sp][color=#AAB4C8]рулон [b]{_nb(bought)}[/b] = вернулось "
                       f"[b][color=#8FE6B0]{_nb(max(0.0, back))}[/color][/b] + осталось "
                       f"[b][color=#FF8A80]{_nb(now)}[/color][/b][/color][/size]" if bought > 0.004 else ""))
            bar = Widget(size_hint_y=None, height=_sp(14))

            def _draw_bar(*a, w=bar, f=pct / 100.0):
                w.canvas.clear()
                with w.canvas:
                    Color(0.30, 0.18, 0.20, 1)
                    RoundedRectangle(pos=w.pos, size=w.size, radius=[_sp(6)])
                    Color(0.30, 0.75, 0.50, 1)
                    if f > 0:
                        RoundedRectangle(pos=w.pos, size=(max(_sp(12), w.width * f), w.height), radius=[_sp(6)])
            bar.bind(pos=_draw_bar, size=_draw_bar)
            pl = self._gr_auto_label(f"[color=#AAB4C8]окуплено [b][color=#FFFFFF]{pct}%[/color][/b][/color]", font='13sp')
            content.add_widget(self._gr_panel([self._gr_auto_label(head, font='22sp'), bar, pl], pad=8))
            content.add_widget(self._gr_auto_label(
                "[color=#AAB4C8]с каждого заказа в рулон идёт: заплатил клиент − Олегу за печать.\n"
                "Нажмите строку — подробно.[/color]", font='13sp'))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(6), size_hint_y=None, padding=[2, 4, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)
        if not moves:
            grid.add_widget(self._gr_auto_label("[color=#7F8A99]пока нет записей[/color]", font='15sp'))
        if day is None:                                # строка на каждый заказ: кто, сколько в рулон, сколько осталось
            matched = self._payback_match(client, moves)
            for k, (d, w, diff, left) in reversed(list(enumerate(moves))):
                lc = '#FF8A80' if left > 0.004 else '#5FD39B'
                o = matched[k]
                if k == 0 and w == 'закупка':
                    txt = (f"[color=#AAB4C8]{d[:5]}[/color]  [b][color=#FF8A80]закупка {rub(-diff)} р[/color][/b]\n"
                           f"[size=15sp][color=#9AA4B4]надо вернуть: [/color][color={lc}]{rub(left)} р[/color][/size]")
                else:
                    _bc, _sg = ('#8FE6B0', '+') if diff >= 0 else ('#FF8A80', '−')
                    if o:
                        txt = (f"[color=#AAB4C8]{d[:5]}[/color]  [b][color=#E3E9F2]{escape_markup(o['name'].upper()[:16])}[/color][/b]"
                               f"  [color=#9AA4B4]заказ {rub(o['sum'])}[/color]  [color=#7F8A99]›[/color]\n"
                               f"[size=15sp]в рулон[/size] [b][color={_bc}]{_sg}{rub(abs(diff))} р[/color][/b]"
                               f"  [size=15sp][color=#9AA4B4]осталось [/color][color={lc}]{rub(left)}[/color][/size]")
                    else:
                        txt = (f"[color=#AAB4C8]{d[:5]}[/color]  [size=15sp][color=#E3E9F2]{escape_markup(w[:30])}[/color][/size]  [color=#7F8A99]›[/color]\n"
                               f"[size=15sp]в рулон[/size] [b][color={_bc}]{_sg}{rub(abs(diff))} р[/color][/b]"
                               f"  [size=15sp][color=#9AA4B4]осталось [/color][color={lc}]{rub(left)}[/color][/size]")
                b = RoundedButton(text=txt, markup=True, bg_color=(0.18, 0.2, 0.25, 1), font_size='17sp',
                                  radius=GR_RADIUS, size_hint_y=None, height=_sp(66))
                b.halign = 'left'
                if not (k == 0 and w == 'закупка'):
                    b.bind(on_release=lambda x, d=d: (pop.dismiss(), self.show_payback_history(idx, d)))
                grid.add_widget(b)
        else:                                          # подробно за один день: откуда каждая сумма
            matched = self._payback_match(client, moves)
            tot = {'sum': 0.0, 'pc': 0.0, 'ded': 0.0}
            rows = [(what, diff, left, matched[k]) for k, (d, what, diff, left) in enumerate(moves)
                    if d == day and not (k == 0 and what == 'закупка')]
            for what, diff, left, o in reversed(rows):
                lc = '#FF8A80' if left > 0.004 else '#5FD39B'
                _dc, _sg = ('#8FE6B0', '+') if diff >= 0 else ('#FF8A80', '−')
                if o:
                    tot['sum'] += o['sum']; tot['pc'] += o['pc']; tot['ded'] += o['ded']
                    _m = (f"  [size=14sp][color=#7F8A99]{format_num_simple(round(o['m2'], 2))} м²×{rub(o['pp'])}[/color][/size]"
                          if o['pp'] > 0.004 else '')
                    _desc = what.split(': ', 1)[1] if ': ' in what else what
                    txt = (f"[b][color=#E3E9F2]{escape_markup(o['name'].upper())}[/color][/b]  "
                           f"[size=14sp][color=#9AA4B4]{escape_markup(_desc)}[/color][/size]\n"
                           f"[size=16sp]заплатил клиент: [b]{rub(o['sum'])} р[/b]\n"
                           + (f"− {escape_markup(o['who'])} за печать: [b][color=#FFB84D]{rub(o['pc'])} р[/color][/b]{_m}\n"
                              if o['pc'] > 0.004 else "− за печать: 0 р (печатал сам)\n")
                           + f"= в рулон: [b][color={_dc}]{_sg}{rub(abs(diff))} р[/color][/b]"
                           + (f"   в прибыль: [b][color=#5FD39B]{rub(o['profit'])} р[/color][/b]" if o['profit'] > 0.004 else '')
                           + f"\nосталось вернуть: [color={lc}]{rub(left)} р[/color][/size]")
                else:
                    txt = (f"[b][color={_dc}]{_sg}{rub(abs(diff))} р[/color][/b]  [color=#E3E9F2]{escape_markup(what)}[/color]\n"
                           f"[size=15sp]осталось вернуть: [color={lc}]{rub(left)} р[/color][/size]")
                grid.add_widget(self._gr_panel([self._gr_auto_label(txt, font='17sp', color=GR_TEXT, halign='left')], pad=6))
            if tot['sum'] > 0.004:                     # итог дня — сверху
                head = (f"[size=16sp]за день заплатили: [b]{rub(tot['sum'])} р[/b]\n"
                        f"печать: [b][color=#FFB84D]{rub(tot['pc'])} р[/color][/b]   "
                        f"в рулон: [b][color=#8FE6B0]{rub(tot['ded'])} р[/color][/b][/size]")
                content.add_widget(self._gr_panel([self._gr_auto_label(head, font='16sp')], pad=6), index=len(content.children))
        prev = (lambda *a: self.show_payback_history(idx)) if day else (lambda *a: self.show_payback_popup())
        content.add_widget(self.get_bottom_buttons(pop, prev_cb=prev, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_payback_popup(self, *a):
        """Окупаемость рулонов по позициям: чёрный / белый / плёнка (нажать — правка, как раньше)."""
        app = App.get_running_app()
        if not app:
            return
        _, _, b_idx, c_idx = app.get_special_clients()
        content = BoxLayout(orientation='vertical', spacing=_sp(10), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title="ОКУПАЕМОСТЬ РУЛОНОВ", content=content, size_hint=(0.96, 0.7))
        pop.background_color = GR_BG
        content.add_widget(self._gr_auto_label(
            "[color=#AAB4C8]минус — сколько ещё должно вернуться с заказов за купленный рулон.\n"
            "Нажмите на строку — как он гасится по заказам.[/color]", font='14sp'))
        for idx, kind in ((c_idx, 'black'), (b_idx, 'white'), (app.plenka_index(), 'plenka')):
            if idx is None:
                continue
            client = app.clients[idx]
            disp = {"white": "БЕЛЫЙ", "black": "ЧЕРНЫЙ", "plenka": "ПЛЁНКА"}[kind]
            dnum = abs(safe_float(client.get('debt', '0')))
            if dnum > 0:
                text = f"[b][color=#FFFFFF]{disp}[/color][/b]  [color=#9A9A9A]МИНУС:[/color] [b][color=#FF8A80]{rub(dnum)} р[/color][/b]"
            else:
                text = f"[b][color=#FFFFFF]{disp}[/color][/b]  [b][color=#5FD39B]окуплен[/color][/b]"
            neon = {"white": (0.66, 0.3, 1.0), "black": (0.30, 0.55, 1.0), "plenka": (0.25, 0.8, 0.5)}[kind]

            def _open(x, i=idx):
                pop.dismiss()
                self.show_edit_popup(i)

            def _hist(x, i=idx):
                pop.dismiss()
                self.show_payback_history(i)
            content.add_widget(self._banner_row(text, _open, neon, tap_cb=_hist))
            _note = self._payback_summary(client)
            if _note:
                content.add_widget(self._gr_auto_label(f"[color=#9AA4B4]{_note}[/color]", font='13sp'))
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def _with_netting_note(self, client, name_lbl, row=None):
        """Имя + серая строка «зачтено: N ₽» (только в день взаимозачёта). Строка row при этом выше,
        чтобы надпись помещалась и при крупном шрифте телефона."""
        app = App.get_running_app()
        today = datetime.now().strftime("%d.%m.%y")
        amount = netting_by_day(app, client.get('cid')).get(today) if app else None
        if not amount:
            return name_lbl
        box = BoxLayout(orientation='vertical', padding=[0, 6, 0, 8], spacing=0)
        note = Label(text=f"[color=#9A9CA8]зачтено: {rub(amount)} \u20bd[/color]", markup=True,
                     font_size='14sp', halign='left', valign='top', size_hint_y=None, height=_sp(20))
        note.bind(size=lambda s, v: setattr(s, 'text_size', v))
        name_lbl.valign = 'middle'
        box.add_widget(name_lbl)
        box.add_widget(note)
        if row is not None:
            row.height = max(row.height, int(_sp(25) * 1.3 + _sp(20) + 18))
        return box

    def _build_client_row(self, i):
        app = App.get_running_app()
        client = app.clients[i]
        n_orig = client.get('name', '').upper()
        d_num = abs(safe_float(client.get('debt', '0')))
        d_val = rub(d_num)
        row = BoxLayout(size_hint_y=None, height=116, spacing=8)
        lbl = Label(text=f"[b][color=#FFFFFF]{n_orig}[/color][/b]  [color=#9A9A9A]ДОЛГ:[/color]",
                    markup=True, font_size='19sp', halign='left', valign='middle')
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        # Имя важнее слова «ДОЛГ:» — при длинной сумме слово убирается, имя остаётся.
        self._fit_font(lbl, max_sp=25, min_sp=13, fallback=f"[b][color=#FFFFFF]{n_orig}[/color][/b]")
        badge = self._debt_badge(f"{d_val} р" if d_num > 0 else "0", positive=(d_num > 0))
        click = ClickBox(orientation='horizontal', padding=[10, 0, 8, 0], spacing=8)
        click.add_widget(self._with_netting_note(client, lbl, row))
        click.add_widget(badge)
        click.bind(on_release=lambda x, idx=i: self.on_client_click(idx))
        click.bind(pos=lambda *a: self._draw_tap_bg(click),
                   size=lambda *a: self._draw_tap_bg(click),
                   state=lambda *a: self._draw_tap_bg(click))
        ist = IstClockButton(size_hint=(None, 1), width=104, radius=16)
        ist.bind(on_release=lambda x, idx=i: self.show_history_popup(idx))
        edit = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, 1), width=104, radius=16)
        edit.bind(on_release=lambda x, idx=i: self.show_edit_popup(idx))
        row.add_widget(click)
        row.add_widget(ist)
        row.add_widget(edit)
        return row

    def _build_creditor_row(self, idx):
        app = App.get_running_app()
        c = app.clients[idx]
        c_name = c.get('name', '').upper()
        d_val = rub(c.get('debt', '0'))
        row = BoxLayout(size_hint_y=None, height=116, spacing=8)
        d_num_cr = safe_float(c.get('debt', '0'))
        lbl = Label(text=f"[b][color=#FFFFFF]{c_name}[/color][/b]",
                    markup=True, font_size='19sp', halign='left', valign='middle')
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self._fit_font(lbl, max_sp=25, min_sp=15)
        badge = self._debt_badge(f"{d_val} р", positive=(d_num_cr > 0))
        click = ClickBox(orientation='horizontal', padding=[10, 0, 8, 0], spacing=8)
        click.add_widget(self._with_netting_note(c, lbl, row))
        click.add_widget(badge)
        click.bind(on_release=lambda x, i=idx: self.show_malevich_main_menu(i))
        click.bind(pos=lambda *a: self._draw_tap_bg(click),
                   size=lambda *a: self._draw_tap_bg(click),
                   state=lambda *a: self._draw_tap_bg(click))
        ist = IstClockButton(size_hint=(None, 1), width=104, radius=16)
        ist.bind(on_release=lambda x, i=idx: self.show_history_popup(i))
        edit = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, 1), width=104, radius=16)
        edit.bind(on_release=lambda x, i=idx: self.show_creditor_edit_popup(i))
        row.add_widget(click)
        row.add_widget(ist)
        row.add_widget(edit)
        return row

    def month_stats(self):
        """Статистика по месяцам: {'11.26': {...}} — заказы, прибыль, м² по материалам, метры рулона, клиенты."""
        app = App.get_running_app()
        months = {}

        def m_of(d):
            d = str(d or '')
            return d[3:8] if len(d) >= 8 else None

        def bucket(mk):
            return months.setdefault(mk, {'revenue': 0.0, 'profit': 0.0, 'orders': 0, 'm2': {}, 'roll_m': {},
                                          'clients': {}, 'clean': 0.0})
        names = {'banner_white': 'белый', 'banner_black': 'чёрный', 'client_material': 'мат. клиента'}
        since = self._stats_since()
        for c in app.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history', []) + c.get('archived_history', []):
                if h.get('source_oid') or not self._after(h.get('date'), since):
                    continue
                mk = m_of(h.get('date'))
                if not mk:
                    continue
                bk = bucket(mk)
                val = safe_float(h.get('sum'))
                bk['revenue'] += val
                bk['orders'] += 1
                try:                            # чистыми (4.44): заказ − печать − материал с обрезком
                    bk['clean'] += val - safe_float(h.get('print_cost')) - app.order_material_cost(h)
                except Exception:
                    bk['clean'] += val - safe_float(h.get('print_cost'))
                nm = str(c.get('name', ''))
                bk['clients'][nm] = bk['clients'].get(nm, 0.0) + val
                mode = str(h.get('mode', ''))
                mat = names.get(mode) or ('плёнка' if 'plenka' in mode else None)
                sz = parse_size(h.get('desc'))
                if mat and sz:
                    bk['m2'][mat] = bk['m2'].get(mat, 0.0) + sz[0] * sz[1] * sz[2]
                col = order_roll_color(h)
                if col and safe_float(h.get('roll_m')) > 0:
                    rn = {'white': 'белый', 'black': 'чёрный', 'plenka': 'плёнка'}[col]
                    bk['roll_m'][rn] = bk['roll_m'].get(rn, 0.0) + safe_float(h.get('roll_m'))
        for p_ in getattr(app, 'profit_log', None) or []:
            mk = m_of(p_.get('date'))
            if mk and self._after(p_.get('date'), since):
                bucket(mk)['profit'] += safe_float(p_.get('profit'))
        return months

    def _stats_since(self):
        app = App.get_running_app()
        v = (getattr(app, '_extra_data', None) or {}).get('stats_since')
        for fmt in ('%d.%m.%y %H:%M:%S', '%d.%m.%y %H:%M'):
            try:
                return datetime.strptime(v, fmt) if v else None
            except ValueError:
                continue
        return None

    @staticmethod
    def _after(date_str, since):
        if since is None:
            return True
        try:
            return datetime.strptime(str(date_str or '')[:14], '%d.%m.%y %H:%M') > since   # минута обнуления — старое
        except ValueError:
            return True

    def client_ordered_total(self, c):
        """Сколько клиент заказал за всё время: заказы после обнуления (ordered_since) + ручная правка (ordered_adj)."""
        since = self._stats_since()
        if c.get('ordered_since'):
            try:
                own = datetime.strptime(c['ordered_since'], '%d.%m.%y %H:%M')
                since = own if since is None or own > since else since
            except ValueError:
                pass
        total = 0.0
        for h in c.get('history', []) + c.get('archived_history', []):
            if h.get('source_oid'):
                continue
            if since is not None:
                try:
                    if datetime.strptime(str(h.get('date', ''))[:14], '%d.%m.%y %H:%M') < since:
                        continue
                except ValueError:
                    pass
            total += safe_float(h.get('sum'))
        return round(total + safe_float(c.get('ordered_adj')), 2), round(total, 2)

    def client_fair_profit(self, c):
        """Честная прибыль по клиенту: по каждому заказу сумма − исполнителю − материал (с обрезками),
        не зависит от того, чей заказ попал на окупаемость рулона. С момента «с нуля»."""
        app = App.get_running_app()
        since = self._stats_since()
        total = 0.0
        for h in c.get('history', []) + c.get('archived_history', []):
            if h.get('source_oid') or not self._after(h.get('date'), since):
                continue
            total += safe_float(h.get('sum')) - safe_float(h.get('print_cost')) - app.order_material_cost(h)
        return round(total, 2)

    def _edit_client_total(self, c, stats_pop):
        app = App.get_running_app()
        shown, auto = self.client_ordered_total(c)
        box = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        fp = TopMenuPopup(title=f"ЗАКАЗАЛ ВСЕГО: {str(c.get('name', '')).upper()}", content=box, size_hint=(0.94, 0.7))
        fp.background_color = GR_BG
        since = c.get('ordered_since')
        box.add_widget(self._gr_auto_label(
            (f"Считается с {since[:8]} (обнулено).\n" if since else "") +
            f"По заказам: {rub(auto)} р" + (f", правка {'+' if safe_float(c.get('ordered_adj')) > 0 else '−'}"
                                         f"{rub(abs(safe_float(c.get('ordered_adj'))))} р" if safe_float(c.get('ordered_adj')) else ""),
            font='14sp', color=(0.62, 0.67, 0.74, 1)))
        box.add_widget(self._gr_auto_label("[b]ЗАКАЗАЛ ВСЕГО, руб[/b]", font='14sp'))
        inp = self._gr_input(font='26sp', text=format_num_simple(shown))
        box.add_widget(inp)

        def _apply(adj=None, since_now=False):
            if getattr(fp, 'is_dismissing_flag', False):
                return
            fp.is_dismissing_flag = True
            snap = snapshot(app)
            if since_now:
                c['ordered_since'] = datetime.now().strftime('%d.%m.%y %H:%M')
                c['ordered_adj'] = 0
            else:
                c['ordered_adj'] = round(adj, 2)
            ok, message = commit(app, snap, 'заказал всего: правка')
            if not ok:
                fp.is_dismissing_flag = False
                self._stub_popup('КЛИЕНТ', message)
                return
            fp.dismiss()
            stats_pop.dismiss()
            self.show_month_stats()
        b_save = RoundedButton(text="СОХРАНИТЬ", bg_color=GR_ACCENT, size_hint_y=None, height=_sp(48),
                               bold=True, font_size='17sp', radius=GR_RADIUS)
        b_save.bind(on_release=lambda x: _apply(adj=safe_float(inp.text) - auto))
        row = BoxLayout(orientation='horizontal', spacing=_sp(6), size_hint_y=None, height=_sp(46))
        b_zero = RoundedButton(text="ОБНУЛИТЬ", bg_color=(0.45, 0.17, 0.17, 1), border_color=GR_BORDER,
                               bold=True, font_size='14sp', radius=GR_RADIUS)
        b_zero.bind(on_release=lambda x: _apply(since_now=True))
        b_auto = RoundedButton(text="КАК ПО ЗАКАЗАМ", bg_color=GR_PANEL, border_color=GR_BORDER,
                               bold=True, font_size='14sp', radius=GR_RADIUS)
        b_auto.bind(on_release=lambda x: _apply(adj=0.0))
        row.add_widget(b_zero)
        row.add_widget(b_auto)
        box.add_widget(b_save)
        box.add_widget(row)
        box.add_widget(Widget())
        box.add_widget(self.get_bottom_buttons(fp, cancel_text="ЗАКРЫТЬ"))
        fp.open()

    def show_month_stats(self):
        months = self.month_stats()
        mnames = ['', 'ЯНВАРЬ', 'ФЕВРАЛЬ', 'МАРТ', 'АПРЕЛЬ', 'МАЙ', 'ИЮНЬ', 'ИЮЛЬ', 'АВГУСТ', 'СЕНТЯБРЬ',
                  'ОКТЯБРЬ', 'НОЯБРЬ', 'ДЕКАБРЬ']
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title="СТАТИСТИКА ПО МЕСЯЦАМ", content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(8), size_hint_y=None, padding=[2, 4, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        def _key(mk):
            try:
                return (int(mk[3:5]), int(mk[0:2]))
            except ValueError:
                return (0, 0)
        if months:                              # 4.44: чистая прибыль по месяцам — коротко, сверху
            cl = ["[b][size=18sp]ЧИСТАЯ ПРИБЫЛЬ ПО МЕСЯЦАМ[/size][/b]"]
            for mk in sorted(months, key=_key, reverse=True):
                try:
                    t_ = f"{mnames[int(mk[0:2])]} 20{mk[3:5]}"
                except (ValueError, IndexError):
                    t_ = mk
                v_ = months[mk].get('clean', 0.0)
                cl.append(f"{t_} — [b][color={'#8FE6B0' if v_ >= 0 else '#FF6B6B'}]"
                          f"{'-' if v_ < 0 else ''}{rub(abs(v_))} р[/color][/b]")
            cl.append("[color=#7F8A99]заказы − печать − материал[/color]")
            grid.add_widget(self._gr_panel([self._gr_auto_label("\n".join(cl), font='15sp', color=GR_TEXT,
                                                                halign='left')], pad=10))
        if not months:
            grid.add_widget(self._gr_auto_label("[color=#7A8494]Пока нет заказов[/color]", font='15sp'))
        else:                                   # за всё время: сколько заказал каждый клиент
            all_c, all_rev, all_pr, all_n = {}, 0.0, 0.0, 0
            for bk in months.values():
                all_rev += bk['revenue']; all_pr += bk['profit']; all_n += bk['orders']
                for k, v in bk['clients'].items():
                    all_c[k] = all_c.get(k, 0.0) + v
            lines = ["[b][size=18sp]ЗА ВСЁ ВРЕМЯ[/size][/b]",
                     f"[color=#AAB4C8]заказов на:[/color] [b]{rub(all_rev)} р[/b]  [color=#7F8A99]({all_n})[/color]",
                     f"[color=#AAB4C8]прибыль:[/color] [b][color=#8FE6B0]{rub(all_pr)} р[/color][/b]",
                     "[color=#7F8A99]чистыми и «прибыль ≈» = заказ − печать − материал с обрезком[/color]"]
            _pct = App.get_running_app().profit_percent()
            if _pct is not None:
                lines.insert(3, f"[color=#AAB4C8]чистыми:[/color] [b][color=#FFD54F]{_pct}%[/color][/b]"
                                f" [color=#7F8A99]от заказов[/color]")
            grid.add_widget(self._gr_panel([self._gr_auto_label("\n".join(lines), font='15sp', color=GR_TEXT,
                                                                halign='left')], pad=10))
            app_ = App.get_running_app()
            rows = []
            for c in app_.clients:
                if c.get('is_creditor') or c.get('role') or c in [app_.clients[i] for i in app_.special_set()]:
                    continue
                shown, _auto = self.client_ordered_total(c)
                if shown == 0 and not c.get('ordered_since') and not c.get('history') and not c.get('archived_history'):
                    continue
                rows.append((shown, c))
            for shown, c in sorted(rows, key=lambda t: -t[0]):
                mark = ''
                if c.get('ordered_since'):
                    mark += f"  [color=#7F8A99]с {c['ordered_since'][:5]}[/color]"
                if safe_float(c.get('ordered_adj')):
                    mark += "  [color=#7F8A99](испр.)[/color]"
                fp_ = self.client_fair_profit(c)
                lbl = self._gr_auto_label(f"{escape_markup(str(c.get('name', '')))} — [b]{rub(shown)} р[/b]{mark}\n"
                                          f"[color=#AAB4C8]прибыль ≈[/color] [b][color={'#8FE6B0' if fp_ >= 0 else '#FF6B6B'}]"
                                          f"{'-' if fp_ < 0 else ''}{rub(abs(fp_))} р[/color][/b]",
                                          font='15sp', color=GR_TEXT, halign='left')
                eb = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, None),
                                width=_sp(42), height=_sp(36), radius=GR_RADIUS)
                eb.bind(on_release=lambda x, cc=c: self._edit_client_total(cc, pop))
                row = BoxLayout(orientation='horizontal', spacing=_sp(6), size_hint_y=None, height=_sp(42))
                box_ = self._gr_panel([lbl], pad=6)
                row.add_widget(box_)
                hold = AnchorLayout(size_hint_x=None, width=_sp(42), anchor_y='center')
                hold.add_widget(eb)
                row.add_widget(hold)
                box_.bind(height=lambda w, h, r=row: setattr(r, 'height', max(h, _sp(40))))
                grid.add_widget(row)
        for mk in sorted(months, key=_key, reverse=True):
            bk = months[mk]
            try:
                title = f"{mnames[int(mk[0:2])]} 20{mk[3:5]}"
            except (ValueError, IndexError):
                title = mk
            lines = [f"[b][size=18sp]{title}[/size][/b]",
                     f"[color=#AAB4C8]заказов на:[/color] [b]{rub(bk['revenue'])} р[/b]  [color=#7F8A99]({bk['orders']})[/color]",
                     f"[color=#AAB4C8]прибыль:[/color] [b][color=#8FE6B0]{rub(bk['profit'])} р[/color][/b]"]
            if bk['m2']:
                lines.append("[color=#AAB4C8]напечатано:[/color] " + ", ".join(
                    f"{k} [b]{format_num_simple(round(v, 1))}[/b] м²" for k, v in bk['m2'].items()))
            if bk['roll_m']:
                lines.append("[color=#AAB4C8]ушло рулона:[/color] " + ", ".join(
                    f"{k} [b]{format_num_simple(round(v, 1))}[/b] м" for k, v in bk['roll_m'].items()))
            top = sorted(bk['clients'].items(), key=lambda kv: -kv[1])[:6]
            if top:
                lines.append("[color=#AAB4C8]клиенты:[/color] " + ", ".join(
                    f"{escape_markup(k)} [b]{rub(v)}[/b]" for k, v in top))
            grid.add_widget(self._gr_panel([self._gr_auto_label("\n".join(lines), font='15sp', color=GR_TEXT,
                                                                halign='left')], pad=10))
        app_ = App.get_running_app()
        extra = getattr(app_, '_extra_data', None) or {}
        if extra.get('stats_since'):
            content.add_widget(self._gr_auto_label(
                f"[color=#AAB4C8]Считается с {extra['stats_since'][:8]}[/color]", font='13sp'))
        zrow = BoxLayout(orientation='horizontal', spacing=_sp(6), size_hint_y=None, height=_sp(44))
        b_zero = RoundedButton(text="НАЧАТЬ С НУЛЯ", bg_color=(0.45, 0.17, 0.17, 1), border_color=GR_BORDER,
                               bold=True, font_size='14sp', radius=GR_RADIUS)
        b_zero.bind(on_release=lambda x: self._stats_reset_confirm(pop))
        zrow.add_widget(b_zero)
        if extra.get('stats_since'):
            b_back = RoundedButton(text="ВЕРНУТЬ КАК БЫЛО", bg_color=GR_PANEL, border_color=GR_BORDER,
                                   bold=True, font_size='14sp', radius=GR_RADIUS)
            b_back.bind(on_release=lambda x: self._stats_reset_apply(pop, undo=True))
            zrow.add_widget(b_back)
        content.add_widget(zrow)
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def _stats_reset_confirm(self, stats_pop):
        box = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        cp = TopMenuPopup(title="НАЧАТЬ С НУЛЯ?", content=box, size_hint=(0.94, 0.6))
        cp.background_color = GR_BG
        box.add_widget(self._gr_auto_label(
            "[b]Обнулится:[/b] прибыль за всё время, процент,\nстатистика по месяцам и «за всё время» по клиентам.\n"
            "[b]Не тронется:[/b] долги, история заказов,\nостатки и минус рулонов.\n"
            "Потом можно вернуть как было.", font='14sp', color=GR_TEXT))
        b_yes = RoundedButton(text="ДА, С НУЛЯ", bg_color=(0.45, 0.17, 0.17, 1), size_hint_y=None, height=_sp(48),
                              bold=True, font_size='16sp', radius=GR_RADIUS)
        b_yes.bind(on_release=lambda x: (cp.dismiss(), self._stats_reset_apply(stats_pop)))
        box.add_widget(b_yes)
        box.add_widget(Widget())
        box.add_widget(self.get_bottom_buttons(cp, cancel_text="ОТМЕНА"))
        cp.open()

    def _stats_reset_apply(self, stats_pop, undo=False):
        """С нуля: stats_since = сейчас, общая прибыль = 0 (прежняя поправка запоминается). undo — вернуть."""
        app = App.get_running_app()
        extra = getattr(app, '_extra_data', None)
        if extra is None:
            extra = app._extra_data = {}
        snap = snapshot(app)
        old_extra = dict(extra)
        if undo:
            # вернуть убранную прибыль (новые заказы после обнуления сохраняются)
            app.profit_correction = str(round(safe_float(app.profit_correction)
                                              + safe_float(extra.get('stats_removed_profit')), 2))
            for k in ('stats_since', 'stats_removed_profit'):
                extra.pop(k, None)
            op = 'статистика: вернуть как было'
        else:
            removed = app.get_totals()[3]                            # сколько прибыли убираем
            extra['stats_removed_profit'] = round(safe_float(extra.get('stats_removed_profit')) + removed, 2)
            extra['stats_since'] = datetime.now().strftime('%d.%m.%y %H:%M:%S')
            app.profit_correction = str(round(safe_float(app.profit_correction) - removed, 2))   # общая = 0
            op = 'статистика: с нуля'
        ok, message = commit(app, snap, op)
        if not ok:
            extra.clear(); extra.update(old_extra)
            self._stub_popup('СТАТИСТИКА', message)
            return
        stats_pop.dismiss()
        self.refresh_list()
        self.show_month_stats()

    def _cap_value_row(self, caption, value):
        """В одну строку: подпись помельче справа, цифра крупно слева от середины; шрифт цифры — по ширине."""
        box = BoxLayout(orientation='horizontal', spacing=_sp(6), padding=[_sp(4), 0, _sp(4), 0])
        cap = Label(text=f"[b]{caption}[/b]", markup=True, font_size='15sp', color=(0.67, 0.71, 0.78, 1),
                    halign='right', valign='middle', size_hint_x=0.4)
        cap.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        self._fit_font(cap, max_sp=14, min_sp=9, plain=True)
        val = Label(text=value, markup=True, font_size='28sp', halign='left', valign='middle', size_hint_x=0.6)
        val.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        self._fit_font(val, max_sp=24, min_sp=12, plain=True)
        box.add_widget(cap)
        box.add_widget(val)
        return box

    def _two_line_label(self, caption, value):
        """Сверху мелко серым — что это, снизу крупно — сумма."""
        box = BoxLayout(orientation='vertical', padding=[0, _sp(2), 0, _sp(2)])
        cap = Label(text=f"[b]{caption}[/b]", markup=True, font_size='10sp', color=(0.7, 0.75, 0.82, 1),
                    halign='center', valign='middle', size_hint_y=0.4)
        cap.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        self._fit_font(cap, max_sp=11, min_sp=8)
        val = Label(text=value, markup=True, font_size='18sp', halign='center', valign='middle', size_hint_y=0.6)
        box.add_widget(cap)
        box.add_widget(val)
        return box

    def _build_totals_section(self):
        app = App.get_running_app()
        tot_debt, my_debt, _, profit_val = app.get_totals()
        card = self._make_section("ОБЩИЕ ИТОГИ", (0.5, 0.81, 0.6, 1), (0.5, 0.81, 0.6, 1), hdr_text=(0.05, 0.23, 0.11, 1))
        r1 = BoxLayout(size_hint_y=None, height=_sp(38))
        l1 = self._cap_value_row("МНЕ ДОЛЖНЫ:", f"[b][color=#FFFFFF]{rub(tot_debt)} р[/color][/b]")
        l1.bind(pos=lambda *a: self._draw_tap_bg(l1),
                size=lambda *a: self._draw_tap_bg(l1))
        r1.add_widget(l1)
        card.add_widget(r1)
        r2 = BoxLayout(size_hint_y=None, height=_sp(38), spacing=6)
        # две строки: сверху мелко — что это, снизу крупно — сумма
        if profit_val >= 0:
            ptxt = f"[b][color=#8FE6B0]{rub(profit_val)} р[/color][/b]"
        else:
            ptxt = f"[b][color=#FF6B6B]-{rub(abs(profit_val))} р[/color][/b]"
        # % чистыми — только в «Статистике по месяцам» (на главном одно число: прибыль по окупаемости)
        pl = self._cap_value_row("ПРИБЫЛЬ:", ptxt)
        pclick = ClickBox(orientation='horizontal', padding=[10, 0, 0, 0])
        pclick.add_widget(pl)
        pclick.bind(on_release=lambda x: self.show_profit_correction_popup())
        pclick.bind(pos=lambda *a: self._draw_tap_bg(pclick),
                    size=lambda *a: self._draw_tap_bg(pclick),
                    state=lambda *a: self._draw_tap_bg(pclick))
        pedit = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, 1), width=150, radius=16)
        pedit.bind(on_release=lambda x: self.show_profit_correction_popup())
        phist = RoundedButton(text="Ист", bg_color=(0.29, 0.45, 0.78, 1), size_hint=(None, 1), width=130, radius=16, font_size='18sp', bold=True)
        phist.bind(on_release=lambda x: self.show_profit_history_popup())
        r2.add_widget(pclick)
        r2.add_widget(phist)
        r2.add_widget(pedit)
        card.add_widget(r2)
        # Вместо «ТЕКУЩЕЙ» (Алексей её не обнуляет) — статистика по месяцам. Окна текущей в коде остались.
        # Кнопка статистики теперь вверху (вместо «ОТЧЕТЫ»)
        return card

    # ── Общие детали окон прибыли (размеры от шрифта телефона — ничего не наезжает) ──
    def _gr_auto_label(self, text, font='15sp', color=GR_SUB, halign='center', bold=False):
        lbl = Label(text=text, markup=True, font_size=font, color=color, bold=bold,
                    size_hint_y=None, height=_sp(24), halign=halign, valign='middle')
        lbl.bind(width=lambda s_, v: setattr(s_, 'text_size', (v, None)),
                 texture_size=lambda s_, ts: setattr(s_, 'height', ts[1] + _sp(6)))
        return lbl

    def _gr_panel(self, widget_list, pad=12):
        panel = BoxLayout(orientation='vertical', size_hint_y=None, padding=[_sp(pad)] * 4, spacing=_sp(4))
        panel.bind(minimum_height=panel.setter('height'))

        def _draw(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(*GR_BORDER)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(GR_RADIUS, GR_RADIUS)] * 4)
                Color(*GR_PANEL)
                RoundedRectangle(pos=(w.x + 2, w.y + 2), size=(w.width - 4, w.height - 4),
                                 radius=[(GR_RADIUS - 2, GR_RADIUS - 2)] * 4)
        panel.bind(pos=_draw, size=_draw)
        for w in widget_list:
            panel.add_widget(w)
        return panel

    def _gr_input(self, font='24sp', hint='0', numeric=True, text=''):
        kw = dict(input_type='number', input_filter='float') if numeric else {}
        ti = TextInput(text=text, hint_text=hint, multiline=False, font_size=font, halign='center',
                       background_normal='', background_active='', background_color=(0.11, 0.13, 0.19, 1),
                       foreground_color=(1, 1, 1, 1), hint_text_color=(0.5, 0.55, 0.62, 1),
                       cursor_color=(0.2, 0.75, 0.84, 1), size_hint_y=None, **kw)
        ti.height = ti.line_height + _sp(22)

        def _vc(inst, *a):
            inst.height = inst.line_height + _sp(22)
            inst.padding = [_sp(8), (inst.height - inst.line_height) / 2.0, _sp(8), 0]
        ti.bind(line_height=_vc)
        _vc(ti)
        return ti

    def show_current_profit_popup(self, *args):
        app = App.get_running_app()
        if not app:
            return
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title="ТЕКУЩАЯ ПРИБЫЛЬ", content=content, size_hint=(0.94, 0.85))
        pop.background_color = GR_BG
        info = self._gr_auto_label("", font='20sp', color=GR_TEXT)
        content.add_widget(self._gr_panel([info]))

        since_lbl = self._gr_auto_label("", font='13sp', color=(0.62, 0.67, 0.74, 1))

        def show_info():
            info.text = (f"[color=#AAB4C8]общая:[/color] [b]{rub(app.get_totals()[3])} р[/b]\n"
                         f"[color=#AAB4C8]текущая:[/color] [b][color=#5FD3FF]{rub(app.current_profit())} р[/color][/b]")
            since = app.current_since()
            since_lbl.text = (f"текущая — прибыль с {since} (последнее обнуление),\nза вычетом того, что вычли после"
                              if since else "текущая = общая минус то, что вы вычли")
        show_info()
        content.add_widget(since_lbl)
        content.add_widget(self._gr_auto_label("[b]СУММА, руб[/b]", font='14sp'))
        in_amt = self._gr_input(font='24sp', hint='0')
        content.add_widget(in_amt)
        content.add_widget(self._gr_auto_label("[b]ЗА ЧТО / КОМУ[/b]", font='14sp'))
        in_note = self._gr_input(font='16sp', hint='например: забрал себе', numeric=False)
        in_note.halign = 'left'
        content.add_widget(in_note)
        row = BoxLayout(orientation='horizontal', spacing=_sp(6), size_hint_y=None, height=_sp(50))
        b_take = RoundedButton(text="ВЫЧЕСТЬ", bg_color=GR_ACCENT, bold=True, font_size='13sp', radius=GR_RADIUS)
        b_set = RoundedButton(text="СДЕЛАТЬ =", bg_color=GR_PANEL, border_color=GR_BORDER, bold=True, font_size='13sp', radius=GR_RADIUS)
        b_reset = RoundedButton(text="ОБНУЛИТЬ", bg_color=GR_PANEL, border_color=GR_BORDER, bold=True, font_size='13sp', radius=GR_RADIUS)
        row.add_widget(b_take); row.add_widget(b_set); row.add_widget(b_reset)
        content.add_widget(row)
        content.add_widget(self._gr_auto_label(
            "ВЫЧЕСТЬ — текущая меньше на сумму\nСДЕЛАТЬ = — текущая станет этой суммой\nобщая не меняется",
            font='12sp', color=(0.55, 0.6, 0.66, 1)))

        def run(**kw):
            ok, msg = app.take_profit(note=in_note.text, **kw)
            if not ok:
                self._stub_popup('ТЕКУЩАЯ ПРИБЫЛЬ', msg)
                return
            in_amt.text = ''
            in_note.text = ''
            show_info()
            self.refresh_list()

        b_take.bind(on_release=lambda x: run(amount=in_amt.text))
        b_set.bind(on_release=lambda x: run(set_to=in_amt.text))
        b_reset.bind(on_release=lambda x: run(reset=True))
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def settlement_cycle(self, client):
        """Взаиморасчёт с исполнителем с последней оплаты: (дата оплаты или None, баланс после неё,
        [{'day', 'name', 'm2', 'sum', 'left'}...] — по дням и клиентам, по порядку)."""
        import re
        app = App.get_running_app()
        cid = client.get('cid')
        jr = [e for e in (getattr(app, 'journal', None) or []) if cid and e.get('cid') == cid
              and abs(safe_float(e.get('now')) - safe_float(e.get('was'))) > 0.004]
        start_t, start_bal = None, None
        for e in jr:                                   # последняя оплата / ручная правка — начало расчёта
            op = str(e.get('op') or '')
            if not op.startswith(('заказ', 'исправление заказа', 'удаление заказа')) and op != 'откат исправления заказа':
                start_t, start_bal = str(e.get('t', '')), safe_float(e.get('now'))

        def _key(d):                                   # 'дд.мм.гг чч:мм' → сравнимый вид как в журнале
            d = str(d or '')
            return f"20{d[6:8]}-{d[3:5]}-{d[0:2]} {d[9:14]}" if len(d) >= 14 else ''
        items = [h for h in client.get('history', []) if h.get('source_oid')
                 and (start_t is None or _key(h.get('date')) > start_t[:16])]
        rows = []
        for h in items:
            desc = str(h.get('desc', ''))
            m = re.search(r'\d', desc)
            name = desc[:m.start()].strip() if m else desc
            sz = parse_size(desc)
            m2 = (sz[0] * sz[1] * sz[2]) if sz else 0.0
            day = str(h.get('date', ''))[:8]
            if rows and rows[-1]['day'] == day and rows[-1]['name'] == name:
                rows[-1]['m2'] += m2
                rows[-1]['sum'] += safe_float(h.get('sum'))
            else:
                rows.append({'day': day, 'name': name, 'm2': m2, 'sum': safe_float(h.get('sum'))})
        bal_now = safe_float(client.get('debt'))
        if start_bal is None:                          # оплат ещё не было — от начала заказов
            start_bal = round(bal_now - sum(r['sum'] for r in rows), 2)
        left = start_bal
        for r in rows:
            left = round(left + r['sum'], 2)
            r['left'] = left
        return start_t, start_bal, rows

    def _orders_between(self, client, t1, t2):
        """Заказы исполнителю между двумя моментами журнала (None — без границы), по дням и клиентам."""
        import re

        def _key(d):
            d = str(d or '')
            return f"20{d[6:8]}-{d[3:5]}-{d[0:2]} {d[9:14]}" if len(d) >= 14 else ''
        rows = []
        for h in list(client.get('archived_history') or []) + list(client.get('history') or []):
            k = _key(h.get('date'))
            if bool(h.get('source_oid')) != bool(client.get('is_creditor')) or (t1 and k <= t1[:16]) or (t2 and k > t2[:16]):
                continue
            desc = str(h.get('desc', ''))
            m = re.search(r'\d', desc)
            name = desc[:m.start()].strip() if m else desc
            sz = parse_size(desc)
            if not client.get('is_creditor'):          # клиенту: кто печатал; без размеров — доп / такси
                name = (f"Печатал {h.get('creditor_name') or 'исполнитель'}" if h.get('via_malevich') else 'Печатал сам') if sz else desc
            m2 = (sz[0] * sz[1] * sz[2]) if sz else 0.0
            day = str(h.get('date', ''))[:8]
            if rows and rows[-1]['day'] == day and rows[-1]['name'] == name:
                rows[-1]['m2'] += m2
                rows[-1]['sum'] += safe_float(h.get('sum'))
            else:
                rows.append({'day': day, 'name': name, 'm2': m2, 'sum': safe_float(h.get('sum'))})
        return rows

    @staticmethod
    def _client_orders(events):
        """Заказы клиента по журналу: (печать — сумма, м² или None, если были исправления; доп и такси — сумма)."""
        printed = extra = m2 = 0.0
        exact = True
        for e in events:
            op = str(e.get('op') or '')
            if not op.startswith(('заказ', 'исправление заказа', 'удаление заказа', 'откат исправления')):
                continue
            d = safe_float(e.get('now')) - safe_float(e.get('was'))
            sz = parse_size(op.split(': ', 1)[-1])
            if op.startswith(('исправление', 'откат')):
                exact = False
            if sz:
                printed += d
                m2 += sz[0] * sz[1] * sz[2] * (-1 if op.startswith('удаление') else 1)
            else:
                extra += d
        return round(printed, 2), (round(m2, 2) if exact else None), round(extra, 2)

    def _partner_card(self, client):
        """Вторая карточка того же человека (клиент ↔ печатник) или None."""
        app = App.get_running_app()
        cid = client.get('partner_cid')
        return next((c for c in app.clients if cid and c.get('cid') == cid and c is not client
                     and bool(c.get('is_creditor')) != bool(client.get('is_creditor'))), None)

    def settlement_totals(self, client):
        """Общие суммы от прошлой оплаты до сегодня (по журналу, всегда сходятся с текущим долгом):
        start + before(напечатал, закупка, прочее) − paid + after(то же) = now.
        Оплат не было — paid=None и всё в after. since — дата прошлой оплаты ('' — с начала записей)."""
        app = App.get_running_app()
        cid = client.get('cid')
        jr = [e for e in (getattr(app, 'journal', None) or []) if cid and e.get('cid') == cid
              and abs(safe_float(e.get('now')) - safe_float(e.get('was'))) > 0.004]
        if not client.get('is_creditor') and jr and jr[0].get('was') is None:
            jr = jr[1:]                                # карточку завели уже с долгом — это «было», а не заказ
        now = round(safe_float(client.get('debt')), 2)
        groups = []                                    # оплаты; несколько подряд — одной суммой
        for i, e in enumerate(jr):
            if e.get('op') not in ('оплата', 'правка долга', 'обнуление исполнителя'):
                continue
            if groups and groups[-1][1] == i - 1 and e.get('op') == 'оплата' == jr[i - 1].get('op'):
                groups[-1][1] = i
            else:
                groups.append([i, i])

        def seg(events, delta, t1, t2):                # что прибавилось за отрезок между оплатами
            printed = bought = 0.0
            for e in events:
                op, d = str(e.get('op') or ''), safe_float(e.get('now')) - safe_float(e.get('was'))
                if op.startswith(('заказ', 'исправление заказа', 'удаление заказа', 'откат исправления')):
                    printed += d
                elif op.startswith('закупка'):
                    bought += d
            rows = self._orders_between(client, t1, t2)
            total = sum(r['sum'] for r in rows)
            if not events and abs(delta - total) < 0.01:     # журнала нет — по самим заказам
                printed = delta
            printed, bought = round(printed, 2), round(bought, 2)
            m2 = round(sum(r['m2'] for r in rows), 2) if abs(total - printed) < 0.01 else 0.0
            res = {'printed': printed, 'm2': m2, 'bought': bought,
                   'other': round(delta - printed - bought, 2), 'rows': rows, 'extra': 0.0,
                   'net_only': all(e.get('op') == 'взаимозачёт' for e in events
                                   if not str(e.get('op') or '').startswith(
                                       ('заказ', 'исправление заказа', 'удаление заказа', 'откат исправления', 'закупка')))}
            if not client.get('is_creditor'):
                own, own_m2, extra = self._client_orders(events)
                res.update(printed=own, extra=extra, m2=m2 if own_m2 is None else own_m2)
            return res

        def day_of(e):
            t = str(e.get('t', ''))
            return f"{t[8:10]}.{t[5:7]}.{t[2:4]}" if len(t) >= 10 else ''
        if not groups:
            start = round(safe_float(jr[0].get('was')), 2) if jr else self.settlement_cycle(client)[1]
            return {'since': '', 'start': start, 'before': None, 'paid': None, 'day': '', 'kind': '',
                    'left': start, 'after': seg(jr, round(now - start, 2), None, None), 'now': now}
        first, last = groups[-1]
        prev = groups[-2][1] if len(groups) > 1 else None
        begin = 0 if prev is None else prev + 1
        start = round(safe_float(jr[prev].get('now') if prev is not None else jr[0].get('was')), 2)
        was, left = round(safe_float(jr[first].get('was')), 2), round(safe_float(jr[last].get('now')), 2)
        t_prev = str(jr[prev].get('t', '')) if prev is not None else None
        return {'since': day_of(jr[prev]) if prev is not None else '', 'start': start,
                'before': seg(jr[begin:first], round(was - start, 2), t_prev, str(jr[first].get('t', ''))),
                'paid': round(was - left, 2), 'day': day_of(jr[last]), 'kind': jr[last].get('op'), 'left': left,
                'after': seg(jr[last + 1:], round(now - left, 2), str(jr[last].get('t', '')), None), 'now': now}

    def _fit_cell(self, text, size, side, share):
        """Одна строка текста: не переносится, при нехватке места становится мельче."""
        hold = AnchorLayout(anchor_x=side, anchor_y='center', size_hint_x=share)
        lb = Label(text=text, markup=True, font_size=_sp(size), color=GR_TEXT, size_hint=(None, None))

        def fit(*a):
            lb.size = lb.texture_size
            if hold.width > _sp(40) and lb.texture_size[0] > hold.width and lb.font_size > _sp(8):
                lb.font_size = max(_sp(8), lb.font_size * hold.width / lb.texture_size[0] * 0.98)
        lb.bind(texture_size=fit)
        hold.bind(width=fit)
        hold.add_widget(lb)
        return hold

    def _settlement_panel(self, client, on_open=None, on_partner=None):
        """Панель «от прошлой оплаты до сегодня»: было → напечатал → отдал → (напечатал после) → итог."""
        t = self.settlement_totals(client)
        mine = bool(client.get('is_creditor'))         # печатник — мой долг ему; клиент — его долг мне

        def bal(v, debt, pre, zero):                   # (подпись, сумма, цвет): долг или предоплата
            if v > 0.004:
                return debt, f"{rub(v)} р", '#FF8A80'
            if v < -0.004:
                return pre, f"{rub(abs(v))} р", '#8FE6B0'
            return zero, "0 р", '#AAB4C8'

        def sgn(v):
            return f"{'+' if v >= 0 else '−'}{rub(abs(v))} р"

        def added(g, word):
            out = []
            if not mine and g['m2'] > 0:               # всё печатал сам — так и написать
                who = {x['name'] for x in g['rows'] if x['m2'] > 0}
                if who == {'Печатал сам'}:
                    word = {'Напечатано': 'Я напечатал', 'Потом напечатано': 'Потом напечатал'}.get(word, word)
            if abs(g['printed']) > 0.004:
                m2 = f"  [color=#5FD3FF]{format_num_simple(g['m2'])} м²[/color]" if g['m2'] > 0 else ''
                out.append((word + m2, ('−' if g['printed'] < 0 else '') + f"{rub(abs(g['printed']))} р", '#FFB74D'))
            if abs(g['bought']) > 0.004:
                out.append(('Закупка рулона', sgn(g['bought']), '#FFB74D'))
            if abs(g['extra']) > 0.004:
                out.append(('Доп. работы, такси', ('−' if g['extra'] < 0 else '') + f"{rub(abs(g['extra']))} р", '#FFB74D'))
            if abs(g['other']) > 0.004:
                out.append(('Взаимозачёт' if g['net_only'] else 'Зачёт и прочее', sgn(g['other']), '#FFB74D'))
            return out
        w_first, w_then = ('Он мне напечатал', 'Потом напечатал') if mine else ('Напечатано', 'Потом напечатано')
        lines = [bal(t['start'], 'Я был должен' if mine else 'Было долга', 'Была предоплата', 'Был в расчёте')]
        if t['before']:
            lines += added(t['before'], w_first)
        if t['paid'] is not None:
            if t['kind'] == 'оплата':
                lines.append((f"{'Я отдал' if mine else 'Оплата'} {t['day'][:5]}", f"{rub(abs(t['paid']))} р", '#FFFFFF'))
            else:
                word = 'Обнулил' if t['kind'] == 'обнуление исполнителя' else 'Исправил сам'
                lines.append((f"{word} {t['day'][:5]}", sgn(-t['paid']), '#FFFFFF'))
        lines += added(t['after'], w_then if t['paid'] is not None else w_first)
        lines.append(bal(t['now'], 'ИТОГ: Я ДОЛЖЕН' if mine else 'ИТОГ: ДОЛЖЕН МНЕ', 'ИТОГ: ПРЕДОПЛАТА', 'ИТОГ: В РАСЧЁТЕ'))

        head = f"с {t['since']} по сегодня" if t['since'] else "с начала по сегодня"
        top = BoxLayout(size_hint_y=None, height=_sp(28), spacing=_sp(6))
        top.add_widget(self._fit_cell(f"[color=#9EABBD]{head}[/color]", 13, 'left', 1))
        if on_partner:                                 # тот же человек — и клиент, и печатник: переход между карточками
            b_part = RoundedButton(text="ЕГО ЗАКАЗЫ >" if mine else "ОН МНЕ ПЕЧАТАЛ >", bg_color=(0.12, 0.45, 0.42, 1),
                                   bold=True, font_size='11sp', radius=GR_RADIUS,
                                   size_hint=(None, None), width=_sp(94 if mine else 118), height=_sp(28))
            b_part.bind(on_release=lambda x: on_partner())
            top.add_widget(b_part)
        if on_open:                                    # видно, что можно открыть полную историю расчётов
            b_open = RoundedButton(text="ПОДРОБНО >", bg_color=GR_ACCENT, bold=True, font_size='12sp', radius=GR_RADIUS,
                                   size_hint=(None, None), width=_sp(104), height=_sp(28))
            b_open.bind(on_release=lambda x: on_open())
            top.add_widget(b_open)
        box = [top]
        for i, (cap, val, col) in enumerate(lines):
            big = i == len(lines) - 1
            row = BoxLayout(size_hint_y=None, height=_sp(25 if big else 21))
            row.add_widget(self._fit_cell(f"[b]{cap}[/b]" if big else cap, 17 if big else 15, 'left', 0.66))
            row.add_widget(self._fit_cell(f"[b][color={col}]{val}[/color][/b]", 17 if big else 15, 'right', 0.34))
            box.append(row)
        panel = self._gr_panel(box, pad=7)
        panel.spacing = _sp(1)

        def _edge(w, *a):                              # заметная рамка вокруг общих сумм
            w.canvas.after.clear()
            with w.canvas.after:
                Color(0.2, 0.75, 0.84, 1)
                Line(rounded_rectangle=(w.x + 1, w.y + 1, w.width - 2, w.height - 2, GR_RADIUS), width=1.6)
        panel.bind(pos=_edge, size=_edge)
        return panel

    def settlement_periods(self, client):
        """История расчётов: [{'d1','d2','start','lines':[(день, текст, сумма, вид)],'end','open'}...] по порядку.
        Каждый период — от оплаты до следующей оплаты включительно; последний (open) — после последней оплаты.
        Только чтение журнала и заказов: ничего не удаляется и не меняется."""
        app = App.get_running_app()
        cid = client.get('cid')
        jr = [e for e in (getattr(app, 'journal', None) or []) if cid and e.get('cid') == cid
              and abs(safe_float(e.get('now')) - safe_float(e.get('was'))) > 0.004]
        now = round(safe_float(client.get('debt')), 2)

        def day_of(e):
            t = str(e.get('t', ''))
            return f"{t[8:10]}.{t[5:7]}.{t[2:4]}" if len(t) >= 10 else ''

        def is_order(op):
            return op.startswith(('заказ', 'исправление заказа', 'удаление заказа', 'откат исправления'))
        pays = ('оплата', 'правка долга', 'обнуление исполнителя')
        if not client.get('is_creditor') and jr and jr[0].get('was') is None:
            jr = jr[1:]
        parts, cur = [], []                            # [(события, оплаты)...]; оплаты и правки подряд — в одном периоде
        for i, e in enumerate(jr):
            if e.get('op') in pays:
                if parts and not cur:                  # оплаты и правки подряд, без заказов между ними
                    parts[-1][1].append(e)
                else:
                    parts.append((cur, [e]))
                    cur = []
            else:
                cur.append(e)
        parts.append((cur, []))
        result, t1, d1 = [], None, ''
        bal = round(safe_float(jr[0].get('was')), 2) if jr else self.settlement_cycle(client)[1]
        for events, paid in parts:
            t2 = str(paid[0].get('t', '')) if paid else None
            rows = self._orders_between(client, t1, t2)
            printed = sum(safe_float(e.get('now')) - safe_float(e.get('was'))
                          for e in events if is_order(str(e.get('op') or '')))
            lines = []
            by_rows = not jr or abs(sum(r['sum'] for r in rows) - printed) < 0.01
            if by_rows:                                # заказы — по клиентам, с метрами
                for r in rows:
                    m2 = f"  [color=#5FD3FF]{format_num_simple(round(r['m2'], 2))} м²[/color]" if r['m2'] > 0 else ''
                    lines.append((r['day'], escape_markup(r['name'] or 'Заказ') + m2, round(r['sum'], 2), 'print'))
            by_day = not by_rows and not client.get('is_creditor')
            if by_day:                                 # клиент, заказы дописаны задним числом — по дням записи
                for day in dict.fromkeys(day_of(e) for e in events):
                    own, m2, extra = self._client_orders([e for e in events if day_of(e) == day])
                    if abs(own) > 0.004:
                        lines.append((day, 'Напечатано' + (f"  [color=#5FD3FF]{format_num_simple(m2)} м²[/color]" if m2 else ''), own, 'print'))
                    if abs(extra) > 0.004:
                        lines.append((day, 'Доп. работы, такси', extra, 'print'))
            for e in events:
                op = str(e.get('op') or '')
                if (by_rows or by_day) and is_order(op):
                    continue
                d = round(safe_float(e.get('now')) - safe_float(e.get('was')), 2)
                lines.append((day_of(e), escape_markup(op[:1].upper() + op[1:]), d, 'print' if is_order(op) else 'other'))
            lines.sort(key=lambda x: (x[0][6:8], x[0][3:5], x[0][0:2]))
            for e in paid:
                word = {'оплата': 'Я отдал' if client.get('is_creditor') else 'Оплата', 'правка долга': 'Исправил сам'}.get(e.get('op'), 'Обнулил')
                lines.append((day_of(e), word, round(safe_float(e.get('now')) - safe_float(e.get('was')), 2),
                              'pay' if e.get('op') == 'оплата' else 'fix'))
            end = round(safe_float(paid[-1].get('now')), 2) if paid else now
            if lines or not paid:
                result.append({'d1': d1, 'd2': day_of(paid[-1]) if paid else '', 'start': bal, 'lines': lines,
                               'end': end, 'open': not paid})
            if paid:
                bal, t1, d1 = end, str(paid[-1].get('t', '')), day_of(paid[-1])
        return result

    @staticmethod
    def recent_periods(periods, days=31):
        """Расчёты, закрытые за последний месяц, и текущий; последний виден всегда. Старые не удаляются."""
        edge = (datetime.now() - timedelta(days=days)).strftime('%y%m%d')
        return [p for i, p in enumerate(periods) if p['open'] or i == len(periods) - 1
                or p['d2'][6:8] + p['d2'][3:5] + p['d2'][0:2] >= edge]

    def show_settlement(self, client, limit=0):
        """История расчётов по датам: сверху последний период, внутри — все действия по числам и итог.
        limit=0 — только за последний месяц; больше нуля (кнопка «СТАРЫЕ») — столько последних расчётов."""
        app = App.get_running_app()
        if not app:
            return
        name = client.get('name', '').upper()
        content = BoxLayout(orientation='vertical', spacing=_sp(6), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title=f"РАСЧЁТЫ: {name}", content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG

        def _bal(v):
            if v < -0.004:
                return f"[color=#8FE6B0]предоплата {rub(abs(v))} р[/color]"
            if v > 0.004:
                return f"[color=#FF8A80]{'я должен' if client.get('is_creditor') else 'долг'} {rub(v)} р[/color]"
            return "[color=#AAB4C8]в расчёте, 0[/color]"

        def line(left, right, h=20):
            row = BoxLayout(size_hint_y=None, height=_sp(h))
            row.add_widget(self._fit_cell(left, 14, 'left', 0.7))
            row.add_widget(self._fit_cell(right, 14, 'right', 0.3))
            return row
        content.add_widget(self._gr_panel([self._gr_auto_label(
            f"[b]Сейчас: {_bal(safe_float(client.get('debt')))}[/b]", font='17sp', color=GR_TEXT)], pad=6))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(6), size_hint_y=None, padding=[2, 2, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)
        periods = self.settlement_periods(client)
        if len(periods) > 1 and periods[-1]['open'] and not periods[-1]['lines']:
            periods = periods[:-1]                     # после последней оплаты ещё ничего не было
        shown = periods[-limit:] if limit else self.recent_periods(periods)
        for p in reversed(shown):
            if p['open']:
                head = f"с {p['d1']} по сегодня" if p['d1'] else "по сегодня"
            else:
                head = f"{p['d1']} — {p['d2']}" if p['d1'] else f"до {p['d2']}"
            box = [line(f"[b][color=#5FD3FF]{head}[/color][/b]", ''),
                   line(f"[color=#AAB4C8]Было: [/color]{_bal(p['start'])}", '')]
            for day, text, amount, kind in p['lines']:
                col = {'print': '#FFB74D', 'pay': '#FFFFFF'}.get(kind, '#C9B6FF')
                val = (rub(abs(amount)) if kind == 'pay' or (kind == 'print' and amount > 0)
                       else f"{'+' if amount >= 0 else '−'}{rub(abs(amount))}")
                box.append(line(f"[color=#AAB4C8]{day[:5]}[/color]  {'[b]' + text + '[/b]' if kind == 'pay' else text}",
                                f"[b][color={col}]{val} р[/color][/b]"))
            box.append(line(f"[b]ИТОГ: {_bal(p['end'])}[/b]", '', 23))
            card = self._gr_panel(box, pad=6)
            card.spacing = _sp(1)
            grid.add_widget(card)
        if len(periods) > len(shown):
            more = RoundedButton(text="СТАРЫЕ", bg_color=(0.22, 0.28, 0.4, 1), font_size='12sp', radius=GR_RADIUS,
                                 size_hint=(None, None), width=_sp(90), height=_sp(28))
            more.bind(on_release=lambda x: self.safe_transition(pop, self.show_settlement, client, len(shown) + 40))
            hold = AnchorLayout(anchor_x='center', size_hint_y=None, height=_sp(32))
            hold.add_widget(more)
            grid.add_widget(hold)
        b_all = RoundedButton(text="ВСЕ ОПЛАТЫ И ПРАВКИ", bg_color=(0.12, 0.45, 0.42, 1), bold=True,
                              font_size='15sp', radius=GR_RADIUS, size_hint_y=None, height=_sp(40))
        b_all.bind(on_release=lambda x: self.show_debt_moves(client))
        content.add_widget(b_all)
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_debt_moves(self, client):
        """Движение долга карточки из журнала: заказы, оплаты («отдал»), ручные правки, взаимозачёт."""
        app = App.get_running_app()
        if not app:
            return
        cid = client.get('cid')
        moves = [e for e in (getattr(app, 'journal', None) or []) if cid and e.get('cid') == cid
                 and abs(safe_float(e.get('now')) - safe_float(e.get('was'))) > 0.004]
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title=f"ДВИЖЕНИЕ: {client.get('name', '').upper()}", content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG
        content.add_widget(self._gr_auto_label(
            "Каждое изменение долга: заказы, оплаты, ручные правки. Сверху — последние.",
            font='13sp', color=(0.62, 0.67, 0.74, 1)))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(6), size_hint_y=None, padding=[2, 4, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        def title_of(op):
            op = op or ''
            if op == 'оплата':
                return 'Оплата / отдал' if client.get('is_creditor') else 'Оплата'
            if op == 'правка долга':
                return 'Исправлено вручную'
            if op.startswith('заказ: '):
                return 'Заказ: ' + op[7:]
            if op == 'изменение':
                return 'Изменение'
            return op[:1].upper() + op[1:]

        if not moves:
            grid.add_widget(self._gr_auto_label("[color=#7A8494]Пока нет записей[/color]", font='15sp'))
        for e in reversed(moves[-200:]):
            was, now = safe_float(e.get('was')), safe_float(e.get('now'))
            diff = round(now - was, 2)
            col = '#FF8A80' if diff > 0 else '#8FE6B0'
            t = str(e.get('t', ''))
            date = f"{t[8:10]}.{t[5:7]}.{t[2:4]} {t[11:16]}" if len(t) >= 16 else t
            txt = (f"[color=#AAB4C8]{date}[/color]   [b][color={col}]{'+' if diff > 0 else '−'}{rub(abs(diff))} р[/color][/b]\n"
                   f"[b]{escape_markup(title_of(e.get('op')))}[/b]\n"
                   f"[color=#7F8A99]было {rub(was)} р, стало {rub(now)} р[/color]")
            grid.add_widget(self._gr_panel([self._gr_auto_label(txt, font='15sp', color=GR_TEXT, halign='left')], pad=8))
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_current_profit_history(self, *args):
        app = App.get_running_app()
        if not app:
            return
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title="ИСТОРИЯ ТЕКУЩЕЙ", content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG
        content.add_widget(self._gr_auto_label(
            "Здесь записано, когда вы обнуляли текущую прибыль или вычитали из неё.\n"
            "Общая прибыль от этого не меняется.",
            font='13sp', color=(0.62, 0.67, 0.74, 1)))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(6), size_hint_y=None, padding=[2, 4, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        def describe(e):
            amt = safe_float(e.get('amount'))
            kind = e.get('kind', '')
            has = 'before' in e and 'after' in e
            tail = (f"\n[color=#7F8A99]было {rub(e['before'])} р, стало {rub(e['after'])} р[/color]" if has else '')
            if kind == 'обнулено':
                head = f"[b]Обнулили текущую[/b]\n[color=#5FD3FF]было {rub(amt)} р, стало 0[/color]"
                tail = ''
            elif kind == 'вычтено':
                head = f"[b]Вычли[/b]  [color=#FFB74D]−{rub(amt)} р[/color]"
            else:
                word = 'меньше' if amt >= 0 else 'больше'
                head = f"[b]Исправили[/b]  [color=#FFB74D]текущая {word} на {rub(abs(amt))} р[/color]"
            note = f"\n[color=#FFFFFF]{escape_markup(e['note'])}[/color]" if e.get('note') else ''
            return f"[color=#AAB4C8]{e.get('date', '')}[/color]\n{head}{tail}{note}"

        def fill():
            grid.clear_widgets()
            takes = list(getattr(app, 'profit_takes', []) or [])
            if not takes:
                grid.add_widget(self._gr_auto_label("[color=#7A8494]Пока ничего не обнуляли и не вычитали[/color]",
                                                    font='15sp'))
                return
            for e in reversed(takes):
                lbl = self._gr_auto_label(describe(e), font='15sp', color=GR_TEXT, halign='left')
                x = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, None),
                               width=_sp(46), height=_sp(40), radius=GR_RADIUS)
                x.bind(on_release=lambda b, ent=e: details(ent))
                row = BoxLayout(orientation='horizontal', spacing=_sp(8), size_hint_y=None)
                box = self._gr_panel([lbl], pad=8)
                row.add_widget(box)
                xw = AnchorLayout(size_hint_x=None, width=_sp(46), anchor_y='center')
                xw.add_widget(x)
                row.add_widget(xw)
                box.bind(height=lambda w, h, r=row: setattr(r, 'height', max(h, _sp(44))))
                grid.add_widget(row)

        def details(ent):
            """Подробно про запись и отмена её (текущая вернётся как была)."""
            amt = safe_float(ent.get('amount'))
            box = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
            dp_ = TopMenuPopup(title="ЗАПИСЬ", content=box, size_hint=(0.94, 0.7))
            dp_.background_color = GR_BG
            box.add_widget(self._gr_panel([self._gr_auto_label(describe(ent), font='16sp', color=GR_TEXT, halign='left')]))
            back = 'прибавится' if amt >= 0 else 'вычтется'
            box.add_widget(self._gr_auto_label(
                f"Если сделали по ошибке — отмените запись.\nК текущей прибыли {back} {rub(abs(amt))} р,\n"
                f"она станет такой, как была до этого.\nОбщая прибыль и долги не меняются.",
                font='14sp', color=(0.62, 0.67, 0.74, 1)))
            b_undo = RoundedButton(text="ОТМЕНИТЬ ЭТУ ЗАПИСЬ", bg_color=(0.45, 0.17, 0.17, 1), border_color=GR_BORDER,
                                   size_hint_y=None, height=_sp(50), bold=True, font_size='15sp', radius=GR_RADIUS)

            def _do(*a):
                dp_.dismiss()
                undo(ent)
            b_undo.bind(on_release=_do)
            box.add_widget(b_undo)
            box.add_widget(Widget())
            box.add_widget(self.get_bottom_buttons(dp_, cancel_text="ЗАКРЫТЬ"))
            dp_.open()

        def undo(ent):
            ok, msg = app.undo_take(ent)
            if not ok:
                self._stub_popup('ИСТОРИЯ ТЕКУЩЕЙ', msg)
                return
            fill()
            self.refresh_list()
        fill()
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_profit_history_popup(self, *args):
        app = App.get_running_app()
        if not app:
            return
        log = list(getattr(app, 'profit_log', []) or [])
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=10, size_hint_y=None, padding=[6, 8, 6, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        pop = TopMenuPopup(title="ИСТОРИЯ ПРИБЫЛИ",
                           content=BoxLayout(orientation='vertical', spacing=17, padding=[12, 12, 12, 12]),
                           size_hint=(0.95, 0.9))
        pop.title_size = '18sp'
        pop.background_color = (0.043, 0.055, 0.08, 1)
        legend = Label(text="", markup=True, font_size='13sp', size_hint_y=None, height=_sp(66), halign='center', valign='middle')
        legend.text = ("[color=#8FE6B0]зелёный — прибыль (свободные деньги)[/color]\n"
                       "[color=#8FB8FF]синий — ушло на окупаемость рулона[/color]")
        legend.bind(size=lambda s, v: setattr(s, 'text_size', v))
        if not log:
            empty = Label(text="[color=#5A6472]\u041f\u043e\u043a\u0430 \u043d\u0435\u0442 \u0437\u0430\u043f\u0438\u0441\u0435\u0439.\n\u041d\u043e\u0432\u044b\u0435 \u0437\u0430\u043a\u0430\u0437\u044b \u043f\u043e\u044f\u0432\u044f\u0442\u0441\u044f \u0437\u0434\u0435\u0441\u044c.[/color]",
                          markup=True, font_size='16sp', size_hint_y=None, height=150, halign='center', valign='middle')
            empty.bind(size=lambda s, v: setattr(s, 'text_size', v))
            grid.add_widget(empty)
        else:
            _MN = ["", "\u044f\u043d\u0432\u0430\u0440\u044f", "\u0444\u0435\u0432\u0440\u0430\u043b\u044f", "\u043c\u0430\u0440\u0442\u0430", "\u0430\u043f\u0440\u0435\u043b\u044f", "\u043c\u0430\u044f", "\u0438\u044e\u043d\u044f", "\u0438\u044e\u043b\u044f", "\u0430\u0432\u0433\u0443\u0441\u0442\u0430", "\u0441\u0435\u043d\u0442\u044f\u0431\u0440\u044f", "\u043e\u043a\u0442\u044f\u0431\u0440\u044f", "\u043d\u043e\u044f\u0431\u0440\u044f", "\u0434\u0435\u043a\u0430\u0431\u0440\u044f"]
            def _sd(d):
                try:
                    p = (d or '').split(' ')[0].split('.'); return '%d %s' % (int(p[0]), _MN[int(p[1])])
                except Exception:
                    return d or ''
            _since = self._stats_since()
            _ss_txt = ((getattr(app, '_extra_data', None) or {}).get('stats_since') or '')[:8]
            _divider_done = False
            _orders = {}
            for _c in app.clients:
                for _h in _c.get('history', []) + _c.get('archived_history', []):
                    if _h.get('oid'):
                        _orders[_h['oid']] = _h
            _old_rows = []
            _old_items = [it for it in log if _since is not None and not self._after(it.get('date'), _since)]
            _old_sum = sum(safe_float(it.get('profit', 0)) for it in _old_items)
            _old_btn = None
            if _since is not None and not any(self._after(it.get('date'), _since) for it in log):
                grid.add_widget(self._gr_auto_label(
                    f"[color=#7A8494]После обнуления {_ss_txt} заказов ещё нет[/color]", font='14sp'))
            for it in reversed(log):
                _old = _since is not None and not self._after(it.get('date'), _since)
                if _old and not _divider_done:          # прошлое свёрнуто в одну строку с суммой
                    _divider_done = True
                    _sg = '+' if _old_sum >= 0 else '-'
                    _old_title = (f"ДО ОБНУЛЕНИЯ {_ss_txt}: {_sg}{rub(abs(_old_sum))} \u20bd\n"
                                  f"{len(_old_items)} зак. — ")
                    _old_btn = RoundedButton(text=_old_title + "показать", bg_color=(0.2, 0.23, 0.29, 1),
                                             size_hint_y=None, height=_sp(56), bold=True, font_size='14sp',
                                             radius=GR_RADIUS)

                    def _toggle(b, _t=_old_title):
                        if getattr(b, '_open', False):
                            for w in _old_rows:
                                grid.remove_widget(w)
                            b._open = False
                            b.text = _t + "показать"
                        else:
                            for w in _old_rows:
                                grid.add_widget(w)
                            b._open = True
                            b.text = _t + "скрыть"
                    _old_btn.bind(on_release=_toggle)
                    grid.add_widget(_old_btn)
                pr = safe_float(it.get('profit', 0))
                to_roll = safe_float(it.get('to_roll', 0))
                col = '#8FE6B0' if pr >= 0 else '#FF6B6B'
                if _old:
                    col = '#6F7A88'
                sign = '+' if pr >= 0 else '-'
                name = (it.get('name') or '').upper()
                date = _sd(it.get('date') or '')
                row = BoxLayout(orientation='horizontal', size_hint_y=None, height=90, padding=[16, 10, 16, 10])
                def _rb(w, *a):
                    w.canvas.before.clear()
                    with w.canvas.before:
                        Color(0.1, 0.12, 0.16, 1)
                        RoundedRectangle(pos=w.pos, size=w.size, radius=[(14, 14)] * 4)
                row.bind(pos=_rb, size=_rb)
                extra = f"  [size=13sp][color=#8FB8FF]в рулон {rub(to_roll)}[/color][/size]" if to_roll > 0.004 else ''
                _h = _orders.get(it.get('oid'))
                if False and _h is not None and not _old:   # «чист. ≈» убрано 25.11 (только в статистике) : заказ − исполнителю − материал с обрезками
                    try:
                        _net = safe_float(_h.get('sum')) - safe_float(_h.get('print_cost')) - app.order_material_cost(_h)
                        extra += (f"\n[size=13sp][color=#FFD54F]чист. ≈ {'-' if _net < 0 else ''}"
                                  f"{rub(abs(_net))} \u20bd[/color][/size]")
                    except Exception:
                        pass
                line = Label(text=f"[b]{name}[/b]  [size=12sp][color=#7A8494]{date}[/color][/size]   [b][color={col}]{sign}{rub(abs(pr))} \u20bd[/color][/b]" + extra,
                             markup=True, font_size='17sp', color=((0.55, 0.6, 0.66, 1) if _old else (1, 1, 1, 1)),
                             halign='left', valign='middle')
                line.bind(width=lambda s, v: setattr(s, 'text_size', (v, None)))
                line.bind(texture_size=lambda s, v, r=row: setattr(r, 'height', max(90, v[1] + 20)))
                row.add_widget(line)
                if _old:
                    _old_rows.append(row)               # показываются по нажатию на строку «ДО ОБНУЛЕНИЯ»
                else:
                    grid.add_widget(row)
        pop.content.add_widget(legend)
        pop.content.add_widget(scroll)
        btn_clear = RoundedButton(text="\u041e\u0427\u0418\u0421\u0422\u0418\u0422\u042c \u0418\u0421\u0422\u041e\u0420\u0418\u042e", bg_color=(0.5, 0.22, 0.55, 1), size_hint_y=None, height=104, bold=True, radius=22, font_size='19sp')
        def _do_clear_log(*a):
            cp = AppPopup(title="\u0412\u041d\u0418\u041c\u0410\u041d\u0418\u0415", size_hint=(0.85, 0.5), content=BoxLayout(orientation='vertical', spacing=18, padding=20))
            cp.background_color = (0.043, 0.055, 0.08, 1)
            msg = Label(text="\u041e\u0447\u0438\u0441\u0442\u0438\u0442\u044c \u0432\u0441\u044e \u0438\u0441\u0442\u043e\u0440\u0438\u044e \u043f\u0440\u0438\u0431\u044b\u043b\u0438?", halign='center', valign='middle', font_size='18sp')
            msg.bind(size=lambda s, v: setattr(s, 'text_size', v))
            byes = RoundedButton(text="\u0414\u0410, \u041e\u0427\u0418\u0421\u0422\u0418\u0422\u042c", bg_color=(0.5, 0.22, 0.55, 1), size_hint_y=None, height=100, bold=True)
            def _yes(x):
                snap = snapshot(app)
                app.profit_log = []
                ok, message = commit(app, snap)
                if not ok:
                    self._stub_popup('ИСТОРИЯ ПРИБЫЛИ', message)
                    return
                cp.dismiss()
                pop.dismiss()
            byes.bind(on_release=_yes)
            cp.content.add_widget(msg)
            cp.content.add_widget(byes)
            cp.content.add_widget(self.get_bottom_buttons(cp, cancel_text="\u041e\u0422\u041c\u0415\u041d\u0410"))
            cp.open()
        btn_clear.bind(on_release=_do_clear_log)
        pop.content.add_widget(btn_clear)
        pop.content.add_widget(self.get_bottom_buttons(pop, cancel_text="\u0417\u0410\u041a\u0420\u042b\u0422\u042c"))
        pop.open()

    def confirm_global_reset(self, parent_pop=None):
        app = App.get_running_app()
        if not app:
            return
        p_conf = AppPopup(title="ВНИМАНИЕ! СБРОС ВСЕГО!", content=BoxLayout(orientation='vertical', spacing=20, padding=20), size_hint=(0.85, 0.5))
        btn_yes = RoundedButton(text="ДА, СБРОСИТЬ ВСЕ", bg_color=(0.8, 0.2, 0.2, 1), height=100, size_hint_y=None, bold=True)

        def on_yes_global(x):
            if getattr(p_conf, 'is_dismissing_flag', False): return
            p_conf.is_dismissing_flag = True
            try:
                app.write_verified_backup()
            except Exception as exc:
                p_conf.is_dismissing_flag = False
                self._stub_popup('СБРОС', 'Сброс не выполнен: не удалось сделать резервную копию. ' + str(exc))
                return
            snap = snapshot(app)
            for c in app.clients:
                c.update({'debt': '0', 'zakupka_total': '0', 'history': []})
            app.profit_correction = '0'
            _old_taken = (getattr(app, 'profit_taken', '0'), list(getattr(app, 'profit_takes', []) or []))
            app.profit_taken, app.profit_takes = '0', []
            ok, message = commit(app, snap, 'общий сброс')
            if not ok:
                app.profit_taken, app.profit_takes = _old_taken
                p_conf.is_dismissing_flag = False
                self._stub_popup('СБРОС', message)
                return
            self.refresh_list()
            p_conf.dismiss()
            if parent_pop is not None and not getattr(parent_pop, 'is_dismissing_flag', False):
                parent_pop.is_dismissing_flag = True
                parent_pop.dismiss()

        btn_yes.bind(on_release=on_yes_global)
        p_conf.content.add_widget(Label(text="Вы уверены, что хотите обнулить\nдолги ВСЕХ клиентов, истории\nи всю чистую прибыль?", halign='center'))
        p_conf.content.add_widget(btn_yes)
        p_conf.content.add_widget(self.get_bottom_buttons(p_conf, cancel_text="ОТМЕНА"))
        p_conf.open()

    def show_reports_stub(self, *args):
        self.show_reports_popup()

    def show_reports_popup(self, period='month'):
        app = App.get_running_app()
        if not app:
            return
        m_indices, o_idx, b_idx, c_idx = app.get_special_clients()
        special_debt_indices = [i for i in (b_idx, c_idx) if i is not None]

        now = datetime.now()
        today_str = now.strftime("%d.%m.%y")
        month_str = now.strftime("%m.%y")

        def in_period(date_field):
            d = (date_field or '').split(' ')[0]
            if period == 'day':
                return d == today_str
            elif period == 'month':
                parts = d.split('.')
                return len(parts) == 3 and f"{parts[1]}.{parts[2]}" == month_str
            return True  # all

        total_revenue, paid_to_print, banner_purchases, net_profit = period_totals(app, in_period)

        # ── UI ──
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=12, padding=[12, 15, 12, 15], size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        _ptitle = {'day': 'СЕГОДНЯ', 'month': 'ЗА МЕСЯЦ', 'all': 'ЗА ВСЁ ВРЕМЯ'}
        pop = TopMenuPopup(title=f"ОТЧЁТ · {_ptitle.get(period, '')}", content=scroll, size_hint=(0.96, 0.92))
        pop.title_size = '20sp'

        # Переключатель периода
        period_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=80, spacing=8)
        for pk, pn in (('day', 'ДЕНЬ'), ('month', 'МЕСЯЦ'), ('all', 'ВСЁ')):
            active = (pk == period)
            pbtn = RoundedButton(text=pn, bg_color=(0.2, 0.55, 0.85, 1) if active else (0.25, 0.25, 0.3, 1),
                                 font_size='18sp', bold=True)
            pbtn.bind(on_release=lambda x, k=pk: self.safe_transition(pop, self.show_reports_popup, k))
            period_box.add_widget(pbtn)
        content.add_widget(period_box)

        # Главная карточка — чистая прибыль
        prof_card = BoxLayout(orientation='vertical', size_hint_y=None, height=200, padding=[15, 16, 15, 16], spacing=8)
        def _draw_pc(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.1, 0.28, 0.16, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(18,18)]*4)
                Color(0.25, 0.7, 0.4, 0.4)
                RoundedRectangle(pos=(w.x+2, w.y+2), size=(w.width-4, w.height-4), radius=[(16,16)]*4)
        prof_card.bind(pos=_draw_pc, size=_draw_pc)
        # акцентная плашка заголовка
        _pl1 = BgLabel(text="[b][color=#CFF5DD]ЧИСТАЯ ПРИБЫЛЬ ЗА ПЕРИОД[/color][/b]", markup=True, font_size='15sp',
                     halign='center', valign='middle', size_hint_y=0.36, radius=10)
        _pl1.bg_color = [0.06, 0.18, 0.1, 1]
        _pl1.bind(size=lambda s, v: setattr(s, 'text_size', v))
        _pl2 = Label(text=f"[b][color=#8FE6B0]{rub(net_profit)} руб[/color][/b]", markup=True,
                     font_size='30sp', halign='center', valign='middle', size_hint_y=0.64)
        _pl2.bind(size=lambda s, v: setattr(s, 'text_size', v))
        prof_card.add_widget(_pl1)
        prof_card.add_widget(_pl2)
        content.add_widget(prof_card)

        def stat_row(title, value, color="#FFFFFF"):
            row = BgLabel(text=f"[b]{title}:[/b]  [color={color}]{value}[/color]", markup=True,
                          font_size='17sp', halign='left', valign='middle', size_hint_y=None, height=58, radius=10, padding=[14, 8])
            row.bg_color = [0.14, 0.14, 0.18, 1]
            def _upd(s, *a):
                s.text_size = (s.width - 28, None)
            row.bind(width=_upd)
            def _h(s, ts):
                s.height = max(58, ts[1] + 22)
            row.bind(texture_size=_h)
            return row

        def stat_row2(title, value, color="#9FE6B5"):
            # Название сверху жирным белым, значение строчкой ниже (value несёт свои цвета)
            row = BgLabel(text=f"[b][color=#FFFFFF]{title}[/color][/b]\n[size=16sp]{value}[/size]", markup=True,
                          font_size='18sp', halign='left', valign='middle', size_hint_y=None, height=76, radius=10, padding=[14, 10])
            row.bg_color = [0.14, 0.14, 0.18, 1]
            def _upd(s, *a):
                s.text_size = (s.width - 28, None)
            row.bind(width=_upd)
            def _h(s, ts):
                s.height = max(76, ts[1] + 24)
            row.bind(texture_size=_h)
            return row

        content.add_widget(stat_row("ОБОРОТ (клиенты)", f"{rub(total_revenue)} р", "#8FD3FF"))
        content.add_widget(stat_row("ОТДАНО ЗА ПЕЧАТЬ", f"{rub(paid_to_print)} р", "#FF8A80"))
        content.add_widget(stat_row("ЗАКУПКА БАНЕРОВ", f"{rub(banner_purchases)} р", "#FF8A80"))

        # ── ДАННЫЕ: копия базы, загрузка, общий сброс ──
        content.add_widget(Widget(size_hint_y=None, height=14))
        data_box = BoxLayout(orientation='vertical', spacing=10, padding=[16, 12, 16, 16], size_hint_y=None, height=330)
        def _draw_data_box(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(1, 0.84, 0.31, 1)
                Line(rounded_rectangle=(w.x + 1, w.y + 1, w.width - 2, w.height - 2, 18), width=1.6)
        data_box.bind(pos=_draw_data_box, size=_draw_data_box)
        d_title = Label(text="[b][color=#FFD54F]ДАННЫЕ[/color][/b]", markup=True, font_size='18sp',
                        size_hint_y=None, height=44, halign='center', valign='middle')
        d_title.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        data_box.add_widget(d_title)
        transfer_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=90)
        btn_export = RoundedButton(text="ЭКСПОРТ", bg_color=(0.15, 0.45, 0.7, 1), bold=True, font_size='19sp')
        btn_export.bind(on_release=lambda x: self.export_database())
        btn_import = RoundedButton(text="ИМПОРТ", bg_color=(0.35, 0.3, 0.6, 1), bold=True, font_size='19sp')
        btn_import.bind(on_release=lambda x: self.start_import())
        transfer_row.add_widget(btn_export)
        transfer_row.add_widget(btn_import)
        data_box.add_widget(transfer_row)
        d_hint = Label(text="[color=#AAB4C8]копия всех данных в файл / загрузка из файла[/color]", markup=True,
                       font_size='13sp', size_hint_y=None, height=40, halign='center', valign='middle')
        d_hint.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        data_box.add_widget(d_hint)
        btn_global_reset = RoundedButton(text="СБРОС ВСЕХ ДАННЫХ", bg_color=(0.45, 0.08, 0.08, 1),
                                         height=90, size_hint_y=None, bold=True, font_size='19sp')
        btn_global_reset.bind(on_release=lambda x: self.confirm_global_reset(pop))
        data_box.add_widget(btn_global_reset)
        content.add_widget(data_box)

        content.add_widget(Widget(size_hint_y=None, height=10))
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        content.add_widget(Widget(size_hint_y=None, height=350))
        scroll.add_widget(content)
        pop.open()

    def show_operations_history_stub(self, *args):
        self._stub_popup("ИСТОРИЯ ОПЕРАЦИЙ", "Раздел в разработке. Функционал добавим позже.")

    def _stub_popup(self, title, msg):
        content = BoxLayout(orientation='vertical', spacing=20, padding=20)
        pop = AppPopup(title=title, content=content, size_hint=(0.85, 0.45))
        lbl = Label(text=msg, halign='center', valign='middle', font_size='18sp')
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        content.add_widget(lbl)
        btn = CancelButton(text="ЗАКРЫТЬ", bg_color=(0.6, 0.2, 0.2, 1), font_size='20sp', bold=True, size_hint=(1, None), height=80)
        btn.bind(on_release=lambda x: pop.dismiss())
        content.add_widget(btn)
        pop.open()

    def _reopen_history(self, client):
        app = App.get_running_app()
        pos = [i for i, x in enumerate(app.clients) if x is client] if app else []
        if len(pos) == 1:
            self.show_history_popup(pos[0])

    def show_history_popup(self, idx):
        app = App.get_running_app()
        if not app:
            return
        client = app.clients[idx]
        history = client.get('history') or []

        popup_content = BoxLayout(orientation='vertical', spacing=_sp(9), padding=[12, 12, 12, 12])

        # ── ШАПКА: слева имя + «ДОЛГ», справа сумма общего долга ──
        header_card = BoxLayout(orientation='horizontal', size_hint_y=None, height=196, padding=[26, 16, 26, 16], spacing=10)
        _hacc = (0.2, 0.75, 0.84)
        def _draw_header_card(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(_hacc[0], _hacc[1], _hacc[2], 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(24, 24)] * 4)
                Color(0.07, 0.086, 0.133, 1)
                RoundedRectangle(pos=(w.x + 3, w.y + 3), size=(w.width - 6, w.height - 6), radius=[(21, 21)] * 4)
        header_card.bind(pos=_draw_header_card, size=_draw_header_card)
        left_box = BoxLayout(orientation='vertical', size_hint_x=0.42, spacing=22)
        left_box.add_widget(Widget())  # центрируем пару имя+ДОЛГ по вертикали
        lbl_name = Label(
            text=f"[b]{client.get('name', '').upper()}[/b]",
            markup=True, font_size='26sp', color=(1, 1, 1, 1),
            halign='left', valign='middle', size_hint_y=None, height=60
        )
        lbl_name.bind(width=lambda s, v: setattr(s, 'text_size', (v, None)))
        self._fit_font(lbl_name, max_sp=26, min_sp=13)
        _dolg_caption = "МОЙ ДОЛГ" if client.get('is_creditor') else "ДОЛГ"
        lbl_dolg_cap = Label(
            text=f"[b]{_dolg_caption}[/b]", markup=True, font_size='15sp',
            color=(0.55, 0.6, 0.68, 1), halign='left', valign='middle',
            size_hint_y=None, height=30
        )
        lbl_dolg_cap.bind(width=lambda s, v: setattr(s, 'text_size', (v, None)))
        lbl_net_note = Label(text="", markup=True, font_size='13sp', color=(0.6, 0.61, 0.66, 1),
                             halign='left', valign='middle', size_hint_y=None, height=0)
        lbl_net_note.bind(width=lambda s, v: setattr(s, 'text_size', (v, None)))
        left_box.add_widget(lbl_name)
        left_box.add_widget(lbl_dolg_cap)
        left_box.add_widget(lbl_net_note)
        left_box.add_widget(Widget())
        lbl_total = Label(
            text="[b][color=#FFD54F]0 \u20bd[/color][/b]",
            markup=True, font_size='34sp', halign='right', valign='middle', size_hint_x=0.58
        )
        lbl_total.bind(size=lambda s, v: setattr(s, 'text_size', v))
        self._fit_font(lbl_total, max_sp=36, min_sp=20)
        # дата в шапке не показывается; переменная оставлена для refresh
        lbl_viewdate = BgLabel(text="", markup=True, size_hint_y=None, height=0, radius=11)
        lbl_viewdate.bg_color = [0.11, 0.13, 0.18, 1]
        header_card.add_widget(left_box)
        header_card.add_widget(lbl_total)
        popup_content.add_widget(header_card)

        # исполнителю — общие суммы: был должен / отдал / осталось / напечатали / стало
        sum_box = BoxLayout(orientation='vertical', size_hint_y=None, height=0)
        sum_box.bind(minimum_height=sum_box.setter('height'))
        _totals = client.get('is_creditor') or is_ordinary_client(app, client)   # 4.55: и у клиентов
        _partner = self._partner_card(client) if _totals else None
        _tight = _totals and not client.get('is_creditor')   # у клиента больше кнопок: место — списку заказов
        if _tight:
            header_card.height = 124
            header_card.padding = [26, 8, 26, 8]
        if _totals:
            popup_content.add_widget(sum_box)

        # ── ПАНЕЛЬ ФИЛЬТРА: дата | сумма/метры за день | ранее ──
        top_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=110, spacing=10)
        current_date_str = datetime.now().strftime("%d.%m.%y")
        filter_btn = CalendarButton(date_str=current_date_str, size_hint_x=0.3)

        mid_box = BoxLayout(orientation='vertical', size_hint_x=0.38, spacing=2, padding=[0, 8, 0, 8])
        def _draw_mid_bg(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.11, 0.13, 0.18, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(14, 14)] * 4)
        mid_box.bind(pos=_draw_mid_bg, size=_draw_mid_bg)
        title_lbl = Label(text="", markup=True, font_size='20sp', bold=True,
                          halign='center', valign='middle', size_hint_y=0.55)
        title_lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        meters_lbl = Label(text="", markup=True, font_size='15sp',
                           halign='center', valign='middle',
                           color=(0.6, 0.88, 1, 1), size_hint_y=0.45)
        meters_lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        mid_box.add_widget(title_lbl)
        mid_box.add_widget(meters_lbl)

        btn_earlier = RoundedButton(text="РАНЕЕ", bg_color=(0.22, 0.28, 0.4, 1),
                                    size_hint_x=0.32, font_size='19sp', bold=True, radius=18)
        top_bar.add_widget(filter_btn)
        top_bar.add_widget(mid_box)
        top_bar.add_widget(btn_earlier)
        # дата / сумма за день / РАНЕЕ — свой блок в тонкой рамке; сверху запас под кольца календаря
        date_block = BoxLayout(orientation='vertical', size_hint_y=None, height=110 + 24 + 12, padding=[12, 24, 12, 12])

        def _draw_date_block(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(*GR_BORDER)
                Line(rounded_rectangle=(w.x + 1, w.y + 1, w.width - 2, w.height - 2, 18), width=1.3)
        date_block.bind(pos=_draw_date_block, size=_draw_date_block)
        date_block.add_widget(top_bar)
        popup_content.add_widget(date_block)

        scroll = ScrollView(bar_width=5, bar_color=(0.4, 0.45, 0.55, 0.5), bar_inactive_color=(0.4, 0.45, 0.55, 0.15))
        list_layout = GridLayout(cols=1, spacing=10, size_hint_y=None, padding=[2, 12, 2, 0])
        list_layout.bind(minimum_height=list_layout.setter('height'))
        scroll.add_widget(list_layout)
        list_frame = BoxLayout(orientation='vertical', padding=[10, 10, 10, 10], spacing=8)
        def _draw_list_frame(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.9, 0.72, 0.2, 0.95)   # золотая рамка для красоты
                Line(rounded_rectangle=(w.x + 2, w.y + 2, w.width - 4, w.height - 4, 20), width=2.6)
        list_frame.bind(pos=_draw_list_frame, size=_draw_list_frame)
        list_frame.add_widget(scroll)
        # комментарий к заказу дня — отдельным полем под заказами, всегда на виду
        note_box = BoxLayout(orientation='vertical', size_hint_y=None, height=0)
        popup_content.add_widget(note_box)
        free_space = Widget()                         # свободное место — между комментарием и кнопками
        popup_content.add_widget(free_space)

        # рамка заказов — ровно по числу заказов; заказов за день нет — рамки нет; много — прокрутка внутри
        list_frame.size_hint_y = None
        list_frame.height = 0

        # заказы не помещаются — внизу рамки кнопка «РАЗВЕРНУТЬ»: всё остальное прячется, список на весь экран
        list_open = [False]
        all_blocks = []                                # все блоки окна по порядку (запоминаются один раз)
        btn_expand = RoundedButton(text="", bg_color=GR_ACCENT, bold=True, font_size='14sp', radius=GR_RADIUS,
                                   size_hint_y=None, height=_sp(32))

        def _toggle_list(value=None):
            list_open[0] = (not list_open[0]) if value is None else value
            scroll.scroll_y = 1
            _fit_later()
        btn_expand.bind(on_release=lambda x: _toggle_list())

        def _fit_list(*a):
            if not all_blocks:
                for w in reversed(popup_content.children):
                    if w is note_box:
                        all_blocks.append(list_frame)
                    all_blocks.append(w)
            has = bool(list_layout.children)
            if not has:
                list_open[0] = False
            stay = (header_card, date_block, list_frame, free_space, all_blocks[-1])   # последний — НАЗАД / ЗАКРЫТЬ
            want = [w for w in all_blocks if (w is not list_frame or has) and (not list_open[0] or w in stay)]
            if popup_content.children[::-1] != want:
                popup_content.clear_widgets()
                for w in want:
                    popup_content.add_widget(w)
            if not has:
                return
            others = sum(w.height for w in want if w not in (list_frame, free_space))
            room = popup_content.height - others - popup_content.spacing * (len(want) - 1) - 24
            need = list_layout.minimum_height + 24
            show_btn = list_open[0] or need > room + 1
            if show_btn:
                need += btn_expand.height + list_frame.spacing
                btn_expand.text = "СВЕРНУТЬ" if list_open[0] else f"РАЗВЕРНУТЬ ВСЕ ({sum(len(r.children) > 1 for r in list_layout.children)})"
            if show_btn != bool(btn_expand.parent):
                if show_btn:
                    list_frame.add_widget(btn_expand)
                else:
                    list_frame.remove_widget(btn_expand)
            list_frame.height = max(_sp(60), min(need, room))
        _fit_later = Clock.create_trigger(_fit_list, -1)
        list_layout.bind(minimum_height=_fit_later, children=_fit_later)
        popup_content.bind(height=_fit_later, minimum_height=_fit_later)
        note_box.bind(height=_fit_later)

        if not _tight:
            popup_content.add_widget(Widget(size_hint_y=None, height=10))

        btn_all_orders = RoundedButton(
            text="ВСЕ ЗАКАЗЫ /\nКОПИРОВАТЬ", bg_color=(0.13, 0.38, 0.7, 1),
            size_hint=(1, 1), font_size='15sp', bold=True, radius=22
        )
        def _hist_back_cb():
            if getattr(pop, 'is_dismissing_flag', False): return
            if list_open[0]:                           # развёрнутый список — сначала свернуть
                _toggle_list(False)
                return
            if current_viewed_date[0] == current_date_str:
                pop.is_dismissing_flag = True
                pop.dismiss()
            else:
                open_date_filter_menu(None, go_to_days_of=current_viewed_date[0])

        btn_clear_hist = RoundedButton(
            text="ОЧИСТИТЬ\nИСТОРИЮ", bg_color=(0.42, 0.2, 0.62, 1),
            size_hint=(1, 1), font_size='15sp', bold=True, radius=22
        )

        def confirm_clear_history(instance):
            c_name = client.get('name', '').upper()
            p_conf = AppPopup(
                title="ВНИМАНИЕ",
                content=BoxLayout(orientation='vertical', spacing=20, padding=20),
                size_hint=(0.85, 0.5)
            )
            btn_yes = RoundedButton(
                text="ДА, УДАЛИТЬ ВСЁ", bg_color=(0.8, 0.2, 0.2, 1),
                height=100, size_hint_y=None, bold=True
            )

            def on_yes(x):
                if getattr(p_conf, 'is_dismissing_flag', False): return
                p_conf.is_dismissing_flag = True
                ok, message = clear_history(app, client)
                if not ok:
                    p_conf.is_dismissing_flag = False
                    self._stub_popup('ИСТОРИЯ', message)
                    return
                refresh_history_view(current_viewed_date[0])
                p_conf.dismiss()

            btn_yes.bind(on_release=on_yes)
            p_conf.content.add_widget(
                Label(
                    text=f"Удалить всю историю\nклиента {c_name}?\nЭто необратимо.",
                    halign='center', valign='middle', font_size='18sp'
                )
            )
            p_conf.content.add_widget(btn_yes)
            p_conf.content.add_widget(self.get_bottom_buttons(p_conf, cancel_text="ОТМЕНА"))
            p_conf.open()

        btn_clear_hist.bind(on_release=confirm_clear_history)

        btn_add_pos = None
        if not client.get('is_creditor'):
            btn_add_pos = RoundedButton(text="+ ПОЗИЦИЯ", bg_color=(0.2, 0.6, 0.4, 1),
                                        size_hint_x=0.45, font_size='15sp', bold=True, radius=20)
            btn_add_pos.bind(on_release=lambda x: add_to_day(current_viewed_date[0]))
            btn_add_taxi = RoundedButton(text="+ ТАКСИ", bg_color=(0.85, 0.65, 0.1, 1),
                                         size_hint_x=0.31, font_size='15sp', bold=True, radius=20)
            btn_add_taxi.bind(on_release=lambda x: self.show_quick_extra(
                client, current_viewed_date[0], 'taxi', lambda: refresh_history_view(current_viewed_date[0])))
            btn_add_dop = RoundedButton(text="+ ДОП", bg_color=(0.55, 0.35, 0.7, 1),
                                        size_hint_x=0.24, font_size='15sp', bold=True, radius=20)
            btn_add_dop.bind(on_release=lambda x: self.show_quick_extra(
                client, current_viewed_date[0], 'dop', lambda: refresh_history_view(current_viewed_date[0])))
            add_row = BoxLayout(orientation='horizontal', size_hint_x=0.875, spacing=8)
            add_row.add_widget(btn_add_pos); add_row.add_widget(btn_add_taxi); add_row.add_widget(btn_add_dop)
            add_wrap = BoxLayout(orientation='horizontal', size_hint_y=None, height=84)
            add_wrap.add_widget(Widget(size_hint_x=0.0625))
            add_wrap.add_widget(add_row)
            add_wrap.add_widget(Widget(size_hint_x=0.0625))
            popup_content.add_widget(add_wrap)

        btn_moves = RoundedButton(text="ОПЛАТЫ\nПРАВКИ", bg_color=(0.12, 0.45, 0.42, 1),
                                  size_hint=(1, 1), font_size='14sp', bold=True, radius=22)
        if client.get('is_creditor'):            # исполнителю — взаиморасчёт по заказам с последней оплаты
            btn_moves.text = "ИСТОРИЯ\nРАСЧЁТОВ"
            btn_moves.bind(on_release=lambda x: self.show_settlement(client))
        else:
            btn_moves.bind(on_release=lambda x: self.show_debt_moves(client))
        btn_all_orders.font_size = '14sp'
        btn_all_orders.text = "ВСЕ\nЗАКАЗЫ"
        btn_clear_hist.font_size = '12sp'
        actions_row = BoxLayout(orientation='horizontal', size_hint_x=0.875, spacing=10)
        actions_row.add_widget(btn_all_orders)
        actions_row.add_widget(btn_moves)
        actions_row.add_widget(btn_clear_hist)
        actions_wrap = BoxLayout(orientation='horizontal', size_hint_y=None, height=133)
        actions_wrap.add_widget(Widget(size_hint_x=0.0625))
        actions_wrap.add_widget(actions_row)
        actions_wrap.add_widget(Widget(size_hint_x=0.0625))
        popup_content.add_widget(actions_wrap)
        if not _tight:
            popup_content.add_widget(Widget(size_hint_y=None, height=8))

        pop = TopMenuPopup(title="ИСТОРИЯ ЗАКАЗОВ", content=popup_content, size_hint=(0.95, 0.9))
        pop.title_size = '20sp'
        pop.background_color = (0.043, 0.055, 0.08, 1)

        months_names = {"01": "Январь", "02": "Февраль", "03": "Март", "04": "Апрель",
                        "05": "Май", "06": "Июнь", "07": "Июль", "08": "Август",
                        "09": "Сентябрь", "10": "Октябрь", "11": "Ноябрь", "12": "Декабрь"}

        current_viewed_date = [current_date_str]

        def refresh_history_view(date_str):
            if current_viewed_date[0] != date_str:     # другой день — снова обычный вид
                list_open[0] = False
            current_viewed_date[0] = date_str
            if btn_add_pos is not None:
                btn_add_pos.text = "+ ПОЗИЦИЯ"
            list_layout.clear_widgets()
            filter_btn.set_date(date_str)
            filtered_items = []
            for i, item in enumerate(history):
                if not item:
                    continue
                raw_date = (item.get('date') or '').split(' ')[0]
                if raw_date == date_str:
                    filtered_items.append((i, item))
            day_total = sum(safe_float(item.get('sum', '0')) for _, item in filtered_items)
            grand_total = safe_float(client.get('debt', '0'))
            lbl_total.text = f"[b][color=#FFD54F]{rub(grand_total)} \u20bd[/color][/b]"
            if _totals:
                sum_box.clear_widgets()
                _panel = self._settlement_panel(
                    client, on_open=lambda: self.show_settlement(client),
                    on_partner=(lambda: self.safe_transition(pop, self._reopen_history, _partner)) if _partner else None)
                _tap = ClickBox(orientation='vertical', size_hint_y=None, height=_panel.height)
                _panel.bind(height=_tap.setter('height'))
                _tap.add_widget(_panel)
                _tap.bind(on_release=lambda x: self.show_settlement(client))
                sum_box.add_widget(_tap)
            _today = datetime.now().strftime("%d.%m.%y")
            _net_days = netting_by_day(app, client.get('cid'))
            _net_today = _net_days.get(_today)
            if _net_today and not _tight:              # у клиента взаимозачёт уже виден в общих суммах
                lbl_net_note.text = f"зачтено: {rub(_net_today)} \u20bd"
                lbl_net_note.height = 30
                left_box.spacing = 8
                left_box.size_hint_x, lbl_total.size_hint_x = 0.64, 0.36
            else:
                lbl_net_note.text = ""
                lbl_net_note.height = 0
                left_box.spacing = 4 if _tight else 22
                left_box.size_hint_x, lbl_total.size_hint_x = 0.42, 0.58
            _net_day = _net_days.get(date_str)
            _dp = date_str.split('.')
            if len(_dp) == 3:
                _mname = months_names.get(_dp[1], _dp[1])
                _readable = f"{int(_dp[0])} {_mname} 20{_dp[2]}"
            else:
                _readable = date_str
            if date_str == _today:
                lbl_viewdate.text = f"[b][color=#5FD3FF]СЕГОДНЯ · {_readable}[/color][/b]"
            else:
                lbl_viewdate.text = f"[b][color=#FFB84D]{_readable}[/color][/b]"
            day_meters = 0.0
            for _, item in filtered_items:
                p = safe_float(item.get('price', 0))
                s = safe_float(item.get('sum', 0))
                if p > 0:
                    day_meters += s / p
            title_lbl.text = f"[color=#00FF00][b]{rub(day_total)} \u20bd[/b][/color]"
            meters_lbl.text = f"[color=#88CCFF]{format_num_simple(round(day_meters, 2))} м²[/color]" if day_meters > 0 else ""

            if _net_day:
                _nrow = BoxLayout(size_hint_y=None, height=64, padding=[12, 4, 8, 4])
                def _draw_net_bg(w, *a):
                    w.canvas.before.clear()
                    with w.canvas.before:
                        Color(0.07, 0.2, 0.2, 1)
                        RoundedRectangle(pos=w.pos, size=w.size, radius=[(12, 12)] * 4)
                _nrow.bind(pos=_draw_net_bg, size=_draw_net_bg)
                _nlbl = Label(text=f"[b][color=#5FE0C8]Взаимозачёт: {rub(_net_day)} \u20bd[/color][/b]  "
                                   f"[color=#9AA4B4][size=12sp]погашено встречным долгом[/size][/color]",
                              markup=True, font_size='14sp', halign='left', valign='middle')
                _nlbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], None)))
                _nlbl.bind(texture_size=lambda s, ts, r=_nrow: setattr(r, 'height', max(64, ts[1] + 14)))
                _nrow.add_widget(_nlbl)
            if not filtered_items and _net_day:
                list_layout.add_widget(_nrow)
            elif not filtered_items:
                pass                                   # пустое поле не показываем: дата и 0 ₽ видны выше
            else:
                row_counter = 1
                for orig_idx, item in filtered_items:
                    if not item:
                        continue
                    raw_desc = str(item.get('desc') or "")
                    sum_val = str(item.get('sum') or "0")
                    price_val = item.get('price', None)
                    badge_val = item.get('badge', None)
                    if badge_val is None:
                        b_match = re.search(r'\[(.*?)\]', raw_desc)
                        if b_match:
                            badge_val = f"[{b_match.group(1)}]"
                            raw_desc = re.sub(r'\s*\[.*?\]', '', raw_desc)
                        else:
                            badge_val = ""
                    raw_desc = raw_desc.replace("Заказ:", "").strip()
                    if price_val is None:
                        nums = re.findall(r'\b\d+(?:\.\d+)?\b', raw_desc)
                        if len(nums) >= 2:
                            try:
                                l, w = safe_float(nums[0]), safe_float(nums[1])
                                c = safe_float(nums[2]) if len(nums) >= 3 else 1.0
                                area = l * w * c
                                if area > 0: price_val = safe_float(sum_val) / area
                            except: pass
                    item_meters = 0.0
                    pv = safe_float(price_val) if price_val else 0
                    if pv > 0:
                        item_meters = safe_float(sum_val) / pv
                    qty_match = re.search(r'\s+x\s*(\d+(?:\.\d+)?)(шт)?', raw_desc)
                    if qty_match:
                        qty_str = f"x{qty_match.group(1)}шт"
                        raw_desc = raw_desc.replace(qty_match.group(0), "")
                        p_str = f" [color=#FF4444]{format_num_simple(price_val)}[/color] {qty_str}" if price_val else f" {qty_str}"
                    else:
                        p_str = f" [color=#FF4444]{format_num_simple(price_val)}[/color]" if price_val else ""
                    b_str = f"  [size=11sp][color=#8A8A8A]{badge_val}[/size]" if badge_val else ""
                    m_str = f"  [color=#88CCFF][size=12sp]{format_num_simple(round(item_meters,2))}м²[/size][/color]" if item_meters > 0 else ""
                    desc_text = f"[b]{row_counter}) {raw_desc}[/b]{p_str}  [color=#00FF00]= {sum_val}[/color]{m_str}{b_str}"
                    # чистая ≈ : заказ − исполнителю − материал с обрезками (для понимания рентабельности)
                    try:
                        _net = safe_float(item.get('sum')) - safe_float(item.get('print_cost')) - app.order_material_cost(item)
                        if False and not client.get('is_creditor') and not item.get('source_oid'):   # убрано 25.11
                            desc_text += (f"  [size=12sp][color=#FFD54F]чист. ≈ {'-' if _net < 0 else ''}"
                                          f"{rub(abs(_net))}[/color][/size]")
                    except Exception:
                        pass
                    row_counter += 1
                    row = BoxLayout(size_hint_y=None, height=64, spacing=10, padding=[12, 4, 8, 4])
                    def _draw_row_bg(w, *a):
                        w.canvas.before.clear()
                        with w.canvas.before:
                            Color(0.1, 0.12, 0.16, 1)
                            RoundedRectangle(pos=w.pos, size=w.size, radius=[(12, 12)] * 4)
                    row.bind(pos=_draw_row_bg, size=_draw_row_bg)
                    lbl = Label(text=desc_text, markup=True, font_size='13sp', halign='left', valign='middle')
                    lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], None)))
                    # высота строки — по тексту: при переносе строка растёт, а не наезжает на соседнюю
                    lbl.bind(texture_size=lambda s, ts, r=row: setattr(r, 'height', max(64, ts[1] + 14)))
                    del_btn = RoundedButton(text="X", bg_color=(0.8, 0.2, 0.2, 1), size_hint_x=None, width=54, radius=12)
                    del_btn.bind(on_release=lambda x, order=item, day=date_str: delete_item_callback(order, day))
                    # карандаш — исправить позицию (размеры, штуки, цену) без удаления
                    ed_btn = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, None), width=54, height=54, radius=12)
                    ed_btn.bind(on_release=lambda x, order=item: self.safe_transition(
                        pop, self.show_order_item_edit, client, order,
                        back_cb=lambda *a_: self._reopen_history(client)))
                    ed_hold = AnchorLayout(size_hint_x=None, width=54, anchor_y='center')
                    ed_hold.add_widget(ed_btn)
                    row.add_widget(lbl)
                    row.add_widget(ed_hold)
                    row.add_widget(del_btn)
                    list_layout.add_widget(row)

            if filtered_items and _net_day:
                list_layout.add_widget(_nrow)

            # комментарий к заказу этого дня — своё поле под заказами
            note_box.clear_widgets()
            _note = str((client.get('notes') or {}).get(date_str) or '').strip()
            if _note:
                _nt = f"[color=#FFD54F][b]Комментарий:[/b][/color] [color=#FFFFFF]{escape_markup(_note)}[/color]"
                note_row = TapTextRow(text=_nt, font_size='15sp', min_h=76,
                                      fill=(0.24, 0.2, 0.06, 1), edge=(1, 0.84, 0.31, 1))
            else:
                note_row = TapTextRow(text="[color=#FFD54F][b]+ комментарий к заказу[/b][/color]", font_size='15sp',
                                      min_h=76, fill=(0.16, 0.14, 0.06, 1), edge=(1, 0.84, 0.31, 0.7))
                note_row.halign = 'center'
            note_row.bind(on_release=lambda x, d=date_str: self.show_day_note_editor(
                client, d, lambda: refresh_history_view(d)))
            note_row.bind(height=lambda w, h: setattr(note_box, 'height', h))
            note_box.add_widget(note_row)
            note_box.height = note_row.height

        def delete_item_callback(item, date_str):
            ok, message = reverse_order(app, client, item)
            if not ok:
                self._stub_popup("УДАЛЕНИЕ ЗАКАЗА", message)
                return
            self.refresh_list()
            refresh_history_view(date_str)

        def add_to_day(day_str):
            # Дописать забытую позицию в заказ прошлого дня: обычный расчёт, но с этой датой
            targets = [i for i, c in enumerate(app.clients) if c is client]
            if len(targets) != 1:
                return
            self._order_date_override = day_str
            for p_ in list(_open_lists):
                try:
                    p_.dismiss()
                except Exception:
                    pass
            _open_lists.clear()
            pop.is_dismissing_flag = True
            pop.dismiss()
            Clock.schedule_once(lambda dt: self.show_client_choice_menu(targets[0]), 0.2)

        _open_lists = []

        def show_all_orders_popup():
            all_content = BoxLayout(orientation='vertical', spacing=10, padding=[12, 12, 12, 12])
            all_pop = TopMenuPopup(
                title=f"ВСЕ ЗАКАЗЫ: {client.get('name', '').upper()}",
                content=all_content, size_hint=(0.97, 0.95)
            )
            _open_lists.append(all_pop)

            grand_total = safe_float(client.get('debt', '0'))

            lbl_g = Label(
                text=f"[b][color=#FFD700]ИТОГО ДОЛГ: {rub(grand_total)} р[/color][/b]",
                markup=True, font_size='22sp', halign='center', valign='middle',
                size_hint_y=None, height=55
            )
            lbl_g.bind(size=lambda s, v: setattr(s, 'text_size', v))
            all_content.add_widget(lbl_g)

            date_groups = defaultdict(list)
            for h_item in history:
                if not h_item:
                    continue
                d_str = (h_item.get('date') or '').split(' ')[0]
                date_groups[d_str].append(h_item)

            def date_sort_key(d):
                try:
                    parts = d.split('.')
                    return (int(parts[2]), int(parts[1]), int(parts[0]))
                except:
                    return (0, 0, 0)

            sorted_dates = sorted(date_groups.keys(), key=date_sort_key, reverse=True)

            copy_lines = [
                f"📋 {client.get('name', '').upper()}",
                f"💰 ДОЛГ: {rub(grand_total)} р",
                "━━━━━━━━━━━━━━━━"
            ]

            all_scroll = ScrollView()
            all_list = GridLayout(cols=1, spacing=4, size_hint_y=None, padding=[0, 5, 0, 10])
            all_list.bind(minimum_height=all_list.setter('height'))
            all_scroll.add_widget(all_list)
            all_content.add_widget(all_scroll)

            if not sorted_dates:
                all_list.add_widget(Label(
                    text="История пуста", font_size='18sp', color=(0.6, 0.6, 0.6, 1),
                    size_hint_y=None, height=100, halign='center'
                ))
            else:
                for d_str in sorted_dates:
                    items_for_day = date_groups[d_str]
                    day_total = sum(safe_float(it.get('sum', 0)) for it in items_for_day)

                    hdr_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=66, spacing=8, padding=[0, 6, 0, 6])
                    hdr = Label(
                        text=f"[b][color=#AABBFF]  {d_str}[/color]   [color=#00FF88]+ {rub(day_total)} р[/color][/b]",
                        markup=True, font_size='17sp', halign='left', valign='middle'
                    )
                    hdr.bind(size=lambda s, v: setattr(s, 'text_size', v))
                    hdr_row.add_widget(hdr)
                    if not client.get('is_creditor'):
                        btn_add_day = RoundedButton(
                            text="+ ДОБАВИТЬ", bg_color=(0.2, 0.6, 0.4, 1),
                            size_hint_x=None, width=300, font_size='13sp', bold=True, radius=12
                        )
                        btn_add_day.bind(on_release=lambda x, d=d_str: add_to_day(d))
                        hdr_row.add_widget(btn_add_day)
                    all_list.add_widget(hdr_row)
                    copy_lines.append(f"\n📅 {d_str}  —  {rub(day_total)} р")
                    _dnote = str((client.get('notes') or {}).get(d_str) or '').strip()

                    counter = 1
                    for item in items_for_day:
                        raw_desc = str(item.get('desc') or "")
                        sum_val = str(item.get('sum') or "0")
                        price_val = item.get('price', None)
                        badge_val = item.get('badge', '')
                        raw_desc = raw_desc.replace("Заказ:", "").strip()
                        if not badge_val:
                            b_match = re.search(r'\[(.*?)\]', raw_desc)
                            if b_match:
                                badge_val = f"[{b_match.group(1)}]"
                                raw_desc = re.sub(r'\s*\[.*?\]', '', raw_desc)

                        p_str = f" [color=#FF6666]{format_num_simple(price_val)}р/м2[/color]" if price_val else ""
                        b_str = f"  [size=11sp][color=#888888]{badge_val}[/color][/size]" if badge_val else ""

                        row_lbl = Label(
                            text=f"  [b]{counter})[/b] {raw_desc}{p_str}  [color=#00FF00]= {sum_val} р[/color]{b_str}",
                            markup=True, font_size='13sp', halign='left', valign='middle',
                            size_hint_y=None, height=44
                        )
                        row_lbl.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], None)))
                        row_lbl.bind(texture_size=lambda s, ts: setattr(s, 'height', max(44, ts[1] + 8)))
                        all_list.add_widget(row_lbl)

                        _sz = raw_desc.replace('x', '×')
                        _bd = f"  {badge_val.strip('[]')}" if badge_val else ""
                        if price_val:
                            copy_lines.append(f"{counter}) {_sz}{_bd}")
                            copy_lines.append(f"     {format_num_simple(price_val)} р/м² = {sum_val} р")
                        else:
                            copy_lines.append(f"{counter}) {_sz} = {sum_val} р")
                        counter += 1
                    if _dnote:
                        n_lbl = Label(text=f"[color=#FFD54F]Комментарий:[/color] {escape_markup(_dnote)}", markup=True,
                                      font_size='15sp', halign='left', valign='middle', size_hint_y=None, height=44)
                        n_lbl.bind(width=lambda s_, v: setattr(s_, 'text_size', (v - 30, None)),
                                   texture_size=lambda s_, ts: setattr(s_, 'height', max(44, ts[1] + 8)))
                        all_list.add_widget(n_lbl)
                        copy_lines.append(f"💬 {_dnote}")

            copy_lines.append("\n━━━━━━━━━━━━━━━━")
            copy_lines.append(f"💰 ИТОГО ДОЛГ: {rub(grand_total)} р")
            copy_text = "\n".join(copy_lines)

            btn_copy = RoundedButton(
                text="СКОПИРОВАТЬ ВСЁ", bg_color=(0.2, 0.55, 0.85, 1),
                size_hint_y=None, height=75, font_size='18sp', bold=True
            )

            def do_copy(instance):
                from kivy.core.clipboard import Clipboard
                Clipboard.copy(copy_text)
                instance.text = "СКОПИРОВАНО!"
                instance.bg_color = [0.1, 0.7, 0.1, 1]
                Clock.schedule_once(
                    lambda dt: (
                        setattr(instance, 'text', 'СКОПИРОВАТЬ ВСЁ'),
                        setattr(instance, 'bg_color', [0.2, 0.55, 0.85, 1])
                    ), 2.0
                )

            btn_copy.bind(on_release=do_copy)
            all_content.add_widget(btn_copy)
            all_content.add_widget(self.get_bottom_buttons(all_pop, cancel_text="ЗАКРЫТЬ"))
            all_pop.open()

        def open_date_filter_menu(instance, go_to_days_of=None):
            available_dates = defaultdict(set)
            for h_item in history:
                if not h_item:
                    continue
                d_str = (h_item.get('date') or '').split(' ')[0]
                if d_str.count('.') == 2:
                    d, m, y = d_str.split('.')
                    available_dates[f"{m}.{y}"].add(d)
            if go_to_days_of and go_to_days_of.count('.') == 2:
                parts = go_to_days_of.split('.')
                month_year = f"{parts[1]}.{parts[2]}"
                if month_year in available_dates:
                    open_day_filter_menu(month_year, available_dates)
                    return

            monthly_totals = defaultdict(float)
            for h_item in history:
                if not h_item:
                    continue
                d_str = (h_item.get('date') or '').split(' ')[0]
                if d_str.count('.') == 2:
                    d, m, y = d_str.split('.')
                    monthly_totals[f"{m}.{y}"] += safe_float(h_item.get('sum', 0))

            m_content = BoxLayout(orientation='vertical', spacing=10, padding=15)
            m_scroll = ScrollView()
            m_grid = GridLayout(cols=1, spacing=10, size_hint_y=None)
            m_grid.bind(minimum_height=m_grid.setter('height'))
            m_scroll.add_widget(m_grid)
            m_pop = AppPopup(title="ВЫБОР МЕСЯЦА", content=m_content, size_hint=(0.85, 0.7))

            def on_today(x):
                if getattr(m_pop, 'is_dismissing_flag', False): return
                m_pop.is_dismissing_flag = True
                refresh_history_view(datetime.now().strftime("%d.%m.%y"))
                m_pop.dismiss()

            btn_today = RoundedButton(text="СЕГОДНЯ", bg_color=(0.2, 0.6, 0.4, 1), height=90, size_hint_y=None, bold=True)
            btn_today.bind(on_release=on_today)
            m_grid.add_widget(btn_today)
            sorted_months = sorted(available_dates.keys(), key=lambda my: (int(my.split('.')[1]), int(my.split('.')[0])), reverse=True)
            for my in sorted_months:
                m_code, y_code = my.split('.')
                m_name = months_names.get(m_code, m_code)
                m_total = monthly_totals.get(my, 0)
                btn_m = RoundedButton(
                    text=f"[b]{m_name.upper()}[/b]    [color=#FFD700]{rub(m_total)} р[/color]",
                    markup=True, font_size='19sp',
                    bg_color=(0.15, 0.45, 0.75, 1), height=100, size_hint_y=None, bold=True
                )
                btn_m.bind(on_release=lambda x, month_year=my: self.safe_transition(m_pop, open_day_filter_menu, month_year, available_dates))
                m_grid.add_widget(btn_m)
            m_content.add_widget(m_scroll)
            m_content.add_widget(self.get_bottom_buttons(m_pop, cancel_text="ЗАКРЫТЬ"))
            m_pop.open()

        def open_day_filter_menu(month_year, available_dates):
            m_code, y_code = month_year.split('.')
            m_name = months_names.get(m_code, m_code)
            d_content = BoxLayout(orientation='vertical', spacing=10, padding=15)
            d_scroll = ScrollView()
            d_grid = GridLayout(cols=2, spacing=10, size_hint_y=None)
            d_grid.bind(minimum_height=d_grid.setter('height'))
            d_scroll.add_widget(d_grid)
            d_pop = AppPopup(title=f"ЧИСЛА: {m_name.upper()} 20{y_code}", content=d_content, size_hint=(0.85, 0.7))

            daily_totals = defaultdict(float)
            for h_item in history:
                if not h_item:
                    continue
                d_str = (h_item.get('date') or '').split(' ')[0]
                if d_str.count('.') == 2:
                    d_part, m_part, y_part = d_str.split('.')
                    if f"{m_part}.{y_part}" == month_year:
                        daily_totals[d_part] += safe_float(h_item.get('sum', 0))

            sorted_days = sorted(list(available_dates[month_year]), key=lambda d: int(d) if d.isdigit() else 0)
            for day in sorted_days:
                full_date_str = f"{day}.{month_year}"
                day_total = daily_totals.get(day, 0)
                btn_d = RoundedButton(
                    text=f"[b][size=24sp]{int(day)}[/size][/b]   [size=13sp][color=#FFD700]{rub(day_total)} р[/color][/size]",
                    markup=True,
                    bg_color=(0.7, 0.4, 0.1, 1), height=80, size_hint_y=None
                )

                def on_day_select(x, ds=full_date_str):
                    if getattr(d_pop, 'is_dismissing_flag', False): return
                    d_pop.is_dismissing_flag = True
                    refresh_history_view(ds)
                    d_pop.dismiss()

                btn_d.bind(on_release=on_day_select)
                d_grid.add_widget(btn_d)
            d_content.add_widget(d_scroll)
            d_content.add_widget(self.get_bottom_buttons(d_pop, prev_cb=lambda: open_date_filter_menu(None), cancel_text="ЗАКРЫТЬ"))
            d_pop.open()

        filter_btn.bind(on_release=open_date_filter_menu)
        btn_earlier.bind(on_release=open_date_filter_menu)
        btn_all_orders.bind(on_release=lambda x: show_all_orders_popup())
        refresh_history_view(current_date_str)

        def do_cancel(instance):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            pop.dismiss()

        popup_content.add_widget(Widget(size_hint_y=None, height=6))
        bottom_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_x=0.875)
        btn_back_bot = RoundedButton(
            text="НАЗАД", bg_color=(1, 0.45, 0, 1),
            font_size='21sp', bold=True, size_hint_x=0.45
        )
        btn_back_bot.bind(on_release=lambda x: _hist_back_cb())
        btn_cancel = CancelButton(
            text="ЗАКРЫТЬ", bg_color=(0.6, 0.2, 0.2, 1),
            font_size='21sp', bold=True, size_hint_x=0.55
        )
        btn_cancel.bind(on_release=do_cancel)
        bottom_row.add_widget(btn_back_bot)
        bottom_row.add_widget(btn_cancel)
        bottom_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=137)
        bottom_box.add_widget(Widget(size_hint_x=0.0625))
        bottom_box.add_widget(bottom_row)
        bottom_box.add_widget(Widget(size_hint_x=0.0625))
        popup_content.add_widget(bottom_box)
        pop.open()

    def copy_all_debts(self, instance):
        from kivy.core.clipboard import Clipboard
        app = App.get_running_app()
        if not app:
            return
        tot_debt, my_debt, _, _ = app.get_totals()
        m_indices, o_idx, b_idx, c_idx = app.get_special_clients()
        special_indices = [i for i in (o_idx, c_idx, b_idx, app.plenka_index()) if i is not None] + m_indices
        lines = [f"{c.get('name', '').upper().strip()}: {rub(safe_float(c.get('debt', 0)))} руб"
                 for i, c in enumerate(app.clients) if i not in special_indices]
        lines.append(f"КЛИЕНТЫ ДОЛЖНЫ: {rub(tot_debt)} руб")
        lines.append(f"МОЙ ДОЛГ (ВСЕГО): {rub(my_debt)} руб")
        Clipboard.copy("\n".join(lines))
        instance.bg_color = [0.1, 0.8, 0.1, 1]
        Clock.schedule_once(lambda dt: (setattr(instance, 'text', "СКОПИРОВАТЬ"), setattr(instance, 'bg_color', [0.15, 0.55, 0.75, 1])), 1.5)

    def show_creditor_edit_popup(self, idx):
        app = App.get_running_app()
        if not app:
            return
        c = app.clients[idx]
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=15, padding=15, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        pop = TopMenuPopup(title=f"ПЕЧАТНИК: {str(c.get('name', '')).upper()}", content=scroll, size_hint=(0.95, 0.85))
        pop.background_color = GR_BG
        content.add_widget(self._gr_auto_label("Имя", font='15sp', halign='left'))
        in_n = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), text=c.get('name', ''), font_size='22sp', size_hint_y=None, height=90, multiline=False)
        content.add_widget(in_n)
        btn_box = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=90)
        btn_ok = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.6, 0.4, 1), bold=True)
        btn_del = RoundedButton(text="УДАЛИТЬ", bg_color=(0.8, 0.3, 0.3, 1), bold=True)

        def on_edit_save(instance):
            if getattr(pop, 'is_dismissing_flag', False): return
            new_name = in_n.text.strip()
            if new_name:
                snap = snapshot(app)
                c['name'] = new_name
                ok, message = commit(app, snap)
                if not ok:
                    self._stub_popup('ИСПОЛНИТЕЛЬ', message)
                    return
                self.refresh_list()
            pop.is_dismissing_flag = True
            pop.dismiss()

        def on_delete(instance):
            if getattr(pop, 'is_dismissing_flag', False): return
            if creditor_is_referenced(app, c):
                self._stub_popup('ИСПОЛНИТЕЛЬ', 'Нельзя удалить: на исполнителя ссылаются заказы клиентов. '
                                 'Иначе их нельзя будет точно отменить')
                return
            pos = [i for i, x in enumerate(app.clients) if x is c]
            if len(pos) != 1:
                self._stub_popup('ИСПОЛНИТЕЛЬ', 'Исполнитель уже удалён')
                return
            pop.is_dismissing_flag = True
            snap = snapshot(app)
            app.clients.pop(pos[0])
            ok, message = commit(app, snap, 'удаление исполнителя')
            if not ok:
                pop.is_dismissing_flag = False
                self._stub_popup('ИСПОЛНИТЕЛЬ', message)
                return
            self.refresh_list()
            pop.dismiss()

        btn_ok.bind(on_release=on_edit_save)

        def ask_delete(instance):
            if creditor_is_referenced(app, c):        # с заказами удалить нельзя — сразу объяснение
                on_delete(instance)
                return
            box = BoxLayout(orientation='vertical', spacing=20, padding=20)
            p_conf = AppPopup(title="ВНИМАНИЕ", content=box, size_hint=(0.85, 0.5))
            lb = Label(text=f"Точно удалить печатника\n{str(c.get('name', '')).upper()}?",
                       halign='center', valign='middle', font_size='18sp')
            btn_yes = RoundedButton(text="ДА, УДАЛИТЬ", bg_color=(0.8, 0.2, 0.2, 1), height=100, size_hint_y=None, bold=True)

            def on_yes(x):
                if getattr(p_conf, 'is_dismissing_flag', False): return
                p_conf.is_dismissing_flag = True
                p_conf.dismiss()
                on_delete(x)
            btn_yes.bind(on_release=on_yes)
            box.add_widget(lb)
            box.add_widget(btn_yes)
            box.add_widget(self.get_bottom_buttons(p_conf, cancel_text="ОТМЕНА"))
            p_conf.open()

        btn_del.bind(on_release=ask_delete)
        btn_box.add_widget(btn_ok)
        btn_box.add_widget(btn_del)
        content.add_widget(btn_box)

        # материал исполнителя: МОЙ (мои рулоны у него — списываются метры) / ЕГО (только деньги ему)
        content.add_widget(self._gr_auto_label("На чьём материале он печатает мои заказы?", font='15sp', halign='left'))
        mat_box = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=90)
        btn_mine = RoundedButton(text="НА МОЁМ", bold=True)
        btn_his = RoundedButton(text="НА СВОЁМ", bold=True)
        mat_hint = self._gr_auto_label("", font='14sp', halign='left')

        def _paint_mat():
            his = bool(c.get('own_material'))
            btn_his.bg_color = (0.2, 0.6, 0.4, 1) if his else (0.25, 0.28, 0.35, 1)
            btn_mine.bg_color = (0.2, 0.6, 0.4, 1) if not his else (0.25, 0.28, 0.35, 1)
            mat_hint.text = ("Сейчас: материал его. Я должен ему за заказ,\nметры с моих рулонов не списываются."
                             if his else
                             "Сейчас: материал мой. Я должен ему за печать,\nметры списываются с моих рулонов.")

        def _set_mat(his):
            if bool(c.get('own_material')) == his:
                return
            snap = snapshot(app)
            if his:
                c['own_material'] = True
            else:
                c.pop('own_material', None)
            ok, message = commit(app, snap, 'материал исполнителя: ' + ('его' if his else 'мой'))
            if not ok:
                self._stub_popup('ИСПОЛНИТЕЛЬ', message)
            _paint_mat()

        btn_mine.bind(on_release=lambda x: _set_mat(False))
        btn_his.bind(on_release=lambda x: _set_mat(True))
        _paint_mat()
        mat_box.add_widget(btn_mine)
        mat_box.add_widget(btn_his)
        content.add_widget(mat_box)
        content.add_widget(mat_hint)
        content.add_widget(Widget(size_hint_y=None, height=10))
        content.add_widget(self._gr_auto_label("Добавить другого печатника", font='15sp', halign='left'))
        in_new = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text="Имя нового: Козов", font_size='22sp', size_hint_y=None, height=90, multiline=False)
        content.add_widget(in_new)
        btn_add = RoundedButton(text="+ ДОБАВИТЬ НОВОГО", bg_color=(0.1, 0.5, 0.9, 1), height=90, size_hint_y=None, bold=True)

        def on_add_new(instance):
            if getattr(pop, 'is_dismissing_flag', False): return
            new_name = in_new.text.strip()
            if new_name:
                pop.is_dismissing_flag = True
                snap = snapshot(app)
                app.clients.append({'name': new_name, 'debt': '0', 'is_creditor': True})
                ok, message = commit(app, snap)
                if not ok:
                    pop.is_dismissing_flag = False
                    self._stub_popup('ИСПОЛНИТЕЛЬ', message)
                    return
                self.refresh_list()
                pop.dismiss()

        btn_add.bind(on_release=on_add_new)
        content.add_widget(btn_add)
        content.add_widget(Widget(size_hint_y=None, height=10))
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        content.add_widget(Widget(size_hint_y=None, height=350))
        scroll.add_widget(content)
        pop.open()

    def show_profit_correction_popup(self):
        app = App.get_running_app()
        if not app:
            return
        tot_debt, _, banner_deficit, current_profit = app.get_totals()
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title="ОБЩАЯ ПРИБЫЛЬ", content=content, size_hint=(0.94, 0.85))
        pop.background_color = GR_BG
        col = "#8FE6B0" if current_profit >= 0 else "#FF6B6B"
        sign = "" if current_profit >= 0 else "-"
        content.add_widget(self._gr_panel([
            self._gr_auto_label("за всё время", font='14sp'),
            self._gr_auto_label(f"[b][color={col}]{sign}{rub(abs(current_profit))} руб[/color][/b]", font='34sp', color=GR_TEXT),
            self._gr_auto_label("считается в момент заказа: оплата долга её не меняет. "
                                "Пока висит минус рулона — заказы сначала гасят его", font='12sp',
                                color=(0.55, 0.6, 0.66, 1))]))
        content.add_widget(self._gr_auto_label("[b]ИЗМЕНИТЬ НА[/b]", font='14sp'))
        in_profit = self._gr_input(font='24sp', hint='0', text=format_num_simple(current_profit))
        content.add_widget(in_profit)

        def save_profit(val, reset_stats=False):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            snap = snapshot(app)
            _old_taken = (getattr(app, 'profit_taken', '0'), list(getattr(app, 'profit_takes', []) or []))
            _extra = getattr(app, '_extra_data', None)
            if _extra is None:
                _extra = app._extra_data = {}
            _old_extra = dict(_extra)
            if reset_stats:   # кнопка «ОБНУЛИТЬ ПРИБЫЛЬ» — текущая, наценка и статистика тоже с нуля (как «НАЧАТЬ С НУЛЯ»)
                app.profit_taken, app.profit_takes = '0', []
                _extra['stats_removed_profit'] = round(safe_float(_extra.get('stats_removed_profit'))
                                                       + app.get_totals()[3], 2)
                _extra['stats_since'] = datetime.now().strftime('%d.%m.%y %H:%M:%S')
            app.profit_correction = str(round(val - tot_debt, 2))
            ok, message = commit(app, snap, 'правка прибыли')
            if not ok:
                _extra.clear(); _extra.update(_old_extra)
                app.profit_taken, app.profit_takes = _old_taken
                pop.is_dismissing_flag = False
                self._stub_popup('ПРИБЫЛЬ', message)
                return
            self.refresh_list(); pop.dismiss()

        row = BoxLayout(orientation='horizontal', spacing=_sp(6), size_hint_y=None, height=_sp(50))
        btn_save = RoundedButton(text="СОХРАНИТЬ", bg_color=GR_ACCENT, bold=True, font_size='16sp', radius=GR_RADIUS)
        btn_save.bind(on_release=lambda x: save_profit(safe_float(in_profit.text)))
        btn_zero = RoundedButton(text="ОБНУЛИТЬ ПРИБЫЛЬ", bg_color=(0.45, 0.17, 0.17, 1), border_color=GR_BORDER,
                                 bold=True, font_size='14sp', radius=GR_RADIUS)
        btn_zero.bind(on_release=lambda x: save_profit(0.0, reset_stats=True))   # СОХРАНИТЬ с 0 — только исправление суммы
        row.add_widget(btn_save); row.add_widget(btn_zero)
        content.add_widget(row)
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    # ── Экспорт / импорт всей базы ──
    def export_database(self):
        app = App.get_running_app()
        try:
            where = transfer.export_database(app, BASE_PATH)
        except Exception as exc:
            self._stub_popup('ЭКСПОРТ', 'Копия не сохранена: ' + str(exc))
            return
        self._stub_popup('ЭКСПОРТ', 'Копия базы сохранена:\n' + str(where))

    def start_import(self):
        if transfer.ON_ANDROID:
            try:
                self._import_chooser = transfer.choose_import_file(self.confirm_import)
            except Exception as exc:
                self._stub_popup('ИМПОРТ', 'Не удалось открыть выбор файла: ' + str(exc))
            return
        folder = os.path.join(BASE_PATH, 'import')
        files = sorted(os.path.join(folder, x) for x in os.listdir(folder)) if os.path.isdir(folder) else []
        files = [f for f in files if f.endswith('.json')]
        if not files:
            self._stub_popup('ИМПОРТ', 'Положите файл базы (.json) в папку import рядом с программой')
            return
        self.confirm_import(files[-1])

    def confirm_import(self, path):
        app = App.get_running_app()
        try:
            data = transfer.read_import(path)
            new_totals = transfer.summarize(BusinessApp, data)
        except Exception as exc:
            self._stub_popup('ИМПОРТ', str(exc))
            return
        content = BoxLayout(orientation='vertical', spacing=14, padding=18)
        pop = AppPopup(title='ЗАМЕНИТЬ БАЗУ?', content=content, size_hint=(0.92, 0.75))
        text = ('[b]СЕЙЧАС[/b]\n' + transfer.describe_totals(app.get_totals()) +
                '\n\n[b]ИЗ ФАЙЛА[/b] (' + str(len(data['clients'])) + ' карточек)\n' +
                transfer.describe_totals(new_totals) +
                '\n\nТекущая база сначала будет сохранена в резервную копию.')
        lbl = Label(text=text, markup=True, halign='center', valign='middle', font_size='16sp')
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
        content.add_widget(lbl)
        row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=90)
        btn_yes = RoundedButton(text='ЗАМЕНИТЬ', bg_color=(0.2, 0.6, 0.4, 1), bold=True, font_size='19sp')
        btn_no = CancelButton(text='ОТМЕНА', bg_color=(0.6, 0.2, 0.2, 1), bold=True, font_size='19sp')

        def do_import(x):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            pop.is_dismissing_flag = True
            try:
                backup = transfer.apply_import(app, data, DATA_FILE)
            except Exception as exc:
                pop.is_dismissing_flag = False
                self._stub_popup('ИМПОРТ', 'База не заменена, прежняя на месте: ' + str(exc))
                return
            pop.dismiss()
            self.refresh_list()
            self._stub_popup('ИМПОРТ', 'База загружена.\nКопия прежней:\n' + os.path.basename(backup))

        btn_yes.bind(on_release=do_import)
        btn_no.bind(on_release=lambda x: pop.dismiss())
        row.add_widget(btn_yes)
        row.add_widget(btn_no)
        content.add_widget(row)
        pop.open()

    def show_zakupka_menu(self, instance):
        content = BoxLayout(orientation='vertical', spacing=20, padding=20)
        pop = AppPopup(title="ЗАКУПКА", content=content, size_hint=(0.9, 0.75))
        b_w = RoundedButton(text="БЕЛЫЙ БАНЕР", bg_color=(0.95, 0.95, 0.95, 1), color=(0,0,0,1), height=130, size_hint_y=None, font_size='24sp', bold=True)
        b_w.bind(on_release=lambda x: self.safe_transition(pop, self._open_purchase_roll, "white"))
        b_b = RoundedButton(text="ЧЕРНЫЙ БАНЕР", bg_color=(0.1, 0.1, 0.1, 1), height=130, size_hint_y=None, font_size='24sp', bold=True)
        b_b.bind(on_release=lambda x: self.safe_transition(pop, self._open_purchase_roll, "black"))
        b_p = RoundedButton(text="ПЛЁНКА", bg_color=(0.12, 0.45, 0.3, 1), height=130, size_hint_y=None, font_size='24sp', bold=True)
        b_p.bind(on_release=lambda x: self.safe_transition(pop, self._open_purchase_roll, "plenka"))
        content.add_widget(b_w); content.add_widget(b_b); content.add_widget(b_p); content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_zakupka_input_popup(self, mode="white", prev_cb=None):
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=18, padding=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        pop = TopMenuPopup(title=f"ЗАКУПКА: {({'white': 'БЕЛЫЙ', 'black': 'ЧЕРНЫЙ'}).get(mode, 'ПЛЁНКА')}", content=scroll, size_hint=(0.9, 0.72))
        in_sum = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text="Введите сумму...", input_type='number', input_filter='float', multiline=False, font_size='28sp', halign='center', size_hint_y=None, height=110)
        # ширина и длина рулона (для остатков материала)
        roll_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=100)
        in_w = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text="ширина, м", input_type='number', input_filter='float', multiline=False, font_size='22sp', halign='center')
        in_len = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text="длина, м", input_type='number', input_filter='float', multiline=False, font_size='22sp', halign='center')
        roll_row.add_widget(in_w)
        roll_row.add_widget(in_len)
        lbl_roll = Label(text="[color=#9A9A9A]Рулон (для остатков) — можно оставить пустым[/color]", markup=True, font_size='14sp', size_hint_y=None, height=30, halign='center', valign='middle')
        lbl_roll.bind(size=lambda s, v: setattr(s, 'text_size', v))
        btn_save = RoundedButton(text="ДОБАВИТЬ В СУММУ", bg_color=(0.2, 0.6, 0.4, 1), height=110, size_hint_y=None, bold=True)

        def save_zakupka(instance):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            app = App.get_running_app()
            if not app:
                return
            ok, message = purchase_banner(app, mode, in_sum.text, in_w.text, in_len.text)
            if not ok:
                self._stub_popup('ЗАКУПКА', message)
                return
            pop.is_dismissing_flag = True
            self.refresh_list()
            pop.dismiss()

        btn_save.bind(on_release=save_zakupka)
        content.add_widget(in_sum)
        content.add_widget(lbl_roll)
        content.add_widget(roll_row)
        content.add_widget(btn_save)
        content.add_widget(self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ"))
        content.add_widget(Widget(size_hint_y=None, height=350))
        scroll.add_widget(content); pop.open()

    def show_rolls_inventory(self, *args):
        app = App.get_running_app()
        if not app:
            return
        if not hasattr(app, 'rolls') or app.rolls is None:
            app.rolls = []
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=14, size_hint_y=None, padding=[6, 10, 6, 10])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        pop = TopMenuPopup(title="ОСТАТКИ МАТЕРИАЛА",
                           content=BoxLayout(orientation='vertical', spacing=12, padding=[10, 10, 10, 10]),
                           size_hint=(0.95, 0.9))
        pop.title_size = '19sp'
        pop.background_color = (0.043, 0.055, 0.08, 1)

        def rebuild():
            grid.clear_widgets()
            if not app.rolls:
                empty = Label(text="[color=#5A6472]Рулонов пока нет.\nДобавь при закупке или кнопкой ниже.[/color]",
                              markup=True, font_size='17sp', size_hint_y=None, height=140, halign='center', valign='middle')
                empty.bind(size=lambda s, v: setattr(s, 'text_size', v))
                grid.add_widget(empty)
            for ri, roll in enumerate(app.rolls):
                _rc = roll.get('color', 'white')
                disp = {"white": "БЕЛЫЙ", "plenka": "ПЛЁНКА"}.get(_rc, "ЧЁРНЫЙ")
                accent = {"white": (0.66, 0.3, 1.0), "plenka": (0.25, 0.8, 0.5)}.get(_rc, (0.30, 0.55, 1.0))
                w = roll.get('width', '0')
                rem = format_num_simple(roll.get('remain', '0'))
                tot = format_num_simple(roll.get('total', '0'))
                _rcol = '#FF6B6B' if safe_float(roll.get('remain')) < 0 else '#5FD39B'
                text = f"[b][color=#FFFFFF]{disp}[/color][/b]   [b][color={_rcol}]{rem} м[/color][/b]"
                r = QuickDebtRow(name="", amount_text="", accent=accent)
                r.clear_widgets()
                lbl = Label(text=text, markup=True, font_size='26sp', halign='left', valign='middle')
                lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
                # одна строка: цвет рулона не уезжает за край при длинных цифрах
                self._fit_font(lbl, max_sp=26, min_sp=14, plain=True)
                r.add_widget(lbl)
                r.bind(on_release=lambda x, i=ri: self._roll_card(i, pop))
                grid.add_widget(r)

        rebuild()
        pop._rebuild_rolls = rebuild

        btn_add = RoundedButton(text="+ ДОБАВИТЬ РУЛОН", bg_color=(0.15, 0.55, 0.9, 1),
                                font_size='27sp', bold=True, radius=30, size_hint_y=None, height=188)
        btn_add.bind(on_release=lambda x: self._roll_edit_popup(None, pop))
        btn_log = RoundedButton(text="ИСТОРИЯ СПИСАНИЙ", bg_color=GR_PANEL, border_color=GR_BORDER,
                                font_size='18sp', bold=True, radius=GR_RADIUS, size_hint_y=None, height=_sp(46))
        btn_log.bind(on_release=lambda x: self.show_rolls_log())
        # нижняя навигация — покрупнее, с воздухом между кнопками
        nav = BoxLayout(orientation='horizontal', spacing=16, size_hint_y=None, height=140, padding=[8, 0, 8, 0])
        btn_back = RoundedButton(text="НАЗАД", bg_color=(1, 0.45, 0, 1), font_size='24sp', bold=True, size_hint_x=0.45)
        btn_back.bind(on_release=lambda x: pop.dismiss())
        btn_close = CancelButton(text="ЗАКРЫТЬ", bg_color=(0.6, 0.2, 0.2, 1), font_size='24sp', bold=True, size_hint_x=0.55)
        btn_close.bind(on_release=lambda x: pop.dismiss())
        nav.add_widget(btn_back)
        nav.add_widget(btn_close)
        pop.content.add_widget(scroll)
        # общая «ИСТОРИЯ СПИСАНИЙ» убрана (25.11): история — у каждого рулона в его карточке
        pop.content.add_widget(btn_add)
        pop.content.add_widget(Widget(size_hint_y=None, height=22))
        pop.content.add_widget(nav)
        pop.open()

    def show_rolls_log(self):
        """Все списания и правки остатков рулонов (белый / чёрный / плёнка), сверху последние."""
        app = App.get_running_app()
        if not app:
            return
        names = {'white': 'БЕЛЫЙ', 'black': 'ЧЁРНЫЙ', 'plenka': 'ПЛЁНКА'}
        entries, seen = [], set()

        def _key(e):
            return (e.get('date'), e.get('kind'), round(safe_float(e.get('m')), 2), round(safe_float(e.get('left')), 2))
        for e in (getattr(app, '_extra_data', None) or {}).get('roll_log', []) or []:
            seen.add(_key(e)); entries.append(e)
        for roll in app.rolls or []:       # записи с 12.11 (3.9), сделанные до общего журнала
            for e in roll.get('log', []) or []:
                if _key(e) not in seen:
                    seen.add(_key(e)); entries.append(dict(e, color=roll.get('color', 'white'), width=roll.get('width')))

        # Старые закупки из журнала долгов: дата и сумма есть, метры не записывались
        _, _, b_idx, c_idx = app.get_special_clients()
        card_color = {}
        for i, col_ in ((b_idx, 'white'), (c_idx, 'black'), (app.plenka_index(), 'plenka')):
            if i is not None:
                card_color[app.clients[i].get('cid')] = col_
        bought = {(e.get('color'), str(e.get('date', ''))[:14]) for e in entries if e.get('note') == 'закупка'}
        for j in getattr(app, 'journal', None) or []:
            if j.get('cid') in card_color and str(j.get('op', '')).startswith('закупка'):
                t = str(j.get('t', ''))
                d = f"{t[8:10]}.{t[5:7]}.{t[2:4]} {t[11:16]}" if len(t) >= 16 else t
                col_ = card_color[j['cid']]
                if (col_, d) in bought:
                    continue
                amt = safe_float(j.get('now')) - safe_float(j.get('was'))
                entries.append({'date': d, 'kind': 'закупка', 'color': col_, 'money': amt})

        def _sort(e):
            d = str(e.get('date', ''))
            return (d[6:8], d[3:5], d[0:2], d[9:14]) if len(d) >= 14 else ('', '', '', '')
        entries.sort(key=_sort)
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title="ИСТОРИЯ СПИСАНИЙ", content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG
        content.add_widget(self._gr_auto_label(
            "Списания, добавления и закупки рулонов. Сверху — последние.\nПозиции одного клиента за день раскладываются вместе.",
            font='13sp', color=(0.62, 0.67, 0.74, 1)))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(6), size_hint_y=None, padding=[2, 4, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)
        # Сколько напечатано своей печатью с последней закупки (по размерам заказов)
        def _fix(color, name, auto_m, since_key, adj):
            """Вручную поправить «напечатано», если какой-то заказ не учёлся."""
            box = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
            fp = TopMenuPopup(title=f"НАПЕЧАТАНО: {name}", content=box, size_hint=(0.94, 0.7))
            fp.background_color = GR_BG
            box.add_widget(self._gr_auto_label(
                f"По заказам посчитано {format_num_simple(auto_m)} м.\nВпишите, сколько на самом деле —\n"
                f"разница запомнится до следующей закупки.", font='14sp', color=(0.62, 0.67, 0.74, 1)))
            box.add_widget(self._gr_auto_label("[b]НАПЕЧАТАНО НА САМОМ ДЕЛЕ, м[/b]", font='14sp'))
            inp = self._gr_input(font='26sp', text=format_num_simple(round(auto_m + adj, 2)))
            box.add_widget(inp)

            def _save(*a_):
                if getattr(fp, 'is_dismissing_flag', False):
                    return
                fp.is_dismissing_flag = True
                snap = snapshot(app)
                ext = getattr(app, '_extra_data', None)
                if ext is None:
                    ext = app._extra_data = {}
                old = dict(ext.get('printed_adj') or {})
                ext.setdefault('printed_adj', {})[color] = {'since': since_key,
                                                            'm': round(safe_float(inp.text) - auto_m, 2)}
                ok, message = commit(app, snap, 'напечатано: ручная правка')
                if not ok:
                    ext['printed_adj'] = old
                    fp.is_dismissing_flag = False
                    self._stub_popup('НАПЕЧАТАНО', message)
                    return
                fp.dismiss()
                pop.dismiss()
                self.show_rolls_log()

            def _reset(*a_):
                inp.text = format_num_simple(auto_m)
                _save()
            b_save = RoundedButton(text="СОХРАНИТЬ", bg_color=GR_ACCENT, size_hint_y=None, height=_sp(50),
                                   bold=True, font_size='17sp', radius=GR_RADIUS)
            b_save.bind(on_release=_save)
            b_auto = RoundedButton(text="КАК ПО ЗАКАЗАМ", bg_color=GR_PANEL, border_color=GR_BORDER, size_hint_y=None,
                                   height=_sp(46), bold=True, font_size='15sp', radius=GR_RADIUS)
            b_auto.bind(on_release=_reset)
            box.add_widget(b_save)
            box.add_widget(b_auto)
            box.add_widget(Widget())
            box.add_widget(self.get_bottom_buttons(fp, cancel_text="ЗАКРЫТЬ"))
            fp.open()

        def _dt(d):
            try:
                return datetime.strptime(str(d)[:14], '%d.%m.%y %H:%M')
            except ValueError:
                return None
        extra = getattr(app, '_extra_data', None)
        if extra is None:
            extra = app._extra_data = {}
        for col_, nm in (('black', 'ЧЁРНЫЙ'), ('white', 'БЕЛЫЙ')):
            buys = [x for x in (_dt(e.get('date')) for e in entries
                                if e.get('color') == col_ and (e.get('note') == 'закупка' or e.get('kind') == 'закупка')) if x]
            since = max(buys) if buys else None
            widths = [safe_float(r.get('width')) for r in app.rolls or [] if r.get('color') == col_ and safe_float(r.get('width'))]
            rw = widths[0] if widths else 3.2
            meters, cnt = printed_meters(app, col_, since, rw)
            since_key = since.strftime('%d.%m.%y %H:%M') if since else ''
            adj_rec = (extra.get('printed_adj') or {}).get(col_) or {}
            adj = safe_float(adj_rec.get('m')) if adj_rec.get('since') == since_key else 0.0   # после новой закупки — с нуля
            when = f"с закупки {since.strftime('%d.%m.%y')}" if since else "за всё время"
            adj_txt = (f"  [color=#AAB4C8](вручную {'+' if adj > 0 else '−'}{format_num_simple(abs(adj))})[/color]"
                       if abs(adj) > 0.004 else '')
            txt = (f"[b]{nm}[/b] [color=#AAB4C8]{when}, заказов: {cnt}[/color]\n"
                   f"[b][color=#FFD54F]напечатано ≈ {format_num_simple(round(meters + adj, 2))} м[/color][/b]{adj_txt}")
            row = BoxLayout(orientation='horizontal', spacing=_sp(8), size_hint_y=None)
            box = self._gr_panel([self._gr_auto_label(txt, font='15sp', color=GR_TEXT, halign='left')], pad=8)
            row.add_widget(box)
            eb = EditButton(text="", bg_color=(0.72, 0.53, 0.13, 1), size_hint=(None, None),
                            width=_sp(46), height=_sp(40), radius=GR_RADIUS)
            eb.bind(on_release=lambda x, c=col_, n=nm, m=meters, k=since_key, a=adj: _fix(c, n, m, k, a))
            holder = AnchorLayout(size_hint_x=None, width=_sp(46), anchor_y='center')
            holder.add_widget(eb)
            row.add_widget(holder)
            box.bind(height=lambda w, h, r=row: setattr(r, 'height', max(h, _sp(44))))
            grid.add_widget(row)
        if not entries:
            grid.add_widget(self._gr_auto_label("[color=#7A8494]Пока нет записей — появятся после первого списания[/color]",
                                                font='15sp'))
        def _was(e):
            left, m = safe_float(e.get('left')), safe_float(e.get('m'))
            k = e.get('kind')
            if k == 'списано':
                return f"было {format_num_simple(round(left + m, 2))} м, "
            if k == 'добавлено':
                return f"было {format_num_simple(round(left - m, 2))} м, "
            if k == 'удалён':
                return ''
            return ''

        for e in reversed(entries):
            kind = e.get('kind', '')
            col = {'списано': '#FFB74D', 'добавлено': '#8FE6B0', 'удалён': '#FF8A80'}.get(kind, '#5FD3FF')
            sign = {'списано': '−', 'добавлено': '+'}.get(kind, '')
            who = (f"\n[color=#C8D2E0]{escape_markup(str(e.get('who')))}[/color]" if e.get('who') else '')
            if e.get('note') == 'рядом':
                kind = 'встало рядом с другими, списано'
                sign = ''
            elif e.get('note') == 'заказ':
                kind = 'по заказу списано'
            elif e.get('note') == 'отмена заказа':
                kind = 'заказ отменён, вернули'
            elif e.get('note') == 'закупка' and kind == 'добавлено':
                kind = 'закупка, добавлено'
            if kind == 'закупка' and 'money' in e:
                txt = (f"[color=#AAB4C8]{e.get('date', '')}[/color]   [b]{names.get(e.get('color'), 'РУЛОН')}[/b]\n"
                       f"[b][color=#5FD3FF]закупка на {rub(e['money'])} р[/color][/b]\n"
                       f"[color=#AAB4C8]метры тогда не записывались[/color]")
                grid.add_widget(self._gr_panel([self._gr_auto_label(txt, font='15sp', color=GR_TEXT, halign='left')], pad=8))
                continue
            if kind == 'новый' and e.get('note') == 'закупка':
                kind = 'закупка, новый'
            if kind == 'удалён':
                kind = 'рулон удалён, было'
            w = format_num_simple(e.get('width') or 0)
            txt = (f"[color=#AAB4C8]{e.get('date', '')}[/color]   [b]{names.get(e.get('color'), 'РУЛОН')}[/b]"
                   f"{(' ' + w + ' м') if safe_float(e.get('width')) else ''}\n"
                   f"[b][color={col}]{'пришёл рулон' if e.get('note') == 'новый рулон' else kind} {sign}{format_num_simple(e.get('m', 0))} м[/color][/b]\n"
                   f"[b][color=#E3E9F2]{_was(e)}осталось {format_num_simple(e.get('left', 0))} м[/color][/b]{who}")
            grid.add_widget(self._gr_panel([self._gr_auto_label(txt, font='15sp', color=GR_TEXT, halign='left')], pad=8))
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def _open_purchase_roll(self, color):
        """«ЗАКУПКА» → то же окно рулона, что в остатках: метры (+50/+75) и «заплатил за рулон»."""
        app = App.get_running_app()
        if not app:
            return
        ri = next((i for i, r in enumerate(app.rolls or []) if r.get('color', 'white') == color), None)
        name = {'white': 'БЕЛЫЙ', 'black': 'ЧЁРНЫЙ', 'plenka': 'ПЛЁНКА'}[color]
        # рулон есть — то же короткое окно «ПРИШЁЛ РУЛОН», что в карточке рулона; нет — завести новый
        self._roll_edit_popup(ri, None, preset_color=color, title=f"ЗАКУПКА: {name}",
                              mode='arrive' if ri is not None else None)

    def _roll_history_entries(self, roll):
        """История рулона: своя + списания за заказы из общего журнала того же цвета, без повторов, по дате."""
        app = App.get_running_app()
        out, seen = [], set()
        g = ((getattr(app, '_extra_data', None) or {}).get('roll_log') or [])
        for e in list(roll.get('log', []) or []) + [x for x in g if x.get('color', 'white') == roll.get('color', 'white')
                                                     and x.get('kind') in ('списано', 'добавлено')]:
            k = (str(e.get('date', ''))[:14], e.get('kind'), round(safe_float(e.get('m')), 2),
                 round(safe_float(e.get('left')), 2))
            if k in seen:
                continue
            seen.add(k)
            out.append(e)

        def _dkey(e):
            d = str(e.get('date', ''))
            return (d[6:8], d[3:5], d[0:2], d[9:14]) if len(d) >= 14 else ('', '', '', '')
        out.sort(key=_dkey)
        return out

    def _roll_history_line(self, e):
        sign = {'списано': '−', 'добавлено': '+'}.get(e.get('kind'), '')
        col = {'списано': '#FFB74D', 'добавлено': '#8FE6B0'}.get(e.get('kind'), '#AAB4C8')
        m_, l_ = safe_float(e.get('m')), safe_float(e.get('left'))
        b_ = {'списано': l_ + m_, 'добавлено': l_ - m_}.get(e.get('kind'))
        bt = f"{format_num_simple(round(b_, 2))} » " if b_ is not None else ""
        who = escape_markup(str(e.get('who', '') or e.get('note', '') or '').strip())
        _lc = '#FF6B6B' if l_ < 0 else '#5FD39B'
        return (f"[color=#AAB4C8]{str(e.get('date', ''))[:8]}[/color]  [b][color={col}]{e.get('kind', '')} {sign}{format_num_simple(e.get('m', 0))} м[/color][/b]"
                + (f"\n[color=#E3E9F2]{who}[/color]" if who else "")
                + f"\n[size=22sp][b]остаток: [color={_lc}]{format_num_simple(e.get('left', 0))} м[/color][/b][/size]")

    @staticmethod
    def _roll_history_groups(ents):
        """Списания одного клиента за один день (один файл) — одной группой."""
        groups = []
        for e in ents:
            who = str(e.get('who', '') or '')
            name = who.split(':', 1)[0].strip() if ':' in who else ''
            if e.get('kind') == 'списано' and e.get('fid'):
                key = ('f', e.get('fid'))           # один файл печати (может быть несколько клиентов)
            else:
                key = (str(e.get('date', ''))[:8], name) if (e.get('kind') == 'списано' and name) else None
            if key and groups and groups[-1]['key'] == key:
                groups[-1]['items'].append(e)
            else:
                groups.append({'key': key, 'items': [e]})
        return groups

    def _roll_history_group_text(self, g):
        items = g['items']
        if len(items) == 1:
            return self._roll_history_line(items[0])
        e0, e1 = items[0], items[-1]
        total = round(sum(safe_float(e.get('m')) for e in items), 2)
        left = safe_float(e1.get('left'))
        _lc = '#FF6B6B' if left < 0 else '#5FD39B'
        _names = []
        for e in items:
            _n = str(e.get('who', '') or '').split(':', 1)[0].strip()
            if _n and _n not in _names:
                _names.append(_n)
        name = escape_markup(", ".join(_names))
        _multi = len(_names) > 1
        pos = "\n".join(f"[size=14sp][color=#AAB4C8]  {escape_markup(str(e.get('who', '')) if _multi else str(e.get('who', '')).split(':', 1)[-1].strip())}"
                        f"[/color][/size]" for e in items)
        return (f"[color=#AAB4C8]{str(e0.get('date', ''))[:8]}[/color]  [b][color=#FFB74D]списано −{format_num_simple(total)} м[/color][/b]"
                f"\n[color=#E3E9F2]{name} — {len(items)} поз., один файл[/color]\n{pos}"
                f"\n[size=22sp][b]остаток: [color={_lc}]{format_num_simple(round(left, 2))} м[/color][/b][/size]")

    def _roll_history_popup(self, ri, back_cb=None):
        app = App.get_running_app()
        if not app or ri is None or ri >= len(app.rolls or []):
            return
        roll = app.rolls[ri]
        disp = {"white": "БЕЛЫЙ", "plenka": "ПЛЁНКА"}.get(roll.get('color', 'white'), "ЧЁРНЫЙ")
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[_sp(10), _sp(6), _sp(10), _sp(8)])
        pop = TopMenuPopup(title=f"ИСТОРИЯ: {disp}", content=content, size_hint=(0.96, 0.92))
        pop.background_color = GR_BG
        content.add_widget(self._gr_auto_label("[color=#7F8A99]Сверху — последние[/color]", font='14sp'))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=_sp(6), size_hint_y=None, padding=[2, 4, 2, 8])
        grid.bind(minimum_height=grid.setter('height'))
        scroll.add_widget(grid)
        content.add_widget(scroll)
        ents = self._roll_history_entries(roll)
        if not ents:
            grid.add_widget(self._gr_auto_label("[color=#7F8A99]пока пусто[/color]", font='15sp'))
        for g in reversed(self._roll_history_groups(ents[-120:])):
            grid.add_widget(self._gr_panel([self._gr_auto_label(self._roll_history_group_text(g), font='18sp',
                                                                color=GR_TEXT, halign='left')], pad=6))
        content.add_widget(self.get_bottom_buttons(pop, back_cb, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def _roll_card(self, ri, list_pop):
        """Карточка рулона: сколько осталось + три кнопки (история / пришёл рулон / исправить)."""
        app = App.get_running_app()
        if not app or ri is None or ri >= len(app.rolls or []):
            return
        roll = app.rolls[ri]
        _c = roll.get('color', 'white')
        disp = {"white": "БЕЛЫЙ", "plenka": "ПЛЁНКА"}.get(_c, "ЧЁРНЫЙ")
        content = BoxLayout(orientation='vertical', spacing=_sp(10), padding=[_sp(12), _sp(8), _sp(12), _sp(10)])
        pop = TopMenuPopup(title=disp, content=content, size_hint=(0.94, 0.8))
        pop.background_color = GR_BG
        rem = safe_float(roll.get('remain'))
        _rcol = '#FF6B6B' if rem < 0 else '#5FD39B'
        w = format_num_simple(roll.get('width') or 0) if safe_float(roll.get('width')) > 0 else '3.2'
        content.add_widget(self._gr_panel([
            self._gr_auto_label("ОСТАТОК", font='15sp', color=(0.62, 0.67, 0.74, 1)),
            self._gr_auto_label(f"[b][color={_rcol}]{format_num_simple(round(rem, 2))} м[/color][/b]", font='40sp'),
            self._gr_auto_label(f"[color=#7F8A99]ширина {w} м" + ("  ·  в минусе — напечатано в долг" if rem < 0 else "")
                                + "[/color]", font='14sp')], pad=10))

        def _go(fn):
            pop.dismiss()
            fn()
        _sp_ = app.get_special_clients()
        _pay_idx = {'white': _sp_[2], 'black': _sp_[3], 'plenka': app.plenka_index()}.get(_c)
        for txt, col, fn in (
                ("ИСТОРИЯ СПИСАНИЙ", (0.2, 0.23, 0.29, 1),
                 lambda: self._roll_history_popup(ri, back_cb=lambda *a: self._roll_card(ri, list_pop))),
                ("ПРИШЁЛ РУЛОН", (0.16, 0.45, 0.32, 1), lambda: self._roll_edit_popup(ri, list_pop, mode='arrive')),
                ("ИСПРАВИТЬ ОСТАТОК", (0.72, 0.53, 0.13, 1), lambda: self._roll_edit_popup(ri, list_pop, mode='fix')),
                ("ОКУПАЕМОСТЬ (ДЕНЬГИ)", (0.16, 0.36, 0.55, 1), lambda: self.show_payback_history(_pay_idx))):
            if txt.startswith("ОКУПАЕМОСТЬ") and _pay_idx is None:
                continue
            b = RoundedButton(text=txt, bg_color=col, bold=True, font_size='19sp', radius=GR_RADIUS,
                              size_hint_y=None, height=_sp(56))
            b.bind(on_release=lambda x, f=fn: _go(f))
            content.add_widget(b)
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, None, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def _roll_edit_popup(self, ri, list_pop, preset_color=None, title=None, mode=None):
        """mode=None — всё сразу (новый рулон, закупка); 'arrive' — только «пришёл рулон»; 'fix' — только исправить остаток."""
        app = App.get_running_app()
        if not app:
            return
        if not hasattr(app, 'rolls') or app.rolls is None:
            app.rolls = []
        is_new = ri is None
        roll = {} if is_new else app.rolls[ri]
        state = {'color': preset_color or roll.get('color', 'white')}
        content = BoxLayout(orientation='vertical', spacing=10, padding=[16, 10, 16, 10])
        _disp = {"white": "БЕЛЫЙ", "plenka": "ПЛЁНКА"}.get(state['color'], "ЧЁРНЫЙ")
        if mode == 'arrive':
            title = title or f"ПРИШЁЛ РУЛОН: {_disp}"
        elif mode == 'fix':
            title = title or f"ИСПРАВИТЬ: {_disp}"
        pop = TopMenuPopup(title=title or ("НОВЫЙ РУЛОН" if is_new else "РУЛОН"), content=content, size_hint=(0.94, 0.86))
        pop.background_color = (0.043, 0.055, 0.08, 1)

        # выбор цвета
        color_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=100)
        btn_white = RoundedButton(text="БЕЛЫЙ", bg_color=(0.95, 0.95, 0.95, 1), color=(0, 0, 0, 1), bold=True, radius=20)
        btn_black = RoundedButton(text="ЧЁРНЫЙ", bg_color=(0.1, 0.1, 0.1, 1), color=(1, 1, 1, 1), bold=True, radius=20)
        btn_plenka = RoundedButton(text="ПЛЁНКА", bg_color=(0.12, 0.45, 0.3, 1), color=(1, 1, 1, 1), bold=True, radius=20)

        def paint_colors():
            base = {'white': ([0.95, 0.95, 0.95, 1], (0, 0, 0, 1)), 'black': ([0.1, 0.1, 0.1, 1], (1, 1, 1, 1)),
                    'plenka': ([0.12, 0.45, 0.3, 1], (1, 1, 1, 1))}
            for key, btn in (('white', btn_white), ('black', btn_black), ('plenka', btn_plenka)):
                if state['color'] == key:
                    btn.bg_color = [0.2, 0.7, 0.3, 1]; btn.color = (1, 1, 1, 1)
                    btn.border_color = [1, 1, 1, 1]
                else:
                    btn.bg_color, btn.color = base[key]
                    btn.border_color = [0, 0, 0, 0]
        btn_white.bind(on_release=lambda x: (state.update(color='white'), paint_colors()))
        btn_black.bind(on_release=lambda x: (state.update(color='black'), paint_colors()))
        btn_plenka.bind(on_release=lambda x: (state.update(color='plenka'), paint_colors()))
        paint_colors()
        color_row.add_widget(btn_white)
        color_row.add_widget(btn_black)
        color_row.add_widget(btn_plenka)
        if mode is None:
            content.add_widget(Label(text="[b]ЦВЕТ[/b]", markup=True, font_size='15sp', color=(0.6, 0.65, 0.72, 1), size_hint_y=None, height=30))
            content.add_widget(color_row)
        else:                                    # отдельные окна: сколько сейчас — крупно сверху
            content.add_widget(self._gr_auto_label(
                f"сейчас на рулоне: [b][color=#5FD39B]{format_num_simple(roll.get('remain', '0'))} м[/color][/b]",
                font='18sp', color=GR_TEXT))

        # Компактно: поля парами, чтобы «СОХРАНИТЬ» было видно над клавиатурой.
        def _pair(left, right):
            # Высоты в пикселях как у прежних полей (140): на телефоне шрифт крупный.
            row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=196)
            for caption, color, field in (left, right):
                col = BoxLayout(orientation='vertical', spacing=6)
                lbl = Label(text=caption, markup=True, font_size='14sp', color=color, size_hint_y=None, height=46)
                col.add_widget(lbl)
                col.add_widget(_bordered_field(field, color, 140, 1.0))
                row.add_widget(col)
            content.add_widget(row)

        in_w = _dark_input(text=str(roll.get('width', '')), hint_text="напр. 3.2", input_type='number', input_filter='float')
        in_use = _dark_input(hint_text="расход, м", input_type='number', input_filter='float')
        in_tot = _dark_input(text=format_num_simple(roll.get('total', '0')) if not is_new else "", hint_text="длина всего", input_type='number', input_filter='float')
        in_rem = _dark_input(text=format_num_simple(roll.get('remain', '0')) if not is_new else "", hint_text="сколько осталось", input_type='number', input_filter='float')
        in_add = _dark_input(hint_text="метров", input_type='number', input_filter='float')
        if mode is None:
            _pair(("[b]ВСЕГО, м[/b]", (0.55, 0.6, 0.7, 1), in_tot), ("[b]ОСТАТОК, м[/b]", (0.41, 0.94, 0.68, 1), in_rem))
            _pair(("[b]ШИРИНА, м[/b]", (0.4, 0.8, 1, 1), in_w), ("[b]СПИСАТЬ РАСХОД[/b]", (1.0, 0.72, 0.3, 1), in_use))
        elif mode == 'fix':
            _pair(("[b]ОСТАТОК, м[/b]", (0.41, 0.94, 0.68, 1), in_rem), ("[b]СПИСАТЬ РАСХОД[/b]", (1.0, 0.72, 0.3, 1), in_use))
            _pair(("[b]ШИРИНА, м[/b]", (0.4, 0.8, 1, 1), in_w), ("[b] [/b]", (0, 0, 0, 0), Widget()))
        else:                                    # arrive: сколько метров пришло
            _pair(("[b]ПРИШЛО, м[/b]", (0.41, 0.94, 0.68, 1), in_add), ("[b]ШИРИНА, м[/b]", (0.4, 0.8, 1, 1), in_w))

        # Пришёл новый рулон: одним нажатием прибавить 50 или 75 м к остатку (и к «всего»)
        add_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=_sp(46))
        add_row.add_widget(Label(text="[b]ПРИШЁЛ\nРУЛОН:[/b]", markup=True, font_size='14sp', halign='center',
                                 color=(0.41, 0.94, 0.68, 1), size_hint_x=0.4))

        def _add_m(m):
            if mode == 'arrive':
                in_add.text = format_num_simple(round(safe_float(in_add.text) + m, 2))
                return
            state['added'] = state.get('added', 0) + m
            in_rem.text = format_num_simple(round(safe_float(in_rem.text) + m, 2))
            in_tot.text = format_num_simple(round(safe_float(in_tot.text) + m, 2))
        for _m in (50, 75):
            b = RoundedButton(text=f"+{_m} м", bg_color=(0.16, 0.45, 0.32, 1), bold=True, radius=GR_RADIUS,
                              font_size='18sp', size_hint_x=0.3)
            b.bind(on_release=lambda x, m=_m: _add_m(m))
            add_row.add_widget(b)
        if mode != 'fix':
            content.add_widget(add_row)

        # Сколько заплатил за рулон — уходит в минус рулона (как «ЗАКУПКА»), окупается заказами
        pay_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=_sp(46))
        pay_row.add_widget(Label(text="[b]ЗАПЛАТИЛ\nЗА РУЛОН, руб:[/b]", markup=True, font_size='14sp', halign='center',
                                 color=(1.0, 0.72, 0.3, 1), size_hint_x=0.4))
        in_pay = _dark_input(hint_text="0", input_type='number', input_filter='float')
        in_pay.font_size = '20sp'
        pay_row.height = _sp(54)
        pay_row.add_widget(_bordered_field(in_pay, (1.0, 0.72, 0.3, 1), _sp(54), 1.0))
        pay_row.children[0].size_hint_x = 0.6
        if mode != 'fix':
            content.add_widget(pay_row)

        # Кто заплатил за рулон: я сам или исполнитель (Олег купил — значит, я ему должен)
        payers = [(None, "Я САМ")] + [(i, str(c.get('name', ''))) for i, c in enumerate(app.clients) if c.get('is_creditor')]
        state['payer'] = '?'          # не выбрано: при оплате надо нажать, кто платил (Алексей 01.12)
        who_row = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=_sp(42))
        _who_lbl = Label(text="[b]КТО\nПЛАТИЛ:[/b]", markup=True, font_size='13sp', halign='center', valign='middle',
                         color=(1.0, 0.72, 0.3, 1), size_hint_x=0.22)
        _who_lbl.bind(size=lambda w, v: setattr(w, 'text_size', v))
        who_row.add_widget(_who_lbl)
        payer_btns = []

        def paint_payers():
            for pi, b in payer_btns:
                on = (pi == state['payer'])
                b.bg_color = [0.95, 0.6, 0.15, 1] if on else [0.2, 0.23, 0.3, 1]
                b.border_color = [1, 1, 1, 1] if on else [0, 0, 0, 0]
        for pi, nm in payers[:4]:
            b = RoundedButton(text=nm, font_size='12sp', bold=True, radius=GR_RADIUS, shorten=True,
                              size_hint_x=0.78 / len(payers[:4]))
            b.bind(on_release=lambda x, v=pi: (state.update(payer=v), paint_payers()))
            payer_btns.append((pi, b))
            who_row.add_widget(b)
        paint_payers()
        if mode != 'fix':
            content.add_widget(who_row)

        def do_save(x):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            if safe_float(in_pay.text) > 0 and state.get('payer') == '?':
                self._stub_popup('КТО ПЛАТИЛ', 'Отметь, кто заплатил за рулон:\nЯ САМ или исполнитель.')
                return
            pop.is_dismissing_flag = True
            if mode == 'arrive':                 # пришло N м: прибавить к остатку и к «всего»
                _ad = safe_float(in_add.text)
                if _ad <= 0:
                    pop.is_dismissing_flag = False
                    self._stub_popup('РУЛОН', 'Сколько метров пришло? Нажмите +50 / +75 или впишите.')
                    return
                state['added'] = _ad
                in_rem.text = format_num_simple(round(safe_float(roll.get('remain', 0)) + _ad, 2))
                in_tot.text = format_num_simple(round(safe_float(roll.get('total', 0)) + _ad, 2))
            use_val = safe_float(in_use.text)
            rem_val = safe_float(in_rem.text)
            if use_val > 0:
                rem_val = round(rem_val - use_val, 2)   # может уйти в минус — напечатано в долг до нового рулона
            data = {
                'rid': roll.get('rid') or uuid.uuid4().hex[:10],
                'color': state['color'],
                'width': (in_w.text.strip() or '0'),
                'total': format_num_simple(in_tot.text or '0'),
                'remain': format_num_simple(rem_val)
            }
            # История списаний: когда и сколько метров ушло (или исправлен остаток)
            log = list(roll.get('log', []) or [])
            old_rem = safe_float(roll.get('remain', 0)) if not is_new else None
            now = datetime.now().strftime('%d.%m.%y %H:%M')
            n_before = len(log)
            if is_new:
                log.append({'date': now, 'kind': 'новый', 'm': round(rem_val, 2), 'left': round(rem_val, 2)})
            else:
                base = old_rem
                added = state.get('added', 0)
                if added:                       # кнопки «+50 / +75 м» — отдельной строкой
                    base = round(old_rem + added, 2)
                    log.append({'date': now, 'kind': 'добавлено', 'm': added, 'left': base, 'note': 'новый рулон'})
                if abs(rem_val - base) > 0.004:
                    diff = round(base - rem_val, 2)
                    log.append({'date': now, 'kind': 'списано' if diff > 0 else 'добавлено',
                                'm': abs(diff), 'left': round(rem_val, 2)})
            new_entries = log[n_before:]
            data['log'] = log[-100:]
            snap = snapshot(app)
            # Общий журнал рулонов — не пропадёт, даже если рулон потом удалят
            extra = getattr(app, '_extra_data', None)
            if extra is None:
                extra = app._extra_data = {}
            g_log = extra.setdefault('roll_log', [])
            g_added = len(new_entries)
            for _e in new_entries:
                g_log.append(dict(_e, color=state['color'], width=data['width']))
            if len(g_log) > 1000:
                del g_log[:len(g_log) - 1000]
            if is_new:
                app.rolls.append(data)
            else:
                app.rolls[ri] = data
            paid = safe_float(in_pay.text)
            _added = state.get('added', 0)
            if paid > 0 and _added > 0 and safe_float(data['width']) > 0:   # цена материала за м² — для честного %
                data['price_m2'] = round(paid / (_added * safe_float(data['width'])), 2)
            elif roll.get('price_m2'):
                data['price_m2'] = roll.get('price_m2')
            if paid > 0:
                _, _, _bw, _bb = app.get_special_clients()
                _card_i = {'white': _bw, 'black': _bb, 'plenka': app.plenka_index()}.get(state['color'])
                if _card_i is not None:
                    _card = app.clients[_card_i]
                    _card['debt'] = format_num_simple(round(safe_float(_card.get('debt', 0)) + paid, 2))
                if state.get('payer') is not None:            # купил исполнитель — мой долг ему растёт
                    _cr = app.clients[state['payer']]
                    _cr['debt'] = format_num_simple(round(safe_float(_cr.get('debt', 0)) + paid, 2))
            _what = 'закупка плёнки' if state['color'] == 'plenka' else 'закупка банера'
            if paid > 0 and state.get('payer') is not None:
                _what += f": заплатил {app.clients[state['payer']].get('name', '')}"
            ok, message = commit(app, snap, _what if paid > 0 else 'рулон')
            if not ok:
                if g_added:
                    del g_log[-g_added:]
                pop.is_dismissing_flag = False
                self._stub_popup('РУЛОН', message)
                return
            self.refresh_list()
            pop.dismiss()
            try:
                if list_pop and getattr(list_pop, '_rebuild_rolls', None):
                    list_pop._rebuild_rolls()
            except Exception:
                pass

        btn_save = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.62, 0.42, 1), bold=True, radius=22, font_size='21sp', size_hint_y=None, height=104)
        btn_save.bind(on_release=do_save)
        # своя история рулона + списания за заказы из общего журнала (тот же цвет), без повторов, по дате
        _log, _seen = [], set()
        _g = ((getattr(app, '_extra_data', None) or {}).get('roll_log') or [])
        for e in list(roll.get('log', []) or []) + [g for g in _g if g.get('color', 'white') == roll.get('color', 'white')
                                                     and g.get('kind') in ('списано', 'добавлено')]:
            _k = (str(e.get('date', ''))[:14], e.get('kind'), round(safe_float(e.get('m')), 2),
                  round(safe_float(e.get('left')), 2))
            if _k in _seen:
                continue
            _seen.add(_k)
            _log.append(e)

        def _dkey(e):
            d = str(e.get('date', ''))
            return (d[6:8], d[3:5], d[0:2], d[9:14]) if len(d) >= 14 else ('', '', '', '')
        _log.sort(key=_dkey)
        if not is_new:
            if _log:
                _lines = []
                for e in reversed(_log[-8:]):
                    sign = {'списано': '−', 'добавлено': '+'}.get(e.get('kind'), '')
                    col = {'списано': '#FFB74D', 'добавлено': '#8FE6B0'}.get(e.get('kind'), '#AAB4C8')
                    _m, _l = safe_float(e.get('m')), safe_float(e.get('left'))
                    _b = {'списано': _l + _m, 'добавлено': _l - _m}.get(e.get('kind'))
                    _bt = f"было {format_num_simple(round(_b, 2))} → " if _b is not None else ""
                    _who = escape_markup(str(e.get('who', '') or '').strip())
                    _lines.append(f"{str(e.get('date', ''))[:8]}  [color={col}]{e.get('kind', '')} {sign}{format_num_simple(e.get('m', 0))} м[/color]"
                                  f"  [b][color=#E3E9F2]{_bt.replace('было ', '').replace(' → ', ' » ')}{format_num_simple(e.get('left', 0))}[/color][/b]"
                                  + (f"\n   [color=#AAB4C8]{_who}[/color]" if _who else ""))
                _txt = "[b]ИСТОРИЯ[/b]  [color=#7F8A99](было » осталось, м)[/color]\n" + "\n".join(_lines)
            else:
                _txt = "[b]ИСТОРИЯ СПИСАНИЙ[/b]\n[color=#7F8A99]пока пусто — появится после первого списания[/color]"
            _hist_lbl = self._gr_auto_label(_txt, font='13sp', color=GR_TEXT, halign='left')
        else:
            _hist_lbl = None
        if mode is not None:                     # история — отдельной кнопкой в карточке рулона
            _hist_lbl = None
        for f in (in_w, in_use, in_tot, in_rem, in_add):   # клавиша ↵ на клавиатуре = СОХРАНИТЬ
            f.bind(on_text_validate=do_save)
        content.add_widget(btn_save)
        if _hist_lbl is not None:                   # история — под «СОХРАНИТЬ», чтобы кнопка была над клавиатурой
            content.add_widget(_hist_lbl)

        row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=100)
        btn_back = RoundedButton(text="НАЗАД", bg_color=(1, 0.45, 0, 1), bold=True, radius=22, font_size='20sp', size_hint_x=0.45)
        btn_back.bind(on_release=lambda x: pop.dismiss())
        if is_new or mode == 'arrive':
            btn_close = CancelButton(text="ОТМЕНА", bg_color=(0.6, 0.2, 0.2, 1), bold=True, font_size='20sp', size_hint_x=0.55)
            btn_close.bind(on_release=lambda x: pop.dismiss())
        else:
            btn_close = RoundedButton(text="УДАЛИТЬ", bg_color=(0.8, 0.3, 0.3, 1), bold=True, radius=22, font_size='20sp', size_hint_x=0.55)
            def do_delete(x):
                if getattr(pop, 'is_dismissing_flag', False):
                    return
                pop.is_dismissing_flag = True
                snap = snapshot(app)
                n_log = len((getattr(app, '_extra_data', None) or {}).get('roll_log', []) or [])
                try:
                    gone = app.rolls.pop(ri)
                    add_roll_log(app, {'kind': 'удалён', 'm': round(safe_float(gone.get('remain')), 2), 'left': 0,
                                       'color': gone.get('color', 'white'), 'width': gone.get('width')})
                except Exception:
                    pass
                ok, message = commit(app, snap, 'рулон удалён')
                if not ok:
                    del app._extra_data['roll_log'][n_log:]
                if not ok:
                    pop.is_dismissing_flag = False
                    self._stub_popup('РУЛОН', message)
                    return
                self.refresh_list()
                pop.dismiss()
                try:
                    if list_pop and getattr(list_pop, '_rebuild_rolls', None):
                        list_pop._rebuild_rolls()
                except Exception:
                    pass
            btn_close.bind(on_release=do_delete)
        row.add_widget(btn_back)
        row.add_widget(btn_close)
        content.add_widget(row)
        content.add_widget(Widget(size_hint_y=1))
        pop.open()

    def on_client_click(self, idx):
        app = App.get_running_app()
        if not app:
            return
        c = app.clients[idx]
        self._order_date_override = None
        if c.get('is_creditor'):
            self.show_malevich_main_menu(idx)
        else:
            self.show_client_choice_menu(idx)

    def show_malevich_main_menu(self, idx):
        app = App.get_running_app()
        if not app:
            return
        c_name = app.clients[idx].get('name', 'КРЕДИТОР').upper()
        content = BoxLayout(orientation='vertical', spacing=10, padding=15)
        pop = AppPopup(title=f"{c_name} -> ЧТО ДЕЛАЕМ?", content=content, size_hint=(0.9, 0.6))
        b_print = RoundedButton(text="ПЕЧАТЬ ДЛЯ КЛИЕНТА", bg_color=(0.1, 0.5, 0.9, 1), height=110, size_hint_y=None, font_size='20sp', bold=True)
        b_print.bind(on_release=lambda x: self.safe_transition(pop, self.show_malevich_client_select, idx, prev_cb=lambda p=None: self.show_malevich_main_menu(idx)))
        b_debt = RoundedButton(text="НАСТРОЙКИ ДОЛГА", bg_color=(0.4, 0.4, 0.4, 1), height=110, size_hint_y=None, font_size='20sp', bold=True)
        b_debt.bind(on_release=lambda x: self.safe_transition(pop, self.show_malevich_menu, idx, prev_cb=lambda p=None: self.show_malevich_main_menu(idx)))
        content.add_widget(b_print); content.add_widget(b_debt); content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_malevich_client_select(self, creditor_idx, prev_cb=None):
        app = App.get_running_app()
        if not app:
            return
        scroll = ScrollView()
        list_layout = GridLayout(cols=1, spacing=10, size_hint_y=None)
        list_layout.bind(minimum_height=list_layout.setter('height'))
        pop = TopMenuPopup(title="ВЫБЕРИТЕ КЛИЕНТА", content=scroll, size_hint=(0.95, 0.8))
        m_indices, o_idx, b_idx, c_idx = app.get_special_clients()
        special = m_indices + [i for i in (b_idx, c_idx, o_idx, app.plenka_index()) if i is not None]
        ordered = [i for i in range(len(app.clients)) if i not in special]
        for i in ordered:
            btn = RoundedButton(text=app.clients[i].get('name', '').upper(), bg_color=(0.15, 0.6, 0.3, 1), height=100, size_hint_y=None, font_size='22sp', bold=True)
            btn.bind(on_release=lambda x, i_idx=i: self.safe_transition(pop, self.show_client_choice_menu, i_idx, creditor_idx=creditor_idx, prev_cb=lambda p_cb=prev_cb: self.show_malevich_client_select(creditor_idx, p_cb)))
            list_layout.add_widget(btn)
        list_layout.add_widget(Widget(size_hint_y=None, height=20))
        list_layout.add_widget(self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ"))
        scroll.add_widget(list_layout); pop.open()

    def cr_calc_row(self, lbl_t, hnt):
        r = BoxLayout(orientation='horizontal', size_hint_y=None, height=90, spacing=10)
        inp = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text=hnt, input_type='number', input_filter='float', multiline=False, font_size='24sp', halign='center', size_hint_x=0.45)
        r.add_widget(Label(text=lbl_t, size_hint_x=0.55, font_size='20sp')); r.add_widget(inp)
        return r, inp

    def _calc_section(self, title, accent=(0.3, 0.5, 0.75), title_color="#FFFFFF"):
        """Карточка-секция с центрированным заголовком в округлой рамке."""
        card = BoxLayout(orientation='vertical', size_hint_y=None, padding=[10, 10, 10, 12], spacing=10)
        card.bind(minimum_height=card.setter('height'))
        def _draw(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(accent[0], accent[1], accent[2], 0.5)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(16, 16)] * 4)
                Color(0.11, 0.11, 0.14, 1)
                RoundedRectangle(pos=(w.x + 2, w.y + 2), size=(w.width - 4, w.height - 4), radius=[(14, 14)] * 4)
        card.bind(pos=_draw, size=_draw)
        hc = (min(accent[0]*1.3, 1), min(accent[1]*1.3, 1), min(accent[2]*1.3, 1))
        hdr = Label(text=f"[b]{title}[/b]", markup=True, font_size='18sp',
                    color=(hc[0], hc[1], hc[2], 1),
                    halign='center', valign='middle', size_hint_y=None, height=60)
        hdr.bind(size=lambda s, v: setattr(s, 'text_size', v))
        def _draw_hdr(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(hc[0], hc[1], hc[2], 0.9)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(12, 12)] * 4)
                Color(0.09, 0.09, 0.12, 1)
                RoundedRectangle(pos=(w.x + 2, w.y + 2), size=(w.width - 4, w.height - 4), radius=[(10, 10)] * 4)
        hdr.bind(pos=_draw_hdr, size=_draw_hdr)
        card.add_widget(hdr)
        body = BoxLayout(orientation='vertical', size_hint_y=None, spacing=8)
        body.bind(minimum_height=body.setter('height'))
        card.add_widget(body)
        return card, body

    def _labeled_field(self, label_text, hint="0.0", init=""):
        """Поле ввода: подпись сверху, рабочее поле в скруглённой рамке-обёртке."""
        box = BoxLayout(orientation='vertical', spacing=10, size_hint_y=None, height=150)
        lbl = Label(text=label_text, font_size='13sp', color=(0.8, 0.82, 0.9, 1), bold=True, size_hint_y=None, height=36, halign='center', valign='middle', shorten=False)
        lbl.bind(size=lambda s, v: setattr(s, 'text_size', (None, v[1])))
        # обёртка рисует скруглённую рамку, поле внутри — обычное рабочее
        wrap = BoxLayout(size_hint_y=None, height=104, padding=[4, 4, 4, 4])
        def _draw_wrap(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.4, 0.55, 0.85, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(14, 14)] * 4)
                Color(0.95, 0.95, 0.97, 1)
                RoundedRectangle(pos=(w.x + 3, w.y + 3), size=(w.width - 6, w.height - 6), radius=[(11, 11)] * 4)
        wrap.bind(pos=_draw_wrap, size=_draw_wrap)
        inp = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text=hint, text=init, input_type='number', input_filter='float',
                        multiline=False, font_size='26sp', halign='center')
        def _vcenter(inst, *a):
            lh = inst.line_height if inst.line_height else 30
            pad_top = max(4, (inst.height - lh) / 2.0)
            inst.padding = [6, pad_top, 6, 4]
        inp.bind(height=_vcenter, line_height=_vcenter, size=_vcenter)

        def _sel_all(inst, val):
            if val:
                from kivy.clock import Clock as _Ck
                _Ck.schedule_once(lambda dt: inst.select_all(), 0.05)
        inp.bind(focus=_sel_all)
        wrap.add_widget(inp)
        box.add_widget(lbl)
        box.add_widget(wrap)
        return box, inp

    def open_quick_add_creditor(self, parent_pop, client_idx):
        content = BoxLayout(orientation='vertical', spacing=15, padding=15)
        pop = TopMenuPopup(title="НОВЫЙ КРЕДИТОР", content=content, size_hint=(0.85, 0.5))
        in_n = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text="Имя (напр. ОЛЕГ)...", font_size='22sp', size_hint_y=None, height=90, multiline=False)

        def save_creditor(x):
            name = in_n.text.strip()
            if name:
                if getattr(pop, 'is_dismissing_flag', False): return
                pop.is_dismissing_flag = True
                app = App.get_running_app()
                if not app:
                    return
                snap = snapshot(app)
                app.clients.append({'name': name, 'debt': '0', 'is_creditor': True})
                ok, message = commit(app, snap)
                if not ok:
                    pop.is_dismissing_flag = False
                    self._stub_popup('ИСПОЛНИТЕЛЬ', message)
                    return
                self.refresh_list()
                pop.dismiss()
                _k = getattr(parent_pop, '_printer_kind', None)
                if _k:
                    self.safe_transition(parent_pop, self.show_printer_choice_menu, client_idx, _k, getattr(parent_pop, '_printer_prev', None))
                else:
                    self.safe_transition(parent_pop, self.show_client_choice_menu, client_idx, creditor_idx="unselected")

        btn_save = RoundedButton(text="ДОБАВИТЬ", bg_color=(0.2, 0.6, 0.4, 1), height=90, size_hint_y=None, bold=True)
        btn_save.bind(on_release=save_creditor)
        content.add_widget(in_n)
        content.add_widget(btn_save)
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ОТМЕНА"))
        pop.open()

    # ── 4.46 (16.12, Алексей): сначала «на чём печатаем», потом «кто печатает», потом цена ──
    def _order_menu_shell(self, idx, tag_text=None):
        app = App.get_running_app()
        c_name = app.clients[idx].get('name', '')
        _odate = getattr(self, '_order_date_override', None)
        content = BoxLayout(orientation='vertical', spacing=_sp(8), padding=[18, 6, 18, 16])
        pop = TopMenuPopup(title="", content=content, size_hint=(0.95, 0.92))
        pop.title_size = '1sp'
        pop.background = ''
        pop.background_color = GR_BG
        head = BoxLayout(orientation='vertical', size_hint_y=None, height=_sp(70), spacing=2)
        lbl_name = Label(text=f"[b]{c_name}[/b]", markup=True, font_size='28sp', color=GR_TEXT,
                         halign='center', valign='middle', shorten=True, shorten_from='right', size_hint_y=0.62)
        lbl_name.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        lbl_sub = Label(text=(f"Дописать в заказ за {_odate}" if _odate else "Новый заказ"),
                        font_size='15sp', color=((1, 0.84, 0.31, 1) if _odate else GR_SUB),
                        halign='center', valign='top', size_hint_y=0.38)
        lbl_sub.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        head.add_widget(lbl_name)
        head.add_widget(lbl_sub)
        content.add_widget(head)
        if tag_text:
            tag = BgLabel(text=tag_text, font_size='15sp', color=GR_TEXT, halign='center', valign='middle',
                          size_hint_y=None, height=_sp(34), radius=GR_RADIUS)
            tag.bg_color = list(GR_ACCENT)
            tag.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
            content.add_widget(tag)
        return pop, content

    def _order_menu_bottom(self, pop, content, prev_cb):
        row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=_sp(52))
        for txt, back in (("Назад", True), ("Закрыть", False)):
            b = RoundedButton(text=txt, bg_color=GR_PANEL, font_size='20sp', bold=True, size_hint_x=0.5, radius=GR_RADIUS)
            b.border_color = list(GR_BORDER)

            def _do(x, back=back):
                if getattr(pop, 'is_dismissing_flag', False): return
                pop.is_dismissing_flag = True
                pop.dismiss()
                if back and prev_cb: Clock.schedule_once(lambda dt: prev_cb(), 0.15)
            b.bind(on_release=_do)
            row.add_widget(b)
        content.add_widget(row)

    def _oleg_idx(self):
        app = App.get_running_app()
        for i, c in enumerate(app.clients):
            if c.get('is_creditor') and str(c.get('name', '')).strip().lower().startswith('олег'):
                return i
        return None

    def _mat_button(self, title, note, height=64, small=False):
        if small:
            b = RoundedButton(text=title, markup=True, font_size='15sp', size_hint=(0.45, None), height=_sp(40),
                              pos_hint={'center_x': 0.5}, radius=GR_RADIUS, bg_color=GR_PANEL)
            b.border_color = list(GR_BORDER)
            b.color = GR_SUB
            return b
        b = RoundedButton(text=f"[size=21sp][b]{title}[/b][/size]\n[size=14sp][color=#D6E4F5]{note}[/color][/size]",
                          markup=True, size_hint_y=None, height=_sp(height), radius=GR_RADIUS, bg_color=GR_ACCENT)
        b.halign = 'center'
        return b

    def show_client_choice_menu(self, idx, creditor_idx="unselected", prev_cb=None):
        """Шаг 1: на чём печатаем. creditor_idx задан (заказ из карточки печатника) — печатника не спрашиваем."""
        app = App.get_running_app()
        if not app:
            return
        has_fixed = creditor_idx != "unselected"
        self._mat_tag = None
        pop, content = self._order_menu_shell(idx)
        q = Label(text="На чём печатаем?", font_size='17sp', color=GR_SUB, size_hint_y=None, height=_sp(30))
        content.add_widget(q)
        me = lambda: self.show_client_choice_menu(idx, creditor_idx, prev_cb)

        if has_fixed:
            if creditor_idx is None:
                b_note = "печатаю сам"
            else:
                _n = app.clients[creditor_idx].get('name', '')
                b_note = (f"материал {_n} — метры не спишутся" if app.clients[creditor_idx].get('own_material')
                          else f"печатает {_n} — метры спишутся")
            b1 = self._mat_button("Банер (мой рулон)", b_note)
        else:
            b1 = self._mat_button("Банер у Олега", "мой рулон — метры спишутся")
        b2 = self._mat_button("Банер привёз я", "метры не спишутся")
        b3 = self._mat_button("Материал клиента", "метры не спишутся")
        b_sam = None if has_fixed else self._mat_button("Печатаю сам", "никому не плачу — всё в прибыль")
        b4 = self._mat_button("плёнка", "", small=True)

        def _go(kind):
            if getattr(pop, 'is_dismissing_flag', False): return
            self._mat_tag = 'privez' if kind == 'privez' else None
            if kind == 'sam':                  # 4.48: печатаю сам — сразу к цене, никому не плачу
                self._mat_tag = 'sam'
                self.safe_transition(pop, self.show_price_popup, idx, mode='client_material', via_malevich=False,
                                     creditor_idx=None, prev_cb=me)
                return
            if kind == 'banner':
                pr = creditor_idx if has_fixed else self._oleg_idx()
                if not has_fixed and pr is None:
                    self.safe_transition(pop, self.show_printer_choice_menu, idx, kind, me)
                    return
                self.safe_transition(pop, self.show_banner_color_menu, idx, via_malevich=(pr is not None),
                                     creditor_idx=pr, prev_cb=me)
                return
            if has_fixed:
                mode = 'plenka' if kind == 'plenka' else 'client_material'
                self.safe_transition(pop, self.show_price_popup, idx, mode=mode, via_malevich=(creditor_idx is not None),
                                     creditor_idx=creditor_idx, prev_cb=me)
                return
            self.safe_transition(pop, self.show_printer_choice_menu, idx, kind, me)

        b1.bind(on_release=lambda x: _go('banner'))
        b2.bind(on_release=lambda x: _go('privez'))
        b3.bind(on_release=lambda x: _go('cm'))
        b4.bind(on_release=lambda x: _go('plenka'))
        if b_sam is not None:
            b_sam.bind(on_release=lambda x: _go('sam'))
        for w in [b1, b2, b3] + ([b_sam] if b_sam is not None else []) + [Widget(size_hint_y=None, height=_sp(4)), b4, Widget()]:
            content.add_widget(w)
        self._order_menu_bottom(pop, content, prev_cb)
        pop.open()

    def show_printer_choice_menu(self, idx, kind, prev_cb=None):
        """Шаг 2: кто печатает (для «Банер привёз я», «Материал клиента», плёнки)."""
        app = App.get_running_app()
        if not app:
            return
        tags = {'privez': "Банер привёз я · метры не спишутся", 'cm': "Материал клиента · метры не спишутся",
                'plenka': "Плёнка", 'banner': "Банер (мой рулон)"}
        pop, content = self._order_menu_shell(idx, tags.get(kind, ''))
        content.add_widget(Label(text="Кто печатает?", font_size='17sp', color=GR_SUB, size_hint_y=None, height=_sp(30)))
        me = lambda: self.show_printer_choice_menu(idx, kind, prev_cb)
        grid = GridLayout(cols=1, spacing=_sp(7), size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        scroll = ScrollView()

        def _pick(pr):
            if getattr(pop, 'is_dismissing_flag', False): return
            self._mat_tag = 'privez' if kind == 'privez' else None
            if kind == 'banner':
                self.safe_transition(pop, self.show_banner_color_menu, idx, via_malevich=(pr is not None),
                                     creditor_idx=pr, prev_cb=me)
                return
            mode = 'plenka' if kind == 'plenka' else 'client_material'
            self.safe_transition(pop, self.show_price_popup, idx, mode=mode, via_malevich=(pr is not None),
                                 creditor_idx=pr, prev_cb=me)

        rows = [(i, app.clients[i].get('name', '')) for i, c in enumerate(app.clients) if c.get('is_creditor')]
        rows.append((None, "Печатаю сам"))
        for pr, name in rows:
            if pr is None:
                note = "никому не плачу, всё в прибыль"
            elif kind == 'plenka':
                note = ("его плёнка — плачу за печать" if app.clients[pr].get('own_material')
                        else "моя плёнка — метры спишутся")
            else:
                note = "плачу за печать"
            b = RoundedButton(text=f"[size=19sp][b]{name}[/b][/size]\n[size=13sp][color=#ADB5BF]{note}[/color][/size]",
                              markup=True, size_hint_y=None, height=_sp(56), radius=GR_RADIUS, bg_color=GR_PANEL)
            b.border_color = list(GR_BORDER)
            b.halign = 'left'
            b.padding = [_sp(16), 0]
            b.bind(size=lambda s_, v: setattr(s_, 'text_size', (v[0], None)))
            b.bind(on_release=lambda x, pr=pr: _pick(pr))
            grid.add_widget(b)
        b_add = RoundedButton(text="+ Добавить имя", font_size='14sp', size_hint=(0.6, None), height=_sp(36),
                              pos_hint={'center_x': 0.5}, radius=GR_RADIUS, bg_color=GR_BG)
        b_add.border_color = list(GR_BORDER)
        b_add.color = GR_SUB
        pop._printer_kind = kind
        pop._printer_prev = prev_cb
        b_add.bind(on_release=lambda x: self.open_quick_add_creditor(pop, idx))
        grid.add_widget(b_add)
        scroll.add_widget(grid)
        content.add_widget(scroll)
        self._order_menu_bottom(pop, content, prev_cb)
        pop.open()

    def show_client_choice_menu_old(self, idx, creditor_idx="unselected", prev_cb=None):
        """Прежнее окно «Новый заказ» (до 4.46). Не вызывается, оставлено для отката."""
        app = App.get_running_app()
        if not app:
            return
        c_name = app.clients[idx].get('name', '')
        _odate = getattr(self, '_order_date_override', None)
        content = BoxLayout(orientation='vertical', spacing=14, padding=[18, 6, 18, 16])
        pop = TopMenuPopup(title="", content=content, size_hint=(0.95, 0.92))
        pop.title_size = '1sp'
        pop.background = ''
        pop.background_color = GR_BG
        # шапка: имя клиента и подпись
        head = BoxLayout(orientation='vertical', size_hint_y=None, height=150, spacing=2, padding=[0, 14, 0, 0])
        lbl_name = Label(text=f"[b]{c_name}[/b]", markup=True, font_size='28sp', color=GR_TEXT,
                         halign='center', valign='middle', shorten=True, shorten_from='right',
                         size_hint_y=0.62)
        lbl_name.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        lbl_sub = Label(text=(f"Дописать в заказ за {_odate}" if _odate else "Новый заказ"),
                        font_size='16sp', color=((1, 0.84, 0.31, 1) if _odate else GR_SUB),
                        halign='center', valign='top', size_hint_y=0.38)
        lbl_sub.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        head.add_widget(lbl_name)
        head.add_widget(lbl_sub)
        content.add_widget(head)
        state = {'creditor_idx': creditor_idx}
        top_box = BoxLayout(orientation='vertical', spacing=14, size_hint_y=None, height=418)
        b_baner = RoundedButton(text="[size=26sp][b]Банер[/b][/size]", markup=True, height=150, size_hint_y=None, font_size='15sp', bold=True, radius=GR_RADIUS)
        b_plenka = RoundedButton(text="[size=26sp][b]Плёнка[/b][/size]", markup=True, height=110, size_hint_y=None, font_size='15sp', bold=True, radius=GR_RADIUS)
        b_cm = RoundedButton(text="[size=22sp][b]Материал клиента[/b][/size]", markup=True, height=130, size_hint_y=None, font_size='15sp', bold=True, radius=GR_RADIUS)
        top_box.add_widget(b_baner)
        top_box.add_widget(b_plenka)
        top_box.add_widget(b_cm)
        content.add_widget(top_box)
        source_box = BoxLayout(orientation='vertical', spacing=0, size_hint_y=None, height=170)
        def _draw_arrows_fn(w, direction):
            w.canvas.clear()
            if w.height < 5:
                return
            cx = w.x + w.width / 2.0
            cy = w.y + w.height / 2.0
            s = min(w.width * 0.20, 42)
            with w.canvas:
                Color(*GR_ACCENT)
                if direction == 'down':
                    Mesh(vertices=[cx-s*1.5,cy+s*0.9,0,0, cx+s*1.5,cy+s*0.9,0,0, cx,cy+s*0.1,0,0], indices=[0,1,2], mode='triangle_fan')
                    Mesh(vertices=[cx-s*1.5,cy+s*0.0,0,0, cx+s*1.5,cy+s*0.0,0,0, cx,cy-s*0.8,0,0], indices=[0,1,2], mode='triangle_fan')
                else:
                    Mesh(vertices=[cx-s*1.5,cy-s*0.1,0,0, cx+s*1.5,cy-s*0.1,0,0, cx,cy+s*0.7,0,0], indices=[0,1,2], mode='triangle_fan')
                    Mesh(vertices=[cx-s*1.5,cy-s*0.9,0,0, cx+s*1.5,cy-s*0.9,0,0, cx,cy-s*0.1,0,0], indices=[0,1,2], mode='triangle_fan')
        arrow_up_w = Widget(size_hint_y=None, height=0, opacity=0)
        arrow_up_w.bind(pos=lambda w,*a: _draw_arrows_fn(w,'up'), size=lambda w,*a: _draw_arrows_fn(w,'up'))
        source_frame = BoxLayout(size_hint_y=None, height=80, padding=[0,0,0,0])
        source_frame._show_border = False
        def _draw_frame(w, *a):
            w.canvas.before.clear()
            x, y, wd, h = w.x, w.y, w.width, w.height
            if wd < 4 or h < 4:
                return
            r = 16
            with w.canvas.before:
                if getattr(w, '_show_border', False):
                    Color(*GR_BORDER)
                    Line(points=[x, y + h / 2.0, x + wd * 0.18, y + h / 2.0], width=1.2)
                    Line(points=[x + wd * 0.82, y + h / 2.0, x + wd, y + h / 2.0], width=1.2)
        source_frame.bind(pos=_draw_frame, size=_draw_frame)
        lbl_source = BgLabel(text="", font_size='20sp', markup=True, halign='center', valign='middle', radius=GR_RADIUS)
        lbl_source.bind(size=lambda s,v: setattr(s,'text_size',v))
        source_frame.add_widget(lbl_source)
        arrow_down_w = Widget(size_hint_y=None, height=80)
        arrow_down_w.bind(pos=lambda w,*a: _draw_arrows_fn(w,'down'), size=lambda w,*a: _draw_arrows_fn(w,'down'))
        source_box.add_widget(arrow_up_w)
        source_box.add_widget(source_frame)
        source_box.add_widget(arrow_down_w)
        content.add_widget(source_box)
        scroll = ScrollView()
        creditors_grid = GridLayout(cols=1, spacing=15, size_hint_y=None)
        creditors_grid.bind(minimum_height=creditors_grid.setter('height'))
        creditor_btns = []
        anim_warning = Animation(bg_color=[0.4, 0.24, 0.06, 1], duration=1.2) + Animation(bg_color=[0.25, 0.14, 0.03, 1], duration=1.2)
        anim_warning.repeat = True
        anim_cred_btn = Animation(bg_color=[0.32, 0.2, 0.48, 1], duration=1.4) + Animation(bg_color=[0.22, 0.13, 0.36, 1], duration=1.4)
        anim_cred_btn.repeat = True
        anim_baner = Animation(bg_color=[0.12, 0.48, 0.88, 1], duration=0.8) + Animation(bg_color=[0.06, 0.28, 0.55, 1], duration=0.8)
        anim_baner.repeat = True
        anim_plenka = Animation(bg_color=[0.12, 0.55, 0.28, 1], duration=0.8) + Animation(bg_color=[0.06, 0.35, 0.18, 1], duration=0.8)
        anim_plenka.repeat = True
        anim_arrow = Animation(opacity=0.25, duration=0.7) + Animation(opacity=1.0, duration=0.7)
        anim_arrow.repeat = True

        def _his_mat(c_idx):
            return c_idx is not None and bool(app.clients[c_idx].get('own_material'))

        def _who_note(c_idx):
            """Подпись под кнопкой печатника: чей материал (16.12 — чтобы было понятно)."""
            if c_idx is None:
                return "на моём рулоне"
            return "на своём материале" if _his_mat(c_idx) else "на моём банере"

        def _small(t):
            return f"\n[color=#C9D6E8]{t}[/color]"

        def update_selection():
            is_selected = state['creditor_idx'] != "unselected"
            if is_selected:
                Animation.cancel_all(lbl_source)
                Animation.cancel_all(arrow_down_w)
                Animation.cancel_all(arrow_up_w)
                source_frame._show_border = False
                _draw_frame(source_frame)
                arrow_down_w.opacity = 0
                arrow_down_w.height = 0
                arrow_up_w.height = 65
                arrow_up_w.opacity = 1
                anim_arrow.start(arrow_up_w)
                source_box.height = 145
                lbl_source.bg_color = list(GR_PANEL)
                _ci = state['creditor_idx']
                if _ci is None:
                    cr_disp = "сам"
                    b_note = "мой рулон — метры спишутся"
                else:
                    cr_disp = app.clients[_ci].get('name', '')
                    b_note = (f"материал {cr_disp} — метры не спишутся" if _his_mat(_ci)
                              else f"мой рулон, печатает {cr_disp} — метры спишутся")
                lbl_source.text = (f"[color=#ADB5BF]Печатает:[/color] [color=#FFFFFF][b]{cr_disp}[/b][/color]"
                                   f"  [color=#ADB5BF]({_who_note(_ci)})[/color]")
                b_baner.text = "[size=26sp][b]Банер[/b][/size]" + _small(b_note)
                b_plenka.text = "[size=26sp][b]Плёнка[/b][/size]"
                b_cm.text = "[size=22sp][b]Материал клиента[/b][/size]" + _small("метры не списываются")
                b_baner.color = GR_TEXT
                b_plenka.color = GR_TEXT
                b_cm.color = GR_TEXT
                b_baner.bg_color = list(GR_ACCENT)
                b_plenka.bg_color = list(GR_ACCENT)
                b_cm.bg_color = list(GR_ACCENT)
            else:
                Animation.cancel_all(b_baner)
                Animation.cancel_all(b_plenka)
                Animation.cancel_all(b_cm)
                Animation.cancel_all(arrow_down_w)
                Animation.cancel_all(arrow_up_w)
                b_baner.bg_color = list(GR_ACCENT_DIM)
                b_plenka.bg_color = list(GR_ACCENT_DIM)
                b_cm.bg_color = list(GR_ACCENT_DIM)
                b_baner.color = (0.55, 0.64, 0.76, 1)
                b_plenka.color = (0.55, 0.64, 0.76, 1)
                b_cm.color = (0.55, 0.64, 0.76, 1)
                source_frame._show_border = True
                _draw_frame(source_frame)
                arrow_up_w.height = 0
                arrow_up_w.opacity = 0
                arrow_down_w.height = 80
                arrow_down_w.opacity = 1
                source_box.height = 170
                _draw_arrows_fn(arrow_down_w, 'down')
                anim_arrow.start(arrow_down_w)
                lbl_source.bg_color = [0, 0, 0, 0]
                lbl_source.text = "[color=#FFFFFF][b]Кто печатает? Выбери ниже[/b][/color]"
                b_baner.text = "[size=26sp][b]Банер[/b][/size]"
                b_plenka.text = "[size=26sp][b]Плёнка[/b][/size]"
                b_cm.text = "[size=22sp][b]Материал клиента[/b][/size]"
            for b, c_idx in creditor_btns:
                Animation.cancel_all(b)
                if c_idx is None:          # «Печатаю сам» виден всегда (раньше — только после выбора исполнителя)
                    b.height = 130
                    b.opacity = 1
                if state['creditor_idx'] == c_idx:
                    b.bg_color = list(GR_ACCENT)
                    b.border_color = [0, 0, 0, 0]
                else:
                    b.bg_color = list(GR_PANEL)
                    b.border_color = list(GR_BORDER)
                b.text = f"[size=22sp][b]{b.base_text}[/b][/size]" + _small(_who_note(c_idx))
            if is_selected:
                btn_add.height = 96          # «+ Добавить имя» видна всегда
                btn_add.opacity = 1
                spacer_add.height = 18
                mid_arrow_w.height = 55
                mid_arrow_w.opacity = 1
                anim_arrow.start(mid_arrow_w)
            else:
                btn_add.height = 96
                btn_add.opacity = 1
                spacer_add.height = 25
                Animation.cancel_all(mid_arrow_w)
                mid_arrow_w.height = 0
                mid_arrow_w.opacity = 0

        def on_creditor_select(instance, c_idx):
            state['creditor_idx'] = c_idx
            update_selection()

        m_indices = [i for i, c in enumerate(app.clients) if c.get('is_creditor')]
        for i in m_indices:
            name = app.clients[i].get('name', '')
            c_box = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=130)
            btn_c = RoundedButton(markup=True, size_hint_x=0.78, font_size='15sp', radius=GR_RADIUS, bg_color=GR_PANEL)
            btn_c.halign = 'left'
            btn_c.padding = [24, 0]
            btn_c.base_text = name
            btn_c.bind(on_release=lambda x, c_idx=i: on_creditor_select(x, c_idx))
            creditor_btns.append((btn_c, i))
            btn_edit = EditButton(text="", bg_color=GR_PANEL, size_hint_x=0.22, radius=GR_RADIUS)
            btn_edit.border_color = list(GR_BORDER)
            def do_edit(x, c_idx=i):
                if getattr(pop, 'is_dismissing_flag', False): return
                pop.is_dismissing_flag = True
                pop.dismiss()
                Clock.schedule_once(lambda dt: self.show_creditor_edit_popup(c_idx), 0.15)
            btn_edit.bind(on_release=do_edit)
            c_box.add_widget(btn_c)
            c_box.add_widget(btn_edit)
            creditors_grid.add_widget(c_box)

        mid_arrow_w = Widget(size_hint_y=None, height=0, opacity=0)
        mid_arrow_w.bind(pos=lambda w,*a: _draw_arrows_fn(w, 'down'), size=lambda w,*a: _draw_arrows_fn(w, 'down'))
        creditors_grid.add_widget(mid_arrow_w)

        btn_svoy = RoundedButton(markup=True, height=0, size_hint_y=None, font_size='15sp', opacity=0, radius=GR_RADIUS, bg_color=GR_PANEL)
        btn_svoy.base_text = "Печатаю сам"
        btn_svoy.bind(on_release=lambda x: on_creditor_select(x, None))
        creditor_btns.append((btn_svoy, None))
        creditors_grid.add_widget(btn_svoy)

        spacer_add = Widget(size_hint_y=None, height=25)
        creditors_grid.add_widget(spacer_add)

        btn_add = RoundedButton(text="+ Добавить имя", bg_color=GR_BG, height=96, size_hint_y=None, bold=True, font_size='21sp', radius=GR_RADIUS)
        btn_add.border_color = list(GR_ACCENT)
        def on_add_click(x):
            Animation.cancel_all(lbl_source); Animation.cancel_all(b_baner); Animation.cancel_all(b_plenka); Animation.cancel_all(b_cm)
            for b, _ in creditor_btns: Animation.cancel_all(b)
            self.open_quick_add_creditor(pop, idx)
        btn_add.bind(on_release=on_add_click)
        creditors_grid.add_widget(btn_add)

        update_selection()
        scroll.add_widget(creditors_grid)
        content.add_widget(scroll)
        bottom_row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=96, padding=[0, 0, 0, 0])
        btn_back_nav = RoundedButton(text="Назад", bg_color=GR_PANEL, font_size='21sp', bold=True, size_hint_x=0.5, radius=GR_RADIUS)
        btn_back_nav.border_color = list(GR_BORDER)
        def _do_back_nav(x):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            Animation.cancel_all(lbl_source); Animation.cancel_all(b_baner); Animation.cancel_all(b_plenka); Animation.cancel_all(b_cm)
            for b, _ in creditor_btns: Animation.cancel_all(b)
            pop.dismiss()
            if prev_cb: Clock.schedule_once(lambda dt: prev_cb(), 0.15)
        btn_back_nav.bind(on_release=_do_back_nav)
        btn_close_nav = RoundedButton(text="Закрыть", bg_color=GR_PANEL, font_size='21sp', bold=True, size_hint_x=0.5, radius=GR_RADIUS)
        btn_close_nav.border_color = list(GR_BORDER)
        def _do_close_nav(x):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            Animation.cancel_all(lbl_source); Animation.cancel_all(b_baner); Animation.cancel_all(b_plenka); Animation.cancel_all(b_cm)
            for b, _ in creditor_btns: Animation.cancel_all(b)
            pop.dismiss()
        btn_close_nav.bind(on_release=_do_close_nav)
        bottom_row.add_widget(btn_back_nav)
        bottom_row.add_widget(btn_close_nav)
        content.add_widget(bottom_row)

        def on_baner_click(x):
            if state['creditor_idx'] == "unselected": return
            self.safe_transition(pop, self.show_banner_color_menu, idx, via_malevich=(state['creditor_idx'] is not None), creditor_idx=state['creditor_idx'], prev_cb=lambda p=None: self.show_client_choice_menu(idx, creditor_idx=state['creditor_idx'], prev_cb=p))

        def on_plenka_click(x):
            if state['creditor_idx'] == "unselected": return
            self.safe_transition(pop, self.show_price_popup, idx, mode="plenka", via_malevich=(state['creditor_idx'] is not None), creditor_idx=state['creditor_idx'], prev_cb=lambda p=None: self.show_client_choice_menu(idx, creditor_idx=state['creditor_idx'], prev_cb=p))

        def on_cm_click(x):
            # Материал клиента: только печать — рулон/плёнку не гасит, метры не списывает
            if state['creditor_idx'] == "unselected": return
            self.safe_transition(pop, self.show_price_popup, idx, mode="client_material", via_malevich=(state['creditor_idx'] is not None), creditor_idx=state['creditor_idx'], prev_cb=lambda p=None: self.show_client_choice_menu(idx, creditor_idx=state['creditor_idx'], prev_cb=p))

        b_baner.bind(on_release=on_baner_click)
        b_plenka.bind(on_release=on_plenka_click)
        b_cm.bind(on_release=on_cm_click)

        def stop_animations(*args):
            Animation.cancel_all(lbl_source)
            Animation.cancel_all(arrow_up_w)
            Animation.cancel_all(arrow_down_w)
            Animation.cancel_all(mid_arrow_w)
            Animation.cancel_all(b_baner)
            Animation.cancel_all(b_plenka)
            Animation.cancel_all(b_cm)
            for b, _ in creditor_btns:
                Animation.cancel_all(b)
        pop.bind(on_dismiss=stop_animations)
        pop.open()

    def show_banner_color_menu(self, idx, via_malevich=False, creditor_idx=None, prev_cb=None):
        app = App.get_running_app()
        if not app:
            return
        c_name = app.clients[idx].get('name', '').upper()
        cr_name = app.clients[creditor_idx].get('name', '').upper() if creditor_idx is not None else "МАЛЕВИЧ"
        pop = AppPopup(title=f"{cr_name} -> {c_name} -> БАНЕР" if via_malevich else f"{c_name} -> БАНЕР", content=BoxLayout(orientation='vertical', spacing=10, padding=15), size_hint=(0.9, 0.6))
        b_w = RoundedButton(text="БЕЛЫЙ", bg_color=(0.95, 0.95, 0.95, 1), color=(0,0,0,1), height=110, size_hint_y=None, font_size='20sp', bold=True)
        b_w.bind(on_release=lambda x: self.safe_transition(pop, self.show_price_popup, idx, mode="banner_white", via_malevich=via_malevich, creditor_idx=creditor_idx, prev_cb=lambda p=prev_cb: self.show_banner_color_menu(idx, via_malevich, creditor_idx, p)))
        b_b = RoundedButton(text="ЧЕРНЫЙ", bg_color=(0.1, 0.1, 0.1, 1), color=(1,1,1,1), height=110, size_hint_y=None, font_size='20sp', bold=True)
        b_b.bind(on_release=lambda x: self.safe_transition(pop, self.show_price_popup, idx, mode="banner_black", via_malevich=via_malevich, creditor_idx=creditor_idx, prev_cb=lambda p=prev_cb: self.show_banner_color_menu(idx, via_malevich, creditor_idx, p)))
        for w in (b_w, b_b, Widget(), self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ")): pop.content.add_widget(w)
        pop.open()

    def show_price_popup(self, idx, mode="banner_white", via_malevich=False, creditor_idx=None, prev_cb=None):
        app = App.get_running_app()
        if not app:
            return
        scroll = ScrollView()
        self.price_popup_content = BoxLayout(orientation='vertical', spacing=15, padding=20, size_hint_y=None)
        self.price_popup_content.bind(minimum_height=self.price_popup_content.setter('height'))
        self.price_grid = GridLayout(cols=2, spacing=12, size_hint_y=None, height=220)
        self.in_p = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), text=str(app.prices[0] if "banner" in mode else app.plenka_prices[0]), hint_text="Цена...", input_type='number', input_filter='float', multiline=False, font_size='32sp', halign='center', size_hint_y=None, height=110)
        self.build_price_grid(mode)
        titles = {"client_material": "ЦЕНА ПЕЧАТИ (МАТЕРИАЛ КЛИЕНТА)", "banner_white": "ВЫБОР ЦЕНЫ (БЕЛЫЙ БАНЕР)", "banner_black": "ВЫБОР ЦЕНЫ (ЧЕРНЫЙ БАНЕР)", "malevich_banner": "МАЛЕВИЧ: ВЫБОР ЦЕНЫ БАНЕРА", "malevich_plenka_gloss": "МАЛЕВИЧ: ПЛЕНКА ГЛЯНЕЦ", "malevich_plenka_matte": "МАЛЕВИЧ: ПЛЕНКА МАТОВАЯ"}
        if mode == "client_material" and getattr(self, '_mat_tag', None) == 'privez':
            titles["client_material"] = "ЦЕНА ПЕЧАТИ (БАНЕР ПРИВЁЗ Я)"
        if mode == "client_material" and getattr(self, '_mat_tag', None) == 'sam':
            titles["client_material"] = "ЦЕНА (ПЕЧАТАЮ САМ)"
        pop = AppPopup(title=titles.get(mode, "ВЫБОР ЦЕНЫ (ПЛЕНКА)"), content=scroll, size_hint=(0.9, 0.85))
        btn_next = RoundedButton(text="ДАЛЕЕ >>>", bg_color=(0.2, 0.65, 0.42, 1), height=135, size_hint_y=None, bold=True, font_size='26sp')

        def on_next(instance):
            if self.in_p.text.strip():
                self.safe_transition(pop, self.show_simple_calc, idx, safe_float(self.in_p.text), mode=mode, via_malevich=via_malevich, creditor_idx=creditor_idx, prev_cb=lambda p=prev_cb: self.show_price_popup(idx, mode, via_malevich, creditor_idx, p))

        btn_next.bind(on_release=on_next)
        _price_hint = Label(text="[b][color=#FFD54F]ВЫБРАННАЯ ЦЕНА\n(можно изменить вручную)[/color][/b]", markup=True, size_hint_y=None, height=60, font_size='18sp', halign='center', valign='middle')
        _price_hint.bind(size=lambda s, v: setattr(s, 'text_size', v))
        for w in (self.price_grid, _price_hint, self.in_p, Widget(size_hint_y=None, height=18), btn_next, Widget(size_hint_y=None, height=10), self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ"), Label(text="* Зажмите кнопку цены подольше,\nчтобы изменить её шаблон", color=(0.7,0.7,0.7,1), font_size='14sp', halign='center', size_hint_y=None, height=50), Widget(size_hint_y=None, height=400)): self.price_popup_content.add_widget(w)
        scroll.add_widget(self.price_popup_content); pop.open()

    def build_price_grid(self, mode):
        self.price_grid.clear_widgets()
        app = App.get_running_app()
        if not app:
            return
        prices = app.prices if "banner" in mode else app.plenka_prices
        bg = (0.1, 0.45, 0.85, 1) if mode == "malevich_banner" else (0.1, 0.4, 0.7, 1) if mode == "banner_white" else (0.2, 0.2, 0.2, 1) if "banner" in mode else (0.15, 0.6, 0.35, 1) if "gloss" in mode else (0.11, 0.48, 0.28, 1) if "matte" in mode else (0.12, 0.5, 0.3, 1)
        for i, p in enumerate(prices):
            btn = RoundedButton(text=str(p), bg_color=bg, font_size='24sp', bold=True)
            btn.bind(on_release=lambda x, val=p: setattr(self.in_p, 'text', str(val)), on_long_press=lambda x, b_idx=i, c_val=p: self.open_quick_price_edit(b_idx, c_val, mode))
            self.price_grid.add_widget(btn)

    def open_quick_price_edit(self, btn_idx, current_value, mode):
        app = App.get_running_app()
        if not app:
            return
        content = BoxLayout(orientation='vertical', padding=20, spacing=25)
        pop = TopMenuPopup(title=f"ИЗМЕНИТЬ ЦЕНУ {btn_idx + 1}", content=content, size_hint=(0.9, 0.58))
        ti = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), text=str(current_value), input_type='number', input_filter='int', multiline=False, font_size='26sp', halign='center', size_hint_y=None, height=110, padding=[10, 25, 10, 10])

        def save_price(x):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            snap = snapshot(app)
            (app.prices if "banner" in mode else app.plenka_prices)[btn_idx] = ti.text.strip() or "0"
            ok, message = commit(app, snap)
            if not ok:
                pop.is_dismissing_flag = False
                self._stub_popup('ЦЕНА', message)
                return
            self.build_price_grid(mode); pop.dismiss()

        btn_save = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.6, 0.4, 1), size_hint_y=None, height=100, font_size='20sp', bold=True)
        btn_save.bind(on_release=save_price)
        for w in (Label(text="Введите новое значение кнопки:", font_size='18sp'), ti, Widget(size_hint_y=None, height=5), btn_save, self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ")): content.add_widget(w)
        pop.open()

    def show_simple_calc(self, idx, price, mode="banner_white", via_malevich=False, creditor_idx=None, prev_cb=None):
        app = App.get_running_app()
        if not app:
            return
        calc_client = app.clients[idx]
        calc_creditor = app.clients[creditor_idx] if creditor_idx is not None else None

        def resolve_targets():
            nonlocal idx, creditor_idx
            targets = [i for i, c in enumerate(app.clients) if c is calc_client]
            creditors = [i for i, c in enumerate(app.clients) if c is calc_creditor]
            if len(targets) != 1 or (calc_creditor is not None and len(creditors) != 1):
                self._stub_popup('ЗАКАЗ', 'Клиент или исполнитель удалён. Откройте расчёт заново')
                return False
            idx = targets[0]
            creditor_idx = creditors[0] if creditors else None
            return True

        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=15, padding=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        c_name = app.clients[idx].get('name', '').upper()
        cr_name = app.clients[creditor_idx].get('name', '').upper() if creditor_idx is not None else "КРЕДИТОРА"
        self.current_calc_price, self.current_calc_mode = float(price), mode
        descs = {"client_material": "МАТ. КЛИЕНТА", "banner_white": "БЕЛЫЙ БАНЕР", "banner_black": "ЧЕРНЫЙ БАНЕР", "malevich_banner": "БАНЕР", "plenka_gloss": "ПЛЕНКА ГЛЯНЕЦ", "plenka_matte": "ПЛЕНКА МАТОВАЯ"}
        badges = {"client_material": "М-КЛ", "banner_white": "Б-БАН", "banner_black": "Ч-БАН", "malevich_banner": "БАН", "plenka_gloss": "П-ГЛ", "plenka_matte": "П-МТ"}
        if getattr(self, '_mat_tag', None) == 'privez':
            descs["client_material"] = "БАНЕР ПРИВЁЗ Я"
            badges["client_material"] = "ПРИВ"
        elif getattr(self, '_mat_tag', None) == 'sam':
            descs["client_material"] = "ПЕЧАТАЮ САМ"
            badges["client_material"] = "САМ"
        bgs = {"client_material": (0.45, 0.32, 0.12, 1), "banner_white": (0.05, 0.3, 0.65, 1), "banner_black": (0.15, 0.15, 0.15, 1), "malevich_banner": (0.1, 0.45, 0.85, 1), "plenka_gloss": (0.15, 0.6, 0.35, 1), "plenka_matte": (0.11, 0.48, 0.28, 1)}
        _is_creditor_client = app.clients[idx].get('is_creditor')
        _show_print_cost = via_malevich and not _is_creditor_client

        # ── СЕКЦИЯ: КЛИЕНТ / ПРИНТЕР (обе строки одинаковым шрифтом) ──
        card_client = BoxLayout(orientation='vertical', size_hint_y=None, padding=[14, 26, 14, 26], spacing=18)
        card_client.bind(minimum_height=card_client.setter('height'))
        def _draw_client(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.3, 0.5, 0.8, 0.55)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(18, 18)] * 4)
                Color(0.11, 0.11, 0.14, 1)
                RoundedRectangle(pos=(w.x + 3, w.y + 3), size=(w.width - 6, w.height - 6), radius=[(15, 15)] * 4)
        card_client.bind(pos=_draw_client, size=_draw_client)
        lbl_cl1 = Label(text=f"[size=16sp][color=#7FB0FF]КЛИЕНТ:[/color][/size]  [size=21sp][b][color=#FFFFFF]{c_name}[/color][/b][/size]", markup=True, size_hint_y=None, height=54, halign='center', valign='middle', shorten=False)
        lbl_cl1.bind(size=lambda s, v: setattr(s, 'text_size', (None, v[1])))
        card_client.add_widget(lbl_cl1)
        _odate = getattr(self, '_order_date_override', None)
        if _odate:
            lbl_odate = Label(text=f"[size=18sp][b][color=#FFD54F]ДОПИСЬ В ЗАКАЗ ЗА {_odate}[/color][/b][/size]", markup=True, size_hint_y=None, height=44, halign='center', valign='middle')
            lbl_odate.bind(size=lambda s, v: setattr(s, 'text_size', (None, v[1])))
            card_client.add_widget(lbl_odate)
        if via_malevich:
            lbl_cl2 = Label(text=f"[size=16sp][color=#FFD54F]печать через:[/color][/size]  [size=21sp][b][color=#FFFFFF]{cr_name}[/color][/b][/size]", markup=True, size_hint_y=None, height=54, halign='center', valign='middle', shorten=False)
            lbl_cl2.bind(size=lambda s, v: setattr(s, 'text_size', (None, v[1])))
            card_client.add_widget(lbl_cl2)
        # Файл печати: по умолчанию этот заказ — отдельный файл (все его позиции раскладываются вместе).
        # Кнопка «ОДНИМ ФАЙЛОМ С ПРЕДЫДУЩИМ» — печатается вместе с последним сохранённым заказом за сегодня.
        self._calc_file_with = None
        self._calc_file_id = uuid.uuid4().hex
        _own_fid = self._calc_file_id
        if via_malevich and mode in ('banner_white', 'banner_black', 'plenka', 'plenka_gloss', 'plenka_matte') \
                and not app.clients[idx].get('is_creditor'):
            btn_file = RoundedButton(text="ОДНИМ ФАЙЛОМ С ПРЕДЫДУЩИМ: нет", bg_color=(0.2, 0.23, 0.29, 1), bold=True,
                                     font_size='17sp', radius=12, size_hint_y=None, height=_sp(46))

            def _toggle_file(*a):
                if self._calc_file_id != _own_fid:            # был «вместе» → снова отдельно
                    self._calc_file_id = _own_fid
                    btn_file.text = "ОДНИМ ФАЙЛОМ С ПРЕДЫДУЩИМ: нет"
                    btn_file.bg_color = (0.2, 0.23, 0.29, 1)
                    return
                today = datetime.now().strftime("%d.%m.%y")
                last, last_name = None, ''
                for oc in app.clients:
                    if oc.get('is_creditor'):
                        continue
                    for h in oc.get('history', []):
                        if h.get('file_id') and h.get('file_id') != _own_fid and str(h.get('date', ''))[:8] == today:
                            if last is None or safe_float(h.get('file_ts')) >= safe_float(last.get('file_ts')):
                                last, last_name = h, oc.get('name', '')
                if last is None:
                    self._stub_popup('ФАЙЛ', 'Сегодня ещё нет заказов через исполнителя — этот будет первым файлом.')
                    return
                self._calc_file_id = last['file_id']
                btn_file.text = f"ОДНИМ ФАЙЛОМ С: {last_name.upper()}"
                btn_file.bg_color = (0.16, 0.45, 0.32, 1)
            btn_file.bind(on_release=_toggle_file)
            card_client.add_widget(btn_file)

        # ── СЕКЦИЯ: МАТЕРИАЛ ──
        card_mat, body_mat = self._calc_section("МАТЕРИАЛ", accent=(0.55, 0.4, 0.75), title_color="#C0A0FF")
        header_banner = RoundedButton(text=f"{descs.get(mode, 'ПЛЕНКА')} {format_num_simple(self.current_calc_price)} р/м2", font_size='19sp', halign='center', bg_color=bgs.get(mode, (0.08, 0.4, 0.25, 1)), size_hint_y=None, height=62, radius=12, bold=True)
        body_mat.add_widget(header_banner)

        # ── СЕКЦИЯ: РАЗМЕРЫ (поля в ряд) ──
        card_size, body_size = self._calc_section("РАЗМЕРЫ И КОЛИЧЕСТВО", accent=(0.85, 0.6, 0.25), title_color="#FFCB66")
        body_size.add_widget(Widget(size_hint_y=None, height=12))
        size_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=150)
        f_l, in_l = self._labeled_field("ДЛИНА, м", "0.0")
        f_w, in_w = self._labeled_field("ШИРИНА, м", "0.0")
        f_c, in_c = self._labeled_field("КОЛ-ВО, шт", "1", "1")
        size_row.add_widget(f_l); size_row.add_widget(f_w); size_row.add_widget(f_c)
        body_size.add_widget(size_row)

        # ── СЕКЦИЯ: РАСЧЁТ ──
        card_calc, body_calc = self._calc_section("ФИНАНСОВЫЙ РАСЧЁТ", accent=(0.85, 0.35, 0.3), title_color="#FF8577")
        if _show_print_cost:
            r_cost, in_cost = self.cr_calc_row(f"{cr_name} (р/м2):", "55"); in_cost.text = app.print_cost
            body_calc.add_widget(r_cost)
            res = Label(text="", markup=True, font_size='1sp', size_hint_y=None, height=0, opacity=0)
            cost_res = res
            profit_res = Label(text="", markup=True, font_size='1sp', size_hint_y=None, height=0, opacity=0)
        else:
            r_cost, in_cost = self.cr_calc_row("СЕБЕСТ. (р/м2):", "55"); in_cost.text = app.print_cost
            res = Label(text="[b]КЛИЕНТ: 0 руб[/b]", markup=True, font_size='24sp', bold=True, color=(0.4, 1, 0.5, 1), size_hint_y=None, height=54, halign='center', valign='middle', shorten=True, shorten_from='right')
            res.bind(size=lambda s, v: setattr(s, 'text_size', (v[0], None)))
            body_calc.add_widget(res)
            cost_res = Label(text="", markup=True, font_size='17sp', size_hint_y=None, height=0, opacity=0)
            profit_res = Label(text="", markup=True, font_size='21sp', size_hint_y=None, height=0, opacity=0)

        pending_cost_save = [None]

        def recalculate_total(*a):
            l, w, c, cost = safe_float(in_l.text), safe_float(in_w.text), safe_float(in_c.text, 1), safe_float(in_cost.text)
            client_pay = l * w * self.current_calc_price * c
            print_pay = l * w * cost * c
            if not _show_print_cost:
                res.text = f"[b]КЛИЕНТ: {rub(client_pay)} руб[/b]"
            app.print_cost = str(cost)
            if pending_cost_save[0] is not None:
                pending_cost_save[0].cancel()
            pending_cost_save[0] = Clock.schedule_once(save_cost_later, 1.5)

        def save_cost_later(dt):
            pending_cost_save[0] = None
            try:
                if app.save_data() is not True:
                    raise OSError('Сохранение не подтверждено')
            except Exception as exc:
                self._stub_popup('СТОИМОСТЬ ПЕЧАТИ', 'Не сохранено: ' + str(exc))

        for inp in (in_l, in_w, in_c, in_cost): inp.bind(text=recalculate_total)
        # ↵ на клавиатуре: длина → ширина → кол-во → клавиатура убирается (кнопки ЗАПИСАТЬ/ДОБАВИТЬ видны)
        def _next(src, dst):
            src.multiline = False
            src.bind(on_text_validate=lambda *a: Clock.schedule_once(lambda dt: setattr(dst, 'focus', True), 0.05)
                     if dst is not None else setattr(src, 'focus', False))
        _next(in_l, in_w); _next(in_w, in_c); _next(in_c, None)
        pop, btn_box = AppPopup(title="", content=scroll, size_hint=(0.9, 0.9)), BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=140)
        btn_s = RoundedButton(text="ЗАПИСАТЬ\nВ ДОЛГ", bg_color=(0.2, 0.6, 0.4, 1), bold=True, size_hint_x=0.5, font_size='16sp')
        btn_add = RoundedButton(text="ДОБАВИТЬ", bg_color=(0.1, 0.4, 0.8, 1), bold=True, size_hint_x=0.5, font_size='18sp')
        btn_box.add_widget(btn_s); btn_box.add_widget(btn_add)
        hint_add_material = Label(text="* Зажмите [b]ДОБАВИТЬ[/b] подольше, чтобы сменить материал/цену", markup=True, color=(0.7,0.7,0.7,1), font_size='13sp', halign='center', size_hint_y=None, height=45)
        btn_dop = RoundedButton(text="+ ДОПОБРАБОТКА", markup=True, bg_color=(0.55, 0.35, 0.7, 1), bold=True, size_hint_y=None, height=110, font_size='17sp')
        self.order_total_accumulator, self.raw_history_lines, self.history_counter = 0.0, [], 0
        last_add_click_ts = [0.0]
        total_box = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=140)
        btn_total_order = RoundedButton(text="СУММА ЗАКАЗА:\n0 руб", bg_color=(0.5, 0.0, 0.0, 1), size_hint_x=0.6, font_size='18sp', bold=True)
        btn_undo = CancelButton(text="ОТМЕНА ШАГА", bg_color=(0.7, 0.2, 0.2, 1), size_hint_x=0.4, font_size='14sp', bold=True)
        total_box.add_widget(btn_total_order); total_box.add_widget(btn_undo)
        history_header = Label(text="[b]--- ТЕКУЩИЙ ЗАКАЗ ---[/b]", markup=True, font_size='16sp', color=(1, 1, 1, 1), size_hint_y=None, height=35)
        history_layout = BoxLayout(orientation='vertical', spacing=15, size_hint_y=None)
        history_layout.bind(minimum_height=history_layout.setter('height'))
        empty_placeholder = Label(text="Пока пусто.\nЗаполните размеры и нажмите ДОБАВИТЬ", halign='center', valign='middle', font_size='15sp', color=(0.6, 0.6, 0.6, 1), size_hint_y=None, height=70)
        empty_placeholder.bind(size=lambda s, v: setattr(s, 'text_size', v))
        history_layout.add_widget(empty_placeholder)

        def flash_btn(btn, ok=True, msg=None):
            old_t, old_c = btn.text, list(btn.bg_color)
            btn.text = msg or ("OK" if ok else "ОШИБКА")
            btn.bg_color = [0.1, 0.8, 0.1, 1] if ok else [0.9, 0.15, 0.15, 1]
            Clock.schedule_once(lambda dt: (setattr(btn, 'text', old_t), setattr(btn, 'bg_color', old_c)), 1.2)

        last_undo_ts = [0.0]

        def drop_last_line():
            last = self.raw_history_lines.pop()
            self.order_total_accumulator = round(self.order_total_accumulator - safe_float(last['sum']), 2)
            btn_total_order.text = f"СУММА ЗАКАЗА:\n{rub(self.order_total_accumulator)} руб"
            if history_layout.children:
                history_layout.remove_widget(history_layout.children[0])
            if not self.raw_history_lines and empty_placeholder.parent is None:
                history_layout.add_widget(empty_placeholder)

        def on_undo_clicked(instance):
            if not self.raw_history_lines:
                return
            now_ts = time.time()
            if now_ts - last_undo_ts[0] < 0.8:   # случайное двойное нажатие — один шаг
                return
            last_undo_ts[0] = now_ts
            last = self.raw_history_lines[-1]
            oid = last.get('oid')
            matches = [(c, h) for c in app.clients for h in c.get('history', [])
                       if oid and h.get('oid') == oid]
            archived = [1 for c in app.clients for h in c.get('archived_history', [])
                        if oid and h.get('oid') == oid]
            if len(matches) > 1 or (matches and archived):
                self._stub_popup("ОТМЕНА ШАГА", 'Заказ записан несколько раз: требуется проверка. Данные не изменены')
                return
            if not matches:
                if archived:
                    self._stub_popup("ОТМЕНА ШАГА", 'Заказ уже в архиве (история очищена). Отменить его нельзя')
                    return
                drop_last_line()
                self._stub_popup("ОТМЕНА ШАГА", 'Заказ уже удалён. Строка убрана, долги не менялись')
                return
            ok, message = reverse_order(app, *matches[0])
            if not ok:
                self._stub_popup("ОТМЕНА ШАГА", message)
                return
            drop_last_line()
            self.refresh_list()
            flash_btn(instance, ok=True, msg="ОТМЕНЕНО")

        btn_undo.bind(on_release=on_undo_clicked)

        def on_add_to_debt_clicked(instance):
            if not resolve_targets():
                return
            now_ts = time.time()
            if now_ts - last_add_click_ts[0] < 0.6:
                return
            last_add_click_ts[0] = now_ts
            if not in_l.text or not in_w.text:
                flash_btn(instance, ok=False, msg="ВВЕДИТЕ\nРАЗМЕР")
                return
            try:
                l_v, w_v, c_v = safe_float(in_l.text), safe_float(in_w.text), safe_float(in_c.text, 1)
                cost_per_m2 = safe_float(in_cost.text)
                client_pay = l_v * w_v * self.current_calc_price * c_v
                t_text = f"{format_num_simple(client_pay)} руб"
                p_cost = (l_v * w_v * cost_per_m2 * c_v) if _show_print_cost else 0.0
                l_val, w_val, c_val = in_l.text or "0", in_w.text or "0", in_c.text or "1"
                badge = badges.get(self.current_calc_mode, "ПЛ.")
                saved_ok = self._final_save(idx, t_text, instance, self.current_calc_mode, print_cost=p_cost, via_malevich=via_malevich, creditor_idx=creditor_idx, order_desc=f"{l_val}x{w_val} x{c_val}шт", price=self.current_calc_price, badge=f"[{badge}]", print_price=cost_per_m2)
            except Exception:
                flash_btn(instance, ok=False, msg="ОШИБКА")
                return
            if not saved_ok:
                flash_btn(instance, ok=False, msg="СУММА=0")
                return
            self.history_counter += 1
            pure_sum = format_num_simple(client_pay).replace(' ', '')
            self.order_total_accumulator += safe_float(pure_sum)
            btn_total_order.text = f"СУММА ЗАКАЗА:\n{rub(self.order_total_accumulator)} руб"
            saved_item = app.clients[idx]['history'][-1]
            banner_deducted = saved_item.get('banner_deduction', 0.0)
            banner_deducted2 = saved_item.get('banner_deduction2', 0.0)
            banner_deducted2_idx = saved_item.get('banner_deduction2_idx')
            cr_name_target = saved_item.get('creditor_name')
            self.raw_history_lines.append({'oid': saved_item.get('oid'), 'num': self.history_counter, 'l': l_val, 'w': w_val, 'c': c_val, 'sum': pure_sum, 'mode': self.current_calc_mode, 'price': self.current_calc_price, 'print_cost': p_cost, 'via_malevich': via_malevich, 'creditor_name': cr_name_target, 'client_idx': idx, 'banner_deduction': banner_deducted, 'banner_deduction2': banner_deducted2, 'banner_deduction2_idx': banner_deducted2_idx})
            if empty_placeholder.parent is None:
                pass
            else:
                history_layout.remove_widget(empty_placeholder)
            row_card = BoxLayout(orientation='horizontal', size_hint_y=None, height=90, padding=[10, 10, 10, 10])
            with row_card.canvas.before:
                Color(0.25, 0.25, 0.25, 0.4)
                rect = RoundedRectangle(pos=row_card.pos, size=row_card.size, radius=[(10, 10), (10, 10), (10, 10), (10, 10)])
            row_card.bind(pos=lambda s, p: setattr(rect, 'pos', p), size=lambda s, sz: setattr(rect, 'size', sz))
            t_line = f"{l_val}x{w_val} [color=#FF4444]{format_num_simple(self.current_calc_price)}[/color] x{c_val}шт = {rub(pure_sum)}" + (f" [color=#FF4444](-{format_num_simple(p_cost)})[/color]" if not app.clients[idx].get('is_creditor') else "")
            h_line = Label(text=t_line, markup=True, font_size='16sp', halign='left', valign='middle')
            h_line.bind(size=lambda s, v: setattr(s, 'text_size', (s.width, None)))
            row_card.add_widget(h_line)
            row_card.add_widget(BadgeLabel(text=badge))
            history_layout.add_widget(row_card)
            in_l.text, in_w.text, in_c.text = "", "", "1"
            if not _show_print_cost:
                res.text = "[b]КЛИЕНТ: 0 руб[/b]"

        def on_add_material_clicked(instance):
            mat_scroll = ScrollView()
            mat_content = BoxLayout(orientation='vertical', spacing=15, padding=[15, 20, 15, 20], size_hint_y=None)
            mat_content.bind(minimum_height=mat_content.setter('height'))
            mat_pop = TopMenuPopup(title="ВЫБОР МАТЕРИАЛА", content=mat_scroll, size_hint=(0.9, 0.8))

            def open_price_popup(c_mode):
                p_scroll = ScrollView()
                p_content = BoxLayout(orientation='vertical', spacing=15, padding=[15, 20, 15, 20], size_hint_y=None)
                p_content.bind(minimum_height=p_content.setter('height'))
                _ptitles = {"client_material": "ЦЕНА ПЕЧАТИ (МАТЕРИАЛ КЛИЕНТА)", "malevich_banner": "ЦЕНА (БАНЕР)", "banner_white": "ЦЕНА (БЕЛЫЙ БАНЕР)", "banner_black": "ЦЕНА (ЧЕРНЫЙ БАНЕР)", "malevich_plenka_gloss": "ЦЕНА (ПЛЕНКА ГЛЯНЕЦ)", "malevich_plenka_matte": "ЦЕНА (ПЛЕНКА МАТОВАЯ)", "plenka": "ЦЕНА (ПЛЕНКА)"}
                p_pop = TopMenuPopup(title=_ptitles.get(c_mode, "ВЫБОР ЦЕНЫ"), content=p_scroll, size_hint=(0.9, 0.85))
                p_grid = GridLayout(cols=2, spacing=12, size_hint_y=None, height=220)
                prices = app.prices if "banner" in c_mode else app.plenka_prices
                _pbg = bgs.get(c_mode, (0.1, 0.45, 0.85, 1))
                n_inp = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), text=str(prices[0]), input_type='number', input_filter='float', multiline=False, font_size='32sp', halign='center', size_hint_y=None, height=110)
                for p in prices:
                    p_btn = RoundedButton(text=str(p), bg_color=_pbg, font_size='24sp', bold=True)
                    p_btn.bind(on_release=lambda x, val=p: setattr(n_inp, 'text', str(val)))
                    p_grid.add_widget(p_btn)

                def apply_price(x):
                    if getattr(p_pop, 'is_dismissing_flag', False): return
                    p_pop.is_dismissing_flag = True
                    self.current_calc_price = safe_float(n_inp.text)
                    self.current_calc_mode = c_mode
                    header_banner.text = f"{descs.get(c_mode, 'ПЛЕНКА')} {format_num_simple(n_inp.text)} р/м2"
                    header_banner.bg_color = bgs.get(c_mode, (0.08, 0.4, 0.25, 1))
                    recalculate_total()
                    p_pop.dismiss()

                btn_apply = RoundedButton(text="ДАЛЕЕ >>>", bg_color=(0.2, 0.65, 0.42, 1), height=135, size_hint_y=None, bold=True, font_size='26sp')
                btn_apply.bind(on_release=apply_price)
                _phint = Label(text="[b][color=#FFD54F]ВЫБРАННАЯ ЦЕНА\n(можно изменить вручную)[/color][/b]", markup=True, size_hint_y=None, height=60, font_size='18sp', halign='center', valign='middle')
                _phint.bind(size=lambda s, v: setattr(s, 'text_size', v))
                for w in (p_grid, _phint, n_inp, Widget(size_hint_y=None, height=18), btn_apply, Widget(size_hint_y=None, height=10), self.get_bottom_buttons(p_pop, prev_cb=lambda: on_add_material_clicked(instance), cancel_text="ЗАКРЫТЬ"), Widget(size_hint_y=None, height=350)):
                    p_content.add_widget(w)
                p_scroll.add_widget(p_content)
                p_pop.open()

            btns_data = [("БАНЕР", (0.1, 0.45, 0.85, 1), "malevich_banner"), ("ПЛЕНКА ГЛЯНЕЦ", (0.15, 0.6, 0.35, 1), "malevich_plenka_gloss"), ("ПЛЕНКА МАТОВАЯ", (0.11, 0.48, 0.28, 1), "malevich_plenka_matte")] if app.clients[idx].get('is_creditor') else [("БЕЛЫЙ БАНЕР", (0.1, 0.5, 0.8, 1), "banner_white"), ("ЧЕРНЫЙ БАНЕР", (0.2, 0.2, 0.2, 1), "banner_black"), ("ПЛЕНКА", (0.15, 0.6, 0.3, 1), "plenka")]
            for t, col, m in btns_data:
                btn = RoundedButton(text=t, bg_color=col, height=130, size_hint_y=None, bold=True, font_size='24sp')
                btn.bind(on_release=lambda x, md=m: self.safe_transition(mat_pop, open_price_popup, md))
                mat_content.add_widget(btn)
            mat_content.add_widget(self.get_bottom_buttons(mat_pop, cancel_text="ЗАКРЫТЬ"))
            mat_content.add_widget(Widget(size_hint_y=None, height=350))
            mat_scroll.add_widget(mat_content)
            mat_pop.open()

        def _add_order_row(sum_str, desc_text, badge_text):
            self.history_counter += 1
            if empty_placeholder.parent is not None:
                history_layout.remove_widget(empty_placeholder)
            row_card = BoxLayout(orientation='horizontal', size_hint_y=None, height=90, padding=[10, 10, 10, 10])
            with row_card.canvas.before:
                Color(0.25, 0.25, 0.25, 0.4)
                rect = RoundedRectangle(pos=row_card.pos, size=row_card.size, radius=[(10, 10)] * 4)
            row_card.bind(pos=lambda s, p: setattr(rect, 'pos', p), size=lambda s, sz: setattr(rect, 'size', sz))
            h_line = Label(text=desc_text, markup=True, font_size='16sp', halign='left', valign='middle')
            h_line.bind(size=lambda s, v: setattr(s, 'text_size', (s.width, None)))
            row_card.add_widget(h_line)
            row_card.add_widget(BadgeLabel(text=badge_text))
            history_layout.add_widget(row_card)

        def on_dop_clicked(instance):
            dop_pop = TopMenuPopup(title="ДОПОБРАБОТКА", content=BoxLayout(orientation='vertical', spacing=_sp(8),
                                   padding=[_sp(10), _sp(6), _sp(10), _sp(8)]), size_hint=(0.94, 0.7))
            dop_pop.background_color = GR_BG
            in_dop = self._gr_input(font='26sp', hint='0')
            dop_pop.content.add_widget(self._gr_auto_label(
                "Сумма идёт клиенту в долг\nи полностью в прибыль", font='15sp', color=GR_SUB))
            dop_pop.content.add_widget(self._gr_auto_label("[b]СУММА, руб[/b]", font='14sp'))
            dop_pop.content.add_widget(in_dop)

            def save_dop(x):
                if not resolve_targets():
                    return
                val = safe_float(in_dop.text)
                if val <= 0:
                    return
                if getattr(dop_pop, 'is_dismissing_flag', False): return
                dop_pop.is_dismissing_flag = True
                # print_cost=0 -> всё в прибыль; mode='dop' -> материал не списывается
                saved_ok = self._final_save(idx, f"{format_num_simple(val)} руб", instance, "dop",
                                            print_cost=0.0, via_malevich=via_malevich, creditor_idx=creditor_idx,
                                            order_desc="Допобработка", price=None, badge="[ДОП]", print_price=0.0)
                if not saved_ok:
                    dop_pop.dismiss()
                    return
                self.order_total_accumulator += val
                btn_total_order.text = f"СУММА ЗАКАЗА:\n{rub(self.order_total_accumulator)} руб"
                cr_name_target = app.clients[idx]['history'][-1].get('creditor_name')
                self.raw_history_lines.append({'oid': app.clients[idx]['history'][-1].get('oid'), 'num': self.history_counter + 1, 'l': '', 'w': '', 'c': '1',
                                               'sum': format_num_simple(val), 'mode': 'dop', 'price': None,
                                               'print_cost': 0.0, 'via_malevich': via_malevich,
                                               'creditor_name': cr_name_target, 'client_idx': idx, 'banner_deduction': 0.0})
                _add_order_row(format_num_simple(val),
                               f"[b]Допобработка[/b]  [color=#00FF00]= {format_num_simple(val)}[/color]", "ДОП")
                dop_pop.dismiss()

            btn_save_dop = RoundedButton(text="ДОБАВИТЬ В ЗАКАЗ", bg_color=GR_ACCENT, height=_sp(50), size_hint_y=None,
                                         bold=True, font_size='17sp', radius=GR_RADIUS)
            btn_save_dop.bind(on_release=save_dop)
            in_dop.bind(on_text_validate=save_dop)
            dop_pop.content.add_widget(btn_save_dop)
            dop_pop.content.add_widget(Widget())
            dop_pop.content.add_widget(self.get_bottom_buttons(dop_pop, cancel_text="ОТМЕНА"))
            dop_pop.open()

        btn_dop.bind(on_release=on_dop_clicked)

        def on_taxi_clicked(instance):
            t_pop = TopMenuPopup(title="ТАКСИ", content=BoxLayout(orientation='vertical', spacing=12, padding=20), size_hint=(0.9, 0.7))
            row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=150)
            f_paid, in_paid = self._labeled_field("Я ЗАПЛАТИЛ, руб", "0")
            f_bill, in_bill = self._labeled_field("КЛИЕНТУ, руб", "так же")
            row.add_widget(f_paid); row.add_widget(f_bill)
            t_pop.content.add_widget(row)
            share_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=70)
            btn_full = RoundedButton(text="ВСЁ КЛИЕНТУ", bg_color=(0.25, 0.32, 0.45, 1), bold=True, font_size='16sp', radius=14)
            btn_half = RoundedButton(text="ПОПОЛАМ", bg_color=(0.25, 0.32, 0.45, 1), bold=True, font_size='16sp', radius=14)
            btn_full.bind(on_release=lambda x: setattr(in_bill, 'text', ''))
            btn_half.bind(on_release=lambda x: setattr(in_bill, 'text', format_num_simple(round(safe_float(in_paid.text) / 2, 2))))
            share_row.add_widget(btn_full); share_row.add_widget(btn_half)
            t_pop.content.add_widget(share_row)
            t_info = Label(text="", markup=True, font_size='17sp', size_hint_y=None, height=130, halign='center', valign='middle')
            t_info.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
            t_pop.content.add_widget(t_info)

            def t_vals():
                paid = safe_float(in_paid.text)
                bill = safe_float(in_bill.text) if in_bill.text.strip() else paid
                return paid, bill

            def t_show(*a):
                paid, bill = t_vals()
                diff = round(bill - paid, 2)
                if diff < 0:
                    tail = f"из моей прибыли: [color=#FF6666]{rub(-diff)} р[/color]"
                elif diff > 0:
                    tail = f"в прибыль: [color=#FFD54F]{rub(diff)} р[/color]"
                else:
                    tail = "[color=#AAB4C8]в прибыль не идёт[/color]"
                t_info.text = f"[b]в долг клиенту: [color=#00FF00]{rub(bill)} р[/color][/b]\n{tail}"
            in_paid.bind(text=t_show); in_bill.bind(text=t_show); t_show()

            def save_taxi(x):
                if not resolve_targets():
                    return
                paid, bill = t_vals()
                if bill <= 0 or paid < 0:
                    return
                if getattr(t_pop, 'is_dismissing_flag', False): return
                t_pop.is_dismissing_flag = True
                # print_cost = сколько я заплатил таксисту -> в прибыль идёт только разница
                saved_ok = self._final_save(idx, f"{format_num_simple(bill)} руб", instance, "taxi",
                                            print_cost=paid, via_malevich=False, creditor_idx=None,
                                            order_desc="Такси", price=None, badge="[ТАКСИ]", print_price=0.0)
                if not saved_ok:
                    t_pop.dismiss()
                    return
                self.order_total_accumulator += bill
                btn_total_order.text = f"СУММА ЗАКАЗА:\n{rub(self.order_total_accumulator)} руб"
                self.raw_history_lines.append({'oid': app.clients[idx]['history'][-1].get('oid'), 'num': self.history_counter + 1, 'l': '', 'w': '', 'c': '1',
                                               'sum': format_num_simple(bill), 'mode': 'taxi', 'price': None,
                                               'print_cost': paid, 'via_malevich': False,
                                               'creditor_name': None, 'client_idx': idx, 'banner_deduction': 0.0})
                _add_order_row(format_num_simple(bill),
                               f"[b]Такси[/b]  [color=#00FF00]= {format_num_simple(bill)}[/color]", "ТАКСИ")
                t_pop.dismiss()

            btn_save_t = RoundedButton(text="ДОБАВИТЬ В ЗАКАЗ", bg_color=(0.2, 0.6, 0.4, 1), height=90, size_hint_y=None, bold=True)
            btn_save_t.bind(on_release=save_taxi)
            t_pop.content.add_widget(btn_save_t)
            t_pop.content.add_widget(Widget())
            t_pop.content.add_widget(self.get_bottom_buttons(t_pop, cancel_text="ОТМЕНА"))
            t_pop.open()

        extras_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=110)
        btn_dop.size_hint_x = 0.62
        btn_dop.font_size = '15sp'
        extras_row.add_widget(btn_dop)
        if not app.clients[idx].get('is_creditor'):
            btn_taxi = RoundedButton(text="+ ТАКСИ", bg_color=(0.85, 0.65, 0.1, 1), bold=True,
                                     size_hint_y=None, height=110, size_hint_x=0.38, font_size='18sp')
            btn_taxi.bind(on_release=on_taxi_clicked)
            extras_row.add_widget(btn_taxi)
        btn_s.bind(on_release=on_add_to_debt_clicked)
        btn_add.bind(on_release=on_add_to_debt_clicked, on_long_press=on_add_material_clicked)
        _gap = lambda: Widget(size_hint_y=None, height=12)
        for w in (card_client, _gap(), card_mat, _gap(), card_size, _gap(), card_calc, btn_box, extras_row, Widget(size_hint_y=None, height=15), total_box, history_header, history_layout, Widget(size_hint_y=None, height=20), self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ"), Widget(size_hint_y=None, height=350)):
            content.add_widget(w)
        # клавиатура закрывает низ окна: при вводе размеров место под клавиатурой добавляется
        # и окно прокручивается так, чтобы размеры были вверху, а ЗАПИСАТЬ В ДОЛГ / ДОБАВИТЬ — видны
        kb_pad = Widget(size_hint_y=None, height=0)
        content.add_widget(kb_pad)

        def _kb_focus(inp, val):
            if val:
                kb_pad.height = max(getattr(Window, 'keyboard_height', 0) or 0, Window.height * 0.45)
                def _to_sizes(dt):
                    try:                          # размеры — к верху окна (вручную: scroll_to здесь не срабатывал)
                        over = content.height - scroll.height
                        if over > 0:
                            from_top = content.height - card_size.top + 10
                            scroll.scroll_y = max(0.0, min(1.0, 1 - from_top / over))
                    except Exception:
                        pass
                Clock.schedule_once(_to_sizes, 0.15)
            else:
                Clock.schedule_once(lambda dt: (None if any(f.focus for f in (in_l, in_w, in_c, in_cost))
                                                else setattr(kb_pad, 'height', 0)), 0.2)
        for _f in (in_l, in_w, in_c, in_cost):
            _f.bind(focus=_kb_focus)
        scroll.add_widget(content); pop.open()

    def _final_save(self, idx, res_t, btn, mode="banner_white", print_cost=0.0, via_malevich=False, creditor_idx=None, order_desc=None, price=None, badge=None, print_price=0.0):
        app = App.get_running_app()
        if not app:
            return False
        snap = snapshot(app)
        _n_log = roll_log_len(app)
        try:
            ensure_ids(app.clients)
            val = safe_float(res_t.replace(' руб', ''))
            if val <= 0 or not math.isfinite(print_cost) or print_cost < 0: return False
            # One payable amount must be used for the order, contractor and profit.
            print_cost = safe_float(money(print_cost))
            if via_malevich and (creditor_idx is None or not app.clients[creditor_idx].get('is_creditor') or idx == creditor_idx):
                return False
            c = app.clients[idx]
            if 'history' not in c: c['history'] = []
            total_deducted = 0.0
            _oid = uuid.uuid4().hex
            _odate = getattr(self, '_order_date_override', None)
            hist_item = {
                'oid': _oid,
                'date': (f"{_odate} {datetime.now().strftime('%H:%M')}" if _odate
                         else datetime.now().strftime("%d.%m.%y %H:%M")),
                'desc': order_desc or f"Заказ: {mode.replace('_', ' ')}",
                'sum': format_num_simple(val),
                'print_cost': print_cost,
                'via_malevich': via_malevich,
                'mode': mode,
                'banner_deduction': 0.0
            }
            if price is not None: hist_item['price'] = price
            if badge is not None: hist_item['badge'] = badge
            if mode == 'client_material' and getattr(self, '_mat_tag', None) == 'privez':
                hist_item['privez'] = True        # 4.46: мой банер, привёз отдельно — метры не списываются
            if mode == 'client_material' and getattr(self, '_mat_tag', None) == 'sam':
                hist_item['sam'] = True           # 4.48: печатаю сам — исполнителю ничего, метры не списываются
            _fid = getattr(self, '_calc_file_id', None)
            if via_malevich and _fid:
                hist_item['file_id'] = _fid           # один файл печати — раскладка вместе
                hist_item['file_ts'] = time.time()
            if via_malevich and creditor_idx is not None:
                hist_item['creditor_name'] = app.clients[creditor_idx].get('name')
                hist_item['creditor_id'] = app.clients[creditor_idx]['cid']
                if app.clients[creditor_idx].get('own_material'):
                    hist_item['his_material'] = True      # печатал на своём: мой рулон не трогается
            c['history'].append(hist_item)
            c['debt'] = format_num_simple(safe_float(c.get('debt', 0)) + val)
            app.profit_correction = str(round(safe_float(app.profit_correction) - print_cost, 2))
            m_indices, _, b_idx, black_idx = app.get_special_clients()
            if via_malevich and creditor_idx is not None and print_cost > 0:
                app.clients[creditor_idx]['debt'] = format_num_simple(safe_float(app.clients[creditor_idx].get('debt', 0)) + print_cost)
                if 'history' not in app.clients[creditor_idx]:
                    app.clients[creditor_idx]['history'] = []
                c_name = app.clients[idx].get('name', 'Клиент')
                m_hist_item = {
                    'source_oid': _oid,
                    'date': hist_item['date'],
                    'desc': f"{c_name} {order_desc}",
                    'sum': format_num_simple(print_cost),
                    'price': print_price if print_price > 0 else safe_float(app.print_cost),
                    'print_cost': 0.0,
                    'via_malevich': False,
                    'mode': mode,
                    'banner_deduction': 0.0
                }
                if badge is not None: m_hist_item['badge'] = badge
                app.clients[creditor_idx]['history'].append(m_hist_item)
            # Любой баннерный заказ гасит общий минус: сначала свой цвет, потом остаток — другой цвет
            # 4.47: любой заказ (материал клиента, привезённый, допобработка, на материале исполнителя)
            # сначала окупает рулон — своя доля (сумма − исполнителю) гасит минус банера; такси — нет.
            # Своя печать плёнки по-прежнему гасит «ПЛЁНКА» (ниже).
            is_banner_order = ("banner_white" in mode) or ("banner_black" in mode)
            _plenka_own = ('plenka' in mode and not via_malevich and not c.get('is_creditor')
                           and app.plenka_index() is not None)
            _any_order = (not is_banner_order and mode != 'taxi' and not c.get('is_creditor')
                          and not _plenka_own)
            if (is_banner_order or _any_order) and val > 0:
                primary_idx = b_idx if "banner_white" in mode else black_idx
                secondary_idx = black_idx if "banner_white" in mode else b_idx
                # рулон окупается из того, что остаётся мне после оплаты исполнителю
                remaining = max(0.0, val - safe_float(print_cost))
                total_deducted = 0.0
                # 1) гасим свой цвет
                if primary_idx is not None:
                    pdebt = safe_float(app.clients[primary_idx].get('debt', 0))
                    if pdebt > 0 and remaining > 0:
                        d1 = min(pdebt, remaining)
                        app.clients[primary_idx]['debt'] = format_num_simple(max(0.0, pdebt - d1))
                        remaining -= d1
                        total_deducted += d1
                        hist_item['banner_deduction'] = d1
                        hist_item['banner_deduction_id'] = app.clients[primary_idx]['cid']
                # 2) остаток гасит другой цвет
                if secondary_idx is not None and remaining > 0:
                    sdebt = safe_float(app.clients[secondary_idx].get('debt', 0))
                    if sdebt > 0:
                        d2 = min(sdebt, remaining)
                        app.clients[secondary_idx]['debt'] = format_num_simple(max(0.0, sdebt - d2))
                        remaining -= d2
                        total_deducted += d2
                        hist_item['banner_deduction2'] = d2
                        hist_item['banner_deduction2_idx'] = secondary_idx
                        hist_item['banner_deduction2_id'] = app.clients[secondary_idx]['cid']
                if total_deducted > 0:
                    app.profit_correction = str(round(safe_float(app.profit_correction) - total_deducted, 2))
            # Своя печать плёнки гасит минус «ПЛЁНКА» (закупленная плёнка окупается, потом прибыль)
            p_idx = app.plenka_index()
            if ('plenka' in mode and not via_malevich and not c.get('is_creditor')
                    and p_idx is not None and val > 0):
                pdebt = safe_float(app.clients[p_idx].get('debt', 0))
                if pdebt > 0:
                    d1 = min(pdebt, val)
                    app.clients[p_idx]['debt'] = format_num_simple(max(0.0, pdebt - d1))
                    total_deducted = d1
                    hist_item['banner_deduction'] = d1
                    hist_item['banner_deduction_id'] = app.clients[p_idx]['cid']
                    app.profit_correction = str(round(safe_float(app.profit_correction) - d1, 2))
            try:
                _op = round(val - safe_float(print_cost) - total_deducted, 2)
                if not hasattr(app, 'profit_log') or app.profit_log is None:
                    app.profit_log = []
                if not c.get('is_creditor'):
                    app.profit_log.append({'oid': _oid, 'date': hist_item['date'], 'name': c.get('name', ''),
                    'desc': (order_desc or '').strip() or hist_item['desc'],
                    'profit': _op, 'to_roll': round(total_deducted, 2)})
            except Exception:
                pass
            # Свой рулон: метры сразу списываются с остатка (может уйти в минус до прихода рулона)
            consume_roll_for_order(app, c, hist_item)
            app._op = f"заказ: {order_desc or hist_item['desc']}"
            if app.save_data() is not True:
                raise OSError('Сохранение не подтверждено')
        except Exception as exc:
            restore(app, snap)
            roll_log_trim(app, _n_log)
            self._stub_popup('СОХРАНЕНИЕ ЗАКАЗА', 'Заказ не сохранён: ' + str(exc))
            return False
        self.refresh_list()
        return True


    def show_edit_popup(self, idx):
        app = App.get_running_app()
        if not app:
            return
        c = app.clients[idx]
        m_indices, o_idx, b_idx, c_idx = app.get_special_clients()
        is_special_banner = idx in (b_idx, c_idx) or idx == app.plenka_index()

        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=18, padding=[16, 10, 16, 10], size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        pop = TopMenuPopup(title="РЕДАКТИРОВАНИЕ", content=scroll, size_hint=(0.95, 0.9))
        pop.background_color = (0.043, 0.055, 0.08, 1)

        def make_card(caption, accent, field, height=200):
            card = BoxLayout(orientation='vertical', size_hint_y=None, height=height,
                             padding=[20, 12, 20, 14], spacing=8)

            def _draw(w, *a):
                w.canvas.before.clear()
                with w.canvas.before:
                    Color(accent[0], accent[1], accent[2], 1)
                    RoundedRectangle(pos=w.pos, size=w.size, radius=[(24, 24)] * 4)
                    Color(0.07, 0.086, 0.133, 1)
                    RoundedRectangle(pos=(w.x + 3, w.y + 3), size=(w.width - 6, w.height - 6), radius=[(21, 21)] * 4)
            card.bind(pos=_draw, size=_draw)
            cap = Label(text=f"[b]{caption}[/b]", markup=True, font_size='16sp',
                        color=(accent[0], accent[1], accent[2], 1), halign='center', valign='middle',
                        size_hint_y=None, height=42)
            cap.bind(size=lambda s, v: setattr(s, 'text_size', v))
            card.add_widget(cap)
            card.add_widget(field)
            return card

        def styled_input(**kw):
            ti = TextInput(multiline=False, halign='center', font_size='24sp',
                           background_normal='', background_active='',
                           background_color=(0.11, 0.13, 0.19, 1), foreground_color=(1, 1, 1, 1),
                           cursor_color=(0.2, 0.75, 0.84, 1), size_hint_y=None, height=118,
                           padding=[10, 20, 10, 10], **kw)

            def _vc(inst, *a):   # текст по центру поля при любом размере шрифта телефона
                lh = inst.line_height or 30
                top = max(4, (inst.height - lh) / 2.0)
                inst.padding = [10, top, 10, 4]
            ti.bind(height=_vc, line_height=_vc)
            return ti

        # ── ИМЯ ──
        if is_special_banner:
            in_n = None
            name_lbl = Label(text=f"[b]{c.get('name', '').upper()}[/b]", markup=True,
                             font_size='27sp', color=(1, 0.8, 0.2, 1), halign='center', valign='middle',
                             size_hint_y=None, height=118)
            name_lbl.bind(size=lambda s, v: setattr(s, 'text_size', v))
            content.add_widget(make_card("МАТЕРИАЛ", (0.2, 0.75, 0.84, 1), name_lbl))
        else:
            in_n = styled_input(text=c.get('name', ''))
            content.add_widget(make_card("ИМЯ КЛИЕНТА", (0.2, 0.75, 0.84, 1), in_n))

        # ── ДОЛГ ──
        in_d = styled_input(text=str(c.get('debt', '0')).replace(',', '.'),
                            input_type='number', input_filter='float')
        in_pay = None
        if not is_special_banner:
            in_pay = styled_input(hint_text="0", input_type='number', input_filter='float')
            content.add_widget(make_card("СКОЛЬКО ОТДАЛ (ОТНЯТЬ)", (0.4, 0.8, 1, 1), in_pay))
        # Кнопка «±»: на клавиатуре телефона нет минуса — меняет знак суммы (например, −3500)
        d_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=118)
        d_row.add_widget(in_d)
        btn_sign = RoundedButton(text="±", bg_color=(0.24, 0.30, 0.42, 1), size_hint_x=None, width=130,
                                 bold=True, radius=20, font_size='30sp')

        def _flip_sign(*a):
            t = (in_d.text or '').strip().replace(' ', '')
            if t.startswith('-'):
                in_d.text = t[1:] or '0'
            elif t and safe_float(t) != 0:
                in_d.text = '-' + t
        btn_sign.bind(on_release=_flip_sign)
        d_row.add_widget(btn_sign)
        content.add_widget(make_card("ДОЛГ / МИНУС", (1.0, 0.843, 0.251, 1), d_row))

        if not is_special_banner and not c.get('is_creditor'):
            btn_orders = RoundedButton(text="ИСПРАВИТЬ ЗАКАЗЫ", bg_color=(0.13, 0.38, 0.7, 1),
                                       height=98, size_hint_y=None, bold=True, radius=24, font_size='20sp')
            btn_orders.bind(on_release=lambda x: self.safe_transition(pop, self.show_order_edit_list, c))
            content.add_widget(btn_orders)

        def on_edit_save(instance):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            pop.is_dismissing_flag = True
            new_name = in_n.text.strip() if (not is_special_banner and in_n) else None
            paid = safe_float(in_pay.text) if in_pay is not None else 0.0
            if paid > 0:
                ok, message = change_balance(app, c, payment_result(c.get('debt', '0'), paid), name=new_name, op='оплата')
            else:
                ok, message = change_balance(app, c, in_d.text, name=new_name)
            if not ok:
                pop.is_dismissing_flag = False
                self._stub_popup('КЛИЕНТ', message)
                return
            self.refresh_list()
            pop.dismiss()

        def on_delete(instance):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            pos = [i for i, x in enumerate(app.clients) if x is c]
            if len(pos) != 1:
                self._stub_popup('КЛИЕНТ', 'Клиент уже удалён')
                return
            pop.is_dismissing_flag = True
            snap = snapshot(app)
            app.clients.pop(pos[0])
            ok, message = commit(app, snap, 'удаление клиента')
            if not ok:
                pop.is_dismissing_flag = False
                self._stub_popup('КЛИЕНТ', message)
                return
            self.refresh_list()
            pop.dismiss()

        # ── КНОПКИ ──
        btn_reset = RoundedButton(text="ОБНУЛИТЬ", bg_color=(0.32, 0.36, 0.44, 1),
                                  height=98, size_hint_y=None, bold=True, radius=24, font_size='20sp')
        btn_reset.bind(on_release=lambda x: setattr(in_d, 'text', '0'))
        content.add_widget(btn_reset)

        row = BoxLayout(orientation='horizontal', spacing=14, size_hint_y=None, height=104)
        btn_ok = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.62, 0.42, 1), bold=True, radius=24, font_size='18sp')
        btn_ok.bind(on_release=on_edit_save)
        row.add_widget(btn_ok)
        if not is_special_banner:
            btn_del = RoundedButton(text="УДАЛИТЬ", bg_color=(0.8, 0.3, 0.3, 1), bold=True, radius=24, font_size='18sp')
            btn_del.bind(on_release=on_delete)
            row.add_widget(btn_del)
        content.add_widget(row)

        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        content.add_widget(Widget(size_hint_y=None, height=300))
        scroll.add_widget(content)
        pop.open()

    # ───────── ИСПРАВЛЕНИЕ ПОЗИЦИИ ЗАКАЗА ─────────
    _ORDER_RE = re.compile(r'^\s*(?:Заказ:)?\s*([\d.,]+)\s*x\s*([\d.,]+)\s+x\s*([\d.,]+)\s*шт')

    def apply_order_edit(self, client, item, new_sum, new_cost, desc=None, price=None, print_price=0.0):
        """Заменить позицию: отменить старую и записать новую с той же датой и на то же место.
        Всё или ничего: при любой ошибке данные возвращаются как были."""
        app = App.get_running_app()
        if not app:
            return False, 'Приложение не готово'
        if new_sum <= 0 or new_cost < 0:
            return False, 'Сумма должна быть больше 0'
        hist = client.get('history', [])
        pos = [i for i, h in enumerate(hist) if h is item]
        if len(pos) != 1:
            return False, 'Позиция уже удалена или изменилась'
        pos = pos[0]
        old_date = item.get('date') or ''
        mode = item.get('mode') or 'plenka'
        via = bool(item.get('via_malevich'))
        cr = None
        if via:
            cands = [i for i, x in enumerate(app.clients) if x.get('is_creditor') and
                     (x.get('cid') == item.get('creditor_id') if item.get('creditor_id')
                      else x.get('name') == item.get('creditor_name'))]
            if len(cands) != 1:
                return False, 'Исполнитель заказа не найден. Ничего не изменено'
            cr = cands[0]
        snap = snapshot(app)
        # Рулоны до исправления: если позже рулон уже окупился и шла прибыль,
        # разница от исправления берётся из этой прибыли, а не возвращается в минус рулона.
        _roll_cards = self._payback_roll_cards(app)
        _roll_before = {c.get('cid'): safe_float(c.get('debt', 0)) for c in _roll_cards}
        _old_oid = item.get('oid')
        _log_pos = next((k for k, p_ in enumerate(app.profit_log) if _old_oid and p_.get('oid') == _old_oid), None)
        old_override = getattr(self, '_order_date_override', None)
        msgs = []
        old_stub = self._stub_popup
        self._stub_popup = lambda t, m: msgs.append(m)
        try:
            ok, message = reverse_order(app, client, item)
            if not ok:
                return False, message
            self._order_date_override = old_date.split(' ')[0] or None
            idx = [i for i, x in enumerate(app.clients) if x is client][0]
            if not self._final_save(idx, f"{format_num_simple(new_sum)} руб", None, mode,
                                    print_cost=new_cost if (via or mode == 'taxi') else 0.0, via_malevich=via,
                                    creditor_idx=cr, order_desc=desc or item.get('desc'),
                                    price=price if price is not None else item.get('price'),
                                    badge=item.get('badge'), print_price=print_price):
                raise RuntimeError(msgs[-1] if msgs else 'Не сохранено')
            new_item = hist.pop()
            new_item['date'] = old_date
            new_item['edited'] = datetime.now().strftime("%d.%m.%y %H:%M")
            hist.insert(min(pos, len(hist)), new_item)
            for x in app.clients:
                for h in x.get('history', []):
                    if h.get('source_oid') == new_item['oid']:
                        h['date'] = old_date
            for p_ in app.profit_log:
                if p_.get('oid') == new_item['oid']:
                    p_['date'] = old_date
            self._edit_keep_payback(app, new_item, _roll_cards, _roll_before, _log_pos)
            app._op = 'исправление заказа: ' + str(new_item.get('desc', ''))
            if app.save_data() is not True:
                raise OSError('Сохранение не подтверждено')
        except Exception as exc:
            restore(app, snap)
            try:
                app._op = 'откат исправления заказа'
                app.save_data()
            except Exception:
                pass
            return False, 'Не сохранено, всё как было: ' + str(exc)
        finally:
            self._order_date_override = old_override
            self._stub_popup = old_stub
        self.refresh_list()
        return True, 'Исправлено'

    @staticmethod
    def _payback_roll_cards(app):
        """Карточки окупаемости: БЕЛЫЙ, ЧЕРНЫЙ, ПЛЁНКА (те, что есть)."""
        _, _, w, b = app.get_special_clients()
        out = []
        for i in (w, b, app.plenka_index()):
            if i is not None and app.clients[i] not in out:
                out.append(app.clients[i])
        return out

    @staticmethod
    def _later_banner_orders(app, log_pos):
        """Банерные (и плёночные своей печатью) заказы, записанные ПОСЛЕ исправляемого, с прибылью > 0:
        [(запись прибыли, позиция заказа)]. Прибыль с них появляется только когда рулон уже окупился."""
        if log_pos is None:
            return []
        items = {}
        for c in app.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history', []):
                if h.get('oid'):
                    items[h['oid']] = h
        out = []
        for p_ in app.profit_log[log_pos + 1:]:
            h = items.get(p_.get('oid'))
            if not h or safe_float(p_.get('profit')) <= 0:
                continue
            m = h.get('mode') or ''
            banner = m != 'taxi'                     # 4.47: в рулон идёт любой заказ, кроме такси
            plenka = 'plenka' in m and not h.get('via_malevich')
            if banner or plenka:
                out.append((p_, h))
        return out

    @staticmethod
    def _edit_keep_payback(app, new_item, cards, before, log_pos):
        """После исправления заказа: если минус рулона вырос, а позже рулон уже окупался и шла прибыль —
        минус возвращается как был, а разницу «доплачивают» в рулон те более поздние заказы
        (их прибыль меньше, в рулон больше) — как если бы исправленная цена была с самого начала."""
        oid = new_item.get('oid')
        logs = [p_ for p_ in app.profit_log if oid and p_.get('oid') == oid]
        if len(logs) == 1 and log_pos is not None:
            app.profit_log.remove(logs[0])                 # исправленный заказ — на своё место по порядку
            app.profit_log.insert(min(log_pos, len(app.profit_log)), logs[0])
        later = ClientsScreen._later_banner_orders(app, log_pos)
        for c in cards:
            cid = c.get('cid')
            if not cid or cid not in before:
                continue
            extra = round(safe_float(c.get('debt', 0)) - before[cid], 2)
            for log, h in later:
                if extra <= 0.004:
                    break
                avail = round(safe_float(log.get('profit')), 2)
                if avail <= 0.004:
                    continue
                if h.get('banner_deduction_id') == cid:
                    key = 'banner_deduction'
                elif h.get('banner_deduction2_id') == cid:
                    key = 'banner_deduction2'
                elif safe_float(h.get('banner_deduction')) <= 0:
                    key = 'banner_deduction'
                elif safe_float(h.get('banner_deduction2')) <= 0:
                    key = 'banner_deduction2'
                else:
                    continue
                move = round(min(extra, avail), 2)
                c['debt'] = format_num_simple(round(safe_float(c.get('debt', 0)) - move, 2))
                app.profit_correction = str(round(safe_float(app.profit_correction) - move, 2))
                h[key] = round(safe_float(h.get(key)) + move, 2)
                h[key + '_id'] = cid
                if key == 'banner_deduction2':
                    h['banner_deduction2_idx'] = next(
                        (i for i, x in enumerate(app.clients) if x is c), h.get('banner_deduction2_idx'))
                log['profit'] = round(avail - move, 2)
                log['to_roll'] = round(safe_float(log.get('to_roll')) + move, 2)
                extra = round(extra - move, 2)

    def show_order_edit_list(self, client, prev_cb=None):
        app = App.get_running_app()
        if not app or not any(x is client for x in app.clients):
            return
        content = BoxLayout(orientation='vertical', spacing=8, padding=[10, 10, 10, 10])
        pop = TopMenuPopup(title=f"ИСПРАВИТЬ: {client.get('name', '').upper()}", content=content, size_hint=(0.97, 0.95))
        hint = Label(text="[color=#AAB4C8]Нажмите на позицию, чтобы исправить[/color]", markup=True,
                     font_size='13sp', size_hint_y=None, height=34, halign='center', valign='middle')
        hint.bind(width=lambda s_, v: setattr(s_, 'text_size', (v, None)),
                  texture_size=lambda s_, ts: setattr(s_, 'height', ts[1] + 10))
        content.add_widget(hint)
        scroll = ScrollView()
        lst = GridLayout(cols=1, spacing=8, size_hint_y=None, padding=[0, 4, 0, 10])
        lst.bind(minimum_height=lst.setter('height'))
        scroll.add_widget(lst)
        content.add_widget(scroll)

        groups = defaultdict(list)
        for h in client.get('history') or []:
            if h:
                groups[(h.get('date') or '').split(' ')[0]].append(h)

        def _key(d):
            try:
                a, b, y = d.split('.')
                return (int(y), int(b), int(a))
            except Exception:
                return (0, 0, 0)
        if not groups:
            lst.add_widget(Label(text="История пуста", font_size='17sp', size_hint_y=None, height=80))
        for d in sorted(groups, key=_key, reverse=True):
            day_lbl = Label(text=f"[b][color=#AABBFF]{d}[/color][/b]", markup=True, font_size='15sp',
                            size_hint_y=None, height=38, halign='left', valign='bottom')
            day_lbl.bind(width=lambda s_, v: setattr(s_, 'text_size', (v, None)),
                         texture_size=lambda s_, ts: setattr(s_, 'height', ts[1] + 14))
            lst.add_widget(day_lbl)
            for n, h in enumerate(groups[d], 1):
                desc = str(h.get('desc') or '').replace('Заказ:', '').strip()
                pr = f" [color=#FF6666]{format_num_simple(h.get('price'))}р/м2[/color]" if h.get('price') else ''
                b = TapTextRow(text=f"{n}) {desc}{pr}  [color=#00FF00]=\u00a0{rub(h.get('sum')).replace(' ', chr(160))}\u00a0р[/color]  [color=#8A8A8A]{h.get('badge') or ''}[/color]",
                               font_size='13sp')
                b.bind(on_release=lambda x, it=h: self.safe_transition(pop, self.show_order_item_edit, client, it))
                lst.add_widget(b)

        def _back():
            pos = [i for i, x in enumerate(app.clients) if x is client]
            if len(pos) == 1:
                self.show_edit_popup(pos[0])
        content.add_widget(self.get_bottom_buttons(pop, prev_cb=_back, cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def show_order_item_edit(self, client, item, back_cb=None):
        app = App.get_running_app()
        if not app:
            return
        via = bool(item.get('via_malevich'))
        m = self._ORDER_RE.match(str(item.get('desc') or ''))
        is_taxi = item.get('mode') == 'taxi'
        sized = bool(m) and item.get('mode') not in ('dop', 'taxi')
        content = BoxLayout(orientation='vertical', spacing=10, padding=[14, 10, 14, 10])
        pop = TopMenuPopup(title=f"ПОЗИЦИЯ ЗА {(item.get('date') or '').split(' ')[0]}", content=content, size_hint=(0.95, 0.9))
        fields = {}
        if sized:
            old_area = safe_float(m.group(1)) * safe_float(m.group(2)) * safe_float(m.group(3), 1)
            old_cost_m2 = (safe_float(item.get('print_cost')) / old_area) if (via and old_area > 0) else 0.0
            row1 = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=150)
            for key, cap, val in (('l', "ДЛИНА, м", m.group(1)), ('w', "ШИРИНА, м", m.group(2)), ('c', "КОЛ-ВО, шт", m.group(3))):
                f, inp = self._labeled_field(cap, "0", val.replace(',', '.'))
                fields[key] = inp
                row1.add_widget(f)
            content.add_widget(row1)
            row2 = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=150)
            f, inp = self._labeled_field("ЦЕНА, р/м2", "0", format_num_simple(item.get('price') or 0))
            fields['p'] = inp
            row2.add_widget(f)
            if via:
                f, inp = self._labeled_field(f"{str(item.get('creditor_name') or 'ИСП.').upper()}, р/м2", "0", format_num_simple(round(old_cost_m2, 2)))
                fields['k'] = inp
                row2.add_widget(f)
            content.add_widget(row2)
        else:
            row = BoxLayout(orientation='horizontal', spacing=8, size_hint_y=None, height=150)
            f, inp = self._labeled_field("СУММА, руб", "0", format_num_simple(item.get('sum')))
            fields['s'] = inp
            row.add_widget(f)
            if via or is_taxi:
                f, inp = self._labeled_field("ТАКСИ Я ЗАПЛАТИЛ" if is_taxi else "ИСПОЛНИТЕЛЮ, руб", "0", format_num_simple(item.get('print_cost') or 0))
                fields['k'] = inp
                row.add_widget(f)
            content.add_widget(row)

        res = Label(text="", markup=True, font_size='18sp', size_hint_y=None, height=130, halign='center', valign='middle')
        res.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        content.add_widget(res)

        def calc(*a):
            if sized:
                l, w, c = safe_float(fields['l'].text), safe_float(fields['w'].text), safe_float(fields['c'].text, 1)
                area = l * w * c
                total = area * safe_float(fields['p'].text)
                cost = area * safe_float(fields['k'].text) if via else 0.0
            else:
                total = safe_float(fields['s'].text)
                cost = safe_float(fields['k'].text) if (via or is_taxi) else 0.0
            return total, cost

        def show(*a):
            total, cost = calc()
            t = f"[b]БЫЛО: {rub(item.get('sum'))} р  »  [color=#00FF00]СТАНЕТ: {rub(total)} р[/color][/b]"
            if via:
                t += f"\n[color=#FFD54F]исполнителю: {rub(cost)} р[/color]"
            elif is_taxi:
                t += f"\n[color=#FFD54F]прибыль: {rub(total - cost)} р[/color]"
            res.text = t
        for inp in fields.values():
            inp.bind(text=show)
        show()

        def save(instance):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            total, cost = calc()
            if sized:
                desc = f"{fields['l'].text or '0'}x{fields['w'].text or '0'} x{fields['c'].text or '1'}шт"
                price = safe_float(fields['p'].text)
                pprice = safe_float(fields['k'].text) if via else 0.0
            else:
                desc, price, pprice = None, None, 0.0
            ok, message = self.apply_order_edit(client, item, round(total, 2), round(cost, 2),
                                                desc=desc, price=price, print_price=pprice)
            if not ok:
                self._stub_popup('ИСПРАВЛЕНИЕ', message)
                return
            if back_cb is not None:
                self.safe_transition(pop, back_cb)
            else:
                self.safe_transition(pop, self.show_order_edit_list, client)

        btn = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.62, 0.42, 1), size_hint_y=None, height=100,
                            bold=True, radius=24, font_size='21sp')
        btn.bind(on_release=save)
        content.add_widget(btn)
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, prev_cb=(back_cb or (lambda: self.show_order_edit_list(client))), cancel_text="ЗАКРЫТЬ"))
        pop.open()

    def save_quick_extra(self, client, day_str, kind, bill, paid=0.0):
        """Такси или допобработка прямо из истории, в выбранный день. Возвращает True/False."""
        app = App.get_running_app()
        pos = [i for i, c in enumerate(app.clients) if c is client] if app else []
        if len(pos) != 1 or bill <= 0 or paid < 0:
            return False
        old = getattr(self, '_order_date_override', None)
        self._order_date_override = day_str
        try:
            if kind == 'taxi':
                return self._final_save(pos[0], f"{format_num_simple(bill)} руб", None, "taxi",
                                        print_cost=paid, order_desc="Такси", price=None,
                                        badge="[ТАКСИ]", print_price=0.0)
            return self._final_save(pos[0], f"{format_num_simple(bill)} руб", None, "dop",
                                    print_cost=0.0, order_desc="Допобработка", price=None,
                                    badge="[ДОП]", print_price=0.0)
        finally:
            self._order_date_override = old

    def show_quick_extra(self, client, day_str, kind, on_done=None):
        is_taxi = kind == 'taxi'
        content = BoxLayout(orientation='vertical', spacing=12, padding=20)
        pop = TopMenuPopup(title=f"{'ТАКСИ' if is_taxi else 'ДОПОБРАБОТКА'} ЗА {day_str}", content=content,
                           size_hint=(0.9, 0.7))
        row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=150)
        if is_taxi:
            f_paid, in_paid = self._labeled_field("Я ЗАПЛАТИЛ, руб", "0")
            f_bill, in_bill = self._labeled_field("КЛИЕНТУ, руб", "так же")
            row.add_widget(f_paid); row.add_widget(f_bill)
        else:
            in_paid = None
            f_bill, in_bill = self._labeled_field("СУММА, руб", "0")
            row.add_widget(f_bill)
        content.add_widget(row)
        if is_taxi:
            share_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=70)
            b_full = RoundedButton(text="ВСЁ КЛИЕНТУ", bg_color=(0.25, 0.32, 0.45, 1), bold=True, font_size='16sp', radius=14)
            b_half = RoundedButton(text="ПОПОЛАМ", bg_color=(0.25, 0.32, 0.45, 1), bold=True, font_size='16sp', radius=14)
            b_full.bind(on_release=lambda x: setattr(in_bill, 'text', ''))
            b_half.bind(on_release=lambda x: setattr(in_bill, 'text', format_num_simple(round(safe_float(in_paid.text) / 2, 2))))
            share_row.add_widget(b_full); share_row.add_widget(b_half)
            content.add_widget(share_row)
        info = Label(text="", markup=True, font_size='17sp', size_hint_y=None, height=130, halign='center', valign='middle')
        info.bind(size=lambda s_, v: setattr(s_, 'text_size', v))
        content.add_widget(info)

        def vals():
            if is_taxi:
                paid = safe_float(in_paid.text)
                bill = safe_float(in_bill.text) if in_bill.text.strip() else paid
                return paid, bill
            return 0.0, safe_float(in_bill.text)

        def show(*a):
            paid, bill = vals()
            if not is_taxi:
                info.text = (f"[b]в долг клиенту: [color=#00FF00]{rub(bill)} р[/color][/b]\n"
                             "[color=#AAB4C8]полностью в прибыль[/color]")
                return
            diff = round(bill - paid, 2)
            if diff < 0:
                tail = f"из моей прибыли: [color=#FF6666]{rub(-diff)} р[/color]"
            elif diff > 0:
                tail = f"в прибыль: [color=#FFD54F]{rub(diff)} р[/color]"
            else:
                tail = "[color=#AAB4C8]в прибыль не идёт[/color]"
            info.text = f"[b]в долг клиенту: [color=#00FF00]{rub(bill)} р[/color][/b]\n{tail}"
        for inp in (in_paid, in_bill):
            if inp is not None:
                inp.bind(text=show)
        show()

        def save(x):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            paid, bill = vals()
            if bill <= 0:
                return
            if not self.save_quick_extra(client, day_str, kind, bill, paid):
                return
            pop.is_dismissing_flag = True
            pop.dismiss()
            if on_done:
                on_done()

        btn = RoundedButton(text="ДОБАВИТЬ В ЗАКАЗ", bg_color=(0.2, 0.6, 0.4, 1), height=90, size_hint_y=None, bold=True)
        btn.bind(on_release=save)
        content.add_widget(btn)
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ОТМЕНА"))
        pop.open()

    def save_day_note(self, client, day_str, text):
        """Комментарий к заказу дня. Пустой текст — удалить. Всё или ничего."""
        app = App.get_running_app()
        if not app or not any(c is client for c in app.clients):
            return False
        snap = snapshot(app)
        try:
            notes = client.setdefault('notes', {})
            text = (text or '').strip()
            if text:
                notes[day_str] = text[:500]
            else:
                notes.pop(day_str, None)
                if not notes:
                    client.pop('notes', None)
            app._op = 'комментарий к заказу ' + day_str
            if app.save_data() is not True:
                raise OSError('не сохранено')
        except Exception:
            restore(app, snap)
            return False
        return True

    def show_day_note_editor(self, client, day_str, on_done=None):
        content = BoxLayout(orientation='vertical', spacing=12, padding=20)
        pop = TopMenuPopup(title=f"КОММЕНТАРИЙ ЗА {day_str}", content=content, size_hint=(0.92, 0.6))
        inp = TextInput(text=str((client.get('notes') or {}).get(day_str) or ''), multiline=True,
                        font_size='18sp', size_hint_y=None, height=260,
                        background_normal='', background_active='', background_color=(0.11, 0.13, 0.19, 1),
                        foreground_color=(1, 1, 1, 1), cursor_color=(0.2, 0.75, 0.84, 1),
                        hint_text="например: забрать в пятницу, оплата наличными")
        content.add_widget(inp)

        def save(x):
            if getattr(pop, 'is_dismissing_flag', False):
                return
            if not self.save_day_note(client, day_str, inp.text):
                self._stub_popup('КОММЕНТАРИЙ', 'Не сохранено, попробуйте ещё раз')
                return
            pop.is_dismissing_flag = True
            pop.dismiss()
            if on_done:
                on_done()

        def delete(x):
            inp.text = ''
            save(x)

        row = BoxLayout(orientation='horizontal', spacing=12, size_hint_y=None, height=90)
        btn = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.6, 0.4, 1), bold=True, font_size='18sp')
        btn.bind(on_release=save)
        row.add_widget(btn)
        if str((client.get('notes') or {}).get(day_str) or '').strip():
            btn_del = RoundedButton(text="УДАЛИТЬ", bg_color=(0.8, 0.3, 0.3, 1), bold=True, font_size='18sp')
            btn_del.bind(on_release=delete)
            row.add_widget(btn_del)
        content.add_widget(row)
        content.add_widget(Widget())
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ОТМЕНА"))
        pop.open()

        def _to_top(dt):   # показать текст с начала, а не последнюю строку
            try:
                inp.cursor = (0, 0)
                inp.scroll_y = 0
            except Exception:
                pass
        Clock.schedule_once(_to_top, 0.15)

    def show_debt_popup(self, idx, prev_cb=None):
        app = App.get_running_app()
        if not app:
            return
        scroll, c = ScrollView(), app.clients[idx]
        content = BoxLayout(orientation='vertical', spacing=30, padding=[18, 16, 18, 16], size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))

        # ── ТЕКУЩИЙ ДОЛГ — крупно, вверху ──
        head = BoxLayout(orientation='vertical', size_hint_y=None, height=228, padding=[16, 16, 16, 18], spacing=6)
        def _draw_head(w, *a):
            w.canvas.before.clear()
            with w.canvas.before:
                Color(0.2, 0.75, 0.84, 1)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[(24, 24)] * 4)
                Color(0.08, 0.10, 0.15, 1)
                RoundedRectangle(pos=(w.x + 3, w.y + 3), size=(w.width - 6, w.height - 6), radius=[(21, 21)] * 4)
        head.bind(pos=_draw_head, size=_draw_head)
        cap_head = Label(text="[b]ТЕКУЩИЙ ДОЛГ[/b]", markup=True, font_size='15sp',
                         color=(0.5, 0.78, 0.85, 1), halign='center', valign='middle', size_hint_y=0.36)
        cap_head.bind(size=lambda s, v: setattr(s, 'text_size', v))
        val_head = Label(text=f"[b][color=#FFD54F]{c.get('debt', '0')} \u20bd[/color][/b]",
                         markup=True, font_size='29sp', halign='center', valign='middle', size_hint_y=0.64)
        val_head.bind(size=lambda s, v: setattr(s, 'text_size', v))
        head.add_widget(cap_head)
        head.add_widget(val_head)
        content.add_widget(head)

        content.add_widget(Label(text="[b]СКОЛЬКО ОТДАЛ (ОТНЯТЬ)[/b]", markup=True, font_size='19sp',
                                 color=(0.4, 0.8, 1, 1), halign='center', valign='middle',
                                 size_hint_y=None, height=40))
        in_minus = _dark_input(hint_text="Сумма оплаты...", input_type='number', input_filter='float')
        content.add_widget(_bordered_field(in_minus, (0.4, 0.8, 1, 1), 172, 0.6))
        content.add_widget(Label(text="ИЛИ ИЗМЕНИТЬ ДОЛГ ВРУЧНУЮ", font_size='15sp',
                                 color=(0.55, 0.6, 0.66, 1), halign='center', valign='middle',
                                 size_hint_y=None, height=34))
        in_d = _dark_input(text=str(c.get('debt', '0')), input_type='number', input_filter='float')
        content.add_widget(_sign_field(in_d, (0.45, 0.5, 0.6, 1), 156))
        btn = RoundedButton(text="СОХРАНИТЬ", bg_color=(0.2, 0.62, 0.42, 1), height=116, size_hint_y=None,
                            bold=True, radius=24, font_size='22sp')
        pop = TopMenuPopup(title=c.get('name', '').upper(), content=scroll, size_hint=(0.94, 0.82))
        pop.background_color = (0.043, 0.055, 0.08, 1)

        def save_debt(instance):
            if getattr(pop, 'is_dismissing_flag', False): return
            pop.is_dismissing_flag = True
            minus_val = safe_float(in_minus.text)
            d_val = payment_result(c.get('debt', '0'), minus_val) if minus_val > 0 else in_d.text
            ok, message = change_balance(app, c, d_val, op='оплата' if minus_val > 0 else 'правка долга')
            if not ok:
                pop.is_dismissing_flag = False
                self._stub_popup('ДОЛГ', message)
                return
            self.refresh_list()
            pop.dismiss()

        btn.bind(on_release=save_debt)
        content.add_widget(btn)
        content.add_widget(Widget(size_hint_y=None, height=10))
        content.add_widget(self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ"))
        content.add_widget(Widget(size_hint_y=None, height=350))
        scroll.add_widget(content)
        pop.open()

    def show_add_popup(self, *args):
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', spacing=20, padding=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        in_n = TextInput(background_normal='', background_active='', background_color=(0.17, 0.20, 0.27, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.55, 0.6, 0.68, 1), cursor_color=(0.2, 0.75, 0.84, 1), hint_text="Имя...", multiline=False, font_size='22sp', size_hint_y=None, height=100)
        btn = RoundedButton(text="ДОБАВИТЬ", bg_color=(0.2, 0.6, 0.4, 1), height=110, size_hint_y=None, bold=True)
        pop = TopMenuPopup(title="НОВЫЙ КЛИЕНТ", content=scroll, size_hint=(0.9, 0.6))

        def save_new(instance):
            if in_n.text.strip():
                if getattr(pop, 'is_dismissing_flag', False): return
                pop.is_dismissing_flag = True
                app = App.get_running_app()
                snap = snapshot(app)
                app.clients.append({'name': in_n.text.strip(), 'debt': '0'})
                ok, message = commit(app, snap)
                if not ok:
                    pop.is_dismissing_flag = False
                    self._stub_popup('НОВЫЙ КЛИЕНТ', message)
                    return
                self.refresh_list(); pop.dismiss()

        btn.bind(on_release=save_new)
        content.add_widget(in_n); content.add_widget(btn)
        content.add_widget(self.get_bottom_buttons(pop, cancel_text="ЗАКРЫТЬ"))
        content.add_widget(Widget(size_hint_y=None, height=350))
        scroll.add_widget(content); pop.open()

    def show_malevich_menu(self, idx, prev_cb=None):
        app = App.get_running_app()
        if not app:
            return
        content = BoxLayout(orientation='vertical', spacing=20, padding=20)
        c_name = app.clients[idx].get('name', 'КРЕДИТОР').upper()
        pop = AppPopup(title=f"{c_name} -> НАСТРОЙКИ", content=content, size_hint=(0.9, 0.6))
        b_edit = RoundedButton(text="ИЗМЕНИТЬ ДОЛГ", bg_color=(0.2, 0.5, 0.8, 1), height=140, size_hint_y=None, font_size='24sp', bold=True)
        b_edit.bind(on_release=lambda x: self.safe_transition(pop, self.show_debt_popup, idx, prev_cb=lambda p=None: self.show_malevich_menu(idx, prev_cb)))
        b_reset = RoundedButton(text="ОБНУЛИТЬ ДОЛГ", bg_color=(0.7, 0.1, 0.1, 1), height=140, size_hint_y=None, font_size='24sp', bold=True)

        def confirm_reset(instance):
            p_conf = AppPopup(title="ВНИМАНИЕ", content=BoxLayout(orientation='vertical', spacing=20, padding=20), size_hint=(0.85, 0.5))
            btn_yes = RoundedButton(text="ДА, ОБНУЛИТЬ", bg_color=(0.8, 0.2, 0.2, 1), height=100, size_hint_y=None, bold=True)

            def on_yes(x):
                if getattr(p_conf, 'is_dismissing_flag', False): return
                p_conf.is_dismissing_flag = True
                cr = app.clients[idx]
                snap = snapshot(app)
                cr.setdefault('archived_history', []).extend(cr.get('history', []))
                cr.update({'debt': '0', 'zakupka_total': '0', 'history': []})
                ok, message = commit(app, snap, 'обнуление исполнителя')
                if not ok:
                    p_conf.is_dismissing_flag = False
                    self._stub_popup('ИСПОЛНИТЕЛЬ', message)
                    return
                self.refresh_list()
                p_conf.dismiss()
                if not getattr(pop, 'is_dismissing_flag', False):
                    pop.is_dismissing_flag = True
                    pop.dismiss()

            btn_yes.bind(on_release=on_yes)
            p_conf.content.add_widget(Label(text=f"Обнулить долг и историю\nтолько для {c_name}?", halign='center'))
            p_conf.content.add_widget(btn_yes)
            p_conf.content.add_widget(self.get_bottom_buttons(p_conf, cancel_text="ЗАКРЫТЬ"))
            p_conf.open()

        b_reset.bind(on_release=confirm_reset)
        for w in (b_edit, b_reset, self.get_bottom_buttons(pop, prev_cb, cancel_text="ЗАКРЫТЬ")): content.add_widget(w)
        pop.open()


class BusinessApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.last_popup_close = 0
        self.active_popups = 0

    def build(self):
        try:
            self.load_data()
        except Exception as exc:
            return self._load_error_screen(exc)
        sm = ScreenManager()
        sm.add_widget(MainMenu(name='main_menu'))
        sm.add_widget(ClientsScreen(name='clients_screen'))
        notes = []
        if getattr(self, 'role_warning', None):
            notes.append('Не удалось однозначно определить служебные карточки: ' +
                         ', '.join(self.role_warning) + '. Расчёты оставлены как раньше.')
        try:
            notes.extend(check_integrity(self))
        except Exception as exc:
            notes.append('Перепроверка не выполнена: ' + str(exc))
        self.integrity_notes = notes
        if notes:
            shown = notes[:6] + ([f'… и ещё {len(notes) - 6}'] if len(notes) > 6 else [])
            Clock.schedule_once(lambda dt: sm.get_screen('clients_screen')._stub_popup(
                'ПЕРЕПРОВЕРКА', '\n'.join(shown) + '\nДанные не изменены. Сообщите разработчику.'), 1)
        Clock.schedule_once(lambda dt: self._daily_copy(), 4)
        return sm

    def _daily_copy(self):
        """Тихая копия базы раз в день в «Документы» (Алексей 01.12: сам нажимать не будет).
        Любая ошибка — молча: приложение работает как обычно."""
        try:
            transfer.daily_copy(self, BASE_PATH)
        except Exception:
            pass

    # Постоянные роли служебных карточек: role = remainder / white / black.
    # Исполнитель определяется флагом is_creditor. Имя роль не определяет.
    SPECIAL_ROLES = ('remainder', 'white', 'black')
    DEFAULT_ROLE_NAMES = {'remainder': ('баннер остаток', 'олег', 'олега'),
                          'white': ('белый банер', 'белый баннер'),
                          'black': ('черный банер', 'чёрный банер', 'черный баннер', 'чёрный баннер')}

    @staticmethod
    def _legacy_role(c):
        """Как старая версия определяла роль по имени — только для однократной миграции."""
        n = c.get('name', '').lower().strip()
        if c.get('is_creditor') or n == "малевич":
            return 'creditor'
        if n in ("олега", "олег", "баннер остаток"):
            return 'remainder'
        if "белый" in n and "олег" not in n:
            return 'white'
        if ("черный" in n or "чёрный" in n) and "олег" not in n:
            return 'black'
        return None

    def migrate_roles(self):
        """Однократно закрепить роли за подтверждёнными служебными карточками.
        Неоднозначные случаи не угадываются: роль не назначается, список — в role_warning."""
        self.role_warning = []
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('roles_version') == 1:
            return
        for c in self.clients:
            if c.get('name', '').lower().strip() == "малевич" and not c.get('role'):
                c['is_creditor'] = True
        for role in self.SPECIAL_ROLES:
            if any(c.get('role') == role for c in self.clients):
                continue
            found = [c for c in self.clients if not c.get('role') and not c.get('is_creditor')
                     and self._legacy_role(c) == role]
            if len(found) > 1:
                exact = [c for c in found if c.get('name', '').lower().strip() in self.DEFAULT_ROLE_NAMES[role]]
                if len(exact) == 1:
                    found = exact
            if len(found) == 1:
                found[0]['role'] = role
            elif found:
                self.role_warning.extend(c.get('name', '') for c in found)
        extra['roles_version'] = 1

    def _load_error_screen(self, exc):
        """База не прочиталась: ничего не записываем и понятно объясняем, вместо закрытия."""
        self.load_failed = True
        box = BoxLayout(orientation='vertical', padding=30, spacing=20)
        msg = Label(text=('[b]НЕ УДАЛОСЬ ОТКРЫТЬ ДАННЫЕ[/b]\n\n'
                          'Ваши файлы не удалены и не изменены.\n'
                          'Программа ничего не записывала.\n\n'
                          'Сообщите разработчику и пришлите этот экран.\n\n'
                          f'[size=13sp]{exc}\n{DATA_FILE}[/size]'),
                    markup=True, halign='center', valign='middle', font_size='18sp')
        msg.bind(size=lambda s, v: setattr(s, 'text_size', v))
        btn = RoundedButton(text='ЗАКРЫТЬ', bg_color=(0.6, 0.2, 0.2, 1), size_hint_y=None, height=100, bold=True)
        btn.bind(on_release=lambda x: self.stop())
        box.add_widget(msg)
        box.add_widget(btn)
        return box

    def get_special_clients(self):
        m_indices = [i for i, c in enumerate(self.clients) if c.get('is_creditor')]
        found = {}
        for role in self.SPECIAL_ROLES:
            idx = next((i for i, c in enumerate(self.clients)
                        if c.get('role') == role and not c.get('is_creditor')), None)
            if idx is None:
                # Только для неоднозначной старой базы: прежнее поведение, чтобы итоги не изменились.
                for i, c in enumerate(self.clients):
                    if not c.get('role') and not c.get('is_creditor') and self._legacy_role(c) == role:
                        idx = i
            found[role] = idx
        return m_indices, found['remainder'], found['white'], found['black']

    def plenka_index(self):
        """Карточка «ПЛЁНКА» (role='plenka'): минус за закупленную плёнку, гасится своей печатью плёнки."""
        return next((i for i, c in enumerate(self.clients)
                     if c.get('role') == 'plenka' and not c.get('is_creditor')), None)

    def special_set(self):
        """Все служебные карточки (не клиенты): исполнители, остаток, банер, плёнка."""
        m_indices, o_idx, b_idx, c_idx = self.get_special_clients()
        return set(m_indices) | {i for i in (o_idx, b_idx, c_idx, self.plenka_index()) if i is not None}

    def ensure_default_clients(self):
        m_indices, o_idx, b_idx, c_idx = self.get_special_clients()
        if o_idx is None:
            self.clients.insert(0, {'name': 'БАННЕР ОСТАТОК', 'debt': '0', 'm_total': '75', 'm_remain': '75',
                                    'role': 'remainder'})
        if not any(c.get('is_creditor') for c in self.clients):
            m_exists = False
            for c in self.clients:
                if c.get('name', '').upper() == 'МАЛЕВИЧ' and not c.get('role'):
                    c['is_creditor'] = True
                    m_exists = True
                    break
            if not m_exists:
                self.clients.insert(1, {'name': 'МАЛЕВИЧ', 'debt': '0', 'is_creditor': True})
        if b_idx is None:
            self.clients.append({'name': 'БЕЛЫЙ БАНЕР', 'debt': '0', 'role': 'white'})
        if c_idx is None:
            self.clients.append({'name': 'ЧЕРНЫЙ БАНЕР', 'debt': '0', 'role': 'black'})
        if self.plenka_index() is None:
            self.clients.append({'name': 'ПЛЁНКА', 'debt': '0', 'role': 'plenka'})

    def get_totals(self):
        m_indices, o_idx, b_idx, c_idx = self.get_special_clients()
        p_idx = self.plenka_index()
        tot_debt = my_debt = banner_deficit = 0.0
        for i, client in enumerate(self.clients):
            val = safe_float(client.get('debt', 0))
            if i in m_indices:
                my_debt += val
            elif i in (b_idx, c_idx, p_idx):
                banner_deficit += val
            elif i != o_idx:
                tot_debt += val
        # Минус рулона (БЕЛЫЙ/ЧЕРНЫЙ) в прибыль не входит: заказы сначала гасят минус,
        # и только остаток идёт в прибыль (profit_model 2).
        real_profit = round(tot_debt + safe_float(self.profit_correction), 2)
        if abs(real_profit) < 0.01:
            real_profit = 0.0
        return tot_debt, my_debt, banner_deficit, real_profit

    def material_price_m2(self, color):
        """Цена материала за м² по последней закупке этого цвета (заплатил ÷ метры ÷ ширина).
        Нет своей — берётся цена другого банера; нет никакой — 0."""
        prices = {}
        for r in getattr(self, 'rolls', None) or []:
            if safe_float(r.get('price_m2')) > 0:
                prices.setdefault(r.get('color', 'white'), safe_float(r.get('price_m2')))
        if color in prices:
            return prices[color]
        for c in ('black', 'white', 'plenka'):
            if c in prices:
                return prices[c]
        return 0.0

    def order_material_cost(self, h):
        """Материал заказа для чистой прибыли: длина по чистому размеру (без полей) × вся ширина рулона
        (обрезок по ширине идёт в мусор) × цена за м². Рулон при этом списывается с полями, как раньше."""
        color = order_roll_color(h)
        if color is None:
            return 0.0
        roll = next((r for r in getattr(self, 'rolls', None) or [] if r.get('color', 'white') == color), None)
        width = safe_float(roll.get('width')) if roll else 0.0
        width = width or 3.2
        sz = parse_size(h.get('desc'))
        if sz:
            meters = roll_length(sz[0], sz[1], sz[2], width, margin=0)
        else:                                   # размера нет — по списанным метрам
            meters = safe_float(h.get('roll_m'))
        return round(meters * width * self.material_price_m2(color), 2)

    def profit_percent(self):
        """Чистая доля, %: (сумма заказов − исполнителю − материал) ÷ сумма заказов.
        Материал — по метрам рулона с полями и обрезками × ширина × цена м² закупки.
        Считается по заказам из истории прибыли. None — считать не из чего."""
        orders = {}
        for c in self.clients:
            for h in c.get('history', []) + c.get('archived_history', []):
                if h.get('oid'):
                    orders[h['oid']] = h
        revenue = cost = 0.0
        _ss = (getattr(self, '_extra_data', None) or {}).get('stats_since')
        _since = None
        for _fmt in ('%d.%m.%y %H:%M:%S', '%d.%m.%y %H:%M'):
            try:
                _since = datetime.strptime(_ss, _fmt) if _ss else None
                break
            except ValueError:
                continue
        for p_ in getattr(self, 'profit_log', None) or []:
            h = orders.get(p_.get('oid'))
            if h is None:
                continue
            if _since is not None:
                try:
                    if datetime.strptime(str(p_.get('date', ''))[:14], '%d.%m.%y %H:%M') <= _since:
                        continue
                except ValueError:
                    pass
            revenue += safe_float(h.get('sum'))
            cost += safe_float(h.get('print_cost')) + self.order_material_cost(h)
        if cost < 1 or revenue < 1:
            return None
        # Алексей 25.11: «совсем чистые» — какая часть денег клиентов осталась мне (от суммы заказов)
        return round((revenue - cost) / revenue * 100)

    def current_profit(self):
        """Текущая прибыль = общая минус всё, что отдано («ОТДАЛ»). Общая не меняется."""
        return round(self.get_totals()[3] - safe_float(getattr(self, 'profit_taken', '0')), 2)

    def current_since(self):
        """Дата последнего обнуления текущей ('11.11.26 16:16') или None — тогда текущая = общая."""
        for t in reversed(list(getattr(self, 'profit_takes', []) or [])):
            if t.get('kind') == 'обнулено':
                return t.get('date')
        return None

    def take_profit(self, amount=None, reset=False, set_to=None, note=''):
        """Текущая прибыль: «ВЫЧЕСТЬ» сумму, «СДЕЛАТЬ =» точное значение или «ОБНУЛИТЬ».
        Каждая запись хранит, на сколько изменилось «отдано» (delta), — её можно удалить. Всё или ничего."""
        old_taken = getattr(self, 'profit_taken', '0')
        old_takes = list(getattr(self, 'profit_takes', []) or [])
        cur = self.current_profit()
        if reset:
            delta, kind = cur, 'обнулено'
        elif set_to is not None:
            txt = str(set_to).strip()
            if not txt:
                return False, 'Впишите сумму'
            delta, kind = round(cur - safe_float(txt), 2), 'исправлено'
        else:
            delta, kind = round(safe_float(amount), 2), 'вычтено'
            if delta <= 0:
                return False, 'Впишите сумму больше 0'
        if abs(delta) < 0.005:
            return False, 'Ничего не изменилось'
        try:
            self.profit_taken = format_num_simple(round(safe_float(old_taken) + delta, 2)).replace(' ', '')
            entry = {'id': uuid.uuid4().hex[:10], 'date': datetime.now().strftime('%d.%m.%y %H:%M'),
                     'amount': format_num_simple(delta).replace(' ', ''), 'kind': kind,
                     'before': round(cur, 2), 'after': round(cur - delta, 2)}
            if (note or '').strip():
                entry['note'] = note.strip()[:200]
            self.profit_takes = (old_takes + [entry])[-300:]
            self._op = f'текущая прибыль: {kind} {delta}'
            if self.save_data() is not True:
                raise OSError('не сохранено')
        except Exception as exc:
            self.profit_taken, self.profit_takes = old_taken, old_takes
            return False, 'Не сохранено, всё как было: ' + str(exc)
        return True, 'Сохранено'

    def undo_take(self, entry):
        """Удалить запись из истории текущей прибыли — её сумма возвращается."""
        old_taken = getattr(self, 'profit_taken', '0')
        old_takes = list(getattr(self, 'profit_takes', []) or [])
        pos = [k for k, e in enumerate(old_takes) if e is entry]
        if len(pos) != 1:
            return False, 'Запись уже удалена'
        try:
            self.profit_taken = format_num_simple(round(safe_float(old_taken) - safe_float(entry.get('amount')), 2)).replace(' ', '')
            self.profit_takes = old_takes[:pos[0]] + old_takes[pos[0] + 1:]
            self._op = 'текущая прибыль: удалена запись'
            if self.save_data() is not True:
                raise OSError('не сохранено')
        except Exception as exc:
            self.profit_taken, self.profit_takes = old_taken, old_takes
            return False, 'Не сохранено, всё как было: ' + str(exc)
        return True, 'Удалено'

    def _has_real_data(self):
        for c in self.clients:
            name = c.get('name', '').upper()
            is_default = name in ('БАННЕР ОСТАТОК', 'МАЛЕВИЧ', 'БЕЛЫЙ БАНЕР', 'ЧЕРНЫЙ БАНЕР', 'ЧЁРНЫЙ БАНЕР')
            if not is_default:
                return True
            if safe_float(c.get('debt', 0)) != 0:
                return True
            if c.get('history'):
                return True
            if c.get('purchase_log'):
                return True
        return False

    def _restore_from_backup(self):
        try:
            bdir = os.path.join(BASE_PATH, "backups")
            if not os.path.isdir(bdir):
                return False
            files = sorted(os.path.join(bdir, x) for x in os.listdir(bdir)
                           if x.startswith("business_data_") and x.endswith(".json"))
            for path in reversed(files):   # начиная с самой свежей копии
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if data.get("clients"):
                        if not isinstance(data, dict) or not isinstance(data.get("clients"), list):
                            raise ValueError("Неверный формат данных")
                        self._extra_data = dict(data)
                        self.clients = data.get("clients", [])
                        self.prices = data.get("prices", ["160", "200", "220", "250"])
                        self.plenka_prices = data.get("plenka_prices", ["250", "300", "350", "400"])
                        self.profit_correction = data.get("profit_correction", "0")
                        self.print_cost = data.get("print_cost", "55")
                        self.profit_log = data.get("profit_log", [])
                        self.rolls = data.get("rolls", [])
                        self.journal = data.get("journal", [])
                        self.profit_taken = data.get("profit_taken", "0")
                        self.profit_takes = data.get("profit_takes", [])
                        self._rolls_key_present = ("rolls" in data)
                        return True
                except Exception:
                    continue
            return False
        except Exception:
            return False

    def load_data(self):
        loaded = False
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if not isinstance(data, dict) or not isinstance(data.get("clients"), list):
                        raise ValueError("Неверный формат данных")
                    self._extra_data = dict(data)
                    self.clients = data.get("clients", [])
                    self.prices = data.get("prices", ["160", "200", "220", "250"])
                    self.plenka_prices = data.get("plenka_prices", ["250", "300", "350", "400"])
                    self.profit_correction = data.get("profit_correction", "0")
                    self.print_cost = data.get("print_cost", "55")
                    self.profit_log = data.get("profit_log", [])
                    self.rolls = data.get("rolls", [])
                    self.journal = data.get("journal", [])
                    self.profit_taken = data.get("profit_taken", "0")
                    self.profit_takes = data.get("profit_takes", [])
                    self._rolls_key_present = ("rolls" in data)
                    loaded = True
            except Exception:
                loaded = False
        if not loaded and os.path.exists(DATA_FILE):
            # Каждое повреждённое содержимое — в свой файл; старые копии не перезаписываются.
            # Если копию сделать не удалось — исключение: исходный файл не будет заменён.
            import shutil
            stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            damaged = f"{DATA_FILE}.damaged_{stamp}_{uuid.uuid4().hex[:6]}"
            shutil.copy2(DATA_FILE, damaged)
            with open(DATA_FILE, 'rb') as a, open(damaged, 'rb') as b:
                if a.read() != b.read():
                    raise OSError('Копия повреждённой базы не совпала с оригиналом')
        if not loaded:
            # основной файл отсутствует или повреждён — пробуем свежую резервную копию,
            # и только если её нет — грузим пустую заготовку
            if not self._restore_from_backup():
                if os.path.exists(DATA_FILE) or os.path.isdir(os.path.join(BASE_PATH, "backups")):
                    raise RuntimeError("Данные повреждены. Исходные файлы сохранены; требуется восстановление")
                self.load_defaults()
        self.migrate_roles()
        self.ensure_default_clients()
        ensure_ids(self.clients)
        self.migrate_profit_model()
        self.migrate_roll_writeoff()
        self.migrate_roll_writeoff_per_client()
        if getattr(self, 'journal', None) is None:
            self.journal = []
        self._journal_base = journal_balances(self)
        self.migrate_oleg_black_2311()          # после основы журнала — чтобы +11 760 Олегу попало в журнал
        self.migrate_material_price()
        self.migrate_stats_since_from_zero()
        self.migrate_malevich_own_3011()
        self.migrate_roll_any_1712()
        self._migrate_rolls_if_needed()
        self.save_data()

    def migrate_roll_writeoff(self):
        """Однократно (4.5): заказы «Свой рулон» за 23.11.26, записанные до автосписания,
        списывают метры с остатка — так попросил Алексей (чёрный 13.5 → −18.2 м)."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('roll_writeoff_2311b'):     # «b»: теперь и заказы через исполнителя (рулоны у Олега)
            return
        todo = []
        for c in self.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history', []):
                if str(h.get('date', '')).startswith('23.11.26') and 'roll_m' not in h:
                    todo.append((str(h.get('date', '')), c, h))
        todo.sort(key=lambda t: t[0])
        for _, c, h in todo:
            consume_roll_for_order(self, c, h)
        extra['roll_writeoff_2311b'] = True

    def migrate_malevich_own_3011(self):
        """Однократно (4.36): Малевич печатает на своём материале (со слов Алексея 30.11). Его карточке
        own_material; заказам через него за 30.11.26 — his_material, списанные метры возвращаются на рулон."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('malevich_own_3011'):
            return
        mals = [c for c in self.clients if c.get('is_creditor')
                and 'МАЛЕВИЧ' in str(c.get('name', '')).upper().replace('Ё', 'Е')]
        for m in mals:
            m['own_material'] = True
        cids = {m.get('cid') for m in mals if m.get('cid')}
        for c in self.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history', []):
                if not (h.get('via_malevich') and h.get('creditor_id') in cids
                        and str(h.get('date', '')).startswith('30.11.26')):
                    continue
                h['his_material'] = True
                back = safe_float(h.get('roll_m'))
                roll = next((r for r in getattr(self, 'rolls', None) or [] if r.get('rid') == h.get('roll_rid')), None)
                if back > 0 and roll is not None:
                    left = round(safe_float(roll.get('remain')) + back, 2)
                    roll['remain'] = money(left)
                    add_roll_log(self, {'kind': 'добавлено', 'm': back, 'left': left, 'color': roll.get('color'),
                                        'width': roll.get('width'), 'note': 'материал Малевича',
                                        'who': f"{c.get('name', '')}: {str(h.get('desc', '')).strip()}"})
                h['roll_m'] = 0.0
        extra['malevich_own_3011'] = True

    def migrate_stats_since_from_zero(self):
        """Однократно (4.12): Алексей обнулил прибыль карандашом 25.11 в 4.11 — тогда время «с нуля» не
        запоминалось. Берём время последней «правки прибыли» за 25.11.26 из журнала."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('stats_since_2511') or extra.get('stats_since'):
            extra['stats_since_2511'] = True
            return
        last = None
        for j in getattr(self, 'journal', None) or []:
            if j.get('cid') == '__profit__' and j.get('op') == 'правка прибыли' and str(j.get('t', '')).startswith('2026-11-25'):
                last = j
        if last is not None:
            t = str(last.get('t', ''))          # '2026-11-25 10:30:12'
            extra['stats_since'] = f"{t[8:10]}.{t[5:7]}.{t[2:4]} {t[11:19]}"
        extra['stats_since_2511'] = True

    def migrate_material_price(self):
        """Однократно (4.11): цена чёрного по закупке 23.11 — 11 760 ÷ (75 × 3.2) = 49 ₽/м² (со слов Алексея)."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('price_m2_2311'):
            return
        for r in getattr(self, 'rolls', None) or []:
            if r.get('color') == 'black' and not safe_float(r.get('price_m2')):
                w = safe_float(r.get('width')) or 3.2
                r['price_m2'] = round(11760 / (75 * w), 2)
                break
        for r in getattr(self, 'rolls', None) or []:       # белый — 45 ₽/м² (со слов Алексея, 25.11)
            if r.get('color') == 'white' and not safe_float(r.get('price_m2')):
                r['price_m2'] = 45.0
                break
        extra['price_m2_2311'] = True

    def migrate_roll_any_1712(self):
        """Однократно (4.47, просьба Алексея 17.12): заказы за 17.12.26 не на моём рулоне (материал клиента,
        привезённый, доп.) ушли в прибыль — переносим их прибыль в окупаемость рулона, как по новому правилу:
        сначала чёрный, остаток — белый. Каждый заказ — своей строкой в журнале."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('roll_any_1712'):
            return
        _, _, w_idx, b_idx = self.get_special_clients()
        items = {}
        for c in self.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history', []):
                if h.get('oid'):
                    items[h['oid']] = h
        for log in list(getattr(self, 'profit_log', None) or []):
            if not str(log.get('date', '')).startswith('17.12.26'):
                continue
            h = items.get(log.get('oid'))
            if not h:
                continue
            m = h.get('mode') or ''
            if m == 'taxi' or 'banner_white' in m or 'banner_black' in m or 'plenka' in m:
                continue
            if safe_float(log.get('to_roll')) > 0.004 or safe_float(h.get('banner_deduction')) > 0.004:
                continue
            avail = round(safe_float(log.get('profit')), 2)
            if avail <= 0.004:
                continue
            moved = 0.0
            for key, ri in (('banner_deduction', b_idx), ('banner_deduction2', w_idx)):
                if ri is None or avail - moved <= 0.004:
                    continue
                rc = self.clients[ri]
                debt = safe_float(rc.get('debt', 0))
                if debt <= 0.004:
                    continue
                d = round(min(debt, avail - moved), 2)
                rc['debt'] = format_num_simple(round(debt - d, 2))
                h[key] = d
                h[key + '_id'] = rc['cid']
                if key == 'banner_deduction2':
                    h['banner_deduction2_idx'] = ri
                moved = round(moved + d, 2)
            if moved <= 0.004:
                continue
            self.profit_correction = str(round(safe_float(self.profit_correction) - moved, 2))
            log['profit'] = round(avail - moved, 2)
            log['to_roll'] = round(safe_float(log.get('to_roll')) + moved, 2)
            self._op = f"заказ: {log.get('name', '')} {log.get('desc', '')} (в рулон, 17.12)"
            self.save_data()
        extra['roll_any_1712'] = True

    def migrate_oleg_black_2311(self):
        """Однократно (4.10): закупку чёрного 23.11.26 на 11 760 оплатил Олег — прибавить к моему долгу ему
        (просьба Алексея). Только если такая закупка есть в журнале."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('oleg_black_2311'):
            return
        _, _, _, bb = self.get_special_clients()
        oleg = next((c for c in self.clients if c.get('is_creditor')
                     and str(c.get('name', '')).strip().upper() == 'ОЛЕГ'), None)
        if bb is None or oleg is None:
            return
        cid = self.clients[bb].get('cid')
        found = any(j.get('cid') == cid and str(j.get('op', '')).startswith('закупка')
                    and str(j.get('t', '')).startswith('2026-11-23')
                    and abs(safe_float(j.get('now')) - safe_float(j.get('was')) - 11760) < 0.5
                    for j in getattr(self, 'journal', None) or [])
        if found:
            oleg['debt'] = format_num_simple(round(safe_float(oleg.get('debt', 0)) + 11760, 2))
            self._op = 'закупка банера: заплатил ОЛЕГ (чёрный 23.11)'
        extra['oleg_black_2311'] = True

    def migrate_roll_writeoff_per_client(self):
        """Однократно (4.7): раскладка теперь внутри одного клиента. Заказы за 23.11.26, которые в 4.6
        «встали рядом» с чужими (списано 0 м), пересчитываются отдельно (Серега после Малевича)."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('roll_writeoff_2311c'):
            return
        todo = []
        for c in self.clients:
            if c.get('is_creditor'):
                continue
            for h in c.get('history', []):
                if (str(h.get('date', '')).startswith('23.11.26') and 'roll_m' in h
                        and safe_float(h.get('roll_m')) <= 0 and order_roll_color(h)):
                    todo.append((str(h.get('date', '')), c, h))
        todo.sort(key=lambda t: t[0])
        for _, c, h in todo:
            h.pop('roll_m', None)
            consume_roll_for_order(self, c, h)
        extra['roll_writeoff_2311c'] = True

    def migrate_profit_model(self):
        """Однократно: прибыль считается без минуса рулона. Чтобы цифры на экране не прыгнули,
        текущий минус рулона переносится в поправку. Старые записи «предполаг.» в истории
        прибыли переписываются: сколько ушло в рулон и сколько в прибыль (суммы не меняются)."""
        extra = getattr(self, '_extra_data', None)
        if extra is None:
            extra = self._extra_data = {}
        if extra.get('profit_model') == 2:
            return
        _, _, b_idx, c_idx = self.get_special_clients()
        deficit = sum(safe_float(self.clients[i].get('debt', 0)) for i in (b_idx, c_idx) if i is not None)
        self.profit_correction = str(round(safe_float(self.profit_correction) - deficit, 2))
        orders = {}
        for c in self.clients:
            for h in c.get('history', []) + c.get('archived_history', []):
                if h.get('oid'):
                    orders[h['oid']] = h
        for p_ in getattr(self, 'profit_log', None) or []:
            if not p_.get('assumed'):
                continue
            h = orders.get(p_.get('oid'))
            if h is not None:
                ded = round(safe_float(h.get('banner_deduction')) + safe_float(h.get('banner_deduction2')), 2)
                p_['profit'] = round(safe_float(p_.get('profit')) - ded, 2)
                p_['to_roll'] = ded
            p_.pop('assumed', None)
        extra['profit_model'] = 2

    def _migrate_rolls_if_needed(self):
        # если ключа rolls в файле ещё не было — перенесём текущий остаток
        # (БАННЕР ОСТАТОК) как первый белый рулон 3.2, чтобы не потерять метры
        if getattr(self, '_rolls_key_present', False):
            return
        if not hasattr(self, 'rolls') or self.rolls is None:
            self.rolls = []
        if self.rolls:
            return
        _, o_idx, _, _ = self.get_special_clients()
        if o_idx is not None:
            rem = safe_float(self.clients[o_idx].get('m_remain', 0))
            tot = safe_float(self.clients[o_idx].get('m_total', 0))
            if rem > 0 or tot > 0:
                self.rolls.append({
                    'color': 'white',
                    'width': '3.2',
                    'total': format_num_simple(tot if tot > 0 else rem),
                    'remain': format_num_simple(rem)
                })
        self._rolls_key_present = True

    def load_defaults(self):
        self.clients = []
        self.prices, self.plenka_prices = ["160", "200", "220", "250"], ["250", "300", "350", "400"]
        self.profit_correction, self.print_cost = "0", "55"
        self.profit_log = []
        self.rolls = []
        self._rolls_key_present = False
        self.journal = []
        self.profit_taken = "0"
        self.profit_takes = []

    def _write_backup(self, text):
        try:
            if not self._has_real_data():
                return
            now = time.time()
            if now - getattr(self, '_last_backup_ts', 0) < 90:   # не чаще раза в ~1.5 мин
                return
            self._last_backup_ts = now
            bdir = os.path.join(BASE_PATH, "backups")
            os.makedirs(bdir, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            with open(os.path.join(bdir, f"business_data_{stamp}.json"), "w", encoding="utf-8") as f:
                f.write(text)
            files = sorted(os.path.join(bdir, x) for x in os.listdir(bdir)
                           if x.startswith("business_data_") and x.endswith(".json"))
            for old in files[:-40]:   # держим последние 40 копий
                try:
                    os.remove(old)
                except Exception:
                    pass
        except Exception:
            pass

    def _current_data(self):
        ensure_ids(self.clients)
        data = dict(getattr(self, '_extra_data', {}))
        data.update({"clients": self.clients, "prices": self.prices,
                     "plenka_prices": self.plenka_prices,
                     "profit_correction": self.profit_correction,
                     "print_cost": getattr(self, 'print_cost', "55"),
                     "profit_log": getattr(self, 'profit_log', []),
                     "rolls": getattr(self, 'rolls', []),
                     "journal": getattr(self, 'journal', []),
                     "profit_taken": getattr(self, 'profit_taken', "0"),
                     "profit_takes": getattr(self, 'profit_takes', [])})
        return data

    def write_verified_backup(self):
        """Обязательная копия всей базы (без ограничения по времени); проверяется чтением."""
        text = json.dumps(self._current_data(), ensure_ascii=False, indent=4, allow_nan=False)
        # Отдельная папка: обычная ротация 40 копий её не удаляет.
        bdir = os.path.join(BASE_PATH, "backups", "before_reset")
        os.makedirs(bdir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(bdir, f"before_reset_{stamp}.json")
        n = 1
        while os.path.exists(path):
            path = os.path.join(bdir, f"before_reset_{stamp}_{n}.json")
            n += 1
        atomic_write(path, json.loads(text))
        with open(path, "r", encoding="utf-8") as f:
            if f.read() != text:
                raise OSError("Копия не совпадает с базой")
        return path

    def save_data(self):
        """Записать базу. Каждое изменение долга и прибыли попадает в журнал (было → стало)."""
        if getattr(self, 'load_failed', False):
            raise OSError('База не открыта — запись запрещена')
        ensure_ids(self.clients)
        if getattr(self, 'journal', None) is None:
            self.journal = []
        before_net = journal_balances(self)
        entries = journal_entries(getattr(self, '_journal_base', None), before_net,
                                  getattr(self, '_op', '') or 'изменение')
        self._op = ''
        net_partners(self)
        balances = journal_balances(self)
        if getattr(self, '_journal_base', None) is not None:
            entries += journal_entries(before_net, balances, 'взаимозачёт')
        self.journal.extend(entries)
        try:
            text = atomic_write(DATA_FILE, self._current_data())
        except Exception:
            if entries:
                del self.journal[len(self.journal) - len(entries):]
            raise
        self._journal_base = balances
        if len(self.journal) > JOURNAL_LIMIT:
            del self.journal[:len(self.journal) - JOURNAL_LIMIT]
        self._write_backup(text)
        return True


if __name__ == '__main__':
    BusinessApp().run()
