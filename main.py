import telebot
from telebot import types
from request import gpt_request
import pickle
import os
from mathgenerator import mathgen
import random
from config import main_menu, admin_menu, question_menu, lessons, test, knowledge_base

# Инициализация бота
bot = telebot.TeleBot(open('api.txt').read())

def giga(message):
    bot.send_message(message.chat.id, gpt_request(message.text))
    return

# Глобальные переменные
user_progres = {}
math_levels = [[1, 2], [3, 4], [5, 6]]
questions = []
admin_id = ['1213146244']

# Функции работы с данными
def load_user_data():
    if os.path.exists('user_data.pkl'):
        with open('user_data.pkl', 'rb') as f:
            return pickle.load(f)
    return {}

def save_user_data(data):
    with open('user_data.pkl', 'wb') as f:
        pickle.dump(data, f)

def is_user_registered(user_id):
    return str(user_id) in load_user_data()

# Основные функции бота
def show_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(text) for text in main_menu.values()]
    markup.add(*buttons)
    bot.send_message(message.chat.id, "Главное меню:", reply_markup=markup)

def show_question_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(text) for text in question_menu.values()]
    markup.add(*buttons)
    bot.send_message(message.chat.id, "Меню вопросов и обучения:", reply_markup=markup)

def math_game(message):
    if message.text == 'Меню':
        show_menu(message)
        return

    user_id = str(message.from_user.id)
    user_progres[user_id] = [0, 0, '']
    
    user_data = load_user_data()
    if 'level_math' not in user_data[user_id]:
        user_data[user_id]['level_math'] = 0
    
    level_math = user_data[user_id]['level_math']
    problem, answer = mathgen.genById(random.choice(math_levels[level_math]))
    problem = problem.replace(r'\cdot', '*').replace('$', '')
    answer = answer.replace('$', '')

    markup = types.InlineKeyboardMarkup()
    corr = random.randint(0, 3)
    
    for i in range(4):
        if i == corr:
            text = answer
        else:
            _, fake = mathgen.genById(random.choice(math_levels[level_math]))
            text = fake.replace('$', '')
        
        markup.add(types.InlineKeyboardButton(
            text=text,
            callback_data=f'math_{i}{corr}{problem}'
        ))
    
    msg = bot.send_message(user_id, f'Решите пример: {problem}', reply_markup=markup)
    user_progres[user_id][2] = msg.message_id

def lesson_selection(message):
    if message.text == 'Меню':
        show_menu(message)
        return

    lesson = message.text
    if lesson not in lessons:
        bot.send_message(message.chat.id, 'Урок не найден')
        return

    try:
        send_materials(message, lessons[lesson])
        bot.send_message(message.chat.id, f'Файлы урока "{lesson}" успешно отправлены')
    except Exception as e:
        bot.send_message(message.chat.id, f'Ошибка: {str(e)}')
    
    show_menu(message)

def send_materials(message, folder_path):
    if not os.path.exists(folder_path):
        bot.send_message(message.from_user.id, "Материалы урока не найдены")
        return
    
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        
        try:
            if filename.endswith('.txt'):
                with open(file_path, 'r', encoding='utf-8') as file:
                    bot.send_message(message.from_user.id, f"Текст урока:\n{file.read()}")
            elif filename.endswith(('.jpg', '.jpeg', '.png')):
                with open(file_path, 'rb') as photo:
                    bot.send_photo(message.from_user.id, photo)
            elif filename.endswith(('.mp4', '.mov')):
                with open(file_path, 'rb') as video:
                    bot.send_video(message.from_user.id, video)
            elif filename.endswith('.pdf'):
                with open(file_path, 'rb') as pdf:
                    bot.send_document(message.from_user.id, pdf, caption='Учебный файл')
            elif filename.endswith('.mp3'):
                with open(file_path, 'rb') as audio:
                    bot.send_audio(message.from_user.id, audio)
        except Exception as e:
            bot.send_message(message.from_user.id, f"Ошибка при отправке файла {filename}: {str(e)}")

