from django.contrib import admin

from .models import (Ambalaj, Brand, Categorie, Depozitare, Produs,
                     SediuCompanie, ServiciuAditional, ZonaDepozitare)

admin.site.register(Categorie)
admin.site.register(Brand)
admin.site.register(Ambalaj)
admin.site.register(ServiciuAditional)
admin.site.register(SediuCompanie)
admin.site.register(ZonaDepozitare)
admin.site.register(Produs)
admin.site.register(Depozitare)
