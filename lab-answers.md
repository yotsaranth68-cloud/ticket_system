# Lab 1A and 1B: written answers

## Lab 1A

1. Django's default `DATABASES` setting uses SQLite (`django.db.backends.sqlite3`) and stores the database in `BASE_DIR / "db.sqlite3"`.
2. `config/wsgi.py` is the WSGI entry point used by synchronous application servers such as Gunicorn.
3. A virtual environment keeps this project's Python packages separate from the system and other projects, avoiding dependency version conflicts and making the setup easier to reproduce.

## Architectural reflection

1. Django's `runserver` is intended for local development, not production. It is not a hardened, production application server, and it lacks the operational controls and deployment setup used to handle real traffic reliably (for example, process supervision, TLS termination, and production logging/monitoring).
2. SQLite serializes writes using file-level locking. A burst of many concurrent ticket purchases can cause write contention, slow requests, or `database is locked` errors. A client-server database such as PostgreSQL is a better production choice for concurrent writes and operational scaling.
3. Putting `events`, `orders`, and `payments` in one Django project that is deployed as one application is a monolith. It is simpler to build, run, test, and deploy at the start, and the apps can share models and transactions. The tradeoff is that the parts are not independently deployed or scaled.

---

# Lab 2A: Modular Monolith

ทำต่อจากโปรเจกต์ `ticket_system` ใน Lab 1 โดยเพิ่มแอป `orders` และ `payments` ลงใน `INSTALLED_APPS` สร้าง Models `Event`, `Order`, `Payment` และเชื่อม URL ครบดังนี้:

- `/` — รายการคอนเสิร์ตจาก Event
- `/orders/create/` — หน้าจำลองสร้างคำสั่งซื้อ
- `/payments/checkout/` — หน้าจำลองชำระเงิน (หน่วง 2 วินาทีตามโจทย์)

สร้างและใช้ migrations แล้ว: `events.0001_initial`, `orders.0001_initial`, `payments.0001_initial`.

# Lab 2B: Architecture Detective

## ภารกิจที่ 1: Data Flow Tracing

**Synchronous Flow (HTTP request/response)**

1. ผู้ใช้กดชำระเงิน Django รับคำขอ ตรวจสอบข้อมูลคำสั่งซื้อ/การชำระเงิน และบันทึกผลการชำระเงินลง PostgreSQL
2. Django ส่งงานออกตั๋วไปยัง Redis แล้วตอบกลับผู้ใช้ทันทีว่าได้รับชำระเงินและกำลังจัดส่งตั๋ว ไม่รอสร้าง QR หรือส่งอีเมล

**Asynchronous Flow (Redis และ Celery Worker)**

1. Celery Worker ดึงงานจาก Redis สร้าง QR Code/ตั๋ว และเก็บไฟล์ไว้ใน object storage ที่ทุก instance เข้าถึงได้
2. Worker ส่งอีเมลพร้อมตั๋วให้ผู้ใช้ และบันทึกสถานะงาน/การส่งสำเร็จกลับฐานข้อมูล (งานที่ล้มเหลวควร retry ได้)

## ภารกิจที่ 2: จุดบกพร่องและ SPOF