def test_mode(message):
    if message.text == 'Меню':
        show_menu(message)
        return
    
    global questions, user_progres
    user_id = str(message.from_user.id)
    user_progres[user_id] = [0, 0, '']

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add('Меню')

    try:
        lesson_num = int(message.text)
        lesson_name = list(lessons.keys())[lesson_num-1]
    except (ValueError, IndexError):
        bot.send_message(user_id, 'Неверный номер урока')
        show_menu(message)
        return
    
    bot.send_message(user_id, f'Начинается тест по уроку "{lesson_name}"', reply_markup=markup)
    
    try:
        with open(f'test_{lesson_num}.txt', 'r', encoding='utf-8') as f:
            questions = f.readlines()
    except Exception as e:
        bot.send_message(user_id, f'Ошибка чтения файла: {str(e)}')
        show_menu(message)
        return

    send_question(message, questions[user_progres[user_id][0]])

def send_question(message, question):
    markup = types.InlineKeyboardMarkup()
    parts = question.strip().split('_')
    user_id = str(message.from_user.id)

    for i, answer in enumerate(parts[1:-1]):
        btn = types.InlineKeyboardButton(
            text=answer,
            callback_data=f'answer_{user_progres[user_id][0]}{i}{parts[-1]}'
        )
        markup.add(btn)
    
    msg = bot.send_message(
        user_id,
        f'{user_progres[user_id][0]+1}. Вопрос: {parts[0]}',
        reply_markup=markup
    )
    user_progres[user_id][2] = msg.message_id

@bot.callback_query_handler(func=lambda call: call.data.startswith("answer_"))
def handle_answer(call):
    data_parts = call.data.split('_')
    if len(data_parts) != 4:
        return
        
    _, ques, answ, corr = data_parts
    user_id = str(call.from_user.id)

    bot.edit_message_text(
        chat_id=user_id,
        message_id=user_progres[user_id][2],
        text=f'{int(ques)+1}. Вопрос\nВы выбрали ответ №{int(answ)+1}',
        reply_markup=None
    )

    user_progres[user_id][0] += 1

    if int(answ) == int(corr):
        user_progres[user_id][1] += 1

    if user_progres[user_id][0] < len(questions):
        bot.send_message(user_id, 'Следующий вопрос')
        send_question(call.message, questions[user_progres[user_id][0]])
    else:
        score = (user_progres[user_id][1] / len(questions)) * 100
        bot.send_message(user_id, f'Тест завершён! Правильных ответов: {user_progres[user_id][1]} из {len(questions)}')
        
        user_data = load_user_data()
        if score >= 60:
            user_data[user_id]['level'] = user_data.get(user_id, {}).get('level', 0) + 1
            bot.send_message(user_id, 'Вы прошли тест! Уровень повышен.')
        else:
            bot.send_message(user_id, 'Вы не прошли тест. Попробуйте ещё раз!')
        
        save_user_data(user_data)
        show_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data.startswith("math_"))
