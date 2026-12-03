"""Verify the files generated from the repository's example inputs."""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("summary", type=Path)
    args = parser.parse_args()
    expected = {
        args.html: (
            "<title>Отчёт о расходах за 2026-11</title>",
            "<dd>9 585,00 ₽</dd>",
            "<dd>9</dd>",
            '<tr class="over"><th scope="row">Кафе</th><td>2 090,00 ₽</td>'
            "<td>1 800,00 ₽</td><td>−290,00 ₽</td><td>Перерасход</td></tr>",
            '<th scope="row">Книги</th><td>790,00 ₽</td><td>—</td><td>—</td>',
        ),
        args.summary: (
            "- Операций за месяц — 9",
            "- Всего расходов — 9 585,00 ₽",
            "- Категорий с перерасходом — 1",
        ),
    }
    for path, fragments in expected.items():
        content = path.read_text(encoding="utf-8")
        for fragment in fragments:
            if fragment not in content:
                raise SystemExit(f"{path}: не найдено ожидаемое значение {fragment!r}")
        print(f"{path}: сверены {len(fragments)} контрольных значений")


if __name__ == "__main__":
    main()
