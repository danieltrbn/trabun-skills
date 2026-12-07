# ai-wrapped

<p>
  <img src="screenshots/01.jpg" width="15%" alt="">
  <img src="screenshots/02.jpg" width="15%" alt="">
  <img src="screenshots/03.jpg" width="15%" alt="">
  <img src="screenshots/04.jpg" width="15%" alt="">
  <img src="screenshots/05.jpg" width="15%" alt="">
  <img src="screenshots/06.jpg" width="15%" alt="">
</p>

Год работы с ИИ в духе Spotify Wrapped: 50+ карточек 9:16 и 1:1 и страница, где их отмечаешь
и скачиваешь. Работает в Claude Code, Codex, claude.ai и ChatGPT.

- **Claude Code и Codex** читают локальные логи и считают всё точно: сообщения, дни подряд, часы,
  проекты, токены, деньги, инструменты, скиллы, тон.
- **claude.ai и ChatGPT** собирают год по памяти и прошлым чатам: темы, проекты, странные запросы,
  стиль, архетип, прогноз. Если загрузить выгрузку истории, будет и точная статистика.

Колода идёт сюжетом: зацепка → год во времени → чем жил → смешное → как ты говоришь с ИИ →
масштаб и деньги → кто ты → прогноз. Дизайн выбирается сам: оранжевый для Claude, зелёный для ChatGPT и Codex.

## Установка

Архив скилла: [ai-wrapped.zip](https://github.com/danieltrbn/trabun-skills/releases/download/ai-wrapped/ai-wrapped.zip).

### Claude Code и Codex

Вставьте в чат ссылку на эту страницу и напишите «Установи скилл» — ассистент скачает архив
и положит скилл в нужную папку:

```
https://github.com/danieltrbn/trabun-skills/tree/main/skills/ai-wrapped
```

Или сами в терминале. Claude Code:

```bash
curl -fsSL -o /tmp/ai-wrapped.zip https://github.com/danieltrbn/trabun-skills/releases/download/ai-wrapped/ai-wrapped.zip
mkdir -p ~/.claude/skills && unzip -oq /tmp/ai-wrapped.zip -d ~/.claude/skills
```

Codex — то же, но в папку `~/.agents/skills`:

```bash
curl -fsSL -o /tmp/ai-wrapped.zip https://github.com/danieltrbn/trabun-skills/releases/download/ai-wrapped/ai-wrapped.zip
mkdir -p ~/.agents/skills && unzip -oq /tmp/ai-wrapped.zip -d ~/.agents/skills
```

Windows (PowerShell), Claude Code:

```powershell
Invoke-WebRequest https://github.com/danieltrbn/trabun-skills/releases/download/ai-wrapped/ai-wrapped.zip -OutFile $env:TEMP\ai-wrapped.zip
Expand-Archive $env:TEMP\ai-wrapped.zip -DestinationPath $HOME\.claude\skills -Force
```

Потом начните новую сессию — скилл появится в `/skills`.

### claude.ai (сайт и приложение Claude)

1. Скачайте [ai-wrapped.zip](https://github.com/danieltrbn/trabun-skills/releases/download/ai-wrapped/ai-wrapped.zip). Распаковывать не нужно.
2. Settings → Capabilities → включите «Code execution and file creation»
   (в новом меню настроек — «Create and edit files»).
3. Customize → Skills → «+» → «Create skill» → «Upload a skill» → выберите архив.

### ChatGPT

1. Скачайте [ai-wrapped.zip](https://github.com/danieltrbn/trabun-skills/releases/download/ai-wrapped/ai-wrapped.zip).
2. В боковой панели — Plugins → вкладка Skills → Add → Upload from your computer → выберите архив.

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

Как устроен скилл внутри — в [SKILL.md](SKILL.md).

Автор — [Даниил Трабун](https://t.me/danieltrbn), [trabun.ai](https://trabun.ai).
