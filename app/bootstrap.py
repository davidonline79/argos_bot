"""Bootstrap de arranque: navegador y confirmación manual de ventana."""

import subprocess

POCKETOPTION_URL = "https://pocketoption.com/es/cabinet/demo-quick-high-low/"


def abrir_navegador_debug():
    """Abre Chromium en modo remote debugging apuntando a PocketOption."""
    cmd = [
        "chromium",
        "--remote-debugging-port=9222",
        "--enable-logging",
        "--v=1",
        POCKETOPTION_URL,
    ]

    print("🚀 Abriendo navegador de trading...")
    print("   Comando: chromium --remote-debugging-port=9222 --enable-logging --v=1")
    print(f"   URL: {POCKETOPTION_URL}")

    try:
        subprocess.Popen(cmd)
    except Exception as exc:
        print(f"⚠️ No se pudo abrir Chromium automáticamente: {exc}")
        print("   Ábrelo manualmente con el comando indicado y luego continúa.")


def esperar_confirmacion_ventana():
    """Pausa el arranque hasta que el usuario confirme la colocación de la ventana."""
    print("\n⏸️ Coloca la ventana del navegador en su posición de trabajo.")
    input("👉 Cuando esté todo OK, presiona ENTER para iniciar el bot...")
