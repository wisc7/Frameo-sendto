@echo off
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut(\"$env:APPDATA\Microsoft\Windows\SendTo\Frameo.lnk\"); $s.TargetPath = '%~dp0SendToFrameo.exe'; $s.WorkingDirectory = '%~dp0'; $s.IconLocation = 'imageres.dll,67'; $s.Save()"
echo Installed! Select photos, hold Shift + Right-Click -> Send to -> Frameo.
pause
