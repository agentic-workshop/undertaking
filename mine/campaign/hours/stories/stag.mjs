export default [
  {
    id: 6,
    title: "A Gate for One Cow",
    rumor: "Your pit fence has a gate on the wrong side of its hinge.",
    rival: "District bailiff",
    relic: "Hazel Gate Peg",
    stages: [
      {
        at: "HOME_PIT", cash: 2,
        label: "Walk with the drover",
        text: "Mrs Peel hems her skirt in wire. 'My cow has the road. I go where she goes.'",
      },
      {
        at: "HOME_PIT", cash: 3, good: ["SALT", 1],
        label: "Salt the bare hinge",
        text: "Salt whitens a second hinge in the oak. It opens across the company's fence.",
      },
      {
        at: "CITY", cash: 4, archives: true,
        label: "Read the yard lease",
        text: "The bailiff shows you the pay yard. 'The lease says cattle. Wages say gate.'",
      },
    ],
    verdicts: [
      {
        at: "HOME_PIT", cash: 6,
        label: "Fence a cattle lane",
        text: "Keep Mrs Peel's drove open. The pay carts must turn in the road.",
        result: "The cow comes through. At payday the teamster backs his cart uphill.",
        effects: [["HF_UNION", 5], ["HF_ENGINE", -3]],
      },
      {
        at: "CITY", cash: 4,
        label: "Hire a common stall",
        text: "Rent her a stall in town. The carts keep their yard. She surrenders the path.",
        result: "The cow eats well. Mrs Peel walks to town with a milk pail before dawn.",
        effects: [["HF_ENGINE", 5], ["HF_UNION", -3]],
      },
    ],
  },
  {
    id: 7,
    title: "The Widow's Hound",
    rumor: "The Marquis's oldest hound sits for a woman he has never met.",
    rival: "The Marquis",
    relic: "Tine of Black Oak",
    stages: [
      {
        at: "CHAPEL", cash: 3, link: [6, 4],
        label: "Hear Sister Liv",
        text: "Liv matches the peg to a horn strap. 'Your drover is a hunt widow too.'",
      },
      {
        at: "RELAY", cash: 4, good: ["CINDER", 1],
        label: "Warm the horn clasp",
        text: "A coal warms the horn's clasp. Under new silver the old mark reads: bearer.",
      },
      {
        at: "CITY", cash: 5, archives: true,
        label: "Examine the kennel roll",
        text: "'I fed the dogs,' says the Marquis. The roll puts every dog under his name.",
      },
    ],
    verdicts: [
      {
        at: "CHAPEL", cash: 7,
        label: "Give Peel the horn",
        text: "Let the widow inherit the hunt. Pay her kennel bill when the Marquis pulls out.",
        result: "She blows once. The dogs look up. She calls off the hunt till lambing ends.",
        effects: [["HF_CHAPEL", 6], ["HF_CLUB", -5]],
      },
      {
        at: "CITY", cash: 5,
        label: "Buy her a pension",
        text: "Buy bread for the widow. The Marquis keeps the hounds and their spring hunt.",
        result: "Mrs Peel's purse fills. At lambing the shepherds sleep by the fold.",
        effects: [["HF_CLUB", 5], ["HF_CHAPEL", -4]],
      },
    ],
  },
  {
    id: 8,
    title: "Droz's Third Signal",
    rumor: "The train takes a blind bend where the dogs would not go.",
    rival: "Droz Railway Board",
    relic: "Inquest Lantern",
    stages: [
      {
        at: "DEPOT_YARD", cash: 3, link: [7, 4],
        label: "Take the driver's word",
        text: "'The horn was clear as tea bells,' says the driver. 'I had orders not to brake.'",
      },
      {
        at: "RED_PIT", cash: 5, good: ["GLASS", 1], world: ["owned", "RED_PIT"],
        label: "Glaze the old lamp",
        text: "The pit key opens the hut. Fit new glass and its red beam stops on a hoof.",
      },
      {
        at: "DEPOT_YARD", cash: 4,
        label: "Check the signal book",
        text: "Mme Droz wears black. Her son's last signal reads: proceed on company's orders.",
      },
    ],
    verdicts: [
      {
        at: "CITY", cash: 8,
        label: "File the signal book",
        text: "Charge the Board. Pending a hearing, brake at the bend and cut the coal run.",
        result: "Mme Droz gives up her seat. The driver keeps his. Coal comes in after dark.",
        effects: [["HF_UNION", 7], ["HF_ENGINE", -6]],
      },
      {
        at: "DEPOT_YARD", cash: 6, good: ["COIL", 1],
        label: "Wire a second signal",
        text: "Buy a lamp and keep the line open. The driver's written order stays in the hut.",
        result: "The coal arrives. Mme Droz pays a hearing clerk to wait in an empty room.",
        effects: [["HF_ENGINE", 7], ["HF_UNION", -5]],
      },
    ],
  },
  {
    id: 9,
    title: "The Drowned Lane",
    rumor: "Coal trains pass on a dry bank. Corda rows past a drowned gate.",
    rival: "Reuss mortgage clerk",
    relic: "Iron Water Key",
    stages: [
      {
        at: "RELAY", cash: 5, link: [8, 4], aid: [0, 0, 2],
        label: "Set the old landing",
        text: "'Put your rod here,' says Corda. 'I've put my foot on that stone for years.'",
      },
      {
        at: "RELAY", cash: 5, good: ["COIL", 1], world: ["tech", "HX_DRAINAGE"],
        label: "Sound the old sluice",
        text: "The coil comes up hooked on an iron key. A hoof has worn the bow through.",
      },
      {
        at: "CITY", cash: 4, archives: true,
        label: "Unroll Reuss's grades",
        text: "Reuss inked out the lower sluice. The houses on the dry bank fetch twice as much.",
      },
    ],
    verdicts: [
      {
        at: "RELAY", cash: 8,
        label: "Lift the lower sluice",
        text: "Bare the road for Corda. Pay for sandbags at the cellar doors below the weir.",
        result: "Corda's cart comes ashore. The mortgage clerk spends the night moving coal.",
        effects: [["HF_UNION", 6], ["HF_BANK", -6]],
      },
      {
        at: "CITY", cash: 6,
        label: "Fund a higher ferry",
        text: "Keep the dry bank dry. Buy Corda a pontoon. Drovers must pay for passage.",
        result: "The cellars stay dry. A boy carries pennies for each of the lambs in his cart.",
        effects: [["HF_BANK", 6], ["HF_UNION", -4]],
      },
    ],
  },
  {
    id: 10,
    title: "The Hungry Mile",
    rumor: "Corda's rod comes up short. The missing inch is on a milepost.",
    rival: "Company surveyor",
    relic: "White Milepost",
    stages: [
      {
        at: "RELAY", cash: 3, link: [9, 4],
        label: "Take Corda's measure",
        text: "Corda swears his rod was true at dawn. The milepost leans another inch west.",
      },
      {
        at: "DEPOT_YARD", cash: 5, good: ["SALT", 1], world: ["route", 1],
        label: "Salt a freight wagon",
        text: "The salted wagon leaves hoofprints. They stop where the old drove road ends.",
      },
      {
        at: "CITY", cash: 5,
        label: "Call in the surveyor",
        text: "'Each mile we closed became a strip of rail,' he says. 'Where else was it to go?'",
      },
    ],
    verdicts: [
      {
        at: "CITY", cash: 8, good: ["SEAL", 1],
        label: "Concede a drove mile",
        text: "Give the missing mile back. The company shall pay to run freight around it.",
        result: "The sleepers come out. Sheep lie down where the inspector laid his rule.",
        effects: [["HF_UNION", 7], ["HF_ENGINE", -7]],
      },
      {
        at: "DEPOT_YARD", cash: 7, good: ["GLASS", 1],
        label: "Covenant a footbridge",
        text: "Keep the rails and build a bridge for walkers. The herds must go round.",
        result: "A boot fits each stair. The lead ewe snags her fleece and will go no farther.",
        effects: [["HF_ENGINE", 7], ["HF_UNION", -5]],
      },
    ],
  },
  {
    id: 11,
    title: "The Road as Witness",
    rumor: "A white milestone backs into town. In rain its figures bleed.",
    rival: "Reuss and the Board",
    relic: "The Passing Ring",
    stages: [
      {
        at: "CHAPEL", cash: 4, link: [10, 4],
        label: "Hear the buried claim",
        text: "Liv reads from the stone's foot. 'I fenced the road, so the road fenced me.'",
      },
      {
        at: "HOME_PIT", cash: 6, good: ["SALT", 1],
        label: "Lift the old survey pin",
        text: "Roots braid a ring through the pin. Your family's name is cut on the inside.",
      },
      {
        at: "CITY", cash: 6, world: ["votes", 1], aid: [10, 0, 3],
        label: "Call a ward member",
        text: "A ward member reads the old bond. Her mother signed away a road she used daily.",
      },
    ],
    verdicts: [
      {
        at: "CITY", cash: 10, good: ["SEAL", 1],
        label: "Record a right to pass",
        text: "Pay damages and move the House fences. Any hoof may cross the old road.",
        result: "The Stag leaves the House its land. On the first wet night he takes the road.",
        effects: [["HF_UNION", 9], ["HF_BANK", -8]],
      },
      {
        at: "CITY", cash: 9, good: ["SEAL", 1],
        label: "Buy the House a truce",
        text: "Buy one winter lane for the herd. Keep the bond and the House's other fees.",
        result: "His herd finds its lane. Each winter the pale hoofprints stop at your door.",
        effects: [["HF_BANK", 8], ["HF_UNION", -7]],
      },
    ],
  },
];
