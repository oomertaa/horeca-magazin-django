import csv
import json

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpResponse
from django.utils.html import format_html

from .models import (Ambalaj, Angajat, Brand, Categorie, Comanda, Departament,
                     Depozitare, IntrebareProdus, Produs, ProdusComanda, Profil,
                     Review, SediuCompanie, ServiciuAditional, Utilizator, Voucher,
                     ZonaDepozitare)

admin.site.site_title = "HorecaPro admin"
admin.site.site_header = "HorecaPro - Administrare magazin"
admin.site.index_title = "Panou de control al magazinului"
admin.site.site_url = "/produse/"


COLOANE_EXPORT = ["id", "nume", "categorie", "brand", "pret", "material", "stoc", "disponibil", "taguri"]


def _valoare_export(produs, coloana):
    valoare = getattr(produs, coloana)
    if coloana in ("categorie", "brand"):
        return str(valoare) if valoare else ""
    return valoare


@admin.action(description="Exportă produsele selectate în CSV")
def exporta_csv(modeladmin, request, queryset):
    raspuns = HttpResponse(content_type="text/csv; charset=utf-8")
    raspuns["Content-Disposition"] = 'attachment; filename="produse.csv"'
    raspuns.write("﻿")  # BOM pentru Excel
    scriitor = csv.writer(raspuns)
    scriitor.writerow(COLOANE_EXPORT)
    for produs in queryset.select_related("categorie", "brand"):
        scriitor.writerow([_valoare_export(produs, c) for c in COLOANE_EXPORT])
    return raspuns


@admin.action(description="Exportă produsele selectate în JSON")
def exporta_json(modeladmin, request, queryset):
    date = [{c: _valoare_export(p, c) for c in COLOANE_EXPORT}
            for p in queryset.select_related("categorie", "brand")]
    raspuns = HttpResponse(
        json.dumps(date, cls=DjangoJSONEncoder, ensure_ascii=False, indent=2),
        content_type="application/json; charset=utf-8")
    raspuns["Content-Disposition"] = 'attachment; filename="produse.json"'
    return raspuns


@admin.action(description="Marchează produsele selectate ca indisponibile")
def marcheaza_indisponibil(modeladmin, request, queryset):
    nr = queryset.update(disponibil=False)
    modeladmin.message_user(request, f"{nr} produse au fost marcate ca indisponibile.", messages.SUCCESS)


@admin.action(description="Reaprovizionează stocul (+10 bucăți) și marchează disponibil")
def reaprovizioneaza(modeladmin, request, queryset):
    for produs in queryset:
        produs.stoc += 10
        produs.disponibil = True
        produs.save(update_fields=["stoc", "disponibil"])
    modeladmin.message_user(request, f"Stocul a crescut cu 10 pentru {queryset.count()} produse.", messages.SUCCESS)


@admin.register(Produs)
class ProdusAdmin(admin.ModelAdmin):
    # ordinea coloanelor difera de ordinea campurilor din model
    list_display = ("nume", "pret_formatat", "categorie_colorata", "brand_tara",
                    "stoc_afisat", "disponibil", "material", "data_adaugare")
    list_display_links = ("nume",)
    list_filter = ("categorie", "material", "disponibil", "brand")
    search_fields = ("nume", "descriere")
    search_help_text = ("Caută după nume sau descriere. Se afișează produsele care conțin "
                        "textul căutat în oricare dintre cele două câmpuri (fără diferență între litere mari și mici).")
    ordering = ("-pret",)
    list_per_page = 5
    date_hierarchy = "data_adaugare"
    filter_horizontal = ("ambalaje", "servicii")
    actions = [exporta_csv, exporta_json, marcheaza_indisponibil, reaprovizioneaza]

    fieldsets = (
        ("Date principale", {
            "fields": ("nume", "categorie", "pret", "stoc", "disponibil", "material"),
        }),
        ("Detalii produs", {
            "fields": ("descriere", "imagine", "taguri", "brand", "garantie_luni", "nivel_rezistenta", "data_adaugare"),
        }),
        ("Informații suplimentare (opționale)", {
            "classes": ("collapse",),
            "description": "Toate câmpurile din această secțiune pot rămâne necompletate.",
            "fields": ("culoare", "culori_disponibile", "greutate_kg", "ambalaje", "servicii"),
        }),
    )

    @admin.display(description="Preț", ordering="pret")
    def pret_formatat(self, obj):
        return format_html('<strong style="color:#1e7d32;">{} lei</strong>', obj.pret)

    @admin.display(description="Categorie", ordering="categorie__nume")
    def categorie_colorata(self, obj):
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:10px;font-style:italic;">{}</span>',
            obj.categorie.culoare, obj.categorie.nume)

    @admin.display(description="Brand (țară)", ordering="brand__nume")
    def brand_tara(self, obj):
        if obj.brand is None:
            return "-"
        return f"{obj.brand.nume} ({obj.brand.tara_origine or 'țară necunoscută'})"

    @admin.display(description="Stoc", ordering="stoc")
    def stoc_afisat(self, obj):
        if obj.stoc < settings.STOC_MIN:
            return format_html('<b style="color:#c0392b;">{} (limitat)</b>', obj.stoc)
        return obj.stoc

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("categorie", "brand")


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nume", "slug", "culoare_afisata", "sigla_afisata", "ordine_afisare", "nr_produse")
    search_fields = ("nume", "descriere")
    search_help_text = "Caută categoriile după nume sau descriere."
    prepopulated_fields = {"slug": ("nume",)}

    @admin.display(description="Culoare")
    def culoare_afisata(self, obj):
        return format_html(
            '<span style="display:inline-block;width:14px;height:14px;background:{};border-radius:3px;'
            'vertical-align:middle;"></span> <code>{}</code>', obj.culoare, obj.culoare)

    @admin.display(description="Iconiță")
    def sigla_afisata(self, obj):
        return format_html('<code>{}</code>', obj.sigla)

    @admin.display(description="Nr. produse")
    def nr_produse(self, obj):
        return obj.produse.count()


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("nume", "tara_origine", "an_infiintare", "site")
    list_filter = ("tara_origine",)
    search_fields = ("nume", "tara_origine")
    search_help_text = "Caută brandurile după nume sau după țara de origine."


