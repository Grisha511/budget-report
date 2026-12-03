# Проверка проекта «Бюджет за месяц»

| Что проверить | Workflow | Успешный запуск или файл |
| --- | --- | --- |
| Quality CI | [Запуски Quality CI](https://github.com/Grisha511/budget-report/actions/workflows/quality.yml) · [конфигурация](.github/workflows/quality.yml) | [Журнал успешного запуска](https://github.com/Grisha511/budget-report/actions/runs/47206212369) |
| Project CI | [Запуски Project CI](https://github.com/Grisha511/budget-report/actions/workflows/project.yml) · [конфигурация](.github/workflows/project.yml) | [Успешный запуск и сводка](https://github.com/Grisha511/budget-report/actions/runs/47206212437) |
| Результат Project CI | Артефакт `budget-report` | [Скачать отчёт и сводку](https://github.com/Grisha511/budget-report/actions/runs/47206212437/artifacts/15774401609) |

Оба запуска относятся к коммиту `2c68aa6`, в котором добавлена автоматическая проверка декабрьского примера. После него обновлялась документация.

В артефакте находятся `report.html` и `summary.md`. Для скачивания нужен вход в GitHub и доступ к репозиторию. Срок хранения артефакта задан в workflow и составляет 90 дней, если настройки репозитория разрешают такой срок.

Контрольные значения за 2026-11: **9 операций**, **9 585,00 ₽** расходов, **1 категория с перерасходом**. Перерасход по категории «Кафе» составляет **290,00 ₽**.

Отдельно [запуск за декабрь](https://github.com/Grisha511/budget-report/actions/runs/47205687789) использовался для ручной сверки остатка по транспорту. Ожидаемые 870 ₽ теперь проверяет [автоматический тест](tests/test_december_report.py).

Локальный запуск описан в [README.md](README.md), использование ИИ — в [AI_MODELS.md](AI_MODELS.md).
