-- Five original bilingual Tunisian recipes for local pilot and image-review testing.
-- Apply locally first. These records are approved for local UI/API testing only.
-- No images, external sources, or production data are included.

INSERT OR IGNORE INTO recipes (
  id, slug, title_ar, title_fr, description_ar, description_fr,
  cuisine, difficulty, prep_minutes, cook_minutes, default_servings,
  estimated_cost_tnd, cost_note, source_name, source_url, review_status
) VALUES
(
  'rec_lablabi_test', 'lablabi-tunisien',
  'لبلابي تونسي',
  'Lablabi tunisien',
  'حساء تونسي دافئ من الحمص والخبز والهريسة والكمون، يقدّم ساخناً مع الليمون.',
  'Une soupe tunisienne réconfortante à base de pois chiches, de pain, de harissa et de cumin, servie bien chaude avec du citron.',
  'Tunisian', 'easy', 10, 35, 4, NULL, 'Coût non estimé — recette de test.',
  'Ntaybo — recette originale de test', NULL, 'approved'
),
(
  'rec_slata_mechouia_test', 'slata-mechouia-tunisienne',
  'سلطة مشوية تونسية',
  'Slata mechouia tunisienne',
  'سلطة من الفلفل والطماطم المشويين، تُهرس خشناً وتتبل بزيت الزيتون والليمون.',
  'Une salade de poivrons et de tomates grillés, écrasés grossièrement puis assaisonnés à l’huile d’olive et au citron.',
  'Tunisian', 'easy', 15, 20, 4, NULL, 'Coût non estimé — recette de test.',
  'Ntaybo — recette originale de test', NULL, 'approved'
),
(
  'rec_couscous_legumes_test', 'couscous-tunisien-aux-legumes',
  'كسكسي تونسي بالخضرة',
  'Couscous tunisien aux légumes',
  'كسكسي بالخضروات والحمص في مرق أحمر تونسي مع الهريسة والتوابل.',
  'Un couscous aux légumes et aux pois chiches, accompagné d’un bouillon rouge tunisien à la harissa et aux épices.',
  'Tunisian', 'medium', 20, 45, 4, NULL, 'Coût non estimé — recette de test.',
  'Ntaybo — recette originale de test', NULL, 'approved'
),
(
  'rec_chorba_lentilles_test', 'chorba-tunisienne-aux-lentilles',
  'شربة تونسية بالعدس',
  'Chorba tunisienne aux lentilles',
  'شربة عدس بالطماطم والكرافس والثوم والتوابل، بقوام دافئ ومشبّع.',
  'Une chorba de lentilles à la tomate, au céleri, à l’ail et aux épices, nourrissante et parfumée.',
  'Tunisian', 'easy', 10, 35, 4, NULL, 'Coût non estimé — recette de test.',
  'Ntaybo — recette originale de test', NULL, 'approved'
),
(
  'rec_tajine_tunisien_test', 'tajine-tunisien-pommes-de-terre-thon',
  'طاجين تونسي بالبطاطا والتونة',
  'Tajine tunisien aux pommes de terre et au thon',
  'طاجين تونسي بالبيض والبطاطا والتونة والمعدنوس، يُخبز حتى يتماسك ويتحمّر.',
  'Un tajine tunisien aux œufs, pommes de terre, thon et persil, cuit au four jusqu’à ce qu’il soit pris et doré.',
  'Tunisian', 'easy', 15, 30, 4, NULL, 'Coût non estimé — recette de test.',
  'Ntaybo — recette originale de test', NULL, 'approved'
);

