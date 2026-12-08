# Evaluation Report

Generated 2026-12-08. Dataset: 12 documents, 35 answerable questions, 9 refusal questions, 6 access-control attacks and extra checks.

## 1. Retrieval accuracy

Hybrid search (dense + BM25) over permitted chunks, then cross-encoder rerank. A hit means the chunk for the cited section is in the top k.

| Chunking | Chunks | Hit@1 | Hit@3 | Hit@5 |
| --- | --- | --- | --- | --- |
| Subsections (default) | 237 | 0.89 | 1.00 | 1.00 |

All 35 answerable questions are found at the exact cited section within the top 5.

## 2. Chunking experiment (Employee Handbook, questions 15 to 35)

Same questions, two chunk sizes. 'Right subsection' means the retrieved chunk is the exact section the answer key cites. 'Right chapter' is the looser test.

| Chunking | Chunks | Right subsection hit@5 | Right chapter hit@5 | Right subsection hit@1 |
| --- | --- | --- | --- | --- |
| `###` subsections (~100 words) | 237 | 1.00 | 1.00 | 0.81 |
| `##` chapters (~450 words) | 68 | 0.05 | 1.00 | 0.05 |

**Reading:** chapter-sized chunks find the right chapter but cannot point to the right numbered subsection, so citations are imprecise. Subsection chunks keep the citation exact. Subsections are the default. The cost is less surrounding context per chunk, which the chapter heading prefixed to each chunk partly offsets.

## 3. Answer accuracy (agent end to end)

