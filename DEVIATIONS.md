# Deviations from the Source Material (House Rules)

The files in `data/` follow the published Warcry rules. The deviations below are house rules: each one is a place
where the data does not follow the published rules, with the reason.

## The Chosen Axes are not Fyreslayers

- **Data:** Mad Maegrim, Tefk Flamebearer, Vol Orrukbane and Fjul-Grimnir are in
  `data/order/khazalite_holds/khazalite_holds_fighters.json`. Their `warband` is Khazalite Holds and their
  `subfaction` is The Chosen Axes.
- **Source:** the December 2026 Khazalite Holds warband rules say: "Fighters with the Chosen Axes runemark gain the
  Khazalite Holds runemark." They do not say that these fighters lose the Fyreslayers runemark.
- **Deviation:** the Chosen Axes fighters do not have the Fyreslayers runemark.
- **Reason:** a fighter in the data has only one faction runemark: the value of its `warband` field. The data gives
  the Chosen Axes the faction runemark that the Khazalite Holds rules give them.
- **Effect:** the published files show the 4 fighters in Khazalite Holds only, and they get the Khazalite Holds
  abilities.

## The Chosen Kin is in Khazalite Holds

- **Data:** the ability The Chosen Kin (`_id` `3382fbfd`) is in
  `data/order/khazalite_holds/khazalite_holds_abilities.json`. Its `warband` is The Chosen Axes, a subfaction of
  Khazalite Holds.
- **Source:** the December 2026 Khazalite Holds warband rules replace the fighter profiles and abilities on pages
  34-36 of the Warcry Compendium. The Chosen Kin is not on those pages, and the Khazalite Holds rules do not print
  it.
- **Deviation:** no source puts The Chosen Kin in Khazalite Holds.
- **Reason:** the Khazalite Holds rules do not remove The Chosen Kin, because it is not on the replaced pages. The
  Chosen Axes fighters are in Khazalite Holds (see the entry above), and the ability stays with them.
- **Effect:** Mad Maegrim, Tefk Flamebearer, Vol Orrukbane and Fjul-Grimnir get The Chosen Kin. No other fighter
  gets it.
