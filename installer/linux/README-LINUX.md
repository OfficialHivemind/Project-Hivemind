# Hivemind for Linux: tester guide

Hivemind plays Bee Swarm Simulator for you. It runs the game (Sober, the
Android Roblox) out of sight, on a screen of its own, so your real mouse and
keyboard stay yours. This is a **test build**: expect rough edges, and please
tell the Hivemind team what you see (see "Reporting" at the end).

The full tester guide is [`docs/TESTING.md`](docs/TESTING.md), and what
Hivemind will and will not do is in [`docs/SECURITY.md`](docs/SECURITY.md).
Both are in this folder.

**Read this first:** bots and macros can break Roblox's rules, and Roblox can
ban the account that uses one. Use Hivemind at your own risk.

## Which Linux works

- **Tried by us:** Arch with KDE Plasma.
- **Should work, not tried by anyone yet:** Fedora, Ubuntu 24.04 or newer,
  Linux Mint 22, Debian 13, Pop!_OS and NixOS, on any desktop (GNOME, KDE,
  others), Wayland or X11. If you try one, please tell us how it went.

## What you need

- **labwc** (a small program the game runs inside, out of sight; it is in
  every distro's own packages and `./install.sh` tells you the command).
  You watch the game in Hivemind's own live view. On KDE Plasma (Wayland)
  with Hyprland 0.56 or newer installed, Hivemind uses a Hyprland window
  instead, as it always has.
- **Sober** from Flathub, logged in to your Roblox account.
- **At least 6 GB of free RAM** when you press Play. Hivemind will not
  start with less. A PC with 8 GB of RAM is usually not enough yet. 12 GB or
  more works. You also need a GPU that runs Roblox. AMD and Intel are the
  safe choices. NVIDIA is untested.
- Your user in the **`input` group**, so the **F12 panic key** works. This is
  needed. The input group lets programs read your keyboard. Hivemind only
  listens for F12 (and W, A, S, D while it learns). To undo it later, run
  `sudo gpasswd -d $USER input`.

## NixOS

1. Add these lines to `/etc/nixos/configuration.nix`, then run
   `sudo nixos-rebuild switch`. Log out and back in afterwards, because the
   input group only applies to new logins.

   ```nix
   programs.hyprland.enable = true;   # KDE Plasma: Hyprland built against your GPU drivers
   environment.systemPackages = [ pkgs.labwc ];   # every other desktop
   services.flatpak.enable = true;    # for Sober
   users.users.<you>.extraGroups = [ "input" ];   # the F12 panic key
   nix.settings.experimental-features = [ "nix-command" "flakes" ];
   ```

   You do not need uinput (`hardware.uinput.enable`). Hivemind types through
   Hyprland's own virtual keyboard, not through /dev/uinput.

2. Install Sober. This needs no root:

   ```sh
   flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
   flatpak install --user -y flathub org.vinegarhq.Sober
   ```

   Open Sober once and log in.

3. In this folder:

   ```sh
   nix run . -- doctor     # checks your PC: every line should be ✓
   nix run .               # opens Hivemind
   nix profile install .   # optional: adds `hivemind` and a menu entry
   ```

   Hivemind copies itself to `~/.local/share/hivemind/app`, because it writes
   logs and what it learns next to its code.

## Arch, Fedora, Ubuntu, Mint and Debian

```sh
./install.sh
```

It installs into `~/.local/share/hivemind` and adds `hivemind` plus a menu
entry. It never uses sudo. If anything is missing, it prints **one command**
for you to run yourself, for example:

- Arch: `sudo pacman -S --needed labwc pyside6 python-pywayland ...`
- Fedora: `sudo dnf install labwc python3-pyside6 ...`
- Ubuntu, Mint, Debian: `sudo apt install labwc python3-venv python3-pyside6.qtwidgets ...`

Some problems are not fixed by a package (too little free memory, for
example). Then do the fix written under that line.

For the panic key, run `sudo usermod -aG input $USER`, then log out and back in.

## Your first 10 minutes

1. Run `hivemind doctor`, or use "Check this PC" from the menu entry. Fix every ✗.
2. Open Hivemind. The first-run check appears until everything passes.
3. Hivemind starts with **safe settings**:
   - one field (Sunflower)
   - it converts honey when the bag is full
   - quests, buying, crafting, bosses and hatching are all **off**

   You can turn things on in Settings later.
4. Hivemind joins **your own private server** through the game's Servers
   tab. If you don't have one, set Settings > Server > "Which server Start
   joins" to **"a public server"**. Not sure it will work on your PC? Press
   **Test my setup** (or run `hivemind check-game`) first: it opens the game
   for a minute and says PASS or FAIL for each step, with no farming.
5. Press **Play**. Sober starts out of sight, and the bot joins and walks to
   its field. Watch it in Hivemind's live view. **F12 stops everything.**
   (On KDE with Hyprland the game is in a Hyprland window instead: don't
   click into it while the bot plays, because your clicks go to the game.)
6. Want to look around first? Run `hivemind demo` to open the window with
   recorded data. No game is needed.

## Privacy

Hivemind sends **nothing** over the internet unless you turn something on.
Only these connect, and only after you switch them on in Settings: update
checks (GitHub), Telegram alerts, Discord alerts, stream chat, server
hopping and the Wax calculator's Load button.

What it keeps on your PC:

- your settings and tokens: `~/.config/hivemind`
- logs, what it learned and game pictures: `~/.local/share/hivemind/app/var`.
  The pictures can show your Roblox name and the game chat.

## Uninstall

```sh
hivemind uninstall           # keeps your settings and what it learned
hivemind uninstall --purge   # removes everything
nix profile remove hivemind  # (Nix only, in addition)
```

## Reporting

Send these to the Hivemind team **in a private message** (a DM on the
Hivemind Discord, not a public channel):

- what `hivemind doctor` printed
- your distro
- your GPU
- the debug bundle. Make it with:

  ```sh
  hivemind bundle
  ```

  It removes your username, server links and secret codes first, and prints
  where it saved the file.

Do not send the raw log files from `var/night`. They can contain your
username and your private server link.
