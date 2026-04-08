class ArgosInterface:
    def __init__(self):
        pass

    def mostrar_panel_proyecciones(self, gestor, saldo_inicial, stake):
        """Calcula y muestra el estado de cuenta y proyecciones antes de operar."""
        # Cálculos de P/L
        payout = gestor.payout_rate
        pl_usd = gestor.caja_actual - saldo_inicial
        pl_perc = (pl_usd / saldo_inicial) * 100

        # Proyecciones matemáticas
        proy_win_perc = ((pl_usd + (stake * payout)) / saldo_inicial) * 100
        proy_loss_perc = ((pl_usd - stake) / saldo_inicial) * 100

        # Formateo visual
        print("\n" + "─" * 50)
        print(f"📊 ESTADO ACTUAL: {pl_perc:+.2f}% (${pl_usd:+.2f})")
        print(f"💰 PRÓXIMO STAKE: ${stake:.2f}")
        print(f"📈 SI GANA IRÁ A: {proy_win_perc:+.2f}%")
        print(f"📉 SI PIERDE IRÁ A: {proy_loss_perc:+.2f}%")
        print("─" * 50)

    def monitor_visual(self, precio, ticks_count):
        """Imprime la lectura del Ojo en tiempo real en la misma línea."""
        print(f"👁️ Precio: {precio} | Ticks: {ticks_count}/8", end='\r', flush=True)