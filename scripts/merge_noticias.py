import pandas as pd

df_atual = pd.read_json("news_articles.json")
df_novo = pd.read_json("novas_noticias.json")

print(f"Noticias atuais: {len(df_atual)}")
print(f"Noticias coletadas: {len(df_novo)}")

df_final = pd.concat([df_atual,df_novo],ignore_index = True)


df_final["url_auxiliar"] = df_final["metadata"].apply(
    lambda metadata: metadata.get("url", "").strip(" ")
    if isinstance(metadata, dict)
    and isinstance(metadata.get("url"), str)
    else ""
)

duplicadas = (
    df_final["url_auxiliar"].ne("")
    & df_final.duplicated(
        subset=["url_auxiliar"],
        keep="first"
    )
)

df_final = df_final.loc[~duplicadas].copy()

df_final.drop(columns=["url_auxiliar"], inplace=True)

df_final.to_json(
    "news_articles_atualizado.json",
    orient="records",
    force_ascii=False,
    indent=4
)

print(f"Duplicatas removidas: {duplicadas.sum()}")
print(f"Total de notícias: {len(df_final)}")
print(f"Notícias adicionadas: {len(df_final) - len(df_atual)}")