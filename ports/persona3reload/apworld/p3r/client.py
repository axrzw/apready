"""Persona 3 Reload Client: the network half of the P3RAP mod. The mod (UE4SS Lua, inside the game) reads the game
and gives items; this client talks to the room. They share small text files in the mod's folder (see bridge.py).

Start: ArchipelagoLauncher.exe "Persona 3 Reload Client" -- --connect <host:port> --name <slot> --mod "<P3RAP folder>"
"""
import asyncio
import os
import time

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

from . import bridge

DEFAULT_MOD = r"C:\Program Files (x86)\Steam\steamapps\common\P3R\P3R\Binaries\Win64\Mods\P3RAP"


class P3RCommands(ClientCommandProcessor):
    def _cmd_mod(self, folder: str = "") -> bool:
        """Show or set the P3RAP mod folder (where ap_state.txt is)."""
        if folder:
            self.ctx.mod_dir = folder
        self.output(f"mod folder: {self.ctx.mod_dir}")
        return True

    def _cmd_floor(self) -> bool:
        """The highest Tartarus floor the mod sees, and the checks it counts."""
        st = self.ctx.state
        self.output(f"game: {'loaded' if st.get('loaded') else 'not loaded'}, highest floor {st.get('floor')}")
        return True


class P3RContext(CommonContext):
    game = "Persona 3 Reload"
    items_handling = 0b111
    command_processor = P3RCommands

    def __init__(self, server_address, password, mod_dir):
        super().__init__(server_address, password)
        self.mod_dir = mod_dir or DEFAULT_MOD
        self.slot_data = {}
        self.state = {}
        self.events_seen = None
        self.amnesty_left = 0
        self.inbox_written = None
        self.started = time.time()
        self.warned_mod = False

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict):
        if cmd == "Connected":
            self.slot_data = args.get("slot_data") or {}
            self.amnesty_left = self.slot_data.get("death_link_amnesty", 0)
            Utils.async_start(self.update_death_link(bool(self.slot_data.get("death_link"))))
            for problem in bridge.supported(self.slot_data):
                logger.warning(f"This seed: {problem}. Mod P3RAP 0.1 counts Tartarus floors and guardians.")

    def on_deathlink(self, data: dict):
        super().on_deathlink(data)
        # mod 0.1 can't hurt the party yet (no reflected HP setter): the death is only shown here
        logger.info("Death Link received (P3RAP 0.1 can't apply it in the game yet).")

    def path(self, name: str) -> str:
        return os.path.join(self.mod_dir, name)

    def read(self, name: str) -> str:
        try:
            with open(self.path(name), encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def passes(self) -> set:
        return {bridge.ITEM_NAMES.get(i.item, "") for i in self.items_received}

    async def tick(self):
        st = bridge.parse_state(self.read("ap_state.txt"))
        if st:
            self.state = st
        elif not self.warned_mod and time.time() - self.started > 30:
            self.warned_mod = True
            logger.warning(f"No ap_state.txt in {self.mod_dir}: is the game running with the P3RAP mod? (/mod <folder>)")
        seed = getattr(self, "server_seed_name", None) or self.seed_name  # 0.6.x keeps it in server_seed_name
        if not self.slot or not seed:
            return
        # items -> the mod's inbox (the mod gives each one once per seed, by number)
        inbox = bridge.inbox_text(seed, [i.item for i in self.items_received])
        if inbox != self.inbox_written:
            try:
                with open(self.path("ap_inbox.txt"), "w", encoding="utf-8") as f:
                    f.write(inbox)
                self.inbox_written = inbox
            except OSError as e:
                logger.warning(f"Can't write the mod's inbox: {e}")
        if not st or not st.get("loaded"):
            return
        floor = st.get("floor", -1)
        if floor > 0:
            passes = self.passes()
            names = bridge.reached_locations(floor, self.slot_data, passes)
            ids = {bridge_id(n) for n in names}
            new = (ids & self.missing_locations) - self.checked_locations
            if new:
                await self.check_locations(new)
            if not self.finished_game and bridge.goal_done(floor, self.slot_data, passes):
                self.finished_game = True
                await self.send_msgs([{"cmd": "StatusUpdate", "status": 30}])
                logger.info("Goal reached!")
        # Death Link: game-over screens seen by the mod since this client started
        lines, count = bridge.new_events(self.read("ap_events.txt"), self.events_seen or 0)
        if self.events_seen is None:
            self.events_seen = count  # older events are from earlier sessions
            return
        self.events_seen = count
        for ev in lines:
            if ev[0] == "gameover" and "DeathLink" in self.tags:
                if self.amnesty_left > 0:
                    self.amnesty_left -= 1
                    logger.info(f"Game over (free: {self.amnesty_left} left before one is sent).")
                else:
                    self.amnesty_left = self.slot_data.get("death_link_amnesty", 0)
                    await self.send_death(f"{self.player_names.get(self.slot, 'Someone')} fell in Tartarus.")

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Persona 3 Reload Client"
        return ui


def bridge_id(name: str) -> int:
    return bridge.BASE + bridge.LOCATIONS[name][0]


async def bridge_loop(ctx: P3RContext):
    while not ctx.exit_event.is_set():
        try:
            await ctx.tick()
        except Exception as e:  # keep the loop alive whatever the files hold
            logger.exception(f"P3R bridge: {e}")
        await asyncio.sleep(1)


def launch(*args):
    async def main(a):
        ctx = P3RContext(a.connect, a.password, a.mod)
        ctx.auth = a.name
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        loop_task = asyncio.create_task(bridge_loop(ctx), name="P3R bridge")
        await ctx.exit_event.wait()
        loop_task.cancel()
        await ctx.shutdown()

    import colorama
    Utils.init_logging("P3RClient", exception_logger="Client")
    parser = get_base_parser(description="Persona 3 Reload Client (P3RAP mod)")
    parser.add_argument("--name", default=None, help="Slot name")
    parser.add_argument("--mod", default=None, help="The P3RAP mod folder (Win64/Mods/P3RAP)")
    a, _ = parser.parse_known_args(args)
    colorama.just_fix_windows_console()
    asyncio.run(main(a))
    colorama.deinit()
