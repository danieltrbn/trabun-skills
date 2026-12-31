# wish-2027

<p>
  <img src="screenshots/01.jpg" width="24%" alt="Открытка: пусть в одно воскресенье никто не напишет в рабочий чат">
  <img src="screenshots/02.jpg" width="24%" alt="Открытка: пусть незнакомый человек в метро читает твою книгу">
  <img src="screenshots/03.jpg" width="24%" alt="Открытка: пусть летом сосед наконец услышит, как ты играешь">
  <img src="screenshots/04.jpg" width="24%" alt="Открытка на английском от ChatGPT">
</p>

Пожелание на 2027 год от вашего ИИ. Он вспоминает, о чём вы говорили весь год, и пишет три пожелания,
которые подходят только вам. К каждому — открытка в духе хоупкор и объяснение, почему пожелание именно такое.
Выбираете своё или просите ещё три.

Работает в claude.ai, ChatGPT, Claude Code и Codex. Генератор картинок не нужен: открытку рисует скрипт,
каждый раз с новым цветом, пейзажем и солнцем. Пожелание и подпись — на вашем языке. Примеры выше придуманы.

## Установка

Архив скилла: [wish-2027.zip](https://github.com/danieltrbn/trabun-skills/releases/download/wish-2027/wish-2027.zip).

### claude.ai (сайт и приложение Claude)

1. Скачайте [wish-2027.zip](https://github.com/danieltrbn/trabun-skills/releases/download/wish-2027/wish-2027.zip). Распаковывать не нужно.
2. Settings → Capabilities → включите «Code execution and file creation»
   (в новом меню настроек — «Create and edit files»).
3. Customize → Skills → «+» → «Create skill» → «Upload a skill» → выберите архив.

### ChatGPT

1. Скачайте [wish-2027.zip](https://github.com/danieltrbn/trabun-skills/releases/download/wish-2027/wish-2027.zip).
2. В боковой панели — Plugins → вкладка Skills → Add → Upload from your computer → выберите архив.

### Claude Code и Codex

Вставьте в чат ссылку на эту страницу и напишите «Установи скилл» — ассистент скачает архив
и положит скилл в нужную папку:

```
https://github.com/danieltrbn/trabun-skills/tree/main/skills/wish-2027
```

Или сами в терминале. Claude Code:

```bash
curl -fsSL -o /tmp/wish-2027.zip https://github.com/danieltrbn/trabun-skills/releases/download/wish-2027/wish-2027.zip
mkdir -p ~/.claude/skills && unzip -oq /tmp/wish-2027.zip -d ~/.claude/skills
```

Codex — то же, но в папку `~/.agents/skills`:

```bash
curl -fsSL -o /tmp/wish-2027.zip https://github.com/danieltrbn/trabun-skills/releases/download/wish-2027/wish-2027.zip
mkdir -p ~/.agents/skills && unzip -oq /tmp/wish-2027.zip -d ~/.agents/skills
```

Потом начните новую сессию. Нужен Python 3. Если в нём нет библиотек Pillow и numpy,
скрипт при первом запуске поставит их сам в `~/.cache/wish-2027`, для этого один раз нужен интернет.

## Как запустить

Напишите «пожелание на 2027» или «что ты мне пожелаешь». Дальше — «ещё» для трёх новых
или «другой цвет» для той же фразы.

## Что важно знать

- Чем больше ассистент о вас помнит, тем точнее пожелание. Включите память и поиск по прошлым чатам
  в настройках. Помнит мало — он так и скажет и задаст один вопрос.
- Скрипт никуда ничего не отправляет: он получает только текст пожелания и рисует картинку.
- Личное остаётся в объяснении под открыткой. Болезни, утраты, расставания, долги и чужие имена скилл не трогает.
- В шрифте кириллица для русского и латиница. Казахских букв вроде «ә» пока нет.

Как устроен скилл внутри — в [SKILL.md](SKILL.md). Шрифт — Inter Tight, лицензия OFL.

Автор — [Даниил Трабун](https://t.me/danieltrbn), [trabun.ai](https://trabun.ai).
