import asyncio
import logging
import json
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import aiofiles

TOKEN = "8350392363:AAGt3r3V8d31d3y58kxhBb2ahh6yvnGQZS8"
CHAT_ID = "-1003321374733"
IMAGE_URL = 'https://avatars.mds.yandex.net/i?id=94791c22ce27cc96c1faf9574971291b_l-7756591-images-thumbs&n=13'

# Инициализация бота и диспетчера
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Хранилища данных
user_message = {}
admin_ids = {8381024677}
USERS_FILE = 'users.json'

# Состояния FSM
class AdminStates(StatesGroup):
    waiting_broadcast_message = State()
    waiting_add_admin = State()
    waiting_remove_admin = State()
    waiting_answer = State()

class UserStates(StatesGroup):
    waiting_file = State()

def is_admin(user_id):
    return user_id in admin_ids

# Функция для отправки логов в канал с фотографией
async def send_action_log(action: str, username: str = None, user_id: int = None, additional_info: str = ""):
    """Отправляет лог действия в канал с фотографией"""
    try:
        username_display = f"@{username}" if username else f"ID:{user_id}"
        
        # Красивое оформление лога
        log_message = f"🎯 <b>Действие пользователя</b>\n\n"
        log_message += f"👤 <b>Пользователь:</b> {username_display}\n"
        log_message += f"📝 <b>Действие:</b> {action}\n"
        
        if additional_info:
            log_message += f"📋 <b>Дополнительно:</b> {additional_info}\n"
        
        log_message += f"\n⏰ <i>{get_current_time()}</i>"
        
        # Отправляем сообщение с фотографией
        await bot.send_photo(
            chat_id=CHAT_ID,
            photo=IMAGE_URL,
            caption=log_message,
            parse_mode='HTML'
        )
        logging.info(f"Action logged: {username_display} {action}")
    except Exception as e:
        logging.error(f"Error sending action log: {e}")

def get_current_time():
    """Возвращает текущее время в красивом формате"""
    from datetime import datetime
    return datetime.now().strftime("%d.%m.%Y %H:%M:%S")

# Функции для работы с пользователями
async def save_user(user_id: int, username: str = None, first_name: str = None):
    """Сохраняет пользователя в файл"""
    try:
        # Создаем папку если нужно
        os.makedirs(os.path.dirname(USERS_FILE) if os.path.dirname(USERS_FILE) else '.', exist_ok=True)
        
        if os.path.exists(USERS_FILE):
            async with aiofiles.open(USERS_FILE, 'r', encoding='utf-8') as f:
                content = await f.read()
                users = json.loads(content) if content else {}
        else:
            users = {}
        
        from datetime import datetime
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        user_data = {
            'username': username,
            'first_name': first_name,
            'first_seen': users.get(str(user_id), {}).get('first_seen', current_time),
            'last_seen': current_time
        }
        users[str(user_id)] = user_data
        
        async with aiofiles.open(USERS_FILE, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(users, ensure_ascii=False, indent=2))
        
        logging.info(f"Сохранен пользователь: {user_id}, username: {username}")
        return True
    except Exception as e:
        logging.error(f"Ошибка сохранения пользователя {user_id}: {e}")
        return False

async def get_all_users():
    """Возвращает список всех пользователей"""
    try:
        if not os.path.exists(USERS_FILE):
            logging.info("Файл users.json не существует")
            return []
        
        async with aiofiles.open(USERS_FILE, 'r', encoding='utf-8') as f:
            content = await f.read()
            if not content:
                logging.info("Файл users.json пустой")
                return []
            users = json.loads(content)
        
        user_ids = [int(user_id) for user_id in users.keys()]
        logging.info(f"Загружено {len(user_ids)} пользователей: {user_ids}")
        return user_ids
    except Exception as e:
        logging.error(f"Ошибка загрузки пользователей: {e}")
        return []

async def get_users_count():
    """Возвращает количество пользователей"""
    users = await get_all_users()
    return len(users)

async def debug_users():
    """Функция для отладки - показывает содержимое файла пользователей"""
    try:
        if not os.path.exists(USERS_FILE):
            return "Файл users.json не существует"
        
        async with aiofiles.open(USERS_FILE, 'r', encoding='utf-8') as f:
            content = await f.read()
            if not content:
                return "Файл users.json пустой"
            
            users = json.loads(content)
            user_list = []
            for user_id, user_data in users.items():
                user_list.append(f"ID: {user_id}, Username: {user_data.get('username', 'N/A')}, First Name: {user_data.get('first_name', 'N/A')}")
            
            return "\n".join(user_list) if user_list else "Нет пользователей в файле"
    except Exception as e:
        return f"Ошибка чтения файла: {e}"

