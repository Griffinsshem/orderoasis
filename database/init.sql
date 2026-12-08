-- =============================================================================
-- OrderOasis — PostgreSQL 16 initial schema + seed data
-- =============================================================================
-- Runs once when the postgres container is first created.
-- Alembic migrations own schema changes after the first deploy; this file
-- only exists to give developers a working local database without running
-- migrations manually.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Extensions
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- gen_random_uuid()

-- ---------------------------------------------------------------------------
-- Enums
-- ---------------------------------------------------------------------------
DO $$ BEGIN
  CREATE TYPE user_role AS ENUM ('customer', 'restaurant_owner', 'driver', 'admin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
  CREATE TYPE order_status AS ENUM (
    'pending', 'confirmed', 'preparing', 'ready',
    'picked_up', 'delivered', 'cancelled'
  );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email           TEXT NOT NULL,
  password_hash   TEXT NOT NULL,
  first_name      TEXT NOT NULL DEFAULT '',
  last_name       TEXT NOT NULL DEFAULT '',
  phone           TEXT,
  role            user_role NOT NULL DEFAULT 'customer',
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  totp_secret     TEXT,                    -- NULL = 2FA not enabled
  totp_enabled    BOOLEAN NOT NULL DEFAULT FALSE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  deleted_at      TIMESTAMPTZ             -- soft delete
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email
  ON users (email) WHERE deleted_at IS NULL;

-- ---------------------------------------------------------------------------
-- restaurants
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS restaurants (
  id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id             UUID NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
  name                 TEXT NOT NULL,
  slug                 TEXT NOT NULL,
  description          TEXT,
  cuisine_type         TEXT NOT NULL,
  address              TEXT NOT NULL,
  city                 TEXT NOT NULL DEFAULT 'Nairobi',
  latitude             NUMERIC(10, 7),
  longitude            NUMERIC(10, 7),
  phone                TEXT,
  email                TEXT,
  logo_url             TEXT,
  cover_url            TEXT,
  rating               NUMERIC(3, 2) NOT NULL DEFAULT 0.00,
  review_count         INTEGER NOT NULL DEFAULT 0,
  delivery_fee         NUMERIC(10, 2) NOT NULL DEFAULT 0,
  min_order            NUMERIC(10, 2) NOT NULL DEFAULT 0,
  avg_delivery_minutes INTEGER NOT NULL DEFAULT 30,
  opening_hours        JSONB NOT NULL DEFAULT '{}',
  is_active            BOOLEAN NOT NULL DEFAULT TRUE,
  is_verified          BOOLEAN NOT NULL DEFAULT FALSE,
  created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  deleted_at           TIMESTAMPTZ
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_restaurants_slug
  ON restaurants (slug) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_restaurants_city
  ON restaurants (city) WHERE deleted_at IS NULL;

-- ---------------------------------------------------------------------------
-- menu_items
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS menu_items (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  restaurant_id   UUID NOT NULL REFERENCES restaurants (id) ON DELETE CASCADE,
  name            TEXT NOT NULL,
  description     TEXT,
  price           NUMERIC(10, 2) NOT NULL,
  category        TEXT NOT NULL DEFAULT 'Uncategorized',
  image_url       TEXT,
  is_available    BOOLEAN NOT NULL DEFAULT TRUE,
  sort_order      INTEGER NOT NULL DEFAULT 0,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  deleted_at      TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_menu_items_restaurant
  ON menu_items (restaurant_id) WHERE deleted_at IS NULL;

-- ---------------------------------------------------------------------------
-- orders
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id       UUID NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
  restaurant_id     UUID NOT NULL REFERENCES restaurants (id) ON DELETE RESTRICT,
  driver_id         UUID REFERENCES users (id) ON DELETE SET NULL,
  status            order_status NOT NULL DEFAULT 'pending',
  total_amount      NUMERIC(10, 2) NOT NULL,
  delivery_fee      NUMERIC(10, 2) NOT NULL DEFAULT 0,
  vat_amount        NUMERIC(10, 2) NOT NULL DEFAULT 0,
  delivery_address  JSONB NOT NULL,
  special_notes     TEXT,
  estimated_at      TIMESTAMPTZ,
  accepted_at       TIMESTAMPTZ,
  ready_at          TIMESTAMPTZ,
  picked_up_at      TIMESTAMPTZ,
  delivered_at      TIMESTAMPTZ,
  cancelled_at      TIMESTAMPTZ,
  cancel_reason     TEXT,
  created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orders_customer
  ON orders (customer_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_orders_restaurant
  ON orders (restaurant_id, status, created_at DESC);

-- ---------------------------------------------------------------------------
-- order_items
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
  id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id             UUID NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
  menu_item_id         UUID NOT NULL REFERENCES menu_items (id) ON DELETE RESTRICT,
  quantity             INTEGER NOT NULL CHECK (quantity > 0),
  unit_price           NUMERIC(10, 2) NOT NULL,
  subtotal             NUMERIC(10, 2) NOT NULL,
  name_snapshot        TEXT NOT NULL,          -- price/name at time of order
  price_snapshot       NUMERIC(10, 2) NOT NULL,
  special_instructions TEXT
);

CREATE INDEX IF NOT EXISTS idx_order_items_order
  ON order_items (order_id);

-- ---------------------------------------------------------------------------
-- reviews
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reviews (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id        UUID NOT NULL UNIQUE REFERENCES orders (id) ON DELETE CASCADE,
  customer_id     UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  restaurant_id   UUID NOT NULL REFERENCES restaurants (id) ON DELETE CASCADE,
  rating          SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment         TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_reviews_restaurant
  ON reviews (restaurant_id);

-- ---------------------------------------------------------------------------
-- Function: auto-update updated_at
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$;

DO $$ DECLARE tbl TEXT; BEGIN
  FOREACH tbl IN ARRAY ARRAY['users','restaurants','menu_items','orders']
  LOOP
    EXECUTE format(
      'DROP TRIGGER IF EXISTS trg_%1$s_updated_at ON %1$s;
       CREATE TRIGGER trg_%1$s_updated_at
         BEFORE UPDATE ON %1$s
         FOR EACH ROW EXECUTE FUNCTION set_updated_at();', tbl
    );
  END LOOP;
END $$;

-- ---------------------------------------------------------------------------
-- Function: keep restaurant rating in sync after review insert/delete
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION refresh_restaurant_rating()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
  rid UUID;
BEGIN
  rid := COALESCE(NEW.restaurant_id, OLD.restaurant_id);
  UPDATE restaurants
  SET
    rating       = COALESCE((SELECT AVG(rating)   FROM reviews WHERE restaurant_id = rid), 0),
    review_count = (SELECT COUNT(*) FROM reviews WHERE restaurant_id = rid)
  WHERE id = rid;
  RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_reviews_rating ON reviews;
CREATE TRIGGER trg_reviews_rating
  AFTER INSERT OR UPDATE OR DELETE ON reviews
  FOR EACH ROW EXECUTE FUNCTION refresh_restaurant_rating();

-- =============================================================================
-- SEED DATA (development only)
-- =============================================================================

-- Password for all seed users is:  Dev@1234
-- Hash generated with bcrypt, 12 rounds.
INSERT INTO users (id, email, password_hash, first_name, last_name, role, is_active)
VALUES
  ('00000001-0000-0000-0000-000000000001',
   'admin@orderoasis.dev',
   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TIHtE9A.b9Z1rMcHJZQbAF3eGaAe',
   'Admin', 'User', 'admin', TRUE),
  ('00000001-0000-0000-0000-000000000002',
   'owner@orderoasis.dev',
   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TIHtE9A.b9Z1rMcHJZQbAF3eGaAe',
   'Jane', 'Wanjiku', 'restaurant_owner', TRUE),
  ('00000001-0000-0000-0000-000000000003',
   'customer@orderoasis.dev',
   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TIHtE9A.b9Z1rMcHJZQbAF3eGaAe',
   'David', 'Kamau', 'customer', TRUE)
ON CONFLICT (id) DO NOTHING;

INSERT INTO restaurants (
  id, owner_id, name, slug, description, cuisine_type,
  address, city, latitude, longitude,
  delivery_fee, min_order, avg_delivery_minutes,
  rating, review_count, is_active, is_verified,
  opening_hours
) VALUES
  ('00000002-0000-0000-0000-000000000001',
   '00000001-0000-0000-0000-000000000002',
   'The Nairobi Kitchen', 'the-nairobi-kitchen',
   'Authentic Kenyan cuisine in the heart of Westlands.',
   'Kenyan',
   'Westlands, Nairobi', 'Nairobi',
   -1.2630, 36.8030,
   150, 500, 25,
   4.50, 42, TRUE, TRUE,
   '{"monday":{"open":"08:00","close":"22:00"},"tuesday":{"open":"08:00","close":"22:00"},
     "wednesday":{"open":"08:00","close":"22:00"},"thursday":{"open":"08:00","close":"22:00"},
     "friday":{"open":"08:00","close":"23:00"},"saturday":{"open":"09:00","close":"23:00"},
     "sunday":{"open":"10:00","close":"21:00"}}'
  ),
  ('00000002-0000-0000-0000-000000000002',
   '00000001-0000-0000-0000-000000000002',
   'Pizza Palace', 'pizza-palace',
   'Wood-fired Neapolitan pizzas and Italian classics.',
   'Italian',
   'Karen, Nairobi', 'Nairobi',
   -1.3200, 36.7120,
   200, 800, 35,
   4.20, 18, TRUE, TRUE,
   '{"monday":{"open":"11:00","close":"22:00"},"tuesday":{"open":"11:00","close":"22:00"},
     "wednesday":{"open":"11:00","close":"22:00"},"thursday":{"open":"11:00","close":"22:00"},
     "friday":{"open":"11:00","close":"23:30"},"saturday":{"open":"11:00","close":"23:30"},
     "sunday":{"open":"12:00","close":"22:00"}}'
  )
ON CONFLICT (id) DO NOTHING;

INSERT INTO menu_items (
  id, restaurant_id, name, description, price, category, is_available, sort_order
) VALUES
  -- The Nairobi Kitchen
  ('00000003-0000-0000-0000-000000000001',
   '00000002-0000-0000-0000-000000000001',
   'Nyama Choma Platter', 'Slow-roasted goat with kachumbari and ugali.', 1200.00, 'Mains', TRUE, 1),
  ('00000003-0000-0000-0000-000000000002',
   '00000002-0000-0000-0000-000000000001',
   'Ugali & Sukuma Wiki', 'Maize meal with braised kale and tomatoes.', 350.00, 'Mains', TRUE, 2),
  ('00000003-0000-0000-0000-000000000003',
   '00000002-0000-0000-0000-000000000001',
   'Mandazi (3 pcs)', 'Lightly sweetened Swahili doughnuts.', 120.00, 'Snacks', TRUE, 3),
  ('00000003-0000-0000-0000-000000000004',
   '00000002-0000-0000-0000-000000000001',
   'Chai ya Tangawizi', 'Spiced ginger tea with milk.', 80.00, 'Drinks', TRUE, 4),

  -- Pizza Palace
  ('00000003-0000-0000-0000-000000000005',
   '00000002-0000-0000-0000-000000000002',
   'Margherita (12")', 'San Marzano tomatoes, fresh mozzarella, basil.', 950.00, 'Pizzas', TRUE, 1),
  ('00000003-0000-0000-0000-000000000006',
   '00000002-0000-0000-0000-000000000002',
   'Pepperoni (12")', 'Tomato, mozzarella, premium pork pepperoni.', 1100.00, 'Pizzas', TRUE, 2),
  ('00000003-0000-0000-0000-000000000007',
   '00000002-0000-0000-0000-000000000002',
   'Caesar Salad', 'Romaine, Parmesan, croutons, Caesar dressing.', 650.00, 'Salads', TRUE, 3),
  ('00000003-0000-0000-0000-000000000008',
   '00000002-0000-0000-0000-000000000002',
   'Tiramisu', 'Classic Italian espresso dessert.', 480.00, 'Desserts', TRUE, 4)
ON CONFLICT (id) DO NOTHING;
