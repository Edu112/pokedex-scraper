import scrapy
from scrapy.crawler import CrawlerProcess
import re

class PokemonSpider(scrapy.Spider):
    name = "pokemon_spider"
    allowed_domains = ["pokemondb.net"]
    start_urls = ["https://pokemondb.net/pokedex/all"]

    def parse(self, response):
        for linha in response.css("table#pokedex tbody tr"):
            link_pokemon = linha.css("td.cell-name a.ent-name::attr(href)").get()
            if link_pokemon:
                yield response.follow(link_pokemon, self.parse_detalhes_pokemon)

    def parse_detalhes_pokemon(self, response):
        nome_pokemon = response.css("h1::text").get().strip()
        url_pokemon = response.url

        # Número do Pokémon
        numero_pokemon = response.xpath(".//tr[th[contains(normalize-space(),'National')]]/td//strong/text()").get()
        if numero_pokemon:
            numero_pokemon = numero_pokemon.strip().replace("#","").zfill(3)

        # Altura
        altura_raw = response.xpath("//th[contains(text(),'Height')]/following-sibling::td/text()").get()
        altura_cm = self.converter_altura_para_cm(altura_raw)

        # Peso
        peso_raw = response.xpath("//th[contains(text(),'Weight')]/following-sibling::td/text()").get()
        peso_kg = self.converter_peso_para_kg(peso_raw)

        # Tipos
        tipos = response.xpath("//th[contains(text(),'Type')]/following-sibling::td/a/text()").getall()

        # Efetividade
        tabela_efetividade = self.extrair_efetividade(response)

        # Evoluções futuras
        evolucoes_futuras = []
        evolucoes_cards = response.css("div.infocard-list-evo > *")
        sequencia = []
        for i in range(0, len(evolucoes_cards), 2):
            card = evolucoes_cards[i]
            arrow = evolucoes_cards[i+1] if i+1 < len(evolucoes_cards) else None
            nome_evo = card.css("a.ent-name::text").get()
            url_evo = card.css("a.ent-name::attr(href)").get()
            numero_evo = card.css("small::text").get()
            level_item = arrow.css("small::text").get() if arrow else None
            sequencia.append({
                "nome": nome_evo,
                "url": response.urljoin(url_evo) if url_evo else None,
                "numero": numero_evo,
                "level_item": level_item
            })

        idx_atual = next((i for i, s in enumerate(sequencia) if s["nome"] and s["nome"].lower() == nome_pokemon.lower()), None)
        if idx_atual is not None:
            for s in sequencia[idx_atual+1:]:
                evolucoes_futuras.append({
                    "numero": s["numero"],
                    "level": s["level_item"],
                    "item": None,
                    "nome": s["nome"],
                    "url": s["url"]
                })

        yield {
            "numero": numero_pokemon,
            "url": url_pokemon,
            "nome": nome_pokemon,
            "evolucoes_futuras": evolucoes_futuras,
            "altura_cm": altura_cm,
            "peso_kg": peso_kg,
            "tipos": tipos,
            "efetividade": tabela_efetividade
        }

    def converter_altura_para_cm(self, altura):
        if not altura:
            return 0
        altura = altura.strip().lower()
        m = re.match(r"([\d\.]+)\s*m", altura)
        if m:
            return float(m.group(1)) * 100
        cm = re.match(r"([\d\.]+)\s*cm", altura)
        if cm:
            return float(cm.group(1))
        return 0

    def converter_peso_para_kg(self, peso):
        if not peso:
            return 0
        match = re.search(r"[\d\.]+", peso)
        return float(match.group()) if match else 0

    def extrair_efetividade(self, response):
        tabela = response.xpath("//table[contains(@class,'type-table-pokedex')]")
        if not tabela:
            return {}

        headers = tabela.xpath(".//thead//th[not(contains(@class,'cell-total'))]")
        if not headers:
            headers = tabela.xpath(".//tr[1]/th[not(contains(@class,'cell-total'))]")

        tipos = []
        for th in headers:
            tipo = th.xpath("normalize-space(a/text())").get() or th.xpath("normalize-space(a/@title)").get() or th.xpath("normalize-space(img/@alt)").get()
            if tipo:
                tipo = tipo.replace(" type","").strip()
                tipos.append(tipo)

        cells = tabela.xpath(".//tbody/tr[1]/td") or tabela.xpath(".//tr[position()=2]/td")
        efetividade = {}
        for i, tipo in enumerate(tipos):
            if i >= len(cells):
                break
            valor = (cells[i].xpath("normalize-space(text())").get() or "").strip()
            efetividade[tipo] = valor if valor else "1"

        return efetividade

if __name__ == "__main__":
    process = CrawlerProcess(settings={
        "FEEDS": {"pokemons.json": {"format": "json"}},
        "USER_AGENT": "Mozilla/5.0"
    })
    process.crawl(PokemonSpider)
    process.start()
