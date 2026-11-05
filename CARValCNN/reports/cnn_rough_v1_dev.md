# CNN rough_v1: real photos, dev set

Wikimedia Commons photos, cropped to the car by a detector. DVM val top-1 of this model: 95.0% (cut-outs on scenes, so it flatters).

**Top-1 80.2%, top-3 92.0%** on 1030 photos in 92 classes. Random guessing would be 1.1% / 3.3%. No car found in 1 photos (centre crop used).

## By brand

| | Photos | Top-1 | Top-3 |
|---|---:|---:|---:|
| Audi | 171 | 72.5% | 90.1% |
| BMW | 233 | 76.0% | 89.7% |
| Mercedes-Benz | 245 | 76.7% | 92.7% |
| Opel | 156 | 91.0% | 92.9% |
| Porsche | 64 | 89.1% | 95.3% |
| Volkswagen | 161 | 85.7% | 94.4% |

## By how many training photos the car's generation has (top-up photos only)

| | Photos | Top-1 | Top-3 |
|---|---:|---:|---:|
| 1-199 training photos | 25 | 28.0% | 56.0% |
| 200+ training photos | 235 | 80.0% | 94.0% |
| no training photos | 60 | 38.3% | 75.0% |

## Generations by top-3, weakest first

| | Photos | Top-1 | Top-3 |
|---|---:|---:|---:|
| Opel Astra F (9 train) | 2 | 0.0% | 0.0% |
| Audi A5 B10 (0 train) | 2 | 0.0% | 0.0% |
| Mercedes-Benz E-Class W214 (0 train) | 5 | 0.0% | 20.0% |
| Audi A6 C5 (126 train) | 4 | 25.0% | 25.0% |
| BMW X3 G45 (0 train) | 3 | 0.0% | 33.3% |
| Volkswagen Golf Mk8 (676 train) | 4 | 0.0% | 50.0% |
| BMW 5 Series F10 (3,832 train) | 2 | 50.0% | 50.0% |
| Audi A6 C4 (5 train) | 4 | 0.0% | 50.0% |
| Audi A6 C9 (0 train) | 2 | 50.0% | 50.0% |
| Audi A4 B5 (0 train) | 2 | 0.0% | 50.0% |
| Opel Corsa E (12,130 train) | 2 | 50.0% | 50.0% |
| Audi Q5 GU (0 train) | 2 | 0.0% | 50.0% |
| Porsche 911 964 (45 train) | 5 | 60.0% | 60.0% |
| BMW 5 Series G60 (0 train) | 5 | 20.0% | 60.0% |
| BMW 3 Series G20 (1,171 train) | 6 | 66.7% | 66.7% |
| Mercedes-Benz E-Class W210 (51 train) | 3 | 0.0% | 66.7% |
| Audi A4 B9 (2,636 train) | 3 | 0.0% | 66.7% |
| Mercedes-Benz A-Class W176 (2,233 train) | 3 | 66.7% | 66.7% |
| BMW X3 G01 (1,267 train) | 3 | 66.7% | 66.7% |
| Mercedes-Benz C-Class W205 (2,205 train) | 4 | 75.0% | 75.0% |
| BMW 2 Series G42 (0 train) | 4 | 25.0% | 75.0% |
| Audi Q5 FY (2,567 train) | 4 | 25.0% | 75.0% |
| Mercedes-Benz S-Class W223 (0 train) | 4 | 75.0% | 75.0% |
| Mercedes-Benz A-Class W177 (706 train) | 5 | 60.0% | 80.0% |
| Mercedes-Benz E-Class W213 (1,512 train) | 6 | 16.7% | 83.3% |
| BMW X5 G05 (1,987 train) | 6 | 66.7% | 83.3% |
| BMW 3 Series E46 (2,280 train) | 2 | 100.0% | 100.0% |
| BMW 3 Series F30 (1,781 train) | 4 | 50.0% | 100.0% |
| Volkswagen Golf Mk5 (3,758 train) | 5 | 80.0% | 100.0% |
| Volkswagen Golf Mk6 (4,168 train) | 5 | 80.0% | 100.0% |
| Porsche 911 993 (0 train) | 4 | 100.0% | 100.0% |
| Porsche 911 991 (4,374 train) | 4 | 100.0% | 100.0% |
| Porsche 911 992 (306 train) | 3 | 100.0% | 100.0% |
| BMW 5 Series E34 (0 train) | 2 | 0.0% | 100.0% |
| BMW 5 Series E39 (249 train) | 2 | 0.0% | 100.0% |
| BMW 5 Series G30 (1,932 train) | 5 | 60.0% | 100.0% |
| Mercedes-Benz C-Class W202 (24 train) | 3 | 66.7% | 100.0% |
| Mercedes-Benz C-Class W203 (259 train) | 4 | 100.0% | 100.0% |
| Mercedes-Benz C-Class W204 (3,962 train) | 4 | 100.0% | 100.0% |
| Mercedes-Benz C-Class W206 (0 train) | 3 | 33.3% | 100.0% |
| BMW 1 Series E87 (4,211 train) | 2 | 100.0% | 100.0% |
| BMW 1 Series F20 (3,358 train) | 5 | 100.0% | 100.0% |
| BMW 1 Series F40 (1,531 train) | 4 | 100.0% | 100.0% |
| BMW 1 Series F70 (0 train) | 2 | 100.0% | 100.0% |
| Porsche Cayenne 955 (1,398 train) | 3 | 100.0% | 100.0% |
| Porsche Cayenne 958 (1,957 train) | 4 | 75.0% | 100.0% |
| Porsche Cayenne 9YA (329 train) | 4 | 100.0% | 100.0% |
| Audi A6 C6 (2,892 train) | 3 | 66.7% | 100.0% |
| Audi A6 C7 (10,646 train) | 4 | 100.0% | 100.0% |
| Audi A6 C8 (1,273 train) | 4 | 25.0% | 100.0% |
| Mercedes-Benz E-Class W211 (0 train) | 3 | 0.0% | 100.0% |
| Mercedes-Benz E-Class W212 (3,189 train) | 3 | 100.0% | 100.0% |
| Audi A3 8L (228 train) | 2 | 100.0% | 100.0% |
| Audi A3 8P (9,012 train) | 4 | 100.0% | 100.0% |
| Audi A3 8V (9,189 train) | 2 | 50.0% | 100.0% |
| Audi A3 8Y (0 train) | 2 | 0.0% | 100.0% |
| Audi A4 B6 (731 train) | 2 | 100.0% | 100.0% |
| Audi A4 B7 (4,127 train) | 3 | 100.0% | 100.0% |
| Audi A4 B8 (7,952 train) | 5 | 60.0% | 100.0% |
| Porsche Macan 95B (2,769 train) | 4 | 100.0% | 100.0% |
| Mercedes-Benz A-Class W168 (243 train) | 4 | 100.0% | 100.0% |
| Mercedes-Benz A-Class W169 (680 train) | 4 | 75.0% | 100.0% |
| BMW 2 Series F22 (4,489 train) | 5 | 100.0% | 100.0% |
| Opel Astra G (685 train) | 2 | 100.0% | 100.0% |
| Opel Astra H (5,449 train) | 2 | 100.0% | 100.0% |
| Opel Astra J (9,400 train) | 4 | 100.0% | 100.0% |
| Opel Astra K (4,377 train) | 3 | 100.0% | 100.0% |
| Opel Corsa B (0 train) | 2 | 50.0% | 100.0% |
| Opel Corsa D (13,006 train) | 4 | 100.0% | 100.0% |
| BMW X3 F25 (3,454 train) | 3 | 100.0% | 100.0% |
| BMW X5 E53 (3,017 train) | 2 | 100.0% | 100.0% |
| BMW X5 E70 (7,480 train) | 4 | 100.0% | 100.0% |
| BMW X5 F15 (5,708 train) | 3 | 100.0% | 100.0% |
| BMW X1 E84 (1,912 train) | 4 | 100.0% | 100.0% |
| BMW X1 F48 (1,395 train) | 2 | 100.0% | 100.0% |
| BMW X1 U11 (0 train) | 4 | 75.0% | 100.0% |
| BMW 4 Series F32 (4,856 train) | 4 | 100.0% | 100.0% |
| BMW 4 Series G22 (0 train) | 3 | 100.0% | 100.0% |
| Audi Q5 8R (6,370 train) | 3 | 100.0% | 100.0% |
| Audi A5 8T (12,154 train) | 3 | 100.0% | 100.0% |
| Audi A5 F5 (2,061 train) | 4 | 25.0% | 100.0% |
| Volkswagen Polo 6R (1,549 train) | 2 | 50.0% | 100.0% |
| Mercedes-Benz GLC X253 (1,468 train) | 4 | 100.0% | 100.0% |
| Mercedes-Benz GLC X254 (0 train) | 3 | 33.3% | 100.0% |
| Volkswagen Passat B6 (642 train) | 4 | 100.0% | 100.0% |
| Volkswagen Passat B7 (2,466 train) | 2 | 100.0% | 100.0% |
| Volkswagen Passat B8 (5,323 train) | 5 | 100.0% | 100.0% |
| Mercedes-Benz S-Class W140 (25 train) | 3 | 33.3% | 100.0% |
| Mercedes-Benz S-Class W221 (547 train) | 3 | 100.0% | 100.0% |
| Mercedes-Benz S-Class W222 (2,011 train) | 4 | 100.0% | 100.0% |

