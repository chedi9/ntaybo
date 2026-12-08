#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Multilingual, conservative allergen pre-screen. Reports only; no source/DB writes."""
from __future__ import annotations
import argparse, csv, json, re, time, unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "kitchen-data-factory" / "data" / "ingredients" / "tunisian_ingredients_expanded.json"
OUT = ROOT / "kitchen-data-factory" / "reviews" / "auto_screen"

# Phrase dictionaries cover common English, French and Arabic ingredient terms.
# Matches are candidates; context and actual product labels still need verification.
TERMS = {
 "gluten": ["wheat","wheat flour","durum","durum wheat","semolina","barley","rye","spelt","couscous","pasta","breadcrumbs","bread","flour","blé","farine de blé","semoule","orge","seigle","épeautre","couscous","pâtes","chapelure","pain","قمح","دقيق","فرينة","سميد","كسكسي","مقرونة","خبز"],
 "crustaceans": ["shrimp","prawn","crab","crayfish","lobster","crevette","crevettes","crabe","écrevisse","langouste","langoustine","جمبري","قمرون","كروفيت","سرطان البحر"],
 "eggs": ["egg","eggs","egg yolk","egg white","oeuf","oeufs","œuf","œufs","بيض","عظم","عظمة"],
 "fish": ["fish","tuna","salmon","sardine","anchovy","cod","trout","mackerel","tilapia","poisson","thon","saumon","sardine","anchois","morue","truite","سمك","تن","تونة","سردينة","سردين"],
 "peanuts": ["peanut","peanuts","groundnut","groundnuts","arachide","arachides","cacahuète","cacahuètes","cacahuete","cacahuetes","فول سوداني","كاوكاو","كاكاوية"],
 "soybeans": ["soy","soya","soybean","soybeans","soy sauce","tofu","soja","fève de soja","fèves de soja","sauce soja","فول الصويا","صويا"],
 "dairy": ["milk","cow milk","goat milk","cheese","butter","cream","yogurt","yoghurt","whey","casein","lactose","lait","fromage","beurre","crème","yaourt","petit lait","caséine","حليب","لبن","جبن","زبدة","قشطة","مصل اللبن"],
 "nuts": ["almond","almonds","walnut","walnuts","hazelnut","hazelnuts","pistachio","pistachios","cashew","cashews","pecan","pecans","macadamia","brazil nut","brazil nuts","amande","amandes","noix","noisette","noisettes","pistache","pistaches","noix de cajou","noix de pécan","لوز","جوز","بندق","فستق","كاجو"],
 "celery": ["celery","celeri","céleri","celeriac","céleri-rave","sellerie","كرفس"],
 "mustard": ["mustard","mustard seed","moutarde","graines de moutarde","خردل"],
 "sesame": ["sesame","sesame seed","tahini","tahina","sesame paste","sésame","graines de sésame","tahin","طحينة","سمسم","جلجلان"],
 "sulphites": ["sulphite","sulphites","sulfite","sulfites","sulfur dioxide","sulphur dioxide","dioxyde de soufre","anhydride sulfureux","e220","e221","e222","e223","e224","e225","e226","e227","e228","كبريتيت","ثاني أكسيد الكبريت"],
 "lupin": ["lupin","lupine","lupin flour","lupin flour","lupin bean","lupin beans","lupin","farine de lupin","lupin jaune","ترمس"],
 "molluscs": ["mussel","mussels","clam","clams","oyster","oysters","squid","octopus","scallop","snail","escargot","moule","moules","palourde","palourdes","huître","huîtres","calamar","calamars","poulpe","coquille saint-jacques","escargot","بلح البحر","محار","حبار","أخطبوط","حلزون"],
}
# Known direct identities supplement alias matching where aliases are abbreviated or slang.
IDENTITY = {
 "ing_egg":["eggs"],"ing_egg_yolk":["eggs"],"ing_egg_white":["eggs"],"ing_mayonnaise":["eggs"],
 "ing_milk":["dairy"],"ing_sour_milk":["dairy"],"ing_cream":["dairy"],"ing_sour_cream":["dairy"],
 "ing_butter":["dairy"],"ing_clarified_butter":["dairy"],"ing_cheese":["dairy"],"ing_parmesan":["dairy"],"ing_buttermilk":["dairy"],
 "ing_pasta":["gluten"],"ing_couscous":["gluten"],"ing_malsouka":["gluten"],"ing_flour":["gluten"],
 "ing_breadcrumbs":["gluten"],"ing_bread":["gluten"],"ing_rusks":["gluten"],"ing_puff_pastry":["gluten"],"ing_semolina":["gluten"],
 "ing_tuna":["fish"],"ing_salmon":["fish"],"ing_pike":["fish"],"ing_anchovy":["fish"],"ing_isinglass":["fish"],
 "ing_fish_broth":["fish"],"ing_sardine":["fish"],"ing_cod":["fish"],"ing_eel":["fish"],"ing_carp":["fish"],"ing_trout":["fish"],
 "ing_oyster":["molluscs"],"ing_clam":["molluscs"],"ing_crayfish":["crustaceans"],"ing_lobster":["crustaceans"],
 "ing_almond":["nuts"],"ing_bitter_almond":["nuts"],"ing_walnut":["nuts"],"ing_pine_nuts":["nuts"],"ing_chestnut":["nuts"],"ing_pistachio":["nuts"],
 "ing_mustard":["mustard"],"ing_mustard_seed":["mustard"],"ing_celery":["celery"],"ing_celery_seed":["celery"],
}
LABEL_CHECKS = {
 "ing_margarine":"Commercial formulation may include milk, soy or other allergens; inspect label.",
 "ing_chocolate":"May contain milk, soy lecithin, peanuts or tree nuts depending on product.",
 "ing_broth":"Commercial stock may contain celery, gluten, soy, milk or other allergens.",
 "ing_beef_broth":"Commercial stock may contain celery, gluten, soy or other allergens.",
 "ing_meat_broth":"Commercial stock may contain celery, gluten, soy or other allergens.",
 "ing_chicken_broth":"Commercial stock may contain celery, gluten, soy or other allergens.",
 "ing_tomato_sauce":"Prepared sauce formulations vary; inspect full ingredient and precautionary label.",
 "ing_tomato_paste":"Check the actual product label and cross-contact statement.",
 "ing_harissa":"Prepared harissa formulations vary; inspect full label.",
 "ing_curry_powder":"Spice blends may contain mustard, celery, sesame or other ingredients.",
 "ing_yeast":"Commercial yeast may contain carriers or processing aids; check label.",
 "ing_baking_powder":"Formulations and anti-caking agents vary; check label.",
 "ing_vinegar":"Source and processing vary; check sulphite declaration and formulation.",
 "ing_wine_vinegar":"Sulphite presence and concentration require label or supplier evidence.",
 "ing_cider_vinegar":"Sulphite presence and concentration require label or supplier evidence.",
 "ing_tarragon_vinegar":"Sulphite presence and concentration require label or supplier evidence.",
 "ing_white_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_red_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_sherry":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_port_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_madeira":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_claret":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_oatmeal":"Oats are not wheat; gluten cross-contact depends on sourcing and processing.",
 "ing_oil":"Generic oil name does not identify source; clarify soybean, peanut or other oil.",
 "ing_syrup":"Generic syrup name does not identify source or formulation.",
 "ing_potato_flour":"Confirm pure potato flour/starch versus a blended product.",
}
GROUPS=list(TERMS)

