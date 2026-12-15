// The Moth Queen keeps the beloved alive in a borrowed body. The factory
// has learned to claim the body, the name and the hours as separate debts.
export default [
  {
    id: 12,
    title: "The Second Sitting",
    rumor: "Vey's dead daughter sits for her portrait each Sunday.",
    rival: "Apollon Vey",
    relic: "Iris Plate",
    stages: [
      {
        at: "CITY", cash: 2,
        label: "Sit in Vey's studio",
        text: "Vey's sitter knows his daughter Rose's prayers. Her shoes say Mara."
      },
      {
        at: "CITY", cash: 3, good: ["SALT", 1],
        label: "Wash the iris plate",
        text: "Salt lifts Rose's face from the glass. Underneath, Mara is still blinking."
      },
      {
        at: "DEPOT_YARD", cash: 3,
        label: "Ask Mara about Rose",
        text: "Mara took Rose's face to pay her rent. She misses the gap in her own teeth."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 5,
        label: "Buy back Mara's face",
        text: "Redeem Mara's own face. Vey loses the last likeness that can answer him.",
        result: "Mara laughs without putting a hand to her mouth.",
        effects: [["HF_UNION", 6], ["HF_GLASS", -4]]
      },
      {
        at: "CITY", cash: 3, good: ["GLASS", 1],
        label: "Renew the Sunday lease",
        text: "Rent is paid for a year. Mara must wear Rose's face every Sunday.",
        result: "Vey makes room beside Rose for Mara's shoes.",
        effects: [["HF_GLASS", 6], ["HF_UNION", -3]]
      }
    ]
  },
  {
    id: 13,
    title: "A Full Bobbin",
    rumor: "The mill pays in silk, even to those who reel it.",
    rival: "Mistress Ansel",
    relic: "Brass Bobbin",
    stages: [
      {
        at: "DEPOT_YARD", cash: 2, link: [12, 4],
        label: "Weigh the wage skein",
        text: "Spinner Ilse weighs her wages. The silk still winds itself round her wrist."
      },
      {
        at: "CITY", cash: 4, good: ["CINDER", 1],
        label: "Warm the brass bobbin",
        text: "A warm bobbin plays Ilse's own voice. 'If I die, let my sister have my pay.'"
      },
      {
        at: "CITY", cash: 5, aid: [12, 0, 2], archives: true,
        label: "Read Ansel's indenture",
        text: "Mara finds Ilse's old bond. Ansel bills her borrowed body as mill property."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 7,
        label: "End the indenture",
        text: "Buy Ilse out of Ansel's bond. Her sister must give up the arrears.",
        result: "Ansel calls the shift. Ilse keeps walking.",
        effects: [["HF_UNION", 7], ["HF_CLUB", -4]]
      },
      {
        at: "CITY", cash: 4, good: ["SEAL", 1],
        label: "Bind Ansel to the wage",
        text: "Make Ansel pay the sister in coin. Ilse must reel silk for another year.",
        result: "The sister buys wool. Ilse sees it on her at the mill gate.",
        effects: [["HF_SEAL", 6], ["HF_UNION", -3]]
      }
    ]
  },
  {
    id: 14,
    title: "The Second Census",
    rumor: "One lodger comes to the parish door as two men.",
    rival: "Census clerk Ried",
    relic: "Census Thimble",
    stages: [
      {
        at: "CHAPEL", cash: 3, link: [12, 4],
        label: "Call both names",
        text: "Ried reads out the lodgers. Tomas turns at his name and at a drowned man's."
      },
      {
        at: "CITY", cash: 5, link: [0, 4], aid: [0, 0, 3], archives: true,
        label: "Fetch the ferry roll",
        text: "Corda's roll puts a boatman in the river. Tomas has his face and his job."
      },
      {
        at: "CHAPEL", cash: 4, good: ["GLASS", 1],
        label: "Show the widow his face",
        text: "The glass shows Tomas. The widow fits her thimble to his finger all the same."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 7, good: ["SEAL", 1],
        label: "Count Tomas as Tomas",
        text: "Give Tomas his own papers. Levy the ferry to keep the widow's pension.",
        result: "Ried asks for a surname. Tomas borrows the widow's.",
        effects: [["HF_CHAPEL", 6], ["HF_BANK", -4]]
      },
      {
        at: "CITY", cash: 4,
        label: "Leave one name standing",
        text: "Keep the ferryman alive on paper. His widow can keep her share of the pay.",
        result: "At the next roll call, Tomas waits for the other name.",
        effects: [["HF_BANK", 5], ["HF_CHAPEL", -3]]
      }
    ]
  },
  {
    id: 15,
    title: "The Lamp Ward",
    rumor: "Vesna's newest surgeon has never held a knife.",
    rival: "The College examiners",
    relic: "Night Lamp",
    stages: [
      {
        at: "CITY", cash: 3, link: [12, 4],
        label: "Attend the lamp ward",
        text: "Kit sweeps Vesna's ward by day. At night his late father's hands operate."
      },
      {
        at: "HOME_PIT", cash: 4, good: ["TONIC", 1],
        label: "Ask a patient to speak",
        text: "A miner peers over his draught. 'Kit was fast asleep when he stitched my eye.'"
      },
      {
        at: "CITY", cash: 5, link: [13, 4], aid: [13, 1, 2],
        label: "Hear the surgeon's terms",
        text: "The lamp keeps Kit's father in him. Kit wants sleep. Vesna needs a surgeon."
      }
    ],
    verdicts: [
      {
        at: "CITY", cash: 6, good: ["TONIC", 1],
        label: "Pay for a night surgeon",
        text: "Hire a surgeon and put out the lamp. Kit's father can never practise again.",
        result: "Kit sleeps. Vesna puts both their names on the ward door.",
        effects: [["HF_PHYSIC", -3], ["HF_UNION", 6]]
      },
      {
        at: "CITY", cash: 4, good: ["ICHOR", 1],
        label: "Set terms for the lamp",
        text: "Keep his father one night a week. The College will pay Kit for both men.",
        result: "On Thursdays Kit says good night to his hands.",
        effects: [["HF_PHYSIC", 7], ["HF_UNION", -3]]
      }
    ]
  },
  {
    id: 16,
    title: "Stock in Transit",
    rumor: "Miss Finch heard silk bales ask for water.",
    rival: "Ansel's freight agent",
    relic: "Silk Receipt",
    stages: [
      {
        at: "RELAY", cash: 3, link: [13, 4],
        label: "Listen to the freight",
        text: "Ansel ships her spinners in cocoons. One wants to see her son before dawn."
      },
      {
        at: "DEPOT_YARD", cash: 5, good: ["COIL", 1], aid: [8, 1, 3],
        label: "Rig a siding signal",
        text: "Finch steers the van into a siding. The chart says the bales weigh nothing."
      },
      {
        at: "RELAY", cash: 4,
        label: "Ask the silk conductor",
        text: "Cut silk now and they wake with one life left. At the mill they get new faces."
      }
    ],
    verdicts: [
      {
        at: "DEPOT_YARD", cash: 6,
        label: "Stop the van and cut silk",
        text: "Wake the spinners here. Ansel loses her claim and they lose the next life.",
        result: "A boy follows the damp footprints out of the van.",
        effects: [["HF_UNION", 8], ["HF_ENGINE", -4]]
      },
      {
        at: "RELAY", cash: 4, good: ["ICHOR", 1],
        label: "Run the van to the mill",
        text: "Let the spinners come out whole. Renew their bonds in the factory books.",
        result: "Ansel lets the boy wait. By dawn he is calling for a stranger.",
        effects: [["HF_ENGINE", 6], ["HF_UNION", -5]]
      }
    ]
  },
  {
    id: 17,
    title: "Ada's Winter Face",
    rumor: "Someone keeps a lamp burning for the first spinner.",
    rival: "The masters of the mill",
    relic: "Pearl Locket",
    stages: [
      {
        at: "CHAPEL", cash: 4, link: [15, 4],
        label: "Open Vesna's locket",
        text: "Vesna opens a pearl locket. Ada, the first spinner, looks away from the lamp."
      },
      {
        at: "CITY", cash: 5, link: [16, 4], good: ["GLASS", 1],
        label: "Raise Ada's likeness",
        text: "Ada kept a lamp for the Queen. 'Shall a hand that lit my way grow cold?'"
      },
      {
        at: "CITY", cash: 6, good: ["ICHOR", 1], aid: [16, 0, 2],
        label: "Hear Ada at the glass",
        text: "Ada spins with a hundred borrowed hands. 'Let me keep two to myself.'"
      }
    ],
    verdicts: [
      {
        at: "CHAPEL", cash: 8, good: ["GLASS", 1], aid: [14, 0, 2],
        label: "Give Ada her own lamp",
        text: "Keep Ada whole in a willing body. A hundred hands must learn their trade.",
        result: "Ada trims her wick and asks to be left to her knitting.",
        effects: [["HF_CHAPEL", 7], ["HF_CLUB", -5]]
      },
      {
        at: "CITY", cash: 6, good: ["SEAL", 1],
        label: "Assign her face to the mill",
        text: "Leave Ada divided in a hundred faces. The mill pays every hand her rate.",
        result: "At dinner a hundred hands reach for the same empty chair.",
        effects: [["HF_CLUB", 8], ["HF_CHAPEL", -5]]
      }
    ]
  }
];
