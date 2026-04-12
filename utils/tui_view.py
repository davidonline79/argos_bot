import sys, os, time
import threading
from datetime import timedelta
from config import config as cfg #

class TUIView:
    _render_lock = threading.Lock()
    _ultimo_render_ts = 0.0
    _min_intervalo_render = 1.0

    @staticmethod
    def _fmt_money(valor):
        txt = f"{float(valor):.2f}".rstrip('0').rstrip('.')
        return txt

    @staticmethod
    def limpiar():
        sys.stdout.write("\033[H\033[J")
        sys.stdout.flush()

    @staticmethod
    def render(fase, ticks_len, gestor, saldo_ini, inicio, historial, stake=0, pw=0, pl=0,
               estado_operativo="", estrategia_actual=""):
        ahora = time.time()
        if (ahora - TUIView._ultimo_render_ts) < TUIView._min_intervalo_render:
            return
        TUIView._ultimo_render_ts = ahora

        tiempo = str(timedelta(seconds=int(time.time() - inicio))) if inicio else "00:00:00"
        profit = gestor.caja_actual - saldo_ini
        perc = ((profit / saldo_ini) * 100) if saldo_ini else 0.0
        saldo_ini_txt = TUIView._fmt_money(saldo_ini)
        saldo_txt = TUIView._fmt_money(gestor.caja_actual)
        stake_txt = TUIView._fmt_money(stake) if stake > 0 else "0"
        estrategia_txt = (estrategia_actual or "-")[:20]

        lineas = [
            "╔" + "═"*62 + "╗",
            f"║ 🛰️  CENTRO DE MANDO ARGOS V2 {' ':<20} MODO ALPHA ║",
            "╠" + "═"*30 + "╦" + "═"*31 + "╣",
            f"║ ⏱️  TIEMPO: {tiempo:<18} ║ 🏦 SALDO: ${saldo_txt:<16} ║",
            f"║ 💵 SALDO INICIAL: ${saldo_ini_txt:<10} ║ 📊 P/L: {perc:>+8.2f}% ({profit:>+7.2f}$) ║",
            f"║ 🔄 VUELTA: {gestor.num_vuelta:<18} ║ 🧠 ESTRATEGIA: {estrategia_txt:<17} ║",
            f"║ 🎯 MARCADOR: {gestor.historial.count('W')}W - {gestor.historial.count('L')}L {' ':<12} ║ 📈 ACTIVO: {cfg.ACTIVO_ID:<16} ║",
            "╠" + "═"*30 + "╩" + "═"*31 + "╣",
            f"║ 📡 MERCADO: {fase:<14} | Ticks: {ticks_len:>3}/300 {' ':<21} ║",
            "╠" + "═"*62 + "╣",
        ]

        if stake > 0:
            lineas.append(f"║ 🚨 PRÓXIMO STAKE: ${stake_txt:<11} {' ':<32} ║")
            lineas.append(f"║ ✅ SI GANA: {pw:>+7.2f}% de banca  │ ❌ SI PIERDE: {pl:>+7.2f}% de banca ║")
            lineas.append("╠" + "═"*62 + "╣")

        estado = estado_operativo or "Esperando oportunidad"
        lineas.append(f"║ ⚙️ ESTADO: {estado:<51} ║")
        lineas.append("╠" + "═"*62 + "╣")
        
        w = gestor.historial.count('W')
        l = gestor.historial.count('L')
        e = gestor.historial.count('E')
        res = f"{w}W {l}L"
        if e > 0:
            res += f" {e}E"
        lineas.append(f"║ 📜 RESUMEN: {res:<50} ║")
        lineas.append("╚" + "═"*62 + "╝")

        with TUIView._render_lock:
            if sys.stdout.isatty():
                sys.stdout.write("\033[H\033[J")
            sys.stdout.write("\n".join(lineas) + "\n")
            sys.stdout.flush()