def norm(s):
    s=unicodedata.normalize("NFKD",str(s or "")).casefold()
    s="".join(c for c in s if not unicodedata.combining(c))
    s=s.replace("ـ","").replace("أ","ا").replace("إ","ا").replace("آ","ا").replace("ى","ي")
    s=re.sub(r"[_\-]+"," ",s)
    return re.sub(r"\s+"," ",s).strip()

def has_phrase(text, phrase):
    # Unicode word boundaries avoid substring matches such as "oil" inside another word.
    p=re.escape(norm(phrase))
    return bool(re.search(r"(?<!\w)"+p+r"(?!\w)",text,flags=re.UNICODE))

def screen(item):
    iid=str(item["id"]); existing=set(item.get("allergens") or [])
    fields=[item.get("canonical_name",""),item.get("name_ar",""),item.get("name_fr","")]
    aliases=item.get("aliases") or []
    fields.extend(aliases if isinstance(aliases,list) else [])
    combined=" | ".join(str(x) for x in fields)
    normalized=norm(combined)
    found={}
    for group,phrases in TERMS.items():
        hits=[p for p in phrases if has_phrase(normalized,p)]
        if hits: found[group]=hits
    for group in IDENTITY.get(iid,[]): found.setdefault(group,[]).append("ingredient_id:"+iid)
    # Coconut milk is plant-based and must not be mislabeled as dairy.
    if any(has_phrase(normalized,p) for p in ["coconut milk","lait de coco","حليب جوز الهند","حليب الهند"]):
        if "dairy" in found:
            dairy_hits=found["dairy"]
            found["dairy"]=[h for h in dairy_hits if norm(h) not in {"milk","lait","حليب"}]
            if not found["dairy"]: del found["dairy"]
    candidate=set(existing)|set(found)
    checks=[]
    if iid in LABEL_CHECKS: checks.append(LABEL_CHECKS[iid])
    if found:
        outcome="identity_or_alias_match_candidate"; confidence="candidate_requires_confirmation"
        rationale="One or more allergen terms matched the ingredient ID, name, or alias; inspect matched evidence and product identity."
    elif checks:
        outcome="supplier_or_label_check"; confidence="not_assessed"
        rationale="Generic or processed ingredient identity cannot establish full composition."
    else:
        outcome="no_direct_term_match"; confidence="not_assessed"
        rationale="No dictionary term matched. This is not evidence of allergen absence."
    return {
      "ingredient_id":iid,"canonical_name":item.get("canonical_name",""),"name_ar":item.get("name_ar",""),
      "name_fr":item.get("name_fr",""),"aliases":" | ".join(aliases if isinstance(aliases,list) else []),
      "existing_catalogue_tags":"|".join(sorted(existing)),
      "automated_candidate_tags":"|".join(sorted(candidate)),
      "matched_allergen_terms":json.dumps(found,ensure_ascii=False,sort_keys=True),
      "screen_outcome":outcome,"confidence":confidence,"rationale":rationale,
      "label_or_expert_checks":" | ".join(checks),
      "review_status":"pending_human_or_source_verification","screen_engine":"ntaybo_multilingual_rules_v2"
    }

