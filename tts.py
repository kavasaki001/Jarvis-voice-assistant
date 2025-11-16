import torch  # используется для загрузки моделя озвучки Silero
import sounddevice as sd # для воспроизведения звука
import time # добавляет паузы, чтобы код не завершился раньше

# Указывают язык, голос, частоту звука и способ обработки
language = 'ru'
model_id = 'ru_v3'
sample_rate = 48000
speaker = 'aidar' # Голос озвучки (aidar, baya, kseniya, xenia)
put_accent = True # выставлять ударение
put_yo = True # е на ё
device = torch.device('cpu') # Где запускать Silero (процессов, видео карта)

model, _ = torch.hub.load(
    repo_or_dir='snakers4/silero-models', # идёт на GitHub по адресу
    model='silero_tts',
    language=language,
    speaker=model_id
)
model.to(device)

def va_speak(what: str):   
    audio = model.apply_tts( # Silero берет текст
        text=what + "..",   # более естесственная инотация
        speaker=speaker,   # Модель генерирует аудиодорожку (массив чисел), то есть синтезирует голос
        sample_rate=sample_rate, 
        put_accent=put_accent,
        put_yo=put_yo
    )
    sd.play(audio, sample_rate * 1.05) # начинает проигрывать звук
    time.sleep((len(audio) / sample_rate) + 0.5) # подождать, пока звук проиграется
    sd.stop() # остановим воспроизведение
