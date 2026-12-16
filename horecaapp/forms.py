import re
from decimal import Decimal, ROUND_HALF_UP

from django import forms
from django.core.exceptions import ValidationError

from .models import Produs, Categorie, Brand


def incepe_cu_majuscula(valoare):
    if valoare and not valoare[0].isupper():
        raise ValidationError(
            "Textul trebuie să înceapă cu literă mare (ați scris „%(valoare)s”).",
            code="fara_majuscula",
            params={"valoare": valoare},
        )


def caractere_permise(valoare):
    gresite = sorted(set(re.sub(r"[\w\s\-.,/()%]", "", valoare)))
    if gresite:
        raise ValidationError(
            "Sunt permise doar litere, cifre, spații și semnele - . , / ( ) %%. Caractere nepermise: %(caractere)s",
            code="caractere_nepermise",
            params={"caractere": " ".join(gresite)},
        )


PRET_MAXIM = Decimal("99999999.99")
MATERIALE_GARANTIE_SCURTA = {"plastic": 24, "textil": 12}


class ProdusForm(forms.ModelForm):
    nume = forms.CharField(
        max_length=200,
        label="Denumirea produsului",
        help_text="Începe cu literă mare; sunt permise litere, cifre, spații și - . , / ( ) %.",
        validators=[incepe_cu_majuscula, caractere_permise],
        error_messages={
            "required": "Produsul trebuie să aibă un nume.",
            "max_length": "Numele poate avea cel mult 200 de caractere (ați scris %(show_value)d).",
        },
    )
    culoare = forms.CharField(
        max_length=100,
        required=False,
        label="Culoare principală",
        validators=[incepe_cu_majuscula],
        error_messages={"max_length": "Culoarea poate avea cel mult 100 de caractere."},
    )

    # campuri care nu exista in tabel; din ele se calculeaza pretul
    pret_achizitie = forms.DecimalField(
        label="Preț de achiziție (lei)",
        max_digits=10,
        decimal_places=2,
        help_text="Prețul plătit furnizorului pentru o bucată, fără adaos.",
        error_messages={
            "required": "Introduceți prețul de achiziție.",
            "invalid": "Prețul de achiziție trebuie să fie un număr (de exemplu 149.90).",
            "max_digits": "Prețul de achiziție poate avea cel mult 10 cifre.",
            "max_decimal_places": "Prețul de achiziție poate avea cel mult 2 zecimale.",
            "max_whole_digits": "Prețul de achiziție poate avea cel mult 8 cifre înainte de virgulă.",
        },
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
    )
    adaos_procent = forms.IntegerField(
        label="Adaos comercial (%)",
        initial=30,
        help_text="Procentul adăugat peste prețul de achiziție, între 0 și 300. "
                  "Prețul de vânzare = preț achiziție × (1 + adaos / 100).",
        error_messages={
            "required": "Introduceți adaosul comercial (0 dacă nu există).",
            "invalid": "Adaosul trebuie să fie un număr întreg de procente.",
        },
        widget=forms.NumberInput(attrs={"min": "0", "max": "300"}),
    )

    class Meta:
        model = Produs
        fields = [
            "nume", "descriere", "categorie", "brand", "material", "culoare",
            "stoc", "greutate_kg", "garantie_luni", "imagine",
        ]
        labels = {
            "descriere": "Descriere pentru client",
            "stoc": "Bucăți în depozit",
            "greutate_kg": "Greutate netă (kg)",
            "garantie_luni": "Garanție (luni)",
            "imagine": "Fotografie produs",
        }
        help_texts = {
            "stoc": "Dacă stocul este 0, produsul va fi salvat ca indisponibil.",
        }
        error_messages = {
            "categorie": {
                "required": "Alegeți categoria produsului.",
                "invalid_choice": "Categoria aleasă nu există.",
            },
            "brand": {"invalid_choice": "Brandul ales nu există."},
            "material": {
                "required": "Alegeți materialul.",
                "invalid_choice": "Materialul „%(value)s” nu este în listă.",
            },
            "stoc": {
                "required": "Introduceți stocul (0 dacă nu aveți bucăți).",
                "invalid": "Stocul trebuie să fie un număr întreg.",
                "min_value": "Stocul nu poate fi negativ.",
            },
            "greutate_kg": {
                "invalid": "Greutatea trebuie să fie un număr (de exemplu 2.5).",
                "max_digits": "Greutatea poate avea cel mult 7 cifre.",
                "max_decimal_places": "Greutatea poate avea cel mult 2 zecimale.",
                "max_whole_digits": "Greutatea poate avea cel mult 5 cifre înainte de virgulă.",
            },
            "garantie_luni": {
                "required": "Introduceți garanția (0 dacă produsul nu are garanție).",
                "invalid": "Garanția trebuie să fie un număr întreg de luni.",
                "min_value": "Garanția nu poate fi negativă.",
                "max_value": "Garanția este prea mare.",
            },
            "imagine": {
                "invalid": "Fișierul trimis nu este valid.",
                "invalid_image": "Fișierul trimis nu este o imagine sau este deteriorat.",
                "missing": "Nu a fost trimis niciun fișier.",
                "empty": "Fișierul trimis este gol.",
            },
        }
        widgets = {
            "descriere": forms.Textarea(attrs={"rows": 4}),
            "stoc": forms.NumberInput(attrs={"min": "0"}),
            "greutate_kg": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "garantie_luni": forms.NumberInput(attrs={"min": "0", "max": "120"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categorie"].empty_label = "— alegeți categoria —"
        self.fields["brand"].empty_label = "— fără brand —"

    def clean_descriere(self):
        descriere = (self.cleaned_data.get("descriere") or "").strip()
        if descriere and len(descriere.split()) < 5:
            raise ValidationError(
                "Descrierea trebuie să aibă cel puțin 5 cuvinte (are %(nr)d) sau să rămână goală.",
                code="descriere_scurta",
                params={"nr": len(descriere.split())},
            )
        return descriere or None

    def clean_stoc(self):
        stoc = self.cleaned_data["stoc"]
        if stoc > 10000:
            raise ValidationError(
                "Depozitul nu poate primi mai mult de 10000 de bucăți dintr-un produs.",
                code="stoc_prea_mare",
            )
        return stoc

    def clean_greutate_kg(self):
        greutate = self.cleaned_data.get("greutate_kg")
        if greutate is not None and not (Decimal("0.01") <= greutate <= Decimal("2000")):
            raise ValidationError(
                "Greutatea trebuie să fie între 0.01 și 2000 kg.",
                code="greutate_invalida",
            )
        return greutate

    def clean_garantie_luni(self):
        garantie = self.cleaned_data["garantie_luni"]
        if garantie > 120:
            raise ValidationError(
                "Garanția nu poate depăși 120 de luni (10 ani).",
                code="garantie_prea_mare",
            )
        return garantie

    def clean_pret_achizitie(self):
        pret = self.cleaned_data["pret_achizitie"]
        if pret <= 0:
            raise ValidationError(
                "Prețul de achiziție trebuie să fie mai mare decât 0.",
                code="pret_nepozitiv",
            )
        return pret

    def clean_adaos_procent(self):
        adaos = self.cleaned_data["adaos_procent"]
        if not 0 <= adaos <= 300:
            raise ValidationError(
                "Adaosul comercial trebuie să fie între 0%% și 300%% (ați introdus %(adaos)d%%).",
                code="adaos_invalid",
                params={"adaos": adaos},
            )
        return adaos

    @staticmethod
    def calculeaza_pret(pret_achizitie, adaos_procent):
        pret = pret_achizitie * (1 + Decimal(adaos_procent) / 100)
        return pret.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def clean(self):
        date = super().clean()

        pret_achizitie = date.get("pret_achizitie")
        adaos = date.get("adaos_procent")
        if pret_achizitie is not None and adaos is not None:
            if self.calculeaza_pret(pret_achizitie, adaos) > PRET_MAXIM:
                raise ValidationError(
                    "Prețul de vânzare rezultat din prețul de achiziție și adaos depășește "
                    "limita de 99 999 999.99 lei. Micșorați unul dintre ele.",
                    code="pret_final_prea_mare",
                )

        material = date.get("material")
        garantie = date.get("garantie_luni")
        if material in MATERIALE_GARANTIE_SCURTA and garantie is not None:
            maxim = MATERIALE_GARANTIE_SCURTA[material]
            if garantie > maxim:
                self.add_error(
                    "garantie_luni",
                    ValidationError(
                        "Pentru produsele din %(material)s garanția poate fi de cel mult %(maxim)d luni.",
                        code="garantie_material",
                        params={"material": material, "maxim": maxim},
                    ),
                )
        return date