-- Lablabi
INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit, is_optional, sort_order)
SELECT 'rec_lablabi_test', v.ingredient_id, v.quantity, v.unit, v.optional, v.sort_order FROM (
  SELECT 'ing_chickpeas' ingredient_id, 300 quantity, 'g' unit, 0 optional, 1 sort_order UNION ALL
  SELECT 'ing_bread', 2, 'piece', 0, 2 UNION ALL
  SELECT 'ing_garlic', 3, 'clove', 0, 3 UNION ALL
  SELECT 'ing_harissa', 1, 'tbsp', 0, 4 UNION ALL
  SELECT 'ing_cumin', 1, 'tsp', 0, 5 UNION ALL
  SELECT 'ing_olive_oil', 2, 'tbsp', 0, 6 UNION ALL
  SELECT 'ing_lemon', 1, 'piece', 0, 7 UNION ALL
  SELECT 'ing_salt', 1, 'tsp', 0, 8 UNION ALL
  SELECT 'ing_water', 1000, 'ml', 0, 9
) v WHERE NOT EXISTS (
  SELECT 1 FROM recipe_ingredients ri WHERE ri.recipe_id='rec_lablabi_test' AND ri.ingredient_id=v.ingredient_id
);

-- Slata mechouia
INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit, is_optional, sort_order)
SELECT 'rec_slata_mechouia_test', v.ingredient_id, v.quantity, v.unit, v.optional, v.sort_order FROM (
  SELECT 'ing_tomato' ingredient_id, 3 quantity, 'piece' unit, 0 optional, 1 sort_order UNION ALL
  SELECT 'ing_pepper', 3, 'piece', 0, 2 UNION ALL
  SELECT 'ing_onion', 1, 'piece', 0, 3 UNION ALL
  SELECT 'ing_garlic', 2, 'clove', 0, 4 UNION ALL
  SELECT 'ing_olive_oil', 2, 'tbsp', 0, 5 UNION ALL
  SELECT 'ing_lemon', 1, 'piece', 0, 6 UNION ALL
  SELECT 'ing_tuna', 100, 'g', 1, 7 UNION ALL
  SELECT 'ing_egg', 2, 'piece', 1, 8 UNION ALL
  SELECT 'ing_salt', 1, 'tsp', 0, 9
) v WHERE NOT EXISTS (
  SELECT 1 FROM recipe_ingredients ri WHERE ri.recipe_id='rec_slata_mechouia_test' AND ri.ingredient_id=v.ingredient_id
);

-- Tunisian vegetable couscous
INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit, is_optional, sort_order)
SELECT 'rec_couscous_legumes_test', v.ingredient_id, v.quantity, v.unit, v.optional, v.sort_order FROM (
  SELECT 'ing_couscous' ingredient_id, 350 quantity, 'g' unit, 0 optional, 1 sort_order UNION ALL
  SELECT 'ing_chickpeas', 150, 'g', 0, 2 UNION ALL
  SELECT 'ing_carrot', 2, 'piece', 0, 3 UNION ALL
  SELECT 'ing_turnip', 2, 'piece', 0, 4 UNION ALL
  SELECT 'ing_potato', 2, 'piece', 0, 5 UNION ALL
  SELECT 'ing_onion', 1, 'piece', 0, 6 UNION ALL
  SELECT 'ing_tomato_paste', 2, 'tbsp', 0, 7 UNION ALL
  SELECT 'ing_harissa', 1, 'tbsp', 0, 8 UNION ALL
  SELECT 'ing_olive_oil', 2, 'tbsp', 0, 9 UNION ALL
  SELECT 'ing_coriander', 1, 'tsp', 0, 10 UNION ALL
  SELECT 'ing_salt', 1, 'tsp', 0, 11 UNION ALL
  SELECT 'ing_water', 900, 'ml', 0, 12
) v WHERE NOT EXISTS (
  SELECT 1 FROM recipe_ingredients ri WHERE ri.recipe_id='rec_couscous_legumes_test' AND ri.ingredient_id=v.ingredient_id
);

