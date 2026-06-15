# Документация Intel 8080 Toolkit

> **Актуальная документация перенесена в структурированный комплект.**

Проект включает не только ассемблер, но и дизassemblер, GUI-симулятор и общий модуль эмуляции CPU.

## Главная страница

См. **[README.md](README.md)** — обзор проекта и быстрый старт.

## Руководства пользователя

| Документ | Описание |
|----------|----------|
| [docs/assembler.md](docs/assembler.md) | Ассемблер: синтаксис, директивы, команды, примеры |
| [docs/disassembler.md](docs/disassembler.md) | Дизassemblер: CLI, формат листинга |
| [docs/simulator.md](docs/simulator.md) | GUI-симулятор: отладка, память, порты |
| [docs/i8080_programming_guide.md](docs/i8080_programming_guide.md) | **Учебник** по программированию i8080 |

## Быстрые команды

```powershell
python i8080asm.py program.asm program.bin
python i8080dis.py program.bin -s 0100H -o listing.asm
python i8080sim.py
python test_i8080.py
```

## Архитектура кода

- `i8080_core.py` — классы `Assembler`, `Disassembler`, `I8080CPU`
- `i8080asm.py`, `i8080dis.py`, `i8080sim.py` — CLI/GUI-обёртки

Подробное описание команд и регистров — в [учебнике](docs/i8080_programming_guide.md) и [инструкции по ассемблеру](docs/assembler.md).
