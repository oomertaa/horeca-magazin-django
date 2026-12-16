from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.contrib.postgres.fields import ArrayField


class Categorie(models.Model):
    nume = models.CharField(
        max_length=60,
        unique=True,
        error_messages={
            "unique": "Exista deja o categorie cu acest nume.",
            "max_length": "Numele categoriei poate avea cel mult 60 de caractere.",
        },
    )
    slug = models.SlugField(
        max_length=60,
        unique=True,
        help_text="Partea din URL a categoriei (/categorii/<slug>/). Doar litere mici fara diacritice, cifre si cratime.",
        error_messages={"invalid": "Slug-ul poate contine doar litere, cifre, cratime si underscore."},
    )
    descriere = models.TextField(null=True, blank=True)
    culoare = models.CharField(
        max_length=7,
        default="#7a2e1d",
        help_text="Culoare in format hex (#rrggbb), folosita la afisarea produselor din categorie.",
    )
    sigla = models.CharField(
        max_length=60,
        default="fa-solid fa-box",
        help_text='Clasa iconului FontAwesome, de exemplu "fa-solid fa-utensils".',
    )
    ordine_afisare = models.PositiveSmallIntegerField(
        default=0,
        help_text="Categoriile cu numar mai mic apar primele in meniu.",
    )

    class Meta:
        verbose_name = "categorie"
        verbose_name_plural = "categorii"
        ordering = ["ordine_afisare", "nume"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(culoare__regex=r"^#[0-9A-Fa-f]{6}$"),
                name="categorie_culoare_hex",
                violation_error_message="Culoarea trebuie sa fie in format hex, de exemplu #1a2b3c.",
            ),
        ]

    def __str__(self):
        return self.nume

    def get_absolute_url(self):
        return reverse("categorie", args=[self.slug])


class Brand(models.Model):
    nume = models.CharField(
        max_length=80,
        unique=True,
        error_messages={"unique": "Acest brand exista deja."},
    )
    tara_origine = models.CharField(max_length=60, null=True, blank=True)
    an_infiintare = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Anul in care a fost infiintat producatorul (intre 1800 si 2100).",
    )
    site = models.URLField(
        null=True,
        blank=True,
        error_messages={"invalid": "Introduceti o adresa web valida, de exemplu https://www.exemplu.ro."},
    )

    class Meta:
        verbose_name = "brand"
        verbose_name_plural = "branduri"
        ordering = ["nume"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(an_infiintare__isnull=True)
                | models.Q(an_infiintare__gte=1800, an_infiintare__lte=2100),
                name="brand_an_infiintare_valid",
                violation_error_message="Anul infiintarii trebuie sa fie intre 1800 si 2100.",
            ),
        ]

    def __str__(self):
        if self.tara_origine:
            return f"{self.nume} ({self.tara_origine})"
        return self.nume


class Ambalaj(models.Model):
    class Meta:
        verbose_name = "ambalaj"
        verbose_name_plural = "ambalaje"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(nivel_rezistenta__lte=10) & models.Q(nivel_rezistenta__gte=1),
                name='limite_rezista_ambalaj',
                violation_error_message="Nivelul de rezistenta trebuie sa fie intre 1 si 10 inclusiv!"
            )
        ]
    nume=models.CharField(max_length=200, unique=True)
    culoare=models.CharField(max_length=100, null=True)
    nivel_rezistenta=models.PositiveIntegerField(
        help_text="Valori intre 1 si 10. Un numar mai mare indica rezistenta mai mare",
        null=True
    )
    descriere = models.TextField(null=True)

    def __str__(self):
        return f"{self.nume}: {self.culoare}"


class ServiciuAditional(models.Model):
    nume = models.CharField(max_length=100, unique=True)
    pret = models.DecimalField(max_digits=8, decimal_places=2)
    durata_ore = models.PositiveSmallIntegerField(
        default=1,
        help_text="Durata estimata a serviciului, in ore (intre 1 si 72).",
    )

    class Meta:
        verbose_name = "serviciu aditional"
        verbose_name_plural = "servicii aditionale"
        ordering = ["pret"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(pret__gte=0),
                name="serviciu_pret_pozitiv",
                violation_error_message="Pretul serviciului nu poate fi negativ.",
            ),
            models.CheckConstraint(
                condition=models.Q(durata_ore__gte=1, durata_ore__lte=72),
                name="serviciu_durata_valida",
                violation_error_message="Durata trebuie sa fie intre 1 si 72 de ore.",
            ),
        ]

    def __str__(self):
        return f"{self.nume} ({self.pret} lei)"