| จุดเสี่ยง | ผลกระทบ | แนวทางแก้ไข |
|---|---|---|
| Local Disk แยกอยู่ใน Django แต่ละ container | ไฟล์ที่เขียนจาก Container 1 ไม่มีใน Container 2; ไฟล์หายเมื่อ container ถูกแทนที่ และ worker อาจอ่านไฟล์ไม่เจอ | เก็บ media/ticket ใน shared object storage เช่น S3-compatible storage พร้อม CDN; เก็บเพียง object key ในฐานข้อมูล |
| PostgreSQL มี Single Node | ฐานข้อมูลเป็น SPOF; เครื่องหรือดิสก์เสียทำให้ทุกแอปใช้ไม่ได้ และไม่มี replica ให้รับช่วง/อ่าน | ใช้ PostgreSQL HA แบบ primary/standby มี automated failover, backup และทดสอบกู้คืน; เพิ่ม read replica สำหรับงานอ่าน |
| ทุก read/write ไป PostgreSQL เดียว | หน้ารายละเอียด Event ที่มีผู้ชมจำนวนมากแย่ง connection/CPU/IO กับคำสั่งซื้อ จน checkout ช้า/ล่ม | เพิ่ม cache สำหรับข้อมูล Event ที่อ่านบ่อย, read replica, connection pooling และกำหนด cache invalidation เมื่อข้อมูลเปลี่ยน |
| Redis Broker เป็น node เดียว | ถ้า Redis หยุด งานอีเมล/ออกตั๋วค้างหรือสูญหาย และ enqueue งานไม่ได้ | ใช้ Redis แบบ HA/persistent queue, monitoring และ retry; transactional outbox ช่วยป้องกันกรณีบันทึก payment แล้วส่งงานเข้า broker ไม่สำเร็จ |

## ภารกิจที่ 3: Traffic Spike

1. **คอขวด:** PostgreSQL node เดียวจะเป็นจุดแรกที่รับแรงอ่านจาก events และเขียนจาก orders/payments พร้อมกัน จน CPU, I/O หรือ connection เต็ม การเพิ่ม Django containers อย่างเดียวไม่ได้ลดภาระฐานข้อมูล; application containers และเครือข่ายก็ต้องติดตามด้วย
2. **เพิ่ม cache ชั้นอ่าน** (เช่น Redis cache) สำหรับรายการ/รายละเอียด Event ที่เปลี่ยนไม่บ่อย โดยให้ Django ตรวจ cache ก่อน ถ้าไม่มีจึงอ่าน PostgreSQL แล้วเก็บผลไว้ตาม TTL; ล้างหรืออัปเดต cache เมื่อ Event เปลี่ยน นอกจากนี้ใช้ CDN สำหรับภาพ/ไฟล์คงที่ และ read replica เป็น fallback/รองรับ query ที่ไม่เหมาะกับ cache ส่วนคำสั่งซื้อและยอดคงเหลือตั๋วยังคงตรวจและเขียนที่ primary เพื่อรักษาความถูกต้อง

## ภารกิจที่ 4: Monolith vs Microservices

**แนวทางที่เลือก: แยก Live Video Streaming เป็นบริการแยก** (หรือใช้ managed streaming platform) โดย Django ticket system ยังคงเป็น Modular Monolith.

1. วิดีโอ 4K ใช้ bandwidth, transcoding และ compute/GPU สูงกว่าระบบขายตั๋วมาก การแยกทำให้เลือกเครื่องมือและ resource ที่เหมาะกับงานสื่อได้
2. ปรับ scale streaming workers, transcoding และ CDN แยกตามผู้ชม/bitrate ได้ โดยไม่ต้องเพิ่มขนาด Django ทุก instance
3. ป้องกันทราฟฟิกวิดีโอหรือปัญหา transcoding กิน resource จนหน้า Event และ checkout ขายตั๋วช้า/ล่ม
4. การแยกมีต้นทุนด้าน deployment, monitoring และการเชื่อมระบบ จึงควรแยกเฉพาะขอบเขต streaming ที่ต้องการ scale และ resource ต่างกัน; ไม่จำเป็นต้องแยก events/orders/payments ทั้งหมด

## Redesigned Architecture Diagram