def progress(done,total,start):
    width=28; ratio=done/max(total,1); filled=int(width*ratio)
    elapsed=time.monotonic()-start; eta=(total-done)/(done/elapsed) if done and elapsed else 0
    print(f"\r      [{'#'*filled}{'-'*(width-filled)}] {ratio:6.1%} {done}/{total} ETA {eta:4.1f}s",end="",flush=True)

def main():
    ap=argparse.ArgumentParser(description="Generate multilingual allergen screening suggestions.")
    ap.add_argument("--source",type=Path,default=SOURCE); ap.add_argument("--output-dir",type=Path,default=OUT)
    args=ap.parse_args()
    print("="*68+"\nNTAYBO | MULTILINGUAL AUTOMATED ALLERGEN PRE-SCREEN v2\n"+"="*68)
    print("[1/4] Loading ingredient catalogue...")
    if not args.source.is_file(): print(f"ERROR: source not found: {args.source}"); return 2
    try: data=json.loads(args.source.read_text(encoding="utf-8-sig"))
    except Exception as exc: print(f"ERROR: invalid JSON: {exc}"); return 2
    if not isinstance(data,list) or any(not isinstance(x,dict) or not x.get("id") for x in data):
        print("ERROR: expected a list of ingredient objects with IDs."); return 2
    ids=[x["id"] for x in data]
    if len(ids)!=len(set(ids)): print("ERROR: duplicate ingredient IDs."); return 2
    print(f"      Loaded {len(data)} unique ingredients.")
    print("[2/4] Matching English, French, Arabic names and aliases...")
    rows=[]; start=time.monotonic()
    for i,item in enumerate(data,1): rows.append(screen(item)); progress(i,len(data),start)
    print("\n[3/4] Writing screening outputs...")
    args.output_dir.mkdir(parents=True,exist_ok=True)
    csv_path=args.output_dir/"ingredient_allergen_auto_screen.csv"
    json_path=args.output_dir/"ingredient_allergen_auto_screen_summary.json"
    md_path=args.output_dir/"INGREDIENT_ALLERGEN_AUTO_SCREEN_REPORT.md"
    with csv_path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(rows)
    outcomes=Counter(r["screen_outcome"] for r in rows)
    tag_counts=Counter(t for r in rows for t in r["automated_candidate_tags"].split("|") if t)
    matched_counts=Counter()
    for row in rows:
        for tag in json.loads(row["matched_allergen_terms"]): matched_counts[tag]+=1
    existing_counts=Counter(t for r in rows for t in r["existing_catalogue_tags"].split("|") if t)
    summary={"engine":"ntaybo_multilingual_rules_v2","generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "ingredient_count":len(rows),"outcomes":dict(outcomes),"candidate_tag_counts":dict(tag_counts),
      "matched_ingredient_counts":dict(matched_counts),"existing_catalogue_tag_counts":dict(existing_counts),
      "allergen_groups_without_named_identity_or_alias_match":[g for g in GROUPS if g not in matched_counts],
      "important_limit":"Candidates only. No ingredient is certified allergen-free or medically safe."}
    json_path.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report=["# Ntaybo Multilingual Ingredient Allergen Auto-Screen v2","",
      f"- Generated UTC: {summary['generated_at_utc']}",f"- Ingredients screened: **{len(rows)}**",
      "- Engine: ntaybo_multilingual_rules_v2","- Fields scanned: canonical English name, Arabic name, French name, aliases, and known ingredient-ID rules.","",
      "## Screening outcomes",""]+[f"- {k}: {v}" for k,v in sorted(outcomes.items())]
    report += ["","## Matched ingredient counts by allergen",""]+[f"- {k}: {v}" for k,v in sorted(matched_counts.items())]
    report += ["","## Groups without a name/alias match",""]+[f"- {g}" for g in summary["allergen_groups_without_named_identity_or_alias_match"]]
    report += ["","A missing match does not prove absence from compound products, branded products, recipes, or manufacturing cross-contact.",
      "","## Interpretation","","- Inspect matched_allergen_terms in each CSV row; it records the exact terms that triggered a candidate.",
      "- A match is a screening candidate, not proof of composition or concentration.",
      "- No match is not an allergen-free finding. Every row remains pending source verification.",
      "- Existing catalogue tags are carried forward but are not treated as independent evidence.",
      "- The tool does not modify the ingredient catalogue, review ledger, recipes, or live database.",""]
    md_path.write_text("\n".join(report),encoding="utf-8")
    print("[4/4] Summary")
    print(f"      Ingredients screened: {len(rows)}")
    for k,v in sorted(outcomes.items()): print(f"      {k}: {v}")
    print("      Matched ingredient counts:")
    for k,v in sorted(matched_counts.items()): print(f"        {k}: {v}")
    print(f"      CSV: {csv_path}\n      JSON: {json_path}\n      Report: {md_path}")
    print("DONE: multilingual candidate screening generated; source verification remains required.")
    return 0

if __name__=="__main__": raise SystemExit(main())
