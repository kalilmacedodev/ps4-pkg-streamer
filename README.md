# 🎮 PS4 PKG Streamer

🌐 **Language:** **English** | [Português (BR)](README.pt-BR.md) | [Español](README.es.md)

> Stream `.pkg` files directly from your PC to your **PlayStation 4** over the local network (HTTP Range Streaming) — **no USB drive, no external HDD, and no double copying.**

---

## 📸 Interface Preview

![PS4 PKG Streamer - Interface](Foto%20Demo.png)

---

## 🎬 Video Demo

> ▶ **[Click here to watch the Demo Video (`Video Demo.mp4`)](Video%20Demo.mp4)**

*(Tip: on GitHub, you can also download or play it directly by clicking the link above.)*

---

## ✨ What the tool does

* **Optimized HTTP Range Streaming:** Multi-threaded local Python HTTP server with a `4 MB` zero-copy buffer, `TCP_NODELAY`, and full `Range` (`206 Partial Content`) support.
* **LAN Auto-Discovery:** Automatically scans your local network on ports `12801` and `12800` to find any PS4 running *Remote Package Installer* (supports multiple consoles or manual IP entry).
* **Automatic `param.sfo` Parsing:** Extracts the real game title, `Title ID` (`CUSAxxxxx`), version, and package type (**Game**, **Update**, or **DLC**) directly from the `.pkg`.
* **Auto Queue & Reordering:** Double-click games to queue them, reorder with buttons (`⏫`, `↑`, `↓`), drag-and-drop rows, or sort by clicking column headers.
* **Anti-Rest Keep-Alive:** Sends wake/heartbeat pulses every `10s` during active transfers to prevent your PS4 from entering rest mode.
* **Modern Multilingual UI:** Built with `CustomTkinter` (clean dark theme with strategic colors), **12 languages** supported, and soft native UI sound effects (toggleable in `⚙ Settings`).
* **Clean Windows Storage:** Saves preferences and library metadata in `%APPDATA%\PS4PKGStreamer`, keeping your games folder clutter-free.

---

## 🚀 How to use

### Option 1: Standalone Executable (`.exe`)
1. Download the latest release from the **[Releases](https://github.com/kalilmacedodev/ps4-pkg-streamer/releases)** tab.
2. On your PS4, open the **Remote Package Installer** app.
3. Launch **PS4 PKG Streamer** on your PC, choose your language on first run, and click continue.
4. The app will automatically detect your PS4 on the network.
5. Add your `.pkg` files (or place the `.exe` in your games folder), **double-click** to queue them, and click **`▶ Send Games (F9)`**.

### Option 2: Run from Source (Python)
```powershell
git clone https://github.com/kalilmacedodev/ps4-pkg-streamer.git
cd ps4-pkg-streamer
pip install -r requirements.txt
python enviar_pkgs_ps4.py
```

---

## 📋 Requirements

* **Console:** Jailbroken PlayStation 4 (GoldHEN / HEN) with **Remote Package Installer** installed and open on screen.
* **Network:** PC and PS4 on the same local network (Gigabit Ethernet cable recommended for maximum transfer speeds).
* **PC:** Windows 10/11 (Python 3.10+ and `customtkinter>=5.2.0` if running from source).

---

### ⌨️ Quick Shortcuts
| Shortcut | Action |
| :--- | :--- |
| `Double-click` | Add game to Queue / Remove pending item |
| `F9` or `Ctrl + Enter` | Start or stop Queue transfer |
| `Ctrl + Shift + Enter` | Queue all valid games |
| `Ctrl + F` | Focus search bar |
| `F2` | Rename selected game |
| `F5` / `Ctrl + R` | Refresh PKGs in folder |
| `Ctrl + O` / `Ctrl + D` | Add PKG file / games folder |
| `Alt + ↑ / ↓` | Move item in queue |
| `Del` | Remove selected item |
| `F1` | Open shortcuts help |

---

## 🛠️ How it was built

**PS4 PKG Streamer** was built in **Python** with a focus on performance, zero friction, and user experience:
* **Custom Streaming Engine:** `ThreadingTCPServer` + `BaseHTTPRequestHandler` written purely with the Python standard library, mapping short URLs (`/pkg_0.pkg`) to work around space/accent bugs in *Remote Package Installer*.
* **Binary PKG Parser:** Direct reading of the `\x7fCNT` header and embedded `param.sfo` (`\x00PSF`) within the first 2 MB of each file.
* **UI & Audio:** Interface built with [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) and in-memory synthesized WAV sound effects via `winsound` + `wave` (no external `.wav` files required).

---

## 👨‍💻 About the Creator

Developed by **Kalil Macedo** ([@kalilmacedodev](https://github.com/kalilmacedodev)).

If this project helped you, please leave a ⭐ on the repository!

---

## 📄 License

Distributed under the **MIT** License. See [LICENSE](LICENSE) for more details.
