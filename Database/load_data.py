import os
import sqlite3
import unicodedata
import pandas as pd


def remove_accents(s):
    return unicodedata.normalize("NFKD", str(s).lower().strip()).encode("ascii", "ignore").decode()


data_dir = "datasets" if os.path.exists("datasets") else "../datasets"

conn = sqlite3.connect("database.db")
conn.executescript("""
DROP TABLE IF EXISTS closed_deals;
DROP TABLE IF EXISTS marketing_qualified_leads;
DROP TABLE IF EXISTS order_reviews;
DROP TABLE IF EXISTS order_payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS product_category_name_translation;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS geolocation;
DROP TABLE IF EXISTS municipality_gdp_metrics;
DROP TABLE IF EXISTS municipalities;

CREATE TABLE municipalities (
    municipality_id INTEGER PRIMARY KEY,
    city_name TEXT,
    city_name_normalized TEXT,
    state_code TEXT
);

CREATE TABLE municipality_gdp_metrics (
    municipality_id INTEGER,
    reference_year INTEGER,
    gdp_total_rank INTEGER,
    gdp_total_brl REAL,
    national_gdp_share_pct REAL,
    gdp_per_capita_rank INTEGER,
    gdp_per_capita_brl REAL,
    population INTEGER,
    population_reference_year INTEGER,
    PRIMARY KEY (municipality_id, reference_year),
    FOREIGN KEY (municipality_id) REFERENCES municipalities (municipality_id)
);

CREATE TABLE geolocation (
    geolocation_zip_code_prefix TEXT PRIMARY KEY,
    municipality_id INTEGER,
    geolocation_lat REAL,
    geolocation_lng REAL,
    geolocation_city TEXT,
    geolocation_state TEXT,
    FOREIGN KEY (municipality_id) REFERENCES municipalities (municipality_id)
);

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    customer_unique_id TEXT,
    customer_zip_code_prefix TEXT,
    customer_city TEXT,
    customer_state TEXT,
    FOREIGN KEY (customer_zip_code_prefix) REFERENCES geolocation (geolocation_zip_code_prefix)
);

CREATE TABLE sellers (
    seller_id TEXT PRIMARY KEY,
    seller_zip_code_prefix TEXT,
    seller_city TEXT,
    seller_state TEXT,
    FOREIGN KEY (seller_zip_code_prefix) REFERENCES geolocation (geolocation_zip_code_prefix)
);

CREATE TABLE product_category_name_translation (
    product_category_name TEXT PRIMARY KEY,
    product_category_name_english TEXT
);

CREATE TABLE products (
    product_id TEXT PRIMARY KEY,
    product_category_name TEXT,
    product_name_length INTEGER,
    product_description_length INTEGER,
    product_photos_qty INTEGER,
    product_weight_g INTEGER,
    product_length_cm INTEGER,
    product_height_cm INTEGER,
    product_width_cm INTEGER,
    FOREIGN KEY (product_category_name) REFERENCES product_category_name_translation (product_category_name)
);

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT,
    order_status TEXT,
    order_purchase_timestamp TIMESTAMP,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date DATE,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
);

CREATE TABLE order_items (
    order_id TEXT,
    order_item_id INTEGER,
    product_id TEXT,
    seller_id TEXT,
    shipping_limit_date TIMESTAMP,
    price REAL,
    freight_value REAL,
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id) REFERENCES orders (order_id),
    FOREIGN KEY (product_id) REFERENCES products (product_id),
    FOREIGN KEY (seller_id) REFERENCES sellers (seller_id)
);

CREATE TABLE order_payments (
    order_id TEXT,
    payment_sequential INTEGER,
    payment_type TEXT,
    payment_installments INTEGER,
    payment_value REAL,
    PRIMARY KEY (order_id, payment_sequential),
    FOREIGN KEY (order_id) REFERENCES orders (order_id)
);

CREATE TABLE order_reviews (
    review_id TEXT,
    order_id TEXT,
    review_score INTEGER,
    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date DATE,
    review_answer_timestamp TIMESTAMP,
    PRIMARY KEY (review_id, order_id),
    FOREIGN KEY (order_id) REFERENCES orders (order_id)
);

CREATE TABLE marketing_qualified_leads (
    mql_id TEXT PRIMARY KEY,
    first_contact_date DATE,
    landing_page_id TEXT,
    origin TEXT
);

CREATE TABLE closed_deals (
    mql_id TEXT PRIMARY KEY,
    seller_id TEXT,
    sdr_id TEXT,
    sr_id TEXT,
    won_date TIMESTAMP,
    business_segment TEXT,
    lead_type TEXT,
    lead_behaviour_profile TEXT,
    has_company BOOLEAN,
    has_gtin BOOLEAN,
    average_stock TEXT,
    business_type TEXT,
    declared_product_catalog_size INTEGER,
    declared_monthly_revenue REAL,
    FOREIGN KEY (mql_id) REFERENCES marketing_qualified_leads (mql_id),
    FOREIGN KEY (seller_id) REFERENCES sellers (seller_id)
);
""")

