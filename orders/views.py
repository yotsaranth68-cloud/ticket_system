from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from events.models import Event

from .forms import OrderForm
from .models import Order


def create_order(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    if request.method == 'POST':
        form = OrderForm(request.POST, event=event)
        if form.is_valid():
            with transaction.atomic():
                # 1. Build the Order object without saving it yet.
                order = form.save(commit=False)
                order.event = event
                order.save()
                # 2. Deduct the purchased quantity from the event stock.
                event.available_tickets -= order.quantity
                event.save()
            # 3. PRG Pattern: redirect so refreshing does not re-submit the order.
            return redirect('order-success', order_id=order.id)
    else:
        form = OrderForm(event=event)
    return render(request, 'orders/order_form.html', {
        'form': form,
        'event': event,
    })


def order_success(request, order_id):
    order = get_object_or_404(Order.objects.select_related('event'), pk=order_id)
    total_price = order.event.price * order.quantity
    return render(request, 'orders/order_success.html', {
        'order': order,
        'total_price': total_price,
    })
