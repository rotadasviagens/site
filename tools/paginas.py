#!/usr/bin/env python3
"""Gera uma página de partilha por promoção (p/<slug>/index.html), uma página por destino
(destinos/<id>/index.html, com o guia e as promoções desse destino), o sitemap.xml e o robots.txt.

Cada página tem a imagem, o título e o preço da promoção para a pré-visualização no
WhatsApp e no Facebook, e leva o visitante para https://rotadasviagens.com/#promo-<slug>.
Correr na raiz do repositório depois de mudar promos.json:  python3 tools/paginas.py
"""
import datetime, html, json, os, re, shutil, unicodedata
from urllib.parse import quote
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
<script>(function(){{var q=location.search,r=document.referrer,h="";try{{h=r?new URL(r).hostname:""}}catch(_){{}}if(!/utm_source=/.test(q)){{var s=/facebook|fb\\./.test(h)?"facebook":/instagram/.test(h)?"instagram":/tiktok/.test(h)?"tiktok":/whatsapp|wa\\.me/.test(h)?"whatsapp":/google/.test(h)?"google":(h&&h.indexOf("rotadasviagens")<0?h:"");if(s)q=(q?q+"&":"?")+"utm_source="+encodeURIComponent(s)+"&utm_medium=partilha"}}location.replace("/"+q+{json.dumps("#promo-"+s)})}})()</script>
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

MES = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
NIV = {3: 'Ótima', 2: 'Boa', 1: 'Menos boa'}
CSS = """:root{--sea:#231107;--gold:#c9a35f;--gold2:#e3c48a;--red:#c8611f;--ink:#2a1b12;--soft:#6b5644;--line:#e8dcc8}
*{box-sizing:border-box}body{margin:0;font-family:Figtree,system-ui,sans-serif;color:var(--ink);background:#fbf7f0;line-height:1.6}
a{color:var(--red)}header,footer{background:var(--sea);color:#f3e2bf;padding:14px max(5vw,16px)}
header{display:flex;align-items:center;justify-content:space-between;gap:12px;position:sticky;top:0;z-index:2}
header img{height:46px;width:auto}header nav a{color:var(--gold2);font-weight:700;text-decoration:none;margin-left:14px}
main{max-width:1080px;margin:0 auto;padding:36px max(5vw,16px) 56px}
h1,h2{font-family:"Cormorant Garamond",Georgia,serif;font-weight:600;line-height:1.1}h1{font-size:clamp(40px,6vw,64px);margin:0}
h2{font-size:clamp(30px,4vw,42px);margin:44px 0 6px}h2::after{content:"";display:block;width:56px;height:2px;background:var(--gold);margin-top:12px}
h3{margin:0 0 4px}.pais{color:var(--soft);margin:4px 0 0}.lead{color:var(--soft);max-width:62ch}
.meses{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:4px;margin:14px 0}.meses div{text-align:center;font-size:13px;font-weight:700;padding:8px 0;border-radius:4px}
.meses span{display:block;font-weight:400;font-size:11px}.n3{background:#2f7d4a;color:#fff}.n2{background:#e3c48a}.n1{background:#eee3d2;color:#6b5644}
@media(max-width:640px){.meses{grid-template-columns:repeat(6,minmax(0,1fr))}}
.info{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:4px 32px}.info h3{margin-top:18px;font-size:17px}.info p,.info ul{margin:4px 0}
.sos{display:grid;gap:10px;background:#fff;border:1px solid var(--line);border-radius:6px;padding:18px 20px;margin-top:24px}.sos b{display:block}
.promos{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:20px;margin-top:20px}
.promos a{display:block;background:#fff;border:1px solid var(--line);border-radius:6px;overflow:hidden;color:var(--ink);text-decoration:none}
.promos img{width:100%;height:auto;display:block}.promos div{padding:12px 16px 16px}.promos b{display:block;font-size:18px}.promos .pr{color:var(--red);font-weight:800;font-size:22px}
.btn{display:inline-block;background:var(--red);color:#fff;font-weight:700;text-decoration:none;padding:12px 22px;border-radius:3px;margin:6px 8px 0 0}.btn.l{background:none;color:var(--ink);border:2px solid var(--gold)}
.aviso,.fontes{color:var(--soft);font-size:14px}footer{font-size:14px;color:#dccdbb}footer a{color:#fff}"""