```mermaid
flowchart TD
    U[Users: Web / Mobile] --> CDN[CDN: static assets and ticket media]
    CDN --> LB[Load Balancer]
    LB --> D1[Django container 1: events / orders / payments]
    LB --> D2[Django container 2: events / orders / payments]
    D1 --> CACHE[Redis cache: hot event reads]
    D2 --> CACHE
    CACHE -->|cache miss| PG[(PostgreSQL HA primary)]
    D1 --> PG
    D2 --> PG
    PG --> REPL[(Read replica for eligible reads)]
    D1 -->|enqueue after payment commit| BROKER[Highly available Redis broker]
    D2 -->|enqueue after payment commit| BROKER
    BROKER --> CW[Celery workers: QR and email]
    CW --> OBJ[(Shared object storage)]
    CW --> PG
    CW --> EMAIL[Email provider]
    PG -. replication .-> REPL
    D1 --> STREAM[Separate live streaming service]
    D2 --> STREAM
    STREAM --> VCDN[Video CDN / adaptive bitrate delivery]
    VCDN --> U
```


---

# Lab 5: Reflection answers (10 ข้อ)

## 1. Django ORM & Query Optimization (N+1 Query Problem)

`Event.objects.all()` ยิง SQL 1 ครั้งเพื่อดึง Event 50 รายการ แต่เมื่อ Template เรียก `event.category.name` ของแต่ละรายการ Django ต้องยิง query ไปตาราง Category อีก 1 ครั้งต่อ Event รวมเป็น 1 + 50 = 51 queries (N+1 problem) การใช้ `Event.objects.select_related('category')` ทำให้ Django สร้าง SQL เดียวด้วย `INNER/LEFT JOIN` ตาราง Category มาพร้อมกัน เหลือเพียง 1 query จึงลด round-trip ไปฐานข้อมูลจาก 51 เหลือ 1 ครั้ง

## 2. ความปลอดภัยของฟอร์ม (CSRF Protection)

ถ้าลบ `{% csrf_token %}` แล้วกดยืนยัน Django middleware (`CsrfViewMiddleware`) จะปฏิเสธ request ด้วย HTTP 403 "CSRF verification failed" และข้อมูลจะไม่ถูกบันทึก กลไกนี้ป้องกัน Cross-Site Request Forgery คือการที่เว็บไซต์อื่นหลอกให้เบราว์เซอร์ผู้ใช้ที่ล็อกอินอยู่ ส่ง POST ไปยังเว็บของเราโดยผู้ใช้ไม่ได้ตั้งใจ เช่น สั่งซื้อหรือโอนเงินแทน token ถูกผูกกับ session และตรวจทุก request ที่เป็น POST

## 3. การเลือกใช้ FBV กับ CBV

หน้าแสดงรายการคอนเสิร์ตเป็นงานอ่านข้อมูลมาตรฐาน (list + queryset) จึงใช้ `ListView` ที่ Django เตรียม context, template และ pagination ให้ ลดโค้ดซ้ำและอ่านง่าย ส่วน `create_order` มี business logic เฉพาะ (ตรวจสต็อก, ผูก event, ตัดสต็อก, ใช้ transaction และ redirect ตาม PRG) การเขียนเป็น FBV ทำให้ลำดับขั้นตอน GET/POST ชัดเจน ควบคุม error และ flow ได้ตรงไปตรงมากว่า overriding เมธอดของ CBV

## 4. Normalization และพฤติกรรมการลบ (on_delete)

`on_delete=models.SET_NULL` เมื่อลบ Category "Rock Concert" แถว Event "Bodyslam Live in Arena" จะยังอยู่ แต่ `category_id` ถูกตั้งเป็น NULL และหน้าเว็บจะแสดง badge เป็น "ทั่วไป" ( thanks to `|default` ) ข้อมูลคอนเสิร์ตและคำสั่งซื้อไม่หาย ส่วน `models.CASCADE` จะลบ Event ทั้งหมดที่อยู่ในหมวดนั้นทิ้งไปด้วย และลามไปถึง Order ที่ FK ไปยัง Event (CASCADE ต่อ) ทำให้ประวัติการขายหายถาวร ซึ่งอันตรายกว่ามาก

## 5. Reverse Relationship Lookup

