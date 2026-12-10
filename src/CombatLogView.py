"""Local-only Combat Log tab for the WoW Manual Client."""

import asyncio
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

from kivy.core.clipboard import Clipboard
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton

from .logic.catalog import PERMITS, WOW_IDS
from .logic.combat_checks import CombatLogChecks, key_result
from .logic.combat_log import CombatLogProvider
from .logic.tracker import spec_label

SPEC_NAMES = {number: spec_label(spec) for spec, number in WOW_IDS["specializations"].items()}
MAX_ROWS = 1000


def _diagnostic_row(event):
    def display(value):
        return "—" if value is None else str(value)

    return (
        f"{event.name} | Event: {event.event_at.isoformat(timespec='milliseconds')} | "
        f"Read: {event.read_at.isoformat(timespec='milliseconds')} | Delay: {event.delay_ms:+.0f} ms\n"
        f"Dungeon ID: {display(event.dungeon_id)} | Instance ID: {display(event.instance_id)} | "
        f"Key: {display(event.key_level)} | Encounter ID: {display(event.encounter_id)} | "
        f"Encounter result: {display(event.encounter_result)} | "
        f"Local spec: {display(SPEC_NAMES.get(event.spec_id, event.spec_id))} | "
        f"Key result: {display({'timed': 'Timed', 'overtime': 'Overtime'}.get(key_result(event), event.key_result))}"
        + (f"\n{event.detail}" if event.detail else "")
    )


class CombatLogView(BoxLayout):
    def __init__(self, ctx):
        super().__init__(orientation="vertical", spacing=dp(6), padding=dp(8))
        self.ctx = ctx
        self._task = None
        self._rows = deque(maxlen=MAX_ROWS)
        self._total = 0

        controls = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.folder = TextInput(hint_text="World of Warcraft Retail folder", multiline=False)
        self.browse = Button(text="Browse…", size_hint_x=None, width=dp(90))
        self.auto = ToggleButton(text="Auto: off", size_hint_x=None, width=dp(92))
        self.toggle = Button(text="Start", size_hint_x=None, width=dp(80))
        copy = Button(text="Copy", size_hint_x=None, width=dp(75))
        for widget in (self.folder, self.browse, self.auto, self.toggle, copy):
            controls.add_widget(widget)
        self.add_widget(controls)
        self.status = Label(text="Local diagnostics only. Start before the keystone begins.",
                            size_hint_y=None, height=dp(62), halign="left", valign="middle")
        self.status.bind(size=lambda widget, size: setattr(widget, "text_size", size))
        self.add_widget(self.status)
        self.output = TextInput(readonly=True)
        self.add_widget(self.output)
        self.browse.bind(on_release=self._browse)
        self.auto.bind(state=lambda button, state: setattr(button, "text", "Auto: on" if state == "down" else "Auto: off"))
        self.toggle.bind(on_release=self._toggle)
        copy.bind(on_release=lambda *_: Clipboard.copy(self.output.text))

    def _browse(self, *_):
        current = Path(self.folder.text.strip()).expanduser()
        chooser = FileChooserListView(path=str(current.resolve() if current.is_dir() else Path.home()),
                                      dirselect=True, filters=[lambda _, path: Path(path).is_dir()])
        content = BoxLayout(orientation="vertical")
        content.add_widget(chooser)
        buttons = BoxLayout(size_hint_y=None, height=dp(36))
        cancel = Button(text="Cancel")
        select = Button(text="Select folder")
        buttons.add_widget(cancel)
        buttons.add_widget(select)
        content.add_widget(buttons)
        dialog = Popup(title="Select the World of Warcraft Retail folder", content=content, size_hint=(0.9, 0.85))

        def choose(*_):
            self.folder.text = chooser.selection[0] if chooser.selection else chooser.path
            dialog.dismiss()

        cancel.bind(on_release=lambda *_: dialog.dismiss())
        select.bind(on_release=choose)
        dialog.open()

    def _set_running(self, running):
        self.toggle.text = "Stop" if running else "Start"
        self.folder.disabled = self.browse.disabled = self.auto.disabled = running

    def _toggle(self, *_):
        if self._task is not None:
            self.stop()
        else:
            self.start(self.folder.text, auto_send=self.auto.state == "down")

    def start(self, selection, *, auto_send):
        self.folder.text = selection
        self.auto.state = "down" if auto_send else "normal"
        self._set_running(True)
        self.status.text = "Opening diagnostic session…"
        self._task = asyncio.create_task(self._watch(selection, auto_send))

    def stop(self, *_):
        if self._task is not None:
            self._task.cancel()
            self._task = None
            self._set_running(False)
            self.status.text = f"Stopped. Showing {len(self._rows)}/{self._total} diagnostic rows."

    def _observe_access(self, checks):
        scope = self.ctx.wow_live_scope()
        permits = self.ctx.received_dungeon_permits() if scope else set()
        dungeons = {key for key, permit in PERMITS.items() if permit in permits}
        specs = self.ctx.available_specializations() if scope else set()
        checks.observe_access(scope, dungeons, specs, self.ctx.wow_slot_data.get("goal_difficulty", 10),
                              datetime.now(timezone.utc))
        return scope

    async def _watch(self, selection, auto_send):
        try:
            checks = CombatLogChecks()
            deferred = {}
            if auto_send:
                self._observe_access(checks)
            provider = await asyncio.to_thread(CombatLogProvider, selection)
            self._rows.clear()
            self._total = 0
            self.output.text = ""
            while True:
                scope = self._observe_access(checks) if auto_send else None
                events, errors = await asyncio.to_thread(provider.poll)
                rows = list(map(_diagnostic_row, events))
                if auto_send:
                    for event in events:
                        if report := checks.consume(event):
                            deferred[report] = None
                        elif key_result(event) in {"timed", "overtime"}:
                            rows.append("Auto: could not validate this run for the slot. Use Import from clipboard.")
                    scope = self.ctx.wow_live_scope() if scope else None
                    for report in [report for report in deferred if report[0] == scope]:
                        del deferred[report]
                        try:
                            queued, timed = self.ctx.record_live_run(*report)
                        except (OSError, ValueError) as error:
                            rows.append(f"Auto: {error} Use Import from clipboard if needed.")
                        else:
                            if queued or timed:
                                rows.append(f"Auto: {queued} new checks queued for Archipelago."
                                            + (" Timed run recorded in Goal." if timed else ""))
                    if any(key_result(event) == "completed" for event in events):
                        rows.append("Auto: timer unavailable. Import from clipboard to record the time result.")
                self._rows.extend(rows)
                self._total += len(rows)
                if rows:
                    follow = self.output.cursor == self.output.get_cursor_from_index(len(self.output.text))
                    self.output.text = "\n\n".join(self._rows)
                    if follow:
                        self.output.cursor = self.output.get_cursor_from_index(len(self.output.text))
                activity = (f"{provider.file_count} log file(s); showing {len(self._rows)}/{self._total} rows"
                            if provider.file_count else "Waiting for WoWCombatLog*.txt")
                self.status.text = f"{provider.folder}\n{activity}"
                if auto_send:
                    self.status.text += (f" · Auto on ({len(deferred)} waiting)"
                                         if scope else " · Auto waiting for an eligible slot")
                if errors:
                    self.status.text += f"\nRead error (retrying): {errors[0]}"
                await asyncio.sleep(0.5)
        except (OSError, ValueError) as error:
            self.status.text = f"Combat Log: {error}"
        finally:
            if self._task is asyncio.current_task():
                self._task = None
                self._set_running(False)
