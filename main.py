import datetime
import glob
import os
import random
import shutil
import subprocess
import threading
import time
import keyboard
import webbrowser
from pathlib import Path  #удобная работа с путями
from typing import Callable # используется для аннотации типов функций, для читаемости и статической проверки типов

import ctypes # используется для выкл/вкл звука
import pygame
import psutil  # мониторинг CPU, RAM процессов
import pyautogui  # скриншоты и управление экраном
import requests # HTTP-запросы
from fuzzywuzzy import fuzz # сравнение фраз с командами по похожести
from num2words import num2words  # перевод чисел в слова

import config
import stt
import tts

from colorama import Fore, Style, init  # цветной вывод в терминал
init(autoreset=True)

def print_banner():
    banner = f"""{Fore.RED}
      ███████╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
      ╚════██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
           ██║███████║██████╔╝██║   ██║██║███████╗
      ██╗  ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
      ██████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║
      ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
               JARVIS — Voice Assistant
"""
    print(banner)

print_banner()
print(f"{config.VA_NAME} начал свою работу ...")
print("Скажите -список команд- для вывода доступных команд")

pygame.mixer.init()

# -------------------------
# УТИЛИТЫ
# -------------------------
def play_audio(file_name: str) -> None:
    """
    Воспроизводит звуковой файл из папки 'sound'.
    Если файл не найден или воспроизведение упало — печатает ошибку.
    """
    path = os.path.join("sound", file_name)
    if not os.path.exists(path):
        print(f"Файл {file_name} не найден!")
        return

    try:
        sound = pygame.mixer.Sound(path)
        sound.play()
    except Exception as e:
        print(f"Не удалось проиграть {file_name}: {e}")

play_audio("game_mode.wav")# После запуска программы

def run_powershell(command: str) -> None:
    try:
        subprocess.run(["powershell", "-Command", command], check=False)
    except Exception as e:
        print(f"PowerShell command failed: {e}")


def safe_start_file(path: str) -> None:
    try:
        os.startfile(path)
    except Exception as e:
        print(f"Не удалось открыть {path}: {e}")


# -------------------------
# ОСНОВНЫЕ КОМАНДЫ (cmd_)
# -------------------------
def cmd_commands() -> None:
    print("\nДоступные команды голосового помощника:\n")
    for phrases in config.VA_CMD_LIST.values():
        # выводим первую фразу (заглавной)
        print(phrases[0].capitalize())

    print("Дополнительные команды: поблогодарить, похвалить, приветствие")
    print("Можно узнать о ком/чем нибудь сказав: -кто такой- -что такой- -что значит- -что такое- -как-")
    print("──────────────────────────────────────────────")
    print(f"Всего команд: {len(config.VA_CMD_LIST)}")
    print("──────────────────────────────────────────────")
    play_audio("ok3.wav")

def cmd_mute_unmute() -> None:
    try:
        APPCOMMAND_VOLUME_MUTE = 0x80000
        WM_APPCOMMAND = 0x319
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        ctypes.windll.user32.SendMessageW(hwnd, WM_APPCOMMAND, 0, APPCOMMAND_VOLUME_MUTE)
        print("выкл/вкл Звук")   # Повторно вызываем команду Mute, чтобы включится
        play_audio("ok3.wav")
    except Exception as e:
        print(f"Не удалось включить звук: {e}")


def cmd_reminder() -> None:
    text = input("Введите текст напоминания: ").strip()
    if not text:
        print("Пустой текст напоминания — отмена.")
        return

    while True:
        minutes_str = input("Через сколько минут напомнить: ").strip()
        try:
            minutes = float(minutes_str)
            if minutes < 0:
                print("Время не может быть отрицательным.")
                continue
            break
        except ValueError:
            print("Пожалуйста, введите число.")

    def reminder_thread():
        time.sleep(minutes * 60)
        print(f"\nНапоминание: {text}")
        play_audio("siren.wav")

    t = threading.Thread(target=reminder_thread, daemon=True)
    t.start()
    print(f"Напоминание установлено на {minutes} минут(ы).")


