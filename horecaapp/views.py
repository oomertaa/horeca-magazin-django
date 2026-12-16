from functools import wraps

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import translation
from django.views.decorators.http import require_POST
from django.http import HttpResponse
from django.contrib import messages
from django.conf import settings
from django.utils.html import escape
from datetime import datetime
from urllib.parse import urlencode, urlparse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Produs, Categorie, Profil
from .forms import (ProdusForm, InregistrareForm, ProfilForm, LoginForm,
                    EditareUtilizatorForm, SchimbareParolaForm, ETICHETE_UTILIZATOR)


ZILE = ["Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"]
LUNI = ["Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
        "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie"]

FORMAT_DATA = "%A, %-d %B %Y"

def data_in_romana(d, format=FORMAT_DATA):
    format = (format.replace("%A", ZILE[d.weekday()])
                    .replace("%B", LUNI[d.month - 1])
                    .replace("%-d", str(d.day)))
    return d.strftime(format)

accesari = []

PAGINI = ["/", "/info/", "/log/", "/istoric/", "/despre/"]
PROPRIETATI = ["id", "ip_client", "url", "parametri", "data"]

class Accesare:
    ultimul_id = 0
    def __init__(self, ip_client, url, parametri=None):
        Accesare.ultimul_id += 1
        self.id = Accesare.ultimul_id
        self.ip_client = ip_client
        self.url = url
        self.parametri = parametri if parametri is not None else {}
        self.data = datetime.now()

    def lista_parametri(self):
        return [(nume, valoare if valoare != "" else None)
                for nume, valoare in self.parametri.items()]

    def string_url(self):
        if self.parametri:
            return f"{self.url}?{urlencode(self.parametri, doseq=True)}"
        return self.url

    def pagina(self):
        return urlparse(self.url).path

    def calculeaza_data(self, format=FORMAT_DATA, tip=""):
        if tip == "zi":
            continut = data_in_romana(self.data, FORMAT_DATA)
        elif tip == "timp":
            continut = self.data.strftime("%H:%M:%S")
        else:
            continut = data_in_romana(self.data, format)
        return f"""
        <section>
            <h2>Data și ora</h2>
            <p>{continut}</p>
        </section>"""


    def __str__(self):
        return (f"id: {self.id}\n"
                f"ip_client: {self.ip_client}\n"
                f"string_url: {self.string_url()}\n"
                f"pagina: {self.pagina()}\n"
                f"calculeaza_data: {self.calculeaza_data(FORMAT_DATA + ' %H:%M:%S')}\n"
                f"lista_parametri: {self.lista_parametri()}")

def inregistreaza_accesare(request):
    parametri = {nume: valori if len(valori) > 1 else valori[0] for nume, valori in request.GET.lists()}
    accesare = Accesare(request.ip_client, request.build_absolute_uri(request.path), parametri)
    accesari.append(accesare)
    print(accesare)
    return accesare

def pagina_html(request, titlu, continut, status=200):
    return render(request, "horecaapp/pagina.html", {"titlu": titlu, "continut": continut}, status=status)

def valoare_proprietate(accesare, nume):
    if nume == "data":
        return data_in_romana(accesare.data, FORMAT_DATA + " %H:%M:%S")
    return escape(str(getattr(accesare, nume)))

def principala(request):
    inregistreaza_accesare(request)
    messages.info(request, "Bine ați venit! Consultați secțiunea Promoții pentru ofertele lunii curente.")
    return render(request, "horecaapp/principala.html")

def info(request):
    accesare = inregistreaza_accesare(request)
    messages.debug(request, f'Parametrul "data" = "{request.GET.get("data", "")}", IP client: {request.ip_client}')
    return render(request, "horecaapp/info.html", {
        "sectiune_data": accesare.calculeaza_data(FORMAT_DATA + " %H:%M:%S", request.GET.get("data", "")),
    })

