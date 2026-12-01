# Rob Run Movement Optimiser

A Windows desktop practice tool with strafe and bunny-hop practice sessions, movement-practice sliders, sprint-key reference settings, local profiles, and a live keyboard input monitor.

## Get the standalone Windows EXE without installing Python on your PC

This project includes a GitHub Actions workflow that builds the Windows EXE on a hosted Windows machine. Python is used only on that build machine; it is not required on your PC to run the finished EXE.

1. Create a GitHub account if you do not already have one.
2. Create a new repository and upload the contents of this project ZIP (including the hidden `.github` folder).
3. Open the repository's **Actions** tab and select **Build Windows EXE**.
4. Select **Run workflow** and wait for the run to finish.
5. Open the completed run and download the `RobRunMovementOptimiser-Windows` artifact.
6. Extract the downloaded artifact ZIP and double-click `RobRunMovementOptimiser.exe`.

The EXE is built with PyInstaller in `--onefile` mode. Windows may show its normal SmartScreen warning for an unsigned app; only run builds from a repository you control and trust.

## Local build (optional)

If you do have Python installed on a Windows build machine, run `build.bat`.

## Important limitation

This is a training dashboard and keyboard-input monitor. It does not inject inputs, change Roblox/Rob Run game memory, bypass anti-cheat, or automatically alter in-game movement. The sliders are saved practice preferences, not game sensitivity controls. Global key monitoring may be blocked by some games or Windows security settings.
