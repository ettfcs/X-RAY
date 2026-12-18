# Receipt extraction: provider notes

We extract receipt fields with AWS Textract (`AnalyzeExpense`).

- Price: 0.01 USD per page, first 1,000 pages per month free.
- Hard limit: 5 pages per business per day, enforced in `src/services/textract.js`.
- Monthly budget alarm at 50 USD in the AWS console.

Last reviewed: March 2023.
