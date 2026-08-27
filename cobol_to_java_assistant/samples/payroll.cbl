       IDENTIFICATION DIVISION.
       PROGRAM-ID. PAYROLL-CALC.
       AUTHOR. J-DOE.
       
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT EMP-FILE ASSIGN TO 'EMP-DATA.TXT'
               ORGANIZATION IS LINE SEQUENTIAL.
           SELECT OUT-FILE ASSIGN TO 'PAYSLIP.TXT'
               ORGANIZATION IS LINE SEQUENTIAL.
               
       DATA DIVISION.
       FILE SECTION.
       FD  EMP-FILE.
       01  EMP-RECORD.
           05 EMP-ID            PIC 9(5).
           05 EMP-NAME          PIC X(20).
           05 HOURLY-RATE       PIC 9(3)V99.
           05 HOURS-WORKED      PIC 9(3)V99.
           
       FD  OUT-FILE.
       01  OUT-RECORD           PIC X(80).
       
       WORKING-STORAGE SECTION.
       01  WS-EOF-FLAG          PIC X VALUE 'N'.
       01  WS-REGULAR-PAY       PIC 9(5)V99 VALUE ZERO.
       01  WS-OVERTIME-PAY      PIC 9(5)V99 VALUE ZERO.
       01  WS-GROSS-PAY         PIC 9(5)V99 VALUE ZERO.
       01  WS-TAX               PIC 9(5)V99 VALUE ZERO.
       01  WS-NET-PAY           PIC 9(5)V99 VALUE ZERO.
       01  WS-TAX-RATE          PIC V99 VALUE .20.
       01  WS-OT-MULTIPLIER     PIC 9V99 VALUE 1.50.
       01  WS-REG-HOURS-MAX     PIC 99 VALUE 40.
       
       01  WS-OUTPUT-LINE.
           05 FILLER            PIC X(10) VALUE 'Emp ID: '.
           05 OUT-ID            PIC 9(5).
           05 FILLER            PIC X(8) VALUE ' Name: '.
           05 OUT-NAME          PIC X(20).
           05 FILLER            PIC X(11) VALUE ' Net Pay: $'.
           05 OUT-NET-PAY       PIC ZZZZ9.99.
           
       PROCEDURE DIVISION.
       MAIN-PROCEDURE.
           OPEN INPUT EMP-FILE
           OPEN OUTPUT OUT-FILE
           
           PERFORM PROCESS-RECORDS UNTIL WS-EOF-FLAG = 'Y'
           
           CLOSE EMP-FILE
           CLOSE OUT-FILE
           STOP RUN.
           
       PROCESS-RECORDS.
           READ EMP-FILE
               AT END
                   MOVE 'Y' TO WS-EOF-FLAG
               NOT AT END
                   PERFORM CALCULATE-PAY
                   PERFORM WRITE-PAYSLIP
           END-READ.
           
       CALCULATE-PAY.
           IF HOURS-WORKED > WS-REG-HOURS-MAX
               COMPUTE WS-REGULAR-PAY = WS-REG-HOURS-MAX * HOURLY-RATE
               COMPUTE WS-OVERTIME-PAY = (HOURS-WORKED - WS-REG-HOURS-MAX) * (HOURLY-RATE * WS-OT-MULTIPLIER)
           ELSE
               COMPUTE WS-REGULAR-PAY = HOURS-WORKED * HOURLY-RATE
               MOVE ZERO TO WS-OVERTIME-PAY
           END-IF
           
           COMPUTE WS-GROSS-PAY = WS-REGULAR-PAY + WS-OVERTIME-PAY
           COMPUTE WS-TAX = WS-GROSS-PAY * WS-TAX-RATE
           COMPUTE WS-NET-PAY = WS-GROSS-PAY - WS-TAX.
           
       WRITE-PAYSLIP.
           MOVE EMP-ID TO OUT-ID
           MOVE EMP-NAME TO OUT-NAME
           MOVE WS-NET-PAY TO OUT-NET-PAY
           MOVE WS-OUTPUT-LINE TO OUT-RECORD
           WRITE OUT-RECORD.
