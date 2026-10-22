# German brands: where does eu_v6 go wrong?

_generated 2026-10-22T20:06:55 by `python -m src.diagnose_german`; eu_v6 fit on train, scored on val_

MdAPE = median % error · bias = median over/under-pricing (+ = model too high) · share of error = this group's part of all German-brand euro error.

## full form

| index | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|
| German brands | 31,685 | 8.1% | -0.1% | EUR 4,348 | 100.0% |
| other brands | 19,838 | 7.2% | +0.1% | EUR 2,624 | 100.0% |

### by make

| manufacturer | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|
| Audi | 5,147 | 7.6% | -0.0% | EUR 4,436 | 16.6% |
| BMW | 8,435 | 8.7% | +0.1% | EUR 3,370 | 20.6% |
| Mercedes-Benz | 6,099 | 8.0% | +0.2% | EUR 5,269 | 23.3% |
| Opel | 2,924 | 7.9% | -0.4% | EUR 1,478 | 3.1% |
| Porsche | 4,181 | 7.0% | -0.6% | EUR 9,168 | 27.8% |
| Volkswagen | 4,899 | 8.8% | -0.1% | EUR 2,391 | 8.5% |

### by age at listing

| age band | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|
| 0-2 | 7,176 | 6.3% | -0.1% | EUR 7,201 | 37.5% |
| 3-5 | 8,209 | 7.1% | +0.0% | EUR 4,320 | 25.7% |
| 6-10 | 8,809 | 7.7% | -0.2% | EUR 3,381 | 21.6% |
| 11-15 | 4,167 | 11.0% | -0.2% | EUR 2,925 | 8.8% |
| 16-20 | 2,244 | 17.1% | +0.0% | EUR 2,209 | 3.6% |
| 21+ | 1,080 | 21.9% | -0.3% | EUR 3,422 | 2.7% |

### by make and age

| manufacturer | age band | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|---|
| Audi | 0-2 | 1,410 | 6.3% | -0.1% | EUR 7,779 | 8.0% |
| Audi | 3-5 | 1,822 | 7.2% | +0.3% | EUR 4,036 | 5.3% |
| Audi | 6-10 | 1,094 | 7.4% | -0.3% | EUR 2,631 | 2.1% |
| Audi | 11-15 | 551 | 10.7% | +0.4% | EUR 2,183 | 0.9% |
| Audi | 16-20 | 221 | 18.2% | -1.5% | EUR 1,667 | 0.3% |
| Audi | 21+ | 49 | 20.7% | +4.5% | EUR 1,240 | 0.0% |
| BMW | 0-2 | 752 | 6.8% | +0.4% | EUR 6,853 | 3.7% |
| BMW | 3-5 | 2,864 | 7.5% | +0.6% | EUR 3,616 | 7.5% |
| BMW | 6-10 | 3,079 | 8.1% | -0.1% | EUR 2,860 | 6.4% |
| BMW | 11-15 | 962 | 12.1% | -0.6% | EUR 2,335 | 1.6% |
| BMW | 16-20 | 457 | 18.9% | -1.5% | EUR 1,941 | 0.6% |
| BMW | 21+ | 321 | 27.9% | -1.3% | EUR 3,030 | 0.7% |
| Mercedes-Benz | 0-2 | 2,590 | 6.2% | +0.2% | EUR 6,520 | 12.3% |
| Mercedes-Benz | 3-5 | 782 | 8.0% | -0.4% | EUR 5,424 | 3.1% |
| Mercedes-Benz | 6-10 | 1,193 | 7.8% | +0.1% | EUR 4,583 | 4.0% |
| Mercedes-Benz | 11-15 | 755 | 11.0% | +0.3% | EUR 4,246 | 2.3% |
| Mercedes-Benz | 16-20 | 518 | 17.7% | +2.1% | EUR 2,366 | 0.9% |
| Mercedes-Benz | 21+ | 261 | 25.8% | +3.1% | EUR 4,258 | 0.8% |
| Opel | 0-2 | 579 | 6.3% | +0.0% | EUR 2,241 | 0.9% |
| Opel | 3-5 | 847 | 6.3% | -0.7% | EUR 1,663 | 1.0% |
| Opel | 6-10 | 797 | 7.8% | -0.9% | EUR 1,293 | 0.7% |
| Opel | 11-15 | 378 | 12.0% | +0.4% | EUR 940 | 0.3% |
| Opel | 16-20 | 258 | 17.4% | +0.4% | EUR 714 | 0.1% |
| Opel | 21+ | 65 | 21.6% | -6.5% | EUR 678 | 0.0% |
| Porsche | 0-2 | 1,106 | 6.2% | -0.5% | EUR 12,562 | 10.1% |
| Porsche | 3-5 | 956 | 6.2% | -0.6% | EUR 9,896 | 6.9% |
| Porsche | 6-10 | 1,208 | 7.1% | -0.4% | EUR 7,139 | 6.3% |
| Porsche | 11-15 | 440 | 7.7% | -2.6% | EUR 7,832 | 2.5% |
| Porsche | 16-20 | 280 | 9.6% | +0.4% | EUR 5,848 | 1.2% |
| Porsche | 21+ | 191 | 11.1% | +0.1% | EUR 6,644 | 0.9% |
| Volkswagen | 0-2 | 739 | 6.4% | -0.7% | EUR 4,698 | 2.5% |
| Volkswagen | 3-5 | 938 | 6.5% | -0.2% | EUR 2,820 | 1.9% |
| Volkswagen | 6-10 | 1,438 | 7.6% | -0.1% | EUR 2,068 | 2.2% |
| Volkswagen | 11-15 | 1,081 | 11.7% | +0.1% | EUR 1,603 | 1.3% |
| Volkswagen | 16-20 | 510 | 18.1% | +0.5% | EUR 1,280 | 0.5% |
| Volkswagen | 21+ | 193 | 24.8% | -1.5% | EUR 1,234 | 0.2% |

