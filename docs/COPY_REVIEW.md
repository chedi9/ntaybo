# FR / AR copy for native-speaker review

Generated from the source files, so it matches what ships. Scope: screens added in the redesign
(tabs, planner, shopping list) plus the main screens. Please mark each row OK / change, and give the corrected text.

Reviewer notes to check specifically:
- Arabic register: the UI uses light Tunisian dialect (e.g. "شنوّة باش", "دق", "جمعتي"). Is that the intended voice everywhere, or should some strings be MSA?
- Plurals and counters in Arabic (2 / 3-10 / 11+) in the "n meals / n people" strings.
- Units: "غ / كغ / مل / ل / حبة / ملعقة كبيرة / فص / حزمة / رشّة".
- Dialect spellings of ingredient names are not here (they come from the ingredients table).


## Main screens + tabs (`main.tsx`)

| Key | Français | العربية | Verdict / correction |
|---|---|---|---|
| `skip` | Aller au contenu | انتقل إلى المحتوى | |
| `min` | min | دق | |
| `navLabel` | Navigation principale | التنقّل الرئيسي | |
| `tabRecipes` | Recettes | الوصفات | |
| `tabPlanner` | Planificateur | المخطّط | |
| `tabShopping` | Courses | المشتريات | |
| `langSwitch` | عربي | FR | |
| `langSwitchLabel` | Passer en arabe | التبديل إلى الفرنسية | |
| `signIn` | Se connecter | تسجيل الدخول | |
| `eyebrow` | Ton assistant cuisine, version tunisienne | مساعدك في المطبخ، على الطريقة التونسية | |
| `heroTitle1` | Qu'est-ce qu'on | شنوّة باش | |
| `heroTitleEm` | cuisine | نطيبو | |
| `heroTitle2` | aujourd'hui ? | اليوم؟ | |
| `heroText` | Écris ce que tu as dans ta cuisine, en français ou en arabe. On vérifie ensemble les ingrédients avant de chercher. | اكتب المكوّنات اللي عندك في الكوجينة بالعربي ولا بالفرنسي، ونثبّتو مع بعضنا قبل ما نطلّعو الوصفات. | |
| `howSteps.0` | Écris ce que tu as | اكتب شنوّة عندك | |
| `howSteps.1` | Confirme les ingrédients | ثبّت المكوّنات | |
| `howSteps.2` | Choisis une recette | اختار وصفة | |
| `ingredientsLabel` | Mes ingrédients | مكوّناتي | |
| `placeholder` | Ex. J'ai des pommes de terre, des œufs et un peu de harissa… | مثال: عندي بطاطا وعظم وشوية هريسة… | |
| `analyzing` | Analyse… | جاري التحليل… | |
| `findRecipes` | Trouver mes recettes | ابحث عن الوصفات | |
| `apiError` | Impossible de contacter l'API. Réessaie dans un instant. | تعذّر الاتصال بالخادم. حاول مرة أخرى بعد لحظة. | |
| `matchError` | La recherche de recettes a échoué. Réessaie dans un instant. | تعذّر البحث عن الوصفات. حاول مرة أخرى. | |
| `recipeError` | Impossible de charger cette recette. | تعذّر تحميل هذه الوصفة. | |
| `stepWord` | Étape | المرحلة | |
| `confirmTitle` | On a bien compris ? | فهمناك بالصحيح؟ | |
| `selectedCount` | 3 sélectionnés  ⟨sample args: 3⟩ | 3 مختار  ⟨sample args: 3⟩ | |
| `confirmIntro` | Décoche ce qui ne correspond pas, puis lance la recherche. | انحي اللي ما عندكش، وبعدها ابدأ البحث. | |
| `searching` | Recherche… | جاري البحث… | |
| `seeRecipes` | Voir les recettes | عرض الوصفات | |
| `resultsEyebrow` | Résultats | النتائج | |
| `resultsTitle` | Ce que tu peux cuisiner | شنوّة تنجم تطيّب | |
| `editIngredients` | Modifier mes ingrédients | تعديل المكوّنات | |
| `emptyTitle` | Pas encore de recette | ما فمّاش وصفة حالياً | |
| `emptyText` | Essaie d'ajouter un ingrédient ou d'écrire une description différente. | جرّب تزيد مكوّن ولا تكتب وصف مختلف. | |
| `cookNow` | Tu peux cuisiner maintenant | تنجم تطيّب توّا | |
| `almostReady` | Presque prêt | قريب برشا | |
| `coverage` | 3 % des ingrédients  ⟨sample args: 3⟩ | 3% من المكوّنات  ⟨sample args: 3⟩ | |
| `discoverEyebrow` | À découvrir | اكتشف | |
| `discoverTitle` | Selon ton envie | حسب ذوقك | |
| `categories.0` | Rapide | سريع | |
| `categories.1` | Tunisien | تونسي | |
| `categories.2` | Petit budget | اقتصادي | |
| `categories.3` | Desserts | حلويات | |
| `categorySlugs.0` | quick_meals | quick_meals | |
| `categorySlugs.1` | traditional | traditional | |
| `categorySlugs.2` | budget_friendly | budget_friendly | |
| `categorySlugs.3` | desserts | desserts | |
| `allergenLabel` | Exclure des allergènes | استبعاد الحساسية | |
| `allergens.0` | [object Object] | [object Object] | |
| `allergens.1` | [object Object] | [object Object] | |
| `allergens.2` | [object Object] | [object Object] | |
| `allergens.3` | [object Object] | [object Object] | |
| `addIngredientLabel` | Ajouter un ingrédient | زيد مكوّن | |
| `addIngredientPlaceholder` | Ex. poivron | مثال: فلفل | |
| `addIngredientBtn` | Ajouter | إضافة | |
| `easy` | Facile | سهل | |
| `medium` | Moyen | متوسط | |
| `hard` | Difficile | صعب | |
| `toAdd` | À ajouter : | ناقصك: | |
| `servings` | portions | حصص | |
| `viewRecipe` | Voir la recette | شوف الوصفة | |
| `backResults` | Retour aux résultats | الرجوع للنتائج | |
| `verifiedRecipe` | Recette vérifiée | وصفة مراجعة | |
| `ingredientsHeading` | Ingrédients | المكوّنات | |
| `prepHeading` | Préparation | طريقة التحضير | |
| `optional` | optionnel | اختياري | |
| `approxMin` | Environ 3 min  ⟨sample args: 3⟩ | حوالي 3 دق  ⟨sample args: 3⟩ | |
| `cookModeEyebrow` | Mode cuisine | وضع الطبخ | |
| `cookModeTitle` | On cuisine ensemble, étape par étape. | نطيبو مع بعضنا، خطوة بخطوة. | |
| `cookModeText` | Garde l'écran ouvert et avance à ton rythme. | خلّي الشاشة محلولة وامشي على راحتك. | |
| `startCooking` | Commencer à cuisiner | ابدأ الطبخ | |
| `videoAvailable` | Vidéo disponible : | فيديو متوفّر: | |
| `watchVideo` | Voir la vidéo | مشاهدة الفيديو | |
| `exitCooking` | Quitter le mode cuisine | الخروج من وضع الطبخ | |
| `timerHint` | Environ 3 minutes  ⟨sample args: 3⟩ | حوالي 3 دقائق  ⟨sample args: 3⟩ | |
| `prevStep` | Précédente | السابقة | |
| `nextStep` | Étape suivante | الخطوة التالية | |
| `finishRecipe` | Terminer la recette | إتمام الوصفة | |
| `footerNote` | Prix estimés, à titre indicatif. | الأسعار تقديرية، للإرشاد فقط. | |