-- Lentil chorba
INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit, is_optional, sort_order)
SELECT 'rec_chorba_lentilles_test', v.ingredient_id, v.quantity, v.unit, v.optional, v.sort_order FROM (
  SELECT 'ing_lentils' ingredient_id, 250 quantity, 'g' unit, 0 optional, 1 sort_order UNION ALL
  SELECT 'ing_onion', 1, 'piece', 0, 2 UNION ALL
  SELECT 'ing_garlic', 2, 'clove', 0, 3 UNION ALL
  SELECT 'ing_tomato_paste', 2, 'tbsp', 0, 4 UNION ALL
  SELECT 'ing_celery', 1, 'piece', 0, 5 UNION ALL
  SELECT 'ing_harissa', 1, 'tbsp', 0, 6 UNION ALL
  SELECT 'ing_cumin', 1, 'tsp', 0, 7 UNION ALL
  SELECT 'ing_caraway', 0.5, 'tsp', 0, 8 UNION ALL
  SELECT 'ing_olive_oil', 2, 'tbsp', 0, 9 UNION ALL
  SELECT 'ing_salt', 1, 'tsp', 0, 10 UNION ALL
  SELECT 'ing_water', 1200, 'ml', 0, 11
) v WHERE NOT EXISTS (
  SELECT 1 FROM recipe_ingredients ri WHERE ri.recipe_id='rec_chorba_lentilles_test' AND ri.ingredient_id=v.ingredient_id
);

-- Tunisian tajine
INSERT INTO recipe_ingredients (recipe_id, ingredient_id, quantity, unit, is_optional, sort_order)
SELECT 'rec_tajine_tunisien_test', v.ingredient_id, v.quantity, v.unit, v.optional, v.sort_order FROM (
  SELECT 'ing_egg' ingredient_id, 6 quantity, 'piece' unit, 0 optional, 1 sort_order UNION ALL
  SELECT 'ing_potato', 2, 'piece', 0, 2 UNION ALL
  SELECT 'ing_tuna', 150, 'g', 0, 3 UNION ALL
  SELECT 'ing_parsley', 0.5, 'bunch', 0, 4 UNION ALL
  SELECT 'ing_onion', 1, 'piece', 0, 5 UNION ALL
  SELECT 'ing_black_pepper', 0.5, 'tsp', 0, 6 UNION ALL
  SELECT 'ing_olive_oil', 1, 'tbsp', 0, 7 UNION ALL
  SELECT 'ing_salt', 0.5, 'tsp', 0, 8
) v WHERE NOT EXISTS (
  SELECT 1 FROM recipe_ingredients ri WHERE ri.recipe_id='rec_tajine_tunisien_test' AND ri.ingredient_id=v.ingredient_id
);

