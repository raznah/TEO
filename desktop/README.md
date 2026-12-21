# TEO desktop for Windows

Build from a Windows checkout with Python 3.13 in the existing project virtual environment. The current release is [v0.1.0-alpha.2](https://github.com/raznah/TEO/releases/tag/v0.1.0-alpha.2). The build script still defaults to an earlier tag. Always pass a new version explicitly. Check [existing releases](https://github.com/raznah/TEO/releases) before using this example from the repository root in PowerShell.

```powershell
$version = 'v0.1.0-alpha.3'  # Example only. Choose an unused higher tag.
.\Build-TEO.ps1 -Version $version
```

The first build creates an isolated build environment and requests a password for the new Ed25519 signing key. Keep a secure backup of both the password and `%USERPROFILE%\TEO-Build\release-key.pem` outside the repository. Never share them or include them in a release. A new key will not be trusted by existing installations. On a replacement PC restore the original key before building.

The script tests the application, builds with PyInstaller, checks the packaged dashboard, guide and JavaScript, and signs the result. Find the verified files in `%USERPROFILE%\TEO-Build\releases\<version>`. Run TEO.exe. Verify the default browser opens, a second launch reopens the same URL, and the tray menu can restart and exit. Closing a tab leaves TEO running. The Wiki, Bootstrap CDN and market need internet access. The updater checks TEO signatures. The build does not provide Windows Authenticode signing. SmartScreen may flag an unfamiliar executable.

## Release procedure

1. Test the build locally. Open Dashboard, Fishing, Wallet and Exchange. Check the version, saved-wallet refresh, manual access selections and spending plan. Every published version needs a unique, increasing tag. Use the same key. Keep the original launcher.
2. When ready to distribute, create a draft at https://github.com/raznah/TEO/releases/new for the tested commit, using exactly the build tag. Attach only TEO.exe and TEO.sig from that build. Mark alpha, beta and rc tags as pre-releases. Publishing is manual and public. Enable GitHub release immutability if available. A push or a tag alone does not publish an update.
3. Launch the older TEO.exe and use Check for updates. Confirm the new version is ready in the tray, restart and verify the version shown beside TEO. Check that the previously published launcher can install the new version. A fresh user needs only the authentic TEO.exe from the first trusted download.

The launcher checks the 100 most recent public releases at startup and every six hours. Stable builds ignore pre-releases. Alpha builds can advance to later pre-releases or stable releases. The updater verifies a signature binding the repository, exact tag, file name and executable digest before staging and before launch. The original executable stays in place. The newest verified higher version runs on restart. GitHub outages leave the current process running. Downloads can take time and use disk space. Old versions are retained.

## Settings and recovery

Settings, the Wiki cache, version directories and desktop.log reside under `%LOCALAPPDATA%\TEO`. Set `automatic_updates` to false in settings.json and restart to disable periodic checks. Manual checks and previously verified downloads still work. If a valid update fails at startup, exit TEO, move its version folder outside versions, disable automatic checks and run the original executable again. Publish a higher fixed version. Local desktop overrides can be stored in daily_rotation.json in the same AppData directory, using the existing UTC snapshot format. Development runs remain unchanged.
