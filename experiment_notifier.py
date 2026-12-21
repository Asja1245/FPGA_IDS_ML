import subprocess


def notify_experiment(name, success=True, details=""):
    if success:
        title = f"{name} completed!"
        message = details or "Experiment finished and results were saved."
        sound = "Asterisk"
    else:
        title = f"{name} FAILED!"
        message = details or "Experiment stopped due to an error."
        sound = "Exclamation"

    ps_script = f"""
[System.Media.SystemSounds]::{sound}.Play()
Add-Type -AssemblyName PresentationFramework
[System.Windows.MessageBox]::Show(
    "{message}",
    "{title}",
    "OK",
    "Information"
)
"""

    try:
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_script],
            check=True,
            timeout=3600,
        )
    except Exception as error:
        print(f"Notification failed: {error}", flush=True)
