-- Reference intents and their example sentences (see the "Inicialização" lane of the UML).
-- At startup each example is preprocessed and embedded (Word2Vec mean vector); a query is
-- answered by the intent of its most similar example.
--
-- `query` uses the {where} placeholder, filled by QueryBuilder with the filters
-- (category, origin, date, year) as a parameterized WHERE clause.
-- `list` queries must select: id, category, date, origin, path (in this order).
--
-- Filter words (vegetação, água, solo, drone, satélite...) are ignored by the embedding,
-- so the examples don't need one variant per category or origin.
-- Runs only when the database volume is empty (docker compose down -v).

INSERT INTO intent (name, query, kind) VALUES
    ('count_images',
     'SELECT count(*) FROM metadata_table {where}',
     'count'),
    ('list_images',
     'SELECT id, category, date, origin, path FROM metadata_table {where} ORDER BY date DESC, id DESC',
     'list'),
    ('most_recent',
     'SELECT id, category, date, origin, path FROM metadata_table {where} ORDER BY date DESC, id DESC LIMIT 1',
     'list'),
    ('group_by_category',
     'SELECT category, count(*) FROM metadata_table {where} GROUP BY category ORDER BY category',
     'group'),
    ('group_by_origin',
     'SELECT origin, count(*) FROM metadata_table {where} GROUP BY origin ORDER BY origin',
     'group');

INSERT INTO intent_example (intent_id, text)
SELECT intent.id, example.text
FROM (VALUES
    ('count_images', 'Quantas imagens estão catalogadas?'),
    ('count_images', 'Há quantas imagens?'),
    ('count_images', 'Quantas imagens existem?'),
    ('count_images', 'Qual o total de imagens?'),
    ('count_images', 'Qual o número de imagens no catálogo?'),
    ('count_images', 'Quantas fotos tem?'),
    ('count_images', 'Quantas foto tem?'),

    ('list_images', 'Quais imagens possuem vegetação?'),
    ('list_images', 'Mostre as imagens'),
    ('list_images', 'Liste as imagens do catálogo'),
    ('list_images', 'Quero ver as fotos'),
    ('list_images', 'Exiba todas as imagens'),
    ('list_images', 'Quais são as imagens?'),

    ('most_recent', 'Qual a imagem mais recente?'),
    ('most_recent', 'Qual a última imagem?'),
    ('most_recent', 'Qual a foto mais nova?'),

    ('group_by_category', 'Quantas imagens de cada categoria?'),
    ('group_by_category', 'Quantidade de imagens por categoria'),
    ('group_by_category', 'Quantas imagens por categoria?'),
    ('group_by_category', 'Quantas imagens de cada tipo?'),
    ('group_by_category', 'Total de imagens por tipo'),

    ('group_by_origin', 'Quantas imagens de cada origem?'),
    ('group_by_origin', 'Quantidade de imagens por origem'),
    ('group_by_origin', 'Quantas imagens por fonte?'),
    ('group_by_origin', 'Total de imagens por fonte')
) AS example (intent_name, text)
JOIN intent ON intent.name = example.intent_name;