def log(request):
    inregistreaza_accesare(request)

    selectie = accesari
    iduri = request.GET.getlist("iduri")
    if iduri:
        dubluri = request.GET.get("dubluri", "false") == "true"
        dupa_id = {a.id: a for a in accesari}
        selectie = []
        vazute = set()
        ignorate = 0
        for grup in iduri:
            for bucata in grup.split(","):
                bucata = bucata.strip()
                if not bucata.isdigit():
                    messages.error(request, f'Id-ul "{bucata}" nu este un număr')
                    continue
                id_accesare = int(bucata)
                if id_accesare not in dupa_id:
                    messages.error(request, f"Nu există accesarea cu id-ul {id_accesare}")
                    continue
                if id_accesare in vazute and not dubluri:
                    ignorate += 1
                    continue
                vazute.add(id_accesare)
                selectie.append(dupa_id[id_accesare])
        if ignorate:
            messages.warning(request, f"Au fost ignorate {ignorate} id-uri duplicate (folosiți dubluri=true pentru a le păstra)")
        if selectie:
            messages.success(request, f"Au fost găsite {len(selectie)} accesări după id-urile cerute")
        messages.debug(request, f"Filtru iduri={iduri}, dubluri={dubluri}: {len(selectie)} din {len(accesari)} accesări selectate")

    ultimele = request.GET.get("ultimele")
    if ultimele is not None:
        try:
            n = int(ultimele)
        except ValueError:
            n = -1
        if n < 0:
            messages.error(request, f'Parametrul ultimele trebuie să fie un număr întreg pozitiv, nu "{ultimele}"')
            return pagina_html(request, "Log", "", 400)
        if n > len(selectie):
            messages.warning(request, f"Există doar {len(selectie)} accesări față de {n} accesări cerute")
        else:
            selectie = selectie[len(selectie) - n:]

    tabel = request.GET.get("tabel")
    if tabel:
        coloane = PROPRIETATI if tabel == "tot" else [c.strip() for c in tabel.split(",")]
        for c in coloane:
            if c not in PROPRIETATI:
                messages.error(request, f'Proprietatea "{c}" nu există')
        coloane = [c for c in coloane if c in PROPRIETATI]
        antet = "".join(f"<th>{c}</th>" for c in coloane)
        randuri = "".join(
            "<tr>" + "".join(f"<td>{valoare_proprietate(a, c)}</td>" for c in coloane) + "</tr>"
            for a in selectie)
        afisare = f'<table border="1"><tr>{antet}</tr>{randuri}</table>'
    else:
        elemente = "".join(f"<li>{a.id}: {escape(a.string_url())}</li>" for a in selectie)
        afisare = f"<ul>{elemente}</ul>"

    numar_accesari = {p: 0 for p in PAGINI}
    for a in accesari:
        if a.pagina() in numar_accesari:
            numar_accesari[a.pagina()] += 1
    cea_mai_putin = min(numar_accesari, key=numar_accesari.get)
    cea_mai_mult = max(numar_accesari, key=numar_accesari.get)
    afisare += f"""
        <p>Pagina cea mai puțin accesată: {cea_mai_putin} ({numar_accesari[cea_mai_putin]} accesări)</p>
        <p>Pagina cea mai accesată: {cea_mai_mult} ({numar_accesari[cea_mai_mult]} accesări)</p>"""

    tip_accesari = request.GET.get("accesari")
    if tip_accesari == "nr":
        afisare += f"""
        <section>
            <h2>Număr accesări</h2>
            <p>De la pornirea serverului au fost {len(accesari)} accesări.</p>
        </section>"""
    elif tip_accesari == "detalii":
        elemente = "".join(
            f"<li>Accesarea {a.id}: {data_in_romana(a.data, FORMAT_DATA + ' %H:%M:%S')}</li>"
            for a in selectie)
        afisare += f"""
        <section>
            <h2>Detalii accesări</h2>
            <ul>{elemente}</ul>
        </section>"""

    nume_parametri = list(request.GET.keys())
    afisare += f"""
        <section>
            <h2>Parametri</h2>
            <p>Pagina a primit {len(nume_parametri)} parametri: {escape(", ".join(nume_parametri))}</p>
        </section>"""

    return pagina_html(request, "Log", afisare)

