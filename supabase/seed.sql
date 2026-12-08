-- Shopping AI Agent - Seed Data
-- Run after schema.sql

INSERT INTO stores (name, url, type, active) VALUES
    ('KSP',         'https://ksp.co.il',         'electronics', true),
    ('Ivory',       'https://ivory.co.il',       'electronics', true),
    ('Bug',         'https://bug.co.il',         'electronics', true),
    ('זאפ',         'https://zap.co.il',         'electronics', true),
    ('שופרסל',      'https://shoofersal.co.il',  'food',        true),
    ('רמי לוי',     'https://rami-levy.co.il',   'food',        true),
    ('מגה',         'https://mega.co.il',        'food',        true),
    ('ויקטורי',     'https://victory.co.il',     'food',        true)
ON CONFLICT DO NOTHING;