def get_main_menu_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📖 Инструкция", callback_data='instruction'),
            InlineKeyboardButton(text="⬇️ Скачать Nicegram", url='https://nicegram.app/')
        ],
        [
            InlineKeyboardButton(text="🔍 Проверка", callback_data='check'),
            InlineKeyboardButton(text="❓ FAQ", callback_data='faq')
        ]
    ])

def get_admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📢 Рассылка", callback_data='broadcast'),
            InlineKeyboardButton(text="➕ Добавить админа", callback_data='add_admin')
        ],
        [
            InlineKeyboardButton(text="➖ Удалить админа", callback_data='remove_admin'),
            InlineKeyboardButton(text="📋 Список админов", callback_data='list_admins')
        ],
        [
            InlineKeyboardButton(text="👥 Статистика", callback_data='stats'),
            InlineKeyboardButton(text="🐛 Отладка", callback_data='debug')
        ],
        [
            InlineKeyboardButton(text="🔙 В главное меню", callback_data='back_to_menu')
        ]
    ])

def get_back_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data='back_to_menu')]
    ])

def get_back_to_admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 В админ-панель", callback_data='back_to_admin')]
    ])

# Обработчики команд
@dp.message(Command("start"))
async def start(message: types.Message):
    # Сохраняем пользователя при старте с дополнительной информацией
    await save_user(
        message.from_user.id, 
        message.from_user.username,
        message.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("начал работу с ботом", message.from_user.username, message.from_user.id)
    
    caption = (
        "Привет! 👋 Я помогу проверить, не обманывают ли вас с подарками в Nicegram.\n\n"
        "Я проверяю, настоящий ли подарок, не отменён ли он, и не вернули ли за него деньги. 🤔\n\n"
        "Канал: https://t.me/nicegramapp\nСайт: https://nicegram.app\n\nВыберите действие:"
    )
    
    await message.answer_photo(
        photo=IMAGE_URL,
        caption=caption,
        reply_markup=get_main_menu_keyboard()
    )

@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет доступа к админ-панели.")
        return
    
    # Сохраняем админа тоже как пользователя
    await save_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("открыл админ-панель", message.from_user.username, message.from_user.id)
    
    users_count = await get_users_count()
    await message.answer(
        f"⚙️ Админ-панель\n👥 Пользователей: {users_count}",
        reply_markup=get_admin_keyboard()
    )

# Обработчики callback'ов
@dp.callback_query(F.data == 'debug')
async def debug_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("открыл отладку", callback.from_user.username, callback.from_user.id)
    
    debug_info = await debug_users()
    users_count = await get_users_count()
    
    debug_text = f"🐛 Отладочная информация:\n\n"
    debug_text += f"👥 Всего пользователей: {users_count}\n"
    debug_text += f"📁 Файл: {USERS_FILE}\n\n"
    debug_text += f"Список пользователей:\n{debug_info}"
    
    # Разбиваем на части если слишком длинное сообщение
    if len(debug_text) > 4000:
        debug_text = debug_text[:4000] + "\n\n... (сообщение обрезано)"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(debug_text, reply_markup=get_back_to_admin_keyboard())
    else:
        await callback.message.edit_text(debug_text, reply_markup=get_back_to_admin_keyboard())
    await callback.answer()

@dp.callback_query(F.data == 'instruction')
async def instruction_handler(callback: types.CallbackQuery):
    # Сохраняем пользователя при взаимодействии
    await save_user(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("открыл инструкцию", callback.from_user.username, callback.from_user.id)
    
    instruction_text = """📖 Инструкция

1.  Скачайте Nicegram с официального сайта.
2.  Войдите в свой аккаунт Nicegram.
3.  Откройте настройки -> Nicegram.
4.  Экспортируйте данные аккаунта в файл.
5.  В главном меню нажмите '🔍 Проверка'.
6.  Отправьте мне полученный файл.
    """
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(
            instruction_text,
            reply_markup=get_back_keyboard()
        )
    else:
        await callback.message.edit_text(
            instruction_text,
            reply_markup=get_back_keyboard()
        )
    await callback.answer()

@dp.callback_query(F.data == 'check')
async def check_handler(callback: types.CallbackQuery, state: FSMContext):
    await save_user(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("начал проверку файла", callback.from_user.username, callback.from_user.id)
    
    text = "🗂 Отправьте файл (.txt или .zip) для проверки:"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=get_back_keyboard())
    else:
        await callback.message.edit_text(text, reply_markup=get_back_keyboard())
    
    await state.set_state(UserStates.waiting_file)
    await callback.answer()

@dp.callback_query(F.data == 'faq')
async def faq_handler(callback: types.CallbackQuery):
    await save_user(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("открыл FAQ", callback.from_user.username, callback.from_user.id)
    
    faq_text = """❓ FAQ:

*   Рефаунд - возврат денег после покупки.
*   Проверка занимает 3-5 минут (иногда до 15).
*   Поддерживаются JSON, TXT, ZIP, HTML до 10MB.
*   Точность зависит от данных в файле.
    """
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(faq_text, reply_markup=get_back_keyboard())
    else:
        await callback.message.edit_text(faq_text, reply_markup=get_back_keyboard())
    await callback.answer()

@dp.callback_query(F.data == 'stats')
async def stats_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("просмотрел статистику", callback.from_user.username, callback.from_user.id)
    
    users_count = await get_users_count()
    stats_text = f"📊 Статистика бота:\n\n👥 Всего пользователей: {users_count}\n👑 Админов: {len(admin_ids)}"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(stats_text, reply_markup=get_back_to_admin_keyboard())
    else:
        await callback.message.edit_text(stats_text, reply_markup=get_back_to_admin_keyboard())
    await callback.answer()

@dp.callback_query(F.data == 'back_to_menu')
async def back_to_menu_handler(callback: types.CallbackQuery):
    await save_user(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("вернулся в главное меню", callback.from_user.username, callback.from_user.id)
    
    caption = (
        "Привет! 👋 Я помогу проверить, не обманывают ли вас с подарками в Nicegram.\n\n"
        "Я проверяю, настоящий ли подарок, не отменён ли он, и не вернули ли за него деньги. 🤔\n\n"
        "Канал: https://t.me/nicegramapp\nСайт: https://nicegram.app\n\nВыберите действие:"
    )
    
    if callback.message.photo:
        await callback.message.edit_media(
            types.InputMediaPhoto(
                media=IMAGE_URL,
                caption=caption
            ),
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=IMAGE_URL,
            caption=caption,
            reply_markup=get_main_menu_keyboard()
        )
    await callback.answer()

@dp.callback_query(F.data == 'back_to_admin')
async def back_to_admin_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("вернулся в админ-панель", callback.from_user.username, callback.from_user.id)
    
    users_count = await get_users_count()
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(
            f"⚙️ Админ-панель\n👥 Пользователей: {users_count}",
            reply_markup=get_admin_keyboard()
        )
    else:
        await callback.message.edit_text(
            f"⚙️ Админ-панель\n👥 Пользователей: {users_count}",
            reply_markup=get_admin_keyboard()
        )
    await callback.answer()

# Админ-обработчики
@dp.callback_query(F.data == 'broadcast')
async def broadcast_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("начал создание рассылки", callback.from_user.username, callback.from_user.id)
    
    users_count = await get_users_count()
    text = f"📢 Введите сообщение для рассылки:\n\n👥 Получателей: {users_count}"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=get_back_to_admin_keyboard())
    else:
        await callback.message.edit_text(text, reply_markup=get_back_to_admin_keyboard())
    
    await state.set_state(AdminStates.waiting_broadcast_message)
    await callback.answer()

@dp.callback_query(F.data == 'add_admin')
async def add_admin_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("начал добавление админа", callback.from_user.username, callback.from_user.id)
    
    text = "➕ Введите ID пользователя для добавления в админы:"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=get_back_to_admin_keyboard())
    else:
        await callback.message.edit_text(text, reply_markup=get_back_to_admin_keyboard())
    
    await state.set_state(AdminStates.waiting_add_admin)
    await callback.answer()

@dp.callback_query(F.data == 'remove_admin')
async def remove_admin_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("начал удаление админа", callback.from_user.username, callback.from_user.id)
    
    text = "➖ Введите ID пользователя для удаления из админов:"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=get_back_to_admin_keyboard())
    else:
        await callback.message.edit_text(text, reply_markup=get_back_to_admin_keyboard())
    
    await state.set_state(AdminStates.waiting_remove_admin)
    await callback.answer()

@dp.callback_query(F.data == 'list_admins')
async def list_admins_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("просмотрел список админов", callback.from_user.username, callback.from_user.id)
    
    admins_list = "\n".join([f"👤 {admin_id}" for admin_id in admin_ids])
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(
            f"📋 Список админов:\n{admins_list}",
            reply_markup=get_back_to_admin_keyboard()
        )
    else:
        await callback.message.edit_text(
            f"📋 Список админов:\n{admins_list}",
            reply_markup=get_back_to_admin_keyboard()
        )
    await callback.answer()

@dp.callback_query(F.data.startswith('answer_'))
async def answer_handler(callback: types.CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("начал ответ пользователю", callback.from_user.username, callback.from_user.id)
    
    message_id = int(callback.data[7:])
    user_message[callback.message.chat.id] = message_id
    
    text = "Пожалуйста, напишите ваш ответ:"
    
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=get_back_to_admin_keyboard())
    else:
        await callback.message.edit_text(text, reply_markup=get_back_to_admin_keyboard())
    
    await state.set_state(AdminStates.waiting_answer)
    await callback.answer()

@dp.callback_query(F.data == 'confirm_broadcast')
async def confirm_broadcast_handler(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет доступа.", show_alert=True)
        return
    
    # Логируем действие
    await send_action_log("запустил рассылку", callback.from_user.username, callback.from_user.id)
    
    broadcast_text = user_message.get(callback.message.chat.id)
    if not broadcast_text:
        await callback.message.edit_text("❌ Текст рассылки не найден.")
        return
    
    users = await get_all_users()
    total_users = len(users)
    
    if total_users == 0:
        # Показываем отладочную информацию
        debug_info = await debug_users()
        error_text = f"❌ Нет пользователей для рассылки.\n\nОтладочная информация:\n{debug_info}"
        
        if len(error_text) > 4000:
            error_text = error_text[:4000] + "\n\n... (сообщение обрезано)"
            
        await callback.message.edit_text(
            error_text,
            reply_markup=get_back_to_admin_keyboard()
        )
        return
    
    await callback.message.edit_text(f"🔄 Начинаю рассылку для {total_users} пользователей...")
    
    success_count = 0
    error_count = 0
    blocked_count = 0
    
    # Рассылка с прогрессом
    progress_message = await callback.message.answer(f"📤 Рассылка... 0/{total_users}")
    
    for i, user_id in enumerate(users):
        try:
            await bot.send_message(user_id, broadcast_text)
            success_count += 1
        except Exception as e:
            error_count += 1
            error_msg = str(e).lower()
            if "bot was blocked" in error_msg or "user is deactivated" in error_msg:
                blocked_count += 1
            logging.error(f"Ошибка отправки пользователю {user_id}: {e}")
        
        # Обновляем прогресс каждые 10 сообщений или в конце
        if (i + 1) % 10 == 0 or (i + 1) == total_users:
            try:
                await progress_message.edit_text(
                    f"📤 Рассылка... {i + 1}/{total_users}\n"
                    f"✅ Успешно: {success_count}\n"
                    f"❌ Ошибок: {error_count}"
                )
            except:
                pass
        
        # Небольшая задержка чтобы не превысить лимиты Telegram
        if (i + 1) % 20 == 0:
            await asyncio.sleep(1)
    
    # Финальный результат 
    result_text = (
        f"✅ Рассылка завершена!\n\n"
        f"👥 Всего пользователей: {total_users}\n"
        f"✅ Успешно отправлено: {success_count}\n"
        f"❌ Ошибок: {error_count}\n"
        f"🚫 Заблокировали бота: {blocked_count}"
    )
    
    await callback.message.edit_text(result_text, reply_markup=get_back_to_admin_keyboard())
    try:
        await progress_message.delete()
    except:
        pass

# Обработчики состояний
@dp.message(AdminStates.waiting_broadcast_message)
async def process_broadcast_message(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    
    broadcast_text = message.text
    users_count = await get_users_count()
    
    confirm_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить рассылку", callback_data='confirm_broadcast'),
        ],
        [
            InlineKeyboardButton(text="❌ Отменить", callback_data='back_to_admin')
        ]
    ])
    
    user_message[message.chat.id] = broadcast_text
    await message.answer(
        f"📢 Подтвердите рассылку:\n\n{broadcast_text}\n\n👥 Получателей: {users_count}",
        reply_markup=confirm_keyboard
    )
    await state.clear()

