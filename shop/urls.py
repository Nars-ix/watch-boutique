from django.urls import path
from shop import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('boutique/', views.shop_view, name='shop'),
    path('api/catalog', views.catalog_api_view, name='catalog_api'),
    path('api/catalog/', views.catalog_api_view, name='catalog_api_slash'),
    path('montres/<slug:slug>/', views.product_detail_view, name='product'),
    path('commande/', views.checkout_view, name='checkout'),
    path('commande/<str:ref>/', views.order_status_view, name='order_status'),
    path('commande/<str:ref>/etat/', views.order_status_api, name='order_status_api'),
    path('commande/<str:ref>/reessayer/', views.retry_payment_view, name='retry_payment'),
    path('commande/<str:ref>/whatsapp/', views.switch_to_whatsapp_view, name='switch_to_whatsapp'),
    path('paiement/webhook/<str:provider>/', views.payment_webhook_view, name='payment_webhook'),
    path('paiement/fake/<int:payment_id>/', views.fake_payment_simulation_view, name='fake_payment_checkout'),
    path('contact/', views.contact_view, name='contact'),
    path('a-propos/', views.about_view, name='about'),
    path('faq/', views.faq_view, name='faq'),
    path('conditions-de-vente/', views.terms_view, name='terms'),
    path('confidentialite/', views.privacy_view, name='privacy'),
    path('retours-et-remboursements/', views.returns_view, name='returns'),
]
