# FolderCreator
Folder Creator Pro is a beautifully designed Windows application that automatically creates folders from an Excel or CSV file. It features a modern acrylic (blur-glass) borderless UI, inspired by Windows 11 design aesthetics — smooth animations, rounded cards, frosted panels, and custom controls.  This tool is ideal for businesses, merchandisers, warehouse managers, designers, and anyone who works with Excel-based folder generation.

✨ Key Features
🎨 Modern Acrylic UI

Full Acrylic Blur effect using Win32 SetWindowCompositionAttribute

Clean borderless window

Custom title bar with minimize & close

Glass panels, rounded cards, modern buttons

📄 Excel / CSV → Folder Automation

Automatically detects header row containing "style"

Safely sanitizes folder names

Creates folders directly inside your chosen output directory

Supports .xlsx, .xls, and .csv

👁 Live Preview

Displays first 50–100 folder names from your Excel file

Optional preview toggle

Beautifully styled sidebar with a hover-less listbox

🧾 Smart File Handling

Auto-detects header

Handles corrupted or missing style column gracefully

Error messages with user-friendly dialogs

📁 Output Manager

Choose your destination folder

One-click “Create Folders”

Success notifications with folder count

🛠️ Tech Stack
Component	Description
Python 3.x	Core logic
Tkinter	Custom UI framework
Win32 API (ctypes)	Acrylic blur & borderless window
Pandas + OpenPyXL	Reading Excel/CSV files
Modern UI Components	Custom buttons, listboxes, panels
🚀 How It Works

Select an Excel or CSV containing a style column

The app detects the header row automatically

A preview of folder names appears

Choose the output folder

Click Create Folders

All unique folder names are created instantly

📦 Build as EXE

You can convert this script into an EXE using:

pyinstaller --noconsole --onefile --windowed folder_creator_modern.py

📸 Screenshots

<img width="1020" height="686" alt="Capture" src="https://github.com/user-attachments/assets/af7d64fd-43c3-4b9f-a803-f4266f6ed546" />


🔒 System Requirements

Windows 10/11

Acrylic blur requires DWM & transparency effects enabled

Python 3.8+ (if running source code)
