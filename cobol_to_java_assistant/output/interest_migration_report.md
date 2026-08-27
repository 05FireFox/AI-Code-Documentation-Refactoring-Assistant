# COBOL to Java Migration Report: interest.cbl

## 1. Summary

This COBOL program (INTEREST-CALC) processes a sequential input file of customer bank accounts ('ACCOUNTS.DAT') and calculates interest based on account type. It handles three specific account types: Savings ('S' at 1.5%), Checking ('C' at 0.5%), and Money Market ('M' at 3.5%), with any other account type receiving 0% interest. For each record, it calculates the interest amount and new balance, then writes a formatted record containing the account number, interest amount, and updated balance to an output report file ('INTEREST-REPORT.TXT').

## 2. Java Rewrite

```java
import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.text.DecimalFormat;

public class InterestCalculator {

    private static final String INPUT_FILE = "ACCOUNTS.DAT";
    private static final String OUTPUT_FILE = "INTEREST-REPORT.TXT";

    public static void main(String[] args) {
        InterestCalculator calculator = new InterestCalculator();
        calculator.processAccounts();
    }

    public void processAccounts() {
        try (BufferedReader reader = new BufferedReader(new FileReader(INPUT_FILE));
             BufferedWriter writer = new BufferedWriter(new FileWriter(OUTPUT_FILE))) {

            String line;
            while ((line = reader.readLine()) != null) {
                if (line.length() < 20) {
                    continue; // Skip malformed records shorter than expected layout
                }

                AccountRecord record = parseRecord(line);
                BigDecimal interestRate = determineInterestRate(record.getAcctType());
                
                BigDecimal interestAmt = record.getAcctBalance()
                        .multiply(interestRate)
                        .setScale(2, RoundingMode.HALF_UP);
                        
                BigDecimal newBalance = record.getAcctBalance()
                        .add(interestAmt)
                        .setScale(2, RoundingMode.HALF_UP);

                String reportLine = formatReportLine(record.getAcctNum(), interestAmt, newBalance);
                writer.write(reportLine);
                writer.newLine();
            }
        } catch (IOException e) {
            System.err.println("Error processing files: " + e.getMessage());
        }
    }

    private AccountRecord parseRecord(String line) {
        String acctNum = line.substring(0, 10);
        String acctType = line.substring(10, 11);
        String balanceRaw = line.substring(11, 20);
        
        BigDecimal balance = new BigDecimal(balanceRaw)
                .divide(new BigDecimal("100"), 2, RoundingMode.UNNECESSARY);
                
        return new AccountRecord(acctNum, acctType, balance);
    }

    private BigDecimal determineInterestRate(String acctType) {
        switch (acctType) {
            case "S":
                return new BigDecimal("0.015");
            case "C":
                return new BigDecimal("0.005");
            case "M":
                return new BigDecimal("0.035");
            default:
                return BigDecimal.ZERO;
        }
    }

    private String formatReportLine(String acctNum, BigDecimal interestAmt, BigDecimal newBalance) {
        // COBOL picture symbol $$$,$$$,$$9.99 produces floating currency sign
        DecimalFormat formatter = new DecimalFormat("$#,##0.00");
        
        String formattedInt = String.format("%14s", formatter.format(interestAmt));
        String formattedBal = String.format("%14s", formatter.format(newBalance));

        return String.format("Acct: %s Int Amt:%s New Bal: %s", acctNum, formattedInt, formattedBal);
    }

    private static class AccountRecord {
        private final String acctNum;
        private final String acctType;
        private final BigDecimal acctBalance;

        public AccountRecord(String acctNum, String acctType, BigDecimal acctBalance) {
            this.acctNum = acctNum;
            this.acctType = acctType;
            this.acctBalance = acctBalance;
        }

        public String getAcctNum() {
            return acctNum;
        }

        public String getAcctType() {
            return acctType;
        }

        public BigDecimal getAcctBalance() {
            return acctBalance;
        }
    }
}
```

## 3. Migration Notes

- Implicit vs Explicit Rounding: COBOL fixed-point COMPUTE statements default to truncation unless ROUNDED is specified. In this Java refactoring, RoundingMode.HALF_UP was used for currency arithmetic; verify with business analysts if truncation (RoundingMode.DOWN) is required instead.
- Data Type Precision: COBOL PIC 9(7)V99 is mapped to Java BigDecimal to ensure precise financial arithmetic and prevent IEEE floating-point representation errors.
- Output Line Formatting: The COBOL edit pattern $$$,$$$,$$9.99 applies leading space padding with a floating dollar sign. The Java DecimalFormat implementation provides equivalent formatted output, but spacing alignment should be validated against downstream consumers.
- File Parsing Assumptions: The COBOL code assumes exact positional offsets (0-10: ACCT-NUM, 10-11: ACCT-TYPE, 11-20: ACCT-BALANCE with 2 implicit decimals). The Java implementation uses substring slicing; consider migrating to CSV/JSON or fixed-width library parsing for production.

## 4. Test Recommendations

- Test Account Type Logic: Process input records for 'S', 'C', 'M', and unknown account types (e.g., 'X', ' ') to verify that interest rates are applied correctly according to the EVALUATE rules.
- Test Boundary Balances: Test with zero balances (000000000), maximum balances (999999999), and small fractional values to check string formatting and precision.
- Test File Edge Cases: Validate behavior with an empty input file, files containing short/malformed lines, and trailing empty lines to ensure processing completes safely without unexpected exceptions.
- Test Numeric Formatting: Compare COBOL edit clause output against Java formatted strings to ensure column widths and dollar sign placements match expected report specifications.

