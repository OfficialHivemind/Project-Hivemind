# Troubleshooting Hivemind

Find what you see, try the fix, and if that doesn't help, open a bug report
(see [the end of this page](#still-stuck)). Quick answers about safety and
setup are in [`FAQ.md`](FAQ.md); the full tester guide is
[`TESTING.md`](TESTING.md).

**First, on Linux:** run `hivemind doctor` (or "Check this PC" from the menu
entry). It checks everything below that can be checked and prints the fix
for your distro. Fix every ✗ before anything else.

## Installing

**Windows says "Windows protected your PC".**
The installer is not code-signed yet, and Windows warns about any program it
has not seen many times before. Click **More info**, then **Run anyway**. Only
do this for a file from this repository's Releases page.

**My antivirus flags or blocks the installer.**
New, unsigned installers that carry their own Python are often flagged by
mistake. Check the file's SHA-256 against the one in the release notes: if it
matches, the file is the one we built from this code. If your antivirus still
worries you, you can build the installer yourself from the source
(`installer/README.md`). Please report the antivirus name and the detection
name in an issue, so we can send it to the vendor as a false positive.

**Linux: the doctor says labwc is missing.**
labwc is the small program the game runs inside, out of sight. Install it
with the command the doctor prints (`sudo apt install labwc` on Ubuntu, Mint
and Debian). Hivemind was measured on labwc 0.20; it needs 0.7 or newer.

**"The game window is WxH, but Hivemind needs it at exactly 1920x1080".**
Every screen position the bot uses is measured on a 1920x1080 picture, so it
does not start on any other size. Linux: set Settings > Performance > Hidden game screen to
`labwc`, which is always 1920x1080. Windows: put Roblox on a monitor of at least 1920x1080 and
set Windows Settings > Display > Scale to 100% for it. Then press Start again.

**"BREAKS THE BOT: Shift Lock Switch is off" (or Camera Mode, Movement Mode).**
A Roblox setting that makes the bot walk the wrong way, so it does not start.
The line itself says which switch to change in Roblox's Settings. On Linux,
close the game and press Start again: Hivemind sets it for you ("Fix the
game's settings for the bot" in Settings).

**It stops with "Sober shows its Welcome to Sober window".**
Sober (the Roblox client on Linux) has never been opened on this PC, so it is
waiting on its own first-launch window. Open Sober yourself once from your app
menu, press **Continue**, log in to Roblox, and close it. Then press Start
again. Hivemind never presses that button for you: its terms are yours to read.

**It never gets past the loading screen ("app never reached home").**
On Linux, first check the Roblox app's theme: it must be **Light** (in the
Roblox app, Settings > Theme). The bot knows the app's home page by its
brightness and never sees a dark one.
Usually Roblox itself: a disconnect, a Roblox outage, or the Roblox client
crashing while it starts. Press **Stop**, close the game window, wait a minute
and press Start again. If it keeps happening, report it with the debug
bundle (below) and the time it started.

**Windows: Roblox says "Failed to download or apply critical settings".**
An antivirus is scanning Roblox's HTTPS traffic (seen with Avast's Web
Shield). In Avast: Menu > Settings > Protection > Core Shields > Web Shield,
untick "Enable HTTPS scanning", or add an exception for
`%LOCALAPPDATA%\Roblox\*` (Menu > Settings > General > Exceptions). The
failed start says "an antivirus HTTPS scan ... blocked Roblox's download".

**Windows: the doctor says roblox:// links open with another program.**
The bot starts Roblox through those links, so they should open
RobloxPlayerBeta.exe (Roblox's own player; it can sit in the tray with no
window). If Roblox does not open on Start, reinstall Roblox from
roblox.com/download.

**It joined a public server instead of mine.**
- **Windows:** paste your private server's share link in **Settings >
  Server**, then check that "Which server Start joins" on the same page reads
  **"this share link"**. With no link in use, Windows joins a public server.
- **Linux:** Hivemind joins your own private server through the game's
  Servers tab, unless "Which server Start joins" reads "a public server".
- "Private server share link" and "Follow a friend in" (type them in the
  search box) are used before everything else: leave them empty unless you
  mean to use them.

**"no private-server Join button in the drawer".**
If you have no Bee Swarm private server (it can also be the list not loading
once), set
Settings > Server > "Which server Start joins" to **"a public server"**.

**"your share link did not join: copy a new one from Roblox" (Windows).**
In Roblox open Servers, your server, Configure, and copy the share link again.
Paste it in Settings > Server > "Share link to join" and press Start. No
private server? Pick "a public server" on the same page.

**"could not find a free hive".**
Every hive the bot looked at was taken, three joins in a row. Use a private
server, or press Start again to try another public server.

**"not enough memory to start the game".**
The message says how much is free and how much is needed. Close other
programs (a browser, another game), or turn off the optional vision model:
Settings, search `vision`, "Use the local vision model".

**It walks to the wrong hive or can't find its own.**
Set **"Your Roblox username"** in Settings (type `username` in the search
box). The walk home steers toward the name printed on your hive. It is only
read from the screen, never typed.

## While it plays

**It stopped: "your account joined Roblox on another device".**
You (or someone) joined Roblox on the same account on a phone or another PC,
and Roblox kicked the bot (reason 273). The bot stops and does not rejoin, so
it does not kick that device back. Press Play when you are done there.

**It paused by itself.**
"Pause while you play a game" is on: another game or your own Roblox was
opened. On Windows, switching to any other window also pauses it. Press
Resume when you are done.

**My clicks go to the game (Linux).**
Don't click into the game window while the bot plays. On desktops other than
KDE, don't minimise that window either: a minimised window sends no
pictures, and the bot loses sight.

**The camera or movement is wrong.**
- Turn **shift lock off** before you start. The bot assumes it starts off.
- Leave Roblox's keys at their defaults (W A S D, Space, E, Shift, `,` `.`,
  Page Up / Page Down).
- Leave "Zoom out while farming" and "Tilt camera down while farming" at 0.
- Only a 1920x1080 game picture is measured. Other screen sizes and UI
  scales are not supported yet. On Windows, a 100% display scale is the
  safest.

**F12 does nothing (Linux).**
Add yourself to the `input` group (`sudo usermod -aG input $USER`), then log
out and back in. Without it, F12 only works while the Hivemind window has
focus, plus a desktop-wide shortcut on some desktops. `hivemind doctor` says
which one you have.

**A key seems stuck after the bot was killed.**
Press **F12** once. It lets go of every key the bot may still be holding.

**It does something risky I didn't turn on.**
Stop it (F12), then pick **Safe first run** in the preset list at the top of
the window and report what happened. Every optional feature is off until you
turn it on.

## Still stuck?

Open a **Bug report** from this repository's Issues tab, or ask in the
Discord. Include:

- what you did, what you expected and what happened (exact words help);
- your system: Windows version or Linux distro and desktop, graphics card,
  screen size;
- on Linux, what `hivemind doctor` printed.

For anything odd during a run, make a **debug bundle**:

- **In the app:** Settings › Help › **Report a problem** (and **Save this
  moment** under the live view while the odd thing is on screen)
- **Linux:** `cd ~/.local/share/hivemind/app && .venv/bin/python scripts/debug_bundle.py`
- **Windows:** in `%LOCALAPPDATA%\Programs\Hivemind`, run
  `python\python.exe scripts\debug_bundle.py`

It takes your tokens, links and username out of the text files, but it holds
**pictures of your game**, which can show your username, friends or chat.
**Send it privately to the team, never in a public channel or issue.**
