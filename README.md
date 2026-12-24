SendToFrameo

A lightweight Windows utility that lets you right-click photos, camera RAW files (.NEF, .CR2, .ARW, .DNG, etc.), or entire folders in File Explorer and send them directly to a Frameo digital photo frame over Wi-Fi—with automatic resizing, EXIF rotation fixes, and native Windows toast notifications.
Powered under the hood by unframeo.

Features

• Two-Click Sending from File Explorer: Integrates directly into Windows' Send to menu (Shift + Right-Click -> Send to -> Frameo).
• Built-In First-Run Pairing: Automatically prompts for your frame's 10-digit Add friend code on first launch—no command line required.
• Camera RAW & Multi-Format Support: Converts .NEF, .NRW, .CR2, .CR3, .ARW, .DNG, .ORF, .RW2, .RAF, .PEF, .SRW, .PNG, .WEBP, .BMP, and .TIFF files to .JPG on the fly in a temporary directory without touching your original files.
• Smart Auto-Resizing & Rotation: Downscales images to 1920px on the longest edge (JPEG quality 88) to save frame storage and speed up transfers, while fixing EXIF orientation tags so portrait photos display upright.
• Silent Background Execution: Runs with no console window and displays a non-intrusive bottom-right toast notification on completion or error.
• Local LAN Transfers: Discovers frames on the same network via mDNS for fast local transfers, with automatic fallback to Frameo's encrypted relay when away from home.

Quick Start (Standalone Windows Release)

No Python installation is required if you use the compiled .exe release.

1. Download & Extract

Download the release archive and extract it to a permanent folder where Windows allows writing configuration files (for example, C:\Tools\SendToFrameo\ or Documents\SendToFrameo\).
Your folder should contain:
• SendToFrameo.exe
• unframeo.exe
• install_sendto.bat
(Optional: If you want recipients to send photos to your frame without pairing their own, include your pre-paired frameo_config.json in the folder.)

2. Install the Right-Click Shortcut

Double-click install_sendto.bat. This creates a Frameo shortcut inside your Windows SendTo folder (%APPDATA%\Microsoft\Windows\SendTo\).

3. Pair & Send Photos

1. Select one or more photos, RAW files, or a folder in Windows File Explorer.
2. Hold Shift + Right-Click (on Windows 11) and select Send to -> Frameo.
3. On your first run, a pairing window will appear—tap Add friend on your Frameo frame, enter the 10-digit code, and click Pair Frame.
4. Your photos will resize, convert, and upload silently in the background, followed by a confirmation notification in the bottom-right corner.

Limitations

• Photos & RAW Still Images Only: Video files (.mp4, .mov) are not supported by the underlying unframeo protocol.
• Keep frameo_config.json Safe: Pairing generates a unique private key in frameo_config.json. If deleted, you must generate a new 10-digit friend code on the frame and pair again.

Building from Source


Prerequisites

• Windows 10 / 11 (64-bit)
• Python 3.12+ (64-bit) (64-bit Python is required for rawpy prebuilt wheels)
• unframeo.exe placed in the project root (from borje/unframeo releases or built via go install github.com)

Install Dependencies

powershell
python -m pip install rawpy Pillow pyinstaller
Use code with caution.

Run Directly via Python

powershell
pythonw.exe send_to_frame.pyw "C:\path\to\photo.jpg"
Use code with caution.

Compile Standalone .exe

powershell
python -m PyInstaller --onefile --noconsole --collect-all rawpy --name "SendToFrameo" send_to_frame.pyw
Copy-Item ".\dist\SendToFrameo.exe" -Destination ".\SendToFrameo.exe" -Force
Use code with caution.

Configuration Options

You can customize image sizing and timeouts at the top of send_to_frame.pyw before compiling:

Variable	Default	Description
MAX_LONG_EDGE
	1920	Maximum pixel dimension on the longest side
JPEG_QUALITY
	88	Output JPEG compression quality (1–95)
BATCH_LIMIT
	50	Maximum images processed per temporary batch
IDLE_AFTER_SEND_SEC
	3.5	Seconds to wait after frame acknowledgment before closing
INACTIVITY_TIMEOUT_SEC
	10.0	Maximum idle seconds before terminating a stalled transfer


Acknowledgments

• borje/unframeo for reverse-engineering and implementing the Frameo / SecureDeviceGrid client protocol.
