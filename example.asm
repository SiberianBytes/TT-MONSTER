.ORG    0100H       ; Начало программы
START:  LXI     H,MSG      ; Загрузка адреса сообщения
LOOP:   MOV     A,M        ; Загрузка символа
        CPI     0          ; Проверка на конец строки
        JZ      EXIT       ; Если конец, выход
        CALL    PRINT      ; Вывод символа
        INX     H          ; Следующий символ
        JMP     LOOP       ; Повтор
EXIT:   HLT               ; Останов

PRINT:  PUSH    PSW        ; Сохранение регистров
        MOV     E,A
        MVI     C,02H      ; Функция вывода символа
        CALL    5          ; Вызов BDOS
        POP     PSW        ; Восстановление регистров
        RET

MSG:    .DB     "Hello, World!",0