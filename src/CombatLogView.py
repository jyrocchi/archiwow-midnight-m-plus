"""Combat Log tab for JyroPielago MidnightS2."""

import asyncio
import logging
import sys
from collections import deque
from datetime import datetime, timezone

from Utils import open_directory
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton

from .Game import import_run_label
from .logic.catalog import PERMITS, WOW_IDS
from .logic.combat_checks import CombatLogChecks, key_result
from .logic.combat_log import CombatLogProvider, resolve_logs_folder
from .logic.tracker import spec_label

SPEC_NAMES = {number: spec_label(spec) for spec, number in WOW_IDS["specializations"].items()}
MAX_ROWS = 1000
PICKER_TITLE = "Select the World of Warcraft Retail or Logs folder"
logger = logging.getLogger(__name__)


def _open_windows_logs_folder(directory, owner):
    import ctypes
    from ctypes import wintypes
    from uuid import UUID

    pointer = ctypes.c_void_p
    pointer_out = ctypes.POINTER(pointer)
    ole = ctypes.windll.ole32

    def guid(value):
        return (ctypes.c_ubyte * 16).from_buffer_copy(UUID(value).bytes_le)

    def check(result):
        if result < 0:
            raise OSError(f"Windows folder picker error (0x{result & 0xFFFFFFFF:08X}).")

    def call(interface, index, *arguments, result=ctypes.c_long):
        vtable = ctypes.cast(interface, ctypes.POINTER(ctypes.POINTER(pointer)))[0]
        method = ctypes.WINFUNCTYPE(result, pointer, *(kind for kind, _ in arguments))(vtable[index])
        return method(interface, *(value for _, value in arguments))

    dialog = pointer()
    folder = pointer()
    chosen_path = pointer()
    initial_folder = pointer()
    shell_item_id = guid("43826D1E-E718-42EE-BC55-A1E261C37BFE")
    check(ole.CoInitializeEx(None, 2))  # Apartment-threaded COM for the native dialog.
    try:
        check(ole.CoCreateInstance(
            ctypes.byref(guid("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7")), None, 1,
            ctypes.byref(guid("D57C7288-D4AD-4768-BE02-9D969532D960")), ctypes.byref(dialog),
        ))
        options = wintypes.DWORD()
        # IFileDialog: GetOptions, SetOptions (folder picker, filesystem only), SetTitle.
        check(call(dialog, 10, (ctypes.POINTER(wintypes.DWORD), ctypes.byref(options))))
        check(call(dialog, 9, (wintypes.DWORD, options.value | 0x20 | 0x40)))
        check(call(dialog, 17, (wintypes.LPCWSTR, PICKER_TITLE)))
        if directory and ctypes.windll.shell32.SHCreateItemFromParsingName(
            ctypes.c_wchar_p(directory), None, ctypes.byref(shell_item_id), ctypes.byref(initial_folder),
        ) >= 0:
            check(call(dialog, 12, (pointer, initial_folder)))  # SetFolder
        shown = call(dialog, 3, (wintypes.HWND, owner))  # Show
        if shown & 0xFFFFFFFF == 0x800704C7:  # Cancelled
            return None
        check(shown)
        check(call(dialog, 20, (pointer_out, ctypes.byref(folder))))  # GetResult
        # IShellItem::GetDisplayName with SIGDN_FILESYSPATH.
        check(call(folder, 5, (wintypes.DWORD, 0x80058000), (pointer_out, ctypes.byref(chosen_path))))
        return ctypes.wstring_at(chosen_path)
    finally:
        if chosen_path:
            ole.CoTaskMemFree(chosen_path)
        for interface in (folder, initial_folder, dialog):
            if interface:
                call(interface, 2, result=wintypes.ULONG)  # IUnknown::Release
        ole.CoUninitialize()


def _diagnostic_row(event):
    def display(value):
        return "—" if value is None else str(value)

    event_time = event.event_at.isoformat(timespec="milliseconds") if event.timestamp_verified else "Unknown"
    delay = f"{event.delay_ms:+.0f} ms" if event.timestamp_verified else "Unknown"
    return (
        f"{event.name} | Event: {event_time} | "
        f"Read: {event.read_at.isoformat(timespec='milliseconds')} | Delay: {delay}\n"
        f"Dungeon ID: {display(event.dungeon_id)} | Instance ID: {display(event.instance_id)} | "
        f"Key: {display(event.key_level)} | Encounter ID: {display(event.encounter_id)} | "
        f"Encounter result: {display(event.encounter_result)} | "
        f"Local spec: {display(SPEC_NAMES.get(event.spec_id, event.spec_id))} | "
        f"Key result: {display({'timed': 'Timed', 'overtime': 'Overtime'}.get(key_result(event), event.key_result))}"
        + (f"\n{event.detail}" if event.detail else "")
    )


