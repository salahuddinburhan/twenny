# Twenny! 🎙️ A game show of twenty yes/no questions

**Twenny** is a retro '70s game-show take on Twenty Questions. The host secretly picks a thing (an animal, an
object, a food, a place…) and you have up to **20 yes/no questions** to work out what it is. The host is an AI: it
answers your questions honestly with *yes*, *no*, *sometimes* or *not sure*, and gives one hint when you get stuck.
Win with fewer questions for a bigger score and climb the leaderboard.

There are two ways to play, in one app:

| | |
|---|---|
| **Classic Show** (version 1) | The TV studio: a host, turn lights and a flip-card reveal. Quick rounds. |
| **Village Adventure** (version 2) | Walk around ten cosy maps, find **Elder Hoot** the owl and out-guess him to open the next map. |

![The lobby: Classic Show and Village Adventure](docs/images/lobby.jpg)

> **Developers:** see [DEVELOPING.md](DEVELOPING.md) to run from source and build the installers, and
> [ARCHITECTURE.md](ARCHITECTURE.md) for how the page talks to the backend.

---

## Play it: install in five steps

You don't need to install Python, Node.js or anything else. The only thing you bring is your own
**OpenAI API key** ([where do I get one?](https://platform.openai.com/api-keys)).

### 1. Download

Open the **[Releases page](../../releases/latest)** (on GitHub: the **Releases** link on the right of the repository page).
Under **Assets**, click the file for your computer:

| Your computer | Download |
|---|---|
| Windows 10 or 11 (64-bit) | `Twenny-<version>-Windows-Setup.exe` |
| macOS 11 or newer, Apple silicon (M1–M4) | `Twenny-<version>-macOS-arm64.dmg` |
| macOS 11 or newer, Intel | `Twenny-<version>-macOS-x86_64.dmg` |
| Linux 64-bit (Ubuntu 22.04+, Debian 12+, Fedora…) | `Twenny-<version>-x86_64.AppImage` |

### 2. Install

#### Windows

1. Double-click the downloaded `Twenny-<version>-Windows-Setup.exe`.
   - Your browser may warn that the file "isn't commonly downloaded". In Edge click **⋯ → Keep → Keep anyway**;
     in Chrome click **Keep**.
   - The installer is not code-signed, so Windows may show a blue box **"Windows protected your PC"**:
     click **More info**, then **Run anyway**.
2. Follow the screens. No administrator password is needed.
   - Tick **Create a desktop shortcut** if you want one.
   - Click **Install**, leave **Start Twenny now** ticked, and click **Finish**.

The game is installed in `%LOCALAPPDATA%\Programs\Twenny`. Windows Firewall shouldn't ask anything, because the game
only listens on your own computer (`127.0.0.1`).

#### macOS

1. Double-click the downloaded `.dmg`. A window opens with **Twenny** and an **Applications** folder.
2. Drag **Twenny** onto **Applications**, then eject the "Twenny" disk in the Finder sidebar (⏏).
3. The app is not signed by Apple, so the **first time** you open it:
   1. In Applications, **right-click (or Control-click) Twenny → Open**, then click **Open** again.
   2. If macOS only offers *Move to Bin* / *Done*: click **Done**, open **System Settings → Privacy & Security**,
      scroll down to *"Twenny was blocked…"*, click **Open Anyway**, enter your Mac password if asked, then **Open**.
   3. If it says Twenny *"is damaged and can't be opened"*, open **Terminal**, run the line below, then try again:

      ```bash
      xattr -dr com.apple.quarantine /Applications/Twenny.app
      ```

You only do this once. After that, open Twenny from Launchpad, Spotlight or Applications like any app.

#### Linux

Make the AppImage executable and run it:

```bash
chmod +x Twenny-*-x86_64.AppImage
./Twenny-*-x86_64.AppImage
```

(Or right-click → Properties → Permissions → *Allow executing file as program*, then double-click.) On Ubuntu 22.04+, if it
says FUSE is missing: `sudo apt install libfuse2` (22.04) or `sudo apt install libfuse2t64` (24.04).

### 3. Open the game

Start **Twenny** from the Start menu or desktop icon (Windows), Launchpad/Applications (macOS) or by double-clicking the
AppImage (Linux).

- A small **Twenny** window appears, showing the game's address (for example `http://127.0.0.1:8401`) with
  **Open the game** and **Quit** buttons.
- Your web browser opens the game. If it doesn't, click **Open the game**.

**Keep that small window open while you play. Closing it (or clicking Quit) stops the game.** Your accounts and
scores are kept for next time.

### 4. First time only: your key

![The first-run pop-up](docs/images/first-run-popup.jpg)

1. Paste your OpenAI key (it starts with `sk-`).
2. Press **Test key**. **Save and play** unlocks when the key works.
3. *Optional:* add an email address and an **app password** if you want **Forgot password** to work. This is not your
   normal email password: for Gmail go to Google Account → Security → 2-Step Verification → App passwords.
   Press **Test email** to check it. Otherwise press **Skip email**.

### 5. Create an account and play

Register with a username, email and password. You get a permanent in-game ID like `TQ-7KX2PM`. Then pick
**Classic Show** or **Village Adventure** in the lobby.

---

## How to play

**The rules**

- The host thinks of one secret thing and tells you its category.
- Each turn you either **ask** a yes/no question ("Is it alive?") or **guess** the answer ("Is it an umbrella?").
- Every question **and** every guess uses one of your **20 turns**.
- After 10 turns you may take **one hint**. It also costs a turn.
- Guess right and you win. Run out of turns and the host reveals the answer: **Game Over**.

**Score:** a win scores `100 + 5 × (turns left)`, minus 20 if you used the hint. A loss scores 0.
The leaderboard has daily, weekly and all-time boards.

**Village Adventure:** each map has its own Elder Hoot game. Beat map 1 to unlock map 2, and so on up to map 10,
**Starfall Summit**, which ends with a celebration. You can replay any map you have unlocked.

![Talking to Elder Hoot](docs/images/village-talk.jpg)

**Controls (Village Adventure)**

| Key | Does |
|---|---|
| Arrow keys or **W A S D** | Walk |
| **X** | Talk to Elder Hoot (stand next to him) |
| **Enter** | Send your question or guess |
| **Z** or **Esc** | Leave the conversation (click outside the text box first for Z) |
| **F** | Full screen |

On a touch screen, an on-screen pad and an **X** button appear under the map.
The 🔊 button in the top bar turns sound effects on or off.

---

## What it costs

The game uses **your own OpenAI key**, so OpenAI charges **your** account for each game.
A full 20-move game costs on average **about $0.0007 (less than a tenth of a cent)**: measured over 20 test
games with the default model **gpt-6-luna** at $0.10 / $0.50 per million input / output tokens
(see [submission/cost_report.md](submission/cost_report.md)). That's about **$0.07 for 100 games**.
You can pick a different model under **Advanced** in the pop-up; other models cost more or less.

Your key never leaves your computer except to go to OpenAI. The page only ever shows it masked (`••••••••abcd`).

---

## Where your data lives

Everything (your settings, the key, accounts, games and scores) is kept in one folder on your computer:

| System | Folder |
|---|---|
| Windows | `%APPDATA%\Twenny` (paste it into the Explorer address bar) |
| macOS | `~/Library/Application Support/Twenny` |
| Linux | `~/.config/twenny` |

Inside: `settings.json` (your key and email settings, readable only by you), `twenny.db` (accounts and scores),
`twenny-games.db` (saved games) and `twenny.log` (for troubleshooting; it never contains your key).
Updating the game keeps this folder.

**Start over from scratch:** quit Twenny and delete that folder. This removes the saved key, accounts and scores on
this computer.

**Change your key or email later:** in the game, open **Settings → OpenAI key & email → Change key or email**.

---

## Uninstall

| System | How |
|---|---|
| Windows | Settings → Apps → **Twenny** → Uninstall (or *Uninstall Twenny* in the Start menu). It asks **"Also remove my data?"**. The default is **No**, which keeps your accounts and key. |
| macOS | Drag **Twenny** from Applications to the Bin. To remove your data too, delete `~/Library/Application Support/Twenny`. |
| Linux | Delete the AppImage. To remove your data too: `rm -rf ~/.config/twenny`. |

---

## Troubleshooting

| Problem | What to do |
|---|---|
| **The page does not open** | Look for the small Twenny window: its **Open the game** button reopens the browser at the right address (for example `http://127.0.0.1:8401`). If there is no window, start Twenny again. If it still fails, the window shows the path to `twenny.log`. |
| **"Key rejected"** / the key pop-up comes back | OpenAI refused the key: it was mistyped, revoked, or the account has no credit. Check [your API keys](https://platform.openai.com/api-keys) and [billing](https://platform.openai.com/settings/organization/billing), then paste the key again and press **Test key**. |
| **Port in use** | Nothing to do: Twenny uses port 8401 and picks another free port automatically if 8401 is busy. Use the address shown in the small window. |
| **I want to change my key** | **Settings → Change key or email**. |
| **Forgot my password** | Use **Forgot password?** on the login page. This only works if you added an email in the pop-up. Otherwise add one in Settings first (while logged in), or ask someone with access to the computer. |
| **Windows: "Windows protected your PC"** | Click **More info**, then **Run anyway** (the installer isn't code-signed). |
| **macOS: "cannot be opened" / "damaged"** | See step 2 above (right-click → Open, or System Settings → Privacy & Security → Open Anyway). |
| **Linux: nothing happens** | Run the AppImage from a terminal to see the message. Install `libfuse2` if it mentions FUSE. |
| **The host is slow** | Each answer is one call to OpenAI, usually 1–2 seconds. A slow internet connection makes it slower. |

---

<sub>Twenny is a student project. Elder Hoot, the maps and all artwork are original and drawn in code.</sub>
