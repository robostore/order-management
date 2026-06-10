# Order Management System

WhatsApp-integrated order management system for **Navdurga Hardware** — a furniture hardware business handling 100-150 daily orders across 3000+ SKUs (cabinet handles, door handles, knobs, mortise handles, etc.).

## Features

### Web Dashboard
- **Dashboard** — Today's orders, revenue, weekly charts, top products
- **Order Management** — Create/edit/track orders with status flow: New → Confirmed → Processing → Dispatched → Delivered
- **Customer Database** — Retailer/dealer profiles with order history and revenue tracking
- **Product Catalog** — Full SKU management with CSV import/export, category filtering
- **Reports** — Daily/weekly/monthly summaries, top customers, top products, order source breakdown
- **Multi-user** — Owner + helper accounts with role-based access

### WhatsApp Bot (Meta Cloud API)
- Retailers place orders by messaging your WhatsApp Business number
- Conversational flow: send `SKU QTY` to add items, `DONE` to confirm
- Order status checking via `STATUS` command
- Product catalog browsing via `CATALOG` command
- Auto-registration of new customers
- Order confirmation and status update notifications

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Seed sample data (50 products, 10 customers, ~80 sample orders)
python seed_data.py

# Run the app
python run.py
```

Open http://localhost:5000 and login:
- **Owner:** `admin` / `admin123`
- **Helper:** `helper1` / `helper123`

## WhatsApp Setup

1. Create a [Meta Business Account](https://business.facebook.com/)
2. Set up [WhatsApp Cloud API](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started)
3. Set environment variables:

```bash
export WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
export WHATSAPP_ACCESS_TOKEN=your_access_token
export WHATSAPP_VERIFY_TOKEN=your_verify_token
```

4. Set the webhook URL to: `https://your-domain.com/whatsapp/webhook`

## CSV Import Format

To import your full product catalog:

```csv
sku,name,category,price,unit,stock,min_order_qty,description
CH-001,Cabinet Handle Chrome 4",Cabinet Handles,45,pcs,500,1,Chrome finish
DH-001,Main Door Handle SS 12",Door Handles,350,pair,100,1,Stainless steel
```

## Tech Stack

- **Backend:** Python / Flask
- **Database:** SQLite (upgradable to PostgreSQL)
- **Frontend:** Bootstrap 5, Chart.js
- **WhatsApp:** Meta WhatsApp Cloud API