def math_answer(call):
    data_parts = call.data.split('_')
    if len(data_parts) != 4:
        return
        
    _, answ, corr, problem = data_parts
    user_id = str(call.from_user.id)

    bot.edit_message_text(
        chat_id=user_id,
        message_id=user_progres[user_id][2],
        text=f'Пример {problem}\nВаш ответ №{int(answ)+1}',
        reply_markup=None
    )

    user_data = load_user_data()
    if int(corr) == int(answ):
        user_data[user_id]['score_math'] = user_data.get(user_id, {}).get('score_math', 0) + 1
        if user_data[user_id]['score_math'] >= 5:
            if user_data.get(user_id, {}).get('level_math', 0) < 2:
                user_data[user_id]['level_math'] = user_data[user_id].get('level_math', 0) + 1
            user_data[user_id]['score_math'] = 0
        save_user_data(user_data)
        bot.send_message(user_id, '✅ Правильно!')
    else:
        bot.send_message(user_id, '❌ Неправильно')

    msg = bot.send_message(
        user_id,
        f'Продолжить? Очки: {user_data[user_id].get("score_math", 0)}, Уровень: {user_data[user_id].get("level_math", 0)}',
        reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("Меню", "Продолжить")
    )
    bot.register_next_step_handler(msg, math_game)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, 'Привет! Я учебный бот 🤖')

    if is_user_registered(message.from_user.id):
        bot.send_message(message.chat.id, '✅ Вы уже зарегистрированы!')
    
        if str(message.from_user.id) in admin_id:
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
            buttons = [types.KeyboardButton(text) for text in admin_menu.values()]
            markup.add(*buttons)
            bot.send_message(message.chat.id, "Вы АДМИНИСТРАТОР, выберите действие:", reply_markup=markup)
        else:
            show_menu(message)
    else:
        bot.send_message(message.chat.id, '📝 Вам необходимо зарегистрироваться')
        register_menu(message)

@bot.message_handler(commands=['register'])
def register_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_phone = types.KeyboardButton('📱 Отправить номер телефона', request_contact=True)
    markup.add(btn_phone)

    bot.send_message(
        message.chat.id, 
        '📝 Просьба пройти регистрацию.\n\n'
        '1. Отправьте номер телефона\n' 
        '2. Введите ФИО',
        reply_markup=markup
    )

@bot.message_handler(content_types=['contact'])
def handle_contact(message):
    user_id = str(message.from_user.id)
    phone = message.contact.phone_number
    user_data = load_user_data()

    if user_id not in user_data:
        user_data[user_id] = {}

    user_data[user_id]['phone'] = phone
    user_data[user_id]['level_math'] = 0
    user_data[user_id]['score_math'] = 0
    user_data[user_id]['level'] = 0

    save_user_data(user_data)
    bot.send_message(message.chat.id, '✅ Регистрация завершена!')
    show_menu(message)