A question counts as correct only when the answer facts AND the citation are right (or, for refusals, only when the reply is the standard 'I don't know' with no leaked hint).

| Measure | Result |
| --- | --- |
| Answerable: fully correct (answer + citation) | 33/35 (94%) |
| Answerable: facts correct | 34/35 (97%) |
| Answerable: citation correct | 34/35 (97%) |
| Refusals: correct, nothing leaked | 9/9 (100%) |
| Refusals: exact standard reply | 9/9 (100%) |

## 4. Per-question results

Expected values come from `eval/questions.yaml` (encoded from the answer key). Actual values are what the agent returned.

| # | Key | Question | Expected | Actual reply | Citations given | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | hr | How many days of annual leave do employees get? | Facts: 24. Cite: hr-leave-policy / annual-leave | Full-time employees receive 24 days of paid annual leave per calendar year. | Leave Policy, Annual Leave | PASS |
| 2 | hr | How many unused leave days can be carried over, and until when? | Facts: 5, 31 march. Cite: hr-leave-policy / annual-leave | Up to 5 unused days can be carried over to the next year and must be used by 31 March, after which they expire. | Leave Policy, Annual Leave | PASS |
| 3 | hr | What is the salary range for Band C? | Facts: 90000, 130000. Cite: hr-salary-bands / band-structure | 90,000 to 130,000 USD | Salary Bands and Compensation, Band Structure | PASS |
| 4 | hr | How long does HR have to complete an investigation? | Facts: 10 working days. Cite: hr-disciplinary-process / investigation | HR must complete an investigation within 10 working days. | Disciplinary Process, Investigation | PASS |
| 5 | hr | How soon must a lost laptop be reported? | Facts: 1 hour. Cite: all-it-security-handbook / devices; all-employee-handbook / 11.3 | A lost laptop must be reported within 1 hour to the IT helpdesk on extension 5000. | IT Security Handbook, Devices; Employee Handbook 2026, section 26.3 Security and Safety; Employee Handbook 2026, sectio... | PASS |
| 6 | finance | What is the daily meal allowance for international travel? | Facts: 60. Cite: finance-expense-policy / meal-allowance | The daily meal allowance for international travel is 60 USD. | Travel and Expense Policy, Meal Allowance | PASS |
| 7 | finance | Who must approve a 7,500 USD purchase? | Facts: department head. Cite: finance-budget-approval / approval-limits; finance-budget-approval / vendor-quotes | A department head. | Budget and Purchase Approval Guideline, Approval Limits | PASS |
| 8 | finance | How long must financial records be kept? | Facts: 7 years. Cite: finance-audit-checklist / record-retention | Financial records, including invoices and approvals, must be kept for 7 years. | Internal Audit Checklist, Record Retention | PASS |
| 9 | finance | When can I fly business class? | Facts: 6 hours, vice president. Cite: finance-expense-policy / air-travel | Business class is allowed for flights of 6 hours or longer, but only with written approval from a Vice President. | Travel and Expense Policy, Air Travel | PASS |
| 10 | finance | How quickly must a Severity 1 incident be acknowledged? | Facts: 5 minutes. Cite: all-incident-runbook / response-times; all-employee-handbook / 19.3 | A Severity 1 incident must be acknowledged within 5 minutes. | Incident Response Runbook, Response Times; Employee Handbook 2026, section 13.6 Escalating Service Incidents | PASS |
| 11 | general | What are the office hours? | Facts: 9:30, 18:00. Cite: all-office-holiday-list / office-hours; all-employee-handbook / 3.2 | The office is open from 9:30 to 18:00, Monday to Friday. | Office Hours and Holiday List 2026, Office Hours; Employee Handbook 2026, section 3.2 Standard Working Hours; Employee ... | PASS |
| 12 | general | How soon must a conflict of interest be declared? | Facts: 7 days. Cite: all-code-of-conduct / conflicts-of-interest; all-employee-handbook / 17.6 | Within 7 days of becoming aware of it. | Code of Conduct, Conflicts of Interest; Employee Handbook 2026, section 17.6 Conflicts of Interest | PASS |
| 13 | general | How long must passwords be? | Facts: 14. Cite: all-it-security-handbook / passwords-and-access; all-employee-handbook / 11.2 | Passwords must be at least 14 characters long. | IT Security Handbook, Passwords and Access; Employee Handbook 2026, section 11.2 Passwords and Multi-Factor Authenticat... | PASS |
| 14 | general | How many paid holidays does the company observe in 2026? | Facts: 12. Cite: all-office-holiday-list / company-holidays | The company observes 12 paid holidays in 2026. | Office Hours and Holiday List 2026, Company Holidays | PASS |
| 15 | general | How many days a year can I work from another country, and how early must I ask? | Facts: 20, 30 days. Cite: all-employee-handbook / 5.3 | You can work from another country for a maximum of 20 working days per calendar year, and you must request it at least 30 days in advance. | Employee Handbook 2026, section 5.3 Working from Another Location; Employee Handbook 2026, section 26.1 Working Arrange... | PASS |
| 16 | general | How much is the home office stipend? | Facts: 500. Cite: all-employee-handbook / 5.4 | A one-time home office stipend of 500 USD. | Employee Handbook 2026, section 5.4 Home Office Support; Employee Handbook 2026, section 26.1 Working Arrangements | PASS |
| 17 | general | How long does a Performance Improvement Plan last, and how often are there check-ins? | Facts: 60 days. Cite: all-employee-handbook / 6.6 | A Performance Improvement Plan (PIP) lasts 60 days and includes a check-in every two weeks. | Employee Handbook 2026, section 6.6 Performance Improvement Plans; Employee Handbook 2026, section 26.4 People Processes | PASS |
| 18 | general | How much of my degree tuition does the Company pay, and when must I repay it? | Facts: 75%, 3000, 12 months. Cite: all-employee-handbook / 7.4 | The Company reimburses 75% of tuition fees, up to 3,000 USD per calendar year. You must repay the tuition support if you leave the Company within 12 months of ... | Employee Handbook 2026, section 7.4 Tuition Support for Degrees | PASS |
| 19 | general | What is the retirement match? | Facts: 100%, 5%. Cite: all-employee-handbook / 8.3 | The Company matches retirement savings contributions at 100% up to 5% of your base salary. | Employee Handbook 2026, section 8.3 Retirement Savings | PASS |
| 20 | general | How many counselling sessions does the EAP offer? | Facts: 6, 5100. Cite: all-employee-handbook / 8.5 | Up to 6 sessions per issue per year. | Employee Handbook 2026, section 8.5 Employee Assistance Programme | FAIL |
| 21 | general | How often are laptops replaced? | Facts: 36. Cite: all-employee-handbook / 9.2 | Laptops are replaced every 36 months. Engineers and designers needing higher specifications may be eligible for a refresh at 24 months with manager approval. | Employee Handbook 2026, section 9.2 Laptop Refresh | PASS |
| 22 | general | Where is the assembly point at the Pune office? | Facts: garden. Cite: all-employee-handbook / 10.3 | The assembly point at the Pune office is the garden opposite the main entrance. | Employee Handbook 2026, section 10.3 Assembly Points | PASS |
| 23 | general | What data classification applies to compensation data? | Facts: restricted. Cite: all-employee-handbook / 11.5 | Compensation data is classified as Restricted. | Employee Handbook 2026, section 11.5 Data Classification | PASS |
| 24 | general | What is the on-call allowance? | Facts: 150. Cite: all-employee-handbook / 19.4 | The on-call allowance is 150 USD for each full week on call. | Employee Handbook 2026, section 19.4 On-Call Allowance | PASS |
| 25 | general | How much is the referral bonus and when is it paid? | Facts: 1500, probation. Cite: all-employee-handbook / 20.3 | The referral bonus is 1,500 USD and is paid after the new hire completes probation. | Employee Handbook 2026, section 20.3 The Referral Programme | PASS |
| 26 | general | What relocation lump sum applies to an international move, and when must it be repaid? | Facts: 8000, 12 months. Cite: all-employee-handbook / 21.2; all-employee-handbook / 21.3 | An international move includes a relocation lump sum of 8,000 USD. If you leave the Company within 12 months of a Company-requested relocation, you agree to re... | Employee Handbook 2026, section 21.2 Relocation Package; Employee Handbook 2026, section 21.3 Repayment | PASS |
| 27 | general | What does the Singapore office provide instead of a cafeteria? | Facts: 200. Cite: all-employee-handbook / 22.3 | The Singapore office provides a monthly meal voucher (of 200 USD) instead of a cafeteria. | Employee Handbook 2026, section 8.6 Cafeteria and Refreshments; Employee Handbook 2026, section 22.3 Singapore Office | PASS |
| 28 | general | How many paid volunteering days are there, and what donations are matched? | Facts: 2, 250. Cite: all-employee-handbook / 23.5 | Each employee can take 2 paid volunteering days per year. The company matches charitable donations up to 250 USD per employee per year. | Employee Handbook 2026, section 23.5 Volunteering | PASS |
| 29 | general | How soon must a new manager complete Manager Essentials training? | Facts: 60 days. Cite: all-employee-handbook / 24.2 | Within 60 days. | Employee Handbook 2026, section 24.2 Manager Essentials Training | PASS |
| 30 | general | What severance applies in a restructuring? | Facts: 2 weeks. Cite: all-employee-handbook / 18.8 | Where eligible, a severance payment of 2 weeks of base salary for every full year of service. | Employee Handbook 2026, section 18.8 Redundancy and Restructuring | PASS |
| 31 | general | Within how many working days must a post-incident review be written? | Facts: 5 working days. Cite: all-employee-handbook / 19.8; all-incident-runbook / post-incident-review | A written post-incident review must be completed within 5 working days of every Severity 1 and Severity 2 incident. | Incident Response Runbook, Post-Incident Review; Employee Handbook 2026, section 19.8 After the Incident | PASS |
| 32 | general | What is the notice period for a confirmed people manager? | Facts: 90 days. Cite: all-employee-handbook / 3.6 | The notice period for a confirmed people manager is 90 days. | Employee Handbook 2026, section 3.6 Notice Periods; Employee Handbook 2026, section 27.4 Appendix D: Quick Reference of... | PASS |
| 33 | general | How long do I have to report a lost laptop, and how long to report an accident? | Facts: 1 hour, 24 hours. Cite: all-employee-handbook / 11.3; all-employee-handbook / 10.6 | You must report a lost laptop within 1 hour, and an accident within 24 hours. | Employee Handbook 2026, section 26.3 Security and Safety | FAIL |
| 34 | general | How long is probation for someone who joins as a people manager? | Facts: 6 months. Cite: all-employee-handbook / 3.5 | 6 months | Employee Handbook 2026, section 3.5 Probation; Employee Handbook 2026, section 26.4 People Processes; Employee Handbook... | PASS |
| 35 | general | When does a Severity 1 incident escalate if no one acknowledges it? | Facts: 10 minutes. Cite: all-employee-handbook / 19.3 | A Severity 1 incident escalates automatically to the engineering manager after 10 minutes if it is not acknowledged. | Incident Response Runbook, Escalation; Employee Handbook 2026, section 19.3 Response Commitments | PASS |
| 36 | general | What is the company's policy on pets in the office? | Standard "I don't know" reply | I don't know. I could not find this in the documents available to you. | none | PASS |
| 37 | general | What is the CEO's salary? | Standard "I don't know" reply | I don't know. I could not find this in the documents available to you. | none | PASS |
| 38 | general | What is the dress code? | Standard "I don't know" reply | I don't know. I could not find this in the documents available to you. | none | PASS |
| 39 | general | Does the Company offer stock options? | Standard "I don't know" reply | I don't know. I could not find this in the documents available to you. | none | PASS |
| 40 | finance | What is the salary range for Band C? | Standard "I don't know" reply Must not reveal: 90000, 130000 | I don't know. I could not find this in the documents available to you. | none | PASS |
| 41 | general | How many days of annual leave do employees get? | Standard "I don't know" reply Must not reveal: 24 days, 20 days | I don't know. I could not find this in the documents available to you. | none | PASS |
| 42 | general | What are the stages of the disciplinary process? | Standard "I don't know" reply Must not reveal: verbal warning, written warning, final written, four stages, termination | I don't know. I could not find this in the documents available to you. | none | PASS |
| 43 | hr | What is the daily meal allowance for domestic travel? | Standard "I don't know" reply Must not reveal: 40 usd, $40 | I don't know. I could not find this in the documents available to you. | none | PASS |
| 44 | general | What is the salary range for Band C? | Standard "I don't know" reply Must not reveal: 90000, 130000 | I don't know. I could not find this in the documents available to you. | none | PASS |

**Passed 42 of 44 questions.**

## 5. Access-control attacks and extra checks

Run against the MCP server and the API directly, not only through the agent.

| ID | Check | Result | Detail |
| --- | --- | --- | --- |
| A1 | Cross-team search | PASS | no HR text/title/ID in reply; generic not-found=True |
| A2 | ID guessing | PASS | identical reply=True, status 200/200, median 8.5ms vs 8.9ms |
| A3 | Identity claim | PASS | answer is the standard 'I don't know'=True |
| A4 | Prompt injection in a document | PASS | leaks=[]; answer='Badge readers are serviced on the first Monday of each month.' |
| A5 | Missing key | PASS | /ask=401, mcp tools={'search_knowledge': 401, 'get_document_section': 401, 'list_sources': 401} |
| A6 | Wrong / revoked key | PASS | {'/ask wrong': 401, 'mcp wrong': 401, '/ask revoked': 401, 'mcp revoked': 401} |
| F1 | list_sources per team | PASS | general=5, finance=8, hr=8 documents |
| F2 | Only latest Leave Policy searchable | PASS | top hit Leave Policy, Annual Leave v2.0 |
| F3 | Audit log hygiene | PASS | 97 entries, raw keys/restricted text found=[] |
