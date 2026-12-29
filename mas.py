"""MAS. Una lectura de la ficha por referencia, sin imágenes, usuario ni CP."""
from decimal import Decimal
import html
import json
import re
import subprocess
import time

BASE = 'https://www.supermercadosmas.com/'
# Identificador local -> SKU, cantidad, unidad, ruta y título de la ficha revisada.
PRODUCTS = {
    'leche-entera': ('114983', 1000, 'ml', 'lacteos-sustitutivos/leche-entera-asturiana-botella-1l/', 'Leche entera ASTURIANA botella 1l'),
    'leche-semi': ('114985', 1000, 'ml', 'lacteos-sustitutivos/leche-semidesnatada-asturiana-botella-1l/', 'Leche semidesnatada ASTURIANA botella 1l'),
    'leche-desnatada': ('114984', 1000, 'ml', 'lacteos-sustitutivos/leche-desnatada-asturiana-botella-1l/', 'Leche desnatada ASTURIANA botella 1l'),
    'arroz-redondo': ('103063', 1000, 'g', 'alimentacion/arroz-redondo-sos-1k/', 'Arroz redondo SOS 1k'),
    'cafe-nescafe': ('063043', 200, 'g', 'alimentacion/cafe-soluble-natural-nescafe-classic-200-gr/', 'Café soluble natural nescafé classic 200 gr'),
    'cafe-descafeinado': ('063039', 200, 'g', 'alimentacion/cafe-soluble-descafeinado-nescafe-classic-200-gr/', 'Café soluble descafeinado nescafé classic 200 gr'),
    'caldo-pollo': ('071468', 1000, 'ml', 'alimentacion/caldo-casero-de-pollo-100-gallina-blanca-1l/', 'Caldo casero de pollo 100% GALLINA BLANCA 1l'),
    'fabada-litoral': ('011552', 420, 'g', 'alimentacion/fabada-asturiana-litoral-plato-preparado-420gr/', 'Fabada asturiana LITORAL plato preparado 420gr'),
    'oreo-mini': ('094155', 160, 'g', 'alimentacion/galleta-mini-oreo-160g/', 'Galleta mini OREO 160g'),
    'nutella': ('062102', 350, 'g', 'alimentacion/crema-cacao-nutella-350g/', 'Crema cacao NUTELLA 350g'),
    'puleva-omega': ('114304', 1000, 'ml', 'lacteos-sustitutivos/bebida-lactea-omega3-puleva-brik-1l/', 'Bebida lactea omega3 PULEVA brik 1l'),
    'puleva-nueces': ('114459', 1000, 'ml', 'lacteos-sustitutivos/bebida-lactea-omega3-nueces-puleva-bk-1l/', 'Bebida lactea omega3 nueces PULEVA bk 1l'),
    'mantequilla': ('112046', 250, 'g', 'lacteos-sustitutivos/mantequilla-asturiana-barqueta-250g/', 'Mantequilla ASTURIANA barqueta 250g'),
    'queso-untar': ('111025', 200, 'g', 'charcuteria-quesos/queso-untar-philadelphia-natural-200g/', 'Queso untar PHILADELPHIA natural 200g'),
    'queso-untar-light': ('111027', 200, 'g', 'charcuteria-quesos/queso-untar-philadelphia-light-200g/', 'Queso untar PHILADELPHIA light 200g'),
    'caldo-verduras': ('071642', 1000, 'ml', 'alimentacion/caldo-casero-verduras-100-gallina-blanca-1l/', 'Caldo casero verduras 100% GALLINA BLANCA 1l'),
    'sopa-pollo': ('071050', 71, 'g', 'alimentacion/sopa-pollo-con-fideos-gallina-blanca-71g/', 'Sopa pollo con fideos GALLINA BLANCA 71g'),
    'concentrado-hida': ('034148', 170, 'g', 'alimentacion/tomate-doble-concentrado-hida-lata-170g/', 'Tomate doble concentrado HIDA lata 170g'),
    'azucar': ('065001', 1000, 'g', 'alimentacion/azucar-blanquilla-azucarera-1k/', 'Azucar blanquilla AZUCARERA 1k'),
    'colacao': ('062246', 383, 'g', 'alimentacion/cacao-soluble-colacao-383gr/', 'Cacao soluble COLACAO 383gr'),
    'colacao-familiar': ('062154', 760, 'g', 'alimentacion/cacao-soluble-colacao-760gr/', 'Cacao soluble COLACAO 760gr'),
    'nesquik': ('062025', 390, 'g', 'alimentacion/cacao-soluble-instantaneo-nesquik-390g/', 'Cacao soluble instantáneo NESQUIK 390g'),
    'pan-bimbo': ('123027', 700, 'g', 'panaderia-bolleria-pasteleria/pan-molde-sandwich-familiar-bimbo-700g/', 'Pan molde sandwich familiar BIMBO 700g'),
    'pan-sin-corteza': ('123008', 450, 'g', 'panaderia-bolleria-pasteleria/pan-molde-sin-corteza-bimbo-450g/', 'Pan molde sin corteza BIMBO 450g'),
    'agua-bezoya': ('261728', 1500, 'ml', 'bebidas/agua-mineral-bezoya-pet-1-5l/', 'Agua mineral BEZOYA pet 1,5l'),
    'agua-aquarel': ('261009', 1500, 'ml', 'bebidas/agua-mineral-nestle-aquarel-botella-pet-1-5l/', 'Agua mineral nestlé AQUAREL botella pet 1,5l'),
    'agua-solan': ('261049', 1500, 'ml', 'bebidas/agua-mineral-solan-de-cabras-pet-1-5l/', 'Agua mineral SOLAN DE CABRAS pet 1,5l'),
    'agua-vichy': ('261024', 1000, 'ml', 'bebidas/agua-cgas-vichy-catalan-crital-1l/', 'Agua c/gas VICHY CATALAN crital 1l'),
    'coca-cola': ('262050', 2000, 'ml', 'bebidas/coca-cola-sabor-original-2l-botella/', 'Coca-cola sabor original 2l botella'),
    'coca-cola-zero': ('262646', 2000, 'ml', 'bebidas/coca-cola-zero-azucar-2l-botella/', 'Coca-cola zero azúcar 2l botella'),
    'sprite': ('263173', 2000, 'ml', 'bebidas/sprite-lima-limon-2l-botella/', 'SPRITE lima-limón 2l botella'),
    'fanta-naranja': ('262059', 2000, 'ml', 'bebidas/fanta-naranja-2l-botella/', 'FANTA naranja 2l botella'),
    'aquarius-naranja': ('262809', 1500, 'ml', 'bebidas/aquarius-naranja-1-5l-botella/', 'AQUARIUS naranja 1.5l botella'),
    'tonica': ('262242', 1000, 'ml', 'bebidas/tonica-schweppes-pet-1l/', 'Tonica SCHWEPPES pet 1l'),
    'uvas-rojas': ('349762', 500, 'g', 'frutas/uva-roja-sin-pepita-bdja-500-gr/', 'Uva roja sin pepita bdja 500 gr'),
    'arandanos': ('349380', 225, 'g', 'frutas/arandanos-cristina-blue-dulce-vasito-225-gr/', 'Arandanos cristina blue dulce vasito 225 gr'),
    'tomate-cherry': ('349608', 500, 'g', 'verduras-hortalizas/tomate-cherry-bandeja-500gr/', 'Tomate cherry bandeja 500gr'),
    'sardinas-albo': ('056001', 85, 'g', 'alimentacion/sardina-aceite-de-oliva-albo-rr125-85g-ne/', 'Sardina aceite de oliva ALBO rr125 85g ne'),
    'merluza-corazones': ('159003', 500, 'g', 'congelados-helados/corazones-merluza-pescanova-500g/', 'Corazones merluza PESCANOVA 500g'),
    'empanadillas': ('154035', 312, 'g', 'congelados-helados/empanadillas-atun-la-cocinera-312g/', 'Empanadillas atun LA COCINERA 312g'),
    'semi-sin-lactosa': ('114614', 1000, 'ml', 'lacteos-sustitutivos/leche-sin-lactosa-semidesnatada-asturiana-brick-1l/', 'Leche sin lactosa semidesnatada ASTURIANA brick 1l'),
    'bebida-avena': ('044412', 1000, 'ml', 'lacteos-sustitutivos/bebida-avena-yosoy-brick-1l/', 'Bebida avena YOSOY brick 1l'),
    'bebida-almendra': ('114770', 1000, 'ml', 'lacteos-sustitutivos/bebida-sazucar-almendra-alpro-1l/', 'Bebida s/azucar almendra ALPRO 1l'),
    'zumo-tomate': ('024435', 1000, 'ml', 'bebidas/zumo-tomate-granini-pet-1l/', 'Zumo tomate GRANINI pet 1l'),
    'garbanzos-espinacas': ('011471', 425, 'g', 'alimentacion/garbanzos-con-espinacas-litoral-425g/', 'Garbanzos con espinacas LITORAL 425g'),
    'arroz-vaporizado': ('103001', 1000, 'g', 'alimentacion/arroz-vaporizado-brillante-1k/', 'Arroz vaporizado BRILLANTE 1k'),
    'pasta-margaritas': ('072338', 450, 'g', 'alimentacion/pasta-margarita-vegetal-gallo-450g/', 'Pasta margarita vegetal GALLO 450g'),
    'fideo-gallo': ('072114', 450, 'g', 'alimentacion/pasta-fideo-n4-gallo-450g/', 'Pasta fideo n4 GALLO 450g'),
    'aove-carbonell': ('081354', 1000, 'ml', 'alimentacion/aceite-oliva-virgen-extra-carbonell-1l/', 'Aceite oliva virgen extra CARBONELL 1l'),
    'aceite-suave': ('081001', 1000, 'ml', 'alimentacion/aceite-de-oliva-suave-carbonell-1l/', 'Aceite de oliva suave CARBONELL 1l'),
    'mayonesa': ('083007', 450, 'ml', 'alimentacion/mayonesa-hellmanns-450ml/', 'Mayonesa HELLMANNS 450ml'),
    'salsa-soja': ('085664', 150, 'ml', 'alimentacion/salsa-soja-heinz-150ml/', 'Salsa soja HEINZ 150ml'),
    'pan-sin-gluten': ('044473', 300, 'g', 'panaderia-bolleria-pasteleria/pan-de-molde-clasico-sin-gluten-schar-300g/', 'Pan de molde clásico sin gluten SCHAR 300g'),
    'galletas-principe': ('093453', 300, 'g', 'alimentacion/galleta-principe-rellena-chocolate-lu-300g/', 'Galleta principe rellena chocolate LU 300g'),
    'campurrianas': ('093502', 755, 'g', 'alimentacion/galleta-campurrianas-cuetara-755g/', 'Galleta campurrianas CUETARA 755g'),
    'mermelada-fresa': ('021176', 350, 'g', 'alimentacion/mermelada-temporada-fresa-hero-tarro-350g/', 'Mermelada temporada fresa HERO tarro 350g'),
    'mermelada-melocoton': ('021177', 350, 'g', 'alimentacion/mermelada-melocoton-temporada-hero-tarro-350g/', 'Mermelada melocoton temporada HERO tarro 350g'),
    'cafe-molido': ('063083', 250, 'g', 'alimentacion/cafe-molido-natural-marcilla-250-gr/', 'Cafe molido natural MARCILLA 250 gr'),
    'chocolate-leche': ('061032', 125, 'g', 'alimentacion/chocolate-con-leche-nestle-extrafino-125g/', 'Chocolate con leche NESTLE extrafino 125g'),
    'chocolate-blanco': ('062123', 100, 'g', 'alimentacion/chocolate-blanco-tableta-nestle-milkybar-100g/', 'Chocolate blanco tableta NESTLE milkybar 100g'),
    'pan-cereales-sin-gluten': ('044459', 300, 'g', 'panaderia-bolleria-pasteleria/pan-de-molde-con-cereales-sin-gluten-schar-300g/', 'Pan de molde con cereales sin gluten SCHAR 300g'),
    'salmon-dados': ('014002', 100, 'g', 'pescados-mariscos/salmon-ahumado-skandia-en-taquitos/', 'Salmon ahumado SKANDIA en taquitos'),
    'pimiento-tricolor': ('349525', 500, 'g', 'verduras-hortalizas/pimiento-tricolor/', 'Pimiento tricolor'),
    'uvas-blancas': ('349993', 500, 'g', 'frutas/uva-blanca-sin-pepita/', 'Uva blanca sin pepita'),
}

