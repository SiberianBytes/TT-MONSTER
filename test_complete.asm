; Тест полной поддержки команд i8080
        ORG     1000H

START:  NOP                     ; 00
        HLT                     ; 76
        EI                      ; FB
        DI                      ; F3
        CMA                     ; 2F
        CMC                     ; 3F
        STC                     ; 37
        DAA                     ; 27
        RLC                     ; 07
        RRC                     ; 0F
        RAL                     ; 17
        RAR                     ; 1F
        XCHG                    ; EB
        XTHL                    ; E3
        SPHL                    ; F9
        PCHL                    ; E9

        ; Data Transfer Group
        MOV     A,B             ; 78
        MOV     B,C             ; 41
        MOV     C,D             ; 4A
        MOV     D,E             ; 53
        MOV     E,H             ; 5C
        MOV     H,L             ; 65
        MOV     L,A             ; 6F
        MOV     A,M             ; 7E
        MOV     M,A             ; 77

        MVI     A,55H           ; 3E 55
        MVI     B,AAH           ; 06 AA
        MVI     C,12H           ; 0E 12
        MVI     D,34H           ; 16 34
        MVI     E,56H           ; 1E 56
        MVI     H,78H           ; 26 78
        MVI     L,9AH           ; 2E 9A
        MVI     M,0FFH          ; 36 FF

        LXI     B,1234H         ; 01 34 12
        LXI     D,5678H         ; 11 78 56
        LXI     H,9ABCH         ; 21 BC 9A
        LXI     SP,0DEF0H       ; 31 F0 DE

        LDA     2000H           ; 3A 00 20
        STA     3000H           ; 32 00 30
        LHLD    4000H           ; 2A 00 40
        SHLD    5000H           ; 22 00 50
        LDAX    B               ; 0A
        STAX    D               ; 12

        ; Arithmetic Group
        ADD     A               ; 87
        ADD     B               ; 80
        ADD     C               ; 81
        ADD     D               ; 82
        ADD     E               ; 83
        ADD     H               ; 84
        ADD     L               ; 85
        ADD     M               ; 86

        ADI     42H             ; C6 42
        ADC     A               ; 8F
        ADC     B               ; 88
        ACI     24H             ; CE 24

        SUB     A               ; 97
        SUB     B               ; 90
        SUI     42H             ; D6 42
        SBB     A               ; 9F
        SBB     B               ; 98
        SBI     24H             ; DE 24

        INR     A               ; 3C
        INR     B               ; 04
        INR     C               ; 0C
        INR     D               ; 14
        INR     E               ; 1C
        INR     H               ; 24
        INR     L               ; 2C
        INR     M               ; 34

        DCR     A               ; 3D
        DCR     B               ; 05
        DCR     C               ; 0D
        DCR     D               ; 15
        DCR     E               ; 1D
        DCR     H               ; 25
        DCR     L               ; 2D
        DCR     M               ; 35

        INX     B               ; 03
        INX     D               ; 13
        INX     H               ; 23
        INX     SP              ; 33

        DCX     B               ; 0B
        DCX     D               ; 1B
        DCX     H               ; 2B
        DCX     SP              ; 3B

        DAD     B               ; 09
        DAD     D               ; 19
        DAD     H               ; 29
        DAD     SP              ; 39

        ; Logical Group
        ANA     A               ; A7
        ANA     B               ; A0
        ANA     C               ; A1
        ANA     D               ; A2
        ANA     E               ; A3
        ANA     H               ; A4
        ANA     L               ; A5
        ANA     M               ; A6

        ANI     0F0H            ; E6 F0

        ORA     A               ; B7
        ORA     B               ; B0
        ORA     C               ; B1
        ORA     D               ; B2
        ORA     E               ; B3
        ORA     H               ; B4
        ORA     L               ; B5
        ORA     M               ; B6

        ORI     0F0H            ; F6 F0

        XRA     A               ; AF
        XRA     B               ; A8
        XRA     C               ; A9
        XRA     D               ; AA
        XRA     E               ; AB
        XRA     H               ; AC
        XRA     L               ; AD
        XRA     M               ; AE

        XRI     0F0H            ; EE F0

        CMP     A               ; BF
        CMP     B               ; B8
        CMP     C               ; B9
        CMP     D               ; BA
        CMP     E               ; BB
        CMP     H               ; BC
        CMP     L               ; BD
        CMP     M               ; BE

        CPI     42H             ; FE 42

        ; Stack Control Group
        PUSH    B               ; C5
        PUSH    D               ; D5
        PUSH    H               ; E5
        PUSH    PSW             ; F5

        POP     B               ; C1
        POP     D               ; D1
        POP     H               ; E1
        POP     PSW             ; F1

        ; Jump Group
        JMP     LABEL1          ; C3 00 10
        JNZ     LABEL2          ; C2 00 10
        JZ      LABEL3          ; CA 00 10
        JNC     LABEL4          ; D2 00 10
        JC      LABEL5          ; DA 00 10
        JPO     LABEL6          ; E2 00 10
        JPE     LABEL7          ; EA 00 10
        JP      LABEL8          ; F2 00 10
        JM      LABEL9          ; FA 00 10

        ; Call Group
        CALL    SUBROUTINE      ; CD 00 10
        CNZ     SUBROUTINE      ; C4 00 10
        CZ      SUBROUTINE      ; CC 00 10
        CNC     SUBROUTINE      ; D4 00 10
        CC      SUBROUTINE      ; DC 00 10
        CPO     SUBROUTINE      ; E4 00 10
        CPE     SUBROUTINE      ; EC 00 10
        CP      SUBROUTINE      ; F4 00 10
        CM      SUBROUTINE      ; FC 00 10

        ; Return Group
        RET                     ; C9
        RNZ                     ; C0
        RZ                      ; C8
        RNC                     ; D0
        RC                      ; D8
        RPO                     ; E0
        RPE                     ; E8
        RP                      ; F0
        RM                      ; F8

        ; Restart Group
        RST     0               ; C7
        RST     1               ; CF
        RST     2               ; D7
        RST     3               ; DF
        RST     4               ; E7
        RST     5               ; EF
        RST     6               ; F7
        RST     7               ; FF

        ; Data Directives
        DB      "HELLO"         ; 48 45 4C 4C 4F
        DB      1,2,3,4,5      ; 01 02 03 04 05
        DW      1234H,5678H    ; 34 12 78 56

LABEL1: NOP
LABEL2: NOP
LABEL3: NOP
LABEL4: NOP
LABEL5: NOP
LABEL6: NOP
LABEL7: NOP
LABEL8: NOP
LABEL9: NOP

SUBROUTINE:
        RET 