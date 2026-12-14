import time

from django.http import HttpResponse


def process_payment(request):
    # Lab simulation: QR generation and ticket email take time.
    time.sleep(2)
    return HttpResponse(
        '<h1>Payments App</h1>'
        '<p>ชำระเงินสำเร็จ! สร้าง QR Code และส่งอีเมลตั๋วเรียบร้อยแล้ว</p>'
    )