@dp.message(AdminStates.waiting_add_admin)
async def process_add_admin(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    
    try:
        new_admin_id = int(message.text)
        admin_ids.add(new_admin_id)
        await send_action_log(f"добавил админа", message.from_user.username, message.from_user.id, f"ID: {new_admin_id}")
        await message.answer(f"✅ Пользователь {new_admin_id} добавлен в админы.", reply_markup=get_back_to_admin_keyboard())
    except ValueError:
        await message.answer("❌ Неверный формат ID. ID должен быть числом.", reply_markup=get_back_to_admin_keyboard())
    
    await state.clear()

@dp.message(AdminStates.waiting_remove_admin)
async def process_remove_admin(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    
    try:
        admin_id_to_remove = int(message.text)
        if admin_id_to_remove in admin_ids:
            admin_ids.remove(admin_id_to_remove)
            await send_action_log(f"удалил админа", message.from_user.username, message.from_user.id, f"ID: {admin_id_to_remove}")
            await message.answer(f"✅ Пользователь {admin_id_to_remove} удален из админов.", reply_markup=get_back_to_admin_keyboard())
        else:
            await message.answer("❌ Пользователь не найден в списке админов.", reply_markup=get_back_to_admin_keyboard())
    except ValueError:
        await message.answer("❌ Неверный формат ID. ID должен быть числом.", reply_markup=get_back_to_admin_keyboard())
    
    await state.clear()

@dp.message(AdminStates.waiting_answer)
async def process_answer(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await state.clear()
        return
    
    original_message_id = user_message.get(message.chat.id)
    if original_message_id:
        text = message.text
        user_chat_id = user_message.get(original_message_id)
        
        try:
            await bot.send_message(user_chat_id, f"📨 Ответ от администратора:\n{text}")
            await send_action_log(f"отправил ответ пользователю", message.from_user.username, message.from_user.id)
            await message.answer("✅ Ответ отправлен пользователю.", reply_markup=get_back_to_admin_keyboard())
        except Exception as e:
            await message.answer(f"❌ Не удалось отправить сообщение пользователю: {e}", reply_markup=get_back_to_admin_keyboard())
        
        # Очищаем временные данные
        if message.chat.id in user_message:
            del user_message[message.chat.id]
    else:
        await message.answer("❌ Не удалось найти исходное сообщение.", reply_markup=get_back_to_admin_keyboard())
    
    await state.clear()

# Обработчики документов и сообщений
@dp.message(UserStates.waiting_file)
async def handle_file(message: types.Message, state: FSMContext):
    await save_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("отправил файл для проверки", message.from_user.username, message.from_user.id, f"тип: {message.document.mime_type if message.document else 'неизвестен'}")
    
    if message.document:
        try:
            file_info = await bot.get_file(message.document.file_id)
            downloaded_file = await bot.download_file(file_info.file_path)
            
            # Сохраняем файл
            async with aiofiles.open(message.document.file_name, 'wb') as new_file:
                await new_file.write(downloaded_file.read())
            
            await message.answer("Файл получен. Проверка займет некоторое время (7-12 минут).")
            
            # Отправляем файл в канал
            await bot.send_document(
                CHAT_ID,
                message.document.file_id,
                caption=f"Файл от @{message.from_user.username}"
            )
            
        except Exception as e:
            await message.answer(f"Ошибка обработки файла: {e}")
    else:
        await message.answer("Пожалуйста, отправьте файл.")
    
    await state.clear()

@dp.message(F.document)
async def handle_document(message: types.Message):
    await save_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name
    )
    
    # Логируем действие
    await send_action_log("отправил документ", message.from_user.username, message.from_user.id, f"имя файла: {message.document.file_name}")
    
    try:
        file_info = await bot.get_file(message.document.file_id)
        downloaded_file = await bot.download_file(file_info.file_path)
        
        # Сохраняем файл
        async with aiofiles.open(message.document.file_name, 'wb') as new_file:
            await new_file.write(downloaded_file.read())
        
        await message.answer("Файл получен. Проверка займет некоторое время (7-12 минут).")
        
        # Отправляем файл в канал
        await bot.send_document(
            CHAT_ID,
            message.document.file_id,
            caption=f"Файл от @{message.from_user.username}"
        )
        
    except Exception as e:
        await message.answer(f"Ошибка обработки файла: {e}")

# Обработчик обычных текстовых сообщений - УДАЛЕН ЛОГ
@dp.message(F.text)
async def handle_text_message(message: types.Message):
    # Сохраняем пользователя при любом сообщении
    await save_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name
    )
    
    # НЕ логируем обычные текстовые сообщения!
    
    # Отвечаем пользователю, что бот работает с кнопками
    if message.text not in ['/start', '/admin']:  # Игнорируем команды, которые уже обрабатываются
        await message.answer(
            "🤖 Я бот для проверки подарков в Nicegram. Используйте кнопки меню для навигации!",
            reply_markup=get_main_menu_keyboard()
        )

# Запуск бота
async def main():
    logging.basicConfig(level=logging.INFO)
    print("Бот запущен...")
    print(f"Админы: {admin_ids}")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())