# Astro Dwarf Session — Windows launcher with optional FFmpeg

Copy the entire `launcher` folder into your existing `AstroDwarfSession` project, replacing the previous launcher folder files. Your `myenv`, device configuration, sessions and Python application remain untouched.

Double-click `launcher/Start_Astro_Dwarf_Session.bat`. No Windows administrator rights, no PowerShell activation and no system PATH changes are required.

## Menu

- **1** Run native GUI
- **2** Run in browser (`--no_native`)
- **3** Force reinstall Python dependencies
- **4** Download and install FFmpeg Essentials locally (one-time)
- **5** Check whether FFmpeg is available
- **0** Exit

FFmpeg is optional: it is needed for live RTSP video preview, but not for other functions. Choose **4** once, then **5** to verify, then **1** or **2** to start. On future launches, the installer is skipped.

The installation downloads `ffmpeg-release-essentials.zip` from https://www.gyan.dev/ffmpeg/builds/, checks its SHA-256 against the publisher's checksum URL (`.zip.sha256`), extracts only ffmpeg.exe, ffprobe.exe and ffplay.exe, verifies the executable and places them in `launcher/tools/ffmpeg/`. No changes are made to the machine-wide PATH: the launcher temporarily prepends the local folder to PATH for the spawned application only. The source ZIP is not stored permanently. The download can be ~100 MB.

If the publisher's checksum link is unavailable, the install fails closed; open the official builds page and retry later. If the download fails, the rest of Astro Dwarf Session can still run. Existing user data and Python modules are never overwritten by this FFmpeg operation.

Python dependencies are managed as in the previous launcher, using requirement fingerprints. The UTF-8 repair remains enabled.

**Note:** Source checks were performed but Windows execution with a physical Dwarf must be verified locally.
