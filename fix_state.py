import psycopg2

conn = psycopg2.connect("postgresql://postgres:postgres@10.89.0.2:5432/botsquad_studio")
cur = conn.cursor()
cur.execute(
    "UPDATE features SET estado_flujo_feature='LISTA_PARA_DESARROLLO', actualizado_en=NOW() WHERE id='45321a7b-a6b4-453f-a4e8-05dd34f384ab'"
)
conn.commit()
print("Updated:", cur.rowcount, "rows")

cur.execute("SELECT id, estado_flujo_feature, actualizado_en FROM features WHERE id='45321a7b-a6b4-453f-a4e8-05dd34f384ab'")
row = cur.fetchone()
print("Feature state now:", row)
conn.close()
