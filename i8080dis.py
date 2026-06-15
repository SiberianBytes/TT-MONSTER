#!/usr/bin/env python3
"""CLI дизассемблер Intel 8080."""

import argparse
import sys

from i8080_core import Disassembler, parse_number


def main() -> None:
    parser = argparse.ArgumentParser(description='Дизассемблер Intel 8080')
    parser.add_argument('input', help='Входной бинарный файл (.bin)')
    parser.add_argument('-o', '--output', help='Выходной файл (.asm). По умолчанию — stdout')
    parser.add_argument('-s', '--start', default='0', help='Начальный адрес (по умолчанию 0)')
    parser.add_argument('-e', '--end', help='Конечный адрес (не включая)')
    parser.add_argument('--decimal', action='store_true', help='Выводить операнды в десятичном виде')
    args = parser.parse_args()

    try:
        with open(args.input, 'rb') as f:
            data = f.read()

        start = parse_number(args.start)
        end = parse_number(args.end) if args.end else None

        disasm = Disassembler(hex_operands=not args.decimal)
        listing = disasm.format_listing(data, start=start, end=end)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(listing + '\n')
            print(f'Disassembled {len(data)} bytes -> {args.output}')
        else:
            print(listing)
    except Exception as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
