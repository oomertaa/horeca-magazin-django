from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def url_cu(context, adauga_tag=None, sterge_tag=None, pagina=None, sort=None, coloana=None):
    # querystring-ul paginii curente, cu modificarile cerute
    q = context["request"].GET.copy()
    if adauga_tag is not None:
        taguri = q.getlist("tag")
        if adauga_tag not in taguri:
            taguri.append(adauga_tag)
        q.setlist("tag", taguri)
        q.pop("pagina", None)
    if sterge_tag is not None:
        q.setlist("tag", [t for t in q.getlist("tag") if t != sterge_tag])
        q.pop("pagina", None)
    if sort is not None:
        q["sort"] = sort
        q["coloana"] = coloana or "pret"
        q.pop("pagina", None)
    if pagina is not None:
        q["pagina"] = str(pagina)
    return "?" + q.urlencode()
