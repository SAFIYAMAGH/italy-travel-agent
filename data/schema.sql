CREATE TABLE IF NOT EXISTS dim_city (
    city_id INTEGER PRIMARY KEY,
    city_name VARCHAR NOT NULL,
    center_lat DOUBLE, center_lon DOUBLE
);

CREATE TABLE IF NOT EXISTS dim_source (
    source_id VARCHAR PRIMARY KEY,
    description VARCHAR, url VARCHAR, license VARCHAR,
    downloaded_on DATE, is_simulated BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_neighbourhood (
    neighbourhood_id INTEGER PRIMARY KEY,
    city_id INTEGER, name VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_id DATE PRIMARY KEY,
    year INTEGER, month INTEGER, dow INTEGER,
    season VARCHAR, is_holiday BOOLEAN
);

CREATE TABLE IF NOT EXISTS fact_listing_price (
    listing_id BIGINT, city_id INTEGER, neighbourhood_id INTEGER,
    name VARCHAR, room_type VARCHAR, accommodates INTEGER, bedrooms DOUBLE,
    price_per_night DOUBLE, review_score DOUBLE, n_reviews INTEGER,
    minimum_nights INTEGER, lat DOUBLE, lon DOUBLE, dist_center_km DOUBLE,
    source_id VARCHAR, is_simulated BOOLEAN
);

CREATE TABLE IF NOT EXISTS fact_flight_price (
    flight_id VARCHAR, city_id INTEGER, airport VARCHAR, origin VARCHAR,
    price_eur DOUBLE, travel_month INTEGER, days_before_booking INTEGER,
    source_id VARCHAR, is_simulated BOOLEAN
);
CREATE TABLE IF NOT EXISTS fact_activity_price (
    activity_id VARCHAR, city_id INTEGER, name VARCHAR, price_eur DOUBLE,
    indoor BOOLEAN, url VARCHAR, price_date DATE,
    source_id VARCHAR, is_simulated BOOLEAN
);
CREATE TABLE IF NOT EXISTS fact_transit_time (
    city_id INTEGER, neighbourhood_id INTEGER, poi_id VARCHAR,
    minutes DOUBLE, method VARCHAR, source_id VARCHAR, is_simulated BOOLEAN
);

CREATE TABLE IF NOT EXISTS fact_weather (
    city_id INTEGER, date DATE, tmin DOUBLE, tmax DOUBLE,
    rain_prob DOUBLE, wind DOUBLE, kind VARCHAR,
    source_id VARCHAR, is_simulated BOOLEAN
);


CREATE TABLE IF NOT EXISTS fact_tourist_tax (
    city_id INTEGER,
    tax_per_night_eur DOUBLE,
    url VARCHAR,
    price_date DATE,
    note VARCHAR,
    source_id VARCHAR,
    is_simulated BOOLEAN,
    valid_from DATE,
    valid_to DATE
);


CREATE TABLE IF NOT EXISTS fact_agent_run (
    run_id VARCHAR, logged_at TIMESTAMP, city VARCHAR, days INTEGER, budget_eur DOUBLE,
    tools_mode VARCHAR, status VARCHAR, message VARCHAR, n_iterations INTEGER,
    initial_cost DOUBLE, final_cost DOUBLE, saving DOUBLE, duration_s DOUBLE,
    tokens_in INTEGER, tokens_out INTEGER
);

CREATE TABLE IF NOT EXISTS fact_agent_iteration (
    run_id VARCHAR, iteration INTEGER, lever VARCHAR, total_cost DOUBLE, gap DOUBLE,
    hotel VARCHAR, flight_eur DOUBLE, n_activities INTEGER
);
CREATE TABLE IF NOT EXISTS dim_poi (
    poi_id VARCHAR,
    city_id INTEGER,
    name VARCHAR,
    category VARCHAR,
    subtype VARCHAR,
    lat DOUBLE,
    lon DOUBLE,
    dist_center_km DOUBLE,
    address VARCHAR,
    website VARCHAR,
    source_id VARCHAR,
    is_simulated BOOLEAN
);