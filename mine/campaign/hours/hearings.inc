/* Each order posts a distinct consequence under each earlier verdict.
 * Copy on the first line of a pair can be read in isolation on a narrow screen. */
static const Hearing hearings[HOURS_APPEALS]={
    {
        .title="The Baker's Warrant", .witness="Nella Venn, bakehouse hand",
        .parent=18, .evidence=0, .venue=INKWELL,
        .petitioner=HF_UNION, .rival=HF_BANK,
        .testimony={
            {"'The widow came for coin.'",
             "'I kept her blue slips for proof.'",
             "'Corda saw them on the dry seat.'",
             "'The baker calls my book a theft.'"},
            {"'He took the boots back Friday.'",
             "'I rubbed out his new price.'",
             "'Corda saw what a wet coin buys.'",
             "'Now he wants my winter in gaol.'"}
        },
        .order={
            { .fee={4,6}, .good=TONIC, .amount=1, .rise=6, .fall=4,
              .result={{"Nella works the Union ovens.",
                        "The widow keeps her blue slips."},
                       {"Nella works the Union ovens.",
                        "Friday's loaves sell at cost."}} },
            { .fee={6,4}, .good=GLASS, .amount=2, .rise=6, .fall=4,
              .result={{"Nella serves her winter term.",
                        "The Bank locks up the slips."},
                       {"Nella serves her winter term.",
                        "The Bank buys a new slate."}} }
        }
    },
    {
        .title="A Face in Custody", .witness="Mara, called by the glass ward",
        .parent=12, .evidence=22, .venue=INKWELL,
        .petitioner=HF_GLASS, .rival=HF_CHAPEL,
        .testimony={
            {"'Ari took the plate I smiled in.'",
             "'Vey had him held for the debt.'",
             "'Rill found two rents in one box.'",
             "'Why does Vey charge us both?'"},
            {"'Ari covered the lens on Sunday.'",
             "'Rose's eyes filled with my tears.'",
             "'Rill found two rents in one box.'",
             "'The studio sent Ari both bills.'"}
        },
        .order={
            { .fee={5,6}, .good=GLASS, .amount=1, .rise=7, .fall=4,
              .result={{"Ari works on the kiln floor.",
                        "Vey gets the plate back bare."},
                       {"Ari works on the kiln floor.",
                        "A matron sits in each Sunday."}} },
            { .fee={4,5}, .good=SALT, .amount=2, .rise=6, .fall=5,
              .result={{"Ari pays off the term in gaol.",
                        "Rill holds the plate in trust."},
                       {"Ari pays off the term in gaol.",
                        "Rill sits behind the camera."}} }
        }
    },
    {
        .title="Forty Blank Keys", .witness="Eda Price, dividend clerk",
        .parent=3, .evidence=21, .venue=ASHGATE,
        .petitioner=HF_BANK, .rival=HF_CLUB,
        .testimony={
            {"'I sent keys with the dividends.'",
             "'After the vote they cried fraud.'",
             "'The receiver prices roofs in air.'",
             "'I can show where the coin went.'"},
            {"'I copied every proxy in blue.'",
             "'Reuss raised the rent in red.'",
             "'The receiver prices roofs in air.'",
             "'They charged me for one copy.'"}
        },
        .order={
            { .fee={7,6}, .good=COIL, .amount=1, .rise=7, .fall=5,
              .result={{"Eda leaves to audit the keys.",
                        "The Bank keeps her daybook."},
                       {"Eda leaves to audit the rent.",
                        "The Bank keeps her blue copy."}} },
            { .fee={5,7}, .good=ICHOR, .amount=1, .rise=7, .fall=4,
              .result={{"Eda stays for the full month.",
                        "The Club prints forty addresses."},
                       {"Eda stays for the full month.",
                        "The Club prints the two rates."}} }
        }
    },
    {
        .title="The Gaoler's Milk", .witness="Mrs Peel, with a pail",
        .parent=6, .evidence=19, .venue=ASHGATE,
        .petitioner=HF_CHAPEL, .rival=HF_ENGINE,
        .testimony={
            {"'The cart backed over my churn.'",
             "'My lad put a pin in its wheel.'",
             "'Voss counted thirty in the rain.'",
             "'He sent a pint to their children.'"},
            {"'Milk walks twice round the fence.'",
             "'My lad lifted the pay yard latch.'",
             "'Voss counted thirty in the rain.'",
             "'He let them through with my cow.'"}
        },
        .order={
            { .fee={4,5}, .good=SALT, .amount=2, .rise=8, .fall=4,
              .result={{"Her lad works the chapel dairy.",
                        "The carter keeps the bent pin."},
                       {"Her lad works the chapel dairy.",
                        "The gate shuts at the pay bell."}} },
            { .fee={5,3}, .good=COIL, .amount=1, .rise=5, .fall=5,
              .result={{"Her lad serves the full term.",
                        "The carter pays for the churn."},
                       {"Her lad serves the full term.",
                        "The latch gets a second lock."}} }
        }
    },
    {
        .title="The Snow Watch", .witness="Otta Vale, night porter",
        .parent=1, .evidence=20, .venue=SURVEY_HOUSE,
        .petitioner=HF_ENGINE, .rival=HF_UNION,
        .testimony={
            {"'I signed for the missing hour.'",
             "'They sent me to ring for snow.'",
             "'Moss saw my lost pay on a bill.'",
             "'It's charged against my burial.'"},
            {"'I wore black for the night mail.'",
             "'Come spring, I was snowed in.'",
             "'Moss found my wage in the dues.'",
             "'A dead porter draws burial pay.'"}
        },
        .order={
            { .fee={6,5}, .good=COIL, .amount=1, .rise=6, .fall=6,
              .result={{"Vale takes a paid day watch.",
                        "The night debt stays on the bill."},
                       {"Vale takes a paid day watch.",
                        "The burial pay stays in escrow."}} },
            { .fee={5,7}, .good=CINDER, .amount=2, .rise=8, .fall=6,
              .result={{"Vale rings until the thaw.",
                        "The Union claims her night pay."},
                       {"Vale rings until the thaw.",
                        "The Union claims her own name."}} }
        }
    },
    {
        .title="The Sluice Boundary", .witness="Sima Reed, chain bearer",
        .parent=9, .evidence=23, .venue=SURVEY_HOUSE,
        .petitioner=HF_SEAL, .rival=HF_BANK,
        .testimony={
            {"'I drove stakes by the cellars.'",
             "'Every one sank but the Bank's.'",
             "'Shaw heard a hollow prop ring.'",
             "'Mine rings. They blame my chain.'"},
            {"'The pontoon bill cites my marks.'",
             "'I pulled one stake up by hand.'",
             "'Shaw heard a hollow prop ring.'",
             "'The charge is moving land.'"}
        },
        .order={
            { .fee={8,7}, .good=GLASS, .amount=2, .rise=8, .fall=6,
              .result={{"Reed serves at the next survey.",
                        "Two lost cellars get new marks."},
                       {"Reed serves at the next survey.",
                        "The pontoon gets a fresh grade."}} },
            { .fee={6,5}, .good=SALT, .amount=2, .rise=6, .fall=5,
              .result={{"Reed sits out the term indoors.",
                        "The Bank holds the cellar plan."},
                       {"Reed sits out the term indoors.",
                        "The ferry toll follows the plan."}} }
        }
    },
    {
        .title="The Van on the Shelf", .witness="Miss Finch, with a waybill",
        .parent=16, .evidence=8, .venue=SURVEY_HOUSE,
        .petitioner=HF_CLUB, .rival=HF_ENGINE,
        .testimony={
            {"'Elin caught her in an apron.'",
             "'The Board sent Elin to the bend.'",
             "'Droz had orders to run it blind.'",
             "'Elin waits for each train to pass.'"},
            {"'Elin struck the brake for a boy.'",
             "'The mill got its van all the same.'",
             "'Droz had orders to run it blind.'",
             "'Now Elin sleeps up by the bend.'"}
        },
        .order={
            { .fee={9,8}, .good=SEAL, .amount=1, .rise=8, .fall=7,
              .result={{"Elin serves in the rescue shed.",
                        "The Club takes the old waybill."},
                       {"Elin serves in the rescue shed.",
                        "The boy gets a seat on the train."}} },
            { .fee={7,6}, .good=COIL, .amount=2, .rise=7, .fall=5,
              .result={{"Elin keeps the watch till spring.",
                        "The Board pays for a new lamp."},
                       {"Elin keeps the watch till spring.",
                        "The mill pays the boy's fare."}} }
        }
    },
    {
        .title="Beds Above the Mist", .witness="Dr. Moss, with a bed roll",
        .parent=20, .evidence=4, .venue=SURVEY_HOUSE,
        .petitioner=HF_PHYSIC, .rival=HF_GLASS,
        .testimony={
            {"'I sent lamps up with the patients.'",
             "'Brant sold one for a bed in town.'",
             "'Vesna put a breath on a payroll.'",
             "'The lamp girls still have no line.'"},
            {"'I sent them up on the fever bill.'",
             "'Brant gave the girls his keys.'",
             "'Vesna put a breath on a payroll.'",
             "'The mill counts each empty bed.'"}
        },
        .order={
            { .fee={7,8}, .good=TONIC, .amount=2, .rise=8, .fall=5,
              .result={{"Brant makes beds in the village.",
                        "The first goes to a lamp girl."},
                       {"Brant makes beds in the village.",
                        "The fever roll opens to the girls."}} },
            { .fee={5,6}, .good=ICHOR, .amount=1, .rise=6, .fall=6,
              .result={{"Brant stays on the high ward.",
                        "The mill replaces the lamp."},
                       {"Brant stays on the high ward.",
                        "Glassworks pays for two nurses."}} }
        }
    }
};
