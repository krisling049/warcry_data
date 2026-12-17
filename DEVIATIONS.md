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
- **Reason:** the data gives the Chosen Axes only the faction runemark that the Khazalite Holds rules give them.
- **Effect:** the published files show the 4 fighters in Khazalite Holds only, and they get the Khazalite Holds
  abilities.

## The Chosen Axes have the Grimmdron runemark

- **Data:** Mad Maegrim, Tefk Flamebearer, Vol Orrukbane and Fjul-Grimnir have `grimmdron` in their `runemarks` in
  `data/order/khazalite_holds/khazalite_holds_fighters.json`.
- **Source:** the December 2026 Khazalite Holds warband rules give the Chosen Axes fighters the Khazalite Holds
  runemark. They do not say whether these fighters also have the Grimmdron runemark.
- **Deviation:** no source gives the Grimmdron runemark to the Chosen Axes fighters.
- **Reason:** this is a community request. Games Workshop left it unclear whether these fighters have the runemark.
- **Effect:** abilities that affect friendly fighters with the Grimmdron runemark, such as Magmic Passage, affect these
  4 fighters. Fjul-Grimnir, who also has the Hero and Brute runemarks, gets Commanding Presence.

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

## The Maggotkin of Nurgle use the old profiles and abilities

- **Data:** `data/chaos/maggotkin_of_nurgle/` has the fighters and abilities of the former factions Maggotkin of
  Nurgle: Daemons and Maggotkin of Nurgle: Rotbringers. Their `warband` is now Maggotkin of Nurgle.
- **Source:** the Autumn 2026 rules update combines the two factions into one faction, Maggotkin of Nurgle. It also
  replaces the fighter profiles and abilities on pages 100-103 of the Warcry Compendium with those in the Maggotkin of
  Nurgle Compendium Update.
- **Deviation:** the data has the one combined faction, but keeps the replaced profiles and abilities. Each fighter that
  is in the Autumn 2026 points list has the points from that list. Plagueridden, Plaguebringer, the 5 old Putrid
  Blightking profiles and Harbinger of Decay with Doom Bell are not in the list, so they keep their old points. The
  fighters that are only in the list (Cankerborn, Pestigor, Pox-Wretch, Putrid Blightking, Rotsword and Sloven Knight)
  are not in the data.
- **Reason:** the Maggotkin of Nurgle Compendium Update is not available yet.
- **Effect:**
  - A fighter can have new points with an old profile. The new profile with the same name can be different.
  - Each fighter gets the abilities of both former factions for which it has the runemarks. For example, a Plaguebearer
    gets Spurting Mucus, and a Lord of Plagues gets Menacing Overseer.
  - Impossible to Wound, Venomous Sting and Grandfather's Blessing were in both factions with the same text. The data
    has each of them once. Grandfather's Blessing needs only the Hero runemark, as it did for the Rotbringers.
  - The faction has two battle traits, Infection Vectors and Disease-ridden. No source says which one applies.

## There are two Vanari Lord Regents

- **Data:** `data/order/lumineth_realm-lords/lumineth_realm-lords_fighters.json` has two fighters with the name Vanari
  Lord Regent: one with the Mount runemark (`_id` `6f24b3ed`, 235 points) and one on foot (`_id` `1e4b02f9`, 220 points).
- **Source:** the Autumn 2026 rules update adds the profile on foot and does not remove the mounted profile. The Autumn
  2026 points list has only one Vanari Lord Regent, with 220 points, and does not say which profile it is for.
- **Deviation:** the data gives the 220 points to the profile on foot. The mounted profile keeps its old 235 points,
  which are not in the points list.
- **Reason:** both profiles are valid, and each fighter in the data needs a points value.
- **Effect:** the name does not identify one fighter. Use the `_id`.

## The Knight-Questor is listed in one faction only

- **Data:** the Knight-Questor (`_id` `b1186552`) in
  `data/order/stormcast_eternals_thunderstrike_stormcast/stormcast_eternals_thunderstrike_stormcast_fighters.json` has
  the `warband` Stormcast Eternals Thunderstrike Stormcast. Stormcast Eternals Questor Soulsworn is in its `runemarks`.
- **Source:** the Autumn 2026 rules update adds the Questor Soulsworn runemark to this fighter's profile, so the fighter
  has two faction runemarks.
- **Deviation:** the fighter's `warband` does not show that it is also a Questor Soulsworn fighter.
- **Reason:** the `warband` field holds only one faction. Questor Soulsworn is in the regular `runemarks` field because
  support for a second faction runemark in `warband` is a larger change, and we do not know Games Workshop's intention
  for this runemark yet.
- **Effect:** the Knight-Questor gets the abilities of both factions for which it has the runemarks. A tool that lists
  the fighters of a faction by `warband` does not show it in Questor Soulsworn.
