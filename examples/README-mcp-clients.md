> **Версия 0.4 (решение владельца OPEN-10):** основной путь — владелец запускает инструмент
> командой из терминала VS Code, а к порту MCP Vanessa подключается **CLI самого инструмента**. Модель к MCP не
> подключается. Примеры ниже — **справочные**, для других вариантов; для работы инструмента они не нужны.
> Адрес сервиса модели и параметры API — заполнители (`<адрес сервиса модели>`, `<ключ API>`).

# Примеры подключения клиента MCP к серверу Vanessa

Адрес сервера Vanessa: `http://localhost:9874/mcp` (streamable-http). Порт и путь — из `docs/AI/index.md`
Vanessa Automation; порт на стенде может быть другим [ПРОВЕРИТЬ НА СТЕНДЕ в закладке MCP Vanessa].

| Файл | Клиент | Откуда формат | Статус |
|---|---|---|---|
| `mcp-client-qwen-code.settings.example.json` | Qwen Code (`~/.qwen/settings.json`) | документация Qwen Code (`httpUrl`, `timeout`, `trust`; `permissions`, `tools.approvalMode`, `security.*`) | основной путь; `includeTools` в файле настроек — [ПРОВЕРИТЬ НА СТЕНДЕ] (в документации подтверждён флаг `--include-tools` команды `qwen mcp add`) |
| `mcp-client-continue.example.yaml` | Continue | документация Vanessa | подтверждено документацией Vanessa |
| `mcp-client-cline.example.json` | Cline | документация Vanessa | подтверждено документацией Vanessa |
| `mcp-client-roo.example.json` | Roo Code | документация Vanessa | подтверждено документацией Vanessa |
| `mcp-client-vscode.mcp.example.json` | VS Code (собственный клиент MCP) | не подтверждено в этом заходе | [ПРОВЕРИТЬ НА СТЕНДЕ]: имя файла (`.vscode/mcp.json`) и ключи |
| `mcp-client-cursor.mcp.example.json` | Cursor | не подтверждено | [ПРОВЕРИТЬ НА СТЕНДЕ]; Qwen в самом Cursor не поддерживается (форум Cursor) — для Qwen путь через Qwen Code |

Предпочтительно не править JSON руками, а добавить сервер командой (она пишет правильные ключи):

```powershell
qwen mcp add --scope user --transport http VanessaAutomation http://localhost:9874/mcp
qwen mcp get VanessaAutomation
```

В `mcp-client-qwen-code.settings.example.json` пути в `permissions.deny` — условные (`C:/exon-secrets/`);
реальный путь файла секретов подставляет владелец. Секреты в этих файлах не хранятся.
