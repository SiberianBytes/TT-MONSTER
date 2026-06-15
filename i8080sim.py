#!/usr/bin/env python3
"""GUI симулятор Intel 8080 с ассемблером и дизасsemblером."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from i8080_core import Assembler, Disassembler, I8080CPU, parse_number


class I8080SimulatorApp:
    REFRESH_MS = 200

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title('Intel 8080 Simulator')
        self.root.geometry('1200x780')
        self.root.minsize(960, 640)

        self.cpu = I8080CPU()
        self.org_address = 0
        self.program_end = 0
        self.running = False
        self.after_id: str | None = None

        self._build_ui()
        self._load_example()

    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self.root, padding=4)
        toolbar.pack(fill=tk.X)

        buttons = [
            ('Открыть .asm', self.open_asm),
            ('Сохранить .asm', self.save_asm),
            ('Ассемблировать', self.assemble_source),
            ('Загрузить .bin', self.load_bin),
            ('Сохранить .bin', self.save_bin),
            ('Сброс', self.reset_cpu),
            ('Шаг', self.step_once),
            ('Запуск', self.run_cpu),
            ('Стоп', self.stop_cpu),
        ]
        for text, command in buttons:
            ttk.Button(toolbar, text=text, command=command).pack(side=tk.LEFT, padx=2)

        ttk.Label(toolbar, text='  PC:').pack(side=tk.LEFT, padx=(12, 0))
        self.pc_var = tk.StringVar(value='0000H')
        ttk.Entry(toolbar, textvariable=self.pc_var, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text='Установить PC', command=self.set_pc).pack(side=tk.LEFT, padx=2)

        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        left = ttk.Frame(paned)
        paned.add(left, weight=2)
        right = ttk.Frame(paned)
        paned.add(right, weight=3)

        src_frame = ttk.LabelFrame(left, text='Исходный код (ассемблер)', padding=4)
        src_frame.pack(fill=tk.BOTH, expand=True)
        self.source_text = scrolledtext.ScrolledText(
            src_frame, wrap=tk.NONE, font=('Consolas', 10), undo=True
        )
        self.source_text.pack(fill=tk.BOTH, expand=True)

        dis_frame = ttk.LabelFrame(left, text='Дизасsemblированный листинг', padding=4)
        dis_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        self.disasm_text = scrolledtext.ScrolledText(
            dis_frame, wrap=tk.NONE, font=('Consolas', 10), state=tk.DISABLED
        )
        self.disasm_text.pack(fill=tk.BOTH, expand=True)

        reg_frame = ttk.LabelFrame(right, text='Регистры и флаги', padding=6)
        reg_frame.pack(fill=tk.X)

        self.reg_labels: dict[str, tk.StringVar] = {}
        grid = ttk.Frame(reg_frame)
        grid.pack(fill=tk.X)
        for idx, name in enumerate(['A', 'B', 'C', 'D', 'E', 'H', 'L', 'SP', 'PC']):
            var = tk.StringVar(value='00H')
            self.reg_labels[name] = var
            row, col = divmod(idx, 3)
            ttk.Label(grid, text=f'{name}:').grid(row=row, column=col * 2, sticky=tk.W, padx=2, pady=2)
            ttk.Label(grid, textvariable=var, width=8).grid(row=row, column=col * 2 + 1, sticky=tk.W, padx=2)

        self.flags_var = tk.StringVar(value='')
        ttk.Label(reg_frame, textvariable=self.flags_var).pack(anchor=tk.W, pady=(4, 0))
        self.status_var = tk.StringVar(value='Готов')
        ttk.Label(reg_frame, textvariable=self.status_var).pack(anchor=tk.W)

        mem_notebook = ttk.Notebook(right)
        mem_notebook.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        mem_tab = ttk.Frame(mem_notebook)
        mem_notebook.add(mem_tab, text='Память')
        mem_ctrl = ttk.Frame(mem_tab, padding=4)
        mem_ctrl.pack(fill=tk.X)
        ttk.Label(mem_ctrl, text='Адрес:').pack(side=tk.LEFT)
        self.mem_addr_var = tk.StringVar(value='0000H')
        ttk.Entry(mem_ctrl, textvariable=self.mem_addr_var, width=10).pack(side=tk.LEFT, padx=4)
        ttk.Button(mem_ctrl, text='Показать', command=self.refresh_memory_view).pack(side=tk.LEFT)
        ttk.Button(mem_ctrl, text='След. страница', command=self.next_mem_page).pack(side=tk.LEFT, padx=4)

        self.memory_text = scrolledtext.ScrolledText(
            mem_tab, wrap=tk.NONE, font=('Consolas', 9), height=18, state=tk.DISABLED
        )
        self.memory_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        io_tab = ttk.Frame(mem_notebook)
        mem_notebook.add(io_tab, text='Порты ввода')
        io_ctrl = ttk.Frame(io_tab, padding=4)
        io_ctrl.pack(fill=tk.X)
        ttk.Label(io_ctrl, text='Порт:').pack(side=tk.LEFT)
        self.io_port_var = tk.StringVar(value='00H')
        ttk.Entry(io_ctrl, textvariable=self.io_port_var, width=6).pack(side=tk.LEFT, padx=2)
        ttk.Label(io_ctrl, text='Значение:').pack(side=tk.LEFT)
        self.io_value_var = tk.StringVar(value='00H')
        ttk.Entry(io_ctrl, textvariable=self.io_value_var, width=6).pack(side=tk.LEFT, padx=2)
        ttk.Button(io_ctrl, text='Установить', command=self.set_input_port).pack(side=tk.LEFT, padx=4)

        self.io_text = scrolledtext.ScrolledText(
            io_tab, wrap=tk.NONE, font=('Consolas', 9), height=8, state=tk.DISABLED
        )
        self.io_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        out_tab = ttk.Frame(mem_notebook)
        mem_notebook.add(out_tab, text='Порты вывода')
        self.out_text = scrolledtext.ScrolledText(
            out_tab, wrap=tk.NONE, font=('Consolas', 9), state=tk.DISABLED
        )
        self.out_text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

    def _load_example(self) -> None:
        example = """; Пример программы i8080