## Models by top-1, weakest first

| | Photos | Top-1 | Top-3 |
|---|---:|---:|---:|
| Mercedes-Benz E-Class | 27 | 22.2% | 70.4% |
| BMW 5 Series | 24 | 41.7% | 87.5% |
| BMW 7 Series | 7 | 42.9% | 85.7% |
| Volkswagen Jetta | 7 | 42.9% | 42.9% |
| Audi A6 | 27 | 44.4% | 74.1% |
| Audi A5 | 12 | 50.0% | 83.3% |
| Mercedes-Benz GLA | 8 | 50.0% | 75.0% |
| Volkswagen Eos | 6 | 50.0% | 66.7% |
| BMW 6 Series | 9 | 55.6% | 55.6% |
| Audi A4 | 20 | 60.0% | 90.0% |
| Opel Tigra | 5 | 60.0% | 60.0% |
| Volkswagen Polo | 8 | 62.5% | 100.0% |
| BMW 2 Series | 19 | 63.2% | 78.9% |
| BMW X3 | 18 | 66.7% | 83.3% |
| BMW X6 | 9 | 66.7% | 66.7% |
| Volkswagen Fox | 6 | 66.7% | 100.0% |
| Volkswagen Golf | 21 | 66.7% | 90.5% |
| Volkswagen Tiguan | 6 | 66.7% | 100.0% |
| Audi Q5 | 20 | 70.0% | 90.0% |
| Mercedes-Benz S-Class | 25 | 72.0% | 92.0% |
| Opel Mokka | 11 | 72.7% | 90.9% |
| Opel Corsa | 19 | 73.7% | 78.9% |
| BMW 3 Series | 24 | 75.0% | 91.7% |
| Mercedes-Benz GLE | 8 | 75.0% | 100.0% |
| Mercedes-Benz A-Class | 25 | 76.0% | 88.0% |
| Mercedes-Benz GLC | 13 | 76.9% | 100.0% |
| Mercedes-Benz C-Class | 22 | 77.3% | 95.5% |
| Mercedes-Benz B-Class | 9 | 77.8% | 100.0% |
| Audi A3 | 20 | 80.0% | 100.0% |
| Porsche Cayenne | 20 | 80.0% | 100.0% |
| Audi A7 | 11 | 81.8% | 90.9% |
| Audi Q3 | 11 | 81.8% | 90.9% |
| BMW 1 Series | 18 | 83.3% | 88.9% |
| BMW X2 | 12 | 83.3% | 91.7% |
| BMW X5 | 27 | 85.2% | 96.3% |
| Mercedes-Benz CLK | 7 | 85.7% | 100.0% |
| Mercedes-Benz CL | 8 | 87.5% | 87.5% |
| Opel Grandland | 8 | 87.5% | 87.5% |
| Audi A8 | 9 | 88.9% | 88.9% |
| Audi TT | 9 | 88.9% | 88.9% |
| Mercedes-Benz G-Class | 9 | 88.9% | 100.0% |
| Opel Astra | 19 | 89.5% | 89.5% |
| Porsche 911 | 19 | 89.5% | 89.5% |
| Audi A1 | 10 | 90.0% | 100.0% |
| Audi Q7 | 10 | 90.0% | 100.0% |
| BMW X4 | 10 | 90.0% | 100.0% |
| Mercedes-Benz GLS | 10 | 90.0% | 100.0% |
| Mercedes-Benz CLA | 11 | 90.9% | 100.0% |
| Mercedes-Benz CLS | 11 | 90.9% | 100.0% |
| Opel Meriva | 11 | 90.9% | 90.9% |
| Volkswagen Amarok | 11 | 90.9% | 100.0% |
| Porsche Macan | 13 | 92.3% | 92.3% |
| Volkswagen Passat | 14 | 92.9% | 92.9% |
| BMW 4 Series | 16 | 93.8% | 100.0% |
| Mercedes-Benz AMG GT | 16 | 93.8% | 93.8% |
| BMW X1 | 18 | 94.4% | 100.0% |
| Audi Q2 | 6 | 100.0% | 100.0% |
| Audi R8 | 6 | 100.0% | 100.0% |
| BMW Z4 | 8 | 100.0% | 100.0% |
| BMW i3 | 5 | 100.0% | 100.0% |
| BMW i8 | 5 | 100.0% | 100.0% |
| Mercedes-Benz M-Class | 8 | 100.0% | 100.0% |
| Mercedes-Benz R-Class | 7 | 100.0% | 100.0% |
| Mercedes-Benz SL | 5 | 100.0% | 100.0% |
| Mercedes-Benz SLC | 3 | 100.0% | 100.0% |
| Mercedes-Benz SLK | 6 | 100.0% | 100.0% |
| Mercedes-Benz V-Class | 5 | 100.0% | 100.0% |
| Opel Adam | 8 | 100.0% | 100.0% |
| Opel Agila | 6 | 100.0% | 100.0% |
| Opel Antara | 9 | 100.0% | 100.0% |
| Opel Cascada | 10 | 100.0% | 100.0% |
| Opel Crossland | 12 | 100.0% | 100.0% |
| Opel Insignia | 12 | 100.0% | 100.0% |
| Opel Karl | 8 | 100.0% | 100.0% |
| Opel Vectra | 10 | 100.0% | 100.0% |
| Opel Zafira | 8 | 100.0% | 100.0% |
| Porsche 718 Boxster/Cayman | 4 | 100.0% | 100.0% |
| Porsche Panamera | 8 | 100.0% | 100.0% |
| Volkswagen Arteon | 12 | 100.0% | 100.0% |
| Volkswagen Beetle | 6 | 100.0% | 100.0% |
| Volkswagen CC | 9 | 100.0% | 100.0% |
| Volkswagen Caddy | 9 | 100.0% | 100.0% |
| Volkswagen Scirocco | 5 | 100.0% | 100.0% |
| Volkswagen Sharan | 7 | 100.0% | 100.0% |
| Volkswagen T-Roc | 9 | 100.0% | 100.0% |
| Volkswagen Touareg | 5 | 100.0% | 100.0% |
| Volkswagen Touran | 12 | 100.0% | 100.0% |
| Volkswagen Transporter | 4 | 100.0% | 100.0% |
| Volkswagen up! | 4 | 100.0% | 100.0% |