class SediuCompanie(models.Model):
    oras = models.CharField(max_length=60)
    adresa = models.CharField(max_length=200)
    telefon = models.CharField(max_length=20)
    email = models.EmailField(
        null=True,
        blank=True,
        error_messages={"invalid": "Adresa de email a sediului nu este valida."},
    )
    este_principal = models.BooleanField(
        default=False,
        help_text="Bifati doar pentru sediul central. Poate exista un singur sediu principal.",
    )

    class Meta:
        verbose_name = "sediu companie"
        verbose_name_plural = "sedii companie"
        ordering = ["-este_principal", "oras"]
        constraints = [
            models.UniqueConstraint(
                fields=["este_principal"],
                condition=models.Q(este_principal=True),
                name="un_singur_sediu_principal",
                violation_error_message="Poate exista un singur sediu principal.",
            ),
        ]

    def __str__(self):
        return f"{self.oras}, {self.adresa}"


class ZonaDepozitare(models.Model):
    """Entitate slaba: cod_zona e unic doar in cadrul sediului."""

    TIPURI_TEMPERATURA = [
        ("ambientala", "Ambientala"),
        ("refrigerata", "Refrigerata (0..8 °C)"),
        ("congelata", "Congelata (sub -18 °C)"),
    ]

    sediu = models.ForeignKey(SediuCompanie, on_delete=models.CASCADE, related_name="zone")
    cod_zona = models.CharField(max_length=10)
    capacitate_m3 = models.DecimalField(max_digits=8, decimal_places=2)
    tip_temperatura = models.CharField(max_length=12, choices=TIPURI_TEMPERATURA, default="ambientala")

    class Meta:
        verbose_name = "zona de depozitare"
        verbose_name_plural = "zone de depozitare"
        constraints = [
            models.UniqueConstraint(fields=["sediu", "cod_zona"], name="cod_zona_unic_per_sediu"),
            models.CheckConstraint(
                condition=models.Q(capacitate_m3__gt=0),
                name="zona_capacitate_pozitiva",
                violation_error_message="Capacitatea zonei trebuie sa fie mai mare decat 0.",
            ),
        ]

    def __str__(self):
        return f"{self.cod_zona} @ {self.sediu.oras}"