## Planner (`Planner.tsx`)

| Key | Français | العربية | Verdict / correction |
|---|---|---|---|
| `eyebrow` | Planificateur | المخطّط | |
| `title` | Ma semaine | جمعتي | |
| `intro` | Organise tes repas du lundi au dimanche. Change un repas sans toucher au reste. | نظّم أكلاتك من الاثنين للأحد. بدّل أكلة وحدة من غير ما تلمس الباقي. | |
| `household` | Foyer | العايلة | |
| `householdOptions.1` | Seul(e) | وحدي | |
| `householdOptions.2` | Couple | زوز | |
| `householdOptions.4` | Famille | عايلة | |
| `servingsPerMeal` | 3 portions par repas  ⟨sample args: 3⟩ | 3 حصص في الأكلة  ⟨sample args: 3⟩ | |
| `budgetLabel` | Budget de la semaine (TND) | ميزانية الجمعة (دينار) | |
| `budgetHint` | Facultatif | اختياري | |
| `meals.breakfast` | Petit-déjeuner | فطور | |
| `meals.lunch` | Déjeuner | غداء | |
| `meals.dinner` | Dîner | عشاء | |
| `add` | Ajouter | زيد | |
| `change` | Changer | بدّل | |
| `remove` | Retirer | انحّي | |
| `unavailable` | Recette indisponible | الوصفة غير متوفّرة | |
| `plannedCount` | 3 / 21 repas planifiés  ⟨sample args: 3⟩ | 3 / 21 أكلة مبرمجة  ⟨sample args: 3⟩ | |
| `estimateTotal` | Coût estimé de la semaine | الكلفة التقديرية للجمعة | |
| `partial` | Total partiel : 3 repas sans estimation.  ⟨sample args: 3⟩ | المجموع ناقص: 3 أكلات بلا تقدير.  ⟨sample args: 3⟩ | |
| `noMeals` | Ajoute un premier repas pour voir une estimation. | زيد أكلة أولى باش تشوف التقدير. | |
| `remaining` | Il reste ≈ 3 TND sur ton budget  ⟨sample args: 3⟩ | باقي لك تقريباً 3 دينار من الميزانية  ⟨sample args: 3⟩ | |
| `over` | Dépassement d'environ 3 TND  ⟨sample args: 3⟩ | تعدّيت الميزانية بحوالي 3 دينار  ⟨sample args: 3⟩ | |
| `assumptions` | Estimations indicatives : coût d'une recette × portions du foyer ÷ portions de la recette, d'après des prix moyens. Les prix réels varient. | تقديرات للإرشاد فقط: كلفة الوصفة × حصص العايلة ÷ حصص الوصفة، على أساس أسعار متوسّطة. الأسعار الحقيقية تتبدّل. | |
| `clear` | Vider la semaine | فرّغ الجمعة | |
| `clearConfirm` | Confirmer : tout effacer ? | تأكيد: نمسح الكل؟ | |
| `pickerTitle` | Choisir une recette | اختار وصفة | |
| `pickerFor` | Lundi · Déjeuner  ⟨sample args: Lundi, Déjeuner⟩ | Lundi · Déjeuner  ⟨sample args: Lundi, Déjeuner⟩ | |
| `search` | Rechercher une recette | ابحث عن وصفة | |
| `close` | Fermer | إغلاق | |
| `loading` | Chargement des recettes… | جاري تحميل الوصفات… | |
| `loadError` | Impossible de charger les recettes. Vérifie ta connexion puis réessaie. | تعذّر تحميل الوصفات. تثبّت من الاتصال وعاود. | |
| `retry` | Réessayer | عاود | |
| `noResults` | Aucune recette ne correspond. | ما فمّا حتى وصفة مطابقة. | |
| `selected` | Choisie | مختارة | |
| `min` | min | دق | |
| `dayCost` | Jour | اليوم | |
| `addLabel` | Ajouter : Lundi, Déjeuner  ⟨sample args: Lundi, Déjeuner⟩ | زيد: Lundi، Déjeuner  ⟨sample args: Lundi, Déjeuner⟩ | |
| `changeLabel` | Changer Chakchouka (Déjeuner, Lundi)  ⟨sample args: Chakchouka, Déjeuner, Lundi⟩ | بدّل Chakchouka (Déjeuner، Lundi)  ⟨sample args: Chakchouka, Déjeuner, Lundi⟩ | |
| `removeLabel` | Retirer Chakchouka (Déjeuner, Lundi)  ⟨sample args: Chakchouka, Déjeuner, Lundi⟩ | انحّي Chakchouka (Déjeuner، Lundi)  ⟨sample args: Chakchouka, Déjeuner, Lundi⟩ | |
| `locale` | fr-FR | ar-TN | |

