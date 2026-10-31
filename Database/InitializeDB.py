import psycopg2


def getConnection():
    return psycopg2.connect(
        "host=db port=5432 dbname=cse412 user=postgres password=postgres"
    )


def initializeDB():
    connection = getConnection()
    cursor = connection.cursor()

    with open("ERSchema.sql", encoding="utf-8") as file:
        cursor.execute(file.read())

    connection.commit()
    cursor.close()
    connection.close()

def executeQuery(query, params=None, fetch=True):
    connection = getConnection()
    cursor = connection.cursor()
    cursor.execute(query, params)
    results = cursor.fetchall() if fetch else None

    connection.commit()
    cursor.close()
    connection.close()
    return results


if __name__ == "__main__":
    initializeDB()
