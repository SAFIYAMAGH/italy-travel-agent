import pandas as pd

for city in ["rome", "florence", "milan"]:
    df = pd.read_csv(f"data/raw/airbnb/{city}/listings.csv.gz", low_memory=False)
    print(f"\n=== {city} : {len(df)} annonces ===")
    print(df[["id", "neighbourhood_cleansed", "room_type", "accommodates",
              "price", "review_scores_rating", "latitude", "longitude"]].head(3).to_string())
    print("prix manquants :", df["price"].isna().mean().round(3))
    print(df["price"].head(5).tolist())
    print("colonnes listings utiles présentes :",
          {c: (c in df.columns) for c in ["bedrooms", "number_of_reviews", "minimum_nights"]})

    cal = pd.read_csv(f"data/raw/airbnb/{city}/calendar.csv.gz", nrows=200000)
    print("colonnes calendar :", list(cal.columns))
    if "price" in cal.columns:
        print("calendar.price manquant :", cal["price"].isna().mean().round(3))
    else:
        print("calendar : PAS de colonne price dans ce scrape")
    print("plage de dates :", cal["date"].min(), "→", cal["date"].max())
