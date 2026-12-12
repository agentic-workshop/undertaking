// Three additional skies for the campaign. Each row is one quarter-day
// starting at noon. The first three colors are iron, haze and furnace
// light. The last four descend from the zenith toward the far hills.
import {rgb} from './press.mjs';
import {light} from './yard.mjs';

const districts=[
  [ // Green aurora over a cold valley
    '101629 245c6e f4c478 174f61 2b9698 74d6c1 d6d9ac',
    '101528 205461 e6935f 192848 1e536b 209081 78b38f',
    '0c1022 204052 df9c67 0b0c21 0f2638 194858 266c64',
    '121729 2a5162 f4a366 313d60 37677e 55a8ac becfb4'
  ],
  [ // Blue mountain shadows, a thin band of rose in the east
    '19122b 50437f f7ba89 3f3881 716ec2 b5a8e2 ffbfd2',
    '151225 4c3d70 ec9279 25235c 423e81 6a64ab d683a7',
    '110d25 363162 ec9d66 0b0d29 1d1851 373267 584d9b',
    '17112c 473f71 f4a175 3f3061 4b5393 8c88c5 eeb6c7'
  ],
  [ // Ochre dust catching sunlight above the copper works
    '201222 72432e ffb95e 69322d b26630 e9ab4e ffd070',
    '1f1220 653938 ff914f 471f33 713628 aa5e32 df8d4f',
    '170e1f 43303a ed9959 150d21 2d1d33 4f2f3b 794e40',
    '211422 5f3932 ffa853 50302f 83502e c48841 fac16e'
  ]
];

export function weather() {
  let out='#include <string.h>\n#include "banking.h"\n#include "settlement_art.h"\n';
  out+='const uint16_t weather_colors[3][4u*SETTLEMENT_LIGHT_STEPS][3u+HAL_SKY_BANDS]={\n';
  for(const district of districts){
    const ramp=[...district,district[0]].map(row=>row.split(' ').map(rgb));
    out+='  {\n';
    for(let phase=0;phase<4;phase++)
      for(let step=0;step<48;step++)
        out+='    {'+light(phase,step,ramp).join(',')+'},\n';
    out+='  },\n';
  }
  // hal_sky_frame copies its arguments before the bank is restored.
  return out+`};
void weather_light(uint8_t district, uint8_t step, uint8_t band) MINE_BANKED
{
    const uint16_t *colors = weather_colors[district-1u][step];
    uint16_t palette[4];
    palette[0] = colors[3u+band];
    memcpy(palette + 1u, colors, 3u * sizeof *colors);
    hal_sky_frame(palette, colors + 3u);
}
`;
}
