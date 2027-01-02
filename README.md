# Tablet Deck

**English** | [Türkçe](README.tr.md)

Turn a spare tablet into a touch control panel for your Windows PC. A small app runs on the computer; on the tablet you only need a web browser.

![Home screen](screenshots/home.png)

**▶ Video tour:** setup and all features in 6 minutes (in Turkish).

[![Watch the video tour on YouTube](screenshots/video.png)](https://youtu.be/RoGUBXAVtbE)

## Download

**[Download TabletDeck-EN.exe](https://github.com/dandiqprens-c/tablet-deck/releases/latest/download/TabletDeck-EN.exe)** and double-click it. No Python needed.

The app is not code-signed, so Windows may show a "Windows protected your PC" warning. If you trust the file, click **More info**, then **Run anyway**.

To check that your download is the original, run this in PowerShell from the download folder and compare the result:

```
Get-FileHash .\TabletDeck-EN.exe -Algorithm SHA256
```

SHA-256 for v1.2.1: `b91f2b10720d4172e512cb96019f66ee2569144e52a7fcc74cd24495be00b07b`

Prefer not to run an unsigned `.exe`? Read the code and [run it from source](#getting-started).

Found a problem? Open an [issue](https://github.com/dandiqprens-c/tablet-deck/issues), and do not share screenshots that show your PIN, QR code or IP address.

## Features

- **Shortcut buttons:** launch apps and websites, send key combinations, type text, run multi-step actions
- **Sound:** master volume, output device switching, per-app volume, microphone on/off
- **Screens (from v1.2.0):** list connected displays and switch like Windows' Win+P menu: PC screen only, duplicate, extend, second screen only
- **Disconnected warning (from v1.2.1):** if the PC goes to sleep or drops off the network, a banner shows the last update time and the buttons are disabled until it is back
- **Mouse and keyboard:** use the tablet as a touchpad and type on your PC
- **File transfer:** tablet to PC and PC to tablet
- **System monitor:** CPU, GPU, RAM, disks, network
- **Quick actions:** boss key, shutdown timer, dark mode, screen off, screenshot, free RAM
- **Extras:** weather, Steam games, open windows, Logitech G HUB battery levels, HP OMEN performance and fan modes

| Mouse | System |
|---|---|
| ![Mouse](screenshots/mouse.png) | ![System](screenshots/system.png) |

| Buttons | Files |
|---|---|
| ![Buttons](screenshots/buttons.png) | ![Files](screenshots/files.png) |

| Screens | Disconnected warning |
|---|---|
| ![Screens](screenshots/screen.png) | ![Disconnected warning](screenshots/disconnected.png) |

## Requirements

- A Windows PC (Python 3 is needed only if you run from source, not for the `.exe`)
- A tablet or phone with a web browser, on the same home network

## Getting started

```
py -m pip install -r requirements.txt
py deck_modern.pyw
```

Prefer a single `.exe`? Double-click `build.bat`; the result is in the `dist` folder.

Scan the QR code shown by the app with your tablet, or type the address into its browser. If Windows Firewall asks, allow access on **private networks** only.

The root folder holds the English app. A Turkish edition is in [`tr/`](tr).

## Settings

- Add and edit buttons in the desktop app.
- To set the weather city, put a `city.txt` file with the city name next to the app (default: London).

## Optional features

- **Show or hide menu items (from v1.1.0):** tap **Edit** in the left menu and untick what you do not need, such as OMEN, Steam or Fan MAX. The choice is remembered in the tablet's browser.
- **Free RAM:** needs [Microsoft PC Manager](https://pcmanager.microsoft.com/) (free) on the PC. The button opens PC Manager and presses its **Boost** button; Tablet Deck does not clean memory itself. Without PC Manager, hide the button with **Edit**.
- **CPU temperature:** shown while [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases) is running with its web server on (Options → Remote Web Server → Run, port 8085). If no temperature appears, run it as administrator. Without it, everything else still works.
- **Graphics card usage and temperature:** NVIDIA cards only.
- **Logitech G HUB battery levels:** works while G HUB is running; the area is hidden if G HUB is closed or not installed. Battery levels of other brands are not shown.
- **HP OMEN modes:** works only with OMEN Gaming Hub. On other PCs the OMEN menu and the "Fan MAX" button do nothing useful; you can hide them with **Edit**.
- **Alternative:** add an **Open program** button to launch apps such as ASUS Armoury Crate, Lenovo Vantage or MSI Center. It only opens the app and does not change modes.

## Security

Tablet Deck gives remote control of your PC, including mouse, keyboard, file transfer and shutdown.

- Use it **only on a home network you trust**.
- Access is protected by a PIN and repeated wrong attempts are blocked, but traffic is **not encrypted** (HTTP).
- Do not forward the port on your router or expose it to the internet.
- Do not share your PIN or QR code.

## Known limitations

- G HUB battery levels are read from a local connection that Logitech does not document, so a G HUB update may break it.
- The OMEN feature works only on PCs with HP OMEN Gaming Hub.

## License

[MIT](LICENSE)