### generation known vs unknown, by make

| manufacturer | generation | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|---|
| Audi | known | 5,140 | 7.6% | -0.0% | EUR 4,431 | 16.5% |
| BMW | known | 8,434 | 8.7% | +0.1% | EUR 3,369 | 20.6% |
| Mercedes-Benz | known | 6,019 | 8.0% | +0.2% | EUR 5,251 | 22.9% |
| Mercedes-Benz | unknown | 80 | 16.8% | -1.4% | EUR 6,631 | 0.4% |
| Opel | unknown | 2,924 | 7.9% | -0.4% | EUR 1,478 | 3.1% |
| Porsche | known | 4,180 | 7.0% | -0.6% | EUR 9,150 | 27.8% |
| Volkswagen | unknown | 4,899 | 8.8% | -0.1% | EUR 2,391 | 8.5% |

### by version tier and age

| version | age band | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|---|
| base | 0-2 | 5,715 | 6.3% | -0.0% | EUR 5,581 | 23.2% |
| base | 3-5 | 6,747 | 7.1% | +0.1% | EUR 3,386 | 16.6% |
| base | 6-10 | 7,213 | 7.8% | -0.2% | EUR 2,738 | 14.3% |
| base | 11-15 | 3,696 | 11.5% | +0.0% | EUR 2,403 | 6.4% |
| base | 16-20 | 1,987 | 17.8% | -0.1% | EUR 1,665 | 2.4% |
| base | 21+ | 950 | 23.3% | -0.3% | EUR 2,572 | 1.8% |
| halo | 0-2 | 99 | 8.7% | -0.2% | EUR 26,752 | 1.9% |
| halo | 3-5 | 34 | 10.0% | -3.4% | EUR 26,558 | 0.7% |
| halo | 6-10 | 37 | 7.9% | -4.2% | EUR 21,599 | 0.6% |
| performance | 0-2 | 626 | 6.6% | +0.2% | EUR 15,189 | 6.9% |
| performance | 3-5 | 630 | 7.3% | -0.5% | EUR 9,946 | 4.5% |
| performance | 6-10 | 632 | 7.6% | -0.1% | EUR 7,163 | 3.3% |
| performance | 11-15 | 168 | 10.1% | -2.0% | EUR 8,006 | 1.0% |
| performance | 16-20 | 86 | 15.9% | +2.6% | EUR 9,255 | 0.6% |
| performance | 21+ | 52 | 15.7% | -0.3% | EUR 14,057 | 0.5% |
| sport | 0-2 | 736 | 6.2% | -0.7% | EUR 10,352 | 5.5% |
| sport | 3-5 | 798 | 6.6% | -0.0% | EUR 6,835 | 4.0% |
| sport | 6-10 | 927 | 7.1% | -0.2% | EUR 5,078 | 3.4% |
| sport | 11-15 | 298 | 7.9% | -2.3% | EUR 5,880 | 1.3% |
| sport | 16-20 | 165 | 9.1% | +0.4% | EUR 4,937 | 0.6% |
| sport | 21+ | 73 | 11.6% | +1.3% | EUR 4,199 | 0.2% |

### old cars (16+ years): the 25 worst groups (at least 15 val cars)