def istoric(request):
    inregistreaza_accesare(request)
    an_infiintare = settings.FIRMA["an_infiintare"]
    messages.info(request, f"În {datetime.now().year} împlinim {datetime.now().year - an_infiintare} ani de activitate.")
    return pagina_html(request, "Istoric", f"<p>Pe această pagină veți putea citi istoria firmei {settings.FIRMA['nume']}, de la înființarea din {an_infiintare} până astăzi.</p>")

def despre(request):
    inregistreaza_accesare(request)
    return render(request, "horecaapp/despre.html")

COLOANE_SORTARE = {
    "nume": ("nume", "Nume"),
    "pret": ("pret", "Preț"),
    "stoc": ("stoc", "Stoc"),
    "data": ("data_adaugare", "Data adăugării"),
    "garantie": ("garantie_luni", "Garanție"),
}


def pagina_eroare(request, titlu, mesaj, status=404):
    return render(request, "horecaapp/eroare.html",
                  {"titlu": titlu, "mesaj": mesaj, "status": status}, status=status)


def lista_produse(request, produse, categorie=None):
    # filtrare dupa taguri
    taguri_active = list(dict.fromkeys(t for t in request.GET.getlist("tag") if t))
    if taguri_active:
        produse = produse.filter(taguri__contains=taguri_active)

    # sortare
    sort = request.GET.get("sort")
    coloana = request.GET.get("coloana", "pret")
    if sort is not None:
        if sort not in ("a", "d"):
            messages.warning(request, f'Parametrul sort="{sort}" nu e valid (folosiți a sau d), produsele nu au fost sortate.')
            sort = None
        elif coloana not in COLOANE_SORTARE:
            messages.warning(request, f'Nu se poate sorta după coloana "{coloana}".')
            sort = None
        else:
            camp = COLOANE_SORTARE[coloana][0]
            produse = produse.order_by(("-" if sort == "d" else "") + camp, "id")

    # paginare
    nrPagina = request.GET.get("pagina") or 1
    paginator = Paginator(produse, settings.PROD_PER_PAG)
    try:
        obPagina = paginator.page(nrPagina)
    except PageNotAnInteger:
        messages.warning(request, f'"{nrPagina}" nu este un număr de pagină valid, se afișează prima pagină.')
        obPagina = paginator.page(1)
    except EmptyPage:
        obPagina = None
        messages.error(request, f"Pagina {nrPagina} nu există: nu mai sunt produse (total {paginator.num_pages} pagini).")
    if obPagina is not None:
        messages.debug(request, f"Paginator: {paginator.count} produse selectate, {paginator.per_page} pe pagină, "
                                f"pagina {obPagina.number}/{paginator.num_pages}, taguri={taguri_active}, sort={sort}, coloana={coloana}")

    return render(request, "horecaapp/produse.html", {
        "pagina": obPagina,
        "categorie": categorie,
        "taguri_active": taguri_active,
        "sort": sort,
        "coloana": coloana,
        "coloane_sortare": [(cheie, eticheta) for cheie, (_, eticheta) in COLOANE_SORTARE.items()],
        "stoc_min": settings.STOC_MIN,
    })


def afis_produse(request):
    inregistreaza_accesare(request)
    return lista_produse(request, Produs.objects.select_related("categorie", "brand"))


def afis_categorie(request, slug):
    inregistreaza_accesare(request)
    try:
        categorie = Categorie.objects.get(slug=slug)
    except Categorie.DoesNotExist:
        return pagina_eroare(request, "Categorie inexistentă", f'Categoria "{slug}" nu există.')
    return lista_produse(request, categorie.produse.select_related("categorie", "brand"), categorie)