## Shopping list (`Shopping.tsx`)

| Key | Français | العربية | Verdict / correction |
|---|---|---|---|
| `title` | Liste de courses | قائمة الشراء | |
| `intro` | Calculée à partir de ton planning, pour le nombre de personnes choisi. Coche ce que tu as déjà. | محسوبة من جمعتك على حسب عدد الأشخاص. حدّد اللي عندك في الدار. | |
| `loading` | Calcul de la liste… | نحسبو في القائمة… | |
| `loadError` | Impossible de charger les recettes du planning. | ما نجّمناش نحمّلو وصفات المخطّط. | |
| `retry` | Réessayer | عاود جرّب | |
| `emptyTitle` | Rien à acheter pour l'instant | ما عندك شي تشريه توّا | |
| `emptyBody` | Ajoute des repas dans le planificateur et la liste se remplit toute seule. | زيد أكلات في المخطّط والقائمة تتعمّر وحدها. | |
| `goPlanner` | Ouvrir le planificateur | ادخل للمخطّط | |
| `forPeople` | Pour 3 personnes  ⟨sample args: 3⟩ | لـ 3 أشخاص  ⟨sample args: 3⟩ | |
| `meals` | 3 repas planifiés  ⟨sample args: 3⟩ | 3 أكلات مبرمجة  ⟨sample args: 3⟩ | |
| `progress` | Lundi sur Déjeuner cochés  ⟨sample args: Lundi, Déjeuner⟩ | Lundi من Déjeuner محدّدة  ⟨sample args: Lundi, Déjeuner⟩ | |
| `optional` | Inclure les ingrédients optionnels | زيد المكوّنات الاختيارية | |
| `pantry` | Basique | أساسي | |
| `optionalTag` | Optionnel | اختياري | |
| `have` | Je l'ai | عندي | |
| `haveLabel` | J'ai déjà 3 à la maison  ⟨sample args: 3⟩ | عندي 3 في الدار  ⟨sample args: 3⟩ | |
| `haveTitle` | Déjà à la maison (3)  ⟨sample args: 3⟩ | عندي في الدار (3)  ⟨sample args: 3⟩ | |
| `haveHint` | Ces articles ne sont ni comptés ni copiés. Ils restent mémorisés d'une semaine à l'autre. | هذي المواد ما تتحسبش وما تتنسخش، وتبقى محفوظة من جمعة لجمعة. | |
| `need` | Remettre | رجّعها | |
| `needLabel` | Remettre 3 dans la liste  ⟨sample args: 3⟩ | رجّع 3 للقائمة  ⟨sample args: 3⟩ | |
| `skipped` | 3 repas du planning n'ont pas pu être chargés et ne sont pas comptés.  ⟨sample args: 3⟩ | ما نجّمناش نحمّلو 3 أكلات من المخطّط وما تحسبوش.  ⟨sample args: 3⟩ | |
| `manualTitle` | Ajouts manuels | إضافات يدوية | |
| `manualLabel` | Ajouter un article | زيد حاجة | |
| `manualPlaceholder` | Ex. : pain, détergent… | مثلاً: خبز، صابون… | |
| `add` | Ajouter | زيد | |
| `remove` | Retirer 3  ⟨sample args: 3⟩ | حذف 3  ⟨sample args: 3⟩ | |
| `copy` | Copier la liste | انسخ القائمة | |
| `copied` | Liste copiée. | القائمة تنسخت. | |
| `copyFailed` | Copie impossible sur cet appareil. | ما نجّمناش ننسخو على هذا الجهاز. | |
| `share` | Partager | مشاركة | |
| `uncheckAll` | Tout décocher | امسح كل التحديد | |
| `noPrice` | Les prix par article ne sont pas disponibles : aucun total n'est affiché pour la liste. | ما عندناش أسعار المواد، لهذا ما نعرضوش مجموع للقائمة. | |
| `header` | Ntaybo — Liste de courses | نطيبو — قائمة الشراء | |

