# Gallery

Real analyses made with naijastats, each with the full code to reproduce it.

<div class="grid cards" markdown>

- [![Can children read? By state](../assets/reading-states.png)](reading-states.md)

    **[Can children read? By state](reading-states.md)**
    MICS 2021: 87% of children aged 7–14 in Lagos can read a simple text; 2% in Jigawa.

- [![Child stunting by state](../assets/stunting-states.png)](stunting-states.md)

    **[Child stunting by state](stunting-states.md)**
    2024 DHS: 46% in the median northern state, 20% in the median southern state.

- [![Oil and the naira](../assets/oil-naira.png)](oil-naira.md)

    **[Oil and the naira](oil-naira.md)**
    Oil price, oil production and the naira since 2006, with the three oil crashes marked.

- [![Interest rates vs inflation](../assets/mpr-inflation.png)](mpr-inflation.md)

    **[Interest rates vs inflation](mpr-inflation.md)**
    CBN's MPR against NBS inflation: from 11 points below to 9 points above.

- [![The naira against the US dollar](../assets/naira-usd.png)](naira-usd.md)

    **[The naira against the US dollar, 2000–2025](naira-usd.md)**
    Official annual rate from the World Bank: about 15× weaker in 25 years.

- [![Inflation by state, October 2026](../assets/state-inflation.png)](state-inflation.md)

    **[Inflation by state, October 2026](state-inflation.md)**
    NBS state CPI: from 6.1% in Taraba to 28.7% in Imo.

</div>

## Notebooks

- [**Exchange-rate pass-through to inflation**](../notebooks/exchange_rate_pass_through.ipynb):
  annual (World Bank, from 1962) and monthly (CBN and NBS, 2023–2026) regressions with HAC
  standard errors, caveats and exercises. Good for an econometrics class.
  [Open in Colab](https://colab.research.google.com/github/datarayx/naijastats/blob/main/examples/exchange_rate_pass_through.ipynb)
  to run it in your browser.

- [**Nigeria vs its peers: growth and inflation**](../notebooks/nigeria_vs_peers.ipynb):
  Nigeria, Ghana, Kenya, South Africa and Egypt since 2000, including growth per person once
  population growth is taken out. Add any country with one line.
  [Open in Colab](https://colab.research.google.com/github/datarayx/naijastats/blob/main/examples/nigeria_vs_peers.ipynb)

- [**Comparing Nigeria's states: health, learning and prices**](../notebooks/state_comparisons.ipynb):
  stunting, skilled births, under-5 mortality, reading and food inflation for all 36 states and
  the FCT, from DHS, MICS, UN IGME and NBS. Rankings, zone medians, correlations, a summary index
  and exercises.
  [Open in Colab](https://colab.research.google.com/github/datarayx/naijastats/blob/main/examples/state_comparisons.ipynb)

## Add yours

Made something with naijastats? Add it to the gallery: put the script in `examples/` and a page in
`docs/gallery/`, then open a pull request. See [issue #5](https://github.com/datarayx/naijastats/issues/5)
for ideas.
