
"""
Telegram FSM States v6.5
"""

from aiogram.fsm.state import State, StatesGroup


class UIStates(StatesGroup):
    """Состояния UI"""
    main_menu = State()
    balance_menu = State()
    stats_menu = State()
    agents_menu = State()
    settings_menu = State()
    system_status_menu = State()
    emergency_menu = State()
    
    # Специальные состояния
    admin_auth = State()
    waiting_pin = State()
    editing_settings = State()
    entering_command = State()
    
    # Warm-up состояния
    warmup_active = State()


class PINAuthStates(StatesGroup):
    """Состояния аутентификации PIN"""
    waiting_for_pin = State()
    pin_confirmed = State()
    pin_failed = State()