def cmd_timer() -> None:
    minutes_str = input("Введите количество минут: ").strip()
    try:
        minutes = float(minutes_str)
        if minutes < 0:
            print("Время не может быть отрицательным.")
            return
    except ValueError:
        print("Ошибка: нужно ввести число.")
        return

    def timer_thread():
        time.sleep(minutes * 60)
        play_audio("siren.wav")
        print("Время вышло!")

    play_audio("ok3.wav")
    t = threading.Thread(target=timer_thread, daemon=True)
    t.start()
    print(f"Таймер установлен на {minutes} минут(ы).")


def cmd_cdate() -> None:
    now = datetime.datetime.now()

    # день в виде порядкового числа (попытка корректной формы)
    day = num2words(now.day, lang="ru", to="ordinal")
    # поправка на окончания — упрощённо
    if not day.endswith(("ое", "е", "я")):
        day = f"{day}е"

    month_map = {
        1: "января",
        2: "февраля",
        3: "марта",
        4: "апреля",
        5: "мая",
        6: "июня",
        7: "июля",
        8: "августа",
        9: "сентября",
        10: "октября",
        11: "ноября",
        12: "декабря",
    }
    month = month_map[now.month]
    year = num2words(now.year, lang="ru", to="ordinal")

    tts.va_speak(f"Сегодня {day} {month} {year} года")


def cmd_cmd() -> None:
    os.system("start cmd")
    play_audio("ok3.wav")


def cmd_calc() -> None:
    subprocess.Popen("cmd /c start calc")
    play_audio("ok3.wav")


def cmd_notepad() -> None:
    subprocess.Popen("cmd /c start notepad")
    play_audio("ok3.wav")


def cmd_browser() -> None:
    webbrowser.open("http://python.org")
    play_audio("ok3.wav")


def cmd_youtube() -> None:
    webbrowser.open("https://www.youtube.com")
    play_audio("ok3.wav")


def cmd_mkdir() -> None:
    desktop_path = Path.home() / "Desktop"
    base_name = "Новая папка"
    folder_name = desktop_path / base_name
    counter = 1

    while folder_name.exists():
        folder_name = desktop_path / f"{base_name} ({counter})"
        counter += 1

    try:
        folder_name.mkdir(parents=True, exist_ok=False)
        play_audio("ok3.wav")
        print(f"Папка создана: {folder_name}")
    except Exception as e:
        print(f"[Ошибка] Не удалось создать папку: {e}")


def cmd_create_txt() -> None:
    desktop_path = Path.home() / "Desktop"
    base_name = "Новый файл"
    counter = 1
    file_name = desktop_path / f"{base_name}.txt"

    while file_name.exists():
        file_name = desktop_path / f"{base_name} ({counter}).txt"
        counter += 1

    tts.va_speak("Хотите добавить текст в файл?")
    response = input("(да/нет): ").lower().strip()
    while response not in ("да", "нет"):
        response = input("Пожалуйста, ответьте 'да' или 'нет': ").lower().strip()

    text = input("Введите текст для файла: ") if response == "да" else ""

    try:
        with open(file_name, "w", encoding="utf-8") as f:
            f.write(text)
        play_audio("ok3.wav")
        print(f"Файл создан: {file_name}")
    except Exception as e:
        print(f"Ошибка при создании файла: {e}")


def cmd_weather(city: str = "Самарканд") -> None:
    # Получает погоду с wttr.in 
    try:
        response = requests.get(
            f"https://wttr.in/{city}?format=%l: %t %C %E", timeout=10
        )
    except requests.RequestException as e:
        print(f"Ошибка запроса погоды: {e}")
        tts.va_speak(f"Не удалось получить погоду для {city}.")
        return

    if response.status_code == 200:
        full_text = response.text.strip()
        print(full_text)
        play_audio("ok3.wav")
    else:
        print(f"Не удалось получить погоду для {city}.")
        tts.va_speak(f"Не удалось получить погоду для {city}.")


