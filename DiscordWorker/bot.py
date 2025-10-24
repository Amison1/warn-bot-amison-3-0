import discord
from discord.ext import commands
import json
import os
import re
from datetime import datetime

# 🔹 1. Flask-сервер для UptimeRobot
from flask import Flask
import threading

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is alive!"

def run_web():
    # Flask слушает порт 8080 — именно этот Replit показывает наружу
    app.run(host="0.0.0.0", port=8080)

# Запускаем веб-сервер в отдельном потоке, чтобы он не мешал Discord-боту
threading.Thread(target=run_web).start()


# 🔹 2. Настройки Discord
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

WARNS_FILE = 'warns.json'


# 🔹 3. Работа с JSON-файлом варнов
def load_warns():
    if os.path.exists(WARNS_FILE):
        with open(WARNS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_warns(warns):
    with open(WARNS_FILE, 'w') as f:
        json.dump(warns, f, indent=4)

warns_data = load_warns()


# 🔹 4. События Discord
@bot.event
async def on_ready():
    print(f'Бот {bot.user} успешно запущен!')
    print(f'ID: {bot.user.id}')
    print('------')


@bot.event
async def on_message(message):
    if message.author.bot and message.embeds:
        for embed in message.embeds:
            if embed.author and '[WARN]' in str(embed.author.name):
                try:
                    user_id = None
                    for field in embed.fields:
                        if field.name == 'User':
                            user_mention = field.value
                            match = re.search(r'<@(\d+)>', user_mention)
                            if match:
                                user_id = match.group(1)
                                break

                    if not user_id:
                        print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] ОШИБКА: ID пользователя не найден в embed')
                        continue

                    guild_id = str(message.guild.id)

                    if guild_id not in warns_data:
                        warns_data[guild_id] = {}

                    if user_id not in warns_data[guild_id]:
                        warns_data[guild_id][user_id] = 0

                    warns_data[guild_id][user_id] += 1
                    save_warns(warns_data)

                    warn_count = warns_data[guild_id][user_id]

                    member = message.guild.get_member(int(user_id))
                    if member:
                        print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] Варн выдан: {member.name} ({user_id}) - Всего варнов: {warn_count}')

                        if warn_count == 1:
                            role = discord.utils.get(message.guild.roles, name='Warn1lvl')
                            if role:
                                await member.add_roles(role)
                                print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] Роль Warn1lvl выдана: {member.name}')
                            else:
                                print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] ОШИБКА: Роль Warn1lvl не найдена!')

                        elif warn_count == 2:
                            role1 = discord.utils.get(message.guild.roles, name='Warn1lvl')
                            role2 = discord.utils.get(message.guild.roles, name='Warn2lvl')

                            if role1 and role1 in member.roles:
                                await member.remove_roles(role1)
                                print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] Роль Warn1lvl снята: {member.name}')

                            if role2:
                                await member.add_roles(role2)
                                print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] Роль Warn2lvl выдана: {member.name}')
                            else:
                                print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] ОШИБКА: Роль Warn2lvl не найдена!')

                        elif warn_count > 2:
                            print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] У пользователя {member.name} уже {warn_count} варнов')
                    else:
                        print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] ОШИБКА: Участник с ID {user_id} не найден на сервере')

                except Exception as e:
                    print(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] ОШИБКА при обработке варна: {e}')

    await bot.process_commands(message)


# 🔹 5. Запуск Discord-бота
TOKEN = os.getenv('DISCORD_TOKEN')
if not TOKEN:
    print('ОШИБКА: Токен Discord не найден!')
    print('Пожалуйста, добавьте DISCORD_TOKEN в переменные окружения')
else:
    bot.run(TOKEN)
