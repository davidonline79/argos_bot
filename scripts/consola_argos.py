#!/usr/bin/env python3
"""Consola ligera de control para Argos."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCHER_SCRIPT = os.path.join(ROOT_DIR, "arrancar_argos.sh")
BOT_LOG_FILE = os.path.join(ROOT_DIR, "logs", "bot_from_console.out")
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from utils.control_bridge import read_state, send_command
from app.bootstrap import obtener_navegador_debug_activo
from core.estrategias import estrategias_disponibles


class ArgosControlConsole:
    POLL_MS = 333
    STALE_STATE_SEC = 20

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Argos Control")
        self.root.geometry("680x560")
        self.root.minsize(640, 520)

        self.vars = {
            "bot": tk.StringVar(value="Esperando bot..."),
            "browser": tk.StringVar(value="Desconocido"),
            "tiempo": tk.StringVar(value="-"),
            "saldo": tk.StringVar(value="-"),
            "saldo_inicial": tk.StringVar(value="-"),
            "pl": tk.StringVar(value="-"),
            "vuelta": tk.StringVar(value="-"),
            "estrategia": tk.StringVar(value="-"),
            "activo": tk.StringVar(value="-"),
            "mercado": tk.StringVar(value="-"),
            "stake": tk.StringVar(value="-"),
            "escenarios": tk.StringVar(value="-"),
            "estado": tk.StringVar(value="-"),
            "resumen": tk.StringVar(value="-"),
            "historial": tk.StringVar(value="-"),
            "riesgo": tk.StringVar(value="-"),
            "evento": tk.StringVar(value="-"),
        }
        self._last_state: dict = {}
        self._bot_proc: subprocess.Popen | None = None
        self.estrategias = estrategias_disponibles()
        self.strategy_var = tk.StringVar(value=(self.estrategias[0] if self.estrategias else "inercia"))

        self._build_ui()
        self._refresh_state()

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        header = ttk.Frame(self.root, padding=12)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text="ARGOS CONTROL", font=("TkDefaultFont", 13, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(header, textvariable=self.vars["bot"], foreground="#0b6").grid(
            row=1, column=0, sticky="w", pady=(4, 0)
        )
        ttk.Label(header, textvariable=self.vars["browser"]).grid(
            row=2, column=0, sticky="w", pady=(4, 0)
        )

        body = ttk.Frame(self.root, padding=(12, 0, 12, 12))
        body.grid(row=1, column=0, sticky="nsew")
        for col in range(2):
            body.columnconfigure(col, weight=1)
        body.rowconfigure(2, weight=1)

        self._add_card(
            body,
            0,
            0,
            "Sesion",
            [
                ("Tiempo", "tiempo"),
                ("Saldo", "saldo"),
                ("Saldo inicial", "saldo_inicial"),
                ("P/L", "pl"),
                ("Vuelta", "vuelta"),
                ("Estrategia", "estrategia"),
                ("Activo", "activo"),
            ],
        )
        self._add_card(
            body,
            0,
            1,
            "Mercado",
            [
                ("Fase", "mercado"),
                ("Stake", "stake"),
                ("Escenarios", "escenarios"),
                ("Riesgo", "riesgo"),
                ("Estado", "estado"),
                ("Evento", "evento"),
            ],
        )

        detalle = ttk.LabelFrame(body, text="Resumen del centro de mando", padding=10)
        detalle.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        detalle.columnconfigure(0, weight=1)
        ttk.Label(detalle, textvariable=self.vars["resumen"], justify="left", wraplength=620).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(detalle, textvariable=self.vars["historial"], justify="left", wraplength=620).grid(
            row=1, column=0, sticky="w", pady=(8, 0)
        )

        acciones = ttk.LabelFrame(body, text="Control", padding=10)
        acciones.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        for col in range(3):
            acciones.columnconfigure(col, weight=1)

        ttk.Label(acciones, text="Estrategia al arrancar").grid(row=0, column=0, sticky="w")
        combo = ttk.Combobox(
            acciones,
            textvariable=self.strategy_var,
            values=self.estrategias,
            state="readonly",
        )
        combo.grid(row=0, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=(0, 8))

        self.btn_start = ttk.Button(acciones, text="Activar bot", command=self._start_bot)
        self.btn_start.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        self.btn_stop = ttk.Button(acciones, text="Cerrar bot", command=lambda: self._send_simple("stop"))
        self.btn_stop.grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(acciones, text="Activar navegador", command=self._start_browser).grid(
            row=1, column=2, sticky="ew", padx=(8, 0)
        )
 
        self.btn_pause = ttk.Button(acciones, text="Pausar", command=lambda: self._send_simple("pause"))
        self.btn_pause.grid(row=2, column=0, sticky="ew", padx=(0, 8), pady=(8, 0))
        self.btn_resume = ttk.Button(acciones, text="Reanudar", command=lambda: self._send_simple("resume"))
        self.btn_resume.grid(row=2, column=1, sticky="ew", padx=8, pady=(8, 0))
        ttk.Button(acciones, text="Cerrar navegador", command=self._stop_browser).grid(
            row=2, column=2, sticky="ew", padx=(8, 0), pady=(8, 0)
        )

        ttk.Button(acciones, text="Cambiar par", command=self._change_pair).grid(
            row=3, column=0, columnspan=3, sticky="ew", pady=(8, 0)
        )

        ttk.Button(acciones, text="Configuracion", command=self._open_config_dialog).grid(
            row=4, column=0, columnspan=3, sticky="ew", pady=(8, 0)
        )

    def _add_card(self, parent, row, column, title, rows):
        frame = ttk.LabelFrame(parent, text=title, padding=10)
        frame.grid(row=row, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0), pady=(0, 0))
        frame.columnconfigure(1, weight=1)
        for idx, (label, key) in enumerate(rows):
            ttk.Label(frame, text=f"{label}:").grid(row=idx, column=0, sticky="w", pady=2)
            ttk.Label(frame, textvariable=self.vars[key], justify="left", wraplength=250).grid(
                row=idx, column=1, sticky="w", padx=(8, 0), pady=2
            )

    def _send_simple(self, command_type):
        self._last_cmd_sent = command_type
        send_command(command_type)
        
        # Feedback inmediato en la UI
        desc = {
            "pause": "Pausa",
            "resume": "Reanudación",
            "stop": "Cierre",
            "change_pair": "Cambio de par"
        }.get(command_type, command_type)
        
        self.vars["evento"].set(f"⏳ Enviando comando: {desc}...")
        if command_type == "stop":
            self.vars["bot"].set("🛑 Solicitando cierre del búnker...")
        elif command_type == "pause":
            self.vars["bot"].set("⏸️ Solicitando pausa...")
        elif command_type == "resume":
            self.vars["bot"].set("▶️ Solicitando reanudación...")
            
        self.root.update_idletasks()

        # Mejora de cierre: Intentar cierre suave y luego forzado (SIGKILL) si es necesario
        if command_type == "stop":
            # 1. Intentar obtener PID del proceso gestionado o del archivo de estado
            pid = None
            if self._bot_proc and self._bot_proc.poll() is None:
                pid = self._bot_proc.pid
            else:
                state = read_state() or self._last_state or {}
                pid = state.get("bot_pid")
            
            if pid and self._pid_alive(pid):
                try:
                    # Señal de terminación (SIGTERM - 15)
                    os.kill(int(pid), signal.SIGTERM)
                    # Pequeña espera para cierre limpio
                    self.root.after(300, lambda: self._force_kill_if_alive(pid))
                except Exception:
                    pass
        elif command_type in ["pause", "resume"]:
            # Mejora de reactividad: Enviar SIGUSR1 para interrumpir cualquier sleep del búnker
            state = read_state() or self._last_state or {}
            pid = state.get("bot_pid")
            if pid and self._pid_alive(pid) and hasattr(signal, 'SIGUSR1'):
                try:
                    os.kill(int(pid), signal.SIGUSR1)
                except Exception:
                    pass

    def _force_kill_if_alive(self, pid):
        """Si el búnker sigue vivo tras el aviso, lo fulminamos (SIGKILL - 9)."""
        if self._pid_alive(pid):
            try:
                os.kill(int(pid), signal.SIGKILL)
                self.vars["evento"].set("💥 Búnker forzado a cerrar (SIGKILL)")
            except:
                pass
        self._refresh_state() # Forzar actualización visual del cierre

    @staticmethod
    def _pid_alive(pid):
        try:
            os.kill(int(pid), 0)
            return True
        except Exception:
            return False

    def _bot_running(self, state):
        pid = state.get("bot_pid")
        if pid and self._pid_alive(pid):
            return True
        # Fallback si no hay PID o el PID guardado murió, buscar por nombre
        return subprocess.run(
            ["pgrep", "-f", "python.*main\\.py"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode == 0

    def _start_bot(self):
        state = read_state() or {}
        if self._bot_running(state):
            messagebox.showinfo("Argos Control", "El bot ya está activo.")
            return

        from utils.control_bridge import COMMAND_FILE
        try:
            if os.path.exists(COMMAND_FILE):
                os.remove(COMMAND_FILE)
        except Exception:
            pass

        env = os.environ.copy()
        env["ARGOS_USE_CONTROL_CONSOLE"] = "1"
        env["ARGOS_STRATEGY_OVERRIDE"] = self.strategy_var.get().strip().lower()
        os.makedirs(os.path.dirname(BOT_LOG_FILE), exist_ok=True)
        with open(BOT_LOG_FILE, "ab") as log_file:
            self._bot_proc = subprocess.Popen(
                [LAUNCHER_SCRIPT, "todo"],
                cwd=ROOT_DIR,
                env=env,
                stdout=log_file,
                stderr=log_file,
                start_new_session=True,
            )
        self.vars["evento"].set(
            f"Solicitud de arranque enviada ({env['ARGOS_STRATEGY_OVERRIDE']})"
        )
        # Feedback inmediato para evitar dobles clics
        self.btn_start["state"] = "disabled"
        self.vars["bot"].set("🔄 Iniciando búnker... (enviado)")
        self.root.update_idletasks()

    def _start_browser(self):
        subprocess.Popen(
            [LAUNCHER_SCRIPT, "navegador"],
            cwd=ROOT_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.vars["evento"].set("Solicitud de arranque de navegador enviada")

    def _stop_browser(self):
        subprocess.Popen(
            [LAUNCHER_SCRIPT, "cerrar-navegador"],
            cwd=ROOT_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.vars["evento"].set("Solicitud de cierre de navegador enviada")

    def _change_pair(self):
        send_command("change_pair")
        self.vars["evento"].set("Solicitud de cambio de par enviada")

    def _open_config_dialog(self):
        state = read_state() or {}
        dialog = tk.Toplevel(self.root)
        dialog.title("Configurar operativa")
        dialog.transient(self.root)
        dialog.grab_set()

        entries = {}
        fields = [
            ("Stop-loss %", "stop_loss_pct", state.get("stop_loss_pct", "")),
            ("Take-profit %", "take_profit_pct", state.get("take_profit_pct", "")),
            ("Masaniello totales", "masaniello_totales", state.get("masaniello_totales", "")),
            ("Masaniello objetivo", "masaniello_objetivo", state.get("masaniello_objetivo", "")),
            ("Umbral satisfacción %", "umbral_satisfaccion_pct", state.get("umbral_satisfaccion_pct", "")),
        ]

        for idx, (label, key, value) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=idx, column=0, sticky="w", padx=10, pady=(10 if idx == 0 else 6, 0))
            entry = ttk.Entry(dialog)
            entry.grid(row=idx, column=1, sticky="ew", padx=10, pady=(10 if idx == 0 else 6, 0))
            entry.insert(0, "" if value is None else str(value))
            entries[key] = entry

        dialog.columnconfigure(1, weight=1)
        ttk.Label(
            dialog,
            text="Cambiar Masaniello reinicia el ciclo actual y conviene hacerlo con el bot en pausa.",
            wraplength=360,
            justify="left",
        ).grid(row=len(fields), column=0, columnspan=2, sticky="w", padx=10, pady=10)

        def submit():
            payload = {}
            for key, entry in entries.items():
                value = entry.get().strip()
                if value:
                    payload[key] = value
            if not payload:
                dialog.destroy()
                return
            send_command("config", payload)

            # Reflejar de inmediato en la UI la configuración enviada, sin esperar
            # a la siguiente telemetría del bot.
            shown = self._last_state.copy() if self._last_state else (read_state() or {})
            shown.update(payload)
            self._last_state = shown
            self.vars["riesgo"].set(
                f"SL {shown.get('stop_loss_pct', '-')}% | TP {shown.get('take_profit_pct', '-')}% | "
                f"Umbral {shown.get('umbral_satisfaccion_pct', '0.25')}% | "
                f"Masa {shown.get('masaniello_totales', '-')} / {shown.get('masaniello_objetivo', '-')}"
            )
            self.vars["evento"].set(
                "Configuracion enviada: "
                f"SL={shown.get('stop_loss_pct', '-')}% | "
                f"TP={shown.get('take_profit_pct', '-')}% | "
                f"Masaniello={shown.get('masaniello_totales', '-')}"
                f"/{shown.get('masaniello_objetivo', '-')}"
            )

            dialog.destroy()
            messagebox.showinfo("Argos Control", "Configuracion enviada al bot.")

        botones = ttk.Frame(dialog)
        botones.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10))
        botones.columnconfigure(0, weight=1)
        botones.columnconfigure(1, weight=1)
        ttk.Button(botones, text="Cancelar", command=dialog.destroy).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(botones, text="Aplicar", command=submit).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    @staticmethod
    def _fmt_money(value):
        try:
            return f"${float(value):.2f}"
        except Exception:
            return "-"

    def _refresh_state(self):
        state = read_state() or {}
        updated_at = float(state.get("updated_at", 0) or 0)
        age = (time.time() - updated_at) if updated_at else 10**9
        stale = age > self.STALE_STATE_SEC
        has_live_state = bool(state)

        if has_live_state:
            self._last_state = state.copy()

        effective_state = state if has_live_state else (self._last_state.copy() if self._last_state else {})
        
        # Deteccion de vida del proceso
        pid_vivo = self._bot_running(effective_state)
        
        # Bot realmente activo = tiene telemetría reciente Y el proceso está vivo
        bot_realmente_activo = bool(effective_state.get("bot_active")) and not stale and pid_vivo

        if not pid_vivo:
            status = "⚪ Búnker Inactivo / Cerrado"
            self.btn_start["state"] = "normal"
        elif stale:
            # No sobreescribir si estamos intentando arrancar o cerrar
            current_status = self.vars["bot"].get()
            if current_status[:1] not in ["🔄", "🛑", "⏸️", "▶️"]:
                status = "🔴 Telemetría detenida (Bot bloqueado)"
            else:
                status = current_status
        else:
            status = "🟢 Bot activo" if bot_realmente_activo else "⚪ Búnker Standby / Pausado"
            status += f" | act. hace {max(0, int(age))}s"
        
        self.vars["bot"].set(status)

        browser_info = obtener_navegador_debug_activo(silencioso=True)
        if browser_info:
            # Solo marcamos como Conectado si el bot dice estarlo Y la telemetría no es vieja
            ws_real = bool(effective_state.get("ws_conectado")) and bot_realmente_activo
            ws_estado = "🟢 Activo (Conectado)" if ws_real else "🔴 Desconectado"
            browser_status = f"Navegador: ABIERTO | WebSocket: {ws_estado} | Port: {browser_info.get('debugger_address', '-')}"
        else:
            browser_status = "Navegador: INACTIVO | WebSocket: 🔴 Desconectado"
        self.vars["browser"].set(browser_status)

        self.vars["tiempo"].set(str(effective_state.get("session_time", "-")))
        self.vars["saldo"].set(self._fmt_money(effective_state.get("saldo_actual")))
        self.vars["saldo_inicial"].set(self._fmt_money(effective_state.get("saldo_inicial")))
        profit_pct = effective_state.get("profit_pct")
        profit_usd = effective_state.get("profit_usd")
        if profit_pct is None or profit_usd is None:
            self.vars["pl"].set("-")
        else:
            self.vars["pl"].set(f"{float(profit_pct):+.2f}% ({float(profit_usd):+.2f}$)")
        self.vars["vuelta"].set(str(effective_state.get("vuelta", "-")))
        self.vars["estrategia"].set(str(effective_state.get("estrategia", "-")))
        self.vars["activo"].set(str(effective_state.get("activo", "-")))
        fase = str(effective_state.get("fase", "-"))
        ticks = effective_state.get("ticks_len")
        self.vars["mercado"].set(f"{fase} | Ticks {ticks if ticks is not None else '-'}")
        stake = effective_state.get("stake")
        self.vars["stake"].set(self._fmt_money(stake) if stake else "-")
        pw = effective_state.get("pw_pct")
        pl = effective_state.get("pl_escenario_pct")
        if pw is None or pl is None:
            self.vars["escenarios"].set("-")
        else:
            self.vars["escenarios"].set(f"Si gana {float(pw):+.2f}% | Si pierde {float(pl):+.2f}%")
        self.vars["estado"].set(str(effective_state.get("estado_operativo", "-")))
        self.vars["resumen"].set(
            f"Marcador: {effective_state.get('marcador', '-')} | Operaciones cerradas: {effective_state.get('operaciones_cerradas', '-') }"
        )
        self.vars["historial"].set(
            f"Historial vueltas: {effective_state.get('historial_vueltas', '-') }"
        )
        self.vars["riesgo"].set(
            f"SL {effective_state.get('stop_loss_pct', '-')}% | TP {effective_state.get('take_profit_pct', '-')}% | "
            f"Umbral {effective_state.get('umbral_satisfaccion_pct', '0.25')}% | "
            f"Masa {effective_state.get('masaniello_totales', '-')} / {effective_state.get('masaniello_objetivo', '-')}"
        )
        if effective_state:
            evento = str(effective_state.get("control_evento", "-"))
        else:
            evento = "Sin telemetria en tiempo real"
        self.vars["evento"].set(evento)

        self.root.after(self.POLL_MS, self._refresh_state)

    def run(self):
        self.root.mainloop()


def main():
    ArgosControlConsole().run()


if __name__ == "__main__":
    main()