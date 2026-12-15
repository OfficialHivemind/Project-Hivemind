<p align="center">
  <img src="data/brand/hivemind_logo.png" alt="Hivemind logo" width="160">
</p>

<h1 align="center">Hivemind</h1>

<p align="center">
  <b>A free, open-source bot that plays Bee Swarm Simulator by looking at the screen, like you do.</b>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-GPL--3.0-blue" alt="Licence: GPL-3.0"></a>
  <img src="https://img.shields.io/badge/platforms-Windows%20%7C%20Linux-informational" alt="Platforms: Windows and Linux">
  <img src="https://img.shields.io/badge/status-beta%20testing-yellow" alt="Status: beta testing">
</p>

<p align="center">
  <img src="docs/images/ai-overview.png" alt="The Hivemind app, AI Progress page" width="820">
</p>

> ## ⬇️ Where to download
>
> **Go to the [Releases page](https://github.com/OfficialHivemind/Project-Hivemind/releases)
> and take the newest release marked _Beta_.** That is the real bot: it farms
> the game for you.
>
> The **"UI Preview"** release (October) is an **old demo**: made-up numbers,
> and Start does nothing. Skip it.
>
> If the Releases page only shows the UI Preview, the beta has not been posted
> there yet. Check back soon, or watch the repository to be told.

> [!WARNING]
> **Hivemind is not fully working yet.** It is a beta, still being built and
> tested. It farms on its own on other people's accounts and PCs, public
> servers included, but it still makes mistakes. For example:
>
> - It can wander off its field while gathering, then lose the bag on the way
>   home.
> - On slow PCs (low frame rate) its walking is less accurate.
> - Some features only watch and write what they would do; they do not act yet.
> - Settings and behaviour can change between builds.
>
> **Use it on an account you do not mind risking**, keep an eye on it, and
> tell us what goes wrong. Bots and macros can break Roblox's rules, and
> Roblox can ban an account that uses one.

<sub>Hivemind is an unofficial fan project. It is not made, endorsed or
supported by Roblox Corporation or by Onett, the creator of Bee Swarm
Simulator. It is free software with **no warranty**: use it at your own risk
(see the [FAQ](#faq) and [`LICENSE`](LICENSE)).</sub>

## Contents

- [Download](#download)
- [Screenshots](#screenshots)
- [What it does](#what-it-does)
- [Safety](#safety)
- [FAQ](#faq)
- [Help and troubleshooting](#help-and-troubleshooting)
- [Roadmap](#roadmap)
- [Run from source](#run-from-source)
- [Credits](#credits)
- [Contributing](#contributing)
- [Licence](#licence)

## Download

Get the files from the
[Releases page](https://github.com/OfficialHivemind/Project-Hivemind/releases).
Take the **newest release marked Beta**, not the old "UI Preview".

### Windows

1. Download **`Hivemind-Setup.exe`** (one file, about 80 MB).
2. Double-click it and follow the installer. It installs for your user only,
   so it does not ask for an admin password.
3. Open **Hivemind** from the Start menu. First run walks you through the
   setup.

### Linux

1. Download **`hivemind-linux-0.1.0.tar.gz`** (about 12 MB) and unpack it.
2. Open a terminal in the unpacked folder and run `./install.sh`. It tells
   you anything you still need (labwc, Sober from Flathub).
3. Read `README-LINUX.md` in that folder for the rest.

You need **Sober** (from Flathub), logged in to your Roblox account, and at
least **6 GB of free RAM** when you press Play.

### The old UI Preview

`Hivemind-UI-Preview.exe` and `Hivemind-UI-Preview-x86_64.AppImage` on the
October release are only a demo of the app with made-up numbers. **Start does
nothing** in them. You do not need them.

### "Windows protected your PC" or an antivirus warning

The installer is **not code-signed yet**, and Windows
warns about any program it has not seen many times before. If SmartScreen
says "Windows protected your PC", click **More info**, then **Run anyway**.

Some antivirus programs scan a new installer before it opens, and may cover
the setup window for a moment. That is normal: let the scan finish. If your
antivirus is worried, you can read every line of the code here, or build the
installer yourself (see `installer/README.md`).

## Screenshots

All numbers in these pictures are made up by the demo.

| | |
|---|---|
| ![Planters page](docs/images/planters.png) | ![The AI explains its choices](docs/images/thinking.png) |
| **Planters**: what is growing where, and when to harvest. | **Thinking**: the AI writes down each choice and why. |
| ![Pattern studio](docs/images/patterns.png) | ![Timers](docs/images/timers.png) |
| **Pattern studio**: view, make and share gather patterns. | **Timers**: bosses, machines and boosts that are ready. |

## What it does

The bot is built to:

- **Gather and make honey by itself**: walk to a field, run a gather
  pattern, watch the backpack, walk home, convert, and repeat.
- **Plan what to do next**: pick fields by measured honey per hour, buy gear
  in a sensible order, place and harvest planters, hatch eggs and use items.
- **Do quests and fight**: read quest text, talk to the bears, and hunt the
  mobs and bosses it can handle.
- **Chase tokens**: see tokens and bubbles on screen and decide which ones
  are worth walking to.
- **Recover**: notice deaths, disconnects and getting lost, and find its way
  back to the hive.
- **Explain itself**: a desktop app with a live view, settings, the pattern
  studio, stats and a page where the AI explains every decision.
- **Send alerts if you want them**: Telegram and Discord messages and simple
  remote commands (pause, stop, screenshot, report). Off unless you set them up.

Hivemind is still being tested. Some parts work better than others, and it
gets better with every test run.

## Safety

- **It only looks at the screen.** It reads the game from screenshots (text
  reading and image matching) and plays with keyboard and mouse input, like
  a person.
- **No memory reading, no injection.** It never reads or changes the game's
  memory and never injects code into Roblox.
- **No Robux, ever.** It never spends Robux and never buys anything with real
  money.
- **Panic key.** Press **F12** to stop the bot at once.
- **Your secrets stay on your PC.** Tokens and private-server links are kept
  in your own config folder, readable only by you. See
  [`docs/SECURITY.md`](docs/SECURITY.md).

## FAQ

**Is it safe to install?**
The installer is built from this code, and all of it is here for anyone to
read. The bot plays the game on your Roblox account, so bots and macros can
break Roblox's rules: use it at your own risk, ideally on an account you do
not mind risking first.

**Will I get banned?**
We can't promise you won't. Using a bot or macro can break Roblox's rules or
the game's rules, and any account that uses one takes that risk. Hivemind
plays only through the screen, keyboard and mouse, but that does not make it
allowed. It is your choice and your account.

**Does it work on Mac?**
Not yet. A Mac version is on the list for later.

**Why is it GPL-3.0?**
Hivemind's gather patterns and field paths come from
[Natro Macro](https://github.com/NatroTeam/NatroMacro), which is GPL-3.0, so
Hivemind is GPL-3.0 too. It also means Hivemind stays free: anyone who shares
a changed copy must share its code as well.

**Does it cost anything?**
No. Hivemind is free.

More answers are in [`docs/FAQ.md`](docs/FAQ.md).

## Help and troubleshooting

- Something not working? [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)
  has the fixes for the problems players hit most.
- Found a bug or have an idea? Open an issue with the **Bug report** or
  **Feature request** form.
- Only download Hivemind from this repository's
  [Releases page](https://github.com/OfficialHivemind/Project-Hivemind/releases).
  Builds sent in DMs or video comments are not ours.

## Roadmap

- **Now:** beta builds of the real bot for testers, on Windows and Linux.
- **Next:** the first full release, aimed at the end of December 2026.
- **Later:** a Mac version, and more of the ideas the community has sent in.

The full list, with what's built, being tested, next and planned: [`docs/ROADMAP-PUBLIC.md`](docs/ROADMAP-PUBLIC.md).

## Run from source

For developers. Linux needs Python 3.12+, a Wayland desktop, Sober (the
Roblox client for Linux) and Hyprland 0.56 or newer; the full steps are in
[`installer/linux/README-LINUX.md`](installer/linux/README-LINUX.md).
Windows steps are in [`installer/README.md`](installer/README.md).

```sh
make venv                                   # Linux: .venv with the system packages
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/unit
.venv/bin/python -m hivemind.gui --demo     # the app with demo data
```

## Credits

- **[Natro Macro](https://github.com/NatroTeam/NatroMacro)** (GPL-3.0): Hivemind's
  gather patterns and field paths are derived from it. Thank you to the
  Natro team.
- **The [Bee Swarm Simulator Fandom wiki](https://bee-swarm-simulator.fandom.com)**
  (CC BY-SA 3.0): game facts and reference pictures.
- **The community**: everyone whose idea is built or planned is thanked by
  name in the app itself (**Settings → Credits**).

The field, item and bee icons are Onett's art and are **not** in this
repository: run `scripts/fetch_game_icons.py` and `scripts/fetch_bee_faces.py`
once to download them from the wiki for your own personal use. Without them
the app shows plain placeholders.

Full notices are in [`NOTICE.md`](NOTICE.md). Bee Swarm Simulator and Roblox
belong to their owners. Hivemind is an unofficial fan project, not made or
endorsed by Onett or Roblox Corporation.

**Own something in this repository and want it removed?** Open an issue
saying what it is, and it will be taken down.

## Contributing

Bug reports, ideas and pull requests are welcome, from beginners too. Read
[`CONTRIBUTING.md`](CONTRIBUTING.md) to get started, and please follow the
[Code of Conduct](CODE_OF_CONDUCT.md). What changed in each release is in
[`CHANGELOG.md`](CHANGELOG.md).

**Testing a build?** Start with the tester guide, [`docs/TESTING.md`](docs/TESTING.md).

## Licence

Hivemind is free software under the
[GNU General Public License v3.0](LICENSE).