def detalii_produs(request, id):
    inregistreaza_accesare(request)
    produs = (Produs.objects.select_related("categorie", "brand")
              .prefetch_related("ambalaje", "servicii").filter(id=id).first())
    if produs is None:
        return pagina_eroare(request, "Produs inexistent", f"Produsul cu id-ul {id} nu există.")
    # produse din aceeasi categorie
    similare = (Produs.objects.filter(categorie=produs.categorie)
                .exclude(id=produs.id)
                .order_by("?")[:settings.NR_PRODUSE_SIMILARE])
    return render(request, "horecaapp/produs.html", {
        "produs": produs,
        "similare": similare,
        "stoc_min": settings.STOC_MIN,
    })


def adauga_produs(request):
    inregistreaza_accesare(request)
    if request.method == "POST":
        form = ProdusForm(request.POST, request.FILES)
        if form.is_valid():
            produs = form.save(commit=False)
            pret_achizitie = form.cleaned_data["pret_achizitie"]
            adaos = form.cleaned_data["adaos_procent"]
            produs.pret = ProdusForm.calculeaza_pret(pret_achizitie, adaos)
            produs.disponibil = produs.stoc > 0
            produs.save()
            form.save_m2m()
            messages.success(request, f"Produsul „{produs.nume}” a fost adăugat cu prețul de {produs.pret} lei "
                                      f"({pret_achizitie} lei + {adaos}% adaos).")
            if not produs.disponibil:
                messages.warning(request, "Produsul are stocul 0, așa că a fost salvat ca indisponibil.")
            return redirect(produs.get_absolute_url())
        messages.error(request, "Produsul nu a fost salvat. Corectați câmpurile marcate cu roșu.")
    else:
        form = ProdusForm()
    return render(request, "horecaapp/adauga_produs.html", {"form": form})


def in_romana(view):
    # mesajele standard Django (parole, autentificare) apar in romana doar pe aceste pagini
    @wraps(view)
    def interior(request, *args, **kwargs):
        with translation.override("ro"):
            return view(request, *args, **kwargs)
    return interior


def text_afisare(valoare):
    if valoare is None or valoare == "":
        return "—"
    if isinstance(valoare, bool):
        return "Da" if valoare else "Nu"
    if hasattr(valoare, "strftime"):
        return valoare.strftime("%d.%m.%Y")
    return str(valoare)


def salveaza_in_sesiune(request, utilizator):
    campuri = ["username", "first_name", "last_name", "email", "telefon", "data_nasterii", "tara", "oras", "strada"]
    request.session["utilizator"] = [
        [ETICHETE_UTILIZATOR[c], text_afisare(getattr(utilizator, c))] for c in campuri
    ]
    profil = Profil.objects.filter(utilizator=utilizator).first()
    if profil is None:
        request.session["profil"] = None
    else:
        form = ProfilForm(instance=profil)
        request.session["profil"] = [
            [str(form.fields[c].label), text_afisare(getattr(profil, c))] for c in ProfilForm.Meta.fields
        ]


@in_romana
def inregistrare(request):
    inregistreaza_accesare(request)
    if request.method == "POST":
        form = InregistrareForm(request.POST)
        form_profil = ProfilForm(request.POST)
        if form.is_valid() and form_profil.is_valid():
            with transaction.atomic():
                utilizator = form.save()
                if form_profil.are_date():
                    profil = form_profil.save(commit=False)
                    profil.utilizator = utilizator
                    profil.save()
            messages.success(request, f"Contul „{utilizator.username}” a fost creat. Vă puteți autentifica.")
            return redirect("login")
        messages.error(request, "Contul nu a fost creat. Corectați câmpurile marcate cu roșu.")
    else:
        form = InregistrareForm()
        form_profil = ProfilForm()
    return render(request, "horecaapp/inregistrare.html", {"form": form, "form_profil": form_profil})


