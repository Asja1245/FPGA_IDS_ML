import subprocess
import threading
import time


class ExperimentTimer:
    def __init__(self, name):
        self.name = name
        self.start_time = time.time()
        self.process = None

    def start(self):
        ps_script = f"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$form = New-Object System.Windows.Forms.Form
$form.Text = '{self.name} - Training Timer'
$form.Size = New-Object System.Drawing.Size(380,140)
$form.StartPosition = 'CenterScreen'
$form.TopMost = $true

$label = New-Object System.Windows.Forms.Label
$label.Location = New-Object System.Drawing.Point(20,20)
$label.Size = New-Object System.Drawing.Size(320,50)
$label.Font = New-Object System.Drawing.Font('Arial',18)
$label.TextAlign = 'MiddleCenter'
$form.Controls.Add($label)

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 1000

$timer.Add_Tick({{
    $elapsed = [int]((Get-Date) - $start).TotalSeconds
    $hours = [math]::Floor($elapsed / 3600)
    $minutes = [math]::Floor(($elapsed % 3600) / 60)
    $seconds = $elapsed % 60
    $label.Text = ('Elapsed: {{0:00}}:{{1:00}}:{{2:00}}' -f $hours,$minutes,$seconds)
}})

$start = Get-Date
$timer.Start()
[System.Windows.Forms.Application]::Run($form)
"""

        self.process = subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-Command", ps_script]
        )

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=5)

    def elapsed(self):
        return time.time() - self.start_time