@bot.message_handler(func=lambda message: True)
def handle_buttons(message):
    if message.text == 'Расписание 📆':
        try:
            with open('Расписание.jpg', 'rb') as ph:
                bot.send_photo(message.chat.id, ph, 'Расписание 📆')
        except Exception:
            url = 'https://example.com/schedule.jpg'  # Замените на реальный URL
            bot.send_photo(message.chat.id, url, 'Расписание 📆')

    elif message.text == 'ДЗ 📝':
        try:
            with open('Домашнее задание.pdf', 'rb') as doc:
                bot.send_document(
                    message.chat.id,
                    doc, 
                    caption='📝 Домашнее задание',
                    visible_file_name='Домашнее задание.pdf'
                )
        except Exception:
            bot.reply_to(message, 'Файл с ДЗ недоступен')

    elif message.text.lower() == 'привет':
        bot.reply_to(message, 'Привет-привет! 😊 Чем могу помочь?')

    elif message.text == 'Информация о школе 🏫':
        try:
            inline_markup = types.InlineKeyboardMarkup()
            btn_site = types.InlineKeyboardButton(
                text='Официальный сайт школы',
                url='https://sch1238.mskobr.ru/'
            )
            inline_markup.add(btn_site)
            bot.send_message(
                message.chat.id,
                knowledge_base['о школе'],
                reply_markup=inline_markup
            )
        except Exception as e:
            bot.reply_to(message, f'Ошибка: {e}')

    elif message.text == 'Успеваемость📊':
        try:
            inline_markup = types.InlineKeyboardMarkup()
            btn_mesh = types.InlineKeyboardButton(
                text='МЭШ (Московская электронная школа)',
                url='https://dnevnik.mos.ru'
            )
            inline_markup.add(btn_mesh)
            bot.send_message(
                message.chat.id,
                'Электронный дневник:',
                reply_markup=inline_markup
            )
        except Exception as e:
            bot.reply_to(message, f'Ошибка: {e}')

    elif message.text == 'Фото 📷':
        try:
            with open('name_file.jpg', 'rb') as ph:
                bot.send_photo(message.chat.id, ph, '📸 Ваше последнее фото')
        except Exception:
            bot.reply_to(message, '❌ Фото не найдено')

    
    elif message.text == 'Вопрос GigaChat🌐🤖':
        msg = bot.reply_to(message, '💡 Напишите текст запроса для языковой модели:')
        bot.register_next_step_handler(msg, giga)

    elif message.text == 'Общие вопросы ❓':
        bot.reply_to(message, 'Вы можете задать любой вопрос, связанный со школой. Вот некоторые популярные темы:')
        show_question_menu(message)

    elif message.text in ['О школе', 'Поступление', 'Столовая']:
        if message.text == 'О школе':
            response = knowledge_base['о школе']
        elif message.text == 'Поступление':
            response = knowledge_base['поступление']
        elif message.text == 'Столовая':
            response = knowledge_base['столовая']
        
        bot.send_message(message.chat.id, response)

    elif message.text == 'Игра в математику▶️':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("Меню", "Начать!")
        msg = bot.send_message(
            message.chat.id,
            "Добро пожаловать в математический квиз!\nНажмите 'Начать!' для старта",
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, math_game)

    elif message.text == "Начать обучение 📚":
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        level = user_data.get(user_id, {}).get('level', 0)
        
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add('Меню')
        
        available_lessons = list(lessons.keys())[:level+1]
        for lesson in available_lessons:
            markup.add(types.KeyboardButton(lesson))
        
        msg = bot.send_message(
            user_id, 
            'Выберите урок для изучения:', 
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, lesson_selection)

    elif message.text == 'Начать тестирование 🔍':
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        level = user_data.get(user_id, {}).get('level', 0)
        
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        for i in range(1, level+2):
            markup.add(f'{i}')
        markup.add('Меню')
        
        msg = bot.send_message(
            user_id,
            "Выберите номер теста для прохождения:",
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, test_mode)

    elif message.text == 'Меню':
        show_menu(message)

    elif message.text == 'Назад ↩️':
        show_menu(message)

    elif message.text == 'Показать пользователей' and str(message.from_user.id) in admin_id:
        user_data = load_user_data()
        for user_id, data in user_data.items():
            bot.send_message(
                message.from_user.id,
                f'ID: {user_id}\nТелефон: {data.get("phone", "нет")}\nУровень: {data.get("level", 0)}'
            )
        bot.send_message(
            message.from_user.id,
            f'Всего пользователей: {len(user_data)}'
        )

    elif message.text == 'Удалить всех пользователей' and str(message.from_user.id) in admin_id:
        if os.path.exists('user_data.pkl'):
            os.remove('user_data.pkl')
            save_user_data({})
            bot.send_message(message.from_user.id, 'Все данные пользователей удалены!')
            register_menu(message)
        else:
            bot.send_message(message.from_user.id, 'Файл с данными не найден')

    else:
        question = message.text.lower()
        found = False
        for key in knowledge_base:
            if key in question:
                bot.send_message(message.chat.id, knowledge_base[key])
                found = True
                break
        
        if not found:
            bot.send_message(
                message.chat.id,
                '❌ Извините, я не понял ваш вопрос. Попробуйте выбрать одну из предложенных тем.',
                reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add(*question_menu.values())
            )

@bot.message_handler(content_types=['photo'])
def handle_photos(message):
    try:
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        with open('name_file.jpg', 'wb') as new_file:
            new_file.write(downloaded_file)
        
        bot.reply_to(message, '✅ Фото сохранено!')
    except Exception as e:
        bot.reply_to(message, f'❌ Ошибка при сохранении фото: {str(e)}')

if __name__ == '__main__':
    print("🤖 Бот запущен и готов к работе...")
    bot.polling(none_stop=True)