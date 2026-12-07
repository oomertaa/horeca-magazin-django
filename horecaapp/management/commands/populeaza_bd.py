import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from horecaapp.models import (Ambalaj, Brand, Categorie, Depozitare, Produs,
                              SediuCompanie, ServiciuAditional, ZonaDepozitare)

BRANDURI = [
    ("Rational", "Germania", 1973, "https://www.rational-online.com"),
    ("Hendi", "Olanda", 1938, "https://www.hendi.eu"),
    ("Victorinox", "Elveția", 1884, "https://www.victorinox.com"),
    ("Bartscher", "Germania", 1876, "https://www.bartscher.com"),
    ("Liebherr", "Germania", 1949, "https://www.liebherr.com"),
    ("Tramontina", "Brazilia", 1911, "https://www.tramontina.com"),
    ("HorecaPro", "România", 2015, None),
]

AMBALAJE = [
    ("Cutie carton simplă", "maro", 4, "Cutie din carton ondulat pentru produse ușoare."),
    ("Cutie carton dublu", "maro", 7, "Carton dublu strat pentru produse grele."),
    ("Folie cu bule", "transparent", 3, "Protecție suplimentară pentru obiecte fragile."),
    ("Ladă lemn", "natur", 10, "Ladă din lemn pentru echipamente voluminoase."),
    ("Pungă textilă", "alb", 2, "Pungă reutilizabilă pentru textile."),
]

SERVICII = [
    ("Livrare la etaj", Decimal("50.00"), 1),
    ("Montaj echipament", Decimal("250.00"), 4),
    ("Instruire personal", Decimal("400.00"), 8),
    ("Revizie anuală", Decimal("300.00"), 3),
    ("Garanție extinsă 12 luni", Decimal("199.99"), 1),
]

SEDII = [
    ("București", "Str. Industriilor nr. 12", "0721345678", "contact@horecapro.ro", True),
    ("Cluj-Napoca", "Bd. Muncii nr. 45", "0722111222", "cluj@horecapro.ro", False),
    ("Iași", "Str. Păcurari nr. 8", "0733222333", "iasi@horecapro.ro", False),
    ("Timișoara", "Calea Aradului nr. 101", "0744333444", "timisoara@horecapro.ro", False),
    ("Constanța", "Bd. Mamaia nr. 200", "0755444555", None, False),
]

ZONE = [  # (oras sediu, cod, capacitate, tip)
    ("București", "A1", Decimal("120.00"), "ambientala"),
    ("București", "R1", Decimal("40.50"), "refrigerata"),
    ("Cluj-Napoca", "A1", Decimal("80.00"), "ambientala"),
    ("Iași", "A1", Decimal("60.00"), "ambientala"),
    ("Timișoara", "C1", Decimal("25.00"), "congelata"),
    ("Constanța", "A1", Decimal("45.00"), "ambientala"),
]

# produse noi: nume, categorie, brand, pret, material, stoc, taguri, culori, descriere, greutate, garantie
PRODUSE_NOI = [
    ("Cuptor convecție 6 tăvi", "echipamente-gatire", "Rational", "18450.00", "inox", 3,
     ["profesional", "electric", "restaurant"], ["inox"],
     "Cuptor cu convecție și abur, 6 tăvi GN 1/1, ideal pentru restaurante.", "72.00", 24),
    ("Friteuză dublă 2x8L", "echipamente-gatire", "Bartscher", "2150.00", "inox", 9,
     ["profesional", "electric", "fast-food"], ["inox"],
     "Friteuză electrică cu două cuve independente de câte 8 litri.", "14.50", 12),
    ("Set cuțite bucătar 5 piese", "vase-ustensile", "Victorinox", "689.90", "inox", 18,
     ["set", "profesional", "bucatarie"], ["negru", "inox"],
     "Set de cuțite forjate pentru bucătari profesioniști.", "1.80", 60),
    ("Farfurie întinsă porțelan 27cm", "vesela", "Tramontina", "24.50", "portelan", 400,
     ["restaurant", "portelan", "alb"], ["alb", "crem"],
     "Farfurie din porțelan rezistent la șocuri termice, compatibilă cu mașina de spălat vase.", "0.65", 12),
    ("Vitrină frigorifică 900L", "refrigerare", "Liebherr", "9800.00", "inox", 1,
     ["profesional", "refrigerare", "cofetarie"], ["alb", "negru"],
     "Vitrină verticală cu uși de sticlă și iluminare LED.", "150.00", 24),
    ("Scaun terasă stivuibil", "mobilier", "HorecaPro", "189.00", "aluminiu", 0,
     ["terasa", "stivuibil"], ["gri", "negru", "alb"],
     "Scaun ușor din aluminiu, rezistent la intemperii.", "3.20", 12),
]