def cmd_shutdown() -> None:
    play_audio("off.wav")
    os.system("shutdown /s /t 5")


def cmd_reboot() -> None:
    play_audio("off.wav")
    os.system("shutdown /r /t 5")


def cmd_basket() -> None:
    run_powershell("Clear-RecycleBin -Force")  # -Force очистить без подтверждения
    play_audio("ok3.wav")


def cmd_task_manager() -> None:
    subprocess.Popen("taskmgr")
    play_audio("ok3.wav")


def cmd_device_manager() -> None:
    # Запуск mmc devmgmt.msc с повышением прав (если возможно)
    try:
        subprocess.run(
            ["powershell", "-Command", "Start-Process mmc devmgmt.msc -Verb runAs"],
            check=False,
        )
    except Exception as e:
        print(f"Не удалось открыть диспетчер устройств: {e}")
    play_audio("ok3.wav")


def cmd_settings() -> None:
    play_audio("ok3.wav")
    subprocess.Popen("start ms-settings:", shell=True)


def cmd_computer() -> None:
    subprocess.Popen("explorer shell:MyComputerFolder")
    play_audio("ok3.wav")

  
def cmd_light() -> None:
    run_powershell("start ms-settings:nightlight")
    time.sleep(2)
    # Имитация нажатия клавиши переключения
    pyautogui.press("space")  # переключает ночной режим
    play_audio("ok3.wav")
    print("Ночной режим включен") # для выключения просто повторяем функция


# СИСТЕМНЫЕ ФУНКЦИИ
# -------------------------
def cmd_lock() -> None:
    os.system("rundll32.exe user32.dll,LockWorkStation")
    play_audio("off.wav")


def cmd_sleep() -> None:
    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    play_audio("off.wav")


def cmd_logout() -> None:
    os.system("shutdown /l")
    play_audio("off.wav")


def cmd_open_desktop() -> None:
    safe_start_file(os.path.expanduser("~/Desktop"))
    play_audio("ok3.wav")


def cmd_open_downloads() -> None:
    safe_start_file(os.path.expanduser("~/Downloads"))
    play_audio("ok3.wav")


def cmd_open_pictures() -> None:
    safe_start_file(os.path.expanduser("~/Pictures"))
    play_audio("ok3.wav")

def cmd_open_music() -> None:
    safe_start_file(os.path.expanduser("~/Music"))
    play_audio("ok3.wav")


# -------------------------
# ИНТЕРНЕТ / ПРОГРАММЫ
# -------------------------
def cmd_open_whatsapp() -> None:
    webbrowser.open("https://web.whatsapp.com")
    play_audio("ok3.wav")


def cmd_open_email() -> None:
    webbrowser.open("https://mail.google.com")
    play_audio("ok3.wav")


def cmd_open_google() -> None:
    webbrowser.open("https://google.com")
    play_audio("ok3.wav")


def cmd_open_github() -> None:
    webbrowser.open("https://github.com")
    play_audio("ok3.wav")


def cmd_open_vk() -> None:
    webbrowser.open("https://vk.com")
    play_audio("ok3.wav")


def cmd_open_twitter() -> None:
    webbrowser.open("https://x.com")
    play_audio("ok3.wav")


def cmd_open_discord() -> None:
    user_folder = os.path.expanduser("~")
    possible_paths = [
        os.path.join(user_folder, "AppData", "Local", "Discord", "app-*/Discord.exe"),
        r"C:\Program Files\Discord\Discord.exe",
        r"C:\Program Files (x86)\Discord\Discord.exe",
    ]
    discord_path = None
    for path_pattern in possible_paths:
        matches = glob.glob(path_pattern)
        if matches:
            discord_path = matches[0]
            break

    if discord_path and os.path.exists(discord_path):
        try:
            subprocess.Popen(discord_path)
            play_audio("ok3.wav")
            print(f"Discord запущен через: {discord_path}")
        except Exception as e:
            print(f"Не удалось запустить Discord: {e}")
    else:
        print("Discord не найден. Убедись, что он установлен на ПК.")