## Shopping units (`shopping.ts`)

| Key | Français | العربية | Verdict / correction |
|---|---|---|---|
| `g` | g | غ | |
| `kg` | kg | كغ | |
| `ml` | ml | مل | |
| `l` | l | ل | |
| `piece` | pcs | حبة | |
| `tbsp` | c. à soupe | ملعقة كبيرة | |
| `tsp` | c. à café | ملعقة صغيرة | |
| `bunch` | botte | حزمة | |
| `clove` | gousse | فص | |
| `pinch` | pincée | رشّة | |

## Shopping categories (`shopping.ts`)

| Key | Français | العربية | Verdict / correction |
|---|---|---|---|
| `vegetables` | Légumes | خضر | |
| `fruits` | Fruits | غلال | |
| `meat` | Viandes | لحوم | |
| `fish` | Poissons | حوت | |
| `seafood` | Fruits de mer | مأكولات بحرية | |
| `dairy_eggs` | Produits laitiers et œufs | ألبان وبيض | |
| `grains` | Céréales et pâtes | حبوب وعجين | |
| `legumes` | Légumineuses | قطاني | |
| `nuts` | Fruits secs | غلال جافة | |
| `spices` | Épices | بهارات | |
| `sauces` | Sauces et condiments | صلصات وتوابل | |
| `pantry` | Épicerie | مواد غذائية | |
| `alcohol` | Boissons alcoolisées | مشروبات كحولية | |
| `other` | Autres | أخرى | |
