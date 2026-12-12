"""Read-only spell permit list for the connected Archipelago slot."""

from collections import Counter, defaultdict

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.utils import escape_markup

from .Game import wow_game_names
from .logic.catalog import SPELL_PERMITS, SPELL_PERMIT_SPECS
from .logic.tracker import enabled_specs, spec_label


GROUPS = (("Spell Permits", "Interrupts"), ("Movement Permits", "Movement"), ("CC", "CC"))
STATUS = {
    "Locked": (1, 0.62, 0.62, 1),
    "Pending": (1, 0.81, 0.47, 1),
    "Next key": (1, 0.81, 0.47, 1),
    "Unlocked": (0.55, 0.87, 1, 1),
}


def text_label(text, **kwargs):
    label = Label(text=text, size_hint_y=None, halign="left", valign="middle", **kwargs)
    label.bind(width=lambda widget, width: setattr(widget, "text_size", (width, None)))
    label.bind(texture_size=lambda widget, size: setattr(widget, "height", size[1] + dp(8)))
    return label


class SpellUnlocksView(BoxLayout):
    def __init__(self, ctx, pending_unlocks):
        super().__init__(orientation="vertical", padding=dp(12), spacing=dp(4))
        self.ctx = ctx
        self.pending_unlocks = pending_unlocks
        self._snapshot = None
        self._refresh_event = None
        self.summary = text_label("", bold=True)
        self.specializations = text_label("")
        self.add_widget(self.summary)
        self.add_widget(self.specializations)
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(8))
        self.rows = BoxLayout(orientation="vertical", size_hint_y=None, padding=(0, 0, dp(12), 0))
        self.rows.bind(minimum_height=self.rows.setter("height"))
        self.scroll.add_widget(self.rows)
        self.add_widget(self.scroll)

    def start(self, *_):
        self._refresh()
        if self._refresh_event is None:
            self._refresh_event = Clock.schedule_interval(self._refresh, 0.25)

    def stop(self, *_):
        if self._refresh_event is not None:
            self._refresh_event.cancel()
            self._refresh_event = None

    def _refresh(self, *_):
        connected = bool(self.ctx.server and self.ctx.slot is not None and self.ctx.game in wow_game_names)
        specs = enabled_specs(self.ctx.wow_slot_data) if connected else ()
        receipts = tuple(self.ctx.wow_spell_receipts.items()) if connected else ()
        pending = self.pending_unlocks() if receipts else {}
        snapshot = connected, specs, receipts, pending
        if snapshot == self._snapshot:
            return
        self._snapshot = snapshot
        self.rows.clear_widgets()
        self.specializations.text = "Specializations: " + ", ".join(map(spec_label, specs)) if specs else ""
        if not connected:
            self.summary.text = "Connect to your Archipelago slot to see your spell permits."
            return
        if not receipts:
            self.summary.text = "This slot has no spell permits."
            return

        groups = defaultdict(list)
        counts = Counter()
        for key, received in receipts:
            permit = SPELL_PERMITS[key]
            state = "Locked" if received is None else pending.get(key, "Unlocked")
            counts[state] += 1
            applies_to = ", ".join(spec_label(spec) for spec in specs if spec in SPELL_PERMIT_SPECS[key])
            groups[permit.get("category", "Spell Permits")].append((permit["name"], applies_to, state))

        self.summary.text = "  ·  ".join(
            f"{counts[state]} {state.lower()}" for state in STATUS if state != "Next key" or counts[state]
        )
        if counts["Pending"]:
            self.rows.add_widget(text_label("Pending permits activate at the next confirmed boss kill or key completion."))
        if counts["Next key"]:
            self.rows.add_widget(text_label("This key was invalidated. Permits marked Next key cannot be used until the next key."))
        for category, title in GROUPS:
            if category not in groups:
                continue
            self.rows.add_widget(text_label(f"{title} ({len(groups[category])})", bold=True, font_size="17sp"))
            for name, applies_to, state in sorted(groups[category]):
                row = BoxLayout(size_hint_y=None, spacing=dp(8))
                spell = text_label(escape_markup(name), markup=True)
                if applies_to:
                    spell.text += f"  [color=b5c5d8]· {escape_markup(applies_to)}[/color]"
                status = text_label(state, color=STATUS[state], size_hint_x=None, width=dp(86), bold=True,
                                    pos_hint={"center_y": 0.5})
                spell.bind(height=row.setter("height"))
                row.add_widget(spell)
                row.add_widget(status)
                self.rows.add_widget(row)
