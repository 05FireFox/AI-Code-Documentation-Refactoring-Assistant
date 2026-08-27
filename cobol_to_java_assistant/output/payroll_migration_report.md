# COBOL to Java Migration Report: payroll.cbl

## 1. Summary

The COBOL program (PAYROLL-CALC) processes employee records from a line-sequential input file ('EMP-DATA.TXT') and generates a formatted payslip output file ('PAYSLIP.TXT'). It reads fixed-format records containing employee ID, name, hourly pay rate, and hours worked. For each record, it calculates regular pay up to 40 hours, overtime pay at 1.5 times the hourly rate for excess hours, gross pay, tax (20%), and net pay. Finally, it formats these values into an 80-byte output record and writes it to the output file until reaching EOF.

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

public class PayrollCalc {

    private static final BigDecimal TAX_RATE = new BigDecimal("0.20");
    private static final BigDecimal OT_MULTIPLIER = new BigDecimal("1.50");
    private static final BigDecimal REG_HOURS_MAX = new BigDecimal("40.00");

    public static void main(String[] args) {
        PayrollCalc calculator = new PayrollCalc();
        calculator.processPayroll("EMP-DATA.TXT", "PAYSLIP.TXT");
    }

    public void processPayroll(String inputFile, String outputFile) {
        try (BufferedReader reader = new BufferedReader(new FileReader(inputFile));
             BufferedWriter writer = new BufferedWriter(new FileWriter(outputFile))) {

            String line;
            while ((line = reader.readLine()) != null) {
                if (line.trim().isEmpty()) {
                    continue;
                }
                EmployeeRecord record = parseRecord(line);
                PayrollResult result = calculatePay(record);
                String outputLine = formatOutputLine(record, result);
                writer.write(outputLine);
                writer.newLine();
            }
        } catch (IOException e) {
            System.err.println("Error processing payroll files: " + e.getMessage());
        }
    }

    public EmployeeRecord parseRecord(String line) {
        // PIC 9(5)
        String empIdStr = line.substring(0, 5);
        // PIC X(20)
        String empName = line.substring(5, 25);
        // PIC 9(3)V99 - implicit decimal
        BigDecimal hourlyRate = parseImplicitDecimal(line.substring(25, 30), 2);
        // PIC 9(3)V99 - implicit decimal
        BigDecimal hoursWorked = parseImplicitDecimal(line.substring(30, 35), 2);

        return new EmployeeRecord(empIdStr, empName, hourlyRate, hoursWorked);
    }

    private BigDecimal parseImplicitDecimal(String rawValue, int decimalPlaces) {
        String trimmed = rawValue.trim();
        if (trimmed.contains(".")) {
            return new BigDecimal(trimmed);
        }
        BigDecimal value = new BigDecimal(trimmed);
        return value.movePointLeft(decimalPlaces);
    }

    public PayrollResult calculatePay(EmployeeRecord emp) {
        BigDecimal regularPay;
        BigDecimal overtimePay;

        if (emp.hoursWorked().compareTo(REG_HOURS_MAX) > 0) {
            regularPay = REG_HOURS_MAX.multiply(emp.hourlyRate());
            BigDecimal otHours = emp.hoursWorked().subtract(REG_HOURS_MAX);
            BigDecimal otRate = emp.hourlyRate().multiply(OT_MULTIPLIER);
            overtimePay = otHours.multiply(otRate);
        } else {
            regularPay = emp.hoursWorked().multiply(emp.hourlyRate());
            overtimePay = BigDecimal.ZERO;
        }

        BigDecimal grossPay = regularPay.add(overtimePay);
        BigDecimal tax = grossPay.multiply(TAX_RATE);
        BigDecimal netPay = grossPay.subtract(tax);

        return new PayrollResult(regularPay, overtimePay, grossPay, tax, netPay);
    }

    public String formatOutputLine(EmployeeRecord emp, PayrollResult result) {
        // Format matching PIC ZZZZ9.99 for net pay
        DecimalFormat netPayFormat = new DecimalFormat("#,##0.00");
        String formattedNetPay = String.format("%8s", netPayFormat.format(result.netPay().setScale(2, RoundingMode.HALF_UP)));

        return String.format("Emp ID: %-5s Name: %-20s Net Pay: $%s",
                emp.empId(),
                emp.empName(),
                formattedNetPay);
    }

    public record EmployeeRecord(String empId, String empName, BigDecimal hourlyRate, BigDecimal hoursWorked) {}
    public record PayrollResult(BigDecimal regularPay, BigDecimal overtimePay, BigDecimal grossPay, BigDecimal tax, BigDecimal netPay) {}
}
```

## 3. Migration Notes

- COBOL PIC 9(3)V99 uses implicit decimals. Parsing raw strings like '01550' requires shifting scale to represent 15.50.
- COBOL numeric variables perform implicit truncation/rounding depending on compile options; Java implementation uses BigDecimal for precision arithmetic.
- The output layout relies on fixed character formatting ('Emp ID: ', ' Name: ', ' Net Pay: $') and PIC ZZZZ9.99 leading blank suppression. Ensure Java String formatting aligns with target downstream specs.
- File paths ('EMP-DATA.TXT' and 'PAYSLIP.TXT') are hardcoded in COBOL. Consider moving file paths to configuration parameters or command line arguments.

## 4. Test Recommendations

- Standard Calculation Test: Input 40.00 hours worked at $20.00/hr. Verify regular pay is $800.00, OT pay is $0.00, tax is $160.00, and net pay is $640.00.
- Overtime Calculation Test: Input 45.00 hours worked at $20.00/hr. Verify regular pay is $800.00, OT pay is $150.00 (5 hours * $30/hr), gross pay is $950.00, tax is $190.00, and net pay is $760.00.
- Zero Hours Test: Input 0.00 hours worked. Verify all pay components calculate to 0.00 without errors.
- File Parsing Edge Case: Test input lines with trailing spaces, maximum length values (e.g., 999.99 rate and hours), and minimum length fields.
- Formatted Output String Comparison: Verify that output lines produced by Java match byte-for-byte with COBOL output file format.

