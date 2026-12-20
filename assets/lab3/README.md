# Диаграммы ЛР 3

Основной отчёт: [docs/design/report.md](../../docs/design/report.md).

| Модель | Вид | Изображение | Редактируемый источник |
|---|---|---|---|
| M1 | C4: контекст | [PNG](m1-context.png), [SVG](m1-context.svg) | [PlantUML](m1-context.puml) |
| M2 | C4: контейнеры | [PNG](m2-containers.png), [SVG](m2-containers.svg) | [PlantUML](m2-containers.puml) |
| M3 | UML: последовательность блока | [PNG](m3-block-sequence.png), [SVG](m3-block-sequence.svg) | [PlantUML](m3-block-sequence.puml) |
| M4 | UML: окончание, повторы, версии | [PNG](m4-finish-sequence.png), [SVG](m4-finish-sequence.svg) | [PlantUML](m4-finish-sequence.puml) |
| M5 | ER: обработка и вход | [PNG](m5-context-er.png), [SVG](m5-context-er.svg) | [Mermaid](m5-context-er.mmd) |
| M6 | ER: схемы и результаты | [PNG](m6-results-er.png), [SVG](m6-results-er.svg) | [Mermaid](m6-results-er.mmd) |
| M7 | BPMN: AS-IS | [PNG](m7-as-is.png), [SVG](m7-as-is.svg) | [BPMN 2.0 XML](m7-as-is.bpmn) |
| M8 | BPMN: TO-BE | [PNG](m8-to-be.png), [SVG](m8-to-be.svg) | [BPMN 2.0 XML](m8-to-be.bpmn) |

Общие определения моделей и геометрии находятся в [render_diagrams.py](../../docs/design/render_diagrams.py). Скрипт одновременно создаёт PNG, SVG и семантические экспорты. Векторные изображения подходят для увеличения. У PlantUML/Mermaid при отдельном рендеринге расположение элементов может отличаться; содержание задаётся теми же определениями. BPMN-файлы содержат BPMN DI, пулы, дорожки, события, задачи, шлюзы, связи и координаты. Это модели для проектирования (`isExecutable=false`).

Для воспроизведения нужны Python, Pillow и шрифт Arial в Windows либо DejaVu Sans в Linux:

```shell
python -m pip install -r docs/design/requirements-diagrams.txt
python docs/design/render_diagrams.py
python docs/design/validate_design.py
```

Проверка контролирует ссылки, определения и покрытие требований, наличие восьми изображений, XML/PNG, связность BPMN, направления событий, ветви шлюзов, принадлежность дорожкам, BPMN DI и баланс UML-фрагментов. Она не исполняет бизнес-процессы и не заменяет проверку будущей реализации по сценариям отчёта. Полная проверка BPMN по официальным XSD и компиляция PlantUML/Mermaid отдельными движками в этот локальный валидатор не включены.
