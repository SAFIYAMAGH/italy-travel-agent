import duckdb

con = duckdb.connect("data/warehouse.duckdb", read_only=True)
print(con.execute("""SELECT airport, travel_month AS mois, days_before_booking AS jours, price_eur
                     FROM fact_flight_price
                     WHERE travel_month IN (3, 7, 12) AND days_before_booking IN (14, 45)
                     ORDER BY airport, mois, jours""").df().to_string(index=False))
