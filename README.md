# 📊 Channel Monitor Bot

Бот отслеживает Telegram каналы и присылает топ постов по реакциям, репостам и просмотрам.

---

## Что нужно получить перед запуском

### 1. Telegram Bot Token — от @BotFather (уже знаешь как)

### 2. TG_API_ID и TG_API_HASH — от my.telegram.org
1. Зайди на https://my.telegram.org
2. Войди через свой номер телефона
3. Нажми "API development tools"
4. Заполни форму (любое название приложения)
5. Получишь api_id (число) и api_hash (строка)

### 3. OWNER_ID — твой Telegram user_id
Напиши боту @userinfobot — он пришлёт твой id

---

## Установка

```bash
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

## Файл .env

```
TELEGRAM_BOT_TOKEN=токен_от_botfather
TG_API_ID=12345678
TG_API_HASH=abcdef1234567890abcdef1234567890
TG_PHONE=+79991234567
OWNER_ID=123456789
```

## Запуск

```bash
.\venv\Scripts\python.exe bot.py
```

При первом запуске в терминале появится:
```
Enter code: 
```
Введи код из Telegram — больше он не понадобится.

---

## Команды бота

- `/add @channel` — добавить канал
- `/remove @channel` — удалить канал
- `/list` — список каналов
- `/top` — топ за последние 7 дней прямо сейчас
- `/topmonth` — топ за 30 дней

Автоматически: каждый понедельник и 1-го числа месяца в 9:00
