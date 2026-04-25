import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import sqlite3
import random
import time
import threading
from datetime import datetime

# ========== ВАШ ТОКЕН ==========
BOT_TOKEN = '8360056339:AAHk7EJnOSz_HSPO9Y4OenH4DUgQc2rGRd8'  # ВСТАВЬТЕ НОВЫЙ ТОКЕН СЮДА
# ===============================

bot = telebot.TeleBot(BOT_TOKEN)

# --- Инициализация базы данных ---
conn = sqlite3.connect('garden_bot.db', check_same_thread=False, timeout=10)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    petals INTEGER DEFAULT 50,
    beds INTEGER DEFAULT 1,
    last_daily REAL DEFAULT 0,
    total_harvests INTEGER DEFAULT 0,
    total_watered INTEGER DEFAULT 0
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS plants (
    user_id INTEGER,
    bed_index INTEGER,
    plant_name TEXT,
    planted_at REAL,
    stage INTEGER DEFAULT 0,
    last_watered REAL,
    watered_count INTEGER DEFAULT 0,
    PRIMARY KEY (user_id, bed_index)
)
''')

conn.commit()

# --- Данные о растениях ---
PLANTS = {
    '🌱 Травяной росток': {
        'rarity': 'common', 'buy_price': 10, 'sell_price': 25, 'grow_time': 1800,
        'stages': ['🌱', '🌿', '🌸', '💎'], 'emoji': '🌱'
    },
    '🌻 Золотой подсолнух': {
        'rarity': 'common', 'buy_price': 20, 'sell_price': 45, 'grow_time': 2700,
        'stages': ['🌱', '🌿', '🌻', '⭐'], 'emoji': '🌻'
    },
    '🍓 Волшебная ягода': {
        'rarity': 'rare', 'buy_price': 60, 'sell_price': 150, 'grow_time': 5400,
        'stages': ['🌱', '🍃', '🍓', '✨'], 'emoji': '🍓'
    },
    '🌺 Лунный цветок': {
        'rarity': 'rare', 'buy_price': 80, 'sell_price': 200, 'grow_time': 7200,
        'stages': ['🌙', '✨', '🌺', '👑'], 'emoji': '🌺'
    },
    '🍄 Драконий гриб': {
        'rarity': 'epic', 'buy_price': 200, 'sell_price': 500, 'grow_time': 14400,
        'stages': ['🥚', '🐉', '🍄🔥', '💎👑'], 'emoji': '🍄'
    },
    '👑 Королевская роза': {
        'rarity': 'epic', 'buy_price': 400, 'sell_price': 1000, 'grow_time': 21600,
        'stages': ['🌹', '✨🌹', '👑🌹', '💎👑✨'], 'emoji': '👑'
    }
}

RARITY_EMOJI = {'common': '🟢', 'rare': '🔵', 'epic': '🟣'}
RARITY_NAMES = {'common': 'Обычное', 'rare': 'Редкое', 'epic': 'Эпическое'}

# Блокировка для БД
db_lock = threading.Lock()


# --- Функции БД ---
def get_user(user_id):
    with db_lock:
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
        if not user:
            cursor.execute('''
                INSERT INTO users (user_id, name, petals, beds, last_daily, total_harvests, total_watered) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, f'👤 Игрок_{user_id}', 50, 1, 0, 0, 0))
            conn.commit()
            cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            user = cursor.fetchone()
        return user


def update_petals(user_id, delta):
    with db_lock:
        cursor.execute('UPDATE users SET petals = petals + ? WHERE user_id = ?', (delta, user_id))
        conn.commit()


def get_plants_on_beds(user_id):
    with db_lock:
        cursor.execute(
            'SELECT bed_index, plant_name, planted_at, stage, last_watered, watered_count FROM plants WHERE user_id = ?',
            (user_id,))
        rows = cursor.fetchall()
        result = {}
        for row in rows:
            result[row[0]] = {
                'name': row[1],
                'planted_at': row[2],
                'stage': row[3],
                'last_watered': row[4],
                'watered_count': row[5]
            }
        return result


