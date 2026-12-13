#!/usr/bin/env python3
"""Gera uma página de partilha por promoção (p/<slug>/index.html), o sitemap.xml e o robots.txt.

Cada página tem a imagem, o título e o preço da promoção para a pré-visualização no
WhatsApp e no Facebook, e leva o visitante para https://rotadasviagens.com/#promo-<slug>.
Correr na raiz do repositório depois de mudar promos.json:  python3 tools/paginas.py
"""
import datetime, html, json, os, re, shutil, unicodedata
from PIL import Image

SITE = 'https://rotadasviagens.com'
AVISO = 'Valores de caráter informativo, sujeitos a confirmação no ato da reserva.'

def nrm(t):
    return ''.join(c for c in unicodedata.normalize('NFD', str(t or '').lower()) if not 0x300 <= ord(c) <= 0x36f)

def slug(x):  # igual ao slug() do index.html
    return x.get('id') or re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', nrm(x['titulo'])))

def eur(n):
    return re.sub(r'\B(?=(\d{3})+(?!\d))', '.', str(n)) + '€'

def ref(x):
    return x.get('ref') or 'RV-' + slug(x)[:3].upper() + '-' + str(x.get('termina') or '')[5:].replace('-', '')

def e(t):
    return html.escape(str(t), quote=True)

def pagina(x):
    s, preco = slug(x), x.get('preco_desde')
    titulo = x['titulo'] + (f' · desde {eur(preco)}' if preco else '')
    desc = ' '.join(filter(None, [x.get('resumo', ''), f'Ref.: {ref(x)}.', AVISO]))
    img = x.get('foto') or x['imagem']
    w, h = Image.open(img).size
    destino = f'{SITE}/#promo-{s}'
    ld = {'@context': 'https://schema.org', '@type': 'TouristTrip', 'name': x['titulo'],
          'description': x.get('resumo', ''), 'image': f'{SITE}/{img}', 'url': f'{SITE}/p/{s}/',
          'provider': {'@type': 'TravelAgency', 'name': 'Rota das Viagens', 'url': SITE + '/'}}
    if x.get('tipos'):
        ld['touristType'] = x['tipos']
    if x.get('paises'):
        ld['itinerary'] = [{'@type': 'Country', 'name': p} for p in x['paises']]
    if preco:
        ld['offers'] = {'@type': 'Offer', 'price': str(preco), 'priceCurrency': 'EUR', 'url': destino,
                        'availability': 'https://schema.org/LimitedAvailability'}
        if x.get('termina'):
            ld['offers']['validThrough'] = x['termina']
    return f'''<!DOCTYPE html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)} · Rota das Viagens</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}/p/{s}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Rota das Viagens">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}/p/{s}/">
<meta property="og:image" content="{SITE}/{e(img)}">
<meta property="og:image:width" content="{w}"><meta property="og:image:height" content="{h}">
<meta property="og:image:alt" content="{e(x.get('alt') or x['titulo'])}">
<meta property="og:locale" content="pt_PT">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script>location.replace({json.dumps(destino)})</script>
<style>body{{font-family:system-ui,sans-serif;background:#231107;color:#f3e2bf;text-align:center;padding:40px 16px}}a{{color:#e3c48a}}img{{max-width:min(100%,420px);height:auto;border-radius:6px}}</style>
</head>
<body>
<p><img src="/{e(img)}" width="{w}" height="{h}" alt="{e(x.get('alt') or x['titulo'])}"></p>
<h1>{e(titulo)}</h1>
<p>{e(x.get('resumo', ''))}</p>
<p><a href="{e(destino)}">Ver a promoção completa no site da Rota das Viagens ›</a></p>
<p><small>Ref.: {e(ref(x))} · {AVISO}</small></p>
</body>
</html>
'''

def main():
    promos = json.load(open('promos.json'))
    hoje = datetime.date.today().isoformat()
    ativas = [x for x in promos if not x.get('termina') or x['termina'] >= hoje]
    if os.path.isdir('p'):
        shutil.rmtree('p')
    for x in ativas:
        os.makedirs(f'p/{slug(x)}', exist_ok=True)
        open(f'p/{slug(x)}/index.html', 'w').write(pagina(x))
    urls = [SITE + '/'] + [f'{SITE}/p/{slug(x)}/' for x in ativas]
    open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                   + ''.join(f'  <url><loc>{u}</loc><lastmod>{hoje}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    open('robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    print(f'{len(ativas)} páginas em p/, sitemap.xml e robots.txt atualizados')

if __name__ == '__main__':
    main()
