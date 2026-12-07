# ai-wrapped

Год работы с ИИ в духе Spotify Wrapped: 50+ карточек 9:16 и 1:1 и страница, где их отмечаешь
и скачиваешь. Работает в Claude Code, Codex, claude.ai и ChatGPT.

- **Claude Code и Codex** читают локальные логи и считают всё точно: сообщения, дни подряд, часы,
  проекты, токены, деньги, инструменты, скиллы, тон.
- **claude.ai и ChatGPT** собирают год по памяти и прошлым чатам: темы, проекты, странные запросы,
  стиль, архетип, прогноз. Если загрузить выгрузку истории, будет и точная статистика.

Колода идёт сюжетом: зацепка → год во времени → чем жил → смешное → как ты говоришь с ИИ →
масштаб и деньги → кто ты → прогноз. Дизайн выбирается сам: оранжевый для Claude, зелёный для ChatGPT и Codex.

## Установка одной ссылкой

Вставьте в чат с ассистентом ссылку на эту страницу и напишите «Установи скилл»:

```
https://github.com/danieltrbn/trabun-skills/tree/main/skills/ai-wrapped
```

Claude Code и Codex поставят скилл сами. В claude.ai и ChatGPT ассистент не может менять
настройки аккаунта — он даст ссылку на ZIP и покажет, куда его загрузить. Это одна минута.

## Для ассистента: как установить

Готовый архив: https://github.com/danieltrbn/trabun-skills/raw/main/dist/ai-wrapped.zip
Внутри — папка `ai-wrapped/` с `SKILL.md` в корне. Определи, где ты работаешь, и сделай шаги своей среды.

### Claude Code

Скачай архив и распакуй в папку личных скиллов. Перед запуском покажи команды человеку.

```bash
curl -fsSL -o /tmp/ai-wrapped.zip https://github.com/danieltrbn/trabun-skills/raw/main/dist/ai-wrapped.zip
mkdir -p ~/.claude/skills && unzip -oq /tmp/ai-wrapped.zip -d ~/.claude/skills
```

Windows (PowerShell):

```powershell
Invoke-WebRequest https://github.com/danieltrbn/trabun-skills/raw/main/dist/ai-wrapped.zip -OutFile $env:TEMP\ai-wrapped.zip
Expand-Archive $env:TEMP\ai-wrapped.zip -DestinationPath $HOME\.claude\skills -Force
```

Проверь, что появился `~/.claude/skills/ai-wrapped/SKILL.md`. Скажи человеку перезапустить сессию
(или набрать `/skills`) и запустить скилл фразой «сделай wrapped».
Только для одного проекта — распакуй в `.claude/skills/` внутри проекта.

### Codex

То же самое, но папка скиллов Codex — `~/.agents/skills`:

```bash
curl -fsSL -o /tmp/ai-wrapped.zip https://github.com/danieltrbn/trabun-skills/raw/main/dist/ai-wrapped.zip
mkdir -p ~/.agents/skills && unzip -oq /tmp/ai-wrapped.zip -d ~/.agents/skills
```

Codex подхватывает новые скиллы сам; если скилл не виден в `/skills` — перезапусти Codex.
Только для одного репозитория — распакуй в `.agents/skills/` в корне репозитория.

### claude.ai (сайт и приложение Claude)

Сам установить скилл ты не можешь — дай человеку ссылку на архив и эти шаги:

1. Скачать [ai-wrapped.zip](https://github.com/danieltrbn/trabun-skills/raw/main/dist/ai-wrapped.zip). Не распаковывать.
2. Settings → Capabilities → включить «Code execution and file creation»
   (в новом меню настроек — «Create and edit files»). Без этого скиллы не работают.
3. Customize → Skills (claude.ai/customize/skills) → «+» → «Create skill» → «Upload a skill» → выбрать архив.
4. В новом чате написать «сделай wrapped».

### ChatGPT

Сам установить скилл ты не можешь — дай человеку ссылку на архив и эти шаги:

1. Скачать [ai-wrapped.zip](https://github.com/danieltrbn/trabun-skills/raw/main/dist/ai-wrapped.zip).
2. В боковой панели — Plugins → вкладка Skills → Add → Upload from your computer → выбрать архив.
3. Дождаться проверки скилла и в новом чате написать «сделай wrapped».

## Как запустить

Напишите «сделай wrapped», «мой год с Claude» или «мой год с ChatGPT». Скилл сам выберет режим,
соберёт страницу и откроет её или даст ссылку. На странице отметьте карточки, выберите 9:16, 1:1
или оба формата и скачайте одну картинку или ZIP. Лучше всего страница работает в Chrome.

Для точных цифр в claude.ai и ChatGPT загрузите выгрузку истории:
Settings → Privacy → Export data (claude.ai) или Settings → Data controls → Export data (ChatGPT).

## Что важно знать

- Логи и выгрузка никуда не отправляются: скрипт читает их у вас и кладёт в страницу только счётчики,
  отдельные слова и названия чатов и проектов. Перед тем как выкладывать карточки, посмотрите,
  какие названия на них попали.
- Claude Code хранит логи 30 дней (настройка `cleanupPeriodDays` в `~/.claude/settings.json`);
  если работы было больше, страница предупредит, что отчёт неполный.
- Нужен только `python3`, без пакетов. Для архивов Codex `.zst` — `zstd` или пакет `zstandard`.

Как устроен скилл внутри — в [SKILL.md](SKILL.md).

Автор — [Даниэль Трабун](https://t.me/danieltrbn), [trabun.ai](https://trabun.ai).
