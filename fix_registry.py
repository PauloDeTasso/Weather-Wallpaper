"""
Corrige manualmente a entrada de inicialização automática do Windows.

Útil quando o .exe foi movido de pasta e a entrada em
HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run aponta para um
caminho antigo. Uso:

    python fix_registry.py
"""

import os
import sys
import winreg

ROOT = os.path.dirname(os.path.abspath(__file__))

# Layouts aceitos (onefile novo e onedir antigo)
CANDIDATES = [
    os.path.join(ROOT, "dist", "WeatherWallpaper.exe"),
    os.path.join(ROOT, "dist", "WeatherWallpaper", "WeatherWallpaper.exe"),
    os.path.join(ROOT, "WeatherWallpaper.exe"),
]

path = next((p for p in CANDIDATES if os.path.isfile(p)), None)
if not path:
    print("ERRO: WeatherWallpaper.exe não encontrado. Rode o build antes "
          "(pyinstaller WeatherWallpaper.spec).")
    sys.exit(1)

cmd = f'"{path}" --minimized'

key = winreg.OpenKey(
    winreg.HKEY_CURRENT_USER,
    r"Software\Microsoft\Windows\CurrentVersion\Run",
    0,
    winreg.KEY_SET_VALUE,
)
try:
    winreg.SetValueEx(key, "WeatherWallpaper", 0, winreg.REG_SZ, cmd)
finally:
    winreg.CloseKey(key)

print(f"Registro atualizado:\n{cmd}")
