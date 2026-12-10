"""The collapsible dungeon and goal panels in the WoW Manual tab."""

from functools import partial

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from .logic.tracker import AVAILABLE, DONE, HEADING, LOCKED

COLORS = {
    AVAILABLE: (0.28, 0.86, 0.35, 1),
    LOCKED: (1, 0.34, 0.33, 1),
    DONE: (0.60, 0.63, 0.68, 1),
    HEADING: (0.40, 0.73, 1, 1),
}


class ChecksView(BoxLayout):
    def __init__(self, submit, **kwargs):
        super().__init__(orientation="horizontal", spacing=dp(12), **kwargs)
        self.submit = submit
        self.expanded = set()
        self.left_rows = []
        self.right_rows = []
        self.search = ""
        self.dungeon_column = self.add_column(0.48)
        self.goal_column = self.add_column(0.52)

    def add_column(self, width):
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(7), size_hint_x=width)
        column = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(5), dp(8)))
        column.bind(minimum_height=column.setter("height"))
        scroll.add_widget(column)
        self.add_widget(scroll)
        return column

    def update_entries(self, left, right, search):
        self.left_rows = left
        self.right_rows = right
        self.search = search.strip().casefold()
        self.render()

    def render(self):
        self.dungeon_column.clear_widgets()
        self.goal_column.clear_widgets()
        self.render_rows(self.dungeon_column, self.left_rows, 0, self.search)
        self.render_rows(self.goal_column, self.right_rows, 0, "")

    @staticmethod
    def matches(row, term):
        return term in row.label.casefold() or any(ChecksView.matches(child, term) for child in row.children)

    def render_rows(self, column, rows, depth, search):
        for row in rows:
            heading = row.status == HEADING
            if search and not heading and not self.matches(row, search):
                continue
            opened = bool(row.children and (search or row.key in self.expanded))
            prefix = ("- " if opened else "+ ") if row.children else ""
            line = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(5), padding=(dp(depth * 14), 0, dp(5), 0))
            label_args = dict(text=prefix + row.label, color=COLORS[row.status], halign="left", valign="middle", bold=heading)
            if row.children:
                label = Button(background_normal="", background_color=(0, 0, 0, 0), **label_args)
                label.bind(on_release=partial(self.toggle, row.key))
            else:
                label = Label(**label_args)
            label.bind(width=lambda widget, width: setattr(widget, "text_size", (max(0, width), None)))
            label.bind(texture_size=lambda _widget, size, line=line: setattr(line, "height", max(dp(28), size[1] + dp(6))))
            line.add_widget(label)
            if row.action:
                button = Button(text=row.action_label, size_hint_x=None, width=dp(88))
                button.bind(on_release=partial(self.activate, row.action))
                line.add_widget(button)
            column.add_widget(line)
            if opened:
                child_search = "" if search in row.label.casefold() else search
                self.render_rows(column, row.children, depth + 1, child_search)

    def toggle(self, key, _button):
        self.expanded.symmetric_difference_update({key})
        self.render()

    def activate(self, action, button):
        if self.submit(action):
            button.disabled = True
