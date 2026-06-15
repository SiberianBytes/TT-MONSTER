; Тест команд ввода-вывода i8080
        ORG     1000H

START:  IN      10H             ; DB 10
        IN      20H             ; DB 20
        IN      0FFH            ; DB FF
        IN      0               ; DB 00
        
        OUT     10H             ; D3 10
        OUT     20H             ; D3 20
        OUT     0FFH            ; D3 FF
        OUT     0               ; D3 00
        
        ; Тест с символами
        IN      PORT1           ; DB 42
        OUT     PORT2           ; D3 84

        EQU     PORT1,42H
        EQU     PORT2,84H 