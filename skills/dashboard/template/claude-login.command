#!/bin/zsh
# Один вход в Claude Code для фоновых запусков дашборда. Открывается кнопкой «Войти» на странице.
CL=$(ls -d "$HOME/Library/Application Support/Claude/claude-code/"*/*/claude.app/Contents/MacOS/claude | tail -1)
echo "Вход в Claude Code для дашборда."
echo "Сейчас откроется браузер — войдите тем же аккаунтом, что в приложении Claude."
echo
"$CL" auth login
echo
"$CL" auth status --text
echo
echo "Готово. Окно можно закрыть и вернуться в дашборд."
read -k 1
