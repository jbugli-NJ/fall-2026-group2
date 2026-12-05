# What's Missing From a Disaster Record? Testing Whether News, Weather, and Shaking Data Fill the Gaps

*How we used the Montandon Global Crisis Data Bank, a knowledge graph, and paired AI-generated answers to measure what outside data adds to disaster preparedness questions*

**Jeongmin An, Jehan Bugli, and Aidan Carlisle**
*George Washington University, Data Science Capstone, Fall 2026*

<!-- Target: ~1,700 words (about a 7-minute read). To post: paste the rendered text from GitHub into Medium, then drag in the PNGs from article/figures/. Figures exported from the repo SVGs at ~1,400 px wide. -->

---

When a National Society writes an Early Action Protocol (EAP), it is planning for a disaster that hasn't happened yet. The plan has to say when to act, what to do, and what it will cost. Much of the evidence for those decisions comes from disasters that already happened: where they hit, who was affected, who responded, and how the response was funded.

The [Montandon Global Crisis Data Bank](https://montandondata.org/) brings much of that history together. It gathers records from sources like EM-DAT, GDACS, USGS, and the IFRC into one catalog with a common format. But a single disaster record rarely tells the whole story. It might say an earthquake of magnitude 6.2 struck at a given time and place, without saying how far the shaking reached or who was living there.

We set out to answer a practical question: **where does Montandon fall short for preparedness planning, and can outside data sources fill those gaps?**

## Starting with the data itself

Before adding anything, we measured what's already there. We ran 24 checks over 2.6 million records in 29 Montandon collections, looking for missing dates, missing or coarse locations, missing countries, and fields left blank.

A few patterns stood out:

- **Location is usually a single point or a whole country.** Most USGS, GDACS, and GLIDE events are stored as a single coordinate. Most EM-DAT and IFRC records cover an area more than 200 km across. Neither tells you which communities were actually affected.
- **Many earthquakes have no country.** 93% of USGS earthquake records list only "UNK" as their country.
- **Records from different sources rarely link up.** Montandon's correlation ID is meant to tie the same disaster together across sources, but in our data it did so for less than 1% of events.

None of this is unusual for a data bank that combines many providers, and Montandon is still under active development. But it shaped everything that followed. We kept these gaps in our analysis rather than patching them, because surfacing them was part of the point.

![Montandon records per source and year](figures/coverage.png)
*Records per source and year in the Montandon data bank (staging API snapshot, November 2026).*

## Connecting the pieces in a graph

To work with records from many sources at once, we loaded them into a graph database. Each disaster event is a node, connected to its country, hazard type, start date, and reported impacts. We then linked in IFRC GO response records and appeals, along with three outside sources:

- **News articles** from [Media Cloud](https://www.mediacloud.org/). For each disaster, we searched for articles by date, hazard, and country. A language model then read each article and kept it only if it described the same event. Articles about a different flood, or ones whose text we couldn't retrieve, were left out.
- **Weather** from [NASA POWER](https://power.larc.nasa.gov/): daily temperature, rainfall, and wind from a week before each event through the day after. The lead-up matters; heavy rain in the days before a flood is part of the story.
- **Earthquake shaking footprints** from [USGS ShakeMap](https://earthquake.usgs.gov/data/shakemap/). Instead of a single point, a ShakeMap shows how far the shaking spread and how strong it was. Because USGS records in Montandon rarely have a usable country, we matched each ShakeMap to GDACS and EM-DAT earthquakes by time and distance instead.

![Graph structure around a disaster event](figures/graph-structure.png)
*The main connections around one disaster event in our graph.*

## A first test: can a model find facts in the graph?

Early on, we built a chat assistant on top of the graph. You ask a question in plain language; the assistant picks from a set of predefined graph queries, runs them, and answers from what comes back. It also shows every query it ran and the records it got, so a user can check the answer against the source data.

We tested several small open models on questions with known answers. The best scored 85–94%. More telling was what happened when we added weather data to the graph: on 20 weather questions, the same model went from 40% to 100% correct. Outside data clearly *could* help. The harder question was whether it helps with the kinds of questions an EAP actually needs answered.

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

![Improvement rates by question area and source](figures/improvement-by-source.png)
*Share of answers the judge rated as improved after adding each source.*

**Physical data helps with context.** ShakeMap improved 34 of 35 context-and-timing answers, and weather improved 28 of 35. Montandon often stores an earthquake as a single point; a ShakeMap shows how far the shaking reached and how intense it was, which is exactly what a context question needs.

**People and response need narrative sources.** News was the only source that regularly helped with vulnerability (50%) and with stakeholders and coordination (54%). Weather and shaking describe physical conditions, not who was affected or who showed up to help. Articles do.

**Financing barely moved, as expected.** No source improved more than 8% of financing answers. That's not a failure: IFRC GO appeals, which carry funding amounts and people targeted, were already part of the core records. We treated this question as a built-in control.

**Regressions were rare.** The judge found five answers made worse by news, one by weather, and none by ShakeMap. News carries the most risk of the three, which makes sense: it's the only source where the model reads free text written by someone else.

## Can we trust an AI judge?

An AI judging AI-written answers deserves scrutiny, so we checked it by hand. Two of us labeled the same answer pairs independently, without seeing the judge's label first.

- On news and weather, each of us agreed with the judge on 78% of pairs, and with each other on 71%.
- On ShakeMap, the two raters agreed with each other on 72% of pairs, and with the judge on 68% and 76%.

In other words, the judge agreed with us about as often as we agreed with each other. Nearly all disagreements were borderline calls: one person saw a small improvement where the other saw no real change. Almost none were about whether an answer got worse. For ShakeMap, every case where one rater disagreed with the judge was a case where the rater saw an improvement the judge didn't, so if anything, the judge's numbers may be conservative.

## What this means for preparedness work

**Choose sources by question, not by volume.** Adding more data doesn't automatically produce better answers. Shaking and weather data sharpen the "what happened, where, and when" part of a plan. Questions about people and response need narrative evidence like news reports.

**Spatial detail is a real gap.** Much of Montandon's location data is a point or a country outline. Footprints like ShakeMap, satellite flood maps, and storm tracks describe where a hazard actually hit, which is the first step toward asking who lived there.

**Linking across sources needs more than IDs.** Correlation IDs connected very few records across providers in our data. Matching by time and distance worked for earthquakes, and similar approaches could help for other hazards.

**Source utility can be measured, not just assumed.** The paired-answer approach gives a repeatable way to ask "does this dataset help?" for a specific kind of question, with an AI judge that holds up reasonably well against human review.

## Limitations

This is a proof of concept. Our five questions cover part of an EAP, not all of it. Each source was tested on a different sample of disasters. Weather data requires a point location, so country-wide records were skipped. News coverage depends on which publishers are indexed and whether article text is accessible. And the judge, like any reviewer, makes borderline calls that people might make differently.

## What's next

Natural extensions include testing sources in combination rather than one at a time, adding hazard footprints for floods and storms, using population data to estimate who lived inside a footprint, and repeating the experiment as Montandon's data continues to improve.

All code, data, and results are available in our [project repository](https://github.com/jbugli-NJ/fall-2026-group2).

---

*This project was completed as part of the George Washington University Data Science capstone, supervised by Amir Jafari. Thanks to the IFRC and the Montandon team for data access.*