@in_romana
def autentificare(request):
    inregistreaza_accesare(request)
    if request.user.is_authenticated:
        return redirect("profil")
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            utilizator = form.get_user()
            login(request, utilizator)
            if form.cleaned_data["tine_minte"]:
                request.session.set_expiry(24 * 60 * 60)
            else:
                # sesiunea se termina la inchiderea browserului
                request.session.set_expiry(0)
            salveaza_in_sesiune(request, utilizator)
            messages.success(request, f"Bine ați venit, {utilizator.first_name or utilizator.username}!")
            return redirect("profil")
    else:
        form = LoginForm(request)
    return render(request, "horecaapp/login.html", {"form": form})


@require_POST
def deconectare(request):
    logout(request)
    messages.info(request, "V-ați deconectat.")
    return redirect("principala")


@login_required
def profil(request):
    inregistreaza_accesare(request)
    if "utilizator" not in request.session:
        # de exemplu, autentificare facuta din admin
        salveaza_in_sesiune(request, request.user)
    return render(request, "horecaapp/profil.html", {
        "date_utilizator": request.session["utilizator"],
        "date_profil": request.session["profil"],
    })


@login_required
@in_romana
def schimba_parola(request):
    inregistreaza_accesare(request)
    if request.method == "POST":
        form = SchimbareParolaForm(request.user, request.POST)
        if form.is_valid():
            utilizator = form.save()
            update_session_auth_hash(request, utilizator)
            messages.success(request, "Parola a fost schimbată.")
            return redirect("profil")
        messages.error(request, "Parola nu a fost schimbată. Corectați câmpurile marcate cu roșu.")
    else:
        form = SchimbareParolaForm(request.user)
    return render(request, "horecaapp/schimba_parola.html", {"form": form})


@login_required
@in_romana
def editeaza_date(request):
    inregistreaza_accesare(request)
    profil_existent = Profil.objects.filter(utilizator=request.user).first()
    if request.method == "POST":
        form = EditareUtilizatorForm(request.POST, instance=request.user)
        form_profil = ProfilForm(request.POST, instance=profil_existent)
        if form.is_valid() and form_profil.is_valid():
            with transaction.atomic():
                utilizator = form.save()
                if profil_existent is not None:
                    form_profil.save()
                elif form_profil.are_date():
                    profil_nou = form_profil.save(commit=False)
                    profil_nou.utilizator = utilizator
                    profil_nou.save()
            salveaza_in_sesiune(request, utilizator)
            messages.success(request, "Datele au fost actualizate.")
            return redirect("profil")
        messages.error(request, "Datele nu au fost salvate. Corectați câmpurile marcate cu roșu.")
    else:
        form = EditareUtilizatorForm(instance=request.user)
        form_profil = ProfilForm(instance=profil_existent)
    return render(request, "horecaapp/editeaza_date.html", {
        "form": form,
        "form_profil": form_profil,
        "are_profil": profil_existent is not None,
    })


def in_lucru(request):
    inregistreaza_accesare(request)
    return render(request, "horecaapp/in_lucru.html")

def detalii_accesare(request, id):
    inregistreaza_accesare(request)
    gasita = next((a for a in accesari if a.id == int(id)), None)
    if gasita is None:
        messages.error(request, f"Nu există accesarea cu id-ul {id}.")
        return pagina_html(request, f"Accesarea {id}", "", 404)
    messages.success(request, f"Accesarea {id} a fost găsită.")
    randuri = "".join(f"<tr><th>{p}</th><td>{valoare_proprietate(gasita, p)}</td></tr>" for p in PROPRIETATI)
    randuri += f"<tr><th>string_url</th><td>{escape(gasita.string_url())}</td></tr>"
    randuri += f"<tr><th>pagina</th><td>{escape(gasita.pagina())}</td></tr>"
    randuri += f"<tr><th>lista_parametri</th><td>{escape(str(gasita.lista_parametri()))}</td></tr>"
    return pagina_html(request, f"Accesarea {id}", f'<table border="1">{randuri}</table>')
