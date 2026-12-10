"""Geometry Dash MRAP Client: the network half of the MRAP Geode mod. The mod (inside the game) locks levels and
writes what you beat; this client talks to the room. They share text files (see bridge.py).

Start: ArchipelagoLauncher.exe "Geometry Dash MRAP Client" -- --connect <host:port> --name <slot>
"""
import asyncio
import os
import time

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

from . import bridge
from .data import GAME, ITEMS, ITEM_IDS, LOCATION_IDS, TRAPS

ID_TO_ITEM = {v: k for k, v in ITEM_IDS.items()}
ID_TO_LOCATION = {v: k for k, v in LOCATION_IDS.items()}


def default_dir() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "MyReadyAP", "gd")


class GDCommands(ClientCommandProcessor):
    def _cmd_gd(self) -> bool:
        """Where the files shared with the mod are, and what the mod last reported."""
        self.output(f"folder: {self.ctx.dir}; events read: {self.ctx.events_read}")
        return True


class GDContext(CommonContext):
    game = GAME
    items_handling = 0b111
    command_processor = GDCommands

    def __init__(self, server_address, password, folder=None):
        super().__init__(server_address, password)
        self.dir = folder or default_dir()
        os.makedirs(self.dir, exist_ok=True)
        self.slot_data = {}
        self.events_read = None       # lines of events.txt already handled (None = not read yet)
        self.deaths_left = 0
        self.inbox_written = None
        self.kill = None
        self.notes = []
        self.items_seen = None

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict):
        if cmd == "Connected":
            self.slot_data = args.get("slot_data") or {}
            self.deaths_left = self.slot_data.get("death_link_amnesty", 0)
            Utils.async_start(self.update_death_link(bool(self.slot_data.get("death_link"))))
            logger.info("Connected. Start Geometry Dash (Geode + the MRAP mod) and play the levels.")

    def on_deathlink(self, data: dict):
        super().on_deathlink(data)
        cause = data.get("cause") or f"{data.get('source', 'Someone')} died"
        self.kill = (int(time.time() * 1000), cause)

    def path(self, name: str) -> str:
        return os.path.join(self.dir, name)

    def read(self, name: str) -> str:
        try:
            with open(self.path(name), encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def seed(self):
        return getattr(self, "server_seed_name", None) or self.seed_name  # 0.6.x keeps it in server_seed_name

    def held(self) -> set:
        return {ID_TO_ITEM.get(i.item, "") for i in self.items_received}

    def checked_names(self) -> set:
        return {ID_TO_LOCATION[i] for i in self.checked_locations if i in ID_TO_LOCATION}

    def note_items(self):
        if self.items_seen is None:
            self.items_seen = len(self.items_received)    # what came before this session isn't news
            return
        for item in self.items_received[self.items_seen:]:
            name = ID_TO_ITEM.get(item.item, "an item")
            who = self.player_names.get(item.player, "") if item.player != self.slot else ""
            text = f"{name}: {TRAPS[name]}" if name in TRAPS else f"Got {name}" + (f" from {who}" if who else "")
            n = (self.notes[-1][0] + 1) if self.notes else int(time.time())
            self.notes = (self.notes + [(n, text)])[-5:]
        self.items_seen = len(self.items_received)

    def write_inbox(self):
        traps = sum(1 for i in self.items_received if ID_TO_ITEM.get(i.item) == bridge.NO_PRACTICE)
        text = bridge.inbox_text(self.seed(), self.slot_data, self.held(), self.checked_names(), traps,
                                 self.kill, self.notes)
        if text == self.inbox_written:
            return
        tmp = self.path("inbox.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, self.path("inbox.txt"))
        self.inbox_written = text

    async def tick(self):
        seed = self.seed()
        if not self.slot or not seed or not self.slot_data:
            return
        self.note_items()
        events = bridge.parse_events(self.read("events.txt"))
        first = self.events_read is None
        new = events[self.events_read or 0:]
        self.events_read = len(events)
        send = set()
        for kind, ev_seed, idx, mask in new:
            if ev_seed != seed:
                continue
            if kind == "beat":   # beats made while this client was closed still count
                send |= {LOCATION_IDS[n] for n in bridge.beat_locations(idx, mask, self.slot_data.get("coin_checks"))}
            elif kind == "death" and not first and "DeathLink" in self.tags:
                if self.deaths_left > 0:
                    self.deaths_left -= 1
                else:
                    self.deaths_left = self.slot_data.get("death_link_amnesty", 0)
                    await self.send_death(f"{self.player_names.get(self.slot, 'Someone')} crashed in Geometry Dash.")
        send = (send & self.missing_locations) - self.checked_locations
        if send:
            await self.check_locations(send)
            for i in sorted(send):
                logger.info(f"Check: {ID_TO_LOCATION[i]}")
        if not self.finished_game and bridge.goal_done(self.checked_names() | {ID_TO_LOCATION[i] for i in send},
                                                       self.slot_data):
            self.finished_game = True
            await self.send_msgs([{"cmd": "StatusUpdate", "status": 30}])
            logger.info("Goal reached!")
        self.write_inbox()

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Geometry Dash MRAP Client"
        return ui


async def bridge_loop(ctx: GDContext):
    while not ctx.exit_event.is_set():
        try:
            await ctx.tick()
        except Exception as e:  # keep the loop alive whatever the files hold
            logger.exception(f"GD bridge: {e}")
        await asyncio.sleep(0.5)


def launch(*args):
    async def main(a):
        ctx = GDContext(a.connect, a.password, a.dir)
        ctx.auth = a.name
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        loop_task = asyncio.create_task(bridge_loop(ctx), name="GD bridge")
        await ctx.exit_event.wait()
        loop_task.cancel()
        await ctx.shutdown()

    import colorama
    Utils.init_logging("GeometryDashMRAPClient", exception_logger="Client")
    parser = get_base_parser(description="Geometry Dash MRAP Client")
    parser.add_argument("--name", default=None, help="Slot name")
    parser.add_argument("--dir", default=None, help="Folder shared with the mod (default %%LOCALAPPDATA%%/MyReadyAP/gd)")
    a, _ = parser.parse_known_args(args)
    colorama.just_fix_windows_console()
    asyncio.run(main(a))
    colorama.deinit()


assert ITEMS
