// Saint Orra's contracts outlast many of their signatories.
export default [
  {
    id: 18,
    title: "Bread on the Tally",
    rumor: "Dame Aster's girls earn blue scrip. The baker takes their boots.",
    rival: "Morel paymaster",
    relic: "Aster's Blue Tally",
    stages: [
      {
        at: "CITY", cash: 2,
        label: "Read the bakehouse slate",
        text: "The price of a loaf goes up on payday. Aster finds the rise in a second hand."
      },
      {
        at: "HOME_PIT", cash: 2, good: ["CINDER", 1],
        label: "Warm the tally box",
        text: "Shaw thaws the lock. A dead stoker's scrip lies among this week's wages."
      },
      {
        at: "CITY", cash: 3, archives: true,
        label: "Compare the debt books",
        text: "The sums agree. Only the bellman's list leaves a line for the dead man's widow."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 5,
        label: "Demand wages in coin",
        text: "Redeem the blue scrip at face value. Aster must sell her furnace shares.",
        result: "The widow buys bread in her own name. Morel strikes her from his book.",
        effects: [["HF_UNION", 7], ["HF_GLASS", -4]]
      },
      {
        at: "CITY", cash: 3,
        label: "Guarantee the bakehouse",
        text: "Back the next fortnight's flour. The company keeps the widow on its rolls.",
        result: "The baker returns the boots. At week's end he sets another price.",
        effects: [["HF_GLASS", 6], ["HF_UNION", -3]]
      }
    ]
  },
  {
    id: 19,
    title: "The Standing Fare",
    rumor: "The last train has space for coal. Voss counts workers left in the rain.",
    rival: "Eberl freight factor",
    relic: "Voss's Fare Clip",
    stages: [
      {
        at: "RELAY", cash: 2,
        label: "Count the wet fares",
        text: "Voss clips the tickets of those left behind. Eberl counts them as passengers."
      },
      {
        at: "DEPOT_YARD", cash: 3, good: ["SALT", 1],
        label: "Mark the old platform",
        text: "Salt marks the footway for the survey. The prints pass under the new siding."
      },
      {
        at: "CITY", cash: 4, archives: true,
        label: "Open the rate schedule",
        text: "Sir Ames bills an empty carriage as freight. The old path is free on Sundays."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 5,
        label: "Reserve the last carriage",
        text: "Keep the last carriage for workers. The freight bond falls due at once.",
        result: "The shift rides home. A coal factor watches his wagons wait in the rain.",
        effects: [["HF_UNION", 6], ["HF_ENGINE", -4]]
      },
      {
        at: "DEPOT_YARD", cash: 3,
        label: "Lease the Sunday path",
        text: "Keep the coal train and pay for steps down to the old path. Ames keeps the toll.",
        result: "The steps open at dawn. Boots will cost more than a season ticket.",
        effects: [["HF_ENGINE", 6], ["HF_UNION", -3]]
      }
    ]
  },
  {
    id: 20,
    title: "The Dust Register",
    rumor: "Physic Row blames a fever. Dr. Moss sees dust in every pillow.",
    rival: "Falk pit inspector",
    relic: "Moss's Breath Glass",
    stages: [
      {
        at: "CITY", cash: 3,
        label: "Read the discharge bills",
        text: "Falk pays from the burial fund. A fever would leave the owners owing nothing."
      },
      {
        at: "HOME_PIT", cash: 4, good: ["GLASS", 1],
        label: "Take a dust plate",
        text: "The glass films over at the dry lamp. Under Moss's lens it looks like wing scales."
      },
      {
        at: "CITY", cash: 6, aid: [4, 0, 3],
        label: "Compare the lung reports",
        text: "Moss finds the same scars in men from Vesna. They all worked the dry seams."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 7,
        label: "Name it a pit disease",
        text: "Enter the dust in the public register. The House must keep the ward in coal.",
        result: "Falk's men may claim. Moss leaves a blank for the girls from the lamp room.",
        effects: [["HF_UNION", 7], ["HF_ENGINE", -4]]
      },
      {
        at: "CITY", cash: 4, good: ["TONIC", 1],
        label: "Endow a quiet ward",
        text: "Buy treatment on the fever account. Only the patients already in beds qualify.",
        result: "The coughing abates. Moss files the plates behind his unpaid bills.",
        effects: [["HF_PHYSIC", 6], ["HF_UNION", -4]]
      }
    ]
  },
  {
    id: 21,
    title: "Keys for Bare Rock",
    rumor: "The Bank has Reuss mortgages for forty doors on a shelf of stone.",
    rival: "Midnight Bank receiver",
    relic: "Arno's Second Seal",
    stages: [
      {
        at: "CITY", cash: 3,
        label: "Price the empty leases",
        text: "The receiver charges interest on coal sheds that are sixteen feet over open air."
      },
      {
        at: "CITY", cash: 4, link: [18, 4],
        label: "Trace the wage pledges",
        text: "Reuss rents were pledged in blue scrip. Aster is owed shares in the bare rock."
      },
      {
        at: "CITY", cash: 5, good: ["SEAL", 1],
        label: "Take the second cast",
        text: "Arno finds a surveyor's stamp beneath the Bank's. It marks a footway in winter."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 8, standing: ["HF_SEAL", 42], aid: [11, 0, 3],
        label: "Contest the foreclosures",
        text: "Arno can void the mortgages on footway law. The tenants will have to leave.",
        result: "The deeds are void. Families carry the blank keys to a council lodging.",
        effects: [["HF_SEAL", 6], ["HF_BANK", -7]]
      },
      {
        at: "CITY", cash: 5,
        label: "Move the debt downhill",
        text: "Guarantee new flats on firm land. The same families will owe a second deposit.",
        result: "The Bank leaves the sheds empty. The new locks open on the first of May.",
        effects: [["HF_BANK", 6], ["HF_SEAL", -4]]
      }
    ]
  },
  {
    id: 22,
    title: "The Pledged Pew",
    rumor: "Ash Chapel holds pew rents against burials. One grave has two claimants.",
    rival: "Weiss burial trustee",
    relic: "Rill's Pew Key",
    stages: [
      {
        at: "CHAPEL", cash: 3,
        label: "Read the dues by lamplight",
        text: "Rill's pew box holds years of rent. Weiss has collected again from the widows."
      },
      {
        at: "CITY", cash: 4, good: ["GLASS", 1],
        label: "Read the rubbed names",
        text: "Arno pins the curl under glass. A living man's name lies under the burial."
      },
      {
        at: "CHAPEL", cash: 4,
        label: "Hear the two claimants",
        text: "One knows the hymn. One wears the coat. Both families have paid for the grave."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 8, link: [14, 4], aid: [14, 0, 3],
        label: "File both names in court",
        text: "Use the census to hear two claims. Both families must show their wage slips.",
        result: "Each family is heard. Weiss has to give back the rent he collected twice.",
        effects: [["HF_UNION", 6], ["HF_CHAPEL", -5]]
      },
      {
        at: "CHAPEL", cash: 5,
        label: "Found a common grave",
        text: "Let Rill bury the coat with the bones. The names remain in a private register.",
        result: "The widows keep a key each. The trustee is spared a visit to the court.",
        effects: [["HF_CHAPEL", 6], ["HF_UNION", -3]]
      }
    ]
  },
  {
    id: 23,
    title: "The Weight of a Name",
    rumor: "Shaw's roof report lists a dead prop man among the lamp crew.",
    rival: "Orra watch inspector",
    relic: "Shaw's Brass Weight",
    stages: [
      {
        at: "HOME_PIT", cash: 4, world: ["pits", 2],
        label: "Weigh the two samples",
        text: "Both pits bought props at the same weight. One load rings hollow in Shaw's hands."
      },
      {
        at: "RELAY", cash: 5, link: [19, 4], good: ["COIL", 1],
        label: "Print the freight return",
        text: "Voss gets the line back. The props rode on tickets sold to stranded miners."
      },
      {
        at: "CITY", cash: 5, link: [22, 4], archives: true,
        label: "Match the names",
        text: "The watch signed a dead man back in. His knuckles mark the slip from underneath."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 9, link: [2, 4], aid: [2, 0, 4],
        label: "Open the safety hearing",
        text: "Use the Claret list to call witnesses. They'll speak with the owners present.",
        result: "Shaw reads the lost names in open court. The owners pay for new props.",
        effects: [["HF_UNION", 10], ["HF_ENGINE", -7]]
      },
      {
        at: "HOME_PIT", cash: 6,
        label: "Take the repair bond",
        text: "Have the watch pay for sound timber now. The false names stay on the shift roll.",
        result: "The new props hold. A woman at the cage waits for a man marked on duty.",
        effects: [["HF_ENGINE", 7], ["HF_UNION", -6]]
      }
    ]
  }
];
