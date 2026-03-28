
1 # Create AI response draft file
      2 $draftContent = @"
      3 ---
      4 type: complaint
      5 email_id: METER_ISSUE_001
      6 from: onlinework42101@gmail.com
      7 subject: meter issue
      8 received: $(Get-Date -Format 'o')
      9 category: BILLING
     10 priority: HIGH
     11 status: pending
     12 ---
     13 
     14 # AI Response Draft
     15 
     16 ## Customer Email:
     17 My meter is showing 500 units but it was 200 yesterday. Please help.
     18 
     19 ## AI-Generated Response:
     20 
     21 Dear Valued Customer,
     22 
     23 Thank you for contacting K-Electric regarding your meter reading concern.
     24 
     25 **Complaint Reference: KE-BILL-20260325-0001**
     26 
     27 We understand your concern about the meter reading discrepancy (200 to 500        
        units). Our billing team will investigate this matter within 24 hours.
     28 
     29 **Expected Resolution:** 24-48 hours
     30 
     31 **Next Steps:**
     32 1. Our technician will verify your meter reading
     33 2. If there's an error, your bill will be adjusted
     34 3. You will receive an SMS/email update
     35 
     36 For urgent matters, please call our helpline: 118
     37 
     38 We apologize for any inconvenience.
     39 
     40 Best regards,
     41 K-Electric Billing Department
     42 "@
     43 