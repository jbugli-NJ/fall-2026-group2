# Where Does Data Fall Short for Planning Disaster Responses? Testing Whether News, Weather, and Shaking Data Fill the Gaps

### How we used the Montandon Global Crisis Data Bank, a knowledge graph, and paired AI-generated answers to measure what outside data adds to disaster preparedness questions

**Jeongmin An, Jehan Bugli, and Aidan Carlisle**
*George Washington University, Data Science Capstone, Fall 2026*

<!-- To post: open this file on GitHub, copy the rendered text into a new Medium story, then drag in the PNGs from article/figures/ and add the captions below each one. -->

---

Red Cross and Red Crescent organizations prepare for disasters before they happen using plans called Early Action Protocols (EAPs). These plans set out which warning signs will trigger action, what teams will do to protect people, and how that work will be funded. Data from prior disasters is critical for developing robust plans.

The [Montandon Global Crisis Data Bank](https://montandondata.org/) brings much of that history together. It gathers records from sources like EM-DAT, GDACS, USGS, and the IFRC into one catalog with a common format. But a single disaster record rarely tells the whole story. It might say an earthquake of magnitude 6.2 struck at a given time and place, without saying how far the shaking reached or who was living there.

We set out to answer a practical question: **where does Montandon fall short for preparedness planning, and can outside data sources fill those gaps?**

## Starting with the data itself

Before adding anything, we measured what's already there. We ran 24 checks over 2.6 million records in 29 Montandon collections, looking for missing dates, missing or coarse locations, missing countries, and fields left blank.

A few patterns stood out:

- **Location is usually a single point or a whole country.** Most USGS, GDACS, and GLIDE events are stored as a single coordinate. Most EM-DAT and IFRC records cover an area more than 200 km across. Neither tells you which communities were actually affected.
- **Many earthquakes have no country.** 93% of USGS earthquake records list only "UNK" as their country.
- **Montandon's data has gaps.** It comes from multiple sources that start in different years, have different geospatial shapes, and vary in completeness. Montandon's correlation ID is meant to tie the same disaster together across sources, but in our data it did so for less than 1% of events.

None of this is unusual for a data bank that combines many datasets, and Montandon is still under active development. We kept these gaps in our analysis rather than patching them, because surfacing them was part of the point.

![Montandon records per source and year](figures/coverage.png)
*Records per source and year in the Montandon data bank (staging API snapshot, November 2026).*

## Connecting the pieces in a graph

We decided to connect the data bank records using Neo4j, a graph database, to both better understand relationships between the records themselves and connect them to external data sources.

One network example is an airline route map: airports are network "nodes" connected by different flight route "edges". Airports can have many or few connections, and users can follow connections to plan routes or understand air traffic. Our network uses disaster records and other items as "nodes", connected by text relevance, similar countries, and other characteristics.

Three outside sources were added to this network:

- **News articles** from [Media Cloud](https://www.mediacloud.org/). For each disaster, we searched for articles by date, hazard, and country. A language model then read each article and kept it only if it described the same event. Articles about a different flood, or ones whose text we couldn't retrieve, were left out.
- **Weather** from [NASA POWER](https://power.larc.nasa.gov/): daily temperature, rainfall, and wind from a week before each event through the day after. The lead-up matters; heavy rain in the days before a flood is part of the story.
- **Earthquake shaking footprints** from [USGS ShakeMap](https://earthquake.usgs.gov/data/shakemap/). Instead of a single point, a ShakeMap shows how far the shaking spread and how strong it was. Because USGS records in Montandon rarely have a usable country, we matched each ShakeMap to GDACS and EM-DAT earthquakes by time and distance instead.

![Graph structure around a disaster event](figures/graph_structure.png)
*The main connections around one disaster event in our graph.*

## A first test: can a model find facts in the graph?

Early on, we built a chat assistant on top of the graph. You ask a question in plain language; the assistant picks from a set of predefined graph queries, runs them, and answers from what comes back. It also shows every query it ran and the records it got, so a user can check the answer against the source data.

We tested several small open models on questions with known answers. The best scored 85–94%, showing us that models above a certain intelligence baseline could reliably find facts in the graph.

![Fact retrieval benchmark](figures/fact_retrieval_benchmark.png)
*Fact retrieval benchmark: score and runtime for each small open model.*

## The main experiment: does outside data improve preparedness answers?

We picked five question types drawn from what goes into an EAP:

1. **Context and timing:** what happened in past disasters of this kind, and when?
2. **Vulnerability:** which groups were especially affected?
3. **Stakeholders and coordination:** which organizations responded?
4. **Early actions and needs:** what actions were taken, and what was needed?
5. **Budget and financing:** how were responses funded, and how many people were targeted?

For each country and hazard (say, earthquakes in Japan), we asked each question twice. The first answer used only the core records: Montandon plus IFRC GO. The second used the same records plus one outside source. A separate AI judge (Claude Sonnet 4.5, the same model that wrote the answers) then compared the two answers and labeled the change as an **improvement**, **no change**, or a **regression**: an answer made worse, for example by an unsupported claim.

We tested each outside source on its own, so we could see what each one contributes.

## What we found

Across 520 judged comparisons, adding an outside source improved the answer in:

- **News:** 53 of 130 comparisons (41%)
- **Weather:** 40 of 195 (21%)
- **ShakeMap:** 53 of 195 (27%)

Each source was tested on a different set of countries and hazards, so these overall rates aren't a head-to-head ranking. The pattern across question types is more useful:

![Improvement rates by question area and source](figures/improvement_by_source.png)
*Share of answers the judge rated as improved after adding each source.*

### Physical data helps with context

ShakeMap improved 34 of 35 context-and-timing answers, and weather improved 28 of 35. Montandon often stores an earthquake as a single point; a ShakeMap shows how far the shaking reached and how intense it was, which is exactly what a context question needs.

### People and response need narrative sources

News was the only source that regularly helped with vulnerability (50%) and with stakeholders and coordination (54%). Weather and shaking describe physical conditions, not who was affected or who showed up to help. Articles do.

### Financing barely moved, as expected

No source improved more than 8% of financing answers. That's not a failure: IFRC GO appeals, which carry funding amounts and people targeted, were already part of the core records. We treated this question as a built-in control.

### Regressions were rare

The judge found five answers made worse by news, one by weather, and none by ShakeMap. News carries the most risk of the three, which makes sense: it's the only source where the model reads free text written by someone else.

## Can we trust an AI judge?

Human review checks how closely the automated judgments align with human interpretations of the same rubric. Reviewers assign one of the contribution categories used by the AI judge, and the automated label is revealed after the reviewer's submission.

Three project members independently labeled 74 sampled answer pairs (21 news, 28 weather, and 25 ShakeMap), with two reviewers per pair. Human labels agreed with the automated judge in 112 of 148 ratings (76%), while the two reviewers agreed with each other on 53 of 74 pairs (71.6%).

Human labeling also involves subjective judgment. Labels were assigned by developers, not Red Cross experts actually writing EAPs, and raters likely hold varied interpretations of the improvement threshold. Human ratings don't confirm beyond doubt that an improvement is legitimate; instead, they provide some reassurance that the AI judge's labels are generally aligned with the raters' opinions.

## What this means for preparedness work

### Different questions benefit from different sources

Shaking and weather data sharpen the "what happened, where, and when" part of a plan. Questions about people and responses, on the other hand, benefit much more from news reports.

### Linking across sources needs more than IDs

Correlation IDs connected very few records across providers in our data. Matching by time and distance worked for earthquakes, and similar approaches could help for other hazards.

### Source utility can be measured, not just assumed

The paired-answer approach gives a repeatable way to ask "does this dataset help?" for a specific kind of question, with human review providing some reassurance that the AI judge's labels are generally aligned with the raters' opinions.

## Limitations

### Evaluation scope

We focused our analysis on EAPs, but Montandon and external source utility could change with a different evaluation target. EAP evaluations themselves could be extended by moving closer to judging full documents rather than a simplified question set.

### Source coverage

News data collection was limited due to Media Cloud usage limits and centered around English-language sources. Weather data retrieval required point locations and skipped polygon-only records. Point-only weather records could ignore conditions elsewhere in the affected area. ShakeMaps only focus on earthquakes and do not help any other disaster types.

### Data quality and record linking

Montandon descriptions can be missing and formulaic. Correlation IDs do not reliably connect disasters across sources. Earthquakes are connected by time and distance rules, which can miss or confuse nearby events.

### Montandon is still in development

Record links and dataset gaps present in our analysis can change when Montandon is updated or improved.

## Future work

Evaluated external sources could be greatly expanded. Natural extensions include testing sources in combination rather than one at a time, adding hazard footprints for floods and storms, using population data to estimate who lived inside a footprint, and repeating the experiment as Montandon's data continues to improve.

While our chatbot work was an intermediary step here, there's still a lot of room to explore how effectively LLMs can navigate Montandon data using tools and compare different toolset options. More broadly, testing this with more current frontier LLMs may result in substantial differences.

This pipeline setup could also target potential use cases outside of EAP documents, evaluating external source utility in those other contexts.

All code, data, and results are available in our [project repository](https://github.com/jbugli-NJ/fall-2026-group2).

---

*This project was completed as part of the George Washington University Data Science capstone, supervised by Amir Jafari. Thanks to the IFRC and the Montandon team for data access.*
