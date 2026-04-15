"""Maneja todos los eventos y callbacks de forma desacoplada."""

import time
from typing import Callable, Dict, List, Optional
from enum import Enum
from dataclasses import dataclass, field


class EventType(Enum):
    """Tipos de eventos que el sistema puede manejar."""
    # Eventos de control externos
    TELEGRAM_STRATEGY_CHANGE = "telegram_strategy_change"
    CONSOLE_PAUSE = "console_pause"
    CONSOLE_RESUME = "console_resume"
    CONSOLE_STOP = "console_stop"
    CONSOLE_CONFIG = "console_config"
    CONSOLE_CHANGE_PAIR = "console_change_pair"
    
    # Eventos de entrada
    KEYBOARD_PAUSE = "keyboard_pause"
    KEYBOARD_RESUME = "keyboard_resume"
    KEYBOARD_EXIT = "keyboard_exit"
    
    # Eventos internos del sistema
    STATE_CHANGE = "state_change"
    PAUSE_ACTIVATED = "pause_activated"
    PAUSE_DEACTIVATED = "pause_deactivated"
    EXIT_REQUESTED = "exit_requested"
    CONFIG_UPDATED = "config_updated"
    PAIR_CHANGED = "pair_changed"


@dataclass
class Event:
    """Representa un evento en el sistema."""
    type: EventType
    data: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    source: str = "unknown"


class EventManager:
    """Gestiona la suscripción y publicación de eventos de forma desacoplada."""
    
    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._event_queue: List[Event] = []
        
    def subscribe(self, event_type: EventType, callback: Callable):
        """Suscribe un callback a un tipo de evento específico."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        
    def unsubscribe(self, event_type: EventType, callback: Callable):
        """Desuscribe un callback de un tipo de evento específico."""
        if event_type in self._subscribers:
            try:
                self._subscribers[event_type].remove(callback)
            except ValueError:
                pass  # Callback no estaba suscrito
                
    def publish(self, event: Event):
        """Publica un evento para que sea procesado por suscriptores."""
        # Procesamos inmediatamente para mantener sincronía
        self._process_event(event)
        
    def publish_async(self, event: Event):
        """Añade un evento a la cola para procesamiento asíncrono."""
        self._event_queue.append(event)
        
    def process_queue(self):
        """Procesa todos los eventos en la cola asíncrona."""
        while self._event_queue:
            event = self._event_queue.pop(0)
            self._process_event(event)
            
    def _process_event(self, event: Event):
        """Procesa un evento llamando a todos los suscriptores registrados."""
        if event.type in self._subscribers:
            for callback in self._subscribers[event.type]:
                try:
                    callback(event)
                except Exception as e:
                    print(f"⚠️ Error procesando evento {event.type}: {e}")
                    
    # Métodos de conveniencia para tipos comunes de eventos
    def publish_telegram_strategy_change(self, estrategia: str, par: str, chat_id: Optional[int] = None):
        """Publica un evento de cambio de estrategia desde Telegram."""
        event = Event(
            type=EventType.TELEGRAM_STRATEGY_CHANGE,
            data={
                'estrategia': estrategia,
                'par': par,
                'chat_id': chat_id
            },
            source="telegram_listener"
        )
        self.publish(event)
        
    def publish_console_command(self, command_type: str, data: dict = None):
        """Publica un evento proveniente de la consola."""
        event_type_map = {
            'pause': EventType.CONSOLE_PAUSE,
            'resume': EventType.CONSOLE_RESUME,
            'stop': EventType.CONSOLE_STOP,
            'config': EventType.CONSOLE_CONFIG,
            'change_pair': EventType.CONSOLE_CHANGE_PAIR
        }
        
        event_type = event_type_map.get(command_type.lower())
        if event_type:
            event = Event(
                type=event_type,
                data=data or {},
                source="console"
            )
            self.publish(event)
            
    def publish_keyboard_event(self, key: str):
        """Publica un evento proveniente del teclado."""
        key_map = {
            'p': EventType.KEYBOARD_PAUSE,
            'r': EventType.KEYBOARD_RESUME,
            'q': EventType.KEYBOARD_EXIT
        }
        
        event_type = key_map.get(key.lower())
        if event_type:
            event = Event(
                type=event_type,
                data={'key': key},
                source="keyboard"
            )
            self.publish(event)