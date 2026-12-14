-- Keep broad cuisine labels separate from a confidently known country of origin.
ALTER TABLE recipes ADD COLUMN origin_country TEXT;

-- The approved Tunisian seed recipes explicitly identify Tunisia; broad labels
-- such as Mediterranean are not enough evidence to assign a country.
UPDATE recipes
SET origin_country = 'Tunisia'
WHERE LOWER(cuisine) = 'tunisian';
