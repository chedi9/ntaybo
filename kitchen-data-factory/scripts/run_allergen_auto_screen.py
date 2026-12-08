#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Conservative allergen pre-screen. Writes reports only; never changes source data or DB."""
from __future__ import annotations
import argparse, csv, json, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "kitchen-data-factory" / "data" / "ingredients" / "tunisian_ingredients_expanded.json"
OUT = ROOT / "kitchen-data-factory" / "reviews" / "auto_screen"

# Exact ingredient identities. This does not infer hidden ingredients in compound products.
IDENTITY = {
 "ing_egg":["eggs"],"ing_egg_yolk":["eggs"],"ing_egg_white":["eggs"],"ing_mayonnaise":["eggs"],
 "ing_milk":["dairy"],"ing_sour_milk":["dairy"],"ing_cream":["dairy"],"ing_sour_cream":["dairy"],
 "ing_butter":["dairy"],"ing_clarified_butter":["dairy"],"ing_cheese":["dairy"],"ing_parmesan":["dairy"],"ing_buttermilk":["dairy"],
 "ing_pasta":["gluten"],"ing_couscous":["gluten"],"ing_malsouka":["gluten"],"ing_flour":["gluten"],
 "ing_breadcrumbs":["gluten"],"ing_bread":["gluten"],"ing_rusks":["gluten"],"ing_puff_pastry":["gluten"],"ing_semolina":["gluten"],
 "ing_tuna":["fish"],"ing_salmon":["fish"],"ing_pike":["fish"],"ing_anchovy":["fish"],"ing_isinglass":["fish"],
 "ing_fish_broth":["fish"],"ing_sardine":["fish"],"ing_cod":["fish"],"ing_eel":["fish"],"ing_carp":["fish"],"ing_trout":["fish"],
 "ing_oyster":["molluscs"],"ing_clam":["molluscs"],"ing_crayfish":["crustaceans"],"ing_lobster":["crustaceans"],
 "ing_almond":["nuts"],"ing_bitter_almond":["nuts"],"ing_walnut":["nuts"],"ing_pine_nuts":["nuts"],
 "ing_chestnut":["nuts"],"ing_pistachio":["nuts"],"ing_mustard":["mustard"],"ing_mustard_seed":["mustard"],
 "ing_celery":["celery"],"ing_celery_seed":["celery"],
}
CHECKS = {
 "ing_margarine":"Formulations vary; may contain soy, milk or other allergens.",
 "ing_chocolate":"May contain milk, soy lecithin, peanuts or tree nuts depending on product.",
 "ing_broth":"Commercial stock may contain celery, gluten, soy, milk or other allergens.",
 "ing_beef_broth":"Commercial stock may contain celery, gluten, soy or other allergens.",
 "ing_meat_broth":"Commercial stock may contain celery, gluten, soy or other allergens.",
 "ing_chicken_broth":"Commercial stock may contain celery, gluten, soy or other allergens.",
 "ing_tomato_sauce":"Prepared sauce formulation varies; check full label.",
 "ing_tomato_paste":"Check actual product label and cross-contact statement.",
 "ing_harissa":"Prepared harissa formulations vary; check full label.",
 "ing_curry_powder":"Spice blends may contain mustard, celery, sesame or other ingredients.",
 "ing_yeast":"Commercial yeast may have carriers or processing aids; check label.",
 "ing_baking_powder":"Formulations and anti-caking agents vary; check label.",
 "ing_vinegar":"Source and processing vary; check sulphite declaration and formulation.",
 "ing_wine_vinegar":"Sulphite presence/concentration requires label or supplier evidence.",
 "ing_cider_vinegar":"Sulphite presence/concentration requires label or supplier evidence.",
 "ing_tarragon_vinegar":"Sulphite presence/concentration requires label or supplier evidence.",
 "ing_white_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_red_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_sherry":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_port_wine":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_madeira":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_claret":"Sulphites may be present; concentration requires label/supplier evidence.",
 "ing_gelatine":"Animal source varies; source must be identified.",
 "ing_oatmeal":"Oats are not wheat; gluten cross-contact depends on sourcing and processing.",
 "ing_potato_flour":"Confirm pure potato flour/starch versus a blended product.",
 "ing_syrup":"Generic name does not identify source or formulation.",
 "ing_oil":"Generic oil does not identify source; clarify whether soybean/peanut or another oil.",
}
GROUPS = ["gluten","crustaceans","eggs","fish","peanuts","soybeans","dairy","nuts","celery","mustard","sesame","sulphites","lupin","molluscs"]

def progress(done,total,start):
    width=28; ratio=done/max(total,1); filled=int(width*ratio)
    elapsed=time.monotonic()-start; eta=(total-done)/(done/elapsed) if done and elapsed else 0
    print(f"\r      [{'#'*filled}{'-'*(width-filled)}] {ratio:6.1%} {done}/{total} ETA {eta:4.1f}s",end="",flush=True)