t1 = pd.read_excel(f"{data_dir}/brazil_municipalities_gdp_2023.xlsx", sheet_name="Tabela 1", skiprows=5, nrows=100, header=None, usecols=[0, 1, 2, 3])
t1.columns = ["raw_city", "gdp_total_rank", "gdp_total_brl", "national_gdp_share_pct"]
t1["gdp_total_rank"] = t1["gdp_total_rank"].astype(str).str.replace("º", "").astype(int)
t1["gdp_total_brl"] = t1["gdp_total_brl"] * 1000

t4 = pd.read_excel(f"{data_dir}/brazil_municipalities_gdp_2023.xlsx", sheet_name="Tabela 4", skiprows=6, nrows=100, header=None, usecols=[0, 1, 2, 3])
t4.columns = ["raw_city", "gdp_per_capita_rank", "gdp_per_capita_brl", "population"]
t4["gdp_per_capita_rank"] = t4["gdp_per_capita_rank"].astype(str).str.replace("º", "").astype(int)
t4["population_reference_year"] = 2022

ibge = pd.merge(t1, t4, on="raw_city", how="outer")
ibge["city_name"] = ibge["raw_city"].str[:-5].str.strip()
ibge["state_code"] = ibge["raw_city"].str[-3:-1]
ibge["city_name_normalized"] = ibge["city_name"].apply(remove_accents)

geo = pd.read_csv(f"{data_dir}/olist_geolocation_dataset.csv", dtype={"geolocation_zip_code_prefix": str})
geo["geolocation_zip_code_prefix"] = geo["geolocation_zip_code_prefix"].str.zfill(5)
geo["geolocation_city"] = geo["geolocation_city"].apply(remove_accents)
geo = geo.groupby("geolocation_zip_code_prefix", as_index=False).agg({
    "geolocation_lat": "mean",
    "geolocation_lng": "mean",
    "geolocation_city": "first",
    "geolocation_state": "first",
})

customers = pd.read_csv(f"{data_dir}/olist_customers_dataset.csv", dtype={"customer_zip_code_prefix": str})
customers["customer_zip_code_prefix"] = customers["customer_zip_code_prefix"].str.zfill(5)
customers["customer_city"] = customers["customer_city"].apply(remove_accents)

sellers = pd.read_csv(f"{data_dir}/olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": str})
sellers["seller_zip_code_prefix"] = sellers["seller_zip_code_prefix"].str.zfill(5)
sellers["seller_city"] = sellers["seller_city"].apply(remove_accents)

c_zips = customers[["customer_zip_code_prefix", "customer_city", "customer_state"]]
c_zips.columns = ["geolocation_zip_code_prefix", "geolocation_city", "geolocation_state"]

s_zips = sellers[["seller_zip_code_prefix", "seller_city", "seller_state"]]
s_zips.columns = ["geolocation_zip_code_prefix", "geolocation_city", "geolocation_state"]

extra_zips = pd.concat([c_zips, s_zips]).drop_duplicates("geolocation_zip_code_prefix")
extra_zips = extra_zips[~extra_zips["geolocation_zip_code_prefix"].isin(geo["geolocation_zip_code_prefix"])].copy()
extra_zips["geolocation_lat"] = 0.0
extra_zips["geolocation_lng"] = 0.0
geo = pd.concat([geo, extra_zips], ignore_index=True)

geo_cities = geo[["geolocation_city", "geolocation_state"]].drop_duplicates().copy()
geo_cities["city_name"] = geo_cities["geolocation_city"]
geo_cities = geo_cities.rename(columns={"geolocation_city": "city_name_normalized", "geolocation_state": "state_code"})

muni = pd.concat([ibge[["city_name", "city_name_normalized", "state_code"]], geo_cities], ignore_index=True)
muni = muni.drop_duplicates(["city_name_normalized", "state_code"]).sort_values(["city_name_normalized", "state_code"]).reset_index(drop=True)
muni["municipality_id"] = muni.index + 1
muni[["municipality_id", "city_name", "city_name_normalized", "state_code"]].to_sql("municipalities", conn, if_exists="append", index=False)

