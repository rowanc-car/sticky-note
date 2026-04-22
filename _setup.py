"""One-time setup: generate icon + create pinnable shortcut. Run once, then delete."""
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
ICON = HERE / "sticky.ico"
SCRIPT = HERE / "sticky.pyw"
SHORTCUT = Path.home() / "Desktop" / "Sticky Note.lnk"
PYTHONW = Path.home() / "AppData/Local/Programs/Python/Python312/pythonw.exe"


def write_icon():
    """Write a 32x32 yellow sticky-note .ico using only stdlib."""
    size = 32
    # Colors: yellow body, darker yellow header, subtle shadow edge
    yellow = (0x8D, 0xF5, 0xFF, 0xFF)  # BGRA: #FFF58D
    darker = (0x7C, 0xE3, 0xF9, 0xFF)  # BGRA: #F9E37C
    shadow = (0x50, 0x90, 0xA8, 0x80)  # soft edge

    pixels = []
    for row in range(size):
        for col in range(size):
            # bottom-up: BMP rows are reversed
            y = size - 1 - row
            x = col
            if x == 0 or y == 0 or x == size - 1 or y == size - 1:
                pixels.append(shadow)
            elif y >= size - 6:
                pixels.append(darker)
            else:
                pixels.append(yellow)

    pixel_bytes = b"".join(struct.pack("BBBB", *p) for p in pixels)
    and_mask = b"\x00" * (size * size // 8)

    bmp_header = struct.pack(
        "<IiiHHIIiiII",
        40,          # header size
        size,        # width
        size * 2,    # height doubled (xor + and mask)
        1,           # planes
        32,          # bits per pixel
        0,           # compression
        0,           # image size
        0, 0, 0, 0,  # ppm + color tables
    )

    body = bmp_header + pixel_bytes + and_mask
    ico_dir = struct.pack("<HHH", 0, 1, 1)
    ico_entry = struct.pack(
        "<BBBBHHII",
        size, size, 0, 0, 1, 32, len(body), 22,
    )

    ICON.write_bytes(ico_dir + ico_entry + body)
    print(f"icon written: {ICON}")


def make_shortcut():
    """Create a Windows .lnk on the Desktop via PowerShell."""
    ps = f'''
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("{SHORTCUT}")
$s.TargetPath = "{PYTHONW}"
$s.Arguments = '"{SCRIPT}"'
$s.WorkingDirectory = "{HERE}"
$s.IconLocation = "{ICON}"
$s.Description = "Sticky Note"
$s.Save()
'''
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    print(f"shortcut written: {SHORTCUT}")


if __name__ == "__main__":
    write_icon()
    make_shortcut()
    print("done.")