def pagina_destino(g, promos):
    li = lambda a: '<ul>' + ''.join(f'<li>{e(v)}</li>' for v in a) + '</ul>'
    c = g.get('contactos') or {}
    nome = re.sub(r' \(.*\)', '', g['nome'])
    cards = ''.join(f'<a href="/#promo-{e(slug(x))}"><img src="/{e(x["imagem"].replace(".jpg", ".webp"))}" alt="{e(x.get("alt") or x["titulo"])}" width="{x.get("img_w") or 720}" height="{x.get("img_h") or 900}" loading="lazy"><div><b>{e(x["titulo"])}</b>'
                    + (f'<span class="pr">desde {eur(x["preco_desde"])}*</span>' if x.get('preco_desde') else '') + f'<p>{e(x.get("resumo", ""))}</p></div></a>' for x in promos)
    bloco = (f'<h2>Promoções para {e(nome)}</h2><div class="promos">{cards}</div><p class="aviso">* {AVISO}</p>' if promos else
             f'<h2>Promoções para {e(nome)}</h2><p class="lead">De momento não temos promoções publicadas para {e(nome)}, mas preparamos uma proposta à medida.</p>')
    desc = f'Guia de viagem de {nome} ({g["pais"]}): melhor altura para ir, clima, documentos, saúde e promoções da Rota das Viagens, agência em Alenquer.'
    wa = 'https://wa.me/351960173287?text=' + quote(f'Olá! Gostava de um orçamento para {nome}.')
    ld = {'@context': 'https://schema.org', '@type': 'TouristDestination', 'name': nome, 'description': g.get('melhor', ''),
          'url': f'{SITE}/destinos/{g["id"]}/', 'containedInPlace': {'@type': 'Country', 'name': g['pais']}}
    img = f'{SITE}/{promos[0]["imagem"]}' if promos else f'{SITE}/img/capa.jpg'
    return f"""<!DOCTYPE html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(nome)}: guia de viagem e promoções · Rota das Viagens</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}/destinos/{g['id']}/">
<meta property="og:type" content="website"><meta property="og:site_name" content="Rota das Viagens">
<meta property="og:title" content="{e(nome)}: guia de viagem e promoções"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}/destinos/{g['id']}/"><meta property="og:image" content="{img}"><meta property="og:locale" content="pt_PT">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600&family=Figtree:wght@400;700;800&display=swap" rel="stylesheet">
<script defer src="https://cloud.umami.is/script.js" data-website-id="11efb0ab-7555-4f52-a768-18d563a2aefb" data-domains="rotadasviagens.com"></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body>
<header><a href="/"><img src="/img/logo-h.webp" width="560" height="196" alt="Rota das Viagens"></a><nav><a href="/#promocoes">Promoções</a><a href="/#contactos">Contactos</a></nav></header>
<main>
<p><a href="/#guias">‹ Todos os guias</a></p>
<h1>{e(nome)}</h1>{'' if g['pais'] == nome else f'<p class="pais">{e(g["pais"])}</p>'}
<p><a class="btn" href="/#contactos">Pedir orçamento</a><a class="btn l" href="{e(wa)}">WhatsApp</a></p>
{bloco}
<h2>Melhor altura para ir</h2>
<div class="meses">{''.join(f'<div class="n{n}">{MES[i]}<span>{NIV[n]}</span></div>' for i, n in enumerate(g['meses']))}</div>
<p>{e(g['melhor'])}</p>
<h2>Guia de viagem</h2>
<div class="info">
<div><h3>Clima</h3><p>{e(g['clima'])}</p></div>
<div><h3>Documentos</h3><p>{e(g['documentos'])}</p></div>
<div><h3>Saúde</h3><p>{e(g['saude'])}</p></div>
<div><h3>Moeda e câmbio</h3><p>{e(g['moeda'])}</p></div>
<div><h3>Eletricidade</h3><p>{e(g['eletricidade'])}</p></div>
<div><h3>O que visitar</h3>{li(g['visitar'])}</div>
<div><h3>O que comer</h3>{li(g['comer'])}</div>
</div>
<div class="sos">
<div><b>Emergência</b>{e(c.get('emergencia', ''))}</div>
<div><b>Apoio consular</b>{e(c.get('embaixada', ''))}. Em emergência, o Gabinete de Emergência Consular responde em gec@mne.pt.</div>
<div><b>Hospitais e farmácias</b>{e(c.get('hospital', ''))}</div>
</div>
<p class="aviso">Informação indicativa. Regras de entrada e saúde podem mudar: confirme sempre antes de viajar.</p>
<p class="fontes">Fontes: {' · '.join(f'<a href="{e(f[1])}">{e(f[0])}</a>' for f in g.get('fontes', []))}</p>
</main>
<footer>Rota das Viagens · RNAVT 2824 · Praceta d'El Rey, n.º 1, Loja Q, 2580-530 Alenquer · <a href="tel:+351960173287">96 017 32 87</a> · <a href="mailto:geral@rotadasviagens.com">geral@rotadasviagens.com</a></footer>
</body>
</html>
"""

def main():
    promos = json.load(open('promos.json'))
    hoje = datetime.date.today().isoformat()
    ativas = [x for x in promos if not x.get('termina') or x['termina'] >= hoje]
    if os.path.isdir('p'):
        shutil.rmtree('p')
    for x in ativas:
        os.makedirs(f'p/{slug(x)}', exist_ok=True)
        open(f'p/{slug(x)}/index.html', 'w').write(pagina(x))
    guias = json.load(open('guias.json'))
    if os.path.isdir('destinos'):
        shutil.rmtree('destinos')
    for g in guias:
        os.makedirs(f'destinos/{g["id"]}', exist_ok=True)
        open(f'destinos/{g["id"]}/index.html', 'w').write(pagina_destino(g, [x for x in ativas if g['id'] in (x.get('guias') or [])]))
    urls = [SITE + '/'] + [f'{SITE}/destinos/{g["id"]}/' for g in guias] + [f'{SITE}/p/{slug(x)}/' for x in ativas]
    open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                   + ''.join(f'  <url><loc>{u}</loc><lastmod>{hoje}</lastmod></url>\n' for u in urls) + '</urlset>\n')
    open('robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    print(f'{len(ativas)} páginas em p/, {len(guias)} em destinos/, sitemap.xml e robots.txt atualizados')

if __name__ == '__main__':
    main()
