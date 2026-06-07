-- seed.sql — Sample Development Data
-- Run AFTER flask db upgrade
-- Usage: psql -U orderoasis_user -d orderoasis_db -h localhost -f database/seed.sql

-- NOTE: Passwords are bcrypt hashed. Plain text: MySecret@123
-- Generate real hashes with: python -c "from app.utils.security import hash_password; print(hash_password('MySecret@123'))"

-- Sample admin user (replace password_hash with real bcrypt hash)
INSERT INTO users (email, full_name, role, is_active, is_email_verified, password_hash)
VALUES (
    'admin@orderoasis.com',
    'OrderOasis Admin',
    'admin',
    TRUE,
    TRUE,
    '$2b$12$placeholder_replace_with_real_bcrypt_hash_here'
) ON CONFLICT (email) DO NOTHING;

-- Sample restaurant owner
INSERT INTO users (email, full_name, role, is_active, is_email_verified, password_hash)
VALUES (
    'owner@demo.com',
    'Demo Restaurant Owner',
    'restaurant_owner',
    TRUE,
    TRUE,
    '$2b$12$placeholder_replace_with_real_bcrypt_hash_here'
) ON CONFLICT (email) DO NOTHING;

-- Sample restaurant
INSERT INTO restaurants (
    owner_id, name, description, city, country,
    address_line1, cuisine_type, minimum_order_cents,
    delivery_fee_cents, estimated_delivery_minutes,
    is_active, is_open, is_approved, average_rating
)
SELECT
    u.id,
    'Demo Kitchen',
    'The best demo food in Nairobi',
    'Nairobi', 'Kenya',
    '123 Kenyatta Avenue',
    'Fast Food',
    50000, 15000, 30,
    TRUE, TRUE, TRUE, 4.50
FROM users u WHERE u.email = 'owner@demo.com'
ON CONFLICT DO NOTHING;

-- Sample menu items
INSERT INTO menu_items (restaurant_id, name, description, category, price_cents, is_available)
SELECT
    r.id, 'Grilled Chicken Burger', 'Juicy grilled chicken with fresh veggies', 'main_course', 85000, TRUE
FROM restaurants r WHERE r.name = 'Demo Kitchen'
ON CONFLICT DO NOTHING;

INSERT INTO menu_items (restaurant_id, name, description, category, price_cents, is_available)
SELECT
    r.id, 'Loaded Fries', 'Crispy fries with cheese sauce', 'side', 45000, TRUE
FROM restaurants r WHERE r.name = 'Demo Kitchen'
ON CONFLICT DO NOTHING;

INSERT INTO menu_items (restaurant_id, name, description, category, price_cents, is_available)
SELECT
    r.id, 'Fresh Lemonade', 'Freshly squeezed lemonade', 'beverage', 25000, TRUE
FROM restaurants r WHERE r.name = 'Demo Kitchen'
ON CONFLICT DO NOTHING;
