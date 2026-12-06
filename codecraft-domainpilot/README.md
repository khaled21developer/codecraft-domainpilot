# CodeCraft DomainPilot

> Never let a forgotten domain take your website down.

![CodeCraft DomainPilot](docs/cover.png)

Domain and website management for IT departments and web agencies. Track every client's domains, SSL certificates and DNS records in one dashboard, and get alerted long before anything expires.

**[Live demo](DEMO_LINK)**

## Preview

![CodeCraft DomainPilot demo](docs/demo.gif)

## Features

- Automatic alerts 30 and 7 days before a domain expires
- SSL certificate validity tracking
- DNS records per domain
- Renewal budget tracking
- Clients and departments management
- Activity log
- Export reports to Excel and PDF

## Tech stack

Django · Python · PostgreSQL · Docker

## Getting started

### With Docker

```bash
git clone https://github.com/khaled21developer/CodeCraft-DomainPilot.git
cd CodeCraft-DomainPilot
cp .env.example .env   # then fill in your values
docker compose up --build
```

### Without Docker

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000

## License

Source-available for personal and educational use.
Commercial use, resale or white-label deployment requires a license from CodeCraft — [get in touch](https://wa.me/972592416760).

## Contact

Built by **Khaled Hammad** — founder of **CodeCraft** (Gaza, Palestine).

- WhatsApp: [+972 59 241 6760](https://wa.me/972592416760)
- Email: khalidrhamad@gmail.com
- GitHub: [@khaled21developer](https://github.com/khaled21developer)
