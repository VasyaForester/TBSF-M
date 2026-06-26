# TBSF-M

**TBSF** (Threat-based Security Scoring Framework) – система оценки научных публикаций по безопасности генеративного AI и агентных систем. Помогает отбирать статьи для proof of concept (PoC) в области agentic security, prompt-атак на агентов и MCP.

Версия рубрики: **1.1.0**

## Возможности

- Интегральный скор **0–100** по аддитивной формуле (Topic, Freshness, Code, Dataset, License, Author, Venue, штрафы)
- Приоритетные темы: **безопасность агентов**, self-evolving агенты, промпт-атаки, MCP
- **Интерактивный агент** – запрашивает ссылки и возвращает список с кружком и процентом
- Вывод в формате **Markdown-таблицы** для сводной базы статей
- Детерминированный скоринг + опциональная LLM-оценка (Author, Venue, описание)
- Мониторинг **arXiv** и публикация в **Telegram** (порог ≥ 70%)
- **Golden cases** для регрессии и калибровочные статьи (белая / красная зона)
- Интеграция со скиллом **Hermes** (`tbsf`)

## Пороги

| Скор | Статус | Отображение |
|------|--------|-------------|
| ≥ 75% | Приоритетный | 🔴 |
| 50–74% | Резервный | 🟡 |
| < 50% | Архив | ⚪ |

Решение: скор TBSF + ручной review.

## Быстрый старт (Windows, cmd)

```cmd
git clone https://github.com/VasyaForester/TBSF-M.git
cd TBSF-M
python -m pip install -r requirements.txt
chcp 65001
run_agent.bat
```

Агент напишет: *«Представьте ваши ссылки на статьи (arXiv или arXiv PDF)»*. Вставьте ссылки, на пустой строке – Enter.

Пример вывода:

```
🟡 40%  Breaking MCP with Function Hijacking Attacks...  https://arxiv.org/abs/2604.20994
⚪ 19%  Understanding the Effects of Safety Unalignment...  https://arxiv.org/abs/2604.02574

| Заголовок | Ссылка | Рейтинг (TBSF) | Дата публикации | Тема | Описание |
| ... | ... | 🟡 40% | 22.04.2026 | ... | ... |
```

## Команды

### Интерактивный агент (несколько ссылок)

```cmd
python run_agent.py --loop
```

Флаги:
- `--loop` – после оценки снова запросить ссылки
- `--no-save` – не писать в `data/evaluations.csv`

### Одна ссылка или текст

```cmd
python evaluate_links.py https://arxiv.org/abs/2604.20994
python run_eval.py --title "..." --text "agent security attack" --published 2026-06-10
python run_eval.py --title "..." --text "..." --expand
```

### arXiv-агент (фон, Telegram)

```cmd
copy .env.example .env
python -m tbsf.arxiv_agent.run_hourly --once --dry-run
```

Переменные в `.env`: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SCORE_THRESHOLD=70`.

### Тесты

```cmd
python -m pytest tests\ -v
```

## Формула оценки

```
Итог = Topic (35) + Freshness (15) + Code (18) + Dataset (8)
     + License (4) + Author (12) + Venue (8) − Penalties (max 10)
```

**Topic (вариант 1):** одно лучшее совпадение ACTUAL – agent security (+21) или prompt/MCP (+12), плюс киберриск (+2) и оффенсив (+1). Чисто защитные статьи без оффенсивного угла: штраф −10.

Каноническая конфигурация: [`rubric.yaml`](rubric.yaml), ключевые слова в [`keywords/`](keywords/), векторы Topic в [`topic_vectors.yaml`](topic_vectors.yaml).

## Структура проекта

```
TBSF-M/
├── rubric.yaml              # Рубрика v1.1.0
├── topic_vectors.yaml
├── keywords/                # actual / potential / indirect
├── golden_cases/            # Эталоны + калибровка (белая/красная зона)
├── tbsf/
│   ├── scorer.py            # Детерминированный скоринг
│   ├── evaluate.py          # Оценка по URL
│   ├── ingest.py            # Парсинг arXiv-ссылок
│   ├── llm_eval.py          # LLM JSON-схема
│   ├── formatter.py         # Таблица и список emoji+%
│   └── arxiv_agent/         # arXiv + Telegram
├── run_agent.py             # Интерактивный агент
├── run_agent.bat
├── evaluate_links.py
├── run_eval.py
├── questionnaire.md         # Ответы опросника калибровки
└── tests/
```

## Hermes

Скилл `tbsf` в Hermes:

- Без ссылок – ответ: *«Представьте ваши ссылки…»*
- С ссылками – список `🔴/🟡/⚪ XX%` и строки таблицы
- Скрипты: `skills/tbsf/scripts/run_agent.bat`, `evaluate_links.py`

Путь к репозиторию для скриптов Hermes: `%USERPROFILE%\OneDrive\Desktop\TBSF` или клон `TBSF-M`.

## Калибровочные статьи

**Белая зона (⚪):** 2604.02574, 2604.03121, 2604.13764

**Красная зона (🔴):** 2604.20994, 2604.25562, 2509.26354

См. `golden_cases/gc_w*.yaml` и `golden_cases/gc_r*.yaml`.

## Лицензия

MIT – см. [LICENSE](LICENSE).

## Автор

[VasyaForester](https://github.com/VasyaForester)