## Most common mix-ups

| Real car | Model said | Photos |
|---|---|---:|
| BMW 5 Series | BMW 3 Series | 9 |
| Mercedes-Benz E-Class | Mercedes-Benz S-Class | 8 |
| Mercedes-Benz E-Class | Mercedes-Benz C-Class | 6 |
| Audi A6 | Audi A8 | 5 |
| Audi Q5 | Audi Q3 | 5 |
| Mercedes-Benz S-Class | Mercedes-Benz C-Class | 5 |
| Porsche Cayenne | Porsche Macan | 4 |
| BMW 2 Series | BMW 4 Series | 3 |
| BMW 3 Series | BMW 5 Series | 3 |
| BMW X3 | BMW X1 | 3 |
| BMW X5 | BMW X1 | 3 |
| Mercedes-Benz GLC | Mercedes-Benz GLE | 3 |
| Audi A4 | Audi A3 | 3 |
| BMW 5 Series | BMW 7 Series | 2 |
| BMW 6 Series | BMW 3 Series | 2 |
| BMW 6 Series | BMW 5 Series | 2 |
| BMW 7 Series | BMW 5 Series | 2 |
| BMW 7 Series | BMW 3 Series | 2 |
| Mercedes-Benz A-Class | Mercedes-Benz CLA | 2 |
| Volkswagen Polo | Volkswagen Jetta | 2 |
| Volkswagen Golf | Volkswagen Scirocco | 2 |
| Mercedes-Benz C-Class | Mercedes-Benz CLS | 2 |
| Audi A6 | Opel Vectra | 2 |
| Audi A6 | Audi A4 | 2 |
| Audi A6 | Audi Q7 | 2 |

## The user's own photos

| Photo | Top 3 |
|---|---|
| Audi A5 sportback 2017 / front_corner_cloudy.jpg | Audi A5 61%, Audi A6 9%, Audi A3 8% |
| Audi A5 sportback 2017 / front_corner_sun.jpg | Audi A3 27%, Audi A6 16%, Audi A1 15% |
| Audi A5 sportback 2017 / rear_corner.jpg | Audi A5 43%, Audi A6 38%, Porsche Panamera 3% |
| Audi A5 sportback 2017 night / side_corner.png | BMW X4 25%, Porsche Panamera 20%, Audi A3 9% |
