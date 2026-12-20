"""Build and sign a portable Windows distribution outside the checkout."""
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from PIL import Image, ImageDraw

from desktop.updates import TAG, message, verify


def signing_key(path):
    if path.exists():
        return serialization.load_pem_private_key(path.read_bytes(), getpass.getpass("Signing password: ").encode())
    print(f"Creating a new release key at {path}. Back it up privately.")
    password = getpass.getpass("New signing password (12+ characters): ")
    if len(password) < 12 or password != getpass.getpass("Repeat password: "):
        raise SystemExit("Passwords did not match or were too short.")
    key = Ed25519PrivateKey.generate()
    with path.open("xb") as stream:
        stream.write(key.private_bytes(serialization.Encoding.PEM,
                                       serialization.PrivateFormat.PKCS8,
                                       serialization.BestAvailableEncryption(password.encode())))
    return key


def make_icon(path):
    icon = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((7, 7, 249, 249), radius=52, fill="#19262c", outline="#e9be60", width=10)
    draw.polygon([(49, 61), (207, 61), (195, 91), (145, 91), (145, 166),
                  (111, 178), (111, 91), (61, 91)], fill="#f8d36a")
    draw.line([(55, 188), (94, 202), (163, 179), (201, 188)], width=13, fill="#6fd6c0", joint="curve")
    icon.save(path, format="ICO")


def bundle(root, work, output, tag, public):
    icon = work / "TEO.ico"
    make_icon(icon)
    config = work / "desktop.json"
    config.write_text(json.dumps(dict(version=tag, public=public)), encoding="utf-8")
    cmd = [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "--onefile",
           "--windowed", "--noupx", "--name", "TEO", "--icon", str(icon),
           "--paths", str(root), "--distpath", str(output), "--specpath", str(work),
           "--workpath", str(work / "build"), "--hidden-import", "pystray._win32"]
    for file in (icon, config):
        cmd.extend(["--add-data", f"{file}{os.pathsep}."])
    for file in (root / "teo" / "resources").glob("*.json"):
        if file.name != "daily_rotation.json":
            cmd.extend(["--add-data", f"{file}{os.pathsep}teo/resources"])
    for name in ("templates", "static"):
        cmd.extend(["--add-data", f"{root / 'teo' / name}{os.pathsep}teo/{name}"])
    subprocess.run([*cmd, str(root / "desktop" / "launcher.py")], check=True, cwd=root)


def main():
    if sys.platform != "win32" or sys.version_info < (3, 11):
        raise SystemExit("Use Windows with Python 3.11 or newer.")
    root = Path(__file__).resolve().parents[1]
    tag = sys.argv[1] if len(sys.argv) == 2 else "v0.1.0-alpha.1"
    if not TAG.fullmatch(tag):
        raise SystemExit("Use a tag such as v0.1.0-alpha or v0.1.1")
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root, check=True)
    subprocess.run([sys.executable, "-m", "unittest", "desktop.test_desktop"], cwd=root, check=True)
    home = Path(os.environ["USERPROFILE"]) / "TEO-Build"
    home.mkdir(parents=True, exist_ok=True)
    key = signing_key(home / "release-key.pem")
    public = key.public_key().public_bytes_raw().hex()
    output = home / "releases" / tag
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        bundle(root, Path(tmp), output, tag, public)
    exe = output / "TEO.exe"
    subprocess.run([str(exe), "--smoke-test"], check=True, timeout=90)
    (output / "TEO.sig").write_bytes(key.sign(message(tag, exe)))
    verify(output, tag, public)
    print(f"Verified files for {tag}: {output}")
    os.startfile(output)


if __name__ == "__main__":
    main()
