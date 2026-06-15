#!/usr/bin/env python3
"""CLI ассемблер Intel 8080."""

import sys

from i8080_core import Assembler


def read_source(path: str) -> str:
    with open(path, 'rb') as f:
        binary_content = f.read()
    for encoding in ('utf-8', 'cp1251', 'cp1252'):
        try:
            return binary_content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError('utf-8', b'', 0, 1, 'Failed to decode file')


def main() -> None:
    if len(sys.argv) not in (3, 4):
        print(f'Usage: {sys.argv[0]} input.asm output.bin [--verbose]')
        sys.exit(1)

    verbose = '--verbose' in sys.argv or '-v' in sys.argv
    input_path = sys.argv[1]
    output_path = sys.argv[2]

    try:
        source = read_source(input_path)
        assembler = Assembler(verbose=verbose)
        binary = assembler.assemble(source)
        with open(output_path, 'wb') as f:
            f.write(binary)
        print(f'Successfully assembled {len(binary)} bytes')
        if verbose:
            print(f'Symbols: {assembler.symbols}')
    except Exception as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