class Produs(models.Model):
    MATERIALE = [
        ("inox", "Inox"),
        ("aluminiu", "Aluminiu"),
        ("fonta", "Fonta"),
        ("lemn", "Lemn"),
        ("plastic", "Plastic"),
        ("portelan", "Portelan"),
        ("sticla", "Sticla"),
        ("textil", "Textil"),
        ("altul", "Altul"),
    ]

    nume = models.CharField(
        max_length=200,
        unique=True,
        error_messages={
            "unique": "Exista deja un produs cu acest nume.",
            "max_length": "Numele produsului poate avea cel mult 200 de caractere.",
        },
    )
    descriere = models.TextField(null=True, blank=True)
    pret = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        error_messages={"max_digits": "Pretul poate avea cel mult 8 cifre inainte de virgula."},
    )
    culoare = models.CharField(max_length=100, null=True, blank=True)
    culori_disponibile = ArrayField(
        models.CharField(max_length=30),
        null=True,
        blank=True,
        help_text="Culorile in care se poate comanda produsul, separate prin virgula.",
    )
    nivel_rezistenta = models.PositiveSmallIntegerField(default=5)
    material = models.CharField(max_length=10, choices=MATERIALE, default="inox")
    greutate_kg = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Greutatea neta a produsului, in kilograme (folosita la calculul transportului).",
    )
    garantie_luni = models.PositiveSmallIntegerField(
        default=12,
        help_text="Garantia oferita de producator, in luni (maxim 120).",
    )
    disponibil = models.BooleanField(default=True)
    data_adaugare = models.DateTimeField(default=timezone.now)
    stoc = models.PositiveIntegerField(
        default=0,
        help_text="Numarul de bucati din depozit. Sub pragul STOC_MIN produsul apare cu stoc limitat.",
    )
    taguri = ArrayField(
        models.CharField(max_length=30),
        default=list,
        blank=True,
        help_text="Cuvinte cheie, separate prin virgula (de exemplu: inox,profesional).",
    )
    imagine = models.ImageField(upload_to="produse/", null=True, blank=True)

    categorie = models.ForeignKey(Categorie, on_delete=models.PROTECT, related_name="produse")
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name="produse")
    ambalaje = models.ManyToManyField(Ambalaj, blank=True, related_name="produse")
    servicii = models.ManyToManyField(ServiciuAditional, blank=True, related_name="produse")
    zone = models.ManyToManyField(ZonaDepozitare, through="Depozitare", blank=True, related_name="produse")

    class Meta:
        verbose_name = "produs"
        verbose_name_plural = "produse"
        ordering = ["nume"]
        indexes = [
            models.Index(fields=["pret"], name="produs_pret_idx"),
            models.Index(fields=["data_adaugare"], name="produs_data_idx"),
            models.Index(fields=["stoc"], name="produs_stoc_idx"),
            models.Index(fields=["material"], name="produs_material_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(nivel_rezistenta__gte=1) & models.Q(nivel_rezistenta__lte=10),
                name="limite_rezista_produs",
                violation_error_message="Nivelul de rezistenta trebuie sa fie intre 1 si 10 inclusiv!",
            ),
            models.CheckConstraint(
                condition=models.Q(pret__gt=0),
                name="produs_pret_pozitiv",
                violation_error_message="Pretul produsului trebuie sa fie mai mare decat 0.",
            ),
            models.CheckConstraint(
                condition=models.Q(garantie_luni__lte=120),
                name="produs_garantie_max",
                violation_error_message="Garantia nu poate depasi 120 de luni.",
            ),
            models.CheckConstraint(
                condition=models.Q(greutate_kg__isnull=True) | models.Q(greutate_kg__gt=0),
                name="produs_greutate_pozitiva",
                violation_error_message="Greutatea, daca e completata, trebuie sa fie mai mare decat 0.",
            ),
            models.CheckConstraint(
                condition=models.Q(disponibil=False) | models.Q(stoc__gt=0),
                name="produs_disponibil_cu_stoc",
                violation_error_message="Un produs disponibil trebuie sa aiba cel putin o bucata in stoc.",
            ),
        ]

    def __str__(self):
        return f"{self.nume}: {self.pret} lei"

    def get_absolute_url(self):
        return reverse("produs", args=[self.id])


class Depozitare(models.Model):
    """Asocierea M:N Produs - ZonaDepozitare, cu atributul cantitate."""

    produs = models.ForeignKey(Produs, on_delete=models.CASCADE)
    zona = models.ForeignKey(ZonaDepozitare, on_delete=models.CASCADE)
    cantitate = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "depozitare"
        verbose_name_plural = "depozitari"
        constraints = [
            models.UniqueConstraint(fields=["produs", "zona"], name="produs_o_data_per_zona"),
        ]

    def __str__(self):
        return f"{self.produs.nume} in {self.zona}: {self.cantitate} buc."


class Utilizator(AbstractUser):
    # campurile sunt obligatorii in formularul de inregistrare;
    # in model pot lipsi ca sa mearga si createsuperuser
    telefon = models.CharField(max_length=15, blank=True)
    data_nasterii = models.DateField(null=True, blank=True)
    tara = models.CharField(max_length=60, blank=True)
    oras = models.CharField(max_length=60, blank=True)
    strada = models.CharField(max_length=150, blank=True)

    class Meta:
        verbose_name = "utilizator"
        verbose_name_plural = "utilizatori"

    def __str__(self):
        return self.username


class Profil(models.Model):
    utilizator = models.OneToOneField(Utilizator, on_delete=models.CASCADE, related_name="profil")
    nume_firma = models.CharField(max_length=100, blank=True)
    cui = models.CharField(max_length=12, blank=True)
    adresa_livrare = models.CharField(max_length=200, blank=True)
    newsletter = models.BooleanField(default=False)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profiluri"

    def __str__(self):
        return f"Profil {self.utilizator.username}"


