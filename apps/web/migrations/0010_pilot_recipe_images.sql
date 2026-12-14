-- Attach the reviewed Commons photographs to the Tunisian recipe pilot.
-- Uses the existing recipes.image_reference, image_source, and image_license columns.
-- Image files must be committed under apps/web/public before this migration is applied.
UPDATE recipes
SET
  image_reference = '/images/recipes/rec_brik_thon-960.webp',
  image_source = 'https://commons.wikimedia.org/wiki/File:Brika_tunisia.jpg',
  image_license = 'CC BY-SA 4.0'
WHERE id = 'rec_brik_thon';

UPDATE recipes
SET
  image_reference = '/images/recipes/rec_ojja_simple-960.webp',
  image_source = 'https://commons.wikimedia.org/wiki/File:Tunisian_Ojja.jpg',
  image_license = 'CC BY 4.0'
WHERE id = 'rec_ojja_simple';

UPDATE recipes
SET
  image_reference = '/images/recipes/rec_makrouna_harissa_ton-960.webp',
  image_source = 'https://commons.wikimedia.org/wiki/File:Pate_tunisienne.jpg',
  image_license = 'CC BY-SA 4.0'
WHERE id = 'rec_makrouna_harissa_ton';