def main():
    ap=argparse.ArgumentParser(description="Generate conservative allergen screening suggestions.")
    ap.add_argument("--source",type=Path,default=SOURCE); ap.add_argument("--output-dir",type=Path,default=OUT)
    args=ap.parse_args()
    print("="*68+"\nNTAYBO | AUTOMATED ALLERGEN PRE-SCREEN\n"+"="*68)
    print("[1/4] Loading ingredient catalogue...")
    if not args.source.is_file(): print(f"ERROR: source not found: {args.source}"); return 2
    try: data=json.loads(args.source.read_text(encoding="utf-8-sig"))
    except Exception as exc: print(f"ERROR: invalid JSON: {exc}"); return 2
    if not isinstance(data,list) or any(not isinstance(x,dict) or not x.get("id") for x in data):
        print("ERROR: expected a list of ingredient objects with IDs."); return 2
    ids=[x["id"] for x in data]
    if len(ids)!=len(set(ids)): print("ERROR: duplicate ingredient IDs."); return 2
    print(f"      Loaded {len(data)} unique ingredients.")
    print("[2/4] Screening ingredient identities and label-check rules...")
    rows=[]; start=time.monotonic()
    for i,item in enumerate(data,1):
        iid=item["id"]; existing=set(item.get("allergens") or []); inferred=set(IDENTITY.get(iid,[]))
        checks=[]
        if iid in CHECKS: checks.append(CHECKS[iid])
        if inferred:
            outcome="identity_match_allergen_candidate"; confidence="high_identity_match"
            rationale="Named ingredient identity matches an allergen group; verify actual product identity/label."
        elif checks:
            outcome="supplier_or_label_check"; confidence="not_assessed"
            rationale="Generic or processed ingredient name is insufficient to establish full composition."
        else:
            outcome="no_direct_identity_match"; confidence="not_assessed"
            rationale="No direct identity rule matched. This is not an allergen-free finding."
        if iid=="ing_oatmeal": checks.append("Do not assume oats are wheat; check cross-contact.")
        if iid in {"ing_white_wine","ing_red_wine","ing_wine","ing_sherry","ing_port_wine","ing_madeira","ing_claret"}:
            checks.append("Do not infer a sulphite threshold from the ingredient name.")
        rows.append({
          "ingredient_id":iid,"canonical_name":item.get("canonical_name",""),"name_ar":item.get("name_ar",""),
          "name_fr":item.get("name_fr",""),"category":item.get("category",""),
          "existing_catalogue_tags":"|".join(sorted(existing)),
          "automated_candidate_tags":"|".join(sorted(existing|inferred)),
          "screen_outcome":outcome,"confidence":confidence,"rationale":rationale,
          "label_or_expert_checks":" | ".join(dict.fromkeys(checks)),
          "review_status":"pending_human_or_source_verification","screen_engine":"ntaybo_rule_screen_v1"
        })
        progress(i,len(data),start)
    print("\n[3/4] Writing separate screening outputs...")
    args.output_dir.mkdir(parents=True,exist_ok=True)
    csv_path=args.output_dir/"ingredient_allergen_auto_screen.csv"
    json_path=args.output_dir/"ingredient_allergen_auto_screen_summary.json"
    md_path=args.output_dir/"INGREDIENT_ALLERGEN_AUTO_SCREEN_REPORT.md"
    with csv_path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else []); w.writeheader(); w.writerows(rows)
    outcomes=Counter(r["screen_outcome"] for r in rows)
    tags=Counter(t for r in rows for t in r["automated_candidate_tags"].split("|") if t)
    existing_tags=Counter(t for r in rows for t in r["existing_catalogue_tags"].split("|") if t)
    detected=set(tags)
    summary={"engine":"ntaybo_rule_screen_v1","generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "ingredient_count":len(rows),"outcomes":dict(outcomes),"candidate_tag_counts":dict(tags),
      "existing_catalogue_tag_counts":dict(existing_tags),
      "allergen_groups_without_named_identity_match":[g for g in GROUPS if g not in detected],
      "important_limit":"Screening suggestions only. No ingredient is certified allergen-free or medically safe."}
    json_path.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report=["# Ntaybo Ingredient Allergen Auto-Screen Report","",f"- Generated UTC: {summary['generated_at_utc']}",
      f"- Ingredients screened: **{len(rows)}**","- Engine: ntaybo_rule_screen_v1",
      "- Deterministic identity rules; not an AI diagnosis, label reader, supplier verification, or regulatory review.","",
      "## Screening outcomes",""]
    report += [f"- {k}: {v}" for k,v in sorted(outcomes.items())]
    report += ["","## Existing catalogue tag counts",""]+[f"- {k}: {v}" for k,v in sorted(existing_tags.items())]
    report += ["","## Allergen groups without a named identity match",""]+[f"- {g}" for g in summary["allergen_groups_without_named_identity_match"]]
    report += ["","A missing identity match does not prove absence from compound products, brands, recipes, or cross-contact.",
      "","## Interpretation","","- identity_match_allergen_candidate: direct identity match; verify product identity and preserve the candidate tag.",
      "- supplier_or_label_check: formulation, source, processing, or concentration depends on the actual product.",
      "- no_direct_identity_match: not a negative safety test; never display as allergen-free.",
      "- Every row remains pending human/source verification. This tool does not complete the release ledger.",
      "- Existing catalogue tags are copied, not treated as independent evidence.",
      "","The script does not modify the source catalogue, review ledger, recipes, or live database.",""]
    md_path.write_text("\n".join(report),encoding="utf-8")
    print("[4/4] Summary")
    print(f"      Ingredients screened: {len(rows)}")
    for k,v in sorted(outcomes.items()): print(f"      {k}: {v}")
    print(f"      CSV: {csv_path}\n      JSON: {json_path}\n      Report: {md_path}")
    print("DONE: suggestions generated; source verification remains required.")
    return 0

if __name__=="__main__": raise SystemExit(main())