.ORG 0100H

START:
        MVI     A,05H
        MVI     B,03H
        ADD     B
        STA     RESULT
        HLT

RESULT: .DB 00H
"""
        self.source_text.delete('1.0', tk.END)
        self.source_text.insert('1.0', example)
        self.refresh_all()

    def _fmt8(self, value: int) -> str:
        return f'{value & 0xFF:02X}H'

    def _fmt16(self, value: int) -> str:
        return f'{value & 0xFFFF:04X}H'

    def open_asm(self) -> None:
        path = filedialog.askopenfilename(filetypes=[('Assembly', '*.asm'), ('All', '*.*')])
        if not path:
            return
        for encoding in ('utf-8', 'cp1251', 'cp1252'):
            try:
                with open(path, 'r', encoding=encoding) as f:
                    self.source_text.delete('1.0', tk.END)
                    self.source_text.insert('1.0', f.read())
                break
            except UnicodeDecodeError:
                continue
        self.refresh_all()

    def save_asm(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension='.asm', filetypes=[('Assembly', '*.asm')]
        )
        if path:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.source_text.get('1.0', tk.END))

    def assemble_source(self) -> None:
        source = self.source_text.get('1.0', tk.END)
        try:
            assembler = Assembler()
            binary = assembler.assemble(source)
            self.org_address = 0
            for line in source.split('\n'):
                line = line.split(';')[0].strip().upper()
                if line.startswith('.ORG') or line.startswith('ORG'):
                    parts = line.replace('.', '').split(None, 1)
                    if len(parts) == 2:
                        self.org_address = parse_number(parts[1])
                        break

            self.cpu.reset(pc=self.org_address)
            self.cpu.load_program(binary, 0)
            self.program_end = len(binary)
            self.status_var.set(
                f'Ассемблировано: {len(binary)} байт по адресу {self._fmt16(self.org_address)}'
            )
            self.update_disasm()
            self.refresh_registers()
            self.refresh_memory_view()
        except Exception as exc:
            messagebox.showerror('Ошибка ассемблирования', str(exc))

    def load_bin(self) -> None:
        path = filedialog.askopenfilename(filetypes=[('Binary', '*.bin'), ('All', '*.*')])
        if not path:
            return
        with open(path, 'rb') as f:
            data = f.read()
        try:
            addr = parse_number(self.mem_addr_var.get())
        except ValueError:
            addr = 0
        self.cpu.load_program(data, addr)
        self.org_address = addr
        self.program_end = addr + len(data)
        self.cpu.reset(pc=addr)
        self.status_var.set(f'Загружено {len(data)} байт по адресу {self._fmt16(addr)}')
        self.update_disasm()
        self.refresh_all()

    def save_bin(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension='.bin', filetypes=[('Binary', '*.bin')]
        )
        if not path:
            return
        start = self.org_address
        end = max(self.program_end, start + 1)
        with open(path, 'wb') as f:
            f.write(bytes(self.cpu.memory[start:end]))

    def reset_cpu(self) -> None:
        self.stop_cpu()
        self.cpu.reset(pc=self.org_address)
        self.status_var.set('Сброс выполнен')
        self.refresh_all()

    def set_pc(self) -> None:
        try:
            self.cpu.state.pc = parse_number(self.pc_var.get()) & 0xFFFF
            self.cpu.state.halted = False
            self.refresh_registers()
        except ValueError as exc:
            messagebox.showerror('Ошибка', str(exc))

    def step_once(self) -> None:
        if self.cpu.state.halted:
            self.status_var.set('Процессор остановлен (HLT)')
            return
        if self.cpu.last_error:
            messagebox.showerror('Ошибка CPU', self.cpu.last_error)
            return
        self.cpu.step()
        self._post_step_update()

    def run_cpu(self) -> None:
        if self.cpu.state.halted:
            self.cpu.state.halted = False
        self.running = True
        self.status_var.set('Выполнение...')
        self._run_loop()

    def _run_loop(self) -> None:
        if not self.running:
            return
        if self.cpu.state.halted:
            self.status_var.set('Остановлено (HLT)')
            self.running = False
            self.refresh_all()
            return
        if self.cpu.last_error:
            self.status_var.set(f'Ошибка: {self.cpu.last_error}')
            self.running = False
            return
        for _ in range(100):
            if self.cpu.state.halted or self.cpu.last_error:
                break
            self.cpu.step()
        self._post_step_update()
        self.after_id = self.root.after(self.REFRESH_MS, self._run_loop)

    def stop_cpu(self) -> None:
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def _post_step_update(self) -> None:
        self.refresh_registers()
        self.refresh_memory_view()
        self.refresh_io_views()
        self.highlight_pc_line()
        if self.cpu.state.halted:
            self.status_var.set('Остановлено (HLT)')
            self.running = False

    def refresh_all(self) -> None:
        self.refresh_registers()
        self.refresh_memory_view()
        self.refresh_io_views()
        self.update_disasm()
        self.highlight_pc_line()

    def refresh_registers(self) -> None:
        s = self.cpu.state
        for name in ('A', 'B', 'C', 'D', 'E', 'H', 'L'):
            self.reg_labels[name].set(self._fmt8(getattr(s, name.lower())))
        self.reg_labels['SP'].set(self._fmt16(s.sp))
        self.reg_labels['PC'].set(self._fmt16(s.pc))
        self.pc_var.set(self._fmt16(s.pc))
        self.flags_var.set(
            f"Флаги: {self.cpu.flags_string()}  |  Циклы: {s.cycles}  |  "
            f"IE: {'1' if s.interrupts_enabled else '0'}"
        )

    def refresh_memory_view(self) -> None:
        try:
            base = parse_number(self.mem_addr_var.get()) & 0xFFFF
        except ValueError:
            base = 0
            self.mem_addr_var.set('0000H')

        lines = []
        for row in range(16):
            addr = (base + row * 16) & 0xFFFF
            cells = [f'{self.cpu.memory[(addr + i) & 0xFFFF]:02X}' for i in range(16)]
            marker = '>' if addr <= self.cpu.state.pc < addr + 16 else ' '
            lines.append(f'{marker}{addr:04X}H  ' + ' '.join(cells))

        self.memory_text.configure(state=tk.NORMAL)
        self.memory_text.delete('1.0', tk.END)
        self.memory_text.insert('1.0', '\n'.join(lines))
        self.memory_text.configure(state=tk.DISABLED)

    def next_mem_page(self) -> None:
        try:
            base = parse_number(self.mem_addr_var.get())
        except ValueError:
            base = 0
        self.mem_addr_var.set(self._fmt16(base + 256))
        self.refresh_memory_view()

    def refresh_io_views(self) -> None:
        in_lines = [f'Порт {p:02X}H = {v:02X}H' for p, v in sorted(self.cpu.ports_in.items())]
        out_lines = [f'Порт {p:02X}H = {v:02X}H' for p, v in sorted(self.cpu.ports_out.items())]

        self.io_text.configure(state=tk.NORMAL)
        self.io_text.delete('1.0', tk.END)
        self.io_text.insert('1.0', '\n'.join(in_lines) if in_lines else '(нет данных)')
        self.io_text.configure(state=tk.DISABLED)

        self.out_text.configure(state=tk.NORMAL)
        self.out_text.delete('1.0', tk.END)
        self.out_text.insert('1.0', '\n'.join(out_lines) if out_lines else '(нет данных)')
        self.out_text.configure(state=tk.DISABLED)

    def set_input_port(self) -> None:
        try:
            port = parse_number(self.io_port_var.get()) & 0xFF
            value = parse_number(self.io_value_var.get()) & 0xFF
            self.cpu.ports_in[port] = value
            self.refresh_io_views()
        except ValueError as exc:
            messagebox.showerror('Ошибка', str(exc))

    def update_disasm(self) -> None:
        start = self.org_address
        end = self.program_end
        if end <= start:
            return
        data = bytes(self.cpu.memory[start:end])
        listing = Disassembler().format_listing(data, start=start)
        self.disasm_text.configure(state=tk.NORMAL)
        self.disasm_text.delete('1.0', tk.END)
        self.disasm_text.insert('1.0', listing)
        self.disasm_text.configure(state=tk.DISABLED)

    def highlight_pc_line(self) -> None:
        self.disasm_text.configure(state=tk.NORMAL)
        self.disasm_text.tag_remove('pc', '1.0', tk.END)
        pc = self.cpu.state.pc
        target = f'{pc:04X}H'
        idx = self.disasm_text.search(target, '1.0', tk.END)
        if idx:
            end = f'{idx}+4c'
            self.disasm_text.tag_add('pc', idx, end)
            self.disasm_text.tag_config('pc', background='#FFE082')
            self.disasm_text.see(idx)
        self.disasm_text.configure(state=tk.DISABLED)


def main() -> None:
    root = tk.Tk()
    style = ttk.Style()
    if 'vista' in style.theme_names():
        style.theme_use('vista')
    I8080SimulatorApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
