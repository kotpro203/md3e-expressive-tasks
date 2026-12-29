# M3 Expressive Tasks

Минималистичный чеклист-виджет (плазмоид) на рабочий стол KDE Plasma 6 в стиле Material 3 Expressive.

## Возможности
- Тональная палитра Material 3 Expressive с выбором из 8 цветов и автоматической подстройкой под светлую/тёмную тему KDE
- Сегментированный список с морфингом скруглений и пружинными анимациями
- Добавление, отметка и удаление задач прямо в виджете
- Общее хранилище в `~/.local/share/m3-expressive-tasks/tasks.json` с живой синхронизацией между несколькими экземплярами виджета

## Установка

Требуются KDE Plasma 6 с Qt 6.6 или новее и Python 3.8 или новее для синхронизации задач. Для установки нужны `kpackagetool6` и `flock` (обычно входит в util-linux). На Qt 6.6 используется одинаковое скругление всех углов карточки; на Qt 6.7+ углы скругляются независимо.
```bash
./install.sh
```

После этого добавь **M3 Expressive Tasks** на рабочий стол KDE Plasma 6 (или открой в отдельном окне командой `plasmawindowed m3expressivetasks`).

## Проверки

```bash
python3 -B tests/check_storage.py
node tests/check_sync.mjs
bash tests/check_install.sh
```

Тесты проверяют хранилище и обработку снимков задач без запуска рабочего стола KDE. Для дополнительной проверки интерфейса с заглушками KDE можно установить PySide6 (6.6 или 6.7+) и выполнить `python3 -B tests/check_qml.py`.

## Лицензия
GNU General Public License v3.0 or later — см. [LICENSE](LICENSE).