| manufacturer | model_line | gen_code | version | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|---|---|---|
| Mercedes-Benz | E-Class | E-Class W210 | base | 36 | 52.4% | +9.7% | EUR 6,485 | 0.2% |
| BMW | 5 Series | 5 Series E39 | base | 35 | 39.0% | +3.1% | EUR 2,758 | 0.1% |
| Mercedes-Benz | A-Class | A-Class W168 | base | 35 | 37.0% | +13.5% | EUR 762 | 0.0% |
| Volkswagen | Sharan | unknown | base | 15 | 33.7% | +14.4% | EUR 1,543 | 0.0% |
| Volkswagen | Transporter | unknown | base | 44 | 30.6% | +10.7% | EUR 3,612 | 0.1% |
| Mercedes-Benz | CLK | CLK C208 | base | 22 | 30.5% | +7.2% | EUR 1,780 | 0.0% |
| BMW | 3 Series | 3 Series E46 | base | 235 | 30.3% | -3.7% | EUR 1,854 | 0.3% |
| Mercedes-Benz | SL | SL R129 | base | 19 | 29.5% | +11.8% | EUR 13,346 | 0.2% |
| Mercedes-Benz | S-Class | S-Class W220 | base | 17 | 28.9% | +19.2% | EUR 4,378 | 0.1% |
| BMW | 7 Series | 7 Series E65 | base | 18 | 27.0% | +14.0% | EUR 3,516 | 0.0% |
| Volkswagen | Touareg | unknown | base | 15 | 24.7% | +5.7% | EUR 1,580 | 0.0% |
| Volkswagen | Passat | unknown | base | 72 | 23.9% | -4.1% | EUR 1,086 | 0.1% |
| Mercedes-Benz | C-Class | C-Class W202 | base | 17 | 22.6% | -9.3% | EUR 1,410 | 0.0% |
| BMW | 3 Series | 3 Series E90 | base | 141 | 22.6% | +0.9% | EUR 2,025 | 0.2% |
| Porsche | Cayenne | Cayenne 955 | sport | 43 | 22.0% | -4.4% | EUR 5,491 | 0.2% |
| BMW | 5 Series | 5 Series E60 | base | 75 | 21.8% | -2.9% | EUR 1,824 | 0.1% |
| Volkswagen | Multivan | unknown | base | 27 | 21.1% | +0.0% | EUR 2,604 | 0.1% |
| Mercedes-Benz | C-Class | C-Class W203 | base | 113 | 21.1% | -3.1% | EUR 1,163 | 0.1% |
| Porsche | Cayenne | Cayenne 955 | performance | 20 | 20.9% | +16.8% | EUR 4,103 | 0.1% |
| Mercedes-Benz | C-Class | C-Class W204 | base | 33 | 20.8% | +0.0% | EUR 1,785 | 0.0% |
| Mercedes-Benz | E-Class | E-Class W211 | base | 100 | 20.3% | +6.3% | EUR 1,857 | 0.1% |
| Volkswagen | Lupo | unknown | base | 20 | 20.2% | +8.7% | EUR 533 | 0.0% |
| Audi | A4 | A4 B7 | base | 63 | 20.0% | +0.3% | EUR 1,459 | 0.1% |
| Opel | Zafira | unknown | base | 35 | 19.5% | -7.7% | EUR 803 | 0.0% |
| Audi | A6 | A6 C6 | base | 42 | 19.2% | +4.2% | EUR 1,427 | 0.0% |

### VW group vs brands with curated generations (all ages)

| manufacturer | generation | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|---|
| Audi | known | 5,140 | 7.6% | -0.0% | EUR 4,431 | 21.5% |
| BMW | known | 8,434 | 8.7% | +0.1% | EUR 3,369 | 26.8% |
| Mercedes-Benz | known | 6,019 | 8.0% | +0.2% | EUR 5,251 | 29.9% |
| Mercedes-Benz | unknown | 80 | 16.8% | -1.4% | EUR 6,631 | 0.5% |
| Opel | unknown | 2,924 | 7.9% | -0.4% | EUR 1,478 | 4.1% |
| Seat | unknown | 1,648 | 5.9% | -0.1% | EUR 1,779 | 2.8% |
| Skoda | unknown | 1,954 | 6.2% | -0.1% | EUR 1,806 | 3.3% |
| Volkswagen | unknown | 4,899 | 8.8% | -0.1% | EUR 2,391 | 11.1% |

## minimal form

| index | n | MdAPE | bias | MAE | share of error |
|---|---|---|---|---|---|
| German brands | 31,685 | 10.8% | +0.1% | EUR 5,423 | 100.0% |
| other brands | 19,838 | 10.4% | -0.4% | EUR 3,485 | 100.0% |

