# HW5. Темпоральные спецификации и проверка моделей

Модель «запрос — ответ» из P09. Основной инструмент — NuSMV;
A/B сравнение — со Spin. Формулы и анализ: [report.md](report.md).

## Требования

Linux, Python 3.9+, NuSMV 2.7.1, Spin 6.5.2 с поддержкой X (`-DNXT`),
GCC и GNU time. Python-пакеты не требуются.

## Настройка команд

Все команды выполняются из папки `Lab5`. Задайте имена программ из PATH
или абсолютные пути к своим установкам:

```bash
NUSMV=NuSMV
SPIN=spin
CC=gcc
TIME=time
LOGS=results
SUMMARY=summary
```

Значения переменных задаются под используемую установку. Пути к библиотекам
и PATH настраиваются в окружении терминала. Проверка инструментов:

```bash
"$SPIN" -V
"$CC" --version
"$TIME" --version
```

## Проверка NuSMV

Все шесть свойств во всех трёх моделях, достижимость и отсутствие тупиков:

```bash
python3 run.py --nusmv "$NUSMV" --output "$LOGS/nusmv"
```

Ожидаемый вывод:

```text
original: OK
fixed: OK
faulty: OK
```

`OK` означает совпадение с ожидаемыми ответами, включая намеренные нарушения.
Сырые логи и подробная сводка создаются в `results/nusmv/`.

Проверка одной модели:

```bash
"$NUSMV" models/original.smv
```

Проверка графа в интерактивном режиме:

```bash
"$NUSMV" -int models/original.smv
```

Далее в консоли NuSMV:

```text
go
check_fsm
print_reachable_states -v
quit
```

## Полное A/B сравнение

```bash
python3 run_ab.py --nusmv "$NUSMV" --spin "$SPIN" --gcc "$CC" --time "$TIME" --output "$LOGS/ab" --summary "$SUMMARY"
```

Ожидаемый вывод:

```text
original: A/B OK (5 LTL); CTL NuSMV OK
fixed: A/B OK (5 LTL); CTL NuSMV OK
faulty: A/B OK (5 LTL); CTL NuSMV OK
X negative controls: OK (both violations detected)
```

Проверяются одинаковые P1–P5; P6 проверяется только в NuSMV.
Spin: полный поиск, `gcc -O2 -DNOREDUCE`,
`pan -a -N NAME -m10000 -w18`; POR, bitstate и fairness выключены.
NuSMV: BDD без BMC и fairness.
GNU time измеряет `%e` (секунды), `%M` (пиковый RSS в КиБ), `%x` (код завершения).
Генерация и компиляция pan не входят в замер. Точность `%e` — 0.01 с.

## Логи и контрпримеры

После A/B запуска подробные результаты находятся в `results/ab/`:

- `original.nusmv-full.txt` — NuSMV: все шесть свойств и контрпримеры;
- `spin/original/P4_response.txt` — результат Spin для требования ответа;
- `spin/original/P4_response.replay.txt` — расшифрованный контрпример;
- `spin/original/P4_response.trail` — машинная трасса;
- `summary.json` — команды, пути, версии и подробные измерения.

Просмотр контрпримера:

```bash
cat "$LOGS/ab/spin/original/P4_response.replay.txt"
```

Повторное воспроизведение машинной трассы:

```bash
(
    cd "$LOGS/ab/spin/original"
    "$SPIN" -t -k P4_response.trail -p -g model.pml
)
```

Для остальных моделей замените `original` на `fixed` или `faulty`,
для другого свойства — `P4_response` на его NAME.
У нарушений живости показан цикл; у нарушения безопасности — плохой префикс.
`errors: 0` в завершённой проверке Spin означает отсутствие нарушения,
`errors: 1` — найденный контрпример. У fixed нарушений нет.

## Что хранится в Git

- `models/` — три графа в SMV и Promela со спецификациями;
- `run.py`, `run_ab.py` — команды проверок и сбора результатов;
- [report.md](report.md) — объяснения, контрпримеры и выводы;
- [summary/results.json](summary/results.json) — компактные результаты без путей к компьютеру;
- [summary/comparison.md](summary/comparison.md) — таблица времени, памяти и ответов.

A/B запуск обновляет два файла в `summary/`. Замеры зависят от среды запуска.
Полные логи, трейсы и диагностические файлы генерируются в `results/`,
сборочные файлы — в `.tools/ab-build/`. `results/`, `.tools/` и Python-кеш
исключены из Git. После клонирования логи и трейсы получаются командами выше.
