import pandas as pd
from pymongo import MongoClient
import re

ARQUIVO_ORIGINAL = "pokemons.json"
MONGO_CONEXAO = "mongodb://localhost:27017/"
BANCO = "pokedex"
COLECAO = "pokemons"

def processar_pokemons():
    df = pd.read_json(ARQUIVO_ORIGINAL)

    df["id_pokemon"] = df["numero"].apply(lambda x: str(x).strip().zfill(3) if pd.notna(x) else None)

    def altura_para_cm(altura):
        if pd.isna(altura):
            return 0.0
        altura = str(altura).lower()
        if "m" in altura:
            return float(altura.replace("m","").strip()) * 100
        elif "cm" in altura:
            return float(altura.replace("cm","").strip())
        return 0.0

    df["altura_cm"] = df["tamanho"].apply(altura_para_cm)

    def peso_para_kg(peso):
        if pd.isna(peso):
            return 0.0
        match = re.search(r"[\d\.]+", str(peso))
        return float(match.group()) if match else 0.0

    df["peso_kg"] = df["peso"].apply(peso_para_kg)

    df["categorias"] = df["tipos"].apply(lambda x: [t.strip().lower() for t in x] if isinstance(x, list) else [])

    df["evolucoes_futuras"] = df["proximas_evolucoes"].apply(lambda x: x if isinstance(x, list) else [])

    def ajustar_efetividade(ef):
        if not isinstance(ef, dict):
            return {}
        novo = {}
        for k, v in ef.items():
            if isinstance(v, str):
                v = v.strip().replace("\u00bd", "0.5").replace("\u00bc", "0.25")
                try:
                    v = float(v)
                except:
                    v = 1.0
            novo[k.lower()] = v
        return novo

    df["relacao_forca"] = df["efetividade"].apply(ajustar_efetividade)
    
    df_final = df[[
        "id_pokemon", "url", "nome", "altura_cm", "peso_kg",
        "categorias", "evolucoes_futuras", "efetividade"
    ]]

    df_final.to_json("pokemons_limpo.json", orient="records", force_ascii=False, indent=2)
    print(f"Total de Pokémons processados: {len(df_final)}")
    return df_final.to_dict(orient="records")


def enviar_para_mongo(lista_pokemons):
    cliente = MongoClient(MONGO_CONEXAO)
    banco_dados = cliente[BANCO]
    colecao = banco_dados[COLECAO]
    colecao.drop()
    colecao.insert_many(lista_pokemons)
    print(f"Pokémons salvos no MongoDB: {colecao.count_documents({})}")


if __name__ == "__main__":
    pokemons_processados = processar_pokemons()
    enviar_para_mongo(pokemons_processados)