def water_plant(user_id, bed_index):
    with db_lock:
        now = time.time()
        cursor.execute('SELECT watered_count FROM plants WHERE user_id = ? AND bed_index = ?', (user_id, bed_index))
        result = cursor.fetchone()
        if result:
            count = result[0]
            cursor.execute('UPDATE plants SET last_watered = ?, watered_count = ? WHERE user_id = ? AND bed_index = ?',
                           (now, count + 1, user_id, bed_index))
            cursor.execute('UPDATE users SET total_watered = total_watered + 1 WHERE user_id = ?', (user_id,))
            conn.commit()
            return True
        return False


def add_plant(user_id, bed_index, plant_name):
    with db_lock:
        now = time.time()
        cursor.execute('''
            INSERT OR REPLACE INTO plants (user_id, bed_index, plant_name, planted_at, last_watered, watered_count) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, bed_index, plant_name, now, now, 0))
        conn.commit()


def delete_plant(user_id, bed_index):
    with db_lock:
        cursor.execute('DELETE FROM plants WHERE user_id = ? AND bed_index = ?', (user_id, bed_index))
        conn.commit()


def update_beds_count(user_id, new_count):
    with db_lock:
        cursor.execute('UPDATE users SET beds = ? WHERE user_id = ?', (new_count, user_id))
        conn.commit()


def update_last_daily(user_id, now):
    with db_lock:
        cursor.execute('UPDATE users SET last_daily = ? WHERE user_id = ?', (now, user_id))
        conn.commit()


def increment_harvests(user_id):
    with db_lock:
        cursor.execute('UPDATE users SET total_harvests = total_harvests + 1 WHERE user_id = ?', (user_id,))
        conn.commit()


def get_all_plants_for_growth():
    with db_lock:
        cursor.execute(
            'SELECT user_id, bed_index, plant_name, planted_at, stage, last_watered, watered_count FROM plants')
        return cursor.fetchall()


def delete_dead_plant(user_id, bed_index):
    with db_lock:
        cursor.execute('DELETE FROM plants WHERE user_id = ? AND bed_index = ?', (user_id, bed_index))
        conn.commit()


def update_plant_stage(user_id, bed_index, new_stage):
    with db_lock:
        cursor.execute('UPDATE plants SET stage = ? WHERE user_id = ? AND bed_index = ?',
                       (new_stage, user_id, bed_index))
        conn.commit()


def check_and_grow():
    """Фоновая проверка роста растений"""
    while True:
        try:
            time.sleep(30)
            all_plants = get_all_plants_for_growth()

            for user_id, bed_index, plant_name, planted_at, stage, last_watered, watered_count in all_plants:
                if plant_name not in PLANTS:
                    delete_dead_plant(user_id, bed_index)
                    continue

                plant = PLANTS[plant_name]
                grow_time = plant['grow_time']
                now = time.time()

                if now - last_watered > 10800:
                    delete_dead_plant(user_id, bed_index)
                    continue

                time_passed = now - planted_at
                water_bonus = 1 + (0.05 * min(10, watered_count))
                effective_time = time_passed * water_bonus

                stages_count = len(plant['stages'])
                expected_stage = min(int(effective_time / (grow_time / stages_count)), stages_count - 1)

                if expected_stage > stage:
                    update_plant_stage(user_id, bed_index, expected_stage)
        except Exception as e:
            print(f"Ошибка в check_and_grow: {e}")
            time.sleep(60)


threading.Thread(target=check_and_grow, daemon=True).start()


# --- Функция безопасного редактирования сообщений ---
def safe_edit_message(text, chat_id, message_id, reply_markup=None, parse_mode='Markdown'):
    """Безопасное редактирование сообщения без ошибки 'message is not modified'"""
    try:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as e:
        if "message is not modified" in str(e):
            # Игнорируем эту ошибку
            pass
        else:
            print(f"Ошибка при редактировании: {e}")


# --- Клавиатуры ---
def main_menu():
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("🌷 МОЙ САД", callback_data='my_garden'),
        InlineKeyboardButton("🛒 МАГАЗИН", callback_data='shop')
    )
    keyboard.add(
        InlineKeyboardButton("💰 СКУПЩИК", callback_data='buyer'),
        InlineKeyboardButton("🏡 НОВАЯ ГРЯДКА", callback_data='buy_bed')
    )
    keyboard.add(
        InlineKeyboardButton("🎁 ЕЖЕДНЕВНЫЙ БОНУС", callback_data='daily_bonus'),
        InlineKeyboardButton("📊 СТАТИСТИКА", callback_data='stats')
    )
    return keyboard


def garden_actions(user_id):
    plants_on_beds = get_plants_on_beds(user_id)
    user = get_user(user_id)
    beds_count = user[3] if len(user) > 3 else 1
    keyboard = InlineKeyboardMarkup(row_width=1)

    for i in range(beds_count):
        if i in plants_on_beds:
            plant_data = plants_on_beds[i]
            if plant_data['name'] in PLANTS:
                plant = PLANTS[plant_data['name']]
                stage_idx = plant_data['stage']
                stages = plant['stages']
                emoji = stages[stage_idx] if stage_idx < len(stages) else '❓'

                progress = int((stage_idx + 1) / len(stages) * 100)
                progress_bar = '█' * (progress // 10) + '░' * (10 - progress // 10)

                if stage_idx == len(stages) - 1:
                    button_text = f"✅ Грядка {i + 1}: {emoji} СОБРАТЬ"
                    keyboard.add(InlineKeyboardButton(button_text, callback_data=f'harvest_{i}'))
                else:
                    button_text = f"💧 Грядка {i + 1}: {emoji} [{progress_bar}] {progress}%"
                    keyboard.add(InlineKeyboardButton(button_text, callback_data=f'water_{i}'))
            else:
                keyboard.add(InlineKeyboardButton(f"❌ Грядка {i + 1}: ОШИБКА", callback_data=f'remove_{i}'))
        else:
            keyboard.add(InlineKeyboardButton(f"🟫 Грядка {i + 1}: ПОСАДИТЬ", callback_data=f'plant_menu_{i}'))

    keyboard.add(InlineKeyboardButton("🔄 ОБНОВИТЬ", callback_data='refresh_garden'))
    keyboard.add(InlineKeyboardButton("🔙 ГЛАВНОЕ МЕНЮ", callback_data='back_to_menu'))
    return keyboard


def shop_menu():
    keyboard = InlineKeyboardMarkup(row_width=1)
    for plant_name, plant_data in PLANTS.items():
        rarity_emoji = RARITY_EMOJI[plant_data['rarity']]
        grow_minutes = int(plant_data['grow_time'] / 60)
        grow_hours = grow_minutes / 60
        time_text = f"{grow_hours:.1f} ч" if grow_hours >= 1 else f"{grow_minutes} мин"

        button_text = f"{rarity_emoji} {plant_name}\n💰 {plant_data['buy_price']}🌸 | {time_text}"
        keyboard.add(InlineKeyboardButton(button_text, callback_data=f'buy_{plant_name}'))

    keyboard.add(InlineKeyboardButton("🔙 ГЛАВНОЕ МЕНЮ", callback_data='back_to_menu'))
    return keyboard


def plant_selection_menu(bed_index):
    keyboard = InlineKeyboardMarkup(row_width=1)
    for plant_name, plant_data in PLANTS.items():
        rarity_emoji = RARITY_EMOJI[plant_data['rarity']]
        keyboard.add(InlineKeyboardButton(f"{rarity_emoji} {plant_name} - {plant_data['buy_price']}🌸",
                                          callback_data=f'select_plant_{plant_name}_{bed_index}'))
    keyboard.add(InlineKeyboardButton("🔙 НАЗАД", callback_data='my_garden'))
    return keyboard


# Временное хранилище
temp_data = {}


# --- Обработчики ---
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    get_user(user_id)

    welcome_text = (
        "🌺🌸 **ДОБРО ПОЖАЛОВАТЬ В САДОВЫЙ РАЙ!** 🌸🌺\n\n"
        "✨ **Твоя ферма мечты ждёт тебя!** ✨\n\n"
        "📖 **ПРАВИЛА ИГРЫ:**\n"
        "├ 🟢 Обычные растения - быстро растут\n"
        "├ 🔵 Редкие растения - дороже и прибыльнее\n"
        "└ 🟣 Эпические растения - элитные!\n\n"
        "💧 Полив ускоряет рост на 5%\n"
        "🎁 Ежедневный бонус до 150🌸\n"
        "🎲 Случайные события при сборе!\n\n"
        f"🌱 **Стартовый набор:**\n"
        f"├ 🏡 1 грядка\n"
        f"└ 💰 50 лепестков🌸\n\n"
        "🌟 **Погнали!** 🌟"
    )

    bot.send_message(message.chat.id, welcome_text, reply_markup=main_menu(), parse_mode='Markdown')


@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    data = call.data
    user = get_user(user_id)

    try:
        # --- ГЛАВНОЕ МЕНЮ ---
        if data == 'back_to_menu':
            safe_edit_message("🌿 ГЛАВНОЕ МЕНЮ 🌿", call.message.chat.id, call.message.message_id,
                              main_menu(), 'Markdown')

        elif data == 'my_garden':
            safe_edit_message("🌷 ТВОЙ САД 🌷", call.message.chat.id, call.message.message_id,
                              garden_actions(user_id), 'Markdown')

        elif data == 'refresh_garden':
            safe_edit_message("🌷 ТВОЙ САД (ОБНОВЛЕНО) 🌷", call.message.chat.id, call.message.message_id,
                              garden_actions(user_id), 'Markdown')

        # --- МАГАЗИН ---
        elif data == 'shop':
            safe_edit_message("🛒 МАГАЗИН РАСТЕНИЙ 🛒", call.message.chat.id, call.message.message_id,
                              shop_menu(), 'Markdown')

        elif data.startswith('buy_'):
            plant_name = data[4:]
            if plant_name in PLANTS:
                price = PLANTS[plant_name]['buy_price']
                if user[2] >= price:
                    temp_data[user_id] = {'buying_plant': plant_name}
                    update_petals(user_id, -price)
                    bot.answer_callback_query(call.id, f"✅ Куплен {plant_name}! Теперь посади его.", show_alert=True)
                    safe_edit_message("🌷 ВЫБЕРИ ГРЯДКУ 🌷", call.message.chat.id, call.message.message_id,
                                      garden_actions(user_id), 'Markdown')
                else:
                    bot.answer_callback_query(call.id, f"❌ Нужно {price}🌸, у тебя {user[2]}🌸", show_alert=True)

        # --- ПОСАДКА ---
        elif data.startswith('plant_menu_'):
            bed_index = int(data.split('_')[2])
            safe_edit_message(f"🌱 ВЫБЕРИ РАСТЕНИЕ ДЛЯ ГРЯДКИ {bed_index + 1} 🌱",
                              call.message.chat.id, call.message.message_id,
                              plant_selection_menu(bed_index), 'Markdown')

        elif data.startswith('select_plant_'):
            parts = data.split('_')
            plant_name = '_'.join(parts[2:-1])  # собираем имя растения (может содержать _)
            bed_index = int(parts[-1])

            # Находим полное имя растения
            full_plant_name = None
            for name in PLANTS.keys():
                if plant_name in name:
                    full_plant_name = name
                    break

            if full_plant_name and full_plant_name in PLANTS:
                price = PLANTS[full_plant_name]['buy_price']
                if user[2] >= price:
                    plants_on_beds = get_plants_on_beds(user_id)
                    if bed_index in plants_on_beds:
                        bot.answer_callback_query(call.id, "❌ Грядка занята!", show_alert=True)
                        return

                    update_petals(user_id, -price)
                    add_plant(user_id, bed_index, full_plant_name)

                    grow_minutes = int(PLANTS[full_plant_name]['grow_time'] / 60)
                    bot.answer_callback_query(call.id,
                                              f"✅ Посажен {full_plant_name}! Вырастет через {grow_minutes} мин.",
                                              show_alert=True)
                    safe_edit_message("🌷 ТВОЙ САД 🌷", call.message.chat.id, call.message.message_id,
                                      garden_actions(user_id), 'Markdown')
                else:
                    bot.answer_callback_query(call.id, f"❌ Нужно {price}🌸", show_alert=True)

        # --- ПОЛИВ ---
        elif data.startswith('water_'):
            bed_index = int(data.split('_')[1])
            if water_plant(user_id, bed_index):
                bot.answer_callback_query(call.id, "💧 Растение полито! Рост ускорен!", show_alert=False)
                safe_edit_message("🌷 ТВОЙ САД 🌷", call.message.chat.id, call.message.message_id,
                                  garden_actions(user_id), 'Markdown')
            else:
                bot.answer_callback_query(call.id, "❌ Ошибка полива", show_alert=True)

        # --- СБОР УРОЖАЯ ---
        elif data.startswith('harvest_'):
            bed_index = int(data.split('_')[1])
            plants_on_beds = get_plants_on_beds(user_id)

            if bed_index in plants_on_beds:
                plant = plants_on_beds[bed_index]
                if plant['name'] in PLANTS:
                    plant_data = PLANTS[plant['name']]
                    if plant['stage'] == len(plant_data['stages']) - 1:
                        base_price = plant_data['sell_price']
                        final_price = base_price
                        event_text = ""

                        if random.random() < 0.3:
                            events = [
                                {'text': '🍀 +15🌸', 'petals': 15},
                                {'text': '✨ УРОЖАЙ УДВОЕН! ✨', 'bonus': 2},
                                {'text': '💎 +50🌸', 'petals': 50}
                            ]
                            event = random.choice(events)
                            if 'petals' in event:
                                final_price += event['petals']
                                event_text = f"\n{event['text']}"
                            elif 'bonus' in event:
                                final_price = int(base_price * event['bonus'])
                                event_text = f"\n{event['text']}"

                        update_petals(user_id, final_price)
                        delete_plant(user_id, bed_index)
                        increment_harvests(user_id)

                        bot.answer_callback_query(call.id,
                                                  f"🌾 СОБРАНО: {plant['name']}\n💰 +{final_price}🌸 (было {base_price}){event_text}",
                                                  show_alert=True)
                        safe_edit_message("🌷 ТВОЙ САД 🌷", call.message.chat.id, call.message.message_id,
                                          garden_actions(user_id), 'Markdown')
                    else:
                        stage = plant['stage']
                        total_stages = len(plant_data['stages'])
                        progress = int((stage + 1) / total_stages * 100)
                        bot.answer_callback_query(call.id, f"🌱 Ещё не созрело! Прогресс: {progress}%", show_alert=True)

        # --- СКУПЩИК ---
        elif data == 'buyer':
            plants_on_beds = get_plants_on_beds(user_id)
            total_value = 0
            ready_plants = []

            for bed, plant in plants_on_beds.items():
                if plant['name'] in PLANTS:
                    plant_data = PLANTS[plant['name']]
                    if plant['stage'] == len(plant_data['stages']) - 1:
                        ready_plants.append((bed, plant['name'], plant_data['sell_price']))
                        total_value += plant_data['sell_price']

            if ready_plants:
                keyboard = InlineKeyboardMarkup()
                keyboard.add(InlineKeyboardButton(f"💰 ПРОДАТЬ ВСЁ ЗА {total_value}🌸", callback_data='sell_all'))
                keyboard.add(InlineKeyboardButton("🔙 НАЗАД", callback_data='back_to_menu'))

                safe_edit_message(f"💰 СКУПЩИК 💰\n\nОбщая стоимость: {total_value}🌸\nПродать всё?",
                                  call.message.chat.id, call.message.message_id,
                                  keyboard, 'Markdown')
            else:
                bot.answer_callback_query(call.id, "⚠️ Нет спелых растений!", show_alert=True)

        elif data == 'sell_all':
            plants_on_beds = get_plants_on_beds(user_id)
            total = 0
            beds_to_delete = []

            for bed, plant in plants_on_beds.items():
                if plant['name'] in PLANTS and plant['stage'] == len(PLANTS[plant['name']]['stages']) - 1:
                    total += PLANTS[plant['name']]['sell_price']
                    beds_to_delete.append(bed)

            for bed in beds_to_delete:
                delete_plant(user_id, bed)
            if len(beds_to_delete) > 0:
                increment_harvests(user_id)
            update_petals(user_id, total)

            bot.answer_callback_query(call.id, f"💰 Продано на {total}🌸!", show_alert=True)
            safe_edit_message("🌿 ГЛАВНОЕ МЕНЮ 🌿", call.message.chat.id, call.message.message_id,
                              main_menu(), 'Markdown')

        # --- ПОКУПКА ГРЯДКИ ---
        elif data == 'buy_bed':
            beds_count = user[3]
            cost = 150 * beds_count

            if user[2] >= cost:
                update_petals(user_id, -cost)
                update_beds_count(user_id, beds_count + 1)
                bot.answer_callback_query(call.id, f"🏡 Новая грядка! Теперь {beds_count + 1}.", show_alert=True)
                safe_edit_message("🌿 ГЛАВНОЕ МЕНЮ 🌿", call.message.chat.id, call.message.message_id,
                                  main_menu(), 'Markdown')
            else:
                bot.answer_callback_query(call.id, f"❌ Нужно {cost}🌸, у тебя {user[2]}🌸", show_alert=True)

        # --- ЕЖЕДНЕВНЫЙ БОНУС ---
        elif data == 'daily_bonus':
            now = time.time()
            last_daily = user[4]
            if now - last_daily > 86400:
                bonus = random.randint(50, 150)
                update_petals(user_id, bonus)
                update_last_daily(user_id, now)
                bot.answer_callback_query(call.id, f"🎁 +{bonus}🌸! Заходи завтра!", show_alert=True)
            else:
                hours_left = int((86400 - (now - last_daily)) / 3600)
                bot.answer_callback_query(call.id, f"⏰ Бонус через {hours_left} ч", show_alert=True)

        # --- СТАТИСТИКА ---
        elif data == 'stats':
            plants_on_beds = get_plants_on_beds(user_id)
            total_plants = len(plants_on_beds)
            ready_plants = 0

            for plant in plants_on_beds.values():
                if plant['name'] in PLANTS:
                    if plant['stage'] == len(PLANTS[plant['name']]['stages']) - 1:
                        ready_plants += 1

            stats_text = (
                f"📊 **СТАТИСТИКА** 📊\n\n"
                f"💰 Лепестков: {user[2]}🌸\n"
                f"🏡 Грядок: {user[3]}\n"
                f"🌱 Растёт: {total_plants}\n"
                f"✅ Созрело: {ready_plants}\n"
                f"📈 Собрано: {user[5]}\n"
                f"💧 Поливов: {user[6]}"
            )

            safe_edit_message(stats_text, call.message.chat.id, call.message.message_id,
                              main_menu(), 'Markdown')

        # --- УДАЛЕНИЕ ---
        elif data.startswith('remove_'):
            bed_index = int(data.split('_')[1])
            delete_plant(user_id, bed_index)
            bot.answer_callback_query(call.id, "✅ Удалено!", show_alert=False)
            safe_edit_message("🌷 ТВОЙ САД 🌷", call.message.chat.id, call.message.message_id,
                              garden_actions(user_id), 'Markdown')

    except Exception as e:
        print(f"Ошибка: {e}")
        bot.answer_callback_query(call.id, "⚠️ Ошибка, попробуйте снова", show_alert=True)


# --- ЗАПУСК БОТА ---
if __name__ == '__main__':
    print("=" * 50)
    print("🌿 САДОВЫЙ БОТ ЗАПУЩЕН! 🌿")
    print("=" * 50)
    print(f"✅ Бот активен")
    print(f"📊 Растений: {len(PLANTS)}")
    print("=" * 50)

    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=10)
        except Exception as e:
            print(f"Ошибка: {e}")
            print("Перезапуск через 5 секунд...")
            time.sleep(5)