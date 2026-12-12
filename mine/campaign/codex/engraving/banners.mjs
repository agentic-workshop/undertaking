// Only public, unchanging subjects can be requested from the title. In
// particular, I_MAP and I_CITY consult the active deed. The two excerpts
// at IDs 100 and 101 are static textbook examples shared by every seed.
export const banners={
  NONE:     [0,0,'Text leaf'],
  BANK:     [3,10,'Lady Vale'],
  CLUB:     [4,10,'Mr Bell'],
  RIDER:    [5,10,'Inez Shaw'],
  MASTER:   [7,10,'Stationmaster'],
  PIT:      [8,5,'First shift'],
  DESK:     [9,5,'House desk'],
  LAB:      [10,5,'College'],
  MILL:     [11,5,'Industry'],
  CHAPEL:   [12,5,'Chapel'],
  RAIL:     [13,5,'Freight'],
  CROWN:    [14,5,'Council'],
  PEAK:     [15,5,'Mount Orra'],
  PAPER:    [16,5,'Contents and neutral subjects'],
  CAVE:     [17,5,'Underground dangers'],
  EXCHANGE: [18,5,'Credit'],
  DOCK:     [19,5,'Trade goods'],
  SHORE:    [20,5,'Open country'],
  EXPRESS:  [21,5,'Rail travel'],
  DISTRICT: [100,5,'Industrial wards'],
  ATLAS:    [101,5,'Reading the regional chart'],
};
