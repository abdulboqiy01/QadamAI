"""Тексты бота: (uz, ru, en)."""

TEXTS = {
    'courses': ('📚 Mening kurslarim', '📚 Мои курсы', '📚 My Courses'),
    'progress': ('📊 Mening natijalarim', '📊 Мой прогресс', '📊 My Progress'),
    'my_profile': ('👤 Mening profilim', '👤 Мой профиль', '👤 My Profile'),
    'goal': ('🎯 Kunlik maqsadim', '🎯 Моя цель', '🎯 My Goal'),
    'badges': ('🏆 Yutuqlar', '🏆 Достижения', '🏆 Achievements'),
    'mentor': ('🤖 AI ustoz', '🤖 AI-наставник', '🤖 AI Mentor'),
    'streak': ('🔥 O‘qish seriyam', '🔥 Моя серия', '🔥 My Streak'),
    'explore': ('Kurslarni ko‘rish', 'Посмотреть курсы', 'Explore courses'),
    'empty_courses': ('Hali kurs tanlamadingiz.', 'Вы ещё не выбрали курс.', 'You haven’t enrolled in any courses yet.'),
    'stats': ('{xp} XP · Daraja {level}', '{xp} XP · Уровень {level}', '{xp} XP · Level {level}'),
    'lessons_done': ('Tugallangan darslar', 'Завершено уроков', 'Lessons completed'),
    'joined': ('Ro‘yxatdan o‘tgan sana', 'Дата регистрации', 'Joined'),
    'lang_label': ('🌐 Til', '🌐 Язык', '🌐 Language'),
    'memory_label': ('🧠 Xotira', '🧠 Память', '🧠 Memory'),
    'account_label': ('Hisob sozlamalari', 'Настройки аккаунта', 'Account settings'),
    'notify_label': ('🔔 Bildirishnomalar', '🔔 Уведомления', '🔔 Notifications'),
    'series': ('Hozir: {current} kun · Rekord: {best} kun', 'Сейчас: {current} дн. · Рекорд: {best} дн.', 'Current: {current} days · Best: {best} days'),
    'goal_today': ('Bugungi darslar: {count}/{goal}', 'Уроков сегодня: {count}/{goal}', 'Lessons today: {count}/{goal}'),
    'goal_edit': ('Maqsadni o‘zgartirish', 'Изменить цель', 'Manage goal'),
    'goal_ok': ('✅ Bajarildi', '✅ Выполнено', '✅ Complete'),
    'goal_more': ('Qoldi: {n}', 'Осталось: {n}', 'Remaining: {n}'),
    'unlocked': ('Ochildi', 'Открыто', 'Unlocked'),
    'next_page': ('Keyingi →', 'Далее →', 'Next →'),
    'weekly_off': ('Hisobotni o‘chirish', 'Отключить отчёт', 'Disable report'),
    'course_english': ('Ingliz tili', 'Английский язык', 'English'),
    'course_security': ('Kiberxavfsizlik', 'Кибербезопасность', 'Cybersecurity'),
    'weekly': ('Haftalik hisobot · Du 09:00','Отчёт за неделю · Пн 09:00','Weekly report · Mon 09:00'),
    'extra': ('Savolni fayl izohida yoki faylga javob sifatida yozing.', 'Задайте вопрос в подписи или ответьте на сообщение с файлом.', 'Ask in the caption or reply directly to the uploaded file.'),
    'confirm_delete': ('O‘chirishni tasdiqlang', 'Подтвердите удаление', 'Confirm deletion'),
    'edit': ('Yangi matn', 'Новый текст', 'New text'),
    'jobs': ('Jonli vakansiya qidiruvi ulanmagan. CV yoki qidiruv rejasi bilan yordam beraman.', 'Поиск вакансий не подключён. Могу помочь с резюме или планом поиска.', 'Live job search is unavailable. I can help with a CV or search strategy.'),
    'file_error': ('Faylni o‘qib bo‘lmadi.', 'Не удалось обработать файл.', 'Could not process the file.'),
    'profile': ('Til /language\nVaqt mintaqasi /timezone\nXotira /memory', 'Язык /language\nЧасовой пояс /timezone\nПамять /memory', 'Language /language\nTime zone /timezone\nMemory /memory'),
    'search': ('/favorites so‘z', '/favorites слово', '/favorites keyword'),
    'empty': ('Hozircha bo‘sh', 'Пока пусто', 'Nothing here yet'),
    'help_label': ('❓ Yordam', '❓ Помощь', '❓ Help'),
    'settings': ('⚙️ Sozlamalar', '⚙️ Настройки', '⚙️ Settings'),
    'favorites': ('⭐ Tanlanganlar', '⭐ Избранное', '⭐ Favorites'),
    'reminders': ('⏰ Eslatmalar', '⏰ Напоминания', '⏰ Reminders'),
    'goals': ('🎯 Maqsadlar', '🎯 Цели', '🎯 Goals'),
    'history': ('📚 Tarix', '📚 История', '📚 History'),
    'new': ('💬 Yangi suhbat', '💬 Новый чат', '💬 New Chat'),
    'forming': ('✨ Javob tayyorlayapti...', '✨ Формирует ответ...', '✨ Preparing your answer...'),
    'typing': ('⌨️ Yozyapti...', '⌨️ Печатает...', '⌨️ Typing...'),
    'first_language': (
        '🌍 QadamAI’ga xush kelibsiz!\n\nDavom etish uchun tilni tanlang.',
        '🌍 Добро пожаловать в QadamAI!\n\nВыберите язык, чтобы продолжить.',
        '🌍 Welcome to QadamAI!\n\nChoose your preferred language to continue.',
    ),
    'learn': ('🚀 O‘qishni boshlash', '🚀 Открыть обучение', '🚀 Open Learning'),
    'welcome': (
        '''🌍 QadamAI’ga xush kelibsiz!

Men QadamAI — sun’iy intellekt yordamida bilim olishingizga ko‘maklashadigan shaxsiy ustozingizman. Darajangizni aniqlang va o‘zingizga mos darsdan boshlang.

Yo‘nalishni tanlang:
🐍 Python — ilk dasturingizni yozing va kodni ishga tushiring.
🌐 Frontend — HTML, CSS va JavaScript yordamida veb-sahifalar yarating.
🇬🇧 Ingliz tili — yangi so‘zlarni o‘rganing va muloqotda qo‘llang.
🛡 Kiberxavfsizlik — firibgarlikni aniqlashni va hisoblaringizni himoya qilishni o‘rganing.

Qisqa darslarni o‘ting, mashqlarni bajaring va javoblaringizni tekshiring. Qiyinchilik tug‘ilsa, AI ustoz xatolaringizni tushuntiradi va yo‘l ko‘rsatadi. Kunlik vazifalarni bajaring, XP ballari va yutuqlarni qo‘lga kiriting. Natijalaringiz saqlanadi.

Bugun bitta darsdan boshlang. Har bir qadam sizni maqsadingizga yaqinlashtiradi!''',
        '''🌍 Добро пожаловать в QadamAI!

Я QadamAI, ваш персональный ИИ-наставник. Пройдите короткий тест, чтобы определить свой уровень и начать с подходящего урока.

Выберите направление:
🐍 Python — напишите и запустите свою первую программу.
🌐 Frontend — создавайте веб-страницы с помощью HTML, CSS и JavaScript.
🇬🇧 Английский язык — учите новые слова и применяйте их в общении.
🛡 Кибербезопасность — научитесь распознавать обман и защищать свои аккаунты.

Проходите короткие уроки, выполняйте практические задания и проверяйте ответы. Если что-то не получается, ИИ-наставник объяснит ошибку и даст подсказку. Выполняйте ежедневные задания, зарабатывайте XP и открывайте достижения. Прогресс сохраняется.

Начните сегодня с одного урока. Каждый шаг приближает вас к цели!''',
        '''🌍 Welcome to QadamAI!

I’m QadamAI, your personal AI tutor. Take a short placement quiz to find the right lesson for your level.

Choose your learning path:
🐍 Python — write and run your first program.
🌐 Frontend — build web pages with HTML, CSS and JavaScript.
🇬🇧 English — learn new words and use them in conversation.
🛡 Cybersecurity — learn to spot scams and protect your accounts.

Work through short lessons, try hands-on exercises and check your answers. When you get stuck, your AI tutor can explain a mistake and give you a hint. Complete daily challenges, earn XP and unlock achievements. Your progress is saved as you go.

Start with one lesson today. Every step brings you closer to your goal!''',
    ),
    'help': ('/assistants — yordamchilar\n/new — yangi suhbat\n/plan maqsad — reja tuzish\n/plans — rejalar\n/tasks — vazifalar\n/remind YYYY-MM-DD HH:MM matn [daily|weekly|monthly]\n/reminders — eslatmalar\n/memory — xotira\n/remember matn — eslab qolish\n/language — til\n/timezone Asia/Tashkent — vaqt mintaqasi', '/assistants — помощники\n/new — новый диалог\n/plan цель — составить план\n/plans — планы\n/tasks — задачи\n/remind ГГГГ-ММ-ДД ЧЧ:ММ текст [daily|weekly|monthly]\n/reminders — напоминания\n/memory — память\n/remember текст — запомнить\n/language — язык\n/timezone Asia/Tashkent — часовой пояс', '/assistants\n/new — new chat\n/plan goal — create a plan\n/plans\n/tasks\n/remind YYYY-MM-DD HH:MM text [daily|weekly|monthly]\n/reminders\n/memory\n/remember text\n/language\n/timezone Asia/Tashkent'),
    'choose_assistant': ('Yordamchini tanlang:', 'Выберите помощника:', 'Choose an assistant:'),
    'selected': ('Tanlandi: {name}. Savolingizni yozing.', 'Выбран помощник: {name}. Напишите, чем помочь.', 'Selected: {name}. How can I help?'),
    'new_chat': ('Yangi suhbat boshlandi.', 'Начат новый диалог.', 'New chat started.'),
    'choose_language': ('Tilni tanlang:', 'Выберите язык:', 'Choose a language:'),
    'auto': ('Avtomatik', 'Автоматически', 'Automatic'),
    'saved': ('Saqlandi.', 'Сохранено.', 'Saved.'),
    'open_app': ('Mini Appni ochish', 'Открыть Mini App', 'Open Mini App'),
    'no_app': ('Mini App hali sozlanmagan.', 'Mini App пока не настроен (нужен HTTPS-адрес).', 'Mini App is not configured yet.'),
    'thinking': ('🧠 AI o‘ylayapti...', '🧠 AI думает...', '🧠 AI is thinking...'),
    'plan_usage': ('Maqsadni yozing: /plan Chet elda universitetga kirish', 'Напишите цель: /plan Поступить в университет за границей', 'Write your goal: /plan Get into a university abroad'),
    'planning': ('Reja tuzyapman…', 'Составляю план…', 'Building your plan…'),
    'questions': ('Bir nechta savol (javobni bitta xabarda yozing, bekor qilish: /cancel):', 'Несколько уточнений (ответьте одним сообщением, отмена: /cancel):', 'A few questions (answer in one message, /cancel to stop):'),
    'draft_note': ('Bu AI taklifi. Tekshiring va tasdiqlang.', 'Это предложение AI. Проверьте и подтвердите.', 'This is an AI proposal. Review and confirm.'),
    'verify': ('Rasmiy manbada tekshiring:', 'Проверьте в официальных источниках:', 'Verify officially:'),
    'assumptions': ('Taxminlar:', 'Допущения:', 'Assumptions:'),
    'confirm': ('✅ Saqlash', '✅ Сохранить', '✅ Save'),
    'discard': ('✖️ Bekor qilish', '✖️ Отменить', '✖️ Discard'),
    'plan_saved': ('Reja saqlandi. /plans', 'План сохранён. /plans', 'Plan saved. /plans'),
    'cancelled': ('Bekor qilindi.', 'Отменено.', 'Cancelled.'),
    'no_plans': ("Rejalar yo'q. /plan bilan yarating.", 'Планов нет. Создайте: /plan', 'No plans yet. Use /plan.'),
    'your_plans': ('Rejalaringiz:', 'Ваши планы:', 'Your plans:'),
    'rebuild_hint': ('Rejani yangilash', 'Обновить план', 'Revise plan'),
    'no_tasks': ("Ochiq vazifalar yo'q.", 'Открытых задач нет.', 'No open tasks.'),
    'your_tasks': ('Vazifalar (bajarilganini bosing):', 'Задачи (нажмите, чтобы отметить выполненной):', 'Tasks (tap to mark done):'),
    'remind_usage': ('Format: /remind 2027-01-15 09:00 Hujjat topshirish', 'Формат: /remind 2027-01-15 09:00 Подать документы', 'Format: /remind 2027-01-15 09:00 Submit documents'),
    'reminder_saved': ('Eslatma: {when}', 'Напомню: {when}', 'Reminder set: {when}'),
    'no_reminders': ("Eslatmalar yo'q.", 'Напоминаний нет.', 'No reminders.'),
    'your_reminders': ('Eslatmalar · ✖️ o‘chirish', 'Напоминания · ✖️ удалить', 'Reminders · ✖️ delete'),
    'tz_usage': ('Hozirgi mintaqa: {tz}. Misol: /timezone Asia/Tashkent', 'Текущий пояс: {tz}. Пример: /timezone Asia/Tashkent', 'Current zone: {tz}. Example: /timezone Asia/Tashkent'),
    'memory_off': ("Xotira o'chirilgan. Yoqsangiz, siz qo'shgan ma'lumotlar javoblarda ishlatiladi.", 'Память выключена. Если включить, добавленные вами сведения будут учитываться в ответах.', 'Memory is off. If enabled, facts you add are used in answers.'),
    'memory_on': ("Xotira yoqilgan. O'chirish uchun yozuvni bosing.", 'Память включена. Нажмите на запись, чтобы удалить.', 'Memory is on. Tap an item to delete it.'),
    'enable': ('Yoqish', 'Включить', 'Enable'),
    'disable': ("O'chirib qo'yish", 'Выключить', 'Disable'),
    'delete_all': ("Hammasini o'chirish", 'Удалить всё', 'Delete all'),
    'remember_usage': ("Misol: /remember Men dasturlashni o'rganyapman", 'Пример: /remember Я учу программирование', 'Example: /remember I am learning to code'),
    'text_only': ('PDF, DOCX, TXT, JPEG, PNG yoki ovozli xabar yuboring (8 MB gacha).', 'Пришлите PDF, DOCX, TXT, JPEG, PNG или голосовое сообщение до 8 МБ.', 'Send PDF, DOCX, TXT, JPEG, PNG or voice up to 8 MB.'),
    'unknown_command': ("Noma'lum buyruq. /help", 'Неизвестная команда. /help', 'Unknown command. /help'),
    'internal_error': ("Xatolik yuz berdi. Keyinroq urinib ko'ring.", 'Произошла ошибка. Попробуйте позже.', 'Something went wrong. Try again later.'),
}