INSERT OR IGNORE INTO recipe_steps (recipe_id, step_number, instruction_ar, instruction_fr, duration_minutes) VALUES
('rec_lablabi_test', 1, 'إذا استُعمل الحمص الجاف، يُنقع ليلة كاملة ثم يُطهى حتى يطرى. يمكن استعمال الحمص المطبوخ لتقصير الوقت.', 'Si vous utilisez des pois chiches secs, faites-les tremper toute une nuit puis cuire jusqu’à ce qu’ils soient tendres. Des pois chiches déjà cuits permettent de gagner du temps.', 25),
('rec_lablabi_test', 2, 'يُسخّن الحمص مع ماء الطهي والثوم والكمون والملح والهريسة حتى يصبح المرق ساخناً ونكهته متجانسة.', 'Faites chauffer les pois chiches avec leur eau de cuisson, l’ail, le cumin, le sel et la harissa pour obtenir un bouillon bien chaud et parfumé.', 8),
('rec_lablabi_test', 3, 'يُقطّع الخبز في الأطباق، ثم يُسكب فوقه الحمص والمرق ويُضاف زيت الزيتون وعصير الليمون.', 'Coupez le pain dans les bols, ajoutez les pois chiches et le bouillon, puis terminez avec l’huile d’olive et le jus de citron.', 2),
('rec_slata_mechouia_test', 1, 'تُشوى الطماطم والفلفل والبصل والثوم في الفرن أو على الشواية مع التقليب حتى تسوّد القشرة وتلين الخضروات.', 'Faites griller les tomates, les poivrons, l’oignon et l’ail au four ou sur un gril, en les retournant jusqu’à ce que la peau noircisse et que les légumes soient tendres.', 15),
('rec_slata_mechouia_test', 2, 'تُترك الخضروات لتبرد قليلاً، ثم تُزال القشرة المحروقة ويُهرس اللب خشناً بالسكين أو بالشوكة.', 'Laissez tiédir les légumes, retirez les peaux brûlées puis hachez ou écrasez grossièrement la chair.', 5),
('rec_slata_mechouia_test', 3, 'تُتبّل السلطة بزيت الزيتون والملح وعصير الليمون. يمكن تزيينها بالتونة والبيض المسلوق عند التقديم.', 'Assaisonnez avec l’huile d’olive, le sel et le jus de citron. Ajoutez éventuellement le thon et les œufs durs au moment de servir.', 2),
('rec_couscous_legumes_test', 1, 'يُحمّص البصل في زيت الزيتون، ثم يُضاف معجون الطماطم والهريسة والكزبرة والملح وقليل من الماء.', 'Faites revenir l’oignon dans l’huile d’olive, puis ajoutez le concentré de tomate, la harissa, la coriandre, le sel et un peu d’eau.', 5),
('rec_couscous_legumes_test', 2, 'يُضاف الحمص والماء ويُترك المرق يغلي، ثم تُضاف الخضروات حسب مدة نضجها حتى تصبح طرية دون أن تتفتت.', 'Ajoutez les pois chiches et l’eau. Portez à ébullition, puis ajoutez les légumes selon leur temps de cuisson jusqu’à ce qu’ils soient tendres sans se défaire.', 30),
('rec_couscous_legumes_test', 3, 'يُحضّر الكسكسي بالبخار أو حسب تعليمات العبوة، ثم يُفرك بقليل من زيت الزيتون ويُسقى بالمرق.', 'Faites cuire le couscous à la vapeur ou selon les instructions du paquet, égrenez-le avec un peu d’huile d’olive puis servez avec le bouillon et les légumes.', 10),
('rec_chorba_lentilles_test', 1, 'يُفرم البصل والثوم والكرافس، ثم تُقلى في زيت الزيتون لبضع دقائق.', 'Hachez l’oignon, l’ail et le céleri, puis faites-les revenir quelques minutes dans l’huile d’olive.', 5),
('rec_chorba_lentilles_test', 2, 'يُضاف معجون الطماطم والهريسة والكمون والكروية والعدس والملح والماء، ثم يُحرّك الخليط جيداً.', 'Ajoutez le concentré de tomate, la harissa, le cumin, le carvi, les lentilles, le sel et l’eau. Mélangez bien.', 3),
('rec_chorba_lentilles_test', 3, 'تُطهى الشربة على نار هادئة حتى يطرى العدس ويثخن المرق، مع إضافة الماء إذا لزم الأمر.', 'Laissez mijoter jusqu’à ce que les lentilles soient tendres et que la soupe épaississe. Ajoutez un peu d’eau si nécessaire.', 27),
('rec_tajine_tunisien_test', 1, 'تُسلق البطاطا حتى تطرى ثم تُقطّع مكعبات. يُصفّى التون ويُفرم البصل والمعدنوس.', 'Faites cuire les pommes de terre jusqu’à ce qu’elles soient tendres, puis coupez-les en dés. Égouttez le thon et hachez l’oignon et le persil.', 12),
('rec_tajine_tunisien_test', 2, 'تُخفق البيوض مع الملح والفلفل الأسود، ثم تُضاف البطاطا والتونة والبصل والمعدنوس.', 'Battez les œufs avec le sel et le poivre, puis incorporez les pommes de terre, le thon, l’oignon et le persil.', 5),
('rec_tajine_tunisien_test', 3, 'يُسكب الخليط في صينية مدهونة بزيت الزيتون ويُخبز في فرن مسخّن على 180 درجة حتى يتماسك ويتحمّر سطحه.', 'Versez le mélange dans un plat huilé et faites cuire au four préchauffé à 180 °C jusqu’à ce que le tajine soit pris et doré.', 25);

-- Add image-review jobs only when the admin explicitly starts them.
