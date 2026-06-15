"""Общий модуль: ассемблер, дизассемблер и эмулятор Intel 8080."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

REGISTERS = {'B': 0, 'C': 1, 'D': 2, 'E': 3, 'H': 4, 'L': 5, 'M': 6, 'A': 7}
REG_NAMES = ['B', 'C', 'D', 'E', 'H', 'L', 'M', 'A']
REG_PAIRS = {'B': 0, 'D': 1, 'H': 2, 'SP': 3, 'PSW': 3}
PAIR_NAMES = ['B', 'D', 'H', 'SP']


@dataclass
class Instruction:
    opcode: int
    size: int


INSTRUCTIONS: Dict[str, Instruction] = {
    'MOV': Instruction(0x40, 1), 'MVI': Instruction(0x06, 2), 'LXI': Instruction(0x01, 3),
    'LDA': Instruction(0x3A, 3), 'STA': Instruction(0x32, 3), 'LHLD': Instruction(0x2A, 3),
    'SHLD': Instruction(0x22, 3), 'LDAX': Instruction(0x0A, 1), 'STAX': Instruction(0x02, 1),
    'XCHG': Instruction(0xEB, 1), 'XTHL': Instruction(0xE3, 1), 'SPHL': Instruction(0xF9, 1),
    'PCHL': Instruction(0xE9, 1),
    'ADD': Instruction(0x80, 1), 'ADI': Instruction(0xC6, 2), 'ADC': Instruction(0x88, 1),
    'ACI': Instruction(0xCE, 2), 'SUB': Instruction(0x90, 1), 'SUI': Instruction(0xD6, 2),
    'SBB': Instruction(0x98, 1), 'SBI': Instruction(0xDE, 2), 'INR': Instruction(0x04, 1),
    'DCR': Instruction(0x05, 1), 'INX': Instruction(0x03, 1), 'DCX': Instruction(0x0B, 1),
    'DAD': Instruction(0x09, 1), 'DAA': Instruction(0x27, 1),
    'ANA': Instruction(0xA0, 1), 'ANI': Instruction(0xE6, 2), 'ORA': Instruction(0xB0, 1),
    'ORI': Instruction(0xF6, 2), 'XRA': Instruction(0xA8, 1), 'XRI': Instruction(0xEE, 2),
    'CMP': Instruction(0xB8, 1), 'CPI': Instruction(0xFE, 2),
    'RLC': Instruction(0x07, 1), 'RRC': Instruction(0x0F, 1), 'RAL': Instruction(0x17, 1),
    'RAR': Instruction(0x1F, 1),
    'PUSH': Instruction(0xC5, 1), 'POP': Instruction(0xC1, 1),
    'JMP': Instruction(0xC3, 3), 'JNZ': Instruction(0xC2, 3), 'JZ': Instruction(0xCA, 3),
    'JNC': Instruction(0xD2, 3), 'JC': Instruction(0xDA, 3), 'JPO': Instruction(0xE2, 3),
    'JPE': Instruction(0xEA, 3), 'JP': Instruction(0xF2, 3), 'JM': Instruction(0xFA, 3),
    'CALL': Instruction(0xCD, 3), 'CNZ': Instruction(0xC4, 3), 'CZ': Instruction(0xCC, 3),
    'CNC': Instruction(0xD4, 3), 'CC': Instruction(0xDC, 3), 'CPO': Instruction(0xE4, 3),
    'CPE': Instruction(0xEC, 3), 'CP': Instruction(0xF4, 3), 'CM': Instruction(0xFC, 3),
    'RET': Instruction(0xC9, 1), 'RNZ': Instruction(0xC0, 1), 'RZ': Instruction(0xC8, 1),
    'RNC': Instruction(0xD0, 1), 'RC': Instruction(0xD8, 1), 'RPO': Instruction(0xE0, 1),
    'RPE': Instruction(0xE8, 1), 'RP': Instruction(0xF0, 1), 'RM': Instruction(0xF8, 1),
    'RST': Instruction(0xC7, 1),
    'EI': Instruction(0xFB, 1), 'DI': Instruction(0xF3, 1),
    'CMA': Instruction(0x2F, 1), 'CMC': Instruction(0x3F, 1), 'STC': Instruction(0x37, 1),
    'NOP': Instruction(0x00, 1), 'HLT': Instruction(0x76, 1),
    'IN': Instruction(0xDB, 2), 'OUT': Instruction(0xD3, 2),
}

IMM8 = {'ADI', 'ACI', 'SUI', 'SBI', 'ANI', 'ORI', 'XRI', 'CPI', 'IN', 'OUT'}
REG1 = {'ADD', 'ADC', 'SUB', 'SBB', 'ANA', 'ORA', 'XRA', 'CMP'}
REG1_INR = {'INR', 'DCR'}
REGP1 = {'PUSH', 'POP', 'INX', 'DCX', 'DAD', 'LDAX', 'STAX'}
ADDR16 = {'JMP', 'CALL', 'JNZ', 'JZ', 'JNC', 'JC', 'JPO', 'JPE', 'JP', 'JM',
          'CNZ', 'CZ', 'CNC', 'CC', 'CPO', 'CPE', 'CP', 'CM',
          'LDA', 'LHLD', 'STA', 'SHLD'}
IMPLICIT = {'NOP', 'HLT', 'EI', 'DI', 'CMA', 'CMC', 'STC', 'DAA',
            'RLC', 'RRC', 'RAL', 'RAR', 'XCHG', 'XTHL', 'SPHL', 'PCHL',
            'RET', 'RNZ', 'RZ', 'RNC', 'RC', 'RPO', 'RPE', 'RP', 'RM'}


def parse_number(value: str) -> int:
    value = value.strip()
    if not value:
        raise ValueError('Empty number')
    upper = value.upper()
    if upper.endswith('H'):
        return int(value[:-1], 16)
    if value.startswith('0x') or value.startswith('$'):
        return int(value.replace('$', '0x'), 16)
    if value.startswith('0b') or value.startswith('0B'):
        return int(value, 2)
    if value.startswith('0o') or value.startswith('0O'):
        return int(value, 8)
    if len(value) > 1 and value[0] == '0' and value[1].isdigit():
        return int(value, 8)
    return int(value, 10)


def format_number(value: int, hex_style: bool = True) -> str:
    if hex_style:
        return f'{value:04X}H' if value > 0xFF else f'{value:02X}H'
    return str(value)


class Assembler:
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.instructions = INSTRUCTIONS
        self.registers = REGISTERS
        self.reg_pairs = REG_PAIRS
        self.symbols: Dict[str, int] = {}
        self.current_address = 0
        self.output: List[int] = []
        self.fixups: List[Tuple[int, str]] = []

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    def parse_operand(self, operand: str) -> Optional[int]:
        operand = operand.strip()
        if not operand:
            raise ValueError('Empty operand')
        try:
            return parse_number(operand)
        except ValueError:
            if operand in self.symbols:
                return self.symbols[operand]
            return None

    def _pad_to_address(self, address: int) -> None:
        while self.current_address < address:
            self.output.append(0)
            self.current_address += 1

    def handle_directive(self, directive: str, operands: List[str]) -> None:
        self._log(f'Handling directive: {directive} with operands: {operands}')
        if directive == 'ORG':
            if len(operands) != 1:
                raise ValueError(f'ORG requires 1 operand, got {len(operands)}')
            target = parse_number(operands[0])
            self._pad_to_address(target)
        elif directive == 'EQU':
            equ_ops = operands
            if len(equ_ops) == 1 and ' ' in equ_ops[0]:
                equ_ops = equ_ops[0].split(None, 1)
            if len(equ_ops) != 2:
                raise ValueError(f'EQU requires 2 operands, got {len(operands)}')
            symbol, value = equ_ops
            self.symbols[symbol] = parse_number(value)
        elif directive == 'DB':
            for op in operands:
                if not op:
                    raise ValueError('Empty operand for DB')
                if op.startswith('"') and op.endswith('"'):
                    for char in op.strip('"'):
                        self.output.append(ord(char))
                        self.current_address += 1
                    continue
                value = self.parse_operand(op)
                if value is not None:
                    self.output.append(value & 0xFF)
                    self.current_address += 1
                else:
                    self.fixups.append((len(self.output), op))
                    self.output.append(0)
                    self.current_address += 1
        elif directive == 'DW':
            for op in operands:
                if not op:
                    raise ValueError('Empty operand for DW')
                value = self.parse_operand(op)
                if value is not None:
                    self.output.extend([value & 0xFF, (value >> 8) & 0xFF])
                    self.current_address += 2
                else:
                    self.fixups.append((len(self.output), op))
                    self.output.extend([0, 0])
                    self.current_address += 2
        elif directive == 'END':
            pass
        else:
            raise ValueError(f'Unknown directive: {directive}')

    def handle_instruction(self, mnemonic: str, operands: List[str]) -> None:
        self._log(f'Handling instruction: {mnemonic} with operands: {operands}')
        if mnemonic not in self.instructions:
            raise ValueError(f'Unknown instruction: {mnemonic}')

        instr = self.instructions[mnemonic]
        opcode = instr.opcode
        start_len = len(self.output)

        if mnemonic == 'MOV':
            if len(operands) != 2:
                raise ValueError(f'MOV requires 2 operands, got {len(operands)}')
            dst, src = operands
            if dst not in self.registers or src not in self.registers:
                raise ValueError(f'Invalid registers for MOV: {dst}, {src}')
            self.output.append(0x40 | (self.registers[dst] << 3) | self.registers[src])

        elif mnemonic == 'MVI':
            if len(operands) != 2:
                raise ValueError(f'MVI requires 2 operands, got {len(operands)}')
            reg, value = operands
            if reg not in self.registers:
                raise ValueError(f'Invalid register for MVI: {reg}')
            self.output.append(0x06 | (self.registers[reg] << 3))
            value_parsed = self.parse_operand(value)
            if value_parsed is not None:
                self.output.append(value_parsed & 0xFF)
            else:
                self.fixups.append((len(self.output), value))
                self.output.append(0)

        elif mnemonic in IMM8:
            if len(operands) != 1:
                raise ValueError(f'{mnemonic} requires 1 operand, got {len(operands)}')
            self.output.append(opcode)
            value_parsed = self.parse_operand(operands[0])
            if value_parsed is not None:
                self.output.append(value_parsed & 0xFF)
            else:
                self.fixups.append((len(self.output), operands[0]))
                self.output.append(0)

        elif mnemonic == 'LXI':
            if len(operands) != 2:
                raise ValueError(f'LXI requires 2 operands, got {len(operands)}')
            reg, value = operands
            if reg not in self.reg_pairs:
                raise ValueError(f'Invalid register pair for LXI: {reg}')
            self.output.append(0x01 | (self.reg_pairs[reg] << 4))
            value_parsed = self.parse_operand(value)
            if value_parsed is not None:
                self.output.extend([value_parsed & 0xFF, (value_parsed >> 8) & 0xFF])
            else:
                self.fixups.append((len(self.output), value))
                self.output.extend([0, 0])

        elif mnemonic in REGP1:
            if len(operands) != 1:
                raise ValueError(f'{mnemonic} requires 1 operand, got {len(operands)}')
            reg = operands[0]
            if reg not in self.reg_pairs:
                raise ValueError(f'Invalid register pair for {mnemonic}: {reg}')
            self.output.append(opcode | (self.reg_pairs[reg] << 4))

        elif mnemonic in REG1:
            if len(operands) != 1:
                raise ValueError(f'{mnemonic} requires 1 operand, got {len(operands)}')
            reg = operands[0]
            if reg not in self.registers:
                raise ValueError(f'Invalid register for {mnemonic}: {reg}')
            self.output.append(opcode | self.registers[reg])

        elif mnemonic in REG1_INR:
            if len(operands) != 1:
                raise ValueError(f'{mnemonic} requires 1 operand, got {len(operands)}')
            reg = operands[0]
            if reg not in self.registers:
                raise ValueError(f'Invalid register for {mnemonic}: {reg}')
            self.output.append(opcode | (self.registers[reg] << 3))

        elif mnemonic == 'RST':
            if len(operands) != 1:
                raise ValueError(f'RST requires 1 operand, got {len(operands)}')
            num = parse_number(operands[0])
            if not 0 <= num <= 7:
                raise ValueError('RST number must be between 0 and 7')
            self.output.append(0xC7 | (num << 3))

        elif mnemonic in ADDR16:
            if len(operands) != 1:
                raise ValueError(f'{mnemonic} requires 1 operand, got {len(operands)}')
            self.output.append(opcode)
            addr_parsed = self.parse_operand(operands[0])
            if addr_parsed is not None:
                self.output.extend([addr_parsed & 0xFF, (addr_parsed >> 8) & 0xFF])
            else:
                self.fixups.append((len(self.output), operands[0]))
                self.output.extend([0, 0])

        elif mnemonic in IMPLICIT:
            if operands:
                raise ValueError(f'{mnemonic} requires no operands, got {len(operands)}')
            self.output.append(opcode)

        else:
            self.output.append(opcode)
            for op in operands:
                value = self.parse_operand(op)
                if value is not None:
                    self.output.append(value & 0xFF)
                else:
                    self.fixups.append((len(self.output), op))
                    self.output.append(0)

        emitted = len(self.output) - start_len
        if emitted != instr.size:
            raise ValueError(
                f'Internal error: {mnemonic} emitted {emitted} bytes, expected {instr.size}'
            )
        self.current_address += instr.size

    def assemble(self, source: str) -> bytes:
        for line_no, line in enumerate(source.split('\n'), 1):
            line = re.sub(r';.*$', '', line).strip()
            if not line:
                continue
            self._log(f'Processing line {line_no}: {line}')

            if ':' in line:
                label, rest = line.split(':', 1)
                label = label.strip()
                if label:
                    self.symbols[label] = self.current_address
                line = rest.strip()
                if not line:
                    continue

            parts = line.split(None, 1)
            mnemonic = parts[0].upper()
            operands: List[str] = []
            if len(parts) > 1:
                if '"' in parts[1]:
                    operand_parts = re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', parts[1])
                    operands = [op.strip() for op in operand_parts if op.strip()]
                else:
                    operands = [op.strip() for op in parts[1].split(',') if op.strip()]

            if mnemonic.startswith('.') or mnemonic in ['ORG', 'EQU', 'DB', 'DW', 'END']:
                directive = mnemonic[1:] if mnemonic.startswith('.') else mnemonic
                self.handle_directive(directive, operands)
            else:
                self.handle_instruction(mnemonic, operands)

        for pos, symbol in self.fixups:
            if symbol not in self.symbols:
                raise ValueError(f'Undefined symbol: {symbol}')
            value = self.symbols[symbol]
            if pos + 1 < len(self.output):
                self.output[pos] = value & 0xFF
                self.output[pos + 1] = (value >> 8) & 0xFF
            else:
                self.output[pos] = value & 0xFF

        return bytes(self.output)


@dataclass
class DisassembledInstruction:
    address: int
    size: int
    bytes: bytes
    mnemonic: str
    operands: str


class Disassembler:
    def __init__(self, hex_operands: bool = True):
        self.hex_operands = hex_operands

    def _fmt(self, value: int) -> str:
        return format_number(value, self.hex_operands)

    def disassemble_one(self, memory: bytes, address: int) -> DisassembledInstruction:
        if address < 0 or address >= len(memory):
            raise IndexError(f'Address {address:#x} out of range')
        op = memory[address]
        start = address

        if op == 0x00:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'NOP', '')
        if op == 0x76:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'HLT', '')
        if op == 0x07:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'RLC', '')
        if op == 0x0F:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'RRC', '')
        if op == 0x17:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'RAL', '')
        if op == 0x1F:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'RAR', '')
        if op == 0x27:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'DAA', '')
        if op == 0x2F:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'CMA', '')
        if op == 0x37:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'STC', '')
        if op == 0x3F:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'CMC', '')
        if op == 0xEB:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'XCHG', '')
        if op == 0xE3:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'XTHL', '')
        if op == 0xE9:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'PCHL', '')
        if op == 0xF3:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'DI', '')
        if op == 0xF9:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'SPHL', '')
        if op == 0xFB:
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'EI', '')

        if 0x40 <= op <= 0x7F and op != 0x76:
            dst = REG_NAMES[(op >> 3) & 7]
            src = REG_NAMES[op & 7]
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'MOV', f'{dst},{src}')

        if (op & 0xC7) == 0x06:
            reg = REG_NAMES[(op >> 3) & 7]
            imm = memory[address + 1] if address + 1 < len(memory) else 0
            return DisassembledInstruction(start, 2, memory[start:start + 2], 'MVI', f'{reg},{self._fmt(imm)}')

        single_map = {
            0x80: ('ADD', 'B'), 0x81: ('ADD', 'C'), 0x82: ('ADD', 'D'), 0x83: ('ADD', 'E'),
            0x84: ('ADD', 'H'), 0x85: ('ADD', 'L'), 0x86: ('ADD', 'M'), 0x87: ('ADD', 'A'),
            0x88: ('ADC', 'B'), 0x89: ('ADC', 'C'), 0x8A: ('ADC', 'D'), 0x8B: ('ADC', 'E'),
            0x8C: ('ADC', 'H'), 0x8D: ('ADC', 'L'), 0x8E: ('ADC', 'M'), 0x8F: ('ADC', 'A'),
            0x90: ('SUB', 'B'), 0x91: ('SUB', 'C'), 0x92: ('SUB', 'D'), 0x93: ('SUB', 'E'),
            0x94: ('SUB', 'H'), 0x95: ('SUB', 'L'), 0x96: ('SUB', 'M'), 0x97: ('SUB', 'A'),
            0x98: ('SBB', 'B'), 0x99: ('SBB', 'C'), 0x9A: ('SBB', 'D'), 0x9B: ('SBB', 'E'),
            0x9C: ('SBB', 'H'), 0x9D: ('SBB', 'L'), 0x9E: ('SBB', 'M'), 0x9F: ('SBB', 'A'),
            0xA0: ('ANA', 'B'), 0xA1: ('ANA', 'C'), 0xA2: ('ANA', 'D'), 0xA3: ('ANA', 'E'),
            0xA4: ('ANA', 'H'), 0xA5: ('ANA', 'L'), 0xA6: ('ANA', 'M'), 0xA7: ('ANA', 'A'),
            0xA8: ('XRA', 'B'), 0xA9: ('XRA', 'C'), 0xAA: ('XRA', 'D'), 0xAB: ('XRA', 'E'),
            0xAC: ('XRA', 'H'), 0xAD: ('XRA', 'L'), 0xAE: ('XRA', 'M'), 0xAF: ('XRA', 'A'),
            0xB0: ('ORA', 'B'), 0xB1: ('ORA', 'C'), 0xB2: ('ORA', 'D'), 0xB3: ('ORA', 'E'),
            0xB4: ('ORA', 'H'), 0xB5: ('ORA', 'L'), 0xB6: ('ORA', 'M'), 0xB7: ('ORA', 'A'),
            0xB8: ('CMP', 'B'), 0xB9: ('CMP', 'C'), 0xBA: ('CMP', 'D'), 0xBB: ('CMP', 'E'),
            0xBC: ('CMP', 'H'), 0xBD: ('CMP', 'L'), 0xBE: ('CMP', 'M'), 0xBF: ('CMP', 'A'),
            0xC0: ('RNZ', ''), 0xC8: ('RZ', ''), 0xC9: ('RET', ''), 0xD0: ('RNC', ''),
            0xD8: ('RC', ''), 0xE0: ('RPO', ''), 0xE8: ('RPE', ''), 0xF0: ('RP', ''), 0xF8: ('RM', ''),
        }
        if op in single_map:
            name, operand = single_map[op]
            return DisassembledInstruction(start, 1, memory[start:start + 1], name, operand)

        if (op & 0xC7) in (0x04, 0x05):
            reg = REG_NAMES[(op >> 3) & 7]
            name = 'INR' if (op & 0xC7) == 0x04 else 'DCR'
            return DisassembledInstruction(start, 1, memory[start:start + 1], name, reg)

        if (op & 0xCF) == 0x01 and (op & 0x0F) == 0x01:
            pair = PAIR_NAMES[(op >> 4) & 3]
            lo = memory[address + 1] if address + 1 < len(memory) else 0
            hi = memory[address + 2] if address + 2 < len(memory) else 0
            addr_val = lo | (hi << 8)
            return DisassembledInstruction(
                start, 3, memory[start:start + 3], 'LXI', f'{pair},{self._fmt(addr_val)}'
            )

        if (op & 0xCF) == 0x03:
            pair = PAIR_NAMES[(op >> 4) & 3]
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'INX', pair)
        if (op & 0xCF) == 0x0B:
            pair = PAIR_NAMES[(op >> 4) & 3]
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'DCX', pair)
        if (op & 0xCF) == 0x09:
            pair = PAIR_NAMES[(op >> 4) & 3]
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'DAD', pair)
        if (op & 0xCF) == 0x0A:
            pair = PAIR_NAMES[(op >> 4) & 3]
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'LDAX', pair)
        if (op & 0xCF) == 0x02:
            pair = PAIR_NAMES[(op >> 4) & 3]
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'STAX', pair)

        push_pop = {
            0xC5: ('PUSH', 'B'), 0xD5: ('PUSH', 'D'), 0xE5: ('PUSH', 'H'), 0xF5: ('PUSH', 'PSW'),
            0xC1: ('POP', 'B'), 0xD1: ('POP', 'D'), 0xE1: ('POP', 'H'), 0xF1: ('POP', 'PSW'),
        }
        if op in push_pop:
            name, operand = push_pop[op]
            return DisassembledInstruction(start, 1, memory[start:start + 1], name, operand)

        imm8_map = {
            0xC6: 'ADI', 0xCE: 'ACI', 0xD6: 'SUI', 0xDE: 'SBI',
            0xE6: 'ANI', 0xEE: 'XRI', 0xF6: 'ORI', 0xFE: 'CPI',
            0xDB: 'IN', 0xD3: 'OUT',
        }
        if op in imm8_map:
            imm = memory[address + 1] if address + 1 < len(memory) else 0
            return DisassembledInstruction(
                start, 2, memory[start:start + 2], imm8_map[op], self._fmt(imm)
            )

        addr16_map = {
            0xC2: 'JNZ', 0xCA: 'JZ', 0xD2: 'JNC', 0xDA: 'JC', 0xE2: 'JPO', 0xEA: 'JPE',
            0xF2: 'JP', 0xFA: 'JM', 0xC3: 'JMP',
            0xC4: 'CNZ', 0xCC: 'CZ', 0xD4: 'CNC', 0xDC: 'CC', 0xE4: 'CPO', 0xEC: 'CPE',
            0xF4: 'CP', 0xFC: 'CM', 0xCD: 'CALL',
            0x3A: 'LDA', 0x32: 'STA', 0x2A: 'LHLD', 0x22: 'SHLD',
        }
        if op in addr16_map:
            lo = memory[address + 1] if address + 1 < len(memory) else 0
            hi = memory[address + 2] if address + 2 < len(memory) else 0
            addr_val = lo | (hi << 8)
            return DisassembledInstruction(
                start, 3, memory[start:start + 3], addr16_map[op], self._fmt(addr_val)
            )

        if (op & 0xC7) == 0xC7:
            rst_num = (op >> 3) & 7
            return DisassembledInstruction(start, 1, memory[start:start + 1], 'RST', str(rst_num))

        return DisassembledInstruction(start, 1, memory[start:start + 1], 'DB', self._fmt(op))

    def disassemble(
        self,
        data: bytes,
        start: int = 0,
        end: Optional[int] = None,
        labels: Optional[Dict[int, str]] = None,
    ) -> List[DisassembledInstruction]:
        labels = labels or {}
        result: List[DisassembledInstruction] = []
        address = start
        end = len(data) if end is None else min(end, len(data))
        while address < end:
            if data[address] == 0 and all(b == 0 for b in data[address:min(address + 16, end)]):
                break
            ins = self.disassemble_one(data, address)
            result.append(ins)
            address += ins.size
        return result

    def format_listing(
        self,
        data: bytes,
        start: int = 0,
        end: Optional[int] = None,
        labels: Optional[Dict[int, str]] = None,
    ) -> str:
        lines: List[str] = []
        labels = labels or {}
        for ins in self.disassemble(data, start, end, labels):
            if ins.address in labels:
                lines.append(f'{labels[ins.address]}:')
            hex_bytes = ' '.join(f'{b:02X}' for b in ins.bytes)
            operand_str = f' {ins.operands}' if ins.operands else ''
            lines.append(f'{ins.address:04X}H  {hex_bytes:<11} {ins.mnemonic}{operand_str}')
        return '\n'.join(lines)


def parity(value: int) -> bool:
    value &= 0xFF
    bits = bin(value).count('1')
    return bits % 2 == 0


@dataclass
class CPUState:
    a: int = 0
    b: int = 0
    c: int = 0
    d: int = 0
    e: int = 0
    h: int = 0
    l: int = 0
    sp: int = 0xF000
    pc: int = 0
    flags: int = 0x02
    halted: bool = False
    interrupts_enabled: bool = False
    cycles: int = 0


class I8080CPU:
    MEMORY_SIZE = 0x10000

    def __init__(self):
        self.memory = bytearray(self.MEMORY_SIZE)
        self.ports_in: Dict[int, int] = {}
        self.ports_out: Dict[int, int] = {}
        self.state = CPUState()
        self.last_error: Optional[str] = None
        self.breakpoints: set[int] = set()

    def reset(self, pc: int = 0) -> None:
        self.state = CPUState(pc=pc)
        self.last_error = None

    def load_program(self, data: bytes, address: int = 0) -> None:
        end = address + len(data)
        if end > self.MEMORY_SIZE:
            raise ValueError('Program too large for 64KB memory')
        self.memory[address:end] = data

    def get_reg(self, index: int) -> int:
        if index == 7:
            return self.state.a
        if index == 6:
            return self.memory[(self.state.h << 8) | self.state.l]
        mapping = [self.state.b, self.state.c, self.state.d, self.state.e,
                   self.state.h, self.state.l]
        return mapping[index]

    def set_reg(self, index: int, value: int) -> None:
        value &= 0xFF
        if index == 7:
            self.state.a = value
        elif index == 6:
            addr = (self.state.h << 8) | self.state.l
            self.memory[addr] = value
        elif index == 0:
            self.state.b = value
        elif index == 1:
            self.state.c = value
        elif index == 2:
            self.state.d = value
        elif index == 3:
            self.state.e = value
        elif index == 4:
            self.state.h = value
        elif index == 5:
            self.state.l = value

    def get_pair(self, index: int) -> int:
        if index == 0:
            return (self.state.b << 8) | self.state.c
        if index == 1:
            return (self.state.d << 8) | self.state.e
        if index == 2:
            return (self.state.h << 8) | self.state.l
        return self.state.sp

    def set_pair(self, index: int, value: int) -> None:
        value &= 0xFFFF
        if index == 0:
            self.state.b = (value >> 8) & 0xFF
            self.state.c = value & 0xFF
        elif index == 1:
            self.state.d = (value >> 8) & 0xFF
            self.state.e = value & 0xFF
        elif index == 2:
            self.state.h = (value >> 8) & 0xFF
            self.state.l = value & 0xFF
        else:
            self.state.sp = value

    def flag(self, bit: int) -> bool:
        return bool(self.state.flags & (1 << bit))

    def set_flag(self, bit: int, value: bool) -> None:
        if value:
            self.state.flags |= 1 << bit
        else:
            self.state.flags &= ~(1 << bit)
        self.state.flags |= 0x02

    def get_psw(self) -> int:
        return (self.state.flags << 8) | self.state.a

    def set_psw(self, value: int) -> None:
        self.state.a = value & 0xFF
        self.state.flags = (value >> 8) & 0xFF
        self.state.flags |= 0x02

    def read16(self, addr: int) -> int:
        lo = self.memory[addr & 0xFFFF]
        hi = self.memory[(addr + 1) & 0xFFFF]
        return lo | (hi << 8)

    def write16(self, addr: int, value: int) -> None:
        self.memory[addr & 0xFFFF] = value & 0xFF
        self.memory[(addr + 1) & 0xFFFF] = (value >> 8) & 0xFF

    def push(self, value: int) -> None:
        self.state.sp = (self.state.sp - 1) & 0xFFFF
        self.memory[self.state.sp] = (value >> 8) & 0xFF
        self.state.sp = (self.state.sp - 1) & 0xFFFF
        self.memory[self.state.sp] = value & 0xFF

    def pop(self) -> int:
        lo = self.memory[self.state.sp]
        self.state.sp = (self.state.sp + 1) & 0xFFFF
        hi = self.memory[self.state.sp]
        self.state.sp = (self.state.sp + 1) & 0xFFFF
        return lo | (hi << 8)

    def set_logic_flags(self, result: int) -> None:
        result &= 0xFF
        self.set_flag(7, result & 0x80 != 0)
        self.set_flag(6, result == 0)
        self.set_flag(2, parity(result))

    def set_arith_flags(self, result: int, carry: bool, aux: bool = False) -> None:
        self.set_logic_flags(result)
        self.set_flag(4, aux)
        self.set_flag(0, carry)

    def add8(self, value: int, carry_in: bool = False) -> int:
        a = self.state.a
        result = a + value + (1 if carry_in else 0)
        self.set_arith_flags(
            result,
            result > 0xFF,
            ((a & 0x0F) + (value & 0x0F) + (1 if carry_in else 0)) > 0x0F,
        )
        self.state.a = result & 0xFF
        return self.state.a

    def sub8(self, value: int, borrow_in: bool = False) -> int:
        a = self.state.a
        borrow = 1 if borrow_in else 0
        result = a - value - borrow
        self.set_arith_flags(
            result,
            a < value + borrow,
            (a & 0x0F) < (value & 0x0F) + borrow,
        )
        self.state.a = result & 0xFF
        return self.state.a

    def daa(self) -> None:
        a = self.state.a
        carry = self.flag(0)
        if self.flag(4) or (a & 0x0F) > 9:
            a += 6
            if a > 0xFF:
                carry = True
        if carry or (a & 0xF0) > 0x90:
            a += 0x60
            if a > 0xFF:
                carry = True
        self.state.a = a & 0xFF
        self.set_logic_flags(self.state.a)
        self.set_flag(0, carry)

    def step(self) -> int:
        if self.state.halted:
            return 0
        pc = self.state.pc
        if pc >= self.MEMORY_SIZE:
            self.last_error = f'PC out of range: {pc:#x}'
            self.state.halted = True
            return 0
        op = self.memory[pc]
        cycles = 4

        try:
            cycles = self._execute(op)
        except Exception as exc:
            self.last_error = str(exc)
            self.state.halted = True
            return 0

        self.state.cycles += cycles
        return cycles

    def _fetch8(self) -> int:
        val = self.memory[(self.state.pc + 1) & 0xFFFF]
        self.state.pc = (self.state.pc + 2) & 0xFFFF
        return val

    def _fetch16(self) -> int:
        lo = self.memory[(self.state.pc + 1) & 0xFFFF]
        hi = self.memory[(self.state.pc + 2) & 0xFFFF]
        self.state.pc = (self.state.pc + 3) & 0xFFFF
        return lo | (hi << 8)

    def _execute(self, op: int) -> int:
        s = self.state

        if op == 0x00:
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x76:
            s.halted = True
            s.pc = (s.pc + 1) & 0xFFFF
            return 7
        if op == 0x07:
            cy = s.a >> 7
            s.a = ((s.a << 1) | cy) & 0xFF
            self.set_flag(0, cy != 0)
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x0F:
            cy = s.a & 1
            s.a = ((s.a >> 1) | (cy << 7)) & 0xFF
            self.set_flag(0, cy != 0)
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x17:
            old_cy = self.flag(0)
            new_cy = s.a >> 7
            s.a = ((s.a << 1) | (1 if old_cy else 0)) & 0xFF
            self.set_flag(0, new_cy != 0)
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x1F:
            old_cy = self.flag(0)
            new_cy = s.a & 1
            s.a = ((s.a >> 1) | (old_cy << 7)) & 0xFF
            self.set_flag(0, new_cy != 0)
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x27:
            self.daa()
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x2F:
            s.a ^= 0xFF
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x37:
            self.set_flag(0, True)
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0x3F:
            self.set_flag(0, not self.flag(0))
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0xEB:
            b, c, d, e, h, l = s.b, s.c, s.d, s.e, s.h, s.l
            s.h, s.l, s.d, s.e = d, e, h, l
            s.b, s.c = b, c
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0xE3:
            lo = self.memory[s.sp]
            hi = self.memory[(s.sp + 1) & 0xFFFF]
            self.memory[s.sp] = s.l
            self.memory[(s.sp + 1) & 0xFFFF] = s.h
            s.l, s.h = lo, hi
            s.pc = (s.pc + 1) & 0xFFFF
            return 18
        if op == 0xE9:
            s.pc = (s.h << 8) | s.l
            return 5
        if op == 0xF3:
            s.interrupts_enabled = False
            s.pc = (s.pc + 1) & 0xFFFF
            return 4
        if op == 0xF9:
            s.sp = (s.h << 8) | s.l
            s.pc = (s.pc + 1) & 0xFFFF
            return 5
        if op == 0xFB:
            s.interrupts_enabled = True
            s.pc = (s.pc + 1) & 0xFFFF
            return 4

        if 0x40 <= op <= 0x7F and op != 0x76:
            dst = (op >> 3) & 7
            src = op & 7
            self.set_reg(dst, self.get_reg(src))
            s.pc = (s.pc + 1) & 0xFFFF
            return 5 if dst == 6 or src == 6 else 4

        if (op & 0xC7) == 0x06:
            reg = (op >> 3) & 7
            imm = self._fetch8()
            self.set_reg(reg, imm)
            return 7 if reg == 6 else 4

        if 0x80 <= op <= 0xBF:
            reg = op & 7
            val = self.get_reg(reg)
            if 0x80 <= op <= 0x87:
                self.add8(val)
            elif 0x88 <= op <= 0x8F:
                self.add8(val, self.flag(0))
            elif 0x90 <= op <= 0x97:
                self.sub8(val)
            elif 0x98 <= op <= 0x9F:
                self.sub8(val, self.flag(0))
            elif 0xA0 <= op <= 0xA7:
                result = s.a & val
                s.a = result
                self.set_logic_flags(result)
                self.set_flag(4, True)
                self.set_flag(0, False)
            elif 0xA8 <= op <= 0xAF:
                result = s.a ^ val
                s.a = result
                self.set_logic_flags(result)
                self.set_flag(4, False)
                self.set_flag(0, False)
            elif 0xB0 <= op <= 0xB7:
                result = s.a | val
                s.a = result
                self.set_logic_flags(result)
                self.set_flag(4, False)
                self.set_flag(0, False)
            else:
                self.sub8(val)
            s.pc = (s.pc + 1) & 0xFFFF
            return 7 if reg == 6 else 4

        if (op & 0xC7) == 0x05:
            reg = (op >> 3) & 7
            val = self.get_reg(reg)
            if (op & 0x08) == 0:
                val = (val - 1) & 0xFF
                self.set_flag(4, (val & 0x0F) == 0x0F)
            else:
                val = (val + 1) & 0xFF
                self.set_flag(4, (val & 0x0F) == 0)
            self.set_reg(reg, val)
            self.set_logic_flags(val)
            self.set_flag(0, False)
            s.pc = (s.pc + 1) & 0xFFFF
            return 10 if reg == 6 else 5

        if (op & 0xCF) == 0x01:
            pair = (op >> 4) & 3
            if (op & 0x0F) == 0x01:
                imm = self._fetch16()
                self.set_pair(pair, imm)
                return 10
            if (op & 0x0F) == 0x03:
                self.set_pair(pair, (self.get_pair(pair) + 1) & 0xFFFF)
                s.pc = (s.pc + 1) & 0xFFFF
                return 5
            if (op & 0x0F) == 0x0B:
                self.set_pair(pair, (self.get_pair(pair) - 1) & 0xFFFF)
                s.pc = (s.pc + 1) & 0xFFFF
                return 5
            if (op & 0x0F) == 0x09:
                hl = self.get_pair(2)
                val = self.get_pair(pair)
                result = hl + val
                self.set_flag(0, result > 0xFFFF)
                self.set_pair(2, result & 0xFFFF)
                s.pc = (s.pc + 1) & 0xFFFF
                return 10
            if (op & 0x0F) == 0x0A:
                addr = self.get_pair(pair)
                s.a = self.memory[addr]
                s.pc = (s.pc + 1) & 0xFFFF
                return 7
            if (op & 0x0F) == 0x02:
                addr = self.get_pair(pair)
                self.memory[addr] = s.a
                s.pc = (s.pc + 1) & 0xFFFF
                return 7

        if op in (0xC5, 0xD5, 0xE5, 0xF5):
            if op == 0xF5:
                self.push(self.get_psw())
            else:
                pair = (op >> 4) & 3
                self.push(self.get_pair(pair))
            s.pc = (s.pc + 1) & 0xFFFF
            return 11

        if op in (0xC1, 0xD1, 0xE1, 0xF1):
            if op == 0xF1:
                self.set_psw(self.pop())
            else:
                pair = (op >> 4) & 3
                self.set_pair(pair, self.pop())
            s.pc = (s.pc + 1) & 0xFFFF
            return 10

        ret_map = {
            0xC0: not self.flag(6), 0xC8: self.flag(6), 0xD0: not self.flag(0),
            0xD8: self.flag(0), 0xE0: not self.flag(2), 0xE8: self.flag(2),
            0xF0: not self.flag(7), 0xF8: self.flag(7), 0xC9: True,
        }
        if op in ret_map:
            if ret_map[op]:
                s.pc = self.pop()
                return 10
            s.pc = (s.pc + 1) & 0xFFFF
            return 5

        imm8_ops = {
            0xC6: lambda v: self.add8(v),
            0xCE: lambda v: self.add8(v, self.flag(0)),
            0xD6: lambda v: self.sub8(v),
            0xDE: lambda v: self.sub8(v, self.flag(0)),
            0xE6: lambda v: self._logic_imm(v, 'ana'),
            0xEE: lambda v: self._logic_imm(v, 'xra'),
            0xF6: lambda v: self._logic_imm(v, 'ora'),
            0xFE: lambda v: self.sub8(v),
        }
        if op in imm8_ops:
            imm = self._fetch8()
            imm8_ops[op](imm)
            return 7

        if op == 0xDB:
            port = self._fetch8()
            s.a = self.ports_in.get(port, 0)
            return 10
        if op == 0xD3:
            port = self._fetch8()
            self.ports_out[port] = s.a
            return 10

        jump_ops = {
            0xC2: not self.flag(6), 0xCA: self.flag(6), 0xD2: not self.flag(0),
            0xDA: self.flag(0), 0xE2: not self.flag(2), 0xEA: self.flag(2),
            0xF2: not self.flag(7), 0xFA: self.flag(7), 0xC3: True,
        }
        if op in jump_ops:
            addr = self._fetch16()
            if jump_ops[op]:
                s.pc = addr
                return 10
            return 10

        call_ops = {
            0xC4: not self.flag(6), 0xCC: self.flag(6), 0xD4: not self.flag(0),
            0xDC: self.flag(0), 0xE4: not self.flag(2), 0xEC: self.flag(2),
            0xF4: not self.flag(7), 0xFC: self.flag(7), 0xCD: True,
        }
        if op in call_ops:
            addr = self._fetch16()
            if call_ops[op]:
                self.push(s.pc & 0xFFFF)
                s.pc = addr
                return 17
            return 11

        mem_ops = {
            0x3A: 'lda', 0x32: 'sta', 0x2A: 'lhld', 0x22: 'shld',
        }
        if op in mem_ops:
            addr = self._fetch16()
            kind = mem_ops[op]
            if kind == 'lda':
                s.a = self.memory[addr]
            elif kind == 'sta':
                self.memory[addr] = s.a
            elif kind == 'lhld':
                s.l = self.memory[addr]
                s.h = self.memory[(addr + 1) & 0xFFFF]
            else:
                self.memory[addr] = s.l
                self.memory[(addr + 1) & 0xFFFF] = s.h
            return 13

        if (op & 0xC7) == 0xC7:
            vector = (op & 0x38)
            if s.interrupts_enabled:
                self.push(s.pc)
                s.pc = vector
                s.interrupts_enabled = False
                return 11
            s.pc = (s.pc + 1) & 0xFFFF
            return 5

        raise ValueError(f'Unknown opcode {op:02X}H at {s.pc - 1:04X}H')

    def _logic_imm(self, value: int, kind: str) -> None:
        if kind == 'ana':
            result = self.state.a & value
            self.state.a = result
            self.set_logic_flags(result)
            self.set_flag(4, True)
            self.set_flag(0, False)
        elif kind == 'xra':
            result = self.state.a ^ value
            self.state.a = result
            self.set_logic_flags(result)
            self.set_flag(4, False)
            self.set_flag(0, False)
        else:
            result = self.state.a | value
            self.state.a = result
            self.set_logic_flags(result)
            self.set_flag(4, False)
            self.set_flag(0, False)

    def run(self, max_steps: int = 100000) -> int:
        steps = 0
        while not self.state.halted and steps < max_steps:
            if self.state.pc in self.breakpoints:
                break
            self.step()
            steps += 1
        return steps

    def flags_string(self) -> str:
        s = self.state
        return (
            f"S={'1' if self.flag(7) else '0'} "
            f"Z={'1' if self.flag(6) else '0'} "
            f"AC={'1' if self.flag(4) else '0'} "
            f"P={'1' if self.flag(2) else '0'} "
            f"CY={'1' if self.flag(0) else '0'}"
        )
