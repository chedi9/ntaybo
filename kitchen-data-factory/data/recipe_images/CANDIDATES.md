# Ntaybo recipe photo candidates

Research date: 2026-12-14  
Status: research shortlist only — **none of these files has been downloaded, approved, or added to recipe data**.

Search source: Wikimedia Commons. A Commons license is not a guarantee that the image accurately depicts a particular recipe; check the image, exact file page, author, license, and license URL again immediately before downloading.

| Ntaybo recipe | Commons file | Author | License | Assessment |
|---|---|---|---|---|
| `rec_brik_thon` — Brik au thon | [Brika tunisia.jpg](https://commons.wikimedia.org/wiki/File:Brika_tunisia.jpg) | Meriemou | CC BY-SA 4.0 | Candidate. Clear photograph of a prepared Tunisian brik; filling is not confirmed as tuna. |
| `rec_ojja_simple` — Ojja | [Tunisian Ojja.jpg](https://commons.wikimedia.org/wiki/File:Tunisian_Ojja.jpg) | Una723 | CC BY 4.0 | Strong candidate. Page identifies Tunisian ojja with eggs, harissa, tomato paste, and olive oil. |
| `rec_makrouna_harissa_ton` — Makrouna | [Pate tunisienne.jpg](https://commons.wikimedia.org/wiki/File:Pate_tunisienne.jpg) | KaoutherBed | CC BY-SA 4.0 | Candidate. Identified as Tunisian food and categorized under Tunisian pasta dishes; recipe-specific sauce/filling is not confirmed. |
| `rec_shakshouka_potato` — Potato shakshouka | [ChakchoukaTunisienne2010.jpg](https://commons.wikimedia.org/wiki/File:ChakchoukaTunisienne2010.jpg) | Citizen59 | CC BY-SA 3.0 | Hold. It is explicitly a Tunisian chakchouka variant with mushrooms and olives; potato match is not established. Find a closer image before use. |

## License notes

- CC BY 4.0 requires appropriate credit, a license link, and an indication of changes.
- CC BY-SA 4.0 and CC BY-SA 3.0 add share-alike obligations for adaptations. Confirm the intended distribution of the cropped/resized WebP derivative is compatible before publishing it.
- The Brik file [Tunisian brik or birik.jpg](https://commons.wikimedia.org/wiki/File:Tunisian_brik_or_birik.jpg) is another possible candidate under CC BY 2.0, but its description says the filling is turkey, not tuna; it is not preferred for `rec_brik_thon`.

## Next steps

1. Run the repository sourcing script to build the local candidate review page.
2. Compare the script's metadata with each Commons file page; do not rely on search snippets.
3. Select only a photograph that is a reasonable visual match for the recipe.
4. Run the script's `pick` command, inspect the WebP outputs, and verify the generated credit manifest.
5. Keep the recipe image reference unset until the owner approves the chosen candidate and a separate implementation step wires the image into the app.