gdp = pd.merge(ibge, muni[["municipality_id", "city_name_normalized", "state_code"]], on=["city_name_normalized", "state_code"])
gdp["reference_year"] = 2023
gdp_cols = [
    "municipality_id", "reference_year", "gdp_total_rank", "gdp_total_brl",
    "national_gdp_share_pct", "gdp_per_capita_rank", "gdp_per_capita_brl",
    "population", "population_reference_year",
]
gdp[gdp_cols].to_sql("municipality_gdp_metrics", conn, if_exists="append", index=False)

geo = pd.merge(
    geo,
    muni[["municipality_id", "city_name_normalized", "state_code"]],
    left_on=["geolocation_city", "geolocation_state"],
    right_on=["city_name_normalized", "state_code"],
)
geo[["geolocation_zip_code_prefix", "municipality_id", "geolocation_lat", "geolocation_lng", "geolocation_city", "geolocation_state"]].to_sql(
    "geolocation", conn, if_exists="append", index=False
)
customers.to_sql("customers", conn, if_exists="append", index=False)
sellers.to_sql("sellers", conn, if_exists="append", index=False)

trans = pd.read_csv(f"{data_dir}/product_category_name_translation.csv")
products = pd.read_csv(f"{data_dir}/olist_products_dataset.csv").rename(
    columns={"product_name_lenght": "product_name_length", "product_description_lenght": "product_description_length"}
)
products["product_category_name"] = products["product_category_name"].fillna("unknown")

missing_cats = products[~products["product_category_name"].isin(trans["product_category_name"])]["product_category_name"].unique()
if len(missing_cats) > 0:
    extra_trans = pd.DataFrame({"product_category_name": missing_cats, "product_category_name_english": missing_cats})
    trans = pd.concat([trans, extra_trans], ignore_index=True)

trans.to_sql("product_category_name_translation", conn, if_exists="append", index=False)
products.to_sql("products", conn, if_exists="append", index=False)

orders = pd.read_csv(f"{data_dir}/olist_orders_dataset.csv")
orders["order_approved_at"] = (orders["order_approved_at_date"].fillna("") + " " + orders["order_approved_at_time"].fillna("")).str.strip().replace("", None)
orders["order_delivered_carrier_date"] = (orders["order_delivered_carrier_date"].fillna("") + " " + orders["order_delivered_carrier_time"].fillna("")).str.strip().replace("", None)
orders["order_delivered_customer_date"] = (orders["order_delivered_customer_date"].fillna("") + " " + orders["order_delivered_customer_time"].fillna("")).str.strip().replace("", None)
order_cols = [
    "order_id", "customer_id", "order_status", "order_purchase_timestamp",
    "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date",
]
orders[order_cols].to_sql("orders", conn, if_exists="append", index=False)

items = pd.read_csv(f"{data_dir}/olist_order_items_dataset.csv")
items["shipping_limit_date"] = (items["shipping_limit_date"].fillna("") + " " + items["shipping_time"].fillna("")).str.strip().replace("", None)
items[["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"]].to_sql(
    "order_items", conn, if_exists="append", index=False
)

payments = pd.read_csv(f"{data_dir}/olist_order_payments_dataset.csv")
payments.to_sql("order_payments", conn, if_exists="append", index=False)

reviews = pd.read_csv(f"{data_dir}/olist_order_reviews_dataset.csv")
reviews["review_answer_timestamp"] = (reviews["review_answer_date"].fillna("") + " " + reviews["review_answer_time"].fillna("")).str.strip().replace("", None)
review_cols = [
    "review_id", "order_id", "review_score", "review_comment_title",
    "review_comment_message", "review_creation_date", "review_answer_timestamp",
]
reviews[review_cols].to_sql("order_reviews", conn, if_exists="append", index=False)

mql = pd.read_csv(f"{data_dir}/olist_marketing_qualified_leads_dataset.csv")
mql["origin"] = mql["origin"].fillna("unknown")
mql.to_sql("marketing_qualified_leads", conn, if_exists="append", index=False)

deals = pd.read_csv(f"{data_dir}/olist_closed_deals_dataset.csv")
deals["won_date"] = (deals["won_date"].fillna("") + " " + deals["won_time"].fillna("")).str.strip().replace("", None)
deals = deals.drop(columns=["won_time"])
deals.to_sql("closed_deals", conn, if_exists="append", index=False)

conn.commit()
conn.close()
print("Database created!")
