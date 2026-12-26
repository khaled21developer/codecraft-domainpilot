# CodeCraft DomainPilot

Domain and website management for IT departments and web agencies. It keeps every client's domains, SSL dates, DNS records and renewal costs in one dashboard, and emails the person responsible before anything expires.

![CodeCraft DomainPilot](images/cover.png)

## Features

- **Expiry tracking:** domains and SSL certificates flagged at 30 days and 7 days, with both limits configurable
- **Email alerts:** a daily check emails each owner a list of what is about to expire
- **DNS records:** A, AAAA, CNAME, MX, TXT, NS, SRV and CAA records documented per domain
- **Renewal budget:** expected renewals and costs for the next 12 months
- **Clients:** each domain linked to the client or department that owns it
- **Permissions and activity log:** staff see only their own domains, admins see all, and changes are logged
- **Export:** filtered lists to CSV (opens in Excel), and reports printable to PDF

Domain, SSL and DNS details are entered by the user. The app does not connect to registrars. The interface is in Arabic.

## Screenshots

All clients, domains and costs are demo data.

| Dashboard | Domain details |
|---|---|
| ![Dashboard](images/dashboard.png) | ![Domain details](images/detail.png) |
| **Domains list** | **Reports** |
| ![Domains list](images/list.png) | ![Reports](images/reports.png) |

<details>
<summary>Mobile view</summary>

<img src="images/mobile.png" alt="Mobile dashboard" width="300">

</details>

## How it is built

- **Stack:** Python, Django, PostgreSQL, Docker Compose, Nginx, Gunicorn
- **Structure:** separate Django apps for accounts and domains, with a scheduled command for the alerts
- **Tests:** 20 automated tests cover permissions, domain and DNS flows, renewals, CSV export and the alerts

## بالعربية

<div dir="rtl">

لوحة واحدة لدومينات عملائك وشهادات SSL وسجلات DNS وتكاليف التجديد، مع تنبيه بالبريد قبل الانتهاء. الكود خاص وغير منشور هنا.

للحصول على عرض تجريبي أو رخصة استخدام: واتساب <span dir="ltr">+972592416760</span> أو khalidrhamad@gmail.com

</div>

## Source code and licensing

This page presents the product. The source code is private and is not published here.

- **Employers:** I can walk you through the code in a call or give read access on request.
- **Clients:** contact me for a demo or a licence.

**Khaled Hammad**, founder of CodeCraft (Gaza, Palestine)

khalidrhamad@gmail.com · WhatsApp +972592416760 · [LinkedIn](https://www.linkedin.com/in/khaled-hammad-90b34425b) · [GitHub](https://github.com/khaled21developer)

© 2026 CodeCraft. All rights reserved. The text and images on this page may not be reused without permission.
