from django.urls import path, re_path
from . import views

urlpatterns = [
    path('', views.principala, name="principala"),
    path('info/', views.info, name="info"),
    path('log/', views.log, name="log"),
    path('istoric/', views.istoric, name="istoric"),
    path('despre/', views.despre, name="despre"),
    path('produse/', views.afis_produse, name="produse"),
    path('produse/adauga/', views.adauga_produs, name="adauga_produs"),
    path('produse/<int:id>/', views.detalii_produs, name="produs"),
    path('categorii/<slug:slug>/', views.afis_categorie, name="categorie"),
    path('inregistrare/', views.inregistrare, name="inregistrare"),
    path('login/', views.autentificare, name="login"),
    path('logout/', views.deconectare, name="logout"),
    path('profil/', views.profil, name="profil"),
    path('profil/parola/', views.schimba_parola, name="schimba_parola"),
    path('profil/editare/', views.editeaza_date, name="editeaza_date"),
    path('contact/', views.in_lucru, name="contact"),
    path('cos_virtual/', views.in_lucru, name="cos_virtual"),
    path('livrare/', views.in_lucru, name="livrare"),
    path('cerere_oferta/', views.in_lucru, name="cerere_oferta"),
    re_path(r'^accesare(?P<id>\d+)/?$', views.detalii_accesare, name="accesare"),
]
