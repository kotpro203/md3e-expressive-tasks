# M3 Expressive Tasks

Минималистичный чеклист-виджет (плазмоид) на рабочий стол KDE Plasma 6 в стиле Material 3 Expressive.

## Возможности
- Тональная палитра Material 3 Expressive с выбором из 8 цветов и автоматической подстройкой под светлую/тёмную тему KDE
- Сегментированный список с морфингом скруглений и пружинными анимациями
- Добавление, отметка и удаление задач прямо в виджете
- Общее хранилище в `~/.local/share/m3-expressive-tasks/tasks.json` с живой синхронизацией между несколькими экземплярами виджета

## Установка

Требуются KDE Plasma 6 с Qt 6.7 или новее (для скругления отдельных углов) и Python 3.8 или новее для синхронизации задач.
```bash
./install.sh
```

После этого добавь **M3 Expressive Tasks** на рабочий стол KDE Plasma 6 (или открой в отдельном окне командой `plasmawindowed m3expressivetasks`).

## Проверки

```bash
python3 -B tests/check_storage.py
node tests/check_sync.mjs
```

Тесты проверяют хранилище и обработку снимков задач без запуска рабочего стола KDE.

## Лицензия
GNU General Public License v3.0 or later — см. [LICENSE](LICENSE).