def cmd_open_telegram() -> None:
    user_folder = os.path.expanduser("~")
    telegram_path = os.path.join(
        user_folder, "AppData", "Roaming", "Telegram Desktop", "Telegram.exe"
    )
    if os.path.exists(telegram_path):
        try:
            subprocess.Popen(telegram_path)
            play_audio("ok3.wav")
            print(f"Telegram запущен через: {telegram_path}")
        except Exception as e:
            print(f"Не удалось запустить Telegram: {e}")
    else:
        print("Telegram не найден. Убедись, что он установлен на ПК.")


def cmd_open_chatgpt() -> None:
    webbrowser.open("https://chatgpt.com")
    play_audio("ok3.wav")


def cmd_open_news() -> None:
    webbrowser.open("https://news.google.com")
    play_audio("ok3.wav")


def cmd_open_online_music() -> None:
    webbrowser.open(
        "https://www.youtube.com/results?search_query=%D0%BC%D1%83%D0%B7%D1%8B%D0%BA%D0%B0"
    )
    play_audio("ok3.wav")


MUSIC_FOLDER = os.path.join(os.path.expanduser("~"), "Music")
music_file = []
for ext in ['*.mp3', '*.wav', '*.flac', '*.m4a', '*.ogg']:
    music_file.extend(glob.glob(os.path.join(MUSIC_FOLDER, ext)))

pygame.mixer.init()
index_music = 0
playing = False

def play_track(index=None):
    global index_music, playing
    if not music_file:
        print("Музыка не найдена")
        return
    if index is not None:
        index_music = index
    track = music_file[index_music]
    pygame.mixer.music.load(track)
    pygame.mixer.music.play()
    playing = True
    print(f"Проигрывается: {os.path.basename(track)}")

def cmd_music_next():
    global index_music
    if not music_file:
        return
    index_music = (index_music + 1) % len(music_file)
    play_track()

def cmd_music_prev():
    global index_music
    if not music_file:
        return
    index_music = (index_music - 1) % len(music_file)
    play_track()

def cmd_music_stop_run():
    global playing
    if playing:
        pygame.mixer.music.pause()
        playing = False
    else:
        pygame.mixer.music.unpause()
        playing = True
    play_audio("ok3.wav")


def cmd_volume_up():
    for _ in range(5):
        keyboard.send("volume up")
    play_audio("ok3.wav")

def cmd_volume_down():
    for _ in range(5):
        keyboard.send("volume down")
    play_audio("ok3.wav")

# -------------------------
# ИНФОРМАЦИЯ / ВРЕМЯ
# -------------------------
def cmd_time_now() -> None:
    now = datetime.datetime.now()
    hours = num2words(now.hour, lang="ru")
    minutes = num2words(now.minute, lang="ru")
    text = f"Сейчас {hours} часов {minutes} минут"
    print(now.strftime("%H:%M"))
    tts.va_speak(text)


def cmd_today_date() -> None:
    tts.va_speak(f"Сегодня {datetime.datetime.now().strftime('%d %B %Y')}")


def cmd_day_of_week() -> None:
    days = [
        "понедельник",
        "вторник",
        "среда",
        "четверг",
        "пятница",
        "суббота",
        "воскресенье",
    ]
    tts.va_speak("Сегодня " + days[datetime.datetime.now().weekday()])


def cmd_clear_cache() -> None:
    os.system("ipconfig /flushdns")
    play_audio("ok3.wav")


# -------------------------
# WINDOWS УТИЛИТЫ
# -------------------------
def cmd_open_control_panel() -> None:
    os.system("control")
    play_audio("ok3.wav")


def cmd_open_system_info() -> None:
    os.system("msinfo32")
    play_audio("ok3.wav")


def cmd_open_network() -> None:
    os.system("ncpa.cpl")
    play_audio("ok3.wav")