class Departament(models.Model):
    nume = models.CharField(max_length=60, unique=True)
    descriere = models.TextField(blank=True)
    sef = models.OneToOneField(
        "Angajat",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="departament_condus",
    )

    class Meta:
        verbose_name = "departament"
        verbose_name_plural = "departamente"
        ordering = ["nume"]

    def __str__(self):
        return self.nume


class Angajat(models.Model):
    utilizator = models.OneToOneField(Utilizator, on_delete=models.CASCADE, related_name="angajat")
    departament = models.ForeignKey(Departament, on_delete=models.PROTECT, related_name="angajati")
    functie = models.CharField(max_length=60)
    data_angajare = models.DateField(default=timezone.now)
    salariu = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        verbose_name = "angajat"
        verbose_name_plural = "angajati"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(salariu__gt=0),
                name="angajat_salariu_pozitiv",
                violation_error_message="Salariul trebuie sa fie mai mare decat 0.",
            ),
        ]

    def __str__(self):
        return f"{self.utilizator.get_full_name() or self.utilizator.username} ({self.functie})"


class Comanda(models.Model):
    STATUSURI = [
        ("plasata", "Plasata"),
        ("procesare", "In procesare"),
        ("livrata", "Livrata"),
        ("anulata", "Anulata"),
    ]

    utilizator = models.ForeignKey(Utilizator, on_delete=models.PROTECT, related_name="comenzi")
    produse = models.ManyToManyField(Produs, through="ProdusComanda", related_name="comenzi")
    data_plasare = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUSURI, default="plasata")
    prin_curier = models.BooleanField(default=True)
    adresa_livrare = models.CharField(max_length=200)
    observatii = models.TextField(blank=True)

    class Meta:
        verbose_name = "comanda"
        verbose_name_plural = "comenzi"
        ordering = ["-data_plasare"]

    def __str__(self):
        return f"Comanda {self.id} ({self.utilizator.username})"


class ProdusComanda(models.Model):
    """Asocierea M:N Comanda - Produs, cu atributul cantitate."""

    comanda = models.ForeignKey(Comanda, on_delete=models.CASCADE)
    produs = models.ForeignKey(Produs, on_delete=models.PROTECT)
    cantitate = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "produs din comanda"
        verbose_name_plural = "produse din comenzi"
        constraints = [
            models.UniqueConstraint(fields=["comanda", "produs"], name="produs_o_data_per_comanda"),
            models.CheckConstraint(
                condition=models.Q(cantitate__gte=1),
                name="comanda_cantitate_minima",
                violation_error_message="Cantitatea trebuie sa fie cel putin 1.",
            ),
        ]

    def __str__(self):
        return f"{self.cantitate} x {self.produs.nume}"


class Review(models.Model):
    utilizator = models.ForeignKey(Utilizator, on_delete=models.CASCADE, related_name="reviewuri")
    rating = models.PositiveSmallIntegerField()
    comentariu = models.TextField()
    data = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "review"
        verbose_name_plural = "review-uri"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1, rating__lte=5),
                name="review_rating_1_5",
                violation_error_message="Rating-ul trebuie sa fie intre 1 si 5.",
            ),
        ]

    def __str__(self):
        return f"{self.rating}/5 de la {self.utilizator.username}"


class IntrebareProdus(models.Model):
    utilizator = models.ForeignKey(Utilizator, on_delete=models.CASCADE, related_name="intrebari")
    text = models.TextField()
    raspuns = models.TextField(blank=True)
    data = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "intrebare despre produs"
        verbose_name_plural = "intrebari despre produse"

    def __str__(self):
        return self.text[:50]


class Voucher(models.Model):
    utilizator = models.ForeignKey(Utilizator, on_delete=models.CASCADE, related_name="vouchere")
    cod = models.CharField(max_length=20, unique=True)
    procent_reducere = models.PositiveSmallIntegerField()
    data_expirare = models.DateField()
    folosit = models.BooleanField(default=False)

    class Meta:
        verbose_name = "voucher"
        verbose_name_plural = "vouchere"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(procent_reducere__gte=1, procent_reducere__lte=90),
                name="voucher_procent_valid",
                violation_error_message="Reducerea trebuie sa fie intre 1% si 90%.",
            ),
        ]

    def __str__(self):
        return f"{self.cod} (-{self.procent_reducere}%)"
