# Testing Hivemind: a guide for testers

Thank you for testing Hivemind. This page is for people who signed up to try
a test build. It says what you need, how to install it, how to stop it, and
what to send back. Test builds go out in waves: **Linux testers first, then a
Windows alpha**. macOS comes later.

If something here does not match what you see, that is worth reporting too.
If a question is not answered here, **ask in the Discord**.

## Contents

- [What Hivemind is (and is not)](#what-hivemind-is-and-is-not)
- [Before you start](#before-you-start)
- [Install on Windows](#install-on-windows)
- [Install on Linux](#install-on-linux)
- [Your first run](#your-first-run)
- [Safe settings](#safe-settings)
- [How to stop it (F12 and friends)](#how-to-stop-it-f12-and-friends)
- [What to report, and how](#what-to-report-and-how)
- [What not to share](#what-not-to-share)
- [Known limits today](#known-limits-today)
- [Known traps](#known-traps)
- [Uninstall](#uninstall)

## What Hivemind is (and is not)

Hivemind is a bot that plays **Bee Swarm Simulator** for you. It looks at the
game through screenshots (text reading and image matching), decides what to
do, and plays with keyboard and mouse input, like a person at the keyboard.

What it **never** does:

- **It never spends Robux** and never presses Buy on anything priced in Robux.
- **It never asks for your password.** You log in to Roblox yourself. Hivemind
  never needs your PC password either: if anything asks for one in
  Hivemind's name, it is not Hivemind.
- **It never types in chat.** That switch ("Never type in chat") is locked
  on and cannot be turned off.
- **It never reads or changes the game's memory** and never injects code into
  Roblox.
- **It never clicks Roblox's "I Agree"** or accepts terms for you.

Please also know:

- **It is a test build.** Expect rough edges. Some parts work better than
  others.
- **Ban risk is yours.** Using a bot or macro can break Roblox's rules or the
  game's rules. Hivemind plays only through the screen, keyboard and mouse,
  but that does not make it allowed. We cannot promise an account will not be
  banned.
- **What goes online:** the Telegram or Discord alerts you set up yourself,
  and the stream's YouTube chat if you set that up (all off until you do).
  The wax calculator also reads public tables from the game's wiki. None of
  these sends your account details.

## Before you start

### The ten things, in order

Written from the first three Windows runs (14 Dec 2026). The Windows column is
what stopped or surprised a new PC, in the order it happened. The Linux column
is the same ten for Linux, each written out in full (the app's Help page shows
one column, so no cell may lean on the other); *(from the lead)* marks what was
not checked on the Windows PC that wrote this.

| # | Windows | Linux |
|---|---------|-------|
| 1 | **Close Roblox before you press Start.** Hivemind opens its own; with yours open it refuses ("you are playing Roblox"). | **Close Roblox before you press Start.** Hivemind opens its own; close any Roblox (Sober) window of your own first. |
| 2 | **Windows joins by share link**, not by "my private server". In Roblox: Servers > your server > Configure > copy the share link, paste it in Settings > Server, and check that page reads "this share link". The link is a key to your server: do not post it anywhere. | Linux joins **"my private server"** from the Servers list, which needs a Bee Swarm private server of your own; without one pick **"a public server"**. A share link is not needed. *(from the lead)* |
| 3 | Use one **1920x1080 screen at 100% scale**, and leave the Roblox window where the bot puts it. | The game runs in its own hidden 1920x1080 screen, so any monitor works. *(from the lead)* |
| 4 | In Roblox's Settings set **Graphics Mode: Manual, Graphics Quality: 10**, and check it before your first session. | The bot sets Shift Lock itself; Graphics Quality it only warns about, so set it to 10 yourself. *(from the lead)* |
| 5 | **Close big programs first.** Start refuses under 2 GB of free memory, and a browser with many tabs gets a 16 GB PC there. | **Close big programs first.** Start refuses under 6 GB of free memory (the game runs beside the bot's own screen), and a browser with many tabs is enough to get there. |
| 6 | Run the doctor (`hivemind doctor`) and **read its last line**, not just the ticks. If it begins "Do not press Start yet:", fix that first. | Run the doctor (`hivemind doctor`) and **read its last line**, not just the ticks. If it begins "Do not press Start yet:", fix that first. |
| 7 | First session: use the **safe preset** (Sunflower only; buying, item use, quests, combat and dispensers off; spend limit 0). The "not now" lines are the preset holding. | First session: use the **safe preset** (Sunflower only; buying, item use, quests, combat and dispensers off; spend limit 0). The "not now" lines are the preset holding. |
| 8 | **Hands off the mouse and keyboard** while it runs: touching them stops the bot on purpose. F12 stops it from anywhere. | F12 stops it. Your own mouse and keyboard are free: the game is on its hidden screen. *(from the lead)* |
| 9 | Expect these, and do not report them as new: the first trip may drift to the next field; a walk home can miss, and the bot then respawns and loses that bag; a few "unreadable counter" reads per run. | Expect these, and do not report them as new: the first trip may drift to the next field; a walk home can miss, and the bot then respawns and loses that bag; a few "unreadable counter" reads per run. |
| 10 | When something goes wrong, send the log from the start to "RUN END" and the pictures in `var/badreads`, with what the screen looked like. A run that ends "exit 0, keys held: none" ended cleanly even if a trip in it failed. | When something goes wrong, send the log from the start to "RUN END" and the pictures in `var/badreads`, with what the screen looked like. A run that ends "exit 0, keys held: none" ended cleanly even if a trip in it failed. |

### Your PC

**Windows**

- Windows 10 (version 1903 or newer) or Windows 11, 64-bit.
- A monitor of **1920x1080 or larger**. Every screen position the bot uses is
  measured on a 1920x1080 picture of the game.
- Display scale (Windows Settings > Display > Scale): **set it to 100%** for
  the monitor Roblox is on. Note what yours is when you report.
- **The game picture must be exactly 1920x1080.** Hivemind sizes the Roblox
  window itself; if it still comes out another size, Start stops and says the
  size it got.
- **Roblox installed from roblox.com**, not from the Microsoft Store.
  Hivemind finds Roblox through the `roblox://` link handler and the
  `Roblox\Versions` folder that the roblox.com installer sets up.
- Roblox does not run inside a virtual machine, so test on a real PC.
- How much RAM and which graphics cards work best on Windows is not known yet:
  ask in the Discord, and tell us yours.

**Linux**

- **Any desktop, Wayland or X11.** The game runs out of sight inside labwc
  (in your distro's packages) and you watch it in Hivemind's live view. So
  far only Arch with KDE Plasma has been tried; tell us yours.
- **Room for a 1920x1080 window.** The game picture must be exactly
  1920x1080; a smaller screen is untested.
- **KDE Plasma (Wayland) with Hyprland 0.56 or newer** gets a Hyprland
  window with the game in it instead, as before.
- **Sober** (the Roblox app for Linux) from Flathub. The first-run window can
  install it for you (about 1 GB the first time).
- **Python 3.12 or newer** (`hivemind doctor` checks it).
- **At least 6 GB of free RAM** when you press Play (Hivemind will not start
  with less; 8 GB of RAM in the PC is usually not enough yet, 12 GB or more
  works) and a GPU that runs Roblox. AMD and Intel are the
  safe choices. **NVIDIA is untested**: it may still work, so tell us.
- Your user in the **`input` group** is needed, so the F12 panic
  key works everywhere (see [How to stop it](#how-to-stop-it-f12-and-friends)).

### Your game and account

- **Your Roblox username.** Set "Your Roblox username" in Settings (the
  search box at the top right finds it: type `username`). The walk home steers toward the
  name printed on your own hive, which is how it finds your hive among the
  others. It is only read from the screen, never typed.
- **A private server is best.**
  - Linux joins **your own private server** through the game's Servers tab.
    No private server? Set Settings > Server > "Which server Start joins" to
    **"a public server"**. The other choices there (a share link, a named
    server) do not get in on Linux yet. On a public server other players are
    around, and if no hive is free the bot stops and says so.
  - Windows joins by **share link**: in Roblox, open Servers, your server,
    Configure, and copy its share link. Paste it in Settings > Server >
    "Share link to join", and **check that "Which server Start joins" on the
    same page reads "this share link"**. A new install sets that for you, but
    an upgrade or settings you brought over keep your old choice, and then
    the link is ignored. With no link in use, Windows joins a **public** Bee
    Swarm server. One more check: "Private server share link" and "Follow a
    friend in" (type them in the search box) are used before all of this,
    so leave them empty unless you mean to use them.
- **Set these in Roblox's own Settings** (Esc in the game, then Settings):
  - **Shift Lock Switch: On.** The bot presses Shift to lock the camera on
    its walks; with the switch off it walks the wrong way, so Start refuses.
  - **Graphics Mode: Manual, Graphics Quality: 10** (the slider all the way
    up). Every screen read was measured at 10.
  - **Camera Mode and Movement Mode: Default.** Text size: Medium.
  - **Language: English.** The bot reads the game's words off the screen.
  - **Linux: the Roblox app's theme must be Light** (the app's Settings >
    Theme). On the dark theme the bot never sees the app's home page and the
    start ends with "app never reached home".

  On Linux, "Fix the game's settings for the bot" (Settings, on by default)
  sets Shift Lock Switch, Camera Mode, Movement Mode and Text Size for you
  while the game is closed. Graphics, language and theme are yours to set.
- **Leave Roblox's keybinds at their defaults.** The bot presses the standard
  keys (W A S D, Space, E, Shift for shift lock, `,` and `.` to turn the
  camera, Page Up and Page Down). Changed keybinds, other screen sizes and
  other UI scales are not supported yet.
- **Leave the camera to the bot.** Do not leave the camera **locked** when you
  hand over (the Shift Lock Switch setting stays On, the lock itself off):
  the bot assumes it starts unlocked and cannot see it, so it will not undo a
  lock you left on. The "Zoom out while farming" and "Tilt
  camera down while farming" settings are best left at 0 for now.
- **Close your own games first.** "Pause while you play a game" is on by
  default: if you start a Steam game, Minecraft, your own Roblox or (on
  Windows) any full-screen app, the bot finishes its step and pauses. It
  never resumes by itself: press Resume when you are done.

### Your account is not ours: what the bot works out, and what it needs from you

Almost everything so far was measured on one late-game blue hive on one Linux
PC. Yours will differ, and that is what this test is for.

**It works these out by itself, so you set nothing:**

- Your **bag size**: read off the screen at every check.
- Your **bee count**: read from the bee menu as your hive grows, so new fields
  open when you have the bees for them.
- Your **items**: one is used only after the bot has opened your inventory and
  counted it there.
- What each **field is worth to your hive**: learned as it plays. Nothing is
  copied from our account.
- **Which hive slot is yours**: measured when it claims one.
- Your **monitor**: any size gets a 1920x1080 game picture, or a plain line
  saying why not.
- Your **keyboard layout**: keys are sent by their position, so AZERTY or
  QWERTZ should not matter. Not tried on one yet: tell us yours.
- **Shift Lock, Camera Mode and Click to Move**: a wrong one stops the start
  and says which.
- The doctor names **Store Roblox, Avast, low memory and missing packages** in
  plain words.

**It needs these from you:**

- **The game in English.** The Honey label is matched as the English word; in
  another language the start says "Game screen layout" is off.
- **Display scale 100%** on the screen Roblox is on. At 125% or 150% (most
  laptops) the doctor warns and the screen check at Start is expected to say
  "set display scaling to 100%". Nobody has run it on a real scaled screen
  yet: if you have one, send us that line.
- **Honest answers at first run** about your hive colour, your glider and your
  gear. These are asked, not read. "Not sure" for the colour plays the blue
  plan; a glider you do not have means flights that fall short.
- **After new boots or a speed item**, tell us if walks stop short or overrun.
  Walk speed is measured when it claims a hive, at most weekly.
- **Do not cap the frame rate under 60.** Walks are timed, and were measured
  at a high frame rate.
- **Linux without a private server:** choose "a public server" (above). The
  doctor does not catch this; the join fails later with a plain line.
- **A small hive: stay on [Safe settings](#safe-settings).** Bosses, Vicious
  Bee, the Ant Challenge and bug runs are off by default. A guarded field is
  only learned to be dangerous by dying there.

**Not tried on a real PC yet. If this is you, say so in your report:** a
Windows user name with accented or non-English letters (tested 14 Dec on
copies of the app, not on a real account of that name), Windows HDR, an
NVIDIA card, Defender as your only antivirus, changed Roblox keybinds, and
on Linux GNOME, Sway, X11 or a Steam Deck.

## Install on Windows

The Windows alpha is not out yet. When it is, this is how the installer
works.

1. You get one file, **`Hivemind-Setup.exe`**. (If you were sent
   `Hivemind-Setup-PARTS.exe` with some `.bin` files, keep them all in the
   same folder and run the `.exe`.)
2. Double-click it. It is a normal Next / Install / Finish wizard. It installs
   **for your user only**, so it does not ask for an admin password. Python,
   every library and the text reader (Tesseract) are inside it: you install
   nothing else.
3. Open **Hivemind** from the Start menu (or the desktop shortcut, if you
   ticked it).

**"Windows protected your PC".** The installer is **not code-signed yet**, and
Windows warns about any program it has not seen many times before. Click
**More info**, then **Run anyway**.

**Antivirus.** Some antivirus programs scan a new installer before it opens,
and may cover the setup window for a moment. That is normal: let the scan
finish. If your antivirus is worried, every line of the code is public, and
the Python inside is the Python Software Foundation's own signed program.

**Getting past the warning, click by click** (Windows 11; the file was
downloaded, so Windows marks it as from the internet):

1. Double-click `Hivemind-Setup.exe`. A blue box says **"Windows protected
   your PC"** and "Microsoft Defender SmartScreen prevented an unrecognised
   app from starting." Its only button is **Don't run**.
2. Click the small **More info** link under the text. The box now shows
   `App: Hivemind-Setup.exe` and `Publisher: Unknown publisher`, and a second
   button.
3. Click **Run anyway**. The normal setup wizard opens. No admin password is
   asked for.

If there is no "More info" link, your PC is set to block unrecognised apps
(Windows Security > App & browser control > Reputation-based protection, or
a work/school PC's policy): Hivemind cannot be installed there until that is
changed. Not seen on a tester's PC yet: tell us the exact words you got.

**What an install does, measured** (14 December 2026, Windows 11, a PC with
Avast and Microsoft Defender off; the installer was built on that PC, so
Windows showed no SmartScreen box for it, and the steps above are Windows'
standard ones, still to be confirmed on a downloaded copy):

| step | result |
|---|---|
| install | 58 s, 273 MB in `%LOCALAPPDATA%\Programs\Hivemind`, no admin prompt |
| antivirus (Avast) | the install and the app's check ran to the end; nothing was blocked (any pop-up it showed was not recorded) |
| the app's own check (`--selftest`) | nine of nine lines "ok" |
| `hivemind doctor` | "31 checks, 0 to fix, 3 warnings" (Avast's HTTPS scanning, low free memory, Graphics Quality not 10) |
| uninstall | 5 s; the app folder and both shortcuts gone; `%LOCALAPPDATA%\Hivemind` (your settings) kept |
| install again | settings and secrets unchanged, byte for byte |

**With no game open.** "Test my setup" does not need Roblox open and does not
look for one: it opens the game itself. Close your own Roblox first. If
Roblox is not installed at all, its first line is
`FAIL  Join the game: RuntimeError: Roblox is not installed: ...`; install
Roblox from roblox.com/download (not the Microsoft Store) and test again.

Where things go:

| what | where |
|---|---|
| the app | `%LOCALAPPDATA%\Programs\Hivemind` |
| logs and what it learned | `%LOCALAPPDATA%\Programs\Hivemind\var` |
| your settings and presets | `%LOCALAPPDATA%\Hivemind` |

Installing again (an update) keeps your settings and logs. If Hivemind is
open, Setup offers to close it first.

## Install on Linux

The full steps are in
[`installer/linux/README-LINUX.md`](../installer/linux/README-LINUX.md). In
short:

- **NixOS:** add four lines to `configuration.nix` (Hyprland, Flatpak, the
  `input` group, flakes), rebuild, log out and back in, install Sober, then
  `nix run . -- doctor` and `nix run .` in the Hivemind folder.
- **Arch, Fedora:** run `./install.sh`. It installs
  into `~/.local/share/hivemind`, adds a `hivemind` command and a menu entry,
  and **never uses sudo**. If something is missing it prints one command for
  you to run yourself.
- **Ubuntu, Mint and Debian:** `./install.sh` too. Not tried by anyone yet.

Then run **`hivemind doctor`** (or "Check this PC" from the menu entry). It
checks every requirement and prints the fix for your distro. Fix every ✗
before you press Play.

Hivemind runs from `~/.local/share/hivemind/app`; its logs are in the `var`
folder there. Your settings are in `~/.config/hivemind`.

## Your first run

### Linux

The first time you open Hivemind, a **"Set up Hivemind"** window walks you
through three steps (about five minutes):

1. **Install Sober**, from Flathub, just for your user.
2. **Log in to Roblox.** Press Open Roblox. Roblox opens in Hivemind's own
   game window and its picture appears in the setup window: click the picture
   and log in as usual, then press **Done, I'm logged in**. You type your
   password into Roblox yourself; your login stays saved in Sober. While you
   are there, set the Roblox app's theme to **Light** and its language to
   **English** (see [Your game and account](#your-game-and-account)).
3. **Start.** Hivemind checks that everything is in place, then starts.

Until every check has passed once, Hivemind shows the first-run check when it
opens. Want to look around with no game? `hivemind demo` opens the window with
recorded demo data.

When it plays: Sober starts out of sight (on KDE with Hyprland, in a Hyprland window), and the bot joins and
walks to its field. **Don't click into that window while it plays**: your
clicks then go to the game. On desktops other than KDE, **don't minimise it**
either (a minimised window sends no pictures, and the bot loses sight).

### Windows

There is **no setup window on Windows yet**. Today:

1. The installer has already written the safe settings (below).
2. Sign in to Roblox yourself, the way you always do. Open Bee Swarm once by
   hand, set Roblox's Settings as listed under
   [Your game and account](#your-game-and-account) (Shift Lock Switch On,
   Graphics Quality 10, English), then **close Roblox**: Hivemind opens its own, and a Roblox you
   opened yourself counts as you playing (so the bot pauses for it).
3. Open Hivemind. Paste your private server's share link in
   **Settings > Server**, check that "Which server Start joins" reads
   "this share link", and set your Roblox username.
4. Press **Start** (F1). Hivemind opens Roblox by link, makes its window
   borderless at 1920x1080, brings it to the front and plays.

**The PC is the bot's while it plays.** Windows has one mouse and keyboard,
and the bot's keys go to whatever window is in front. So when you switch to
another window, the bot **lets go of every key and pauses**; when Roblox is in
front again, it carries on. Using your PC beside the bot is planned for later.

## Safe settings

Every new install starts with the **Safe first run** preset:

- one field (**Sunflower**), near the hive, with no mobs;
- it converts honey when the backpack is 95% full;
- **quests, buying, crafting, planters, bosses, mobs, hatching, boosts, the
  vision model, alerts and start-on-boot are all off**;
- "Pause while you play a game" is **on**.

Please test with these first. Once the basics work for you, turn things on one
at a time in Settings, so a report can say which switch changed what. You can
always go back: pick **Safe first run** in the preset list at the top of the
window. Every optional feature in Hivemind is off until you turn it on.

## How to stop it (F12 and friends)

| key | what it does |
|---|---|
| **F12** (emergency stop) | Stops everything and lets go of every held key. |
| F3 / the Stop button | Stops the bot normally. |
| F2 / the Pause button | Pauses; press again to resume. |
| F1 / the Start button | Starts. |

F1, F2 and F3 work while the Hivemind window has focus. **F12 is meant to
work wherever you are**:

- **Windows:** F12 is read wherever the focus is. It is missed while a UAC
  prompt or a program running as administrator is in front, so in that case
  close the prompt first. Hold the key for a moment rather than a very quick
  tap.
- **Linux:** in the `input` group, the bot reads F12 from the keyboard itself,
  even if its game window stops responding. Without it, Hivemind uses F12
  while its window has focus, plus a desktop-wide shortcut on KDE, GNOME and
  Hyprland (your desktop may ask you once to allow it) or on X11. `hivemind
  doctor` says which one you have. If it shows ✗, there is no working panic
  key: fix that before you run the bot unattended.

You can change the key in Settings > General > "Emergency stop key". If the
bot ever had to be killed, Hivemind tells you so: press **F12** once
afterwards, because it releases any key that may still be held.

## What to report, and how

**One report per test.** Please include:

- **What you did**, what you **expected**, and what **happened** (exact words
  on screen help a lot).
- **Your PC:** Windows version or Linux distro and desktop, graphics card,
  monitor size, and on Windows your display scale.
- **Linux:** what `hivemind doctor` printed.
- **The debug bundle** (below) for anything odd.
- Anything confusing in installing or setting up, exactly as you saw it.
- Does it fight your real mouse? Does it ever type into another window? Tell
  us exactly what happened.

### The report form

Copy this, fill it in, and send it with the debug bundle (below). It is the
eight things we went looking for after every failed run on the first Windows
test day; each one answered a question that otherwise took a second message.
Lines 2, 3, 4 and 6 are text the bot printed: **paste them, do not retype or
summarise them.** Leave a line empty rather than guess.

```
HIVEMIND TEST REPORT
1. Version and PC:      (Help page's version line; Windows or Linux; first run
                         after installing, or run number __ today)
2. The exit line:       (the log's last line that begins "RUN END")
3. The 30 lines before it:
                        (paste them)
4. The doctor's LAST line, from before this run:
                        (it begins "Do not press Start yet:" or says how many
                         to fix and how many warnings)
5. The screen when it went wrong, pick one:
                        loading / hive pad / in a field / a game menu open /
                        a Roblox error or "Disconnected" box / walking / other: __
                        and one sentence: what you expected to see instead
6. Four lines from the top of the log:
                        the "screen check" line
                        the "server.join" line
                        the "capture:" line (frames a second)
                        the "game settings:" line
7. Pictures:            (the newest folder's name in var/incidents, and how
                         many files are in var/badreads; the bundle carries them)
8. You and the settings: time on your PC's clock; did you touch the mouse or
                        keyboard, or switch window; anything changed from the
                        safe preset (which setting, to what)
```

Take out your share link and your Roblox username before you paste (see
[What not to share](#what-not-to-share)); the bundle does that for its own
files, but not for text you paste yourself.

### The debug bundle

One zip with what the team needs to debug a run: your newest logs, the
newest incident pictures, your settings, and (on Windows) your screen and
Roblox window sizes.

- **Easiest:** Settings › Help › **Report a problem**. It makes the zip and
  opens its folder. Saw something odd while it played? Press **Save this
  moment** under the live view first, and the zip has those seconds too.
- **Windows:** open a terminal in `%LOCALAPPDATA%\Programs\Hivemind` and run
  `python\python.exe scripts\debug_bundle.py`
- **Linux:** in a terminal, run `hivemind bundle`

It prints where it wrote the zip: `var/reports/debug-bundle-<date>-<time>.zip`
in the app folder. `--runs 5` adds more run logs (the default is 3). The
pictures are thinned to about 8 MB so the zip fits a Discord DM;
`--frames-mb 0` keeps them all.

**What it takes out for you:** your Telegram bot token, chat id and Discord
webhook, your API keys, your private-server links (and their codes), your
private server's name, the friend you follow, and your Roblox username.
Text files have them replaced with `[secret]` or `[blanked]`; any other file
that holds one is left out, and `left-out.txt` lists it.

**What it cannot take out:** the zip holds **pictures of your game**, and a
picture can show your username (it is printed on your hive), your friends, or
chat. So **send the bundle privately** (a DM to the team), **never in a public
channel**.

### Screenshots

Full-screen screenshots of a problem help (on Windows, Win+Shift+S). Check
them before you post: **don't post a screenshot that shows your username in a
public channel.** Send those privately.

## What not to share

Never post these anywhere public (a channel, an issue, a screenshot, a
stream):

- your **private-server link** or share link;
- your **Roblox username** and your friends' names (they show in game
  pictures);
- any **password**: Roblox, Google, Telegram or your PC's (nobody on the team
  will ever ask for one);
- your **Telegram bot token** or **YouTube API key**;
- the files `telegram.env`, `secrets.env` and `server.yaml` from your settings
  folder.

**Presets hold more than you think.** A preset (the preset list's "Save
current as preset", or Export preset) leaves out your keys, tokens and
share links, but it keeps **your Roblox username**, your **server name**
(often named after your username) and a **friend's user id**. Before you share
a preset, open the file in a text editor and blank `account.username`,
`server.name` and `account.follow_user`.

Leaked something by accident? [`docs/SECURITY.md`](SECURITY.md) says how to
replace each secret.

## Known limits today

- **Windows is new.** Every screen position was measured on the Linux
  (Android) Roblox app. The Windows app may look different in places, so the
  bot can misread a menu. Those reports are exactly what we need.
- **Windows: the PC is the bot's while it plays.** Switching windows pauses
  it. Using the PC beside the bot is planned (roadmap RL6j).
- **Windows joins by share link, or a public server.** Whether the share link
  gets into your server on every PC is not proven yet: please report it either
  way. If the link does not join, the bot stops and says "your share link did
  not join: copy a new one from Roblox"; it does not go to a public server
  on its own. To use a public server, pick "a public server" in Settings >
  Server.
- **Windows offers two server choices only**: "this share link" and "a public
  server". "A named server" and "follow me" are Linux's for now; nobody has
  seen either join on Windows, so Windows does not show them.
- **Test your setup first.** "Test my setup" beside Start (or
  `hivemind check-game` on Linux) opens the game for a minute, checks the
  picture's size, reads Honey and Pollen, takes one short step, lets go of
  every key and closes the game. Each step says PASS or FAIL; a FAIL makes a
  debug bundle to send. Not yet tried on a tester's PC: tell us what it said.
- **No setup window on Windows yet.** The PC check (`hivemind doctor`) does
  run on Windows (measured 14 December 2026), from the install folder:
  `python\python.exe -m hivemind.cli.main doctor`.
- **Only 1920x1080 is measured.** Start stops when the game picture is any
  other size. Other screen sizes, UI scales and keybinds are not supported yet. A screen smaller than 1920x1080 (a laptop, a Steam
  Deck) is untested on Linux.
- **Linux: only Arch with KDE Plasma has been tried.** Other distros and
  desktops use labwc and should work; NVIDIA graphics are untested.
- **Joining a friend's server by name only watches for now** (it logs what it
  would do and does not click).
- **No macOS yet** (roadmap RL7).
- **No auto update yet.** You install each new build yourself (roadmap
  U15f).

The full list of what is built, being tested and planned is in
[`docs/ROADMAP-PUBLIC.md`](ROADMAP-PUBLIC.md).

## Known traps

Found on real Windows PCs. `hivemind doctor` warns about the first two.

- **Avast stops Roblox starting.** Its Web Shield scans HTTPS, and Roblox
  then says "Failed to download or apply critical settings". In Avast, turn
  off "Enable HTTPS scanning" (Menu > Settings > Protection > Core Shields >
  Web Shield), or add Roblox as an exception (Menu > Settings > General >
  Exceptions: `%LOCALAPPDATA%\Roblox\*`). The bot's failed start then says
  "an antivirus HTTPS scan blocked Roblox's download".
- **roblox:// links must open Roblox's own player.** That is
  RobloxPlayerBeta.exe. It may sit in the tray with no window: that is normal.
  If the doctor says another program opens them and Roblox does not start,
  reinstall Roblox from roblox.com.
- **Don't play on the same account on another device while the bot plays.**
  Roblox kicks the bot (disconnect reason 273). The bot stops and does not
  rejoin, so your other device is not kicked back. Press Play again when you
  are done.

## Uninstall

- **Windows:** Settings > Apps > Hivemind > Uninstall. Your settings
  (`%LOCALAPPDATA%\Hivemind`) and logs (`var`) are kept; delete those folders
  yourself to remove everything.
- **Linux:** `hivemind uninstall` keeps your settings and what it learned;
  `hivemind uninstall --purge` removes everything. On Nix, also run
  `nix profile remove hivemind`.

<!--
FOR MAINTAINERS: where each claim comes from (keep this page true to the code).
- Never/always rules: AGENTS.md hard rules; world/settings.py LOCKED
  (safety.never_chat only); docs/SECURITY.md; the
  public README's Safety and FAQ (tools/export_public.py README).
- Windows PC needs: installer/hivemind.iss (MinVersion 10.0.18362,
  x64compatible, PrivilegesRequired=lowest, the PARTS build);
  platform/win/session.py (1920x1080 client, borderless, roblox:// protocol
  key, Roblox\Versions fallback, DPI awareness); act/bootstrap.py
  WINDOWS_PUBLIC; the Windows port notes (display scale, roblox.com client,
  no VMs).
- Linux needs: installer/linux/README-LINUX.md, cli/doctor.py.
- Game settings: world/settings.py account.username, server.*,
  gather.camera_zoom_out, gather.camera_tilt; act/routes.py CAMERA_KEYS;
  world/bearings.py + nav/journey.py (shift lock assumed off at spawn, only
  the bot's own toggle undone); data/presets/safe-first-run.yaml;
  scripts/run_farm.py + platform/lastserver.target (follow_user and
  account.share_link first, server.link only with server.join "this share
  link"); installer/hivemind.iss (settings.yaml onlyifdoesntexist).
- What goes online: alerts (telegram/discord env), stream.youtube_api_key,
  brain/waxcalc.py API (the game wiki).
- Presets: gui/panels/settings.py export_preset (drops SECRET and
  NOT_IN_PRESETS only).
- First run: gui/firstrun.py, gui/app.py first_run_check, installer/linux/
  hivemind; Windows: gui/shell.py HOW_TO_START, brain/controls.py
  (GameNotFocused is a pause).
- Stop keys: gui/window.py (F1-F3), gui/panic.py, platform/win/panic.py,
  cli/doctor.py safety(), gui/launcher.py (kill message).
- Debug bundle: scripts/debug_bundle.py (secret_values: .env values of 12+
  characters, so a short Telegram chat id is not blanked; PRIVATE_KEYS).
- Install paths: installer/README.md, installer/hivemind.iss.
- Limits: docs/ROADMAP-PUBLIC.md, act/join.py JOIN_CHOSEN_LIVE.
-->