PRODUSE_VECHI = {
    "Masa-de-calcat": ("HorecaPro", "Masă de călcat profesională pentru spălătorii hoteliere.", "8.50", ["alb"]),
    "Prosoape Albe": ("HorecaPro", "Prosoape din bumbac 100%, 500 g/m².", "0.40", ["alb"]),
    "Masa Bucatarie": ("Hendi", "Masă de lucru din aluminiu cu blat rezistent.", "35.00", ["aluminiu"]),
    "Fier de calcat": ("Bartscher", "Fier de călcat cu abur, 2400 W.", "1.60", ["albastru", "alb"]),
    "Lenjerie alba": ("HorecaPro", "Lenjerie de pat din bumbac satinat.", "1.20", ["alb", "crem"]),
    "Lavete curatenie": ("Hendi", "Lavete din microfibră, set de 10 bucăți.", "0.30", ["verde", "albastru", "galben"]),
    "Oala": ("Tramontina", "Oală din aluminiu de 20 L pentru bucătării profesionale.", "4.20", ["aluminiu"]),
    "Tigaie": ("Tramontina", "Tigaie din fontă de 28 cm.", "2.90", ["rosu", "negru"]),
}


class Command(BaseCommand):
    help = "Populează baza de date cu date de test pentru toate modelele."

    @transaction.atomic
    def handle(self, *args, **options):
        random.seed(2026)
        branduri = {}
        for nume, tara, an, site in BRANDURI:
            branduri[nume], _ = Brand.objects.update_or_create(
                nume=nume, defaults=dict(tara_origine=tara, an_infiintare=an, site=site))

        ambalaje = []
        for nume, culoare, rezistenta, descriere in AMBALAJE:
            a, _ = Ambalaj.objects.update_or_create(
                nume=nume, defaults=dict(culoare=culoare, nivel_rezistenta=rezistenta, descriere=descriere))
            ambalaje.append(a)

        servicii = []
        for nume, pret, durata in SERVICII:
            s, _ = ServiciuAditional.objects.update_or_create(
                nume=nume, defaults=dict(pret=pret, durata_ore=durata))
            servicii.append(s)

        sedii = {}
        for oras, adresa, telefon, email, principal in SEDII:
            sedii[oras], _ = SediuCompanie.objects.update_or_create(
                oras=oras, adresa=adresa,
                defaults=dict(telefon=telefon, email=email, este_principal=principal))

        zone = []
        for oras, cod, capacitate, tip in ZONE:
            z, _ = ZonaDepozitare.objects.update_or_create(
                sediu=sedii[oras], cod_zona=cod,
                defaults=dict(capacitate_m3=capacitate, tip_temperatura=tip))
            zone.append(z)

        categorii = {c.slug: c for c in Categorie.objects.all()}
        for (nume, cat, brand, pret, material, stoc, taguri, culori,
             descriere, greutate, garantie) in PRODUSE_NOI:
            Produs.objects.update_or_create(nume=nume, defaults=dict(
                categorie=categorii[cat], brand=branduri[brand], pret=Decimal(pret),
                material=material, stoc=stoc, disponibil=stoc > 0, taguri=taguri,
                culori_disponibile=culori, culoare=culori[0], descriere=descriere,
                greutate_kg=Decimal(greutate), garantie_luni=garantie))

        for nume, (brand, descriere, greutate, culori) in PRODUSE_VECHI.items():
            Produs.objects.filter(nume=nume).update(
                brand=branduri[brand], descriere=descriere,
                greutate_kg=Decimal(greutate), culori_disponibile=culori)

        # legaturi M:N si depozitare
        for produs in Produs.objects.filter(nume__in=[p[0] for p in PRODUSE_NOI] + list(PRODUSE_VECHI)):
            produs.ambalaje.set(random.sample(ambalaje, 2))
            produs.servicii.set(random.sample(servicii, random.randint(0, 2)))
            for zona in random.sample(zone, 2):
                Depozitare.objects.update_or_create(
                    produs=produs, zona=zona, defaults=dict(cantitate=random.randint(1, 50)))

        self.stdout.write(self.style.SUCCESS(
            f"Gata: {Categorie.objects.count()} categorii, {Brand.objects.count()} branduri, "
            f"{Ambalaj.objects.count()} ambalaje, {ServiciuAditional.objects.count()} servicii, "
            f"{SediuCompanie.objects.count()} sedii, {ZonaDepozitare.objects.count()} zone, "
            f"{Depozitare.objects.count()} depozitări, {Produs.objects.count()} produse."))
