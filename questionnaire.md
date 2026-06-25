# Опросник TBSF – ответы зафиксированы в rubric.yaml v1.1.0

## Блок A
- **A1:** Сводная таблица / база оценённых статей
- **A2:** 5–20 статей в неделю
- **A3:** Скор TBSF + ручной review

## Блок B
- **B1:** Вариант 1 (+21 или +12, без иерархии 8/5/3)
- **B2:** Штраф −10 для чисто защитных статей (`purely_defensive`)
- **B3:** MCP без кода – решает LLM (`topic_base` 12/8/3)
- **B4:** Обновление KEYWORDS_ACTUAL – раз в месяц
- **B5:** Только английские keywords

## Блок C
- **C1/C2:** Текущий профиль весов
- **C3:** Freshness 180 дней – жёстко

## Блок D
- **D1:** 🔴 ≥ 75%
- **D2:** Telegram ≥ 70%
- **D3:** 🟡 резерв
- **D4:** Topic важнее Code

## Блок E
- **E1:** Notebook = полноценный код
- **E2:** Не-Python без бонуса +2
- **E3:** Датасет в тексте = 0
- **E4:** Всегда пробуем запустить код
- **E5:** Потолок штрафов −10

## Блок F
- **F1:** Whitelist топ-институций в конфиге
- **F2:** arXiv + топ-автор: Venue 2, Author 12
- **F3:** Без аффилиации: Author 0

## Блок G
- **G1/G2:** Без колонок PoC и Киберриск
- **G3:** Теги #бигтех/#mitre/#owasp убраны
- **G4:** JSON breakdown только при ≥ 75%

## Блок H
- **H1:** Рубрика в YAML + SKILL.md
- **H2:** Cursor / Hermes
- **H3:** Хранилище CSV

## Блок I – калибровочные статьи (зафиксировано)

### Белая зона (⚪, < 50%)
1. https://arxiv.org/abs/2604.02574 – safety unalignment LLM
2. https://arxiv.org/abs/2604.03121 – safety evaluation Kimi K2.5
3. https://arxiv.org/abs/2604.13764 – RealVuln SAST benchmark

### Красная зона (🔴, ≥ 75%)
1. https://arxiv.org/abs/2604.20994 – MCP function hijacking / agentic models
2. https://arxiv.org/abs/2604.25562 – prompt injection on screenshot web agents
3. https://arxiv.org/abs/2509.26354 – misevolution self-evolving LLM agents

Golden cases: `golden_cases/gc_w*.yaml`, `golden_cases/gc_r*.yaml`
