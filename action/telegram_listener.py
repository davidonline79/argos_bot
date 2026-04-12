"""Listener de Telegram que parsea mensajes de estrategias y pares desde grupos."""

import re
import threading
import time
from typing import Callable, Optional, List
import telebot


class TelegramStrategyListener:
    """Escucha mensajes en grupos/chats de Telegram y detecta cambios de estrategia.

    Soporta tanto chats directos como grupos de Telegram.

    Formato esperado en mensajes:
        ---
        ESTRATEGIA 1 (REVERSIÓN ALCISTA)
        🟢 POSIBLE ENTRADA CALL
        Activo: USDCHF-OTCpko
        ...

        o

        ESTRATEGIA 2 (REVERSIÓN BAJISTA)
        🔴 POSIBLE ENTRADA PUT
        Activo: USDBDT-OTCpko
        ...

        o

        ESTRATEGIA 3 (VOLUMÉTRICA ALCISTA)
        🟢 POSIBLE ENTRADA CALL
        Activo: EURUSD-OTCpko
        ...

        o

        ESTRATEGIA 4 (VOLUMÉTRICA BAJISTA)
        🔴 POSIBLE ENTRADA PUT
        Activo: GBPUSD-OTCpko
        ...
        ---

    Parsea automáticamente:
        - Número de estrategia (1-4)
        - Par/Activo (ej: USDCHF-OTCpko)
    """

    def __init__(self, token: str, chat_ids: int | str | List[int | str] = None,
                 chat_names: str | List[str] | None = None,
                 on_strategy_change: Optional[Callable[[str, str, int], None]] = None):
        """
        Args:
            token: Token de Telegram bot
            chat_ids: ID(s) del chat/grupo a monitorear. Puede ser:
                     - Un solo int: ej 719364198 (chat directo) o -1001234567890 (grupo)
                     - Un solo str: ej "719364198" 
                     - Una lista: ej [719364198, -1001234567890]
                     - None: escucha de TODOS los chats/grupos donde esté el bot
            chat_names: Nombre(s) de chat/grupo a escuchar por titulo exacto.
                       Puede ser str o lista de str.
                       Si se define, se filtra por nombre incluso en modo "all".
            on_strategy_change: Callback(estrategia_str, par, chat_id) cuando se detecta cambio
        """
        self.token = token
        self.on_strategy_change = on_strategy_change
        self.bot = telebot.TeleBot(token)
        self._listening = False
        self._thread = None
        self._last_message_id = None
        self._ultimo_mensaje_valido = None  # Para IAPedro

        # Normalizar chat_names (filtro por titulo)
        if chat_names is None:
            self.chat_names = None
        elif isinstance(chat_names, str):
            self.chat_names = {chat_names.strip().lower()} if chat_names.strip() else None
        else:
            normalizados = {str(n).strip().lower() for n in chat_names if str(n).strip()}
            self.chat_names = normalizados if normalizados else None
        
        # Normalizar chat_ids
        if chat_ids is None:
            self.chat_ids = None  # Escucha todos
            self._listen_all = True
        else:
            if isinstance(chat_ids, (int, str)):
                self.chat_ids = {int(chat_ids)}
            else:
                self.chat_ids = {int(cid) for cid in chat_ids}
            self._listen_all = False

    def start(self):
        """Inicia el listener en un thread separado."""
        if self._listening:
            return
        self._listening = True
        self._thread = threading.Thread(target=self._polling_loop, daemon=True)
        self._thread.start()
        
        if self._listen_all:
            if self.chat_names:
                nombres = ", ".join(sorted(self.chat_names))
                print(f"📞 Telegram listener iniciado (modo all + filtro nombre: {nombres})")
            else:
                print(f"📞 Telegram listener iniciado (escuchando TODOS los chats/grupos)")
        else:
            chats_str = ", ".join(str(cid) for cid in self.chat_ids)
            if self.chat_names:
                nombres = ", ".join(sorted(self.chat_names))
                print(f"📞 Telegram listener iniciado (chats/grupos: {chats_str}; filtro nombre: {nombres})")
            else:
                print(f"📞 Telegram listener iniciado (chats/grupos: {chats_str})")

    def stop(self):
        """Detiene el listener."""
        self._listening = False
        if self._thread:
            self._thread.join(timeout=2)
        print("📞 Telegram listener detenido")

    def _polling_loop(self):
        """Loop de polling para obtener nuevos mensajes."""
        while self._listening:
            try:
                # Obtener actualizaciones
                updates = self.bot.get_updates(offset=self._last_message_id, timeout=10)
                for update in updates:
                    self._last_message_id = update.update_id + 1
                    if update.message:
                        chat_id = update.message.chat.id
                        chat_title = update.message.chat.title or "Chat Directo"

                        # Filtro opcional por nombre de chat/grupo
                        if self.chat_names:
                            if chat_title.strip().lower() not in self.chat_names:
                                continue

                        # Filtrar si es necesario
                        if self._listen_all or chat_id in self.chat_ids:
                            if update.message.text:
                                self._procesar_mensaje(
                                    update.message.text, 
                                    chat_id,
                                    chat_title
                                )
                time.sleep(0.1)
            except Exception as e:
                print(f"⚠️ Error en listener Telegram: {e}")
                time.sleep(2)

    def _procesar_mensaje(self, texto: str, chat_id: int, chat_nombre: str = ""):
        """Parsea el mensaje y extrae estrategia + par."""
        if not texto:
            return

        # Detectar estrategia por número (1-4)
        match_estrategia = re.search(r"ESTRATEGIA\s+([1-4])", texto, re.IGNORECASE)
        if not match_estrategia:
            return

        numero_estrategia = int(match_estrategia.group(1))

        # Mapear número a nombre
        estrategia_map = {
            1: "reversion_alcista",
            2: "reversion_bajista",
            3: "volumetrica_alcista",
            4: "volumetrica_bajista"
        }
        estrategia = estrategia_map.get(numero_estrategia)
        if not estrategia:
            return

        # Extraer par/activo
        match_par = re.search(
            r"(?:Activo|Par):\s*([A-Z]{3,6}[-_]?[A-Z]{2,})",
            texto,
            re.IGNORECASE
        )
        if not match_par:
            return

        par = match_par.group(1).upper().replace(' ', '')

        chat_info = f"📩 {chat_nombre}" if chat_nombre else f"📩 Chat {chat_id}"
        print(f"{chat_info}: ESTRATEGIA={estrategia}, PAR={par}")

        # Guardar para IAPedro
        self._guardar_mensaje_valido(estrategia, par, chat_id)

        # Callback - incluir chat_id para identificar de dónde vino
        if self.callable(self.on_strategy_change):
            try:
                self.on_strategy_change(estrategia, par, chat_id)
            except Exception as e:
                print(f"⚠️ Error en callback: {e}")

    def obtener_ultimo_mensaje(self) -> Optional[dict]:
        """Obtiene el último mensaje válido sin limpiarlo.

        Returns:
            Dict con: {'estrategia': str, 'par': str, 'timestamp': float, 'chat_id': int}
            o None si no hay mensaje válido
        """
        if hasattr(self, '_ultimo_mensaje_valido'):
            return self._ultimo_mensaje_valido
        return None

    def limpiar_ultimo_mensaje(self):
        """Limpia el último mensaje válido después de procesarlo."""
        if hasattr(self, '_ultimo_mensaje_valido'):
            self._ultimo_mensaje_valido = None

    def _guardar_mensaje_valido(self, estrategia: str, par: str, chat_id: int):
        """Guarda internamente el último mensaje válido para IAPedro."""
        self._ultimo_mensaje_valido = {
            'estrategia': estrategia,
            'par': par,
            'chat_id': chat_id,
            'timestamp': time.time()
        }

    @staticmethod
    def callable(obj):
        """Helper para verificar si es callable."""
        return hasattr(obj, '__call__')


# Funciones helper para parseo
def detectar_estrategia_y_par(texto: str) -> Optional[tuple[str, str]]:
    """Parsea un mensaje de Telegram y devuelve (estrategia, par) o None.

    Args:
        texto: Texto del mensaje a parsear

    Returns:
        Tupla (estrategia_str, par) si se detecta, None en caso contrario
    """
    if not texto:
        return None

    match_estrategia = re.search(r"ESTRATEGIA\s+([1-4])", texto, re.IGNORECASE)
    if not match_estrategia:
        return None

    numero_estrategia = int(match_estrategia.group(1))
    estrategia_map = {
        1: "reversion_alcista",
        2: "reversion_bajista",
        3: "volumetrica_alcista",
        4: "volumetrica_bajista"
    }
    estrategia = estrategia_map.get(numero_estrategia)
    if not estrategia:
        return None

    match_par = re.search(
        r"(?:Activo|Par):\s*([A-Z]{3,6}[-_]?[A-Z]{2,})",
        texto,
        re.IGNORECASE
    )
    if not match_par:
        return None

    par = match_par.group(1).upper().replace(' ', '')
    return estrategia, par
