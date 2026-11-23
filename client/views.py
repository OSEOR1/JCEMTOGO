import json
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .bonplan import DEFAULT_PAGE, get_bon_plan
from .models import ContactMessage, JobApplication, JobOffer, Order


def home(request):
    return render(request, 'client/home.html')


def about(request):
    return render(request, 'client/about.html')


def careers_jobs(request):
    offers = JobOffer.objects.filter(is_active=True)
    return render(request, 'client/careers_jobs.html', {'offers': offers})


def careers_spontaneous(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        position = request.POST.get('position', '').strip()
        cv_link = request.POST.get('cv_link', '').strip()
        message = request.POST.get('message', '').strip()

        offer = None
        offer_id = request.POST.get('offer_id', '').strip()
        if offer_id.isdigit():
            offer = JobOffer.objects.filter(pk=int(offer_id), is_active=True).first()

        if not first_name or not last_name or not email or not phone:
            messages.error(request, 'Merci de renseigner vos nom, prénom, email et téléphone.')
            return render(request, 'client/careers_spontaneous.html', {
                'form_data': {
                    'first_name': first_name, 'last_name': last_name, 'email': email,
                    'phone': phone, 'position': position, 'cv_link': cv_link, 'message': message,
                },
                'offer': offer,
            })

        JobApplication.objects.create(
            offer=offer,
            is_spontaneous=offer is None and not position,
            first_name=first_name, last_name=last_name, email=email, phone=phone,
            position=position or (offer.title if offer else ''),
            cv_link=cv_link, message=message,
        )
        messages.success(request, 'Merci ! Votre candidature a bien été transmise à notre service RH.')
        return redirect('client:careers_spontaneous')

    offer = None
    offer_id = request.GET.get('offer', '').strip()
    if offer_id.isdigit():
        offer = JobOffer.objects.filter(pk=int(offer_id), is_active=True).first()
    prefill = request.GET.get('poste', '').strip()
    return render(request, 'client/careers_spontaneous.html', {
        'offer': offer,
        'form_data': {'position': offer.title if offer else prefill},
    })


# Local posters, shown while the Bon Plan API is not configured or does not answer.
LOCAL_POSTERS = [
    ('zencard_pub2.jpg', 'ZenCard – Offre Spéciale'),
    ('zencard_pub3.jpg', 'ZenCard – Promotion Exclusive'),
    ('zencard_pub5.jpg', 'ZenCard – Bon Plan #5'),
    ('zencard_pub5b.jpg', 'ZenCard – Édition Spéciale'),
    ('zencard_pub6.jpg', 'ZenCard – Bon Plan #6'),
    ('zencard_pub6b.jpg', 'ZenCard – Offre Limitée'),
    ('zencard_pub7.jpg', 'ZenCard – Bon Plan #7'),
    ('zencard_product.jpg', 'ZenCard – Le Produit'),
]
LOCAL_CARDS = [{
    'title': 'Formation Gratuite : Excel RH',
    'text': 'Kapi Consult vous offre un accès gratuit à sa formation Excel RH.',
    'badge': 'Bon Plan',
    'url': '',
}]


def bon_plan(request):
    content = get_bon_plan('fr') or {
        'posters': [
            {'title': title, 'image': static(f'client/images/{name}'), 'badge': 'ZenCard'}
            for name, title in LOCAL_POSTERS
        ],
        'cards': LOCAL_CARDS,
    }
    # Layout set in the Bon Plan admin (texts: None = this site's own text).
    page = content.get('page') or DEFAULT_PAGE
    cards = content['cards'] if page['showCards'] else []
    return render(request, 'client/bon_plan.html', {
        'posters': content['posters'],
        'cards': cards,
        'offer_count': len(content['posters']) + len(cards),
        'page': page,
        'texts': page['texts'],
    })


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        if not name or not email or not message:
            messages.error(request, 'Merci de renseigner votre nom, votre email et votre message.')
            return render(request, 'client/contact.html', {
                'form_data': {
                    'name': name, 'email': email, 'phone': phone,
                    'subject': subject, 'message': message,
                },
            })

        ContactMessage.objects.create(
            name=name, email=email, phone=phone, subject=subject, message=message,
        )
        messages.success(request, 'Merci ! Votre message a bien été envoyé. Notre équipe vous recontacte rapidement.')
        return redirect('client:contact')

    return render(request, 'client/contact.html')


@require_http_methods(['POST'])
def submit_order(request):
    data = json.loads(request.body.decode('utf-8'))
    order = Order.objects.create(
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', ''),
        phone=data.get('phone', ''),
        email=data.get('email', ''),
        company=data.get('company', ''),
        address=data.get('address', ''),
        instructions=data.get('instructions', ''),
        delivery_slot=data.get('delivery_slot', ''),
        payment_method=data.get('payment_method', 'tmoney'),
        products=data.get('products', []),
        total_amount=data.get('total_amount', 0),
    )
    return JsonResponse({'redirect_url': reverse('client:confirmation', args=[order.pk])})


def confirmation(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    formatted_total = '{:,}'.format(order.total_amount).replace(',', ' ')
    return render(request, 'client/confirmation.html', {'order': order, 'formatted_total': formatted_total})


