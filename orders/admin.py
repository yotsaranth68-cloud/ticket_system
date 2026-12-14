from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'event', 'customer_email', 'quantity', 'is_paid', 'created_at')
    list_filter = ('is_paid', 'event')
    search_fields = ('customer_email',)