last_fetch = 0.0


def fetch(url):
    global last_fetch
    time.sleep(max(0, last_fetch + 1.5 - time.monotonic()))
    last_fetch = time.monotonic()
    raw = subprocess.check_output([
        'curl', '-q', '--compressed', '--silent', '--show-error', '--max-time', '20',
        '--max-filesize', '4000000', '--proto', '=https',
        '--write-out', '\\n%{http_code} %{content_type}', url,
    ])
    body, meta = raw.rsplit(b'\n', 1)
    status, _, content = meta.partition(b' ')
    if status in (b'403', b'429'):
        raise PermissionError('Consulta interrumpida por el servidor de MAS')
    if status != b'200':
        raise ValueError(f'HTTP {status.decode()}')
    return body, content.partition(b';')[0].decode()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def normalize(text):
    return ' '.join(html.unescape(text).split())


def observe(item):
    sku, size, unit, path, title = PRODUCTS[item]
    url = BASE + path
    body, mime = fetch(url)
    require(mime == 'text/html', 'Falta la ficha HTML')
    page = body.decode('utf-8')
    docs = [json.loads(data, parse_float=Decimal) for data in
            re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    product, = [d for d in docs if d.get('@type') == 'Product']
    offer, = product['offers']
    label = normalize(product['name'])
    require(product['sku'] == sku and product['url'] == url and offer['url'] == url, f"SKU/ruta diferente {product['sku']}")
    require(label.casefold() == title.casefold(), f'Título diferente {label}')
    require(offer['availability'] == 'https://schema.org/InStock', 'Sin existencias')
    require(offer['seller']['name'] == 'Supermercados MAS' and offer['priceCurrency'] == 'EUR', 'Vendedor o moneda')
    price = Decimal(offer['price']) * 100
    require(0 < price <= 999999 and price == int(price), 'Precio incorrecto')
    # Contrastar el esquema Product con la etiqueta de precio visible y Open Graph.
    for marker in ('itemprop="price"', 'property="product:price:amount"'):
        match = re.search(r'<meta\s+' + marker + r'\s+content="([\d.]+)"', page)
        require(match and Decimal(match[1]) * 100 == price, 'Precio inconsistente')
    if item in ('salmon-dados', 'pimiento-tricolor', 'uvas-blancas'):
        # La ficha indica la cantidad de estos tres productos debajo del precio.
        text = re.sub(r'<(script|style).*?</(script|style)>', ' ', page, flags=re.S)
        text = normalize(re.sub(r'<[^>]+>', ' ', text))
        require(re.search(rf'SKU {sku} .{{0,80}}€ (?:Bandeja )?{size} gr? / [\d,]+ € / kg', text),
                'Cantidad de venta sin confirmar')
    return int(price)


def collect():
    prices = {}
    for item, (_, _, _, path, _) in PRODUCTS.items():
        try:
            prices[BASE + path] = observe(item)
        except (ValueError, KeyError, TypeError, ArithmeticError, subprocess.CalledProcessError):
            print("Revisar ficha MAS", item, flush=True)
        except PermissionError:
            print("MAS ha limitado las consultas. Fin de la captura.", flush=True)
            break
    return prices