ERRORS = {
    'reminder_limit': ('200 ta eslatma chegarasi.','Лимит в 200 напоминаний.','Limit of 200 active reminders.'),
    'memory_limit': ('Xotira to‘ldi.','Память заполнена.','Memory is full.'),
    'search_failed': ('Manbalarni tekshirib bo‘lmadi.','Не удалось проверить источники.','Could not verify sources.'),
    'assistant_not_found': ('/new orqali qayta boshlang.','Начните заново через /new.','Please start again with /new.'),
    'rate_limited': ("Juda ko'p so'rov. Biroz kuting.", 'Слишком много запросов. Подождите немного.', 'Too many requests. Please wait.'),
    'ai_rate_limited': ("AI band. Bir daqiqadan so'ng urinib ko'ring.", 'Достигнут лимит AI. Попробуйте через минуту.', 'AI limit reached. Try again in a minute.'),
    'ai_timeout': ("AI javob bermadi. Qayta urinib ko'ring.", 'AI не ответил вовремя. Повторите.', 'AI timed out. Try again.'),
    'ai_blocked': ("Bu so'rovga javob bera olmayman.", 'Не могу ответить на этот запрос.', "I can't answer that request."),
    'ai_unavailable': ('AI xizmati vaqtincha ishlamayapti.', 'Сервис AI временно недоступен.', 'AI service is temporarily unavailable.'),
    'ai_bad_response': ("AI noto'g'ri javob qaytardi. Qayta urinib ko'ring.", 'AI вернул некорректный ответ. Повторите.', 'AI returned an invalid answer. Try again.'),
    'ai_not_configured': ('AI sozlanmagan.', 'AI не настроен: проверьте ключ и модель.', 'AI is not configured.'),
    'memory_sensitive': ("Parol, karta yoki hujjat ma'lumotlarini saqlamayman.", 'Пароли, карты и данные документов я не сохраняю.', "I don't store passwords, card or document data."),
    'memory_consent_required': ('Avval /memory orqali xotirani yoqing.', 'Сначала включите память: /memory', 'Enable memory first: /memory'),
    'reminder_in_past': ("Vaqt o'tib ketgan.", 'Это время уже прошло.', 'That time is in the past.'),
    'not_found': ('Topilmadi.', 'Не найдено.', 'Not found.'),
    'draft_not_ready': ('Qoralama allaqachon ishlatilgan.', 'Черновик уже обработан.', 'Draft already processed.'),
    'invalid_input': ("Noto'g'ri ma'lumot.", 'Некорректные данные.', 'Invalid input.'),
}

_INDEX = {"uz": 0, "ru": 1, "en": 2}


def t(key: str, lang: str, **kwargs) -> str:
    values = TEXTS[key]
    text = values[_INDEX.get(lang, 2)] or values[2]
    return text.format(**kwargs) if kwargs else text


def error_text(code: str, lang: str) -> str:
    return ERRORS.get(code, TEXTS["internal_error"])[_INDEX.get(lang, 2)]
