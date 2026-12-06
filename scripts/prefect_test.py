from prefect import flow, task


@task(name="Extraction", log_prints=True)
def extract():
    print("Extraction des donnees")
    return [10, 20, 30]


@task(name="Transformation", log_prints=True)
def transform(data):
    print("Transformation des donnees")
    return [x * 2 for x in data]


@task(name="Chargement", log_prints=True)
def load(data):
    print("Resultat final :", data)


@flow(name="ETL-Italy-Travel-Test", log_prints=True)
def etl_test():
    data = extract()
    clean_data = transform(data)
    load(clean_data)


if __name__ == "__main__":
    etl_test()