def cmd_open_display_settings() -> None:
    os.system("desk.cpl")
    play_audio("ok3.wav")


def cmd_open_sound_settings() -> None:
    os.system("mmsys.cpl")
    play_audio("ok3.wav")


def cmd_open_power_settings() -> None:
    os.system("powercfg.cpl")
    play_audio("ok3.wav")


def cmd_open_firewall() -> None:
    os.system("firewall.cpl")
    play_audio("ok3.wav")


def cmd_open_regedit() -> None:
    os.system("regedit")
    play_audio("ok3.wav")


def cmd_open_event_viewer() -> None:
    os.system("eventvwr")
    play_audio("ok3.wav")


def cmd_cleanup_disk() -> None:
    os.system("cleanmgr")
    play_audio("ok3.wav")


# -------------------------
# ПРОИЗВОДИТЕЛЬНОСТЬ
# -------------------------
def cmd_cpu_usage() -> None:
    print(f"Процессор загружен на {psutil.cpu_percent()} процентов")
    play_audio("ok3.wav")


def cmd_ram_usage() -> None:
    print(f"Оперативная память использована на {psutil.virtual_memory().percent} процентов")
    play_audio("ok3.wav")


def cmd_ping_google() -> None:
    os.system("ping google.com")
    play_audio("ok3.wav")


def cmd_restart_explorer() -> None:
    os.system("taskkill /f /im explorer.exe && start explorer.exe")
    play_audio("ok3.wav")


def cmd_network_speed() -> None:
    webbrowser.open("https://www.speedtest.net")
    play_audio("ok3.wav")


def cmd_check_updates() -> None:
    # Проверяет наличие обновлений Windows (через COM-объекты PowerShell)
    print("Проверка наличия обновлений...")
    try:
        run_powershell("(New-Object -ComObject Microsoft.Update.AutoUpdate).DetectNow()")
        time.sleep(5)
        print("⏳ Получаю список доступных обновлений...")
        ps_cmd = (
            "$session = New-Object -ComObject Microsoft.Update.Session; "
            "$searcher = $session.CreateUpdateSearcher(); "
            "$result = $searcher.Search('IsInstalled=0'); "
            "if ($result.Updates.Count -eq 0) { Write-Host 'Обновления не требуются.' } "
            "else { Write-Host '📦 Найдены обновления:'; "
            "foreach ($update in $result.Updates) { Write-Host '- ' $update.Title } }"
        )
        run_powershell(ps_cmd)
    except Exception as e:
        print(f"Не удалось проверить обновления: {e}")
    play_audio("ok3.wav")
    print("Проверка завершена")


# -------------------------
# РЕДАКТОРЫ / IDE
# -------------------------
def cmd_open_vs_code() -> None:
    code_path = shutil.which("code")
    if not code_path:
        candidates = [
            rf"C:\Users\{os.getlogin()}\AppData\Local\Programs\Microsoft VS Code\Code.exe",
            r"C:\Program Files\Microsoft VS Code\Code.exe",
            r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
        ]
        for path in candidates:
            if os.path.exists(path):
                code_path = path
                break

    if code_path:
        try:
            subprocess.Popen(code_path)
            play_audio("ok3.wav")
            print(f"VS Code запущен через: {code_path}")
        except Exception as e:
            print(f"Не удалось запустить VS Code: {e}")
    else:
        print("Visual Studio Code не найден. Убедись, что он установлен или добавь в PATH.")


