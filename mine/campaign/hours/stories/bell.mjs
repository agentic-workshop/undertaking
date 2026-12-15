export default [
  {
    id: 0,
    title: "The Six Coats",
    rumor: "Corda takes six empty coats across the Orra every Friday.",
    rival: "The pay clerk",
    relic: "Ferry Sixpence",
    stages: [
      {
        at: "RELAY", cash: 2,
        label: "Take Corda's crossing",
        text: "'Their seats are dry,' says Corda. A wet sixpence lies on the bench."
      },
      {
        at: "DEPOT_YARD", cash: 3, good: ["SALT", 1],
        label: "Salt the ticket stubs",
        text: "Salt raises six names. The clerk charged them a return fare after they drowned."
      },
      {
        at: "CHAPEL", cash: 2,
        label: "Hear the six widows",
        text: "'Absent gets a bed at the works. Dead gets a pension, when it comes.'"
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 5,
        label: "Print the crossing roll",
        text: "Name the six. The works can evict their families before the first pension.",
        result: "The roll goes up. By dusk the Union hall has six straw beds.",
        effects: [["HF_UNION", 8], ["HF_ENGINE", -5]]
      },
      {
        at: "CHAPEL", cash: 3,
        label: "Bury the names under wax",
        text: "Let Liv keep the names under seal. The widows keep their beds and lose their claim.",
        result: "Liv locks the roll away. Corda keeps a lamp lit over six empty seats.",
        effects: [["HF_CHAPEL", 6], ["HF_UNION", -4]]
      }
    ]
  },
  {
    id: 1,
    title: "Strix's Spare Hour",
    rumor: "The pay clerk enters Corda's fare at an hour the clocks omit.",
    rival: "Herr Strix",
    relic: "Still Clock",
    stages: [
      {
        at: "DEPOT_YARD", cash: 4, link: [0, 2], aid: [0, 0, 2],
        label: "Call the train porters",
        text: "'Two arrivals, one departure.' A porter has soot on both sides of his ticket."
      },
      {
        at: "RELAY", cash: 4, good: ["COIL", 1],
        label: "Wire a second dial",
        text: "One dial strikes noon. The other takes an hour to strike the first blow."
      },
      {
        at: "CITY", cash: 4, archives: true,
        label: "Open Strix's timebook",
        text: "All the lost hours are sold to the works. Every invoice is marked 'Unworked'."
      }
    ],
    verdicts: [
      {
        at: "DEPOT_YARD", cash: 5, good: ["CINDER", 1],
        label: "Strike the missing hour",
        text: "Let the porters count every hour. Strix says he'll dismiss any man who signs.",
        result: "The new pay slips count it. The sacked men wind their clocks forward.",
        effects: [["HF_UNION", 7], ["HF_ENGINE", -6]]
      },
      {
        at: "CITY", cash: 3,
        label: "Sign for a silent shift",
        text: "Keep the night mail. Swear that the men on its third run are ghosts.",
        result: "The third crew leaves. One porter wears his Sunday coat to pass for dead.",
        effects: [["HF_ENGINE", 7], ["HF_UNION", -6]]
      }
    ]
  },
  {
    id: 2,
    title: "A Day's Red",
    rumor: "Claret's dyers get a penny less for every hour Strix saves.",
    rival: "The works surgeon",
    relic: "Red Thimble",
    stages: [
      {
        at: "CITY", cash: 3, link: [1, 3],
        label: "Hear the cuff mender",
        text: "'Red inside, white out.' The mender turns a cuff with her red thimble."
      },
      {
        at: "HOME_PIT", cash: 5, good: ["TONIC", 1],
        label: "Dress the scalds",
        text: "The clean cuffs come from men loaned to the pit. Their fingers are raw as roots."
      },
      {
        at: "DEPOT_YARD", cash: 4,
        label: "Read the salve invoices",
        text: "Claret calls salve wages. Reuss takes the debts as security for a second vat."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 6,
        label: "Demand a wash day",
        text: "File the surgeon's list to get a wash day. The deputation will lose its places.",
        result: "The vats stand cold on Monday. The mender patches four coats for the road.",
        effects: [["HF_UNION", 9], ["HF_PHYSIC", -6]]
      },
      {
        at: "CITY", cash: 4,
        label: "Buy salve in confidence",
        text: "Buy salve for all. Let the surgeon keep the list, and Reuss may keep the debts.",
        result: "The mender can sew again. Reuss includes her red thimble among his receipts.",
        effects: [["HF_PHYSIC", 7], ["HF_UNION", -5]]
      }
    ]
  },
  {
    id: 3,
    title: "The Dead Quorum",
    rumor: "Reuss's directors vote by post. The oldest was buried in June.",
    rival: "The bank of Reuss",
    relic: "Dead Stamp",
    stages: [
      {
        at: "CITY", cash: 4, link: [2, 2], archives: true,
        label: "Read the dividend book",
        text: "Reuss receives forty ballots for his terrace. A clerk sends the dividends to Liv."
      },
      {
        at: "CHAPEL", cash: 4, good: ["GLASS", 1],
        label: "Trace the death slips",
        text: "Above Liv's lamp the slips show grave numbers. Reuss has changed them to doors."
      },
      {
        at: "DEPOT_YARD", cash: 5,
        label: "Unpack the postal votes",
        text: "Vey packs a dead man's initials in a box. 'The dead cannot refuse a proxy.'"
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 6,
        label: "Strike the dead votes",
        text: "Count the graves. Reuss will call the widows' mortgages when the bank takes fright.",
        result: "Forty votes fall. A widow presents a key. Her house was never built.",
        effects: [["HF_BANK", -9], ["HF_CLUB", 6]]
      },
      {
        at: "CITY", cash: 4, good: ["SEAL", 1],
        label: "Witness the dead proxies",
        text: "Legitimise the proxies for a year. Reuss will wait a year on every mortgage.",
        result: "The widows get a year. One dead director raises the interest himself.",
        effects: [["HF_BANK", 8], ["HF_CHAPEL", -6]]
      }
    ]
  },
  {
    id: 4,
    title: "The Hush Pipe",
    rumor: "Vesna hears a dead director in the brass lung at the works.",
    rival: "The Cinder Club",
    relic: "Hush Pipe",
    stages: [
      {
        at: "CITY", cash: 4, link: [3, 4], aid: [3, 1, 2],
        label: "Buy Vesna an audience",
        text: "'His last breath is on the payroll.' Vesna asks for six minutes with the lung."
      },
      {
        at: "DEPOT_YARD", cash: 5, good: ["COIL", 1],
        label: "Record the valve knocks",
        text: "Vesna wires the valve. Six knocks for the men and one for the man who owns it."
      },
      {
        at: "HOME_PIT", cash: 5,
        label: "Follow the return pipe",
        text: "The lung takes bad air out of the pit. Under the grate a voice begs for worse."
      }
    ],
    verdicts: [
      {
        at: "HOME_PIT", cash: 6,
        label: "Let the pipe testify",
        text: "Give the magistrate the pipe. The lung goes silent until the hearing ends.",
        result: "The voice gives evidence. The next shift works with a wet rag apiece.",
        effects: [["HF_UNION", 9], ["HF_PHYSIC", -7]]
      },
      {
        at: "CITY", cash: 4, good: ["GLASS", 1],
        label: "Glaze the hearing room",
        text: "Keep the lung running. Pay to make the court as soundproof as the boardroom.",
        result: "The men come up breathing. For an hour every pane in court clouds over.",
        effects: [["HF_PHYSIC", 8], ["HF_UNION", -6]]
      }
    ]
  },
  {
    id: 5,
    title: "The Last Name",
    rumor: "The clerk of deaths has a slip for the owner of the hour. The ink is wet.",
    rival: "Mr Bell of the Club",
    relic: "Name Clapper",
    stages: [
      {
        at: "CHAPEL", cash: 4, link: [4, 3],
        label: "Ask the clerk of deaths",
        text: "'One place for the name. One for who gives it.' The second is signed in bronze."
      },
      {
        at: "CITY", cash: 6, good: ["CINDER", 1], aid: [3, 0, 3],
        label: "Take the bronze rubbing",
        text: "The clapper names the dead directors. Touch it and the letters retreat."
      },
      {
        at: "CHAPEL", cash: 5, archives: true,
        label: "Hear the bronze tongue",
        text: "'Name both sides,' says the pipe. 'The man who bought and the man who was sold.'"
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 7, good: ["SEAL", 1],
        label: "Join the two death rolls",
        text: "File both rolls under your own name. The House will hear every disputed death.",
        result: "Your first witness has been dead six years. He says his daughter's rent is due.",
        effects: [["HF_CHAPEL", 10], ["HF_CLUB", -8]]
      },
      {
        at: "CHAPEL", cash: 5,
        label: "Ring for one without name",
        text: "Keep the common toll. Bankers and ferrymen will lie under the same unsigned stone.",
        result: "The Club pays for the bronze. Corda can no longer tell the coats apart.",
        effects: [["HF_CLUB", 8], ["HF_UNION", -8]]
      }
    ]
  }
];
