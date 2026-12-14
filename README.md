# TicketFlash — ระบบจองตั๋วคอนเสิร์ต (Django)

โปรเจกต์ Lab 5 (Fullstack Web Application ด้วย Django) — Lab 5A: ORM/Normalization, DTL, Static Files และ CBV; Lab 5B: ModelForm, Custom Validation, การตัดสต็อก และ PRG Pattern

## ฟีเจอร์

- **Lab 5A**
  - แยกตาราง `Category` ออกจาก `Event` (1-to-Many, `on_delete=SET_NULL`, `related_name='events'`)
  - Template Inheritance ด้วย `templates/base.html` และ CSS จาก `static/css/style.css`
  - หน้าแสดงรายการ/รายละเอียดด้วย Class-Based Views (`ListView`, `DetailView`) พร้อม `select_related('category')` เพื่อแก้ N+1 Query
- **Lab 5B**
  - ฟอร์มสั่งซื้อจาก `ModelForm` (`OrderForm`) พร้อม `clean_quantity()` ตรวจจำนวนตั๋วคงเหลือ
  - Function-Based View ตัดสต็อกใน `transaction.atomic()` และ redirect ตาม PRG Pattern
  - หน้าแสดงผลการสั่งซื้อสำเร็จพร้อมยอดชำระรวม

## เทคโนโลยี

- Python 3.14 / Django 6.1
- SQLite (เฉพาะ development)

## วิธีรัน

```powershell
# 1) สร้าง virtual environment และติดตั้ง dependencies
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2) สร้างฐานข้อมูล
python manage.py migrate

# 3) เพิ่มข้อมูลตัวอย่าง (Category + Event 2 รายการ)
python manage.py seed_events

# 4) เปิดเซิร์ฟเวอร์
python manage.py runserver
```

เปิด http://127.0.0.1:8000/

| URL | หน้า |
|---|---|
| `/` | รายการคอนเสิร์ต |
| `/event/<id>/` | รายละเอียดคอนเสิร์ต |
| `/orders/create/<event_id>/` | ฟอร์มสั่งซื้อตั๋ว |
| `/orders/success/<order_id>/` | ยืนยันคำสั่งซื้อ |
| `/admin/` | Django admin |

> ข้อมูลตัวอย่าง: `Ubon Music Fest 2026` มีตั๋ว 5 ใบ ใช้ทดสอบ validation โดยกรอก 10 ใบ (ต้องขึ้น error) แล้วกรอก 2 ใบ (สำเร็จ เหลือ 3 ใบ)

## หลักฐานการทดสอบ (Checkpoint 1 & 2)

### Checkpoint 1 (Lab 5A)

![รายการคอนเสิร์ต](docs/evidence/01-event-list.png)

![รายละเอียดคอนเสิร์ต](docs/evidence/02-event-detail.png)

โครงสร้างโฟลเดอร์: [`docs/evidence/folder-structure.txt`](docs/evidence/folder-structure.txt)

### Checkpoint 2 (Lab 5B)

![ฟอร์มสั่งซื้อ](docs/evidence/03-order-form.png)

กรอก 10 ใบ ขณะเหลือ 5 ใบ → ระบบแจ้ง validation error และไม่บันทึกข้อมูล

![Validation error](docs/evidence/04-validation-error.png)

กรอก 2 ใบ → redirect ไปหน้าสำเร็จ (PRG Pattern)

![สั่งซื้อสำเร็จ](docs/evidence/05-order-success.png)

กลับหน้าแรก สต็อกลดจาก 5 เหลือ 3 ใบ

![สต็อกหลังสั่งซื้อ](docs/evidence/06-stock-after-order.png)

## โครงสร้างโปรเจกต์

```text
ticket_system/
├── config/          # settings, urls, wsgi/asgi
├── events/          # Category, Event, CBV, templates, seed command
├── orders/          # Order, OrderForm, FBV, templates
├── payments/        # หน้าจำลองการชำระเงิน
├── static/css/      # style.css
├── templates/       # base.html
├── docs/evidence/   # ภาพหลักฐาน Checkpoint 1–2
├── manage.py
└── requirements.txt
```

## คำตอบคำถามทบทวน

ดูได้ที่ [`lab-answers.md`](lab-answers.md) (Lab 1–2 และคำถามวิเคราะห์ Lab 5 ครบ 10 ข้อ)