def cmd_open_pycharm() -> None:
    pycharm_path = shutil.which("pycharm")
    if not pycharm_path:
        possible_paths = [
            rf"C:\Users\{os.getlogin()}\AppData\Local\JetBrains\Toolbox\apps\PyCharm-P\ch-0\*\bin\pycharm64.exe",
            r"C:\Program Files\JetBrains\PyCharm\bin\pycharm64.exe",
            r"C:\Program Files\JetBrains\PyCharm Community Edition\bin\pycharm64.exe",
            r"C:\Program Files (x86)\JetBrains\PyCharm\bin\pycharm64.exe",
        ]
        for path_pattern in possible_paths:
            for path in glob.glob(path_pattern):
                if os.path.exists(path):
                    pycharm_path = path
                    break
            if pycharm_path:
                break

    if pycharm_path:
        try:
            subprocess.Popen(pycharm_path)
            play_audio("ok3.wav")
            print(f"PyCharm запущен через: {pycharm_path}")
        except Exception as e:
            print(f"Не удалось запустить PyCharm: {e}")
    else:
        print("PyCharm не найден. Убедись, что он установлен или добавь 'pycharm' в PATH.")


# -------------------------
# РАЗВЛЕЧЕНИЯ
# -------------------------
def cmd_chess() -> None:
    webbrowser.open("https://www.chess.com/home")
    play_audio("ok3.wav")


def cmd_open_snake() -> None:
    webbrowser.open("https://playsnake.org")
    play_audio("ok3.wav")


def cmd_open_tetris() -> None:
    webbrowser.open("https://tetris.com/play-tetris")
    play_audio("ok3.wav")


def cmd_open_pacman() -> None:
    webbrowser.open("https://pacman.platzh1rsch.ch/")
    play_audio("ok3.wav")


def cmd_open_steam() -> None:
    possible_paths = [
        r"C:\Program Files (x86)\Steam\Steam.exe",
        r"C:\Program Files\Steam\Steam.exe",
        rf"C:\Users\{os.getlogin()}\AppData\Local\Steam\Steam.exe",
    ]
    steam_path = next((p for p in possible_paths if os.path.exists(p)), None)

    if steam_path:
        os.startfile(steam_path)
        play_audio("ok3.wav")
        print(f"Steam запущен через: {steam_path}")
    else:
        print("Steam не найден. Убедись, что он установлен.")


# -------------------------
# ПОМОЩНИКИ
# -------------------------
def cmd_translate_english() -> None:
    webbrowser.open("https://translate.google.com/?sl=auto&tl=en")
    play_audio("ok3.wav")


def cmd_translate_russian() -> None:
    webbrowser.open("https://translate.google.com/?sl=auto&tl=ru")
    play_audio("ok3.wav")


def cmd_currency() -> None:
    webbrowser.open("https://www.xe.com/")
    play_audio("ok3.wav")


def cmd_calendar() -> None:
    os.system("start outlookcal:")
    play_audio("ok3.wav")


def cmd_random_number() -> None:
    tts.va_speak("До какого числа сгенерировать случайное число?")
    limit_str = input("Введите целое число: ").strip()
    limit = int(limit_str)

    if limit <= 0:
        print("Введите число больше нуля.")
        return

    number = random.randint(1, limit)
    print(f"Твоё число: {number}")
    play_audio("ok3.wav")


def cmd_screenshot() -> None:
    try:
        screenshot = pyautogui.screenshot()
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{timestamp}.png"
        pictures_folder = os.path.join(os.path.expanduser("~"), "Pictures")
        os.makedirs(pictures_folder, exist_ok=True)
        filepath = os.path.join(pictures_folder, filename)
        screenshot.save(filepath)
        print(f"Скриншот сохранён: {filepath}")
        play_audio("ok3.wav")
    except Exception as e:
        print(f"Не удалось сделать скриншот: {e}")


def cmd_who_what(phrase: str) -> None:
    url = f"https://www.google.com/search?q={phrase}"
    print(f"Ищу в Google: {phrase}")
    play_audio("ok3.wav")
    webbrowser.open(url)


# -------------------------
# СБОР КОМАНД И РАСПОЗНАВАНИЕ
# -------------------------

def collect_commands() -> dict:
    """
    Собирает в словарь все функции, имена которых начинаются с 'cmd_'.
    Формат: {имя_команды: функция}
    """
    commands = {}

    for name, obj in globals().items():
        if name.startswith("cmd_") and callable(obj):
            commands[name[4:]] = obj  # убираем "cmd_"

    return commands


