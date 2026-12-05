# Eckose Modern POS & E-Commerce API

A production-ready, highly scalable REST API built with **Django, Django REST Framework, and PostgreSQL**. 

This system was engineered to solve core retail issues: preventing overselling during flash sales, securely processing global card payments, and maintaining a clean separation of concerns using the Adapter Pattern.

## 🚀 Key Features & Architecture

* **Custom Inventory Locking:** Implemented `select_for_update` row-level locks to ensure stock is never oversold during simultaneous checkouts.
* **Stripe Payment Integration:** Built a custom `StripeAdapter` to handle global card payments. Includes secure webhook signature verification (`stripe.Webhook.construct_event`) to prevent fraud.
* **Custom Order Logic:** Added fields for delivery instructions and referral tracking to improve courier dispatching and marketing analytics.
* **Automated Cart Expiry:** Built a lightweight, cron-friendly management command (`release_expired_reservations`) to sweep unpaid orders and release locked stock without needing heavy task queues like Celery.
* **Modern Tooling:** Fully Dockerized with PostgreSQL 16, health checks, and a non-root container user for security.

## 🛠️ Tech Stack
* **Backend:** Python 3.12, Django 5.0, Django REST Framework
* **Database:** PostgreSQL 16 (Dockerized)
* **Authentication:** JWT (JSON Web Tokens)
* **Payments:** Stripe SDK
* **Documentation:** Swagger UI (drf-spectacular)

## ⚙️ Quick Start (Docker)

1. Clone the repository:
   ```bash
   git clone https://github.com/Mokua0904/my-modern-pos--api.git
   cd my-modern-pos--api