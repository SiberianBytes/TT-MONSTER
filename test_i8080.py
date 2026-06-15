#!/usr/bin/env python3
"""Тесты ассемблера, дизасsemblера и CPU i8080."""

import re

from i8080_core import Assembler, Disassembler, I8080CPU


def test_lda_symbol_address():
    a = Assembler()
    a.assemble('ORG 100H\nA: LDA 200H\nB: NOP\n')
    assert a.symbols['A'] == 0x100, f"A={a.symbols['A']:#x}"
    assert a.symbols['B'] == 0x103, f"B={a.symbols['B']:#x}"
    print('OK: symbol addresses after LDA')


def test_org_padding():
    a = Assembler()
    binary = a.assemble('.ORG 100H\nNOP\n')
    assert len(binary) == 0x101, f'len={len(binary)}'
    assert binary[0x100] == 0x00
    print('OK: ORG padding')


def test_instruction_directives():
    expected = []
    with open('i8080_instruction_directives.asm', encoding='utf-8') as f:
        for line in f:
            m = re.search(r';\s*([0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*)', line)
            if m:
                for byte in m.group(1).split():
                    expected.append(int(byte, 16))

    with open('i8080_instruction_directives.asm', encoding='utf-8') as f:
        actual = list(Assembler().assemble(f.read()))

    start = 0x3E8
    act = actual[start:start + len(expected)]
    mismatches = [(i, e, a) for i, (e, a) in enumerate(zip(expected, act)) if e != a]
    assert not mismatches, f'Instruction encoding mismatches: {mismatches[:5]}'
    print(f'OK: all {len(expected)} instruction bytes match reference')


def test_disasm_coverage():
    with open('i8080_instruction_directives.asm', encoding='utf-8') as f:
        binary = Assembler().assemble(f.read())
    insns = Disassembler().disassemble(binary, start=0x3E8)
    unknown = [i for i in insns if i.mnemonic == 'DB']
    print(f'Disassembled {len(insns)} instructions, unknown DB: {len(unknown)}')
    assert not unknown, f'Unknown opcodes: {unknown[:5]}'


def test_cpu_add():
    cpu = I8080CPU()
    prog = Assembler().assemble('ORG 100H\nMVI A,5\nMVI B,3\nADD B\nHLT\n')
    cpu.load_program(prog, 0)
    cpu.reset(0x100)
    steps = cpu.run(100)
    assert cpu.state.a == 8, f'A={cpu.state.a}'
    assert cpu.state.halted
    print(f'OK: ADD 5+3=8 in {steps} steps')


def test_round_trip():
    src = 'ORG 200H\nSTART: LXI H,0300H\nMVI M,0AAH\nINX H\nHLT\n'
    binary = Assembler().assemble(src)
    listing = Disassembler().format_listing(binary, start=0x200)
    assert 'LXI H,0300H' in listing
    assert 'MVI M,AAH' in listing
    print('OK: round-trip listing')


if __name__ == '__main__':
    test_lda_symbol_address()
    test_org_padding()
    test_instruction_directives()
    test_disasm_coverage()
    test_cpu_add()
    test_round_trip()
    print('All tests passed!')