COMMANDS = collect_commands()


# -----------------------------------------------------------
#  Глобальные короткие команды (спасибо, привет и др.)
# -----------------------------------------------------------

Commands = {
    ("спасибо", "молодец", "хорошая работа"): "thanks.wav",
    ("привет", "здравствуй", "добрый день"): "run.wav",
}

def check_global_commands(voice: str) -> bool:
    """
    Проверяет короткие глобальные команды: приветствия, благодарности и другие.
    Возвращает True, если команда совпала и действие выполнено.
    """
    text = voice.lower().strip()

    # Простые фразы (спасибо, привет) 
    for phrases, wav_file in Commands.items():
        for phrase in phrases:
            if text == phrase or text.startswith(phrase + " "):
                play_audio(wav_file)
                return True

    Greet = ("привет", "здравствуй", "добрый день")
    Thanks = ("спасибо", "молодец", "хорошая работа")

    for alias in config.VA_ALIAS:
        a = alias.lower()

        # Спасибо + имя
        for phrase in Thanks:
            if text.startswith(f"{phrase} {a}") or text.startswith(f"{a} {phrase}"):
                play_audio("thanks.wav")
                return True

        # Привет + имя
        for phrase in Greet:
            if text.startswith(f"{phrase} {a}") or text.startswith(f"{a} {phrase}"):
                play_audio("run.wav")
                return True

    return False


# -----------------------------------------------------------
#  Фильтрация фразы — удаляем имя ассистента и служебные слова
# -----------------------------------------------------------

def filter_cmd(raw_voice: str) -> str:
    cmd = raw_voice.lower()

    for word in config.VA_ALIAS + config.VA_TBR:
        cmd = cmd.replace(word.lower(), "").strip()

    return cmd


# -----------------------------------------------------------
#  Распознавание команды через Fuzzy matching
# -----------------------------------------------------------

def recognize_cmd(cmd_text: str) -> dict:
    """
    Сравнивает текст с шаблонами из config.VA_CMD_LIST
    Возвращает {'cmd': <name>, 'percent': <уверенность>}.
    """
    result = {"cmd": "", "percent": 0}

    for cmd_name, phrases in config.VA_CMD_LIST.items():
        for phrase in phrases:
            score = fuzz.ratio(cmd_text.lower(), phrase.lower())
            if score > result["percent"]:
                result["cmd"] = cmd_name
                result["percent"] = score

    return result


# -----------------------------------------------------------
#  Выполнение команды
# -----------------------------------------------------------

def execute_cmd(cmd_name: str) -> None:
    func = COMMANDS.get(cmd_name)

    if not func or not callable(func):
        play_audio("not_found.wav")
        return

    try:
        func()
    except TypeError:
        print(f"Команда '{cmd_name}' требует аргументы.")
        play_audio("not_found.wav")
    except Exception as error:
        print(f"Ошибка при выполнении команды {cmd_name}: {error}")
        play_audio("not_found.wav")


# -----------------------------------------------------------
#  Главный обработчик голосовой команды
# -----------------------------------------------------------

def va_respond(voice: str) -> None:
    if not voice:
        return

    voice = voice.lower().strip()
    print(voice)

    # глобальные фразы
    if check_global_commands(voice):
        return

    # обращение по имени
    if voice in [a.lower() for a in config.VA_ALIAS]:
        play_audio(random.choice(["greet1.wav", "greet2.wav"]))
        return

    # вопросы "кто / что такое"
    if voice.startswith(("кто такой", "что такой", "что значит", "что такое", "как ")):
        cmd_who_what(voice)
        return

    # команды из набора VA_CMD_LIST
    cmd_info = recognize_cmd(voice)
    if cmd_info["percent"] >= 60 and cmd_info["cmd"] in COMMANDS:
        execute_cmd(cmd_info["cmd"])
    else:
        play_audio("not_found.wav")


stt.va_listen(va_respond)
