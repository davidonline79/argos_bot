import sys, os, time
from datetime import timedelta
from config import config as cfg #

class TUIView:
    @staticmethod
    def limpiar():
        sys.stdout.write("\033[H\033[J")
        sys.stdout.flush()

    @staticmethod
    def render(fase, ticks_len, gestor, saldo_ini, inicio, historial, stake=0, pw=0, pl=0):
        TUIView.limpiar()
        tiempo = str(timedelta(seconds=int(time.time() - inicio))) if inicio else "00:00:00"
        profit = gestor.caja_actual - saldo_ini
        perc = ((profit / saldo_ini) * 100) if saldo_ini else 0.0
        
        print("╔" + "═"*62 + "╗")
        print(f"║ 🛰️  CENTRO DE MANDO ARGOS V2 {' ':<20} MODO ALPHA ║")
        print("╠" + "═"*30 + "╦" + "═"*31 + "╣")
        print(f"║ ⏱️  TIEMPO: {tiempo:<18} ║ 🏦 SALDO: ${gestor.caja_actual:<16.2f} ║")
        print(f"║ 🔄 VUELTA: {gestor.num_vuelta:<18} ║ 📊 P/L: {perc:>+8.2f}% ({profit:>+7.2f}$) ║")
        print(f"║ 🎯 MARCADOR: {gestor.historial.count('W')}W - {gestor.historial.count('L')}L {' ':<12} ║ 📈 ACTIVO: {cfg.ACTIVO_ID:<16} ║")
        print("╠" + "═"*30 + "╩" + "═"*31 + "╣")
        print(f"║ 📡 MERCADO: {fase:<14} | Ticks: {ticks_len:>3}/120 {' ':<21} ║")
        print("╠" + "═"*62 + "╣")
        
        if stake > 0:
            print(f"║ 🚨 PRÓXIMO STAKE: ${stake:<11.2f} {' ':<32} ║")
            print(f"║ ✅ SI GANA: {pw:>+7.2f}% de banca  │ ❌ SI PIERDE: {pl:>+7.2f}% de banca ║")
            print("╠" + "═"*62 + "╣")
        
        res = ", ".join(historial[-3:]) if historial else "Esperando resultados..."
        print(f"║ 📜 RESUMEN: {res:<50} ║")
        print("╚" + "═"*62 + "╝")