@admin.register(Ambalaj)
class AmbalajAdmin(admin.ModelAdmin):
    list_display = ("nume", "culoare", "nivel_rezistenta")
    search_fields = ("nume", "descriere")
    search_help_text = "Caută ambalajele după nume sau descriere."


@admin.register(ServiciuAditional)
class ServiciuAditionalAdmin(admin.ModelAdmin):
    list_display = ("nume", "pret", "durata_ore")
    search_fields = ("nume", "pret")
    search_help_text = "Caută serviciile după nume sau după preț (valoare exactă, de exemplu 50.00)."


@admin.register(SediuCompanie)
class SediuCompanieAdmin(admin.ModelAdmin):
    list_display = ("oras", "adresa", "telefon", "email", "este_principal")
    list_filter = ("este_principal",)
    search_fields = ("oras", "adresa")
    search_help_text = "Caută sediile după oraș sau adresă."


@admin.register(ZonaDepozitare)
class ZonaDepozitareAdmin(admin.ModelAdmin):
    list_display = ("cod_zona", "sediu_oras", "sediu_adresa", "tip_temperatura", "capacitate_m3")
    list_filter = ("tip_temperatura", "sediu")
    search_fields = ("cod_zona", "sediu__oras")
    search_help_text = "Caută zonele după cod sau după orașul sediului."

    @admin.display(description="Oraș sediu", ordering="sediu__oras")
    def sediu_oras(self, obj):
        return obj.sediu.oras

    @admin.display(description="Adresă sediu")
    def sediu_adresa(self, obj):
        return obj.sediu.adresa


@admin.register(Depozitare)
class DepozitareAdmin(admin.ModelAdmin):
    list_display = ("produs", "zona", "cantitate")
    search_fields = ("produs__nume", "zona__cod_zona")
    search_help_text = "Caută după numele produsului sau codul zonei de depozitare."
    autocomplete_fields = ("produs",)


class ProfilInline(admin.StackedInline):
    model = Profil
    can_delete = False
    extra = 0


@admin.register(Utilizator)
class UtilizatorAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "telefon", "oras", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name", "telefon")
    fieldsets = UserAdmin.fieldsets + (
        ("Date de contact", {"fields": ("telefon", "data_nasterii", "tara", "oras", "strada")}),
    )
    inlines = [ProfilInline]


@admin.register(Departament)
class DepartamentAdmin(admin.ModelAdmin):
    list_display = ("nume", "sef")
    search_fields = ("nume",)


@admin.register(Angajat)
class AngajatAdmin(admin.ModelAdmin):
    list_display = ("utilizator", "functie", "departament", "data_angajare")
    list_filter = ("departament",)
    search_fields = ("utilizator__username", "functie")


class ProdusComandaInline(admin.TabularInline):
    model = ProdusComanda
    extra = 1


@admin.register(Comanda)
class ComandaAdmin(admin.ModelAdmin):
    list_display = ("id", "utilizator", "data_plasare", "status", "prin_curier")
    list_filter = ("status", "prin_curier")
    search_fields = ("utilizator__username", "adresa_livrare")
    inlines = [ProdusComandaInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("utilizator", "rating", "data")
    list_filter = ("rating",)


@admin.register(IntrebareProdus)
class IntrebareProdusAdmin(admin.ModelAdmin):
    list_display = ("__str__", "utilizator", "data")
    search_fields = ("text",)


@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    list_display = ("cod", "utilizator", "procent_reducere", "data_expirare", "folosit")
    list_filter = ("folosit",)