class CombatLogView(BoxLayout):
    def __init__(self, ctx, config):
        super().__init__(orientation="vertical", spacing=dp(6), padding=dp(8))
        self.ctx = ctx
        self.config = config
        self._task = None
        self._checks = None
        self._rows = deque(maxlen=MAX_ROWS)
        self._total = 0

        controls = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        self.folder = TextInput(text=config.get("combat-log", "folder"),
                                hint_text="World of Warcraft Retail folder", multiline=False)
        self.browse = Button(text="Browse…", size_hint_x=None, width=dp(90))
        self.auto = ToggleButton(text="Auto: off", size_hint_x=None, width=dp(92))
        for widget in (self.folder, self.browse, self.auto):
            controls.add_widget(widget)
        self.add_widget(controls)
        self.status = Label(text="Choose your WoW folder. Enable Auto to send eligible checks.",
                            size_hint_y=None, height=dp(62), halign="left", valign="middle")
        self.status.bind(size=lambda widget, size: setattr(widget, "text_size", size))
        self.add_widget(self.status)
        self.output = TextInput(readonly=True)
        self.add_widget(self.output)
        self.browse.bind(on_release=self._browse)
        self.folder.bind(on_text_validate=self._use_selected_folder)
        self.auto.bind(state=lambda button, state: setattr(button, "text", "Auto: on" if state == "down" else "Auto: off"))
        self.auto.bind(on_release=self._change_mode)

    def _browse(self, *_):
        owner = None
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            active_window = ctypes.windll.user32.GetActiveWindow
            active_window.restype = wintypes.HWND
            owner = active_window()
        self.browse.disabled = self.folder.disabled = self.auto.disabled = True
        asyncio.create_task(self._pick_logs_folder(owner))

    async def _pick_logs_folder(self, owner):
        try:
            try:
                logs = resolve_logs_folder(self.folder.text)
            except (OSError, ValueError):
                logs = None
            directory = str(logs) if logs and logs.is_dir() else ""
            if sys.platform == "win32":
                selected = await asyncio.to_thread(_open_windows_logs_folder, directory, owner)
            else:
                selected = await asyncio.to_thread(open_directory, PICKER_TITLE, directory)
            if selected:
                self.folder.text = str(resolve_logs_folder(selected))
                self._use_selected_folder()
        except Exception as error:
            self.status.text = f"Combat Log: {error}"
        finally:
            self.browse.disabled = self.folder.disabled = self._task is not None and self.auto.state == "down"
            self.auto.disabled = False

    def _use_selected_folder(self, *_):
        self.start(self.folder.text, auto_send=self.auto.state == "down", remember=True)

    def _change_mode(self, *_):
        if not self.folder.text.strip():
            self.auto.state = "normal"
            self.status.text = "Choose your WoW folder before enabling Auto."
            return
        if self.auto.state == "normal":
            self._save_preferences(self.config.get("combat-log", "folder"), auto_send=False)
        self._use_selected_folder()

    def _save_preferences(self, folder, *, auto_send):
        self.config.set("combat-log", "folder", folder)
        self.config.set("combat-log", "auto_start", "1" if auto_send else "0")
        if not self.config.write():
            logger.warning("Could not save the Combat Log startup preferences.")

    def start(self, selection, *, auto_send, remember=False):
        self.stop()
        self.folder.text = selection
        self.auto.state = "down" if auto_send else "normal"
        self.folder.disabled = self.browse.disabled = auto_send
        self.status.text = "Opening Combat Log…"
        self._task = asyncio.create_task(self._watch(selection, auto_send, remember))

    def stop(self, *_):
        if self._task is not None:
            self._task.cancel()
            self._task = None
        self._checks = None

    def pending_spell_unlocks(self):
        if self._checks is None:
            return {}
        return self._checks.pending_spell_unlocks(self.ctx.wow_live_scope(), self.ctx.wow_spell_receipts)

    def _observe_access(self, checks):
        scope = self.ctx.wow_live_scope()
        permits = self.ctx.received_dungeon_permits() if scope else set()
        dungeons = {key for key, permit in PERMITS.items() if permit in permits}
        specs = self.ctx.available_specializations() if scope else set()
        checks.observe_access(scope, dungeons, specs, self.ctx.wow_slot_data.get("goal_difficulty", 10),
                              datetime.now(timezone.utc),
                              spell_receipts=self.ctx.wow_spell_receipts)
        return scope

    async def _watch(self, selection, auto_send, remember):
        try:
            checks = CombatLogChecks()
            deferred = {}
            if auto_send:
                self._checks = checks
                self._observe_access(checks)

            recovery = f"Use {import_run_label} as an emergency fallback; spell usage is not verified."

            def show_spell_notice(notice, color="blue"):
                rows.append(f"Auto: {notice}")
                self.ctx.on_print_json({"data": [{"type": "color", "color": color, "text": notice}]})

            provider = await asyncio.to_thread(CombatLogProvider, selection)
            if remember:
                self.folder.text = str(provider.folder)
                self._save_preferences(self.folder.text, auto_send=auto_send)
            self._rows.clear()
            self._total = 0
            self.output.text = ""
            if provider.recovered_key:
                instance, dungeon, level = provider.recovered_key
                message = f"Key already in progress: Dungeon ID {dungeon} · Instance ID {instance} · +{level}."
                if auto_send:
                    message += f"\nAuto did not observe the key start. {recovery}"
                self._rows.append(message)
                self._total = 1
                self.output.text = message
                self.output.cursor = self.output.get_cursor_from_index(len(message))
            while True:
                if auto_send:
                    self._observe_access(checks)
                events, errors = await asyncio.to_thread(provider.poll)
                rows = list(map(_diagnostic_row, events))
                if auto_send:
                    scope = self._observe_access(checks)
                    for event in events:
                        report = checks.consume(event)
                        if report:
                            deferred[report] = None
                        if checks.run_invalidated_notice:
                            show_spell_notice(checks.run_invalidated_notice, "red")
                        elif checks.diagnostic:
                            rows.append(f"Auto: {checks.diagnostic}")
                        elif not report and key_result(event) in {"timed", "overtime"}:
                            rows.append(f"Auto: could not validate this run for the slot. {recovery}")
                        for notice in checks.spell_notices:
                            show_spell_notice(notice)
                    for notice in checks.deferred_notices(datetime.now(timezone.utc)):
                        show_spell_notice(notice)
                    for report in [report for report in deferred if report[0] == scope]:
                        del deferred[report]
                        try:
                            queued, timed = self.ctx.record_live_run(*report)
                        except (OSError, ValueError) as error:
                            rows.append(f"Auto: {error} {recovery}")
                        else:
                            if queued or timed:
                                rows.append(f"Auto: {queued} new checks queued for Archipelago."
                                            + (" Timed run recorded in Goal." if timed else ""))
                    if any(key_result(event) == "completed" for event in events):
                        rows.append(f"Auto: timer unavailable. {recovery}")
                self._rows.extend(rows)
                self._total += len(rows)
                if rows:
                    follow = self.output.cursor == self.output.get_cursor_from_index(len(self.output.text))
                    self.output.text = "\n\n".join(self._rows)
                    if follow:
                        self.output.cursor = self.output.get_cursor_from_index(len(self.output.text))
                activity = (f"{provider.latest_log.name} · {len(self._rows)}/{self._total} rows"
                            if provider.latest_log else "Waiting for WoWCombatLog*.txt")
                self.status.text = f"{provider.folder}\n{activity}"
                if auto_send:
                    self.status.text += (f" · Auto on ({len(deferred)} waiting)"
                                          if scope else " · Auto waiting for an eligible slot")
                    if spell_status := checks.spell_status():
                        self.status.text += f" · {spell_status}"
                else:
                    self.status.text += " · Auto off: diagnostics only"
                if errors:
                    self.status.text += f"\nRead error (retrying): {errors[0]}"
                await asyncio.sleep(0.5)
        except (OSError, ValueError) as error:
            self.status.text = f"Combat Log: {error}"
        finally:
            if self._task is asyncio.current_task():
                self._task = None
                self._checks = None
                self.folder.disabled = self.browse.disabled = False
