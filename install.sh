#!/bin/bash
# Quest App - Ubuntu Installation Script

echo "=========================================="
echo "Quest App - Obsidian Task Manager"
echo "=========================================="

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python-Version: $PYTHON_VERSION"

# Install dependencies (minimal - no GUI required for basic use)
echo ""
echo "Installing core dependencies..."
pip3 install --quiet --user python-dateutil

# Check if tkinter is available
if python3 -c "import tkinter" 2>/dev/null; then
    echo "✓ Tkinter verfügbar - GUI-Modus aktiviert"
    GUI_AVAILABLE="true"
else
    echo "⚠ Tkinter nicht verfügbar - Terminal-Modus"
    GUI_AVAILABLE="false"
fi

# Create desktop entry (if GUI available)
if [ "$GUI_AVAILABLE" = "true" ]; then
    DESKTOP_ENTRY="[Desktop Entry]
Version=1.0
Type=Application
Name=Quest App
Comment=Obsidian Task Manager
Exec=python3 $(pwd)/quest_app.py
Icon=applications-office
Terminal=false"
    
    echo "$DESKTOP_ENTRY" > ~/.local/share/applications/quest-app.desktop
    chmod +x ~/.local/share/applications/quest-app.desktop
    echo "✓ Desktop-Eintrag erstellt"
fi

echo ""
echo "=========================================="
echo "Installation abgeschlossen!"
echo "=========================================="
echo ""
echo "Verwendung:"
echo "  # Mit GUI (falls verfügbar):"
echo "  python3 quest_app.py /pfad/zu/obsidian/vault"
echo ""
echo "  # Terminal-Modus:"
echo "  python3 quest_app.py /pfad/zu/obsidian/vault"
echo ""
echo "  # Ohne Vault-Pfad (öffnet Dialog):"
echo "  python3 quest_app.py"
echo ""
echo "Dazu: Diese Datei ausführbar machen:"
echo "  chmod +x quest_app.py"
echo ""