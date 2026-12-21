# LumoPet autostart guard.
# Exit 0 = LumoPet is already running (caller should NOT start another).
# Exit 1 = not running (caller should start it).
$procs = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' or Name='python.exe'" -ErrorAction SilentlyContinue
$running = $procs | Where-Object { $_.CommandLine -like '*lumopet.py*' }
if ($running) { exit 0 } else { exit 1 }
