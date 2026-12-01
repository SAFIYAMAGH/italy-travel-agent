import pandas as pd

UFFIZI = "https://www.uffizi.it/en/tickets"
MIC = "https://cultura.gov.it/evento/biglietti-cumulativi-e-nuovi-orari-di-apertura-di-tutti-i-musei-della-galleria-dellaccademia-e-musei-del-bargello"
known = {
    "Galleria degli Uffizi": (25, UFFIZI),
    "Palazzo Pitti": (16, UFFIZI),
    "Giardino di Boboli": (10, UFFIZI),
    "Galleria dell'Accademia": (20, MIC),
    "Museo del Bargello": (12, MIC),
}
f = "data/activity_prices_fm.csv"
df = pd.read_csv(f, encoding="utf-8-sig", dtype=str)
for name, (price, url) in known.items():
    m = df["name"] == name
    assert m.sum() == 1, name
    df.loc[m, ["price_eur", "url", "price_date"]] = [str(price), url, "2026-12-01"]
df.to_csv(f, index=False, encoding="utf-8")
print(df[df.price_eur.notna()][["name", "price_eur"]])
print(df.price_eur.isna().sum(), "lignes restent à remplir")
