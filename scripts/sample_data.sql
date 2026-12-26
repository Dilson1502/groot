-- Insert one invented municipality, so that scripts/test_app.sh can start the
-- app without the pipeline.
INSERT INTO serving.municipalities
VALUES ('05001', 'Sample', 'Sample', 6.2, -75.5, 1500, 0.2);
INSERT INTO serving.monthly_rainfall
SELECT '05001', month, 100 FROM generate_series(1, 12) AS month;
INSERT INTO serving.crop_records
VALUES ('05001', 'coffee', 'good', 20, 20, 20, 20, 20);
INSERT INTO serving.yearly_yields
VALUES ('05001', 'coffee', 2020, 1, 10, '');
INSERT INTO serving.relative_yields
SELECT '05001', 'coffee', period, 1 FROM unnest(ARRAY['old', 'new', 'all']) AS period;
INSERT INTO serving.crop_validation
SELECT crop, true, false, 0, 0, 0, 0, 0 FROM unnest(ARRAY['coffee', 'cocoa']) AS crop;
INSERT INTO serving.location_accuracy
SELECT crop, held_out, 0, 0, 0, 0, 0, 0, 0, 0, 0
FROM unnest(ARRAY['coffee', 'cocoa']) AS crop,
  unnest(ARRAY['municipality', 'department']) AS held_out;
INSERT INTO serving.crop_periods
SELECT crop, period, 1, 0.9, 1.1
FROM unnest(ARRAY['coffee', 'cocoa']) AS crop,
  unnest(ARRAY['old', 'new', 'all']) AS period;
INSERT INTO serving.sources VALUES (0, 'eva', 'https://example.com', '2026-01-01');
INSERT INTO serving.publication
VALUES (10, 30, 6, 25, 1991, 2007, 2025, 2018, '[]');
INSERT INTO serving.yield_forecasts VALUES ('05001', 'coffee', 2026, 0.8, 0.9, 1, 1.1, 1.2);
INSERT INTO serving.forecast_validation
SELECT crop, 0, 0, 0, 0
FROM unnest(ARRAY['coffee', 'cocoa']) AS crop;
INSERT INTO serving.forecast_years
SELECT crop, 2026, 10, 80, 50, 2019, 60
FROM unnest(ARRAY['coffee', 'cocoa']) AS crop;
INSERT INTO serving.comparison_tests
SELECT crop, 2026, true, true, true, 60, 55, 65, 58
FROM unnest(ARRAY['coffee', 'cocoa']) AS crop;
INSERT INTO serving.comparison_odds
SELECT crop, 2026, 0, 60, 5, 'slight'
FROM unnest(ARRAY['coffee', 'cocoa']) AS crop;
