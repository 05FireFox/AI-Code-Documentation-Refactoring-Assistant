       IDENTIFICATION DIVISION.
       PROGRAM-ID. INTEREST-CALC.
       AUTHOR. S-SMITH.
       
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCT-FILE ASSIGN TO 'ACCOUNTS.DAT'
               ORGANIZATION IS LINE SEQUENTIAL.
           SELECT REPORT-FILE ASSIGN TO 'INTEREST-REPORT.TXT'
               ORGANIZATION IS LINE SEQUENTIAL.
               
       DATA DIVISION.
       FILE SECTION.
       FD  ACCT-FILE.
       01  ACCT-RECORD.
           05 ACCT-NUM          PIC 9(10).
           05 ACCT-TYPE         PIC X(1).
              88 SAVINGS        VALUE 'S'.
              88 CHECKING       VALUE 'C'.
              88 MONEY-MARKET   VALUE 'M'.
           05 ACCT-BALANCE      PIC 9(7)V99.
           
       FD  REPORT-FILE.
       01  REPORT-RECORD        PIC X(60).
       
       WORKING-STORAGE SECTION.
       01  WS-EOF-FLAG          PIC X VALUE 'N'.
       01  WS-INTEREST-RATE     PIC V999 VALUE ZERO.
       01  WS-INTEREST-AMT      PIC 9(7)V99 VALUE ZERO.
       01  WS-NEW-BALANCE       PIC 9(7)V99 VALUE ZERO.
       
       01  WS-REPORT-LINE.
           05 FILLER            PIC X(6) VALUE 'Acct: '.
           05 RPT-ACCT-NUM      PIC 9(10).
           05 FILLER            PIC X(9) VALUE ' Int Amt:'.
           05 RPT-INT-AMT       PIC $$$,$$$,$$9.99.
           05 FILLER            PIC X(11) VALUE ' New Bal: '.
           05 RPT-NEW-BAL       PIC $$$,$$$,$$9.99.
           
       PROCEDURE DIVISION.
       000-MAIN.
           OPEN INPUT ACCT-FILE
           OPEN OUTPUT REPORT-FILE
           
           PERFORM 100-PROCESS-ACCOUNTS UNTIL WS-EOF-FLAG = 'Y'
           
           CLOSE ACCT-FILE
           CLOSE REPORT-FILE
           STOP RUN.
           
       100-PROCESS-ACCOUNTS.
           READ ACCT-FILE
               AT END
                   MOVE 'Y' TO WS-EOF-FLAG
               NOT AT END
                   PERFORM 200-CALCULATE-INTEREST
                   PERFORM 300-WRITE-REPORT
           END-READ.
           
       200-CALCULATE-INTEREST.
           EVALUATE TRUE
               WHEN SAVINGS
                   MOVE .015 TO WS-INTEREST-RATE
               WHEN CHECKING
                   MOVE .005 TO WS-INTEREST-RATE
               WHEN MONEY-MARKET
                   MOVE .035 TO WS-INTEREST-RATE
               WHEN OTHER
                   MOVE ZERO TO WS-INTEREST-RATE
           END-EVALUATE
           
           COMPUTE WS-INTEREST-AMT = ACCT-BALANCE * WS-INTEREST-RATE
           COMPUTE WS-NEW-BALANCE = ACCT-BALANCE + WS-INTEREST-AMT.
           
       300-WRITE-REPORT.
           MOVE ACCT-NUM TO RPT-ACCT-NUM
           MOVE WS-INTEREST-AMT TO RPT-INT-AMT
           MOVE WS-NEW-BALANCE TO RPT-NEW-BAL
           MOVE WS-REPORT-LINE TO REPORT-RECORD
           WRITE REPORT-RECORD.
