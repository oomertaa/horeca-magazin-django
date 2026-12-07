from django.db import migrations

CATEGORII = [
    # (slug, nume, culoare, sigla FontAwesome, ordine, descriere)
    ("echipamente-gatire", "Echipamente de gătire", "#c0392b", "fa-solid fa-fire-burner", 1,
     "Cuptoare, plite, friteuze și grătare profesionale pentru bucătăriile de restaurant."),
    ("vase-ustensile", "Vase și ustensile", "#d35400", "fa-solid fa-kitchen-set", 2,
     "Oale, tigăi, cratițe și ustensile rezistente la utilizare intensivă."),
    ("vesela", "Veselă și tacâmuri", "#8e44ad", "fa-solid fa-utensils", 3,
     "Farfurii, pahare și tacâmuri pentru servirea în restaurante și hoteluri."),
    ("refrigerare", "Refrigerare", "#2980b9", "fa-solid fa-snowflake", 4,
     "Frigidere, congelatoare și vitrine frigorifice profesionale."),
    ("mobilier", "Mobilier HoReCa", "#7f5539", "fa-solid fa-chair", 5,
     "Mese, scaune și mobilier de lucru din inox pentru bucătării și săli de servire."),
    ("textile", "Textile hoteliere", "#16a085", "fa-solid fa-bed", 6,
     "Lenjerii, prosoape și fețe de masă pentru hoteluri și pensiuni."),
    ("spalatorie", "Spălătorie și călcat", "#2c3e50", "fa-solid fa-shirt", 7,
     "Echipamente pentru spălarea și călcatul textilelor."),
    ("curatenie", "Curățenie și igienă", "#27ae60", "fa-solid fa-broom", 8,
     "Lavete, detergenți și accesorii de curățenie profesională."),
    # fara produse, pentru testarea meniului
    ("test-fara-produse", "Categorie test", "#7f8c8d", "fa-solid fa-flask", 99,
     "Categorie fără produse, folosită doar ca să verificăm că nu apare în meniu."),
]

# produs -> (slug categorie, material, stoc, taguri)
PRODUSE_VECHI = {
    "Masa-de-calcat": ("spalatorie", "inox", 12, ["calcat", "hotel"]),
    "Prosoape Albe": ("textile", "textil", 150, ["hotel", "bumbac", "alb"]),
    "Masa Bucatarie": ("mobilier", "aluminiu", 3, ["bucatarie", "profesional"]),
    "Fier de calcat": ("spalatorie", "altul", 4, ["calcat", "hotel", "electric"]),
    "Lenjerie alba": ("textile", "textil", 60, ["hotel", "bumbac", "alb"]),
    "Lavete curatenie": ("curatenie", "textil", 300, ["curatenie", "set"]),
    "Oala": ("vase-ustensile", "aluminiu", 25, ["bucatarie", "gatit"]),
    "Tigaie": ("vase-ustensile", "fonta", 2, ["bucatarie", "gatit", "profesional"]),
}


def creeaza(apps, schema_editor):
    Categorie = apps.get_model("horecaapp", "Categorie")
    Produs = apps.get_model("horecaapp", "Produs")
    dupa_slug = {}
    for slug, nume, culoare, sigla, ordine, descriere in CATEGORII:
        dupa_slug[slug], _ = Categorie.objects.get_or_create(
            slug=slug,
            defaults=dict(nume=nume, culoare=culoare, sigla=sigla,
                          ordine_afisare=ordine, descriere=descriere),
        )
    for produs in Produs.objects.all():
        slug, material, stoc, taguri = PRODUSE_VECHI.get(
            produs.nume, ("vase-ustensile", "altul", 10, []))
        produs.categorie = dupa_slug[slug]
        produs.material = material
        produs.stoc = stoc
        produs.taguri = taguri
        produs.save()


class Migration(migrations.Migration):
    dependencies = [("horecaapp", "0003_lab3_modele")]
    operations = [migrations.RunPython(creeaza, migrations.RunPython.noop)]
