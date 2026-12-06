# Исходные фрагменты для интерфейса

Короткие монофонические фрагменты лежат рядом со скриптом, чтобы пересобирать интерфейс без загрузок. Для исходных записей и движка перкуссии действует [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

| Фрагменты | Источник | Обработка |
| --- | --- | --- |
| `contact.wav`, `release.wav` | [Push Toggle Switch 1 · cookies+policy](https://freesound.org/people/cookies%2Bpolicy/sounds/556630/) | Из опубликованной HQ-версии взяты участки 0,326–0,393 и 0,898–0,977 с. |
| `rail.wav`, `catch.wav` | [slide_big_4.wav · blaukreuz](https://freesound.org/people/blaukreuz/sounds/459641/) | Из HQ-версии взяты участки 0,291–0,431 и 0,715–0,800 с. |
| `paper.wav`, `card.wav` | [12 Cardboard Handling.mp3 · Coral Island Studios](https://freesound.org/people/Coral_Island_Studios/sounds/459441/) | Из HQ-версии взяты участки 0,653–0,830 и 1,324–1,509 с. |
| `seat.wav` | [Metal Hatch Small Fumble Close 01 · Rudmer Rotteveel](https://freesound.org/people/Rudmer_Rotteveel/sounds/718442/) | Из HQ-версии взят участок 1,113–1,236 с. |
| `bronze.wav` | [Fantasy Ensemble Percussion · Kevin MacLeod, Incompetech](https://incompetech.com/music/instruments/Fantasy%20Ensemble/) | Отдельный приглушённый удар бронзовой тарелочки из Synthesis Core. Сведение каналов в моно, MIDI 73, velocity 0,43, настройка `dtune6=-4`, `vol=0.65`, seed 6147. |

Все фрагменты приведены к моно, 44,1 кГц, PCM 16 бит. Скрипт `make_ui_audio.py` задаёт задержки слоёв, длительность, фильтры и уровень готовых эффектов.
