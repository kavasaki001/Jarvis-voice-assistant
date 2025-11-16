import vosk # оффлайн-движок распознавания речи
import sys
import sounddevice as sd  # для записи звука
import queue
import json # разбирает текстовый результат от модели 

model = vosk.Model("model_small") 
samplerate = 16000 
device = 1 

q = queue.Queue()

def q_callback(indata, frames, time, status): # складывает фрагменты звука в очередь для того чтобы поток записи не блокировался
    if status:
        print(status, file=sys.stderr)
    q.put(bytes(indata))

def va_listen(callback): # Основной цикл прослушивания
    with sd.RawInputStream(  # создаёт контекст
        samplerate=samplerate,
        blocksize=8000,
        device=device,
        dtype='int16', # формат аудио (бит)
        channels=1,  # vosk принимает только моно
        callback=q_callback
    ):
        rec = vosk.KaldiRecognizer(model, samplerate)  # KaldiRecognizer обрабатывает звук в реальном времени
        while True:
            data = q.get()
            if rec.AcceptWaveform(data):
                callback(json.loads(rec.Result())["text"])
            # else:
            #    print(rec.PartialResult())    #можно выводить промежуточный результат распознавания