ใช้ reverse manager ตาม `related_name='events'`:

```python
cat = Category.objects.get(name="Rock Concert")
cat.events.all()                          # QuerySet ของ Event ในหมวดนี้
Event.objects.filter(category=cat)        # หรือกรองจากฝั่ง Event
cat.events.select_related('category')     # ถ้าต้องการลด query เมื่อแสดงผล
```

## 6. Post/Redirect/Get (PRG Pattern)

ถ้า `return render(...)` ตรง ๆ หลัง POST URL ปัจจุบันยังเป็น POST target เดียวกัน เมื่อผู้ใช้กด F5 เบราว์เซอร์จะส่ง POST ซ้ำ (มี dialog "Confirm Form Resubmission") ทำให้เกิด Order ซ้ำและตัดสต็อกซ้ำอีกครั้ง การ `redirect()` เปลี่ยน response เป็น 302 ไปยัง GET URL ใหม่ (`/orders/success/<id>/`) ดังนั้นการ Refresh จึงเป็นการ GET หน้าสำเร็จซ้ำเท่านั้น ไม่สร้างข้อมูลซ้ำ

## 7. ความสำคัญของ form.save(commit=False)

เพราะ `event` ไม่ได้อยู่ในฟิลด์ของฟอร์ม (ผู้ใช้ไม่ควรเลือก event เองจาก POST) ถ้าเรียก `form.save()` ทันที Django จะพยายาม INSERT โดยไม่มี `event_id` ซึ่งเป็น NOT NULL จึงเกิด `IntegrityError` การใช้ `commit=False` ทำให้ได้ instance ที่ยังไม่บันทึก แล้วเราตั้ง `order.event = event`, ตรวจ/ตัดสต็อก และ save ภายใน `transaction.atomic()` เดียวกัน เพื่อให้คำสั่งซื้อกับสต็อกสอดคล้องกัน

## 8. Form Validation Lifecycle

`clean_quantity()` ถูกเรียกอัตโนมัติเมื่อ view เรียก `form.is_valid()` ซึ่งภายในทำงาน `full_clean()` → ตรวจฟิลด์พื้นฐาน → เรียก `clean_<field>()` ตามลำดับฟิลด์ ข้อมูลที่ผ่านการตรวจแล้วจะถูกเก็บใน `form.cleaned_data['quantity']` (และ `cleaned_data` ทั้ง dict) พร้อมใช้ใน view ผ่าน `form.save(commit=False)`

## 9. Template Inheritance และ DRY

ถ้าเพิ่มเมนู "ประวัติการสั่งซื้อของฉัน" แก้ที่ `templates/base.html` ใน navbar เพียงไฟล์เดียว ทุกหน้าที่ยัง `{% extends 'base.html' %}` จะได้เมนูใหม่ทันที เพราะแต่ละหน้าเพียงเติมเนื้อหาใน `{% block content %}` ของตัวเอง ไม่ต้องคัดลอก navbar ไปแก้ทีละไฟล์ ลดโอกาสที่หน้าหนึ่งลืมอัปเดตและทำให้ UI ไม่ตรงกัน

## 10. Static Files: Development vs Production

ตอน develop ใช้ `runserver` ซึ่งมี `django.contrib.staticfiles` คอยหาไฟล์จาก `STATICFILES_DIRS` และเสิร์ฟให้ทันที แต่เมื่อ `DEBUG=False` Django จะไม่เสิร์ฟ static ให้ (และไม่ควรให้ Python process รับงานไฟล์) จึงต้องรัน `collectstatic` เพื่อรวบไฟล์ทั้งหมดไปที่ `STATIC_ROOT` แล้วให้ Nginx (หรือ CDN) เสิร์ฟไฟล์โดยตรง ซึ่งเร็วกว่า ประหยัด CPU ของ Django worker, รองรับ caching/compression และแยกภาระไฟล์ออกจากแอปพลิเคชัน
