-- Shopping AI Agent - Supabase Schema
-- Run this in the Supabase SQL Editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Stores table
CREATE TABLE IF NOT EXISTS stores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('electronics', 'food', 'clothing')),
    active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Products table
CREATE TABLE IF NOT EXISTS products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    barcode TEXT,
    category TEXT,
    brand TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS products_barcode_idx ON products(barcode) WHERE barcode IS NOT NULL;
CREATE INDEX IF NOT EXISTS products_name_idx ON products USING gin(to_tsvector('simple', name));

-- Prices table
CREATE TABLE IF NOT EXISTS prices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    store_id UUID NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
    price NUMERIC(10, 2) NOT NULL,
    url TEXT,
    scraped_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS prices_product_id_idx ON prices(product_id);
CREATE INDEX IF NOT EXISTS prices_store_id_idx ON prices(store_id);
CREATE INDEX IF NOT EXISTS prices_scraped_at_idx ON prices(scraped_at DESC);

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone TEXT NOT NULL UNIQUE,
    name TEXT,
    payment_token TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS users_phone_idx ON users(phone);

-- Searches table
CREATE TABLE IF NOT EXISTS searches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone TEXT NOT NULL,
    query TEXT NOT NULL,
    results_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS searches_phone_idx ON searches(phone);
CREATE INDEX IF NOT EXISTS searches_created_at_idx ON searches(created_at DESC);

-- Row Level Security
ALTER TABLE stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE searches ENABLE ROW LEVEL SECURITY;

-- Public read policies (stores, products, prices are public data)
CREATE POLICY "stores_public_read" ON stores FOR SELECT USING (true);
CREATE POLICY "products_public_read" ON products FOR SELECT USING (true);
CREATE POLICY "prices_public_read" ON prices FOR SELECT USING (true);

-- Service role can write everything (backend uses service key)
CREATE POLICY "stores_service_write" ON stores FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "products_service_write" ON products FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "prices_service_write" ON prices FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "users_service_all" ON users FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "searches_service_all" ON searches FOR ALL USING (auth.role() = 'service_role